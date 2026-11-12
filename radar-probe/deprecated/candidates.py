"""每天出一批候选词，给人看，人标注能做/不能做。

为什么是这个形状：
- 判据一直是我猜的，猜了三天 0 产出。人的一眼判断比我的阈值准。
- 所以这里不追求「筛对」，只追求「筛到 30 个左右、每个都能在 10 秒内判断」。

候选从四个源头来，因为只抓 `ai` 开头会漏掉一半的真实需求：
  1. 补全前缀形   `ai <词>`       —— 我们的老本行
  2. 补全后缀形   `<词> ai`       —— hotel lobby ai 是这一形
  3. 动作形       `remove/make/turn ...` —— remove watermark 月搜 40500 就藏在这
  4. 榜单/新闻    —— 降权，只留一点

每个候选带四项，够判断就行，不多给：
  来源 · 补全原文（证明真的有人在打这几个字）· 首页同类工具站数 · 域名有没有被注册

用法:
  python3 local/radar-probe/candidates.py             # 生成今天的清单
  python3 local/radar-probe/candidates.py --size 40   # 换数量
  然后编辑 local/radar-probe/candidates/<日期>.md，在词后面写 Y / N
"""
import datetime as dt
import json
import os
import re
import string
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "candidates"
SNAPS = HERE / "snapshots"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

# 动作形：用户想「做什么」，不是「找什么 AI 工具」。这一层我们从来没抓过。
# 只用消费级动词——animate 那种会捞回一堆 css / blender 教程。
ACTIONS = ["remove", "make", "turn", "restore", "convert", "change", "enhance", "fix", "put"]
OBJECTS = ["watermark", "background", "old photo", "photo", "image", "picture", "video", "face",
           "selfie", "portrait", "logo", "text", "skin", "hair", "smile", "baby", "pet"]

# 专业软件/前端词：补全会把它们和真需求混在一起
TECH = re.compile(r"\b(css|html|scss|blender|after effects|premiere|final cut|alight motion|"
                  r"photoshop|illustrator|figma|canva|capcut|code|javascript|python|react|"
                  r"android|ios|xcode|unity|unreal|maya|3d|tutorial|software)\b", re.I)

# 明显的噪声：品牌、新闻、开发者、地名
NOISE = re.compile(
    r"\b(chatgpt|openai|gemini|claude|copilot|sora|midjourney|nvidia|tesla|trump|biden|election|"
    r"stock|stocks|nfl|nba|flight|airport|airlines?|university|college|api|sdk|llm|gpu|dataset|"
    r"python|javascript|github|docker|kubernetes|linkedin|instagram|tiktok|facebook|youtube)\b", re.I)
TOOLISH = re.compile(r"\b(generator|maker|editor|remover|checker|converter|creator|planner|solver|"
                     r"app|tool|filter|effect|template|video|photo|image|picture)\b", re.I)


def suggest(q, ds=None):
    params = {"client": "firefox", "hl": "en", "gl": "us", "q": q}
    if ds:
        params["ds"] = ds
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12) as r:
            return [s.strip() for s in json.loads(r.read().decode("utf-8", "replace"))[1]]
    except Exception:
        return []


def today_words():
    """最近一份快照：{补全: 它在所有前缀里最好的那个名次}。名次越小 = 越热门。"""
    files = sorted(SNAPS.glob("*.json"))
    if not files:
        return {}
    state = json.loads(files[-1].read_text())
    out = {}
    for lst in state["prefixes"].values():
        for rank, s in enumerate(lst):
            key = s.strip()
            out[key] = min(out.get(key, 99), rank)
    return out


def yesterday_words():
    files = sorted(SNAPS.glob("*.json"))
    if len(files) < 2:
        return set()
    state = json.loads(files[-2].read_text())
    return {s.strip() for lst in state["prefixes"].values() for s in lst}


def action_words():
    """动作形补全：remove watermark / make photo look like … 这一层从来没抓过。"""
    out = {}
    for action in ACTIONS:
        for obj in OBJECTS:
            q = f"{action} {obj}"
            for s in suggest(q):
                if s.lower().startswith(action) and any(w in s.lower() for w in obj.split()):
                    out.setdefault(s, q)
    return out


def suffix_words(heads, limit=300):
    """<词干> ai 这一形。heads 按使用次数从多到少传进来，先查热的。"""
    out = {}
    for head in heads[:limit]:
        for s in suggest(f"{head} ai"):
            if re.search(r"\bai\b", s, re.I) and head in s.lower():
                out.setdefault(s, f"{head} ai")
    return out


def trend(word):
    """Google Trends 12 个月曲线，判断「新不新」。

    这是人标的结论：判新词看的是时间，不是竞争。
      全年有量（占比 > 0.8）        → 老词
      尾部连续非零 ≥2 且占比 < 0.6  → 可能是新词
      只有零星 1 个点               → 噪音
    每次约 $0.006。
    """
    sys.path.insert(0, str(HERE.parents[1]))
    from radar import goanyapi
    try:
        series, cost = goanyapi.daily_series(word, window="today 12-m")
    except Exception:
        return None, 0
    if not series:
        return None, cost
    on = [v > 0 for _, v in series]
    ratio = sum(on) / len(on)
    tail = 0
    for v in reversed(on):
        if not v:
            break
        tail += 1
    recent = [v for _, v in series[-4:]]
    slope = recent[-1] - recent[0] if len(recent) == 4 else 0
    if ratio > 0.8:
        verdict = "老词"
    elif tail >= 2 and ratio < 0.6:
        verdict = "可能是新词"
    elif tail == 0:
        verdict = "噪音"
    else:
        verdict = "零星"
    return {"ratio": round(ratio, 2), "tail": tail, "slope": slope, "verdict": verdict}, cost


def same_site_count(word):
    """首页有几个同类工具站（标题里同时有生成类词和媒介词）。查一次 $0.002。"""
    sys.path.insert(0, str(HERE.parents[1]))
    from radar import competition
    try:
        page, cost = competition.page_one(word, 2840, "en")
    except Exception:
        return None, 0
    n = 0
    for r in page["results"]:
        t = r.get("title") or ""
        if re.search(r"\b(generate|generator|make|maker|create|turn|convert|animate|ai)\b", t, re.I) \
                and re.search(r"\b(video|photo|image|picture|dance|face|clip|reel|avatar)\b", t, re.I):
            n += 1
    return n, cost


def domain_state(word):
    """<梗>.com 有没有被注册。被注册 = 有人已经下注了。"""
    sys.path.insert(0, str(HERE.parents[1]))
    from radar import page_age
    slug = re.sub(r"[^a-z0-9]", "", word.lower().replace("ai ", "", 1))
    if not slug:
        return "?", ""
    try:
        born, status = page_age.ask(f"{slug}.com")
        return ("已注册 " + born) if status == "ok" else "空着"
    except Exception:
        return "?"


def pick(size, paid=True):
    now, before = today_words(), yesterday_words()
    fresh = {w for w in set(now) - before if not NOISE.search(w)}
    pool = {}
    rank_of = {}

    # 1. 补全里今天新冒出来的（最可能真的是新词）
    for w in fresh:
        if TECH.search(w):
            continue
        tail = w[3:].strip() if w.lower().startswith("ai ") else w
        if len(tail.split()) < 2 and not TOOLISH.search(tail):   # ai rsa / ai hkma 这类缩写不要
            continue
        if TOOLISH.search(w) or w.lower().startswith("ai "):
            pool[w] = "补全新出现"
            rank_of[w] = now.get(w, 99)

    # 2. 后缀形（hotel lobby ai 这种形状）
    from collections import Counter
    counts = Counter(w[3:] for w in now if w.lower().startswith("ai ") and 4 <= len(w) - 3 <= 20)
    heads = [h for h, _ in counts.most_common()]
    for w, q in suffix_words(heads).items():
        if not NOISE.search(w):
            pool.setdefault(w, f"后缀形（{q}）")

    # 3. 动作形：2026-11-07 人标全部 N——remove watermark / remove background 这些
    #    是老需求、也不是 AI 需求。留在这里但默认不启用（--actions 才跑）。
    if "--actions" in sys.argv:
        for w, q in action_words().items():
            if not NOISE.search(w) and not TECH.search(w):
                pool.setdefault(w, f"动作形（{q}）")

    # 4. 昨天的榜单/新闻候选，降权放最后
    memes = sorted((HERE / "memes").glob("*.json"))
    if memes:
        try:
            for r in json.loads(memes[-1].read_text()):
                if r.get("score", 0) > 0:
                    pool.setdefault(f"ai {r['title']}".lower(), "榜单")
        except Exception:
            pass

    rows = []
    for word, source in pool.items():
        rows.append({"word": word, "source": source, "rank": rank_of.get(word)})
    # 同一族最多 3 个：remove watermark / remove watermark from photo / … 只留最前面的
    # ai 也当停用词：否则「ai ltp calculator」和「ltp calculator ai」会算成两族各留 2 个
    # 族键 = 第一个实词：cnbc ai forum dallas / cnbc ai reporter 都是 "cnbc" 一族，
    # 否则一个字幕节目能占掉五个名额
    DROP = {"from", "for", "to", "in", "on", "with", "of", "ai"}
    family, deduped = Counter(), []
    for r in rows:
        parts = [w for w in r["word"].lower().split() if w not in DROP]
        key = parts[0] if parts else r["word"].lower()
        if family[key] >= 2:
            continue
        family[key] += 1
        deduped.append(r)
    rows = deduped

    # 打散：按来源轮转，同一来源最多连续出现 3 个，避免一整屏全是同一个动作词
    order = {"动作形": 0, "补全新出现": 1, "后缀形": 2, "榜单": 3}
    buckets = {}
    for r in rows:
        buckets.setdefault(order.get(r["source"].split("（")[0], 9), []).append(r)
    rows = []
    # 每轮取一个时，同一来源内部按补全名次排（名次靠前的先出）
    for key in buckets:
        buckets[key].sort(key=lambda r: rank_of.get(r["word"], 99))
    while any(buckets.values()):
        for key in sorted(buckets):
            rows.extend(buckets[key][:3])
            buckets[key] = buckets[key][3:]

    rows = rows[:size]

    # 搜索量：一次请求查全部（3.7 秒 / $0.09），按人的判据砍——
    # 新词的特征是「什么都查不到」。月搜上万说明它早就在了，一眼不是新词。
    if "--no-volume" not in sys.argv:
        sys.path.insert(0, str(HERE.parents[1]))
        from radar import markets
        words = [r["word"] for r in rows]
        try:
            vol, vcost = markets.volumes(words, 2840)
        except Exception as e:
            print(f"  搜索量查询失败：{str(e)[:80]}，跳过这一步", flush=True)
            vol = {}
        else:
            for r in rows:
                r["volume"] = vol.get(r["word"], 0)
            before = len(rows)
            rows = [r for r in rows if r["volume"] < 10000]
            if len(rows) < before:
                print(f"  月搜 >=1万 砍掉 {before - len(rows)} 个（老词）", flush=True)

    # Google Trends 每个 $0.006 且 2-5 秒，30 个词就要 $0.2 和两分钟——不放进日常流程。
    # 只在显式 --trend 时查；判新旧靠人看 Keyword Planner，比这便宜也比这准。
    if "--trend" in sys.argv:
        import concurrent.futures as cf
        print(f"  查 {len(rows)} 个词的 12 个月趋势…", flush=True)
        with cf.ThreadPoolExecutor(6) as ex:
            for r, t in zip(rows, ex.map(lambda r: trend(r["word"])[0], rows)):
                r["trend"] = t
    # 域名状态免费（RDAP），并发查
    if "--no-domain" not in sys.argv:
        import concurrent.futures as cf
        with cf.ThreadPoolExecutor(6) as ex:
            for r, d in zip(rows, ex.map(lambda r: domain_state(r["word"]), rows)):
                r["domain"] = d
    # 同类站要花 SERP 的钱（$0.002/词），只查显式要求的数量
    if "--serp" in sys.argv:
        n = int(sys.argv[sys.argv.index("--serp") + 1])
        import concurrent.futures as cf
        with cf.ThreadPoolExecutor(4) as ex:
            for r, c in zip(rows[:n], ex.map(lambda r: same_site_count(r["word"])[0], rows[:n])):
                r["same"] = c
    return rows


def write(rows, date):
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{date}.md"
    if path.exists() and "--force" not in sys.argv:
        # 人可能已经在里面标了 Y/N，覆盖一次就全丢了（2026-11-07 踩过）
        path = OUT / f"{date}-{dt.datetime.now().strftime('%H%M')}.md"
    lines = [
        f"# {date} 候选词（{len(rows)} 个）",
        "",
        "在词后面写 **Y**（能做）或 **N**（不能做），不写 = 待定。",
        "「同类站」= 首页标题里同时有生成词和媒介词的站数；「域名」= `<词>.com` 有没有被注册。",
        "",
        "| 词 | 月搜 | 域名 | 同类站 | 来源 | 判断 |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        same = "" if r.get("same") is None else r["same"]
        vol = "" if r.get("volume") is None else f"{r['volume']:,}"
        lines.append(f"| `{r['word']}` | {vol} | {r.get('domain', '?')} | {same} | {r['source']} |  |")
    lines += ["", "---", "", "## 我为什么把它放进清单", ""]
    for r in rows:
        lines.append(f"- `{r['word']}`：{r['source']}")
    path.write_text("\n".join(lines) + "\n")
    return path


def main():
    size = 30
    if "--size" in sys.argv:
        size = int(sys.argv[sys.argv.index("--size") + 1])
    date = dt.date.today().isoformat()
    rows = pick(size, paid="--free" not in sys.argv)
    path = write(rows, date)
    print(f"{len(rows)} 个候选 → {path}")
    # 输出按搜索量升序：0 的排最前，那才可能是新词
    for r in sorted(rows, key=lambda x: (x.get("volume") if x.get("volume") is not None else 99999)):
        v = r.get("volume")
        vs = "  ?" if v is None else f"{v:>5,}"
        print(f"  {r['word'][:36]:36s} {vs}  {r.get('domain','?')[:16]:16s}")


if __name__ == "__main__":
    main()
