"""盯大厂的更新日志，比趋势更早拿到新名字和新限制。

为什么这条比词根 rising 早：
  2026-11-14 实测：synthidremover.com 在 2026-08-14 就注册了，
  而 `synthid remover` 到 2026-11-14 才进 7 天 rising —— 慢了 3 个月。
  那个人不是靠趋势发现的，是看到 Google 上线 SynthID 就当场注册。
  **趋势只能确认需求是真的，永远不能用来发现。**

这条管线反过来：
  大厂上线新东西（免费抓取）→ 记下 first_seen（免费）→
  新名字撞 Google 补全（免费）→ 命中的交给 judge.py（$0.006）验第一页

价格：全免费。只是抓页面 + 打 Google 补全。

用法:
  python3 radar-probe/monitor.py              # 抓一轮，报三类信号 + 补全命中
  python3 radar-probe/monitor.py --reset      # 清基线，下次全部当新的
  python3 radar-probe/monitor.py --probe-only # 不抓页面，只拿已知新名字撞补全
"""
import datetime as dt
import hashlib
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "monitor-state.json"
OUT = HERE / "monitor"          # 每天一份可标注的 md
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0"}

# 2026-11-08 实测可用性。可抓的才放这里；抓不到的记在「需要人工看」。
FEEDS = {
    # 模型名最早出现的地方：首批集成者会在自家 changelog 里抢着写
    "runway": "https://runway.com/changelog",
    "replicate": "https://replicate.com/changelog",
    # 官方发布
    "openai_news": "https://openai.com/news/rss.xml",   # 新闻页 403，RSS 可抓
    "xai_release": "https://docs.x.ai/developers/release-notes",
    # 限制类公告（水印 / 合规 / 政策）
    "anthropic_news": "https://www.anthropic.com/news",
    "elevenlabs": "https://elevenlabs.io/docs/changelog.md",
    "vertex": "https://docs.cloud.google.com/vertex-ai/generative-ai/docs/release-notes",
}

# 这些服务器抓不到，只能人工或浏览器看
MANUAL = [
    ("platform.openai.com/docs/changelog", "OpenAI API changelog", "403 Cloudflare"),
    ("docs.claude.com/en/release-notes/api", "Anthropic API release notes", "区域限制"),
    ("ai.google.dev/gemini-api/docs/changelog", "Gemini API changelog", "JS 空壳"),
    ("help.openai.com", "OpenAI 帮助中心（水印/C2PA）", "需 site: 搜索"),
]

# ---- 只挑三类信号。别的变化一律不看，噪声太多 ----
RESTRICT = re.compile(r"\b(watermark|watermarking|c2pa|synthid|provenance|content credential|"
                      r"metadata|attribution|detect|detector|fingerprint)\b", re.I)
SHIP = re.compile(r"\b(released|launch|introducing|now live|now available|available in|"
                  r"deprecat|retire|sunset|shut ?down|removed|discontinu)\b", re.I)
POLICY = re.compile(r"\b(policy|terms|safeguard|restrict|region|availability|limit|"
                    r"prohibit|age|consent|license)\b", re.I)

DATED = re.compile(r"(20\d{2}[-/年]\s?\d{1,2}|"
                   r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2})", re.I)
# 预筛：三类信号任一命中才留行，否则整页 500 多行没法 diff
NEEDY = re.compile(RESTRICT.pattern + "|" + SHIP.pattern + "|" + POLICY.pattern, re.I)

# ---- 从行里抽「可能是新东西的名字」----
# 多词大写名字：Nano Banana Pro / Claude Opus 5.5 / Seedance 2.5
CAP_NAME = re.compile(r"\b([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,}){0,2}(?:\s+\d+(?:\.\d+)?)?)\b")
# 已知的技术词，大小写不敏感，出现在任何地方都要抓
TECH = re.compile(r"\b(synthid|c2pa|watermark|provenance|nano banana|seedance|seedream|"
                  r"kling|veo|sora|grok|flux|midjourney|higgsfield|runway|gemini|claude|"
                  r"gpt-?\d[\w.]*|llama|qwen|deepseek|imagen|whisper|elevenlabs|heygen|"
                  r"ideogram|recraft|pika|luma|hailuo|minimax|vidu|wan\s?\d[\w.]*)\b", re.I)
# 句首动词，抽名字时剥掉
LEAD_VERB = {"get", "try", "use", "see", "meet", "learn", "discover", "explore", "build",
             "create", "make", "start", "run", "install", "download", "watch", "read",
             "view", "check", "find", "compare", "enable", "generate", "introducing"}
# 这些是页面模板词，不是名字
STOP = {"the", "this", "that", "with", "from", "your", "more", "read", "view", "learn",
        "new", "now", "available", "introducing", "release", "notes", "changelog", "api",
        "docs", "blog", "news", "model", "models", "image", "images", "video", "videos",
        "free", "paid", "beta", "preview", "update", "updates", "fixed", "fixes"}

# ---- 什么不是名字（两条都是 2026-11-19 实测出来的）----
# 1. 日期。RSS 那层把「Tue, 18 Feb 2025  Introducing XYZ」整条当 findings，
#    CAP_NAME 于是把日期抽成 nov 2026 / oct 27 —— 一天记进 40 多个。
MONTH = re.compile(r"^(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,4}$", re.I)
# 2. 散文词。整页正文里以全小写出现过的词，说明它是普通名词不是专名
#    （security / building / government / describe）。词表用运行时抓到的正文自己建，
#    不硬编码停用词 —— 系统字典方向是反的（macOS 的 /usr/share/dict/words 收了
#    aleph / lancer / rosalind，反而误杀真名字）。
LOWERED = set()


def lower_words(text):
    """正文里独立出现的小写词，用来判断「这是散文词还是专名」。

    按 token 切，但带数字或斜杠的 token 整段跳过：那些是标识符和路径
    （`gpt-6-astra`、`openai.com/news`），从里面取词会把真名字 Astra 算成散文词。
    连字散文词（`australia-based`）照算，否则 Australia 这类会被漏掉。
    """
    out = []
    for t in re.findall(r"[A-Za-z0-9_.\-/]+", text):
        if re.search(r"\d|/", t):
            continue
        out += re.findall(r"(?<![A-Za-z])[a-z]{3,}(?![A-Za-z])", t)
    return out


# HN：原因信号。2026-11-14 实测比域名注册早三个月，比搜索信号早六个月。
# 只留「AI 水印/溯源」这一个语义场。
# provenance / drm / reverse engineer 实测太泛：会捞到 Rust 指针溯源、Linux DRM 内核模块、
# 「反向工程微生物」这类完全无关的帖子，噪声比信号多。
# 只留「AI + 媒体」这两道筛，不设主题词。
# 2026-11-21 之前是 5 个固定词（synthid / c2pa / content credentials / watermark /
# watermarking）搜标题 —— 那五个词就是天花板，只能捞到水印那一族，而水印已经判死。
AI = re.compile(r"\b(ai|gpt|llm|diffusion|model|agent)\b", re.I)
MEDIA = re.compile(r"\b(image|images|video|videos|photo|photos|picture|avatar|voice|audio|"
                   r"music|song|clip|film|render|3d|animation)\b", re.I)
# 标题带这些的，是有人在动手做东西（不是围观）
TOOLLIKE = re.compile(r"\b(remove|remover|removal|bypass|strip|tool|how to|show hn|"
                      r"launch|built|release|detector|checker)\b", re.I)

# ---- 第四层：消费者动作 ----
# 前三层都从厂商那边看：新功能 → 新名字 → 补全。2026-11-20 试下来，这条路出来的词
# （watermark / 模型名+generator / prompt）全被同一批大站占着 —— 它们扫的是同一份补全，
# 反应比我们快。这一层反过来问：人们想让 AI 对照片/视频做什么。
# 这是模板（一张照片 → 一段视频）能直接接的形态，也是项目历史上唯一像空位的那些词
# （mogging / dame hombro / knight cat）所在的形态。
CONSUMER_SEEDS = [
    "dance", "hug", "kiss", "sing", "boxing", "gym", "swim", "walk", "anime",
    "cartoon", "3d", "lego", "figurine", "wedding", "baby", "old photo", "pet",
    "dog", "cat", "yearbook", "meme", "mugshot", "makeup", "hair", "outfit",
    "tattoo", "muscle", "weight loss", "aging", "time travel", "twin", "family",
    "graduation", "birthday", "halloween", "christmas", "car", "house", "food",
    "landscape",
]
# 每次只跑 20 个，按日期轮换：40 个种子天天全跑既慢又没意义
# （同一个种子的补全是稳定的，昨天查过今天还是那些）。
SEEDS_PER_RUN = 20
TLDS = ("com", "ai", "io", "app")


def consumer(deny, today):
    """问 `ai <动作> `，看人们想让 AI 对照片/视频做什么。免费。返回 [(种子, 词)]。

    种子按日期轮换：同一个种子的补全是稳定的，天天问同样的 20 个只会得到同样的词。
    """
    n = len(CONSUMER_SEEDS)
    start = (today.toordinal() * SEEDS_PER_RUN) % n
    seeds = [CONSUMER_SEEDS[(start + i) % n] for i in range(min(SEEDS_PER_RUN, n))]
    out, seen = [], set()
    for s in seeds:
        for h in suggest(f"ai {s} ") or []:
            if len(h.split()) > 5 or h in seen:
                continue
            if not USE.search(h) or INFO.search(h):
                continue
            if DEAD & set(h.replace("-", " ").split()) or denied(h, deny):
                continue
            seen.add(h)
            out.append((s, h))
        time.sleep(0.3)
    return out


def pick(cands, n=8):
    """每个动作轮流取一条。不轮的话名额全被第一个种子（dance）的变体占掉。"""
    by = {}
    for seed, w in cands:
        by.setdefault(seed, []).append(w)
    out = []
    while len(out) < n and any(by.values()):
        for s in list(by):
            if len(out) < n and by[s]:
                out.append(by[s].pop(0))
    return out


def unclaimed(words, limit=6):
    """四个后缀都没人注册的词。RDAP 免费，0.5 秒一次请求，所以只查前几个。

    这是判断「有没有人下注」最便宜的办法（judge 的 ④ 用的是同一件事）。
    域名空不等于没人做 —— kling 就是域名全空、首页满的 —— 但它是一个必要条件。
    """
    sys.path.insert(0, str(HERE.parent))
    from radar import page_age
    out = []
    for w in words[:limit]:
        slug = re.sub(r"[^a-z0-9]", "", w.lower())
        try:
            got = [page_age.ask(f"{slug}.{t}")[1] for t in TLDS]
        except Exception:
            continue
        if all(s == "none" for s in got):
            out.append(w)
    return out


# 补全里带这些的是「想了解」，不是「想用」，做站没意义
INFO = re.compile(r"\b(meaning|definition|paper|arxiv|research|how to|what is|why|"
                  r"release date|price|cost|pricing|stock|wiki|explained|tutorial|"
                  r"vs\b|compare|comparison|review|reddit)\b", re.I)
# 这些是「想用」，能做成工具页
USE = re.compile(r"\b(remover|downloader|generator|detector|checker|bypass|extractor|"
                 r"upscaler|enhancer|editor|converter|maker|watermark|removal|"
                 r"cleaner|swapper|transcriber|dubber|subtitler|extender)\b", re.I)


def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        return f"__ERR__{type(e).__name__}: {str(e)[:60]}"


def rss_items(body):
    """RSS/Atom 按条目比，不能按文本行比。
    2026-11-15 踩过：openai_news 是 RSS，整页重排后按行 diff 报了 1038 条「新行」，
    列出来全是 gpt-4-api-general-availability 这种老文章。
    返回 [{"id","title","date"}]；不是 feed 返回 None。"""
    import xml.etree.ElementTree as ET
    head = body.lstrip()[:200].lower()
    if not (head.startswith("<?xml") or "<rss" in head or "<feed" in head):
        return None
    try:
        root = ET.fromstring(body)
    except Exception:
        return None
    out = []
    for tag in (".//item", ".//{http://www.w3.org/2005/Atom}entry"):
        for it in root.findall(tag):
            def txt(*names):
                for n in names:
                    el = it.find(n)
                    if el is not None and (el.text or "").strip():
                        return el.text.strip()
                return ""
            link = txt("link", "{http://www.w3.org/2005/Atom}link")
            if not link:
                el = it.find("{http://www.w3.org/2005/Atom}link")
                link = (el.get("href") if el is not None else "") or ""
            title = txt("title", "{http://www.w3.org/2005/Atom}title")
            date = txt("pubDate", "published", "updated", "{http://www.w3.org/2005/Atom}updated")
            out.append({"id": link or title, "title": title, "date": date[:16]})
    return out or None


def lines_of(html):
    """粗提取：去标签、去脚本、留有内容的行。不追求精确，只求 diff 稳定。"""
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", "\n", text)
    out = []
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        if 8 <= len(line) <= 200:
            out.append(line)
    return out


# API 参考行不是产品信号。2026-12-05 和 12-09 两次都是这个：
# `PUT /v1/workspace/...`、`GET /v1/workspace/members/...` 被「政策」吃掉。
API_REF = re.compile(r"\b(GET|PUT|POST|PATCH|DELETE)\s+/v\d/|api-reference", re.I)


def kind(line):
    """这行属于三类里的哪一类。都不属于返回 None（直接忽略）。"""
    if API_REF.search(line):
        return None
    if RESTRICT.search(line):
        return "限制"
    if SHIP.search(line):
        return "上线/下线"
    if POLICY.search(line):
        return "政策"
    return None


def names_in(line):
    """这一行里可能是新东西的名字。

    两条过滤都是 2026-11-19 的实测：
      1. 日期不是名字（RSS 的日期前缀被 CAP_NAME 抽成了 nov 2026 / oct 27）
      2. 整页正文里以全小写出现过的词是散文词（security / building / government / describe）
    带数字的名字（seedance 2.5）不受第 2 条约束 —— 版本号本身就是信号。
    """
    out = set()
    for m in TECH.finditer(line):
        out.add(m.group(0).strip().lower())
    for m in CAP_NAME.finditer(line):
        n = m.group(1).strip()
        # 句首动词不是名字的一部分（`Get Seedance 2.5` → `Seedance 2.5`）。
        # 2026-12-09 抽出过 `get seedance 2.5`，补全两次都查不到，白占一个探针名额。
        while n.split() and n.split()[0].lower() in LEAD_VERB:
            n = " ".join(n.split()[1:])
        if len(n) < 4:
            continue
        low = n.lower()
        if len(n) < 4 or low in STOP or MONTH.match(low):
            continue
        if not any(c.isdigit() for c in n) and all(w in LOWERED for w in low.split()):
            continue
        out.add(low)
    return {n for n in out if not any(w in STOP for w in n.split())}


def suggest(q, retry=True):
    """Google 补全，免费。返回建议列表；查不到返回 None（不是空列表）。

    2026-11-19 踩过：suno 有一次静默返回空，下一分钟同一个查询就有 4 条。
    静默的空跟「真的没需求」长得一模一样，是最危险的失败模式。
    所以空结果和异常都重试一次，仍然失败就返回 None，由调用方标成「查不到」。
    """
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": "us", "q": q})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        hits = [str(s).lower() for s in (data[1] or [])][:10]
    except Exception:
        hits = []
    if not hits and retry:
        time.sleep(1.2)
        return suggest(q, retry=False)
    return hits or None


def watchlist():
    """watchlist.txt：不想让它们掉出 21 天窗口的名字，每次必探。"""
    f = HERE / "watchlist.txt"
    if not f.exists():
        return []
    return [l.strip().lower() for l in f.read_text().splitlines()
            if l.strip() and not l.startswith("#")]


def denylist():
    """denylist.txt：验过并否掉的词。

    2026-11-20 之前只有 trendroot.py 读它，所以 monitor 每晚还在往报告里
    列 `kling watermark remover`、还建议去 judge —— 一个已经判死的词。
    """
    f = HERE / "denylist.txt"
    if not f.exists():
        return set()
    return {l.strip().lower() for l in f.read_text().splitlines()
            if l.strip() and not l.startswith("#")}


def denied(word, deny):
    """这条补全是不是已经被否掉的那个词。

    同一个需求有很多写法：`kling watermark remover free`、`kling ai watermark remover`、
    `kling-video-watermark remover-enhancer`。只按整条相等会把它们全放过去。
    所以两边都去掉 ai、把连字符当空格，再看 deny 词的每个词是否按顺序出现。
    """
    tokens = [t for t in word.replace("-", " ").split() if t != "ai"]
    for d in deny:
        needles = [t for t in d.replace("-", " ").split() if t != "ai"]
        if not needles:
            continue
        i = 0
        for t in tokens:
            if i < len(needles) and t == needles[i]:
                i += 1
        if i == len(needles):
            return True
    return False


def hn_feed(days=7):
    """最近 N 天的 Show HN / Ask HN，筛出「AI + 媒体」的。免费。

    Show HN 是「有人在做什么」，Ask HN 是「有人想要什么」——这一层要的是这两样，
    不是某个主题词。所以不设固定词，直接看 tag 的新帖。
    """
    out, seen_id = [], set()
    for tag in ("show_hn", "ask_hn"):
        url = "https://hn.algolia.com/api/v1/search_by_date?" + urllib.parse.urlencode({
            "tags": tag, "hitsPerPage": 1000,
            "numericFilters": f"created_at_i>{int(time.time()) - days * 86400}"})
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
                hits = json.loads(r.read()).get("hits") or []
        except Exception:
            continue
        for h in hits:
            title = str(h.get("title") or "")
            if not (AI.search(title) and MEDIA.search(title)):
                continue
            oid = str(h.get("objectID"))
            if oid in seen_id:
                continue
            seen_id.add(oid)
            out.append({"id": oid, "date": str(h.get("created_at"))[:10], "title": title,
                        "comments": h.get("num_comments") or 0,
                        "points": h.get("points") or 0})
    return out


# ---- 第五层：趋势相关查询（2026-11-21 加回）----
# 哥飞 SEO Agent 指出的缺口：这是产出新词最多的一条渠道，我们之前没有它。
# 但种子必须是「有量的大词根」，不是补全出来的长尾——2026-11-21 实测，
# 长尾（ai mugshot generator）在趋势里相关查询返回 0 条，对照词 synthid remover 返回 27 条。
# 上游限制：现取一次最多 8 个词根、每人每天最多 50 次。8 × $0.006 ≈ $0.05/天。
TREND_ROOTS = [
    "nano banana", "seedream", "seedance", "veo", "sora", "kling", "flux", "higgsfield",
    "elevenlabs", "suno", "midjourney", "runway", "pika", "luma", "hailuo", "minimax",
    "vidu", "wan", "imagen", "gemini", "claude", "grok", "llama", "qwen",
    "deepseek", "ideogram", "recraft", "krea", "lovart", "heygen", "synthesia", "descript",
    "invideo", "pictory", "photoroom", "remove bg", "canva", "figma", "perplexity", "replicate",
    "ai upscaler", "face swap", "ai dubbing", "ai voice clone", "ai avatar", "ai headshot",
    "ai yearbook", "ai resume", "ai website builder", "ai landing page", "ai podcast",
    "ai music", "ai video editor", "ai photo editor", "ai image editor", "ai video generator",
    "ai image generator", "ai song generator", "ai girl", "ai baby",
]
TREND_PER_DAY = 8            # 上游限 8 个词根/次，8 × $0.006 ≈ $0.05/天
TREND_CHECK = 4              # 每天只对前 4 个新词做 12 个月确认，$0.006/词
TREND_STATE = HERE / "trend-roots.json"
# 补全里出现这些，说明已经形成工具需求（哥飞：组合里至少要有 1 个工具词）
TOOLWORD = re.compile(r"\b(generator|maker|template|free|how to|editor|downloader|api)\b", re.I)
# 词根撞车：kling / runway / flux / sora 这些既是模型名，也是英文姓氏、综艺名、普通单词。
# 查 `kling` 的上升词会返回 `travis kling`（人名）、查 runway 会返回 `rupaul project runway`（综艺）。
# 判据：既没有版本号、也没有工具词、也没有别的 AI 词，就不是模型相关的查询。
AITERM = re.compile(r"\b(ai|gpt|llm|prompt|image|video|photo|art|model)\b", re.I)
# 已知模型/厂商名，用来判断「这条上升词是不是在说模型」
KNOWN_MODELS = {"midjourney", "runway", "pika", "luma", "hailuo", "minimax", "vidu", "wan",
                "imagen", "gemini", "claude", "grok", "llama", "qwen", "deepseek", "ideogram",
                "recraft", "krea", "lovart", "heygen", "synthesia", "descript", "invideo",
                "pictory", "photoroom", "canva", "figma", "perplexity", "replicate", "flux",
                "sora", "veo", "kling", "seedance", "seedream", "higgsfield", "elevenlabs",
                "suno", "nano", "banana", "happywan", "praxis"}


def modelish(word, root=""):
    """这条上升词像不像在说模型，而不是人名/综艺/普通词组。

    词根本身不算数（`travis kling` 里的 kling 就是词根，挡掉）；
    但出现**别的**已知模型名就算（`happywan higgsfield` 保留）。
    """
    if re.search(r"\d", word):
        return True
    if TOOLWORD.search(word) or AITERM.search(word):
        return True
    mine = set(root.split())
    return any(t in KNOWN_MODELS and t not in mine for t in word.split())
# 上升词里的噪声，2026-11-21 首跑实测：服务状态、股价、官司、招聘、百科混进来一大半
TREND_NOISE = re.compile(
    r"\b(status|down|outage|not working|login|sign in|app store|stock|share price|"
    r"earnings|ipo|valuation|market cap|lawsuit|sue|sued|settlement|copyright|"
    r"court|trial|jobs|salary|hiring|wiki|wikipedia|meaning|definition|reddit|review|"
    r"xrp|bitcoin|crypto|price prediction|forecast|exchange rate|alternative|vs|"
    r"libre|como|mi |del |para |por |gratis|descargar)\b", re.I)


def trend_candidates(today):
    """今天的 8 个词根 → 趋势「相关查询 → 上升最快」。付费，$0.006/词根。

    状态文件存两样：轮转游标（8 个/天，8 天转完 60 个）和已处理词（去重表——
    不设去重表的话，同一批词天天重复走完整条链路）。
    """
    sys.path.insert(0, str(HERE.parent))
    from radar import goanyapi
    st = json.loads(TREND_STATE.read_text()) if TREND_STATE.exists() else {}
    cursor = int(st.get("cursor") or 0)
    done = set(st.get("done") or [])
    n = len(TREND_ROOTS)
    seeds = [TREND_ROOTS[(cursor + k) % n] for k in range(TREND_PER_DAY)]
    out, cost, fresh_done = [], 0, list(done)
    for root in seeds:
        try:
            rq, c = goanyapi.related_queries(root, geo="US", window="now 7-d")
        except Exception as e:
            print(f"    {root}: 趋势查询失败 {str(e)[:50]}")
            continue
        cost += c
        for i, w in enumerate(rq.get("rising") or []):
            if w in done or not w.isascii():
                continue
            if not (2 <= len(w.split()) <= 5):
                continue
            if TREND_NOISE.search(w) or not re.fullmatch(r"[a-z0-9 &'.-]+", w):
                continue
            if not modelish(w, root):
                continue
            if any(o["word"] == w for o in out):      # 同一个词从几个根里出来，只留第一条
                continue
            out.append({"root": root, "word": w, "rank": i + 1})
            fresh_done.append(w)
    st["cursor"] = (cursor + TREND_PER_DAY) % n
    st["done"] = fresh_done[-3000:]
    TREND_STATE.write_text(json.dumps(st, ensure_ascii=False))
    return out, cost


def trend_cached(today):
    """今天已经付过费的趋势结果。有就复用，同一天重跑不再花钱。

    2026-12-13 教训：那天第五层 $0.072 花完才崩在第六层，报告一个字没写，
    修完只能再花 $0.072 重跑。付费层的结果必须当场落盘，再谈后面的事。
    """
    st = json.loads(TREND_STATE.read_text()) if TREND_STATE.exists() else {}
    c = st.get("cache") or {}
    return c.get("rows") if c.get("date") == today.isoformat() else None


def trend_save(today, rows):
    """付费层刚算完的结果立刻写盘——后面任何一步崩了，钱都还是这些结果。"""
    st = json.loads(TREND_STATE.read_text()) if TREND_STATE.exists() else {}
    st["cache"] = {"date": today.isoformat(), "rows": rows}
    TREND_STATE.write_text(json.dumps(st, ensure_ascii=False))


def trend_when(word):
    """12 个月曲线判「新不新」：第一次有热度的日期，和之前是不是接近 0。付费，$0.006/词。"""
    sys.path.insert(0, str(HERE.parent))
    from radar import goanyapi
    try:
        series, cost = goanyapi.daily_series(word, geo="US", window="today 12-m")
    except Exception as e:
        return None, 0, str(e)[:40]
    pts = [(d, v) for d, v in series if v > 0]
    if not pts:
        return {"first": None, "peak": 0, "new": None}, cost, ""
    first, peak = pts[0][0], max(v for _, v in pts)
    return {"first": first.isoformat(), "peak": peak, "new": len(series) > 0 and
            first > series[0][0]}, cost, ""


def grade(word):
    """补全分级（免费）：裸词进没进补全 + 有几个工具词组合。

    哥飞 2026-11-21：原来那条「6 个组合里出现 ≥3 个」两个方向都错——
    真新词凑不满，大词全中。硬判据改成裸词进补全，组合只做分级。
    """
    hits = suggest(word + " ") or []
    bare = any(h == word for h in hits)
    combos = [h for h in hits if TOOLWORD.search(h)]
    return bare, combos


# ---- 第六层：热点内容 × 编辑模板 ----
# 2026-12-11 从 pippit.ai 的流量结构反推出来的。它排名词 57k、月自然流量 60k，
# 靠的不是 `ai dance generator` 这类 AI 工具词，是一堆 /templates/<slug> 页面：
#   san valentine memes / scary dog meme / goofy ahh cat / malachi barton wallpaper
#     / half screen filter / avengers doomsday capcut template
# 也就是说赢家的打法是：热点内容（新电影、新角色、新梗）× 编辑模板。
#
# 这个层反过来用：先接当日热搜（文化项），再用补全验证「它有没有长出模板类需求」。
# 两边都免费。实测有区分度：avengers doomsday 出 capcut template，jonas brothers 不出。
TRENDING_URL = "https://trends.google.com/trending/rss?geo="
# 人们想对热点内容做什么
# 形状决定「这层会找出什么样的词」。2026-12-12 实测四种：
#   wallpaper  强且稳定（bam adebayo / malachi barton / avengers doomsday 都出）
#   meme       强，且会出工具形（avengers doomsday meme → meme generator / meme maker）
#   style      出的是明星穿搭风格，不是产品词
#   edit/capcut 要原片剪辑，版权在片方手里，CapCut 自己也发官方模板
# 现在只留前两个，理由：先找到需求，别让模板限制判断。
TEMPLATE_SUFFIXES = ("wallpaper", "meme")
# 模板补全里的噪声：办公/票务/法律广告，不是内容需求
TEMPLATE_NOISE = re.compile(r"\b(ticket|resume|cv|powerpoint|slides|dissertation|invoice|"
                            r"invitation|calendar|business card|ppt|excel|word doc|presentation|"
                            r"attorney|lawyer|insurance)\b", re.I)
# 单个单词的热搜太歧义（duke 既是大学、也是摩托、也卖滤芯），后面的补全全是噪声。
# 要求至少两个词：avengers doomsday / jonas brothers 这种。
MIN_TREND_WORDS = 2


def trending_names(geo: str = "US"):
    """当日热搜（免费、无鉴权、分钟级）。只取标题，判断交给补全。"""
    try:
        with urllib.request.urlopen(urllib.request.Request(
                TRENDING_URL + geo, headers=UA), timeout=25) as r:
            root = ET.fromstring(r.read())
    except Exception:
        return []
    out = []
    for it in root.findall(".//item"):
        n = (it.findtext("title") or "").strip().lower()
        if n and len(n.split()) >= MIN_TREND_WORDS:
            out.append(n)
    return out


# 热搜标题常带修饰（`tulsa king episode 9` / `avengers doomsday disney+ special`）。
# 不能简单取前 N 个词：`los angeles dodgers` 取两词会变成 `los angeles`，
# 撞出一堆无关的 `los angeles style`。所以只剥掉尾部这些修饰词。
TITLE_TAIL = re.compile(r"\s+(episode\s*\d+|season\s*\d+|\d+|vs\..*|highlights?|live|"
                        r"disney\+ special|special|finale|trailer|recap)$", re.I)


def core_names(title):
    """把热搜标题尾部的修饰剥掉；剥不动就用全串。"""
    out, t = [], title
    while True:
        stripped = TITLE_TAIL.sub("", t).strip()
        if stripped == t or len(stripped.split()) < 2:
            break
        t = stripped
        out.append(t)
    out.append(title)
    return [n for i, n in enumerate(out) if n not in out[:i]]


def template_demand(name):
    """这个热点有没有 wallpaper / meme 需求。返回命中的补全短语。

    判据不是「有返回」——查 `<名字> wallpaper` 时谷歌可能返回 `<名字> images` 这种
    跟 wallpaper 无关的补全（alec baldwin 就是这样）。所以要求补全里真的含那个词。
    """
    out = []
    for nm in core_names(name):
        if out:
            break
        for suf in TEMPLATE_SUFFIXES:
            for h in suggest(f"{nm} {suf}") or []:
                if not h.startswith(nm) or suf not in h:
                    continue
                if TEMPLATE_NOISE.search(h):
                    continue
                if h not in out and len(out) < 4:
                    out.append(h)
            time.sleep(0.25)
    return out


# 每个名字撞哪几问。空串 = `<名字> `（人们在这个名字后面加什么）。
PROBE_ASKS = ("", "prompt")

# 2026-11-20 换靶子：去水印整族不再进候选。README 的「否掉的方向」里早就写着
# 「去水印（视频/音频）——免费额度用户不愿付费；音频感知水印做不了；大词被大站内页占满」，
# 但补全的第二问固定是 `<名字> watermark`，于是管线每天在找自己已经否掉的东西。
DEAD = {"watermark", "watermarking"}
# 问法本身带的词，不能算「这条补全说了什么」
HINT_WORDS = {"ai", "generator", "free", "online", "pro"}


def worthwhile(word, name):
    """这条补全值不值得看。

    1. 带 watermark 的是去水印方向，已否，直接不看。
    2. 去掉名字、去掉问法自带的词，还剩不下东西，就是空转——
       任何名字 + generator 都会撞出 `<名字> generator`，那不是需求，是问法的回声。
    """
    toks = word.replace("-", " ").split()
    if DEAD & set(toks):
        return False
    return bool([t for t in toks if t not in name.split() and t not in HINT_WORDS])


def probe(name):
    """撞三次补全：`<名字> `、`<名字> generator`、`<名字> free`。

    2026-11-20 实测（kling / veo / seedance / nano banana / flux / suno）：
    只问 `<名字> ` 十条里只有 0–1 条是动作词，前十条全是品牌、价格、官网；
    问 `<名字> generator` 能出 8–10 条，而且散得开
    （kling prompt generator / nano banana video generator free / suno song generator）；
    问 `<名字> free` 出价格驱动的需求。

    原来第二问固定是 `<名字> watermark` —— 那是把整条管线锁死在去水印上，
    而水印这个方向已经判死（synthid / c2pa / kling 三个词都是 ✗）。
    """
    out, failed = [], 0
    for a in PROBE_ASKS:
        q = name + " " if not a else f"{name} {a}"
        hits = suggest(q)
        if hits is None:
            failed += 1
            continue
        for h in hits:
            if h != name and h not in out:
                out.append(h)
        time.sleep(0.3)
    return (out, failed)


def probe_recent(recent, deny, today):
    """补全探针：只打最近 21 天的新名字。返回 [(名字, 标签, 可用补全)]。

    单独成函数是为了不在 main() 里提前 return —— 2026-12-13 之前这里是
    `if not recent: return`，一旦没有新名字，整个报告就不写了，而付费层
    （那时排在前面）的钱已经花了。空列表只代表「今天没查」，不代表出错。
    """
    if not recent:
        print("\n没有 21 天内的新名字，也没有观察名单，跳过补全。")
        return []
    print(f"\n=== 补全探针（{len(recent)} 个新名字，免费）===")
    hits_all = []
    for name, first in recent:
        label = "观察名单" if first == "watch" else f"{(today - dt.date.fromisoformat(first)).days} 天前首次见到"
        hits, failed = probe(name)
        use = [h for h in hits if USE.search(h) and not INFO.search(h)
               and not denied(h, deny) and worthwhile(h, name)]
        info = [h for h in hits if INFO.search(h)]
        if failed and not hits:
            print(f"\n  {name}  （{label}）**查不到（补全两次都失败，可能限流）**")
            time.sleep(0.5)
            continue
        if use:
            print(f"\n  {name}  （{label}）")
            for h in use[:8]:
                print(f"     → {h}")
            if info:
                print(f"     （另有 {len(info)} 条想了解的，跳过）")
            hits_all.append((name, label, use))
        else:
            print(f"\n  {name}  （{label}）没有可用的" if hits else f"\n  {name}  （{label}）补全里确实没有动作词")
        time.sleep(0.4)
    return hits_all


def main():
    sys.path.insert(0, str(HERE))
    from env import load
    load()
    reset = "--reset" in sys.argv
    probe_only = "--probe-only" in sys.argv
    today = dt.date.today()
    state = {} if reset or not STATE.exists() else json.loads(STATE.read_text())
    seen = state.get("_seen") or {}          # name -> first_seen (iso date)

    # ---------- 一、抓页面，挑三类信号 ----------
    findings = []                            # (source, kind, line)
    fresh_all = []                           # HN 新帖
    if not probe_only:
        print(f"抓 {len(FEEDS)} 个源\n")
        for src, url in FEEDS.items():
            body = fetch(url)
            if body.startswith("__ERR__"):
                print(f"  ✗ {src:16s} {body[7:]}")
                continue
            feed = rss_items(body)
            if feed is not None:                    # RSS：按条目 id 比
                for i in feed:
                    LOWERED.update(lower_words(i["title"]))
                ids = [i["id"] for i in feed]
                digest = hashlib.sha256("\n".join(ids).encode()).hexdigest()
                old = state.get(src) or {}
                known = set(old.get("ids") or [])
                fresh_ids = [i for i in feed if i["id"] not in known]
                if old.get("digest") == digest:
                    print(f"  · {src:16s} 无变化（{len(feed)} 条）")
                elif not old:
                    print(f"  + {src:16s} 首次抓取，基线 {len(feed)} 条")
                else:
                    ks = [(kind(i["title"]), i["title"], i["date"]) for i in fresh_ids]
                    ks = [k for k in ks if k[0]]
                    print(f"  ★ {src:16s} 新条目 {len(fresh_ids)} 条，三类信号 {len(ks)} 条")
                    findings += [(src, k, f"{d}  {t}") for k, t, d in ks]
                state[src] = {"digest": digest, "ids": ids}   # 不截断：feed 有 1387 条，截到 400 会让后 900 条永远算新
                continue

            page = lines_of(body)
            for l in page:
                LOWERED.update(lower_words(l))
            lines = [l for l in page
                     if DATED.search(l) or NEEDY.search(l) or TECH.search(l)]
            digest = hashlib.sha256("\n".join(lines).encode()).hexdigest()
            old = state.get(src) or {}
            fresh = [l for l in lines if l not in set(old.get("lines") or [])]
            if old.get("digest") == digest:
                print(f"  · {src:16s} 无变化（{len(lines)} 行）")
            elif not old:
                print(f"  + {src:16s} 首次抓取，基线 {len(lines)} 行")
            else:
                ks = [(kind(l), l) for l in fresh]
                ks = [(k, l) for k, l in ks if k]
                print(f"  ★ {src:16s} 变了：{len(fresh)} 条新行，其中三类信号 {len(ks)} 条")
                findings += [(src, k, l) for k, l in ks]
            state[src] = {"digest": digest, "lines": lines[:800]}

        # 新名字：只记「第一次见到是哪天」
        new_names = []
        for _, _, line in findings:
            for n in names_in(line):
                if n not in seen:
                    seen[n] = today.isoformat()
                    new_names.append(n)
        state["_seen"] = seen
        STATE.write_text(json.dumps(state, ensure_ascii=False))

        # ---------- 二、报三类信号 ----------
        if findings:
            print("\n=== 三类信号 ===")
            for label in ("限制", "上线/下线", "政策"):
                rows = [(s, l) for s, k, l in findings if k == label]
                if not rows:
                    continue
                print(f"\n【{label}】{len(rows)} 条")
                for s, l in rows[:10]:
                    print(f"   [{s}] {l[:110]}")
        else:
            print("\n没有新信号。")
    else:
        STATE.write_text(json.dumps(state, ensure_ascii=False))

    # ---------- 三、HN：原因信号 ----------
    # 2026-11-14 实测：synthid 在 HN 上 2026-05-19 就有 180 条评论的帖子，
    # 而 synthidremover.com 到 08-14 才注册，我们到 11-14 才从搜索信号里看见。
    # HN 是「水在涨」，搜索是「已经淹了」。
    if not probe_only:
        print("\n=== HN（Show / Ask，最近 7 天，免费）===")
        seen_hn = set(state.get("_hn") or [])
        items = hn_feed()
        fresh = [i for i in items if i["id"] not in seen_hn]
        if fresh:
            print(f"   AI + 媒体，新 {len(fresh)} 条")
            for i in fresh[:12]:
                mark = "★" if TOOLLIKE.search(i["title"]) else " "
                print(f"    {mark} {i['date']}  {i['title'][:72]}  ({i['comments']}评)")
            fresh_all += fresh
        else:
            print("   没有新的。")
        seen_hn |= {i["id"] for i in items}
        state["_hn"] = sorted(seen_hn)
        STATE.write_text(json.dumps(state, ensure_ascii=False))

    # ---------- 热点内容 × 编辑模板（免费）----------
    hot_rows = []
    if not probe_only:
        print("\n=== 当日热搜 × 壁纸/梗图需求（免费）===")
        names = trending_names()
        print(f"   {len(names)} 条热搜")
        for n in names:
            hits = template_demand(n)
            if hits:
                hot_rows.append({"name": n, "hits": hits})
                print(f"   ★ {n}  →  {hits[0]}")
        if not hot_rows:
            print("   没有一个热搜长出模板需求。")

    # ---------- 四、补全探针：只打最近 21 天的新名字 ----------
    watch = watchlist()
    recent = [(n, d) for n, d in seen.items() if (today - dt.date.fromisoformat(d)).days <= 21]
    recent = sorted(recent, key=lambda x: x[1], reverse=True)[:10]
    for w in watch:                       # 观察名单排前面，永远探
        recent = [(w, "watch")] + [r for r in recent if r[0] != w]
    deny = denylist()
    hits_all = probe_recent(recent, deny, today)

    # ---------- 四、消费者动作（新）----------
    print("\n=== 消费者动作（问 `ai <动作> `，免费）===")
    cands = consumer(deny, today)
    free_ones = unclaimed(pick(cands)) if cands else []
    if not cands:
        print("   没有命中。")
    elif free_ones:
        print(f"   {len(cands)} 条命中。四个后缀都没人注册的：")
        for w in free_ones:
            print(f"     ★ {w}")
    else:
        print(f"   {len(cands)} 条命中，查了 {len(pick(cands))} 个，都有人注册域名。")

    # ---------- 五、给出该验哪些 ----------
    if hits_all:
        print("\n=== 补全命中的，交给 judge.py 验第一页 ===")
        for name, label, hits in hits_all:
            short = [h for h in hits if len(h.split()) <= 5]
            # 提示词类（prompt generator / prompt enhancer）排前面：
            # 「模型名 + generator」是官方免费入口的地盘，README 已否，别先送去验。
            short.sort(key=lambda h: 0 if "prompt" in h else 1)
            if short:
                print(f'   python3 radar-probe/judge.py "{short[0]}"   # {label}')
        print(f"\n   每个 $0.006。先验最新的那几个。")

    print("\n需要人工/浏览器看的：")
    for url, label, why in MANUAL:
        print(f"   {label:28s} {url}  （{why}）")

    # ---------- 趋势相关查询（付费，8 个词根/天）----------
    # 付费层原来排在免费层前面，是 2026-12-13 那个坑的一半：一旦后面崩了，
    # 钱已经花了、报告还没写。现在免费层全跑完才动钱包，算完立刻缓存（见 trend_save）。
    trend_rows = []
    if not probe_only:
        print("\n=== 趋势相关查询（8 个词根 × $0.006，7 天窗口，全球）===")
        trend_rows = None if reset else trend_cached(today)
        if trend_rows is not None:
            print(f"   复用今天已付过费的结果，{len(trend_rows)} 条，本次 $0")
        else:
            cands_t, c1 = trend_candidates(today)
            print(f"   命中上升词 {len(cands_t)} 条，花费 ${c1 / 1e6:.4f}")
            trend_rows = sorted(cands_t, key=lambda r: r["rank"])[:12]
            for r in trend_rows:
                bare, combos = grade(r["word"])
                r["bare"], r["combos"], r["samples"] = bare, len(combos), combos[:2]
            c2 = 0
            for r in trend_rows[:TREND_CHECK]:
                info, c, err = trend_when(r["word"])
                r["when"] = info or {}
                c2 += c
            print(f"   12 个月确认 {min(len(trend_rows), TREND_CHECK)} 个，花费 ${c2 / 1e6:.4f}")
            trend_save(today, trend_rows)      # 先落盘，再排序、再打印
            trend_rows.sort(key=lambda r: (-r.get("combos", 0), not r.get("bare"), r["rank"]))
        for r in trend_rows:
            w = r.get("when") or {}
            tag = "新" if w.get("new") else ("老" if w.get("first") else "无热度")
            print(f"   [{tag}] {'裸词✓' if r['bare'] else '裸词✗'} 组合{r['combos']}  "
                  f"{r['word'][:44]:44s} ← {r['root']} # {r['rank']}")
        if trend_rows:
            print("   队列（人工 10 分钟看一遍）：")
            for r in trend_rows[:5]:
                print(f"     · {r['word']}")

    # ---------- 六、落成文件，供人逐条标注 ----------
    OUT.mkdir(exist_ok=True)
    md = [f"# {today} monitor", "",
          "六层输入：大厂 changelog · HN · Google 补全 · 消费者动作 · 趋势相关查询 · 热点×壁纸/梗图。",
          "只有第五层（趋势相关查询）花钱，约 $0.072/天，其余全免费。", "",
          "在最后一列写 **Y**（值得做）/ **N**（不行）。", ""]
    md += ["## 一、大厂 changelog 的三类信号", ""]
    if findings:
        for label in ("限制", "上线/下线", "政策"):
            rows = [(s_, l) for s_, k, l in findings if k == label]
            if not rows:
                continue
            md += [f"### {label}　{len(rows)} 条", "", "| 来源 | 内容 | 你的标注 |", "|---|---|---|"]
            for s_, l in rows[:20]:
                md.append(f"| {s_} | {l[:100]} |  |")
            md.append("")
    else:
        md += ["今天没有新的三类信号。", ""]

    md += ["## 二、HN 新帖", "",
           "标题前面带 ★ 的，是有人在动手做东西（Show HN / 求工具 / 动手改）", ""]
    if fresh_all:
        md += ["| | 日期 | 标题 | 评论 | 你的标注 |", "|---|---|---|---|---|"]
        for i in fresh_all[:20]:
            mark = "★" if TOOLLIKE.search(i["title"]) else ""
            md.append(f"| {mark} | {i['date']} | {i['title'][:80]} | {i['comments']} |  |")
    else:
        md.append("今天没有新帖。")
    md.append("")

    md += ["## 三、Google 补全命中", "",
           "`<名字> ` 后面的补全，就是人们在后面加什么。带 remover/generator/checker 的是「想用」。", ""]
    if hits_all:
        for name, label, hits in hits_all:
            md += [f"### {name}（{label}）", ""]
            for h in hits[:10]:
                md.append(f"- `{h}`")
            md.append("")
    else:
        md += ["没有命中。", ""]

    md += ["## 六、热点内容 × 壁纸/梗图", "",
           "当日热搜（`trends.google.com/trending/rss`）× 补全验证「有没有 wallpaper / meme 需求」。全免费。", ""]
    if hot_rows:
        md += ["| 热搜 | 命中的补全 |", "|---|---|"]
        for r in hot_rows:
            md.append(f"| **{r['name']}** | {' / '.join(f'`{h}`' for h in r['hits'][:4])} |")
        md += ["", "这些是文化热点，不是 AI 工具词。形状是「照着这个感觉生成我自己的」，"
                   "不碰「剪别人的素材」——后者要原片，版权在片方手里。"]
    else:
        md += ["今天没有热搜长出模板需求。"]
    md.append("")

    md += ["## 五、趋势相关查询（新词队列）", "",
           "8 个大词根 → 谷歌趋势「相关查询 → 上升最快」→ 裸词进补全 + 工具词组合分级 → 12 个月确认出现时间。", ""]
    if trend_rows:
        md += ["| 判 | 裸词 | 组合 | 词 | 词根 |", "|---|---|---|---|---|"]
        for r in trend_rows:
            w = r.get("when") or {}
            tag = "新" if w.get("new") else ("老" if w.get("first") else "无热度")
            md.append(f"| {tag} | {'✓' if r['bare'] else '✗'} | {r['combos']} | `{r['word']}` | {r['root']} |")
        md += ["", "**这是队列，不是结论。** 每天人看 10 分钟，挑 5 个以内的进 judge。"]
    else:
        md += ["今天没有上升词。"]
    md.append("")

    md += ["## 四、消费者动作", "",
           "问 `ai <动作> `，看人们想让 AI 对照片/视频做什么。这是模板能直接接的形态。", ""]
    if not cands:
        md += ["没有命中。", ""]
    else:
        md += [f"命中 {len(cands)} 条。下面是四个后缀（.com/.ai/.io/.app）都没人注册的：", ""]
        if free_ones:
            for w in free_ones:
                md.append(f"- **`{w}`**")
        else:
            md.append("没有——查过的都有注册了域名。")
        md += ["", "域名空不等于没人做（kling 就是域名全空、首页满的），它只是必要条件。"]

    # 各层跑的顺序是六 → 五 → 四（免费的先跑、付费的排在后面，省得白花钱），
    # 但人读的顺序得一、二、三、四、五、六。落盘前按编号重排。
    num = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6}
    head, blocks = [], []
    for line in md:
        if line.startswith("## "):
            blocks.append([line])
        elif blocks:
            blocks[-1].append(line)
        else:
            head.append(line)
    blocks.sort(key=lambda b: num.get(b[0][3], 9))
    md = head + [line for b in blocks for line in b]

    (OUT / f"{today}.md").write_text("\n".join(md) + "\n")
    print(f"\n报告：{OUT / f'{today}.md'}")


if __name__ == "__main__":
    main()
