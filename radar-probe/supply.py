"""量一个词的供给侧：YouTube 上最早一支相关视频是多久前。

为什么是这个指标：
  2026-11-14 三次实测（claude watermark remover / synthid remover / c2pa remover）
  都是「域名注册在前，搜索信号在后」，差 3–5 个月。搜索量是结果，不是判断。
  YouTube 上的教程/剪辑视频是同一件事的更早一层：有人开始做，才有人去搜。
  **一支视频都没有 = 还没人做；最早一支是三天前 = 刚起来；半年前就有 = 晚了。**

用法:
  python3 radar-probe/supply.py "burning bridges"
  python3 radar-probe/supply.py "avengers doomsday" "tulsa king"

全部免费：抓 YouTube 搜索页里的 ytInitialData，不走 API。
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}
# 同一个词问这几问，看有没有人做过东西
ASKS = ("", " edit", " capcut")

# YouTube 给的是缩写：「1mo ago」「2w ago」「3d ago」「5h ago」
AGE = re.compile(r"(\d+)\s*(mo|second|minute|hour|week|month|year|s|m|h|d|w|y)s?\s*ago", re.I)
UNIT_DAYS = {"second": 0, "s": 0, "minute": 0, "m": 0, "hour": 0, "h": 0,
             "day": 1, "d": 1, "week": 7, "w": 7, "month": 30, "mo": 30, "year": 365, "y": 365}


def age_days(text):
    """"3 days ago" → 3；"1 month ago" → 30；解析不了返回 None。"""
    m = AGE.search(text or "")
    if not m:
        return None
    return int(m.group(1)) * UNIT_DAYS[m.group(2).lower()]


def search(q, sp=None):
    """YouTube 搜索页 → [{title, days, views, id}]。免费。抓失败返回 None，真空结果返回 []。

    sp 是 YouTube 的搜索过滤参数（如「上传日期 = 本周」），monitor 的 YouTube 层要用。
    """
    params = {"search_query": q, "hl": "en", "gl": "US"}
    if sp:
        params["sp"] = sp
    url = "https://www.youtube.com/results?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
            html = r.read().decode("utf-8", "replace")
    except Exception:
        return None
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", html, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(1))
    except ValueError:
        return None
    out = []
    for v in _walk(data, "videoRenderer"):
        title = "".join(r.get("text", "") for r in
                        ((v.get("title") or {}).get("runs") or []))
        if not title:
            continue
        age = (v.get("publishedTimeText") or {}).get("simpleText") or ""
        views = (v.get("viewCountText") or {}).get("simpleText") or ""
        out.append({"title": title, "age": age, "days": age_days(age),
                    "views": views, "id": v.get("videoId")})
    return out


def _walk(node, key):
    """ytInitialData 里递归找某类节点。"""
    if isinstance(node, dict):
        if key in node:
            yield node[key]
        for v in node.values():
            yield from _walk(v, key)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v, key)


def digest(word):
    """一个词的供给侧读数。bare 那一问只取数量当参照，判早晚只用 edit/capcut。"""
    base = search(word) or []
    time.sleep(0.4)
    made = []
    for ask in (" edit", " capcut"):
        got = search(word + ask) or []
        made += got
        time.sleep(0.4)
    return {"word": word, "base": base, "made": made,
            "made_days": sorted(r["days"] for r in made if r["days"] is not None)}


def verdict(v):
    """判早还是判晚。

    只认「有人为这个词做过东西」——`X edit` / `X capcut` 的视频。
    裸词搜出来的可能是同名歌曲、官方预告，跟这个词当不当模板无关
    （burning bridges 第一支是 18 年前 Status Quo 的歌）。
    """
    days = v["made_days"]
    if not days:
        return "没人做过 edit / capcut —— 不是模板词", None
    median = days[len(days) // 2]
    if len(days) < 3:
        return f"只有 {len(days)} 支，可能是新的（中位 {median} 天前）", median
    if median <= 14:
        return f"刚起来（中位 {median} 天前，{len(days)} 支）", median
    if median <= 60:
        return f"窗口在关（中位 {median} 天前，{len(days)} 支）", median
    return f"晚了（中位 {median} 天前，{len(days)} 支）", median


def main():
    words = [w for w in sys.argv[1:] if not w.startswith("--")]
    if not words:
        sys.exit(__doc__)
    for w in words:
        v = digest(w)
        tag, median = verdict(v)
        print(f"\n{'=' * 58}\n{w}\n{'=' * 58}")
        print(f"  裸词搜到 {len(v['base'])} 支；为它做过 edit/capcut 的 {len(v['made'])} 支")
        if v["made_days"]:
            d = v["made_days"]
            print(f"  那 {len(d)} 支：最新 {d[0]} 天前 · 中位 {d[len(d)//2]} 天前 · 最老 {d[-1]} 天前")
        print(f"  判：{tag}")
        for r in sorted([x for x in v["made"] if x["days"] is not None],
                        key=lambda x: x["days"])[:3]:
            print(f"    {r['age']:>10s}  {r['views']:>15s}  {r['title'][:56]}")
    print()


if __name__ == "__main__":
    main()
