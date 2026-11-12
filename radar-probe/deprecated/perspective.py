"""站在搜索的人那边：今天的热搜里，哪些是「我也想做一个」的东西。

三个免费判据：
  1. 有人在找做法   autocomplete 里有 {term} ai / ai {term} / {term} video / how to make {term}
  2. 还没人做页面   {slug}ai.com 未注册（RDAP 404）
  3. 我们做得出     只需要一张图或一段音频（这里只标记，不判定）

用法: python3 local/radar-probe/perspective.py [geo]
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

GEO = (sys.argv[1] if len(sys.argv) > 1 else "US").upper()
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}


def get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def trending(geo):
    status, body = get(f"https://trends.google.com/trending/rss?geo={geo}")
    root = ET.fromstring(body)
    ns = {"ht": "https://trends.google.com/trending/rss"}
    out = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        traffic = (item.findtext("ht:approx_traffic", namespaces=ns) or "").strip()
        if title:
            out.append((title, traffic))
    return out


def suggest(q):
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": "us", "q": q}
    )
    try:
        status, body = get(url)
        return json.loads(body.decode("utf-8", "replace"))[1]
    except (urllib.error.URLError, ValueError, IndexError):
        return []


def slug(term):
    s = re.sub(r"[^a-z0-9]+", "", term.lower())
    return s[:28]


def unregistered_com(domain):
    try:
        status, _ = get(f"https://rdap.verisign.com/com/v1/domain/{domain}", timeout=12)
        return False  # 200 = 已注册
    except urllib.error.HTTPError as e:
        return e.code == 404
    except Exception:
        return None


PATTERNS = ["{t} ai", "ai {t}", "{t} video", "how to make {t}"]

terms = trending(GEO)
print(f"# {GEO} 今日热搜 {len(terms)} 条\n")

rows = []
for term, traffic in terms:
    hits = {}
    for p in PATTERNS:
        q = p.format(t=term)
        got = [s for s in suggest(q) if s.strip().lower() != q.lower()]
        if got:
            hits[q] = got[:3]
        time.sleep(0.25)
    if not hits:
        continue
    s = slug(term)
    dom = f"{s}ai.com"
    free = unregistered_com(dom)
    rows.append((term, traffic, s, dom, free, hits))

rows.sort(key=lambda r: (r[4] is not True, -len(r[5])))
print(f"有「怎么做一个」迹象的 {len(rows)} 条（按域名是否空着排序）\n")
for term, traffic, s, dom, free, hits in rows:
    mark = "空着" if free is True else ("已注册" if free is False else "查不到")
    print(f"- {term}  ({traffic or '?'})   域名 {dom}: {mark}")
    for q, got in hits.items():
        print(f"    {q!r} -> " + " | ".join(got))
print()
print(json.dumps([{"term": t, "traffic": v, "domain": d, "free": f,
                   "suggest": [x for g in h.values() for x in g]}
                  for t, v, s, d, f, h in rows],
                 ensure_ascii=False, indent=1)[:1500])
