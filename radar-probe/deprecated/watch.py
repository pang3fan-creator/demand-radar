"""观察名单：同一批词每天量一次，看的是变化，不是截面。

为什么不用一次性检查：hotel lobby 十月初「有人搜、没人做」，两周后被人填满；
12 个成功案例今天查，全部都是「相关页 8/9 或 9/9」的死样子。
**静态截面分不出「当初能做的」和「现在不能做的」**，只有连续几天记下来才看得出来。

每天记三件事：
- 精确页：标题逐字含这句话的有几个（有没有人用这个说法做页面）
- 相关页：标题含词干的有几个（这个需求是不是已经被人用别的说法接住了）
- 第一名是谁、域龄多久（是不是平台/大站亲自下场）

判读：**词在涨（补全里往上升）而精确页不动 → 窗口还开着**；精确页开始爬 → 关了。

用法:
  python3 local/radar-probe/watch.py add "ai mogging" "ai housewife"   # 加词
  python3 local/radar-probe/watch.py rm "ai housewife"                 # 去掉
  python3 local/radar-probe/watch.py run [--dry]                       # 量一次（每个词 $0.002）
  python3 local/radar-probe/watch.py show                              # 看历史和变化
"""
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "watch.json"
STOP = {"ai", "the", "a", "an", "for", "of", "to", "and", "with", "online", "free", "best", "my"}


def stem(word):
    """去 ing/ed、合并重复辅音、取前 4 个字母（mogging → mog）。"""
    w = word.lower()
    for suffix in ("ing", "ed"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            w = w[: -len(suffix)]
            break
    if len(w) > 3 and w[-1] == w[-2]:
        w = w[:-1]
    return w[:4]


def load():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save(state):
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True))


def measure(word, times=3):
    """同一天量多次取中位数。

    2026-11-07 实测：同一个词一分钟内查三次，精确页 1/0/0、第一名变三次。
    DataForSEO 的 live 结果每次落到不同分片，单次读数不可信。
    另外 `domain` 可能为空（Google 把结果包进 goto 重定向），第一名要取第一个非空域名。
    """
    sys.path.insert(0, str(HERE.parents[1]))
    from radar import competition, page_age
    exacts, looses, totals, tops = [], [], [], []
    cost = 0
    core = [stem(w) for w in word.split() if w not in STOP and len(w) > 3]
    for _ in range(times):
        page, c = competition.page_one(word, 2840, "en")
        cost += c
        rows = page["results"]
        titles = [(r.get("title") or "").lower() for r in rows]
        exacts.append(sum(1 for t in titles if word.lower() in t))
        looses.append(sum(1 for t in titles if any(x in t for x in core)))
        totals.append(len(rows))
        tops += [r["domain"] for r in rows if r.get("domain")][:1]
    exacts.sort(); looses.sort(); totals.sort()
    top = max(set(tops), key=tops.count) if tops else ""
    try:
        born, _ = page_age.ask(top) if top else ("", "")
    except Exception:
        born = ""
    return {
        "date": dt.date.today().isoformat(),
        "exact": exacts[len(exacts) // 2],
        "loose": looses[len(looses) // 2],
        "total": totals[len(totals) // 2],
        "top": top,
        "top_born": born,
        "samples": times,
        "cost_usd": round(cost / 1e6, 4),
    }


def cmd_add(words):
    state = load()
    today = dt.date.today().isoformat()
    for word in words:
        state.setdefault(word, {"added": today, "history": []})
        print(f"  + {word}")
    save(state)


def cmd_rm(words):
    state = load()
    for word in words:
        if state.pop(word, None):
            print(f"  - {word}")
    save(state)


def cmd_run(dry=False):
    state = load()
    if not state:
        sys.exit("名单是空的，先 add 几个词")
    est = 0.002 * 3 * len(state)
    print(f"名单 {len(state)} 个词，预计花费 ${est:.3f}{'（--dry 不执行）' if dry else ''}\n")
    if dry:
        return
    spent = 0.0
    for word in sorted(state):
        entry = measure(word)
        spent += entry["cost_usd"]
        history = state[word]["history"]
        if history and history[-1]["date"] == entry["date"]:
            history[-1] = entry          # 同一天重跑就覆盖，不堆重复
        else:
            history.append(entry)
        prev = state[word]["history"][-2] if len(state[word]["history"]) > 1 else None
        arrow = ""
        if prev:
            if entry["exact"] != prev["exact"]:
                arrow = f" 精确 {prev['exact']}→{entry['exact']}"
            if entry["top"] != prev["top"]:
                arrow += f"  第一名换了：{prev['top']} → {entry['top']}"
        print(f"  {word:26s} 精确 {entry['exact']}/{entry['total']} 相关 {entry['loose']}/{entry['total']}  {entry['top']}{arrow}")
    save(state)
    print(f"\n花费 ${spent:.3f}")


def cmd_show():
    state = load()
    if not state:
        sys.exit("名单是空的")
    print(f"{'词':26s} 次数  精确(首→末)  相关(首→末)  第一名")
    for word in sorted(state):
        hist = state[word].get("history") or []
        if not hist:
            print(f"  {word:26s}   0   （还没量过）")
            continue
        first, last = hist[0], hist[-1]
        print(f"  {word:26s} {len(hist):>3}  {first['exact']}→{last['exact']:<9} {first['loose']}→{last['loose']:<9} {last['top']}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
    rest = [a for a in sys.argv[2:] if not a.startswith("--")]
    if cmd == "add":
        cmd_add(rest)
    elif cmd == "rm":
        cmd_rm(rest)
    elif cmd == "run":
        cmd_run(dry="--dry" in sys.argv)
    elif cmd == "show":
        cmd_show()
    else:
        sys.exit(__doc__)
