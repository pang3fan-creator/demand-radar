"""哪些「ai + 一件想要的东西」还空着。

参考文件里那 12 个词（ai baby generator / ai yearbook / ai headshot /
remove watermark …）不是从模型榜上来的，是「人想要一个结果」的形状。
这里反过来扫：把普通人会想要的结果列成名词，问 Google 有没有人在搜，
再问这个形状的域名是不是还空着。

判据全部免费：
  1. 有人在搜   autocomplete 回得出 `ai {noun}` 或 `{noun} ai`
  2. 还没人做   `{slug}ai.com` 未注册（RDAP 404）
  3. 可复刻     一张图或一段音频就能出的（人工过一遍，脚本只标形状）

用法: python3 local/radar-probe/toolgap.py
"""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}

# 普通人嘴里「我想要一个」的东西：身体、家人、证件、房间、社交、宠物
NOUNS = """baby pregnant hug kiss dance sing yearbook headshot passport photo
tattoo hair muscle skinny old photo restore watermark sticker action figure
pet dog cat wedding couple anniversary birthday funeral obituary
room bedroom kitchen garden logo thumbnail subtitle voice song avatar selfie
cartoon anime ghibli pixar lego emoji doll figurine
nail makeup outfit dress shoes bag jewelry glasses beard
car house food recipe cake coffee menu flyer resume invoice
contract letter essay summary translation homework exam
""".split()

PATTERNS = ["ai {n}", "{n} ai", "ai {n} generator", "{n} generator ai"]


def suggest(q):
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": "us", "q": q})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12) as r:
            return json.loads(r.read().decode("utf-8", "replace"))[1]
    except Exception:
        return []


def slug(text):
    return re.sub(r"[^a-z0-9]+", "", text.lower())[:24]


def unregistered(domain):
    try:
        with urllib.request.urlopen(
                urllib.request.Request(f"https://rdap.verisign.com/com/v1/domain/{domain}", headers=UA),
                timeout=12) as r:
            return False
    except urllib.error.HTTPError as e:
        return e.code == 404
    except Exception:
        return None


rows = []
for noun in NOUNS:
    hits, quotes = [], []
    for p in PATTERNS:
        q = p.format(n=noun)
        got = [s for s in suggest(q) if s.strip().lower() != q]
        if got:
            hits.append((q, got[:3]))
        time.sleep(0.12)
    if not hits:
        continue
    s = slug("ai" + noun)
    dom = f"{s}.com"
    rows.append({"noun": noun, "domain": dom, "free": unregistered(dom), "hits": hits})

rows.sort(key=lambda r: (r["free"] is not True, -len(r["hits"])))
free = [r for r in rows if r["free"] is True]
print(f"扫 {len(NOUNS)} 个名词，{len(rows)} 个 Google 认得出有人在搜，其中域名还空着 {len(free)} 个\n")
for r in free:
    print(f"- {r['domain']}  （{r['noun']}）")
    for q, got in r["hits"]:
        print(f"    {q!r} -> " + " | ".join(got))
print("\n已注册的:")
print("  " + ", ".join(r["domain"] for r in rows if r["free"] is False))
print("\n查不到:")
print("  " + ", ".join(r["domain"] for r in rows if r["free"] is None))
