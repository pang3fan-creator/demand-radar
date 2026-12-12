"""拿到一个词，三十秒告诉你值不值得做。

你看到一个梗，丢给我，我跑这个。

查四件事：
  1. 补全里有没有人在搜它（免费，最直接的需求证据）
  2. 首页有几个同类工具站（$0.002，有没有人已经做了）
  3. `<词>.com` 有没有被注册（免费 RDAP，有人下注了没有）
  4. 这东西用我们的模板做得出来吗（看词形）

用法:
  python3 radar-probe/judge.py "dame hombro"
  python3 radar-probe/judge.py "knight cat" "ai hug video"
  python3 radar-probe/judge.py --raw "kling watermark remover"   # 原词直接查，不加前后缀
"""
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
SAME = re.compile(r"\b(generate|generator|make|maker|create|turn|convert|animate|ai)\b", re.I)
MEDIA = re.compile(r"\b(video|videos|photo|photos|image|images|picture|dance|face|clip|reel|avatar)\b", re.I)

# 动作词结尾 / 品牌名：这已经是一个完整的查询形，再加 ai 前后缀只会把词搜歪。
# 2026-11-19 踩过：elevenlabs watermark remover 被查成 `ai elevenlabs watermark remover`，
# 返回 0 条，把一个真需求读成空位。
TAIL = re.compile(r"\b(remover|removal|detector|checker|downloader|generator|editor|extractor|"
                  r"upscaler|enhancer|swapper|transcriber|dubber|subtitler|blocker|maker|"
                  r"converter|cleaner|wallpaper|wallpapers|meme|memes|pfp|background|poster)\b",
                  re.I)
BRAND = re.compile(r"\b(synthid|c2pa|nano banana|seedance|seedream|kling|veo|sora|grok|flux|"
                   r"midjourney|higgsfield|runway|gemini|claude|chatgpt|gpt|llama|qwen|deepseek|"
                   r"imagen|whisper|elevenlabs|suno|heygen|ideogram|pika|luma|hailuo|minimax|"
                   r"vidu|krea|lovart|invideo|pictory)\b", re.I)


def queries_for(word, raw=False):
    """这个词该查哪几个 query。

    老逻辑只判「词里有没有 ai」，其余一律加 `ai` 前缀 + `ai generator` 后缀。
    品牌 + 动作形的词被这一条搜歪，所以现在三种情况都原样查：
    已经带 ai 的、以动作词结尾的、含品牌名的。
    """
    if raw or re.search(r"\bai\b", word, re.I) or TAIL.search(word) or BRAND.search(word):
        return [word]
    return [f"ai {word}", f"{word} ai generator"]


def suggest(q):
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": "us", "q": q})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12) as r:
            return [s.strip() for s in json.loads(r.read().decode("utf-8", "replace"))[1]]
    except Exception:
        return []


def demand(word):
    """有人在搜吗。四个方向都查，任一命中就算有。"""
    out = {}
    for label, q in (("ai + 词", f"ai {word}"), ("词 + ai", f"{word} ai"),
                     ("词 + video", f"{word} video"), ("词 + 单独", word)):
        got = [s for s in suggest(q) if word.lower() in s.lower()]
        if got:
            out[label] = got[:4]
    return out


def serp(query, word, times=2):
    """查 3 次取并集。

    2026-11-07 实测：同一个词一分钟内查两次，同类站一次 0 个、一次 5 个——
    DataForSEO 的 live 结果每次落到不同分片。判「有没有人做」必须取并集，
    否则会把「已经有人做了」误判成「空位」。
    """
    sys.path.insert(0, str(HERE.parent))
    from radar import competition
    same, exact, top, totals = [], 0, "", []
    cost = 0
    all_rows = []
    for _ in range(times):
        try:
            page, c = competition.page_one(query, 2840, "en")
        except Exception as e:
            return None, cost, str(e)[:80]
        cost += c
        rows = page["results"]
        all_rows += rows
        totals.append(len(rows))
        exact = max(exact, sum(1 for r in rows if query.lower() in (r.get("title") or "").lower()))
        for r in rows:
            d0 = r.get("domain")
            if d0 and SAME.search(r.get("title") or "") and MEDIA.search(r.get("title") or "") and d0 not in same:
                same.append(d0)
        top = top or next((r["domain"] for r in rows if r["domain"]), "")
    return {"total": max(totals) if totals else 0, "same": same, "exact": exact, "top": top,
            "rows": all_rows}, cost, None


def domain_of(word):
    """查四个后缀。这类站常用 .ai / .io，只看 .com 会漏掉下注的人。"""
    sys.path.insert(0, str(HERE.parent))
    from radar import page_age
    slug = re.sub(r"[^a-z0-9]", "", word.lower())
    out = []
    for tld in ("com", "ai", "io", "app"):
        d = f"{slug}.{tld}"
        try:
            born, status = page_age.ask(d)
            out.append((d, born if status == "ok" else "空着"))
        except Exception:
            out.append((d, "查不到"))
    return out


AI_TOOL = re.compile(r"\b(ai|generator|maker|generate|create|text to|photo to|image to)\b", re.I)
MEDIA2 = re.compile(r"\b(dance|video|photo|image|picture|clip|avatar|headshot|portrait)\b", re.I)
# 工具站的特征：域名就是产品名（.ai/.io/.app），或标题里同时有 AI 和媒介词
TOOLDOM = re.compile(r"\.(ai|io|app)$", re.I)
PLATFORM = re.compile(r"(youtube|instagram|tiktok|facebook|reddit|pinterest|play\.google|apps\.apple|"
                      r"wikipedia|medium|linkedin|x\.com|twitter)", re.I)


def ai_tools(rows):
    """首页上有几个「AI 工具站」，不看它用哪个词。

    这是踩过的坑：`rap dance` 精确页 0、按关键词匹配的同类站 0，
    但首页其实是 supermaker / media.io / viggle / freebeat / twoshot / opus.pro ——
    全是 AI 舞蹈生成工具，只是标题写「AI Dance Generator」不写「rap dance」。
    判「这个品类挤不挤」要看工具站数量，不是关键词命中。
    """
    out = []
    for r in rows:
        t = r.get("title") or ""
        d = r.get("domain") or ""
        if not d:
            continue
        if PLATFORM.search(d):
            continue
        looks_tool = TOOLDOM.search(d) or (AI_TOOL.search(t) and MEDIA2.search(t))
        if looks_tool and d not in out:
            out.append(d)
    return out


def rivals(domains, days=90):
    """真有几个人在为这个梗建站。

    不能只数「同类工具站」——dame hombro 首页有 9 个，但 7 个是老工具站
    （vismuse 234 天、pet.video 306 天），它们没为这个梗做页面。
    只有域名注册时间接近梗出现时间的，才是真的在抢位。
    """
    import datetime as dt
    sys.path.insert(0, str(HERE.parent))
    from radar import page_age
    today = dt.date.today()
    fresh, old = [], 0
    for d in domains[:10]:
        try:
            born, status = page_age.ask(d)
        except Exception:
            continue
        if status != "ok" or not born:
            continue
        age = (today - dt.date.fromisoformat(born)).days
        if age <= days:
            fresh.append((d, born, age))
        else:
            old += 1
    return fresh, old


def shape(word):
    """这东西我们的模板做不做得出来（一张照片 → 一段视频）。"""
    w = word.lower()
    if re.search(r"\b(dance|dancing|moves?|walk|hug|kiss|sing|freestyle|shuffle)\b", w):
        return "动作类 — 用 motion 模式，需要有人出镜的源视频"
    if re.search(r"\b(photo|picture|image|portrait|selfie|headshot|yearbook|filter)\b", w):
        return "图片类 — 用 reference 模式，只要一张照片"
    if re.search(r"\b(meme|trend|challenge)\b", w):
        return "梗类 — 需要看原视频有没有人出镜"
    return "说不准 — 要人看一眼原视频"


def judge(word, raw=False):
    print(f"\n{'=' * 62}\n{word}\n{'=' * 62}")

    d = demand(word)
    print("\n① 有人在搜吗（Google 补全，免费）")
    if d:
        for label, got in d.items():
            print(f"   {label:12s} {got[:3]}")
    else:
        print("   四个方向都没有 → 等于没人搜，不建议做")

    # 我们要打的不是 <词> 本身，是它的长尾。哪几个 query 见 queries_for()。
    queries = queries_for(word, raw)
    page, cost, err, per_query = None, 0, None, {}
    for q in queries:
        pg, c, e = serp(q, word)
        cost += c
        if e:
            err = e
            continue
        per_query[q] = pg
        pg["tools"] = ai_tools(pg["rows"])
        if page is None or len(pg["tools"]) > len(page["tools"]):
            page = pg            # 取竞争最重的那个当结论
    print(f"\n② 首页有没有人做（每个查询 2 次取并集，共 ${cost / 1e6:.3f}）")
    for q, pg in per_query.items():
        print(f"   「{q}」{pg['total']} 条，AI 工具站 {len(pg['tools'])} 个")
        for d0 in pg["tools"][:6]:
            print(f"       {d0}")
    if err:
        print(f"   查询失败：{err}")
    page = page or {"tools": [], "total": 0, "rows": [], "same": [], "exact": 0, "top": ""}
    tools = page.get("tools") or []

    print("\n④ 域名（四个后缀）")
    doms = domain_of(word)
    for d0, state in doms:
        print(f"   {d0:26s} {state}")

    print("\n⑤ 我们的模板做得出来吗")
    print(f"   {shape(word)}")

    # 结论
    print("\n⑥ 结论")
    has_demand = bool(d)
    n = len(tools)
    if not has_demand:
        print("   ✗ 没人搜。不做。")
    elif n >= 3:
        print(f"   ✗ 首页 {n} 个 AI 工具站 → 品类已挤。精确页是 0 也没用。")
    elif n == 0:
        print("   ✓ 有人在搜，首页一个 AI 工具站都没有 → 值得做。")
    else:
        print(f"   ? 自动只数出 {n} 个工具站，但这个数不可靠。")
        print("     2026-11-09 的假阳性：wishlist maker 报「0 个 AI 工具站」，")
        print("     实际首页 9 条里 8 条是 giftlist/gleeday/giftster/gowish —— 都在做同一件事，")
        print("     只是它们写「AI Gift Finder」不写「AI Wishlist Maker」，而计数只认媒体词。")
        print("   → 自己看下面这 10 条，别信上面的数字：")
        for r in (page.get("rows") or [])[:10]:
            print(f"       {(r.get('domain') or '(空)')[:26]:26s} {(r.get('title') or '')[:56]}")
    return cost


def main():
    sys.path.insert(0, str(HERE))
    from env import load
    load()
    sys.path.insert(0, str(HERE))
    from spend import meter
    raw = "--raw" in sys.argv
    words = [w for w in sys.argv[1:] if not w.startswith("--")]
    if not words:
        sys.exit(__doc__)
    m = meter("judge")
    spent = sum(judge(w, raw=raw) or 0 for w in words) / 1e6
    # SERP 走的就是 AISA，所以不加 extra：AISA 前后差值已经含它了
    m.done(f"判 {len(words)} 个词：{' '.join(words)[:40]}")


if __name__ == "__main__":
    main()
