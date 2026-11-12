"""从 TikTok 最新视频里提取「正在传播的音频」，看能不能比万兴早发现梗名。

为什么是这条路：
  曲名榜的 usage_count 是累计值，滞后；万兴的 slug 已经是「梗名 + ai」的成品。
  而「最近 24 小时哪些音乐被反复使用」是传播现场本身，理论上最早。
  而且能看到非英语的梗——我们的曲名榜只抓 US。

判据（全部满足才算发现）：
  1. 同一个音频在最近 N 条视频里出现 >= 3 次（正在被大量使用）
  2. 它的「<音频> ai」或「<音频> dance ai」在 Google 补全里出现过（已经有人在搜）
  3. 万兴的 sitemap 里还没有对应页面（我们比他早）

用法:
  python3 local/radar-probe/memescan.py            # 默认 6 个 tag × 30 条，约 $0.9
  python3 local/radar-probe/memescan.py --dry      # 只看会抓什么，不花钱
"""
import collections
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "memescan"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
ACTOR = "logiover~tiktok-hashtag-video-scraper"
TAGS = ["dancetrend", "viraldance", "dancechallenge", "aitrend", "trendingvideo", "fyp"]
NOISE = re.compile(r"^(original sound|originalton|原创音乐|son original|sonido original|"
                   r"оригинальный звук|оригинален звук|nhạc nền|suara asli|صوت أصلي).*$", re.I)
SUB = HERE / "media-sitemap.xml"


def suggest(q):
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": "us", "q": q})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12) as r:
            return [s.strip() for s in json.loads(r.read().decode("utf-8", "replace"))[1]]
    except Exception:
        return []


def wanzheng_slugs():
    """万兴的 explore/zone slug。本地没有就现抓一份（免费）。"""
    if not SUB.exists():
        url = "https://www.media.io/sitemap.xml"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                SUB.write_bytes(r.read())
        except Exception:
            return set()
    text = SUB.read_text(errors="replace")
    return {z.split("/zone/")[-1] for z in re.findall(r"<loc>(.*?)</loc>", text) if "/explore/zone/" in z}


def harvest(limit, dry=False):
    sys.path.insert(0, str(HERE))
    import clip
    if dry:
        for t in TAGS:
            print(f"  · #{t} 抓 {limit} 条")
        return []
    token = clip.pick_token()
    rows = []
    for tag in TAGS:
        got = clip.run_actor(ACTOR, {"terms": [tag], "maxVideosPerTerm": limit,
                                     "maxResults": limit, "sortBy": "recent"}, token, timeout=280)
        if isinstance(got, list):
            rows += got
            print(f"  #{tag}: {len(got)} 条")
        else:
            print(f"  #{tag}: 失败")
    return rows


def main():
    limit = 30
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
    dry = "--dry" in sys.argv
    print(f"6 个 tag × {limit} 条最新视频" + ("（预览）" if dry else f"，约 ${6 * limit * 0.005:.2f}"))

    rows = harvest(limit, dry)
    if dry or not rows:
        return
    OUT.mkdir(exist_ok=True)

    # 1. 音频频次
    freq = collections.Counter()
    plays = collections.Counter()
    for r in rows:
        m = r.get("music") or {}
        name = (m.get("title") or "").strip() if isinstance(m, dict) else ""
        if not name or NOISE.match(name):
            continue
        key = re.sub(r"\s+", " ", name).strip()
        freq[key] += 1
        plays[key] += int(r.get("playCount") or 0)

    print(f"\n{len(rows)} 条视频，{len(freq)} 个非原创音频")
    print("\n出现 >= 2 次的音频：")
    hot = [(n, c, plays[n]) for n, c in freq.most_common(40) if c >= 2]
    for n, c, p in hot[:15]:
        print(f"   {c:>2} 次  {p:>10,} 播放  {n[:56]}")
    if not hot:
        print("   （没有音频出现 2 次以上，样本可能太散）")

    # 2. 补全验证 + 万兴对比
    slugs = wanzheng_slugs()
    print(f"\n万兴 sitemap：{len(slugs)} 个 slug")
    found, known = [], []
    for name, c, p in hot:
        base = re.sub(r"\s*(\(|\[|feat\.?|ft\.?).*$", "", name, flags=re.I).strip()
        base = re.sub(r"\s+(slowed|sped up|remix|version|edit)$", "", base, flags=re.I).strip()
        hits = [x for x in suggest(f"{base} ai") if re.search(r"\bai\b", x, re.I) and base.lower() in x.lower()]
        if not hits:
            hits = [x for x in suggest(f"{base} dance ai") if re.search(r"\bai\b", x, re.I)]
        if not hits:
            continue
        slugified = base.lower().replace(" ", "-")
        already = any(slugified in s for s in slugs)
        (known if already else found).append((base, c, p, hits[0], already))

    print(f"\n补全里有 ai 版本的：{len(found) + len(known)} 个")
    if found:
        print("\n★ 万兴还没做的（这是我们比他早的机会）：")
        for base, c, p, hit, _ in found:
            print(f"   {base[:40]:40s} {c} 次 {p:>9,} 播放")
            print(f"      补全：{hit[:66]}")
    if known:
        print(f"\n万兴已经做了的 {len(known)} 个（可以用来校准方法）：")
        for base, c, p, hit, _ in known:
            print(f"   {base[:40]:40s} {c} 次  → {hit[:48]}")

    (OUT / f"{Path(__file__).stem}-{len(rows)}.json").write_text(json.dumps(
        {"rows": len(rows), "freq": freq.most_common(60), "found": found, "known": known},
        ensure_ascii=False, indent=1))
    print(f"\n结果存在 {OUT}/")


if __name__ == "__main__":
    main()
