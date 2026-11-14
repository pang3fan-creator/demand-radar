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
  python3 local/radar-probe/monitor.py              # 抓一轮，报三类信号 + 补全命中
  python3 local/radar-probe/monitor.py --reset      # 清基线，下次全部当新的
  python3 local/radar-probe/monitor.py --probe-only # 不抓页面，只拿已知新名字撞补全
"""
import datetime as dt
import hashlib
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "monitor-state.json"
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
# 这些是页面模板词，不是名字
STOP = {"the", "this", "that", "with", "from", "your", "more", "read", "view", "learn",
        "new", "now", "available", "introducing", "release", "notes", "changelog", "api",
        "docs", "blog", "news", "model", "models", "image", "images", "video", "videos",
        "free", "paid", "beta", "preview", "update", "updates", "fixed", "fixes"}

# HN：原因信号。2026-11-14 实测比域名注册早三个月，比搜索信号早六个月。
# 只留「AI 水印/溯源」这一个语义场。
# provenance / drm / reverse engineer 实测太泛：会捞到 Rust 指针溯源、Linux DRM 内核模块、
# 「反向工程微生物」这类完全无关的帖子，噪声比信号多。
HN_TERMS = ["synthid", "c2pa", "content credentials", "watermark", "watermarking"]
# 标题带这些的，是有人在动手做东西（不是围观）
TOOLLIKE = re.compile(r"\b(remove|remover|removal|bypass|strip|tool|how to|show hn|"
                      r"launch|built|release|detector|checker)\b", re.I)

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


def kind(line):
    """这行属于三类里的哪一类。都不属于返回 None（直接忽略）。"""
    if RESTRICT.search(line):
        return "限制"
    if SHIP.search(line):
        return "上线/下线"
    if POLICY.search(line):
        return "政策"
    return None


def names_in(line):
    """这一行里可能是新东西的名字。"""
    out = set()
    for m in TECH.finditer(line):
        out.add(m.group(0).strip().lower())
    for m in CAP_NAME.finditer(line):
        n = m.group(1).strip()
        if n.lower() in STOP or len(n) < 4:
            continue
        out.add(n.lower())
    return {n for n in out if not any(w in STOP for w in n.split())}


def suggest(q):
    """Google 补全，免费。返回建议列表。"""
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": "us", "q": q})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        return [str(s).lower() for s in (data[1] or [])][:10]
    except Exception:
        return []


def watchlist():
    """watchlist.txt：不想让它们掉出 21 天窗口的名字，每次必探。"""
    f = HERE / "watchlist.txt"
    if not f.exists():
        return []
    return [l.strip().lower() for l in f.read_text().splitlines()
            if l.strip() and not l.startswith("#")]


def hn(term, days=30):
    """HN Algolia 搜索，免费。引用查询 + 客户端再按词边界筛一遍——
    不筛的话 synthid 会匹配到 synth / synthetic，c2pa 会匹配到一堆无关新闻。"""
    url = "https://hn.algolia.com/api/v1/search_by_date?" + urllib.parse.urlencode({
        "query": f'"{term}"', "tags": "story", "hitsPerPage": 50,
        "numericFilters": f"created_at_i>{int(time.time()) - days * 86400}"})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
            hits = json.loads(r.read()).get("hits") or []
    except Exception:
        return []
    pat = re.compile(r"\b" + re.escape(term) + r"\b", re.I)
    out = []
    for h in hits:
        title = str(h.get("title") or "")
        if not pat.search(title):
            continue
        out.append({"id": str(h.get("objectID")), "date": str(h.get("created_at"))[:10],
                    "title": title, "comments": h.get("num_comments") or 0,
                    "points": h.get("points") or 0})
    return out


def probe(name):
    """一个名字撞一次补全：`<名字> ` 返回的就是人们在后面加什么。"""
    hits = suggest(name + " ")
    if not hits:
        return []
    return [h for h in hits if h != name]


def main():
    reset = "--reset" in sys.argv
    probe_only = "--probe-only" in sys.argv
    today = dt.date.today()
    state = {} if reset or not STATE.exists() else json.loads(STATE.read_text())
    seen = state.get("_seen") or {}          # name -> first_seen (iso date)

    # ---------- 一、抓页面，挑三类信号 ----------
    findings = []                            # (source, kind, line)
    if not probe_only:
        print(f"抓 {len(FEEDS)} 个源\n")
        for src, url in FEEDS.items():
            body = fetch(url)
            if body.startswith("__ERR__"):
                print(f"  ✗ {src:16s} {body[7:]}")
                continue
            lines = [l for l in lines_of(body)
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
    hn_terms = []
    if not probe_only:
        hn_terms = HN_TERMS + watchlist()
        print(f"\n=== HN（{len(hn_terms)} 个词，免费）===")
        seen_hn = set(state.get("_hn") or [])
        fresh_all = []
        for term in hn_terms:
            items = hn(term)
            fresh = [i for i in items if i["id"] not in seen_hn]
            if fresh:
                print(f"\n   \"{term}\" 新 {len(fresh)} 条")
                for i in fresh[:6]:
                    mark = "★" if TOOLLIKE.search(i["title"]) else " "
                    print(f"    {mark} {i['date']}  {i['title'][:70]}  ({i['comments']}评)")
                fresh_all += fresh
            seen_hn |= {i["id"] for i in items}
        state["_hn"] = sorted(seen_hn)
        STATE.write_text(json.dumps(state, ensure_ascii=False))
        if not fresh_all:
            print("   没有新帖子。")

    # ---------- 四、补全探针：只打最近 21 天的新名字 ----------
    watch = watchlist()
    recent = [(n, d) for n, d in seen.items() if (today - dt.date.fromisoformat(d)).days <= 21]
    recent = sorted(recent, key=lambda x: x[1], reverse=True)[:10]
    for w in watch:                       # 观察名单排前面，永远探
        recent = [(w, "watch")] + [r for r in recent if r[0] != w]
    if not recent:
        print("\n没有 21 天内的新名字，也没有观察名单，跳过补全。")
        return

    print(f"\n=== 补全探针（{len(recent)} 个新名字，免费）===")
    hits_all = []
    for name, first in recent:
        label = "观察名单" if first == "watch" else f"{(today - dt.date.fromisoformat(first)).days} 天前首次见到"
        hits = probe(name)
        use = [h for h in hits if USE.search(h) and not INFO.search(h)]
        info = [h for h in hits if INFO.search(h)]
        if use:
            print(f"\n  {name}  （{label}）")
            for h in use[:8]:
                print(f"     → {h}")
            if info:
                print(f"     （另有 {len(info)} 条想了解的，跳过）")
            hits_all.append((name, label, use))
        else:
            print(f"\n  {name}  （{label}）没有可用的" if hits else f"\n  {name}  （{label}）补全里没有东西")
        time.sleep(0.4)

    # ---------- 五、给出该验哪些 ----------
    if hits_all:
        print("\n=== 补全命中的，交给 judge.py 验第一页 ===")
        for name, label, hits in hits_all:
            short = [h for h in hits if len(h.split()) <= 5]
            if short:
                print(f'   python3 local/radar-probe/judge.py "{short[0]}"   # {label}')
        print(f"\n   每个 $0.006。先验最新的那几个。")

    print("\n需要人工/浏览器看的：")
    for url, label, why in MANUAL:
        print(f"   {label:28s} {url}  （{why}）")


if __name__ == "__main__":
    main()
