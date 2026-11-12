"""需求侧雷达：人今天在打什么，哪些还没人做。

A. 快照  — 把 `ai` + 空格 + 一/两个字母的全部自动补全存下来，跨天比
B. 筛新  — 昨天全库没有、今天进了前 5、`ai` 是词边界、且是工具形；第 6–10 位只换人不换量，不算新
C. 验空  — 只对筛出来的词查首页：标题里有没有人精确用这个说法，第一名是谁

用法:
  python3 local/radar-probe/demand.py daily [N] [free]  # 快照 + delta + 对新词查站点/首页（N 默认 12，加 free 不花钱）
  python3 local/radar-probe/demand.py snapshot    # 只存快照并打印 delta
  python3 local/radar-probe/demand.py check N     # 对今天分最高的 N 个词查站点与 SERP
"""
import concurrent.futures as cf
import datetime as dt
import json
import re
import string
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPS = HERE / "snapshots"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
DEV = set("""api apis sdk llm gpu agent agents agentic automation benchmarks benchmark model models
prompt prompts token tokens cloud enterprise developer coding code programmer dataset datasets
inference training finetune rag vector embedding embeddings orchestration pipeline chat chatbot
chatgpt claude gemini copilot""".split())
TAIL = r"(?:generator|maker|editor|filter|effect|app|tool|video|photo|image|art|music)"
HEAD_RE = re.compile(r"^ai\s+(.+?)(?:\s+" + TAIL + r")?$", re.I)
AI_HEAD = re.compile(r"^ai\b", re.I)          # 排掉 airbnb / airline / aid 这类同前缀词
TOOLISH = re.compile(r"\b(generator|maker|editor|remover|checker|converter|writer|creator|planner|"
                     r"solver|assistant|clone|prompt|tts|voice|app|tool)\b", re.I)


def suggest(q, tries=2):
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": "us", "q": q})
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12) as r:
                return json.loads(r.read().decode("utf-8", "replace"))[1]
        except Exception:
            time.sleep(0.6 * (i + 1))
    return []


def prefixes():
    letters = string.ascii_lowercase
    return (["ai"] + [f"ai {c}" for c in letters]
            + [f"ai {a}{b}" for a in letters for b in letters])


def snapshot():
    SNAPS.mkdir(exist_ok=True)
    today = dt.date.today().isoformat()
    out = SNAPS / f"{today}.json"
    if out.exists() and "--force" not in sys.argv:
        state = json.loads(out.read_text())
        print(f"{out.name} 已存在（{len(state['prefixes'])} 个前缀），加 --force 覆盖")
    else:
        got = {}
        with cf.ThreadPoolExecutor(8) as ex:
            for q, res in zip(prefixes(), ex.map(suggest, prefixes())):
                got[q] = res
        state = {"date": today, "prefixes": got}
        out.write_text(json.dumps(state, ensure_ascii=False))
        print(f"写入 {out}：{len(got)} 个前缀，{len(flat(got))} 条补全")

    prior = sorted(p for p in SNAPS.glob("*.json") if p.stem < today)
    if not prior:
        print("这是第一份快照，没有可比的前一天。明天同一时间再跑，才有 delta。")
        return state
    print(f"上一次快照 {prior[-1].stem}")
    return state


def flat(prefixes_map):
    return {s for lst in prefixes_map.values() for s in lst}


def heads(state):
    """词干 -> (出现次数, 名次分, 原始补全)"""
    out = {}
    for lst in state["prefixes"].values():
        for rank, s in enumerate(lst):
            m = HEAD_RE.match(s.strip())
            if not m:
                continue
            head = m.group(1).strip().lower()
            head = re.sub(r"\s+\b(apps?|free|online|tools?)\b$", "", head)
            words = head.split()
            if not (4 <= len(head) <= 24) or len(words) > 3:
                continue
            if any(w in DEV for w in words):
                continue
            rec = out.setdefault(head, [0, 0, set()])
            rec[0] += 1
            rec[1] += max(0, 10 - rank)
            rec[2].add(s)
    return out


def rdap(domain):
    try:
        urllib.request.urlopen(urllib.request.Request(
            f"https://rdap.verisign.com/com/v1/domain/{domain}", headers=UA), timeout=10)
        return "taken"
    except urllib.error.HTTPError as e:
        return "free" if e.code == 404 else "?"
    except Exception:
        return "?"


PARK = re.compile(r"domain (is )?for sale|buy this domain|parked|is available|sedo|afternic|hugedomains", re.I)


def site(domain, head):
    """live-matching / live-other / parked / dead / free"""
    if rdap(domain) == "free":
        return "free"
    try:
        req = urllib.request.Request(f"https://{domain}", headers=UA)
        with urllib.request.urlopen(req, timeout=12) as r:
            body = r.read(60000).decode("utf-8", "replace")
        title = (re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S) or [None, ""])[1]
        if PARK.search(title or "") or PARK.search(body[:20000]):
            return "parked"
        words = [w for w in re.split(r"\W+", head.lower()) if len(w) > 2]
        hit = sum(1 for w in words if w in (title or "").lower())
        return "live-matching" if hit else "live-other"
    except Exception:
        return "dead"


def crossed(state, prev):
    """昨天全库没有、今天进前 5 的词，逐级过滤。返回每一级的集合，好把漏斗打印出来。"""
    before = flat(prev["prefixes"])
    top5 = {s for lst in state["prefixes"].values() for s in lst[:5]} - before
    ai = {s for s in top5 if AI_HEAD.match(s)}
    tools = sorted(s for s in ai if TOOLISH.search(s))
    return {"raw": flat(state["prefixes"]) - before, "top5": top5, "ai": ai, "tools": tools}


STOP = {"ai", "the", "a", "an", "for", "of", "to", "and", "with", "online", "free", "best", "my"}


def stem(word):
    """粗词干：去掉 ing/ed，合并重复辅音，取前 4 个字母。

    mogging → mogg → mog    这样 mogger / mogged / MogMax 都能对上；
    letter → lett            letters / lettering 也能对上。
    按整词匹配会把「已经做满」误判成「空着」（2026-11-06 踩过）。
    """
    w = word.lower()
    for suffix in ("ing", "ed"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            w = w[: -len(suffix)]
            break
    if len(w) > 3 and w[-1] == w[-2]:
        w = w[:-1]
    return w[:4]


def served(word):
    """精确页 / 相关页 / 结果数 / 第一名域名 / 花费

    精确页 = 标题逐字含整句（有没有人为这句话做过 SEO）
    相关页 = 标题含这个词里的实词（说明这个需求是不是已经被别人用别的说法接住了）
    两者都低才是真空位；精确页低而相关页高，通常只是「没人这么措辞」。
    """
    sys.path.insert(0, str(HERE.parents[1]))
    from radar import competition
    page, cost = competition.page_one(word, 2840, "en")
    rows = page["results"]
    titles = [(r.get("title") or "").lower() for r in rows]
    hits = sum(1 for t in titles if word.lower() in t)
    core = [stem(w) for w in word.lower().split() if w not in STOP and len(w) > 3]
    loose = sum(1 for t in titles if any(w in t for w in core))
    return hits, loose, len(rows), (rows[0]["domain"] if rows else ""), cost


def check(n, only=None, paid=False):
    files = sorted(SNAPS.glob("*.json"))
    if not files:
        sys.exit("先跑 snapshot")
    state = json.loads(files[-1].read_text())
    ranked = sorted(((k, v) for k, v in heads(state).items() if only is None or k in only),
                    key=lambda kv: -kv[1][1])[:n]
    if not ranked:
        print("没有要查的词干")
        return []
    print(f"\n{state['date']}：{len(ranked)} 个词干（按补全里的名次分排序）\n")
    print(f"{'词干':28s} 出现   分  " + ("精确页 第一名" if paid else ""))
    spent = 0.0
    for head, (count, score, _ex) in ranked:
        line = f"{head:28s} {count:4d} {score:4d}"
        if paid:
            hits, loose, total, first, cost = served(f"ai {head}")
            spent += cost / 1e6
            line += f"  {hits:2d}/{total:<2d} {loose:2d}/{total:<2d}  {first}"
        print(line)
    if paid:
        print(f"\n花费 ${spent:.3f}")
    return ranked


def daily(n=12, paid=True):
    """一条命令：快照 → 漏斗 → 只查今天真正的工具形新词"""
    state = snapshot()
    files = sorted(SNAPS.glob("*.json"))
    all_words = flat(state["prefixes"])
    if len(files) < 2:
        tools = sorted(w for w in all_words if AI_HEAD.match(w) and TOOLISH.search(w))
        print(f"\n基线：{len(all_words)} 条补全，其中工具形 {len(tools)} 条。下一次跑才有 delta。")
        for w in tools[:15]:
            print("  " + w)
        return
    prev = json.loads(files[-2].read_text())
    gap = (dt.date.fromisoformat(files[-1].stem) - dt.date.fromisoformat(files[-2].stem)).days
    f = crossed(state, prev)
    print(f"\n距 {prev['date']}（{gap} 天）")
    print(f"  原始差异        {len(f['raw']):5d}   含第 6–10 位的排名抖动，不可用")
    print(f"  今天进前 5      {len(f['top5']):5d}")
    print(f"  ai 是词边界     {len(f['ai']):5d}   排掉 airbnb / airline / aid")
    print(f"  工具形          {len(f['tools']):5d}   ← 今天真正要看的是这一行")

    picked = f["tools"][:n]
    if not picked:
        print("\n今天没有工具形新词，不用花钱。")
        return
    rows, spent = [], 0.0
    for w in picked:
        if paid:
            hits, loose, total, first, cost = served(w)
            spent += cost / 1e6
            rows.append((hits, loose, total, first, w))
        else:
            rows.append((-1, -1, 0, "", w))
    rows.sort(key=lambda r: (r[0], -r[1], r[4]))
    print(f"\n{'词':30s} 精确页 相关页  第一名")
    for hits, loose, total, first, w in rows:
        print(f"{w:30s} " + (f"{hits:2d}/{total:<2d}  {loose:2d}/{total:<2d}  {first}" if paid else "(未查)"))
    if paid:
        print(f"\n精确页 = 标题逐字含整句；相关页 = 标题含实词。两个都低才是空位，")
        print(f"精确页 0、相关页高，通常只是没人这么措辞，需求早被接了。")
        print(f"花费 ${spent:.3f}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "daily"
    if cmd == "snapshot":
        snapshot()
    elif cmd == "check":
        check(int(sys.argv[2]) if len(sys.argv) > 2 else 40)
    elif cmd == "daily":
        n_arg = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 12
        daily(n_arg, paid="free" not in sys.argv)
    else:
        sys.exit(__doc__)
