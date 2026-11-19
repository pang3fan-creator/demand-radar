"""用词根表扫 Google Trends 的「上升最快」，找刚冒头的新需求。

方法来自哥飞 SEO Agent（2026-11-08 问出来的），原始出处是社群里的实战复盘：
  55 个词根 × 全球 × 30 天 × 只看 rising，每个词根 25 条 → 8 条规则过滤 → 每天 0~2 个候选。

为什么用「产品形态词」当词根而不是 "ai xxx"：
  新需求出现时，用户是拿「generator / checker / tracker」这些词去拼的。
  只查 "ai" 会漏掉一半，而且 ai 这组词根本身噪声最大（今天 ai 的 rising 全是
  claude 拼写变体、ai bubble 这类新闻词）。

用法:
  python3 local/radar-probe/trendroot.py                 # 核心 25 个词根（$0.15）
  python3 local/radar-probe/trendroot.py --all           # 全部 55 个（$0.33）
  python3 local/radar-probe/trendroot.py --roots generator checker tracker
  python3 local/radar-probe/trendroot.py --window "today 3-m"
"""
import collections
import concurrent.futures as cf
import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "trendroot"

# 55 个词根，按信噪比分三组（来自哥飞的固定词根表）
AI = ["ai", "ai image", "ai video"]
MAKE = ["generator", "maker", "creator", "builder", "designer", "constructor", "converter",
        "convert", "translator", "interpreter", "editor", "processor", "template", "sample",
        "format", "downloader", "uploader", "extractor", "scraper", "recorder", "compiler", "example"]
JUDGE = ["checker", "detector", "analyzer", "evaluator", "comparator", "verifier", "optimizer",
         "simulator", "calculator", "tracker", "monitor", "notifier", "dashboard", "planner",
         "scheduler", "manager", "explorer", "navigator", "syncer", "connector", "cataloger",
         "assistant", "responder", "sender", "receiver"]
SCENE = ["online", "game", "pattern", "scheme", "viewer"]
# 实测 2026-11-08：creator / constructor / designer / builder / interpreter / manager /
# assistant 这些本身就是普通英文单词，related queries 里全是 tyler the creator、
# designer outlet、constructor en ingles 这种。只用「几乎不会指别的东西」的词根。
# 2026-11-08 第二轮修正（SEO Agent 承认上一轮 55 根表有误导）：
#   动作词 = 用户描述「我要对内容做什么」，能出新需求
#   机构系统命名词（planner/uploader/notifier/monitor/tracker/simulator）永远返回
#   「机构缩写 + 系统名」——bir uploader（菲律宾税务局）、ppsc planner（巴基斯坦公务员），
#   按定义不可能产出面向消费者的新词。整类删掉。
# 2026-11-13：全部收到 7 天。原来 90 天窗口里混着两三个月的旧信号，
# 天天捞出同一批词（ai detector / clever humanizer / google flow），捞空了。
# 7 天只剩「这周刚冒出来的」，量少但更接近「刚要起来」。
DAILY = {"ai": "now 7-d", "ai video": "now 7-d", "ai photo": "now 7-d",
         "ai generator": "now 7-d", "ai detector": "now 7-d",
         "remover": "now 7-d", "humanizer": "now 7-d", "maker": "now 7-d"}
CORE = list(DAILY)

# 2026-11-13：8 个老根里 ai / ai video / remover / humanizer / detector 已捞空，
# 换几个没跑过的动作词。都是「对媒体做一件事」，不是机构系统命名
# （planner / scheduler / tracker 那类永远返回「机构缩写+系统名」）。
NEW_ROOTS = ["extender", "enhancer", "upscaler", "swapper",
             "transcriber", "dubber", "subtitler"]

# ---- 8 条噪声规则，命中一条就丢 ----
NONLATIN = re.compile(r"[^\x00-\x7f]")
HAS_URL = re.compile(r"(https?://|www\.|\.(com|net|org|io|ai|sbs|pw|gg|xyz|top|shop)\b)", re.I)
PLAIN_WORD = re.compile(r"\b(meaning|definition|synonym|how to|what is|what are|why|vs)\b", re.I)
ONE_OFF = re.compile(r"\b(nfl|nba|mlb|nhl|election|marathon|cyclone|weather|hurricane|"
                     r"stock|stocks|debut|ipo|coach|trade|draft)\b", re.I)
# 机构/考试缩写：一次性清掉 ppsc / ffcs / bir / iec / bsek / nersi 这类
ORG_ABBR = re.compile(r"\b(ppsc|ffcs|bir|iec|bsek|nersi|tnpsc|upsc|ssc|ibps|neet|jee|"
                      r"nsp|sso|emis|moe|dpiit|mca|gstn)\b", re.I)
LOCAL_POLICY = re.compile(r"\b(scheme|relief|merit list|egift|subsidy|band|allowance|"
                          r"recruitment|vacancy|result|admit card)\b", re.I)
KNOWN_BRAND = {
    "discord", "lucid", "tradovate", "topstep", "tradeify", "rotowire", "chatgpt", "claude",
    "gemini", "canva", "figma", "notion", "sora", "midjourney", "openai", "nvidia", "tesla",
}


def rising(root, window):
    sys.path.insert(0, str(HERE.parent))
    from radar import goanyapi
    try:
        rq, cost = goanyapi.related_queries(root, geo="", window=window)
    except Exception as e:
        return root, [], 0, str(e)[:60]
    return root, rq.get("rising", []), cost, ""


# 「像不像一个刚冒出来的新需求」——只用于排序，不用于丢弃。
# 真正的 new term 通常是短的、带一个陌生名字的；噪声通常是长尾查询（facebook video
# downloader online without watermark）、新闻、品牌、方言。
FILLER = re.compile(r"\b(best|top|free|online|without|for|near|me|hd|apk|download|"
                    r"gratis|gratuito|de|en|el|la|los|las|del|para|por)\b", re.I)
BIGNEWS = re.compile(r"\b(captured|dies|dead|arrested|election|ballot|vote|"
                     r"championship|league|season|episode|show|movie|game)\b", re.I)


def novelty(term, roots):
    """分数越高越像新需求。"""
    words = term.split()
    score = 0
    if len(words) <= 2:
        score += 3
    elif len(words) == 3:
        score += 1
    if re.search(r"\bai\b", term):
        score += 2
    if not FILLER.search(term):
        score += 2
    if not BIGNEWS.search(term):
        score += 1
    if len(roots) >= 2:
        score += 1
    return score


def noisy(term):
    """返回 (是否噪声, 原因)。"""
    t = term.lower().strip()
    if not t:
        return True, "空"
    if HAS_URL.search(t):
        return True, "带域名/网址"
    if NONLATIN.search(term):
        return True, "非拉丁字符"
    if PLAIN_WORD.search(t):
        return True, "普通词义查询"
    if ONE_OFF.search(t):
        return True, "一次性事件（赛事/选举/股价）"
    if ORG_ABBR.search(t):
        return True, "机构/考试缩写"
    if LOCAL_POLICY.search(t):
        return True, "本地政策/补贴/考试"
    if t in KNOWN_BRAND or any(t.startswith(b + " ") for b in KNOWN_BRAND):
        return True, "老品牌"
    if len(t.split()) < 2:
        return True, "单个词，无法判断需求"
    return False, ""


# ---- 2026-11-09 人标的四类 ----
BIGTECH = re.compile(r"\b(google|microsoft|openai|meta|apple|amazon|anthropic|xai|nvidia|adobe|"
                     r"canva|capcut|bytedance|kling|runway|midjourney|sora|veo|gemini|gpt|claude|"
                     r"grok|llama|qwen|deepseek|flow ai|google vids)\b", re.I)
GREY = re.compile(r"\b(humanizer|humaniser|ai detector|ai checker|bypass|undetectable|"
                  r"anti ai|ai content detector|"
                  r"ai (photo|image|content|text) (detector|checker))\b", re.I)
COMMODITY = re.compile(r"\b(elytra|dlss|fortnite|minecraft|roblox|faceit|loadout|"
                       r"coffee|stain|blackhead|skin tag|hair|paint|rust|grease|lint|nail|"
                       r"spot|odor|mold|mildew|tartar|plaque)\b", re.I)
DEV = re.compile(r"\b(github|gitlab|stackoverflow|sdk|npm|docker|python|javascript|api|cli)\b", re.I)
NONEN = re.compile(r"\b(metadados|banane|wala|janmashtami|como|para|quien|mejor|gratis|"
                   r"adalah|atau|dengan|untuk|yang|prazo|estender|atau|atau)\b", re.I)
LOCAL = re.compile(r"\b(near me|nearby|in my area|open now|store|shop|repair)\b", re.I)
# 求职 / 股价 / 财报：动作词撞上公司名或招聘时全是这类
MARKET = re.compile(r"\b(jobs|job|hiring|salary|career|share price|stock|stocks|"
                    r"nasdaq|asx|nyse|earnings|revenue|market cap|ipo)\b", re.I)
NEWSY = re.compile(r"\b(criticism|controversy|scandal|lawsuit|arrested|died|death|divorce|"
                   r"election|earthquake|hurricane)\b", re.I)
MOD = re.compile(r"\b(free|without|no sign up|unlimited|no limit|no word limit|online|best|for)\b", re.I)
ACT = re.compile(r"\b(remover|humanizer|detector|generator|maker|checker|downloader|"
                 r"converter|editor|tracker|planner|simulator|"
                 r"extender|enhancer|upscaler|swapper|transcriber|dubber|subtitler|cleaner)\b", re.I)
# 「remover」前面有没有数字对象？没有就是实体商品（卸妆水、螺丝取出器）
DIGITAL = re.compile(r"\b(ai|watermark|watermarks|metadata|exif|background|bg|object|logo|text|"
                     r"caption|subtitle|sub|voice|vocal|noise|blur|filter|tag|label|sticker|"
                     r"shadow|reflection|clothes|clothing|outfit|face|facial|portrait|headshot|"
                     r"photo|image|picture|video|audio|song|track|music|pdf|doc|document|"
                     r"context|prompt|resolution|pixel|transcript|recording|"
                     r"synthid|synth id|c2pa|provenance|watermarking)\b", re.I)
# 这些动作词在实体世界里也有（wifi extender / skin enhancer / pipe cleaner），
# 所以要求前面必须有一个数字对象，否则降级
COLLIDE = re.compile(r"\b(remover|extender|enhancer|cleaner|swapper)\b", re.I)
AIW = re.compile(r"\b(ai|a\.i\.)\b", re.I)
GREYW = re.compile(r"\b(paywall|drm)\b", re.I)
# 常见词的正确写法，用来抓拼写变体（backround / backgorund）
VOCAB = ["background", "watermark", "watermarks", "metadata", "generator", "remover",
         "humanizer", "detector", "converter", "downloader", "wishlist", "christmas",
         "squishy", "slushie", "makeup", "screw", "video", "photo", "image", "object"]


def typo(term):
    """返回 is_typo, 正确写法。一个词和 VOCAB 里的词编辑距离很近但又不相等，就是拼错。"""
    import difflib
    for w in term.lower().split():
        if len(w) < 5 or w in VOCAB:
            continue
        near = difflib.get_close_matches(w, VOCAB, n=1, cutoff=0.85)
        if near and near[0] != w:
            return True, f"{w} → {near[0]}？"
    return False, ""


def classify(term, denylist):
    """返回 (类别, 原因)。顺序即优先级，前面的先命中。"""
    t = term.lower()
    if t in denylist:
        return "A", "已验过并否掉"
    if NONEN.search(t):
        return "A", "非英语"
    if DEV.search(t):
        return "A", "开发者查询"
    if MARKET.search(t):
        return "A", "求职/股价/财报"
    if LOCAL.search(t):
        return "A", "本地实体服务"
    if NEWSY.search(t):
        return "A", "新闻/人名事件"
    if COMMODITY.search(t):
        return "A", "实体商品"
    if GREYW.search(t):
        return "C", "灰产（付费墙/DRM 绕过）"
    bad, hint = typo(t)
    if bad:
        return "C", f"拼写变体（{hint}）"
    if BIGTECH.search(t):
        return "B2", "大厂产品词"
    if GREY.search(t):
        return "B3", "灰产品牌"
    # 动作词成立的前提：这个动作作用在数字对象上，不是实体商品
    if re.search(r"\bmaker\b", t) and not AIW.search(t):
        return "C", "maker 无 AI 限定（多半是实体商品）"
    m = COLLIDE.search(t)
    if m and not DIGITAL.search(t):
        return "C", f"{m.group(1)} 无数字对象（多半是实体商品）"
    if ACT.search(t):
        return ("B1", "带限制条件的需求形态" if MOD.search(t) else "动作词")
    return "B4", "纯品牌名"


def main():
    sys.path.insert(0, str(HERE))
    from env import load
    load()
    sys.path.insert(0, str(HERE))
    from spend import meter
    m = meter("trendroot")           # 跑前读一次 AISA 账
    deny_path = HERE / "denylist.txt"
    denylist = {l.strip().lower() for l in deny_path.read_text().splitlines()
                if l.strip() and not l.startswith("#")} if deny_path.exists() else set()
    roots = CORE + NEW_ROOTS
    if "--old" in sys.argv:
        roots = CORE
    if "--new" in sys.argv:
        roots = NEW_ROOTS
    if "--all" in sys.argv:
        roots = AI + MAKE + JUDGE + SCENE
    if "--roots" in sys.argv:
        i = sys.argv.index("--roots")
        roots = [a for a in sys.argv[i + 1:] if not a.startswith("--")]
    window = "today 1-m"
    if "--window" in sys.argv:
        window = sys.argv[sys.argv.index("--window") + 1]
    # 每日表里每个根有自己的窗口（maker 用 7 天）
    per_root_window = dict(DAILY) if "--window" not in sys.argv else {}
    if "--window" in sys.argv:
        per_root_window = {r: window for r in roots}
    date = dt.date.today().isoformat()

    print(f"{len(roots)} 个词根 · 全球 · 只看 rising  （约 ${0.006 * len(roots):.2f}）")
    for r in roots:
        print(f"   {r}: {per_root_window.get(r, window)}")
    hits, spent, errors = {}, 0, []
    with cf.ThreadPoolExecutor(4) as ex:
        for root, items, cost, err in ex.map(lambda r: rising(r, per_root_window.get(r, window)), roots):
            spent += cost
            if err:
                errors.append(f"{root}: {err}")
                continue
            for it in items:
                hits.setdefault(it.lower().strip(), []).append(root)
            print(f"  {root}: {len(items)} 条", flush=True)

    # 规则 0（最狠的一条）：词条里必须真的出现那个词根。
    # "best time to visit maldives" 是从 builder 的 related queries 里来的，
    # 但它跟 builder 毫无关系——那是谷歌的相关性抽样，不是「有人在搜 xxx builder」。
    kept, dropped = [], collections.Counter()
    for term, rs in hits.items():
        bad, why = noisy(term)
        if not bad and not any(r in term for r in rs):
            bad, why = True, "词条里没有词根"
        if bad:
            dropped[why] += 1
            continue
        kept.append({"term": term, "roots": sorted(set(rs)), "n": len(set(rs))})

    # 2026-11-09：原来这里要查搜索量（markets.volumes，$0.09/批 = $0.0045/词）来砍老词。
    # 删掉了。理由：
    #   1. 它要解决的问题（mla citation generator 这种老词）看词形就能解决，不值 $0.0045/词
    #   2. 更糟的是它的 cost 返回值被丢掉，11-08 实际花了约 $4.9 却报 $0.048
    #   3. 真正的老词信号是免费的：补全里排得靠前、带 citation/converter/downloader 这类词尾
    # 现在改成免费的启发式标记，只标「疑似老词」，不砍——砍不砍由人看。
    OLDMARK = re.compile(r"\b(citation|citations|converter|downloader|calculator|template|"
                         r"templates|generator 20\d\d|lyrics|torrent|apk|mod apk)\b", re.I)
    for r in kept:
        r["volume"] = 0
        r["old"] = bool(OLDMARK.search(r["term"]))
    if any(r["old"] for r in kept):
        print(f"  疑似老词 {sum(1 for r in kept if r['old'])} 个（免费标记，没花钱查）")

    for r in kept:
        r["score"] = novelty(r["term"], r["roots"])
    kept.sort(key=lambda x: (-x["score"], -x["n"], x.get("volume", 0), x["term"]))
    print(f"\n{len(hits)} 条原始 → 过滤掉 {sum(dropped.values())} 条 → 剩 {len(kept)} 条")
    print("丢弃原因：", dict(dropped.most_common(6)))
    if errors:
        print(f"失败 {len(errors)} 个词根：", errors[:3])

    OUT.mkdir(exist_ok=True)
    path = OUT / f"{date}.json"
    path.write_text(json.dumps({"window": window, "roots": roots, "kept": kept,
                                "dropped": dict(dropped)}, ensure_ascii=False, indent=1))

    # 2026-11-09 人标的四类：B1 真需求 / B2 大厂产品词 / B3 灰产品牌 / B4 纯品牌名
    # 优先级 B1,B2 > B3 > B4；A = 直接砍
    for r in kept:
        r["kind"], r["why"] = classify(r["term"], denylist)

    buckets = {k: [] for k in ("B1", "B2", "B3", "B4", "C", "A")}
    for r in kept:
        buckets[r["kind"]].append(r)

    TITLE = {
        "B1": ("B1 · 真需求形态", "AI + 动作 + 限制条件，不带品牌名。**优先**"),
        "B2": ("B2 · 大厂产品词", "Google Flow 这类。**优先**，但要查官方有没有自己占位"),
        "B3": ("B3 · 灰产品牌", "AI 检测 / 降 AI 味。保留，商标和封禁风险自担"),
        "B4": ("B4 · 纯品牌名", "已降权。「这是什么」的查询，一般不做"),
        "C":  ("C · 自动降级", "拼写变体 / 实体商品 / 灰产。**没删，扫一眼就好**"),
        "A":  ("A · 已砍", "不用看"),
    }
    md = [f"# {date} 词根 rising", "",
          f"8 个高产根 · 全球 · 90 天（maker 用 7 天）· 花费 ${spent / 1e6:.3f}（全部）", "",
          "标注约定（2026-11-09 定）：**B1、B2 > B3 > B4**，A 不用看。", ""]
    for k in ("B1", "B2", "B3", "B4", "C", "A"):
        rows = buckets[k]
        if not rows:
            continue
        title, note = TITLE[k]
        md += [f"## {title}　{len(rows)} 条", "", note, ""]
        if k == "A":
            md += ["| 词 | 砍的原因 |", "|---|---|"]
            for r in rows[:40]:
                md.append(f"| `{r['term']}` | {r['why']} |")
        else:
            md += ["| 词 | 词根 | 疑似老词 | 你的标注 |", "|---|---|---|---|"]
            for r in rows[:30]:
                md.append(f"| `{r['term']}` | {', '.join(r['roots'])} | {'⚠' if r.get('old') else ''} |  |")
        md.append("")
    (OUT / f"{date}.md").write_text("\n".join(md) + "\n")

    print(f"\n候选（按命中词根数排）：")
    for r in kept[:20]:
        print(f"   {r['term'][:42]:42s} 搜{r.get('volume', 0):>5}  {', '.join(r['roots'])[:28]}")
    print(f"\n结果：{path}")
    m.done(f"{len(kept)} 条候选", extra_micros=spent, extra_label="GoAnyAPI")


if __name__ == "__main__":
    main()
