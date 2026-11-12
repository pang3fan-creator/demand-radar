"""从 TikTok 榜单找「梗」，再用搜索补全验证它有没有漏成搜索需求。

A. 榜单 —— Apify 抓 US 的 popular / viral 两个曲名榜（$0.003/行），拿标题、排名、排名变化
B. 联想 —— 对每个标题打 5 个补全前缀，看有没有人已经在搜「<标题> ai」「ai <标题>」「<标题> filter/effect/template」
C. 排序 —— 有人直接搜「ai <标题>」= 最强信号；只有反向或边缘词 = 观察

用法:
  python3 local/radar-probe/memes.py [每榜行数] [--serp K]

  每榜行数默认 20（约 $0.12）；--serp K 对前 K 个候选查首页精确页（每个 $0.002）

注意：曲名榜给的是「音乐/梗的名字」，不是场景。真正的判断还是要人看一眼原视频有没有人出镜
——模型只接受有人物的源视频，风景/图形类梗接了也生成不出来。
"""
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "memes"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
ACTOR = "trendingtiktoksongs~tiktok-trending-sounds-history"
PROBES = ["{t} ai", "ai {t}", "{t} filter", "{t} effect", "{t} template"]

# 曲名榜里的「<歌> ai」大多是 AI 翻唱、remix、歌词，不是画面需求。分开记。
VISUAL = ("video", "videos", "image", "images", "photo", "picture", "filter", "effect", "template",
          "generator", "movie", "clip", "animation", "avatar", "swap", "upscale")
AUDIO = ("cover", "covers", "song", "songs", "remix", "lyrics", "mp3", "beat", "music", "vocal", "singing")


def env(key):
    value = os.environ.get(key)
    if value:
        return value
    for line in (HERE.parents[1] / ".env").read_text().splitlines():
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit(f"缺环境变量 {key}（放 .env 里）")


def apify_tokens():
    """主号 + 备用号。白嫖额度用完就换下一个，脚本自动切。"""
    keys = [os.environ.get("APIFY_TOKEN"), os.environ.get("APIFY_TOKEN_BACKUP")]
    if not any(keys):
        keys = [env("APIFY_TOKEN")]
    return [k for k in keys if k]


def chart(kind, limit, token):
    """跑一次 Apify，拿一种榜单。kind = popular / viral"""
    url = (f"https://api.apify.com/v2/acts/{ACTOR}/run-sync-get-dataset-items"
           f"?token={token}&timeout=300")
    body = json.dumps({"chartTypes": [kind], "countries": ["US"], "maxResults": limit}).encode()
    req = urllib.request.Request(url, data=body, headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=320) as r:
            rows = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"Apify 出错 {e.code}: {e.read().decode()[:200]}")
    return [row for row in rows if row.get("chart_type") == kind]


def news_terms():
    """从 Google News RSS 里抠正在被报道的梗名。免费，比曲名榜更接近「梗」，通常早 1–5 天。"""
    import re
    import html as h
    queries = ["tiktok meme", "tiktok trend", "new tiktok trend", "viral tiktok trend"]
    quoted = re.compile(r"['\"\u201c\u201d\u2018\u2019]([^'\"\u201c\u201d\u2018\u2019]{3,40})['\"\u201c\u201d\u2018\u2019]")
    patterns = [re.compile(r"(?:[Tt]he )?([A-Z][A-Za-z']{2,20}(?: [A-Z][A-Za-z']{2,20}){0,3}) (?:trend|meme|challenge)")]
    junk = {"the", "tiktok", "office", "donald", "trump", "halloween", "christmas", "chatgpt"}
    found, seen = [], set()
    for q in queries:
        url = ("https://news.google.com/rss/search?" + urllib.parse.urlencode(
            {"q": q + " when:3d", "hl": "en-US", "gl": "US", "ceid": "US:en"}))
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                xml = r.read().decode("utf-8", "replace")
        except Exception:
            continue
        for title in re.findall(r"<title>(.*?)</title>", xml, re.S)[1:]:
            text = h.unescape(re.sub(r"<[^>]+>", "", title))
            cands = quoted.findall(text) + [m for pat in patterns for m in pat.findall(text)]
            for c in cands:
                name = c.strip(" -:!?.")
                low = name.lower()
                if len(low) < 3 or low in junk or low in seen:
                    continue
                if low.endswith((" trend", " meme", " challenge")):
                    name = re.sub(r" (trend|meme|challenge)$", "", name, flags=re.I)
                    low = name.lower()
                seen.add(low)
                found.append(name)
    return found


def suggest(q):
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": "us", "q": q})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12) as r:
            return [s.strip() for s in json.loads(r.read().decode("utf-8", "replace"))[1]]
    except Exception:
        return []


def words(text):
    """按词切开，去掉标点。用来做词边界判断——"ai" 不能匹配 "airport"，"baby" 不能匹配 "baby air force"。"""
    return [w for w in "".join(c if c.isalnum() or c == " " else " " for c in text.lower()).split() if w]


def probe(title):
    """返回 (分数, 命中的补全列表, 各前缀的原始结果)

    每个信号只算一次，按强度加权：
      6 有人直接搜「ai <标题>」
      4 有人搜「<标题> ai」
      2 有人搜「<标题> filter / effect / template」
    """
    tl = words(title)
    if not tl:
        return 0, [], {}
    hits, raw = [], {}
    direct = reverse = modifier = audio = False
    for template in PROBES:
        q = template.format(t=title.lower().strip())
        got = suggest(q)
        raw[q] = got
        for s in got:
            sl = words(s)
            if "ai" not in sl or not all(w in sl for w in tl):
                continue
            rest = [w for w in sl if w not in tl and w != "ai"]
            if any(w in AUDIO for w in rest):
                audio = True
                continue
            visual = any(w in VISUAL for w in rest)
            if sl[: len(tl)] == ["ai"] + tl:
                direct = direct or visual
            elif sl[: len(tl) + 1] == tl + ["ai"]:
                reverse = reverse or visual
            elif any(w in sl for w in ("filter", "effect", "template")):
                modifier = True
            if s not in hits:
                hits.append(s)
    score = 6 * direct + 4 * reverse + 2 * modifier
    if audio and not score:
        score = -1          # 只有 AI 翻唱/歌词这类音频需求，不是画面需求
    return score, hits, raw


def served(word):
    sys.path.insert(0, str(HERE.parents[1]))
    from radar import competition
    page, cost = competition.page_one(word, 2840, "en")
    rows = page["results"]
    titles = [(r.get("title") or "").lower() for r in rows]
    exact = sum(1 for t in titles if word.lower() in t)
    return exact, len(rows), (rows[0]["domain"] if rows else ""), cost


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 20
    serp = 0
    if "--serp" in sys.argv:
        serp = int(sys.argv[sys.argv.index("--serp") + 1])

    tokens = apify_tokens()
    today = dt.date.today().isoformat()
    OUT.mkdir(exist_ok=True)
    cache = OUT / f"raw-{today}.json"
    if cache.exists() and "--force" not in sys.argv:
        items = json.loads(cache.read_text())
        print(f"用 {today} 缓存的榜单（{len(items)} 行），加 --force 重新抓")
    else:
        print(f"抓 {today} 的 US 榜单：popular / viral 各 {limit} 行（约 ${limit * 2 * 0.003:.2f}）")
        items = []
        for kind in ("popular", "viral"):
            for i, token in enumerate(tokens):
                try:
                    items += chart(kind, limit, token)
                    break
                except SystemExit as exc:
                    # 额度用完会自动切到下一个号；两个都用完才退出
                    message = str(exc)
                    if "402" in message or "insufficient" in message.lower() or "credit" in message.lower():
                        print(f"  {kind}: 第 {i + 1} 个 Apify 账号额度用完，换下一个")
                        continue
                    raise
        cache.write_text(json.dumps(items, ensure_ascii=False))
    seen, rows = set(), []
    if "--news" in sys.argv:
        names = news_terms()
        print(f"新闻里抠出 {len(names)} 个梗名")
        items = items + [{"title": n, "chart": "news", "rank": None} for n in names]
    for item in items:
        title = (item.get("title") or "").strip()
        if not title or title.lower() in seen:
            continue
        seen.add(title.lower())
        score, hits, raw = probe(title)
        rows.append({
            "title": title, "artist": item.get("artist"), "chart": item.get("chart_type"),
            "rank": item.get("rank"), "rank_change": item.get("rank_change"),
            "usage": item.get("usage_count"), "score": score, "hits": hits, "raw": raw,
        })

    rows.sort(key=lambda r: (-r["score"], r["rank"] or 999))
    OUT.mkdir(exist_ok=True)
    (OUT / f"{today}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))

    print(f"\n{today}：{len(rows)} 个梗，按「已经有人在搜 ai+这个词」排序\n")
    print(f"{'标题':34s} 榜  名次  变化   分  补全里的样子")
    for r in rows[:25] if any(x["score"] > 0 for x in rows[:1]) else []:
        sample = r["hits"][0][:46] if r["hits"] else ""
        change = "" if r["rank_change"] is None else f"{r['rank_change']:+d}"
        tag = (r.get('chart') or '?')[:3]
        print(f"{r['title'][:34]:34s} {tag:3s} {r.get('rank') or 0:>4} {change:>5} {r['score']:>4}  {sample}")

    zero = sum(1 for r in rows if r["score"] == 0)
    audio = sum(1 for r in rows if r["score"] < 0)
    print(f"\n零信号 {zero}/{len(rows)}；只有 AI 翻唱/歌词这类音频需求 {audio} 个（已排除在排序外）")

    if serp:
        picks = [r for r in rows if r["score"] > 0][:serp]
        if not picks:
            print("没有候选可查")
            return
        print(f"\n查前 {len(picks)} 个候选的首页（${serp * 0.002:.3f}）\n")
        spent = 0.0
        print(f"{'ai <词>':34s} 精确页 第一名")
        for r in picks:
            exact, total, first, cost = served(f"ai {r['title']}")
            spent += cost / 1e6
            r["serp"] = {"exact": exact, "total": total, "first": first}
            print(f"{('ai ' + r['title'])[:34]:34s} {exact:3d}/{total:<3d} {first}")
        (OUT / f"{today}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
        print(f"\n花费 ${spent:.3f}")


if __name__ == "__main__":
    main()
