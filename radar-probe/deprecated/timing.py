"""从 TikTok 的搜索榜里找「时机到了」的词。

为什么要两层：
  只看 TikTok 搜索量会误判。Judas Dance Challenge 有 140 万次/7天，但 Google 月搜只有 320，
  「judas dance ai」月搜 0 —— 人们是在 TikTok 里学舞，不是在找工具。
  只看 Google 补全会滞后：要有人搜才出现。

  所以：
    TikTok 搜索榜（tokconnect 公开页，免费）  = 候选池，早
    Google 补全「<词> ai」                    = 时机，准
    万兴 sitemap                              = 有没有人抢

三条同时成立，才是能做的词。

用法:
  python3 local/radar-probe/timing.py                # 舞蹈榜
  python3 local/radar-probe/timing.py beauty fashion  # 别的垂直榜
  python3 local/radar-probe/timing.py --serp 3       # 对前 3 个查首页（$0.006/个）
"""
import concurrent.futures as cf
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "timing"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0"}
SUB = HERE / "media-sitemap.xml"


def suggest(q):
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": "us", "q": q})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12) as r:
            return [s.strip() for s in json.loads(r.read().decode("utf-8", "replace"))[1]]
    except Exception:
        return []


def board(section):
    """抓 tokconnect 的某个垂直榜。表格是 <tr><td>序号</td><td>词</td><td>7天搜索</td><td>涨幅</td>。"""
    url = f"https://tokconnect.com/trends/{section}/"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
            html = r.read().decode("utf-8", "replace")
    except Exception as e:
        print(f"  {section}: 抓取失败 {str(e)[:60]}")
        return []
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S):
        cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", td)).strip()
                 for td in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
        if len(cells) >= 3 and cells[0].isdigit():
            rows.append({"section": section, "rank": int(cells[0]), "topic": cells[1],
                         "volume": cells[2] if len(cells) > 2 else "",
                         "trend": cells[3] if len(cells) > 3 else ""})
    # 页面是 SPA，表格可能在 JS 里，退回纯文本兜底
    if not rows:
        txt = re.sub(r"<[^>]+>", "\n", html)
        lines = [l.strip() for l in txt.splitlines() if l.strip()]
        for i, line in enumerate(lines):
            if re.fullmatch(r"\d{1,2}", line) and i + 2 < len(lines) and re.search(r"\d", lines[i + 1]):
                rows.append({"section": section, "rank": int(line), "topic": lines[i + 1],
                             "volume": lines[i + 2], "trend": lines[i + 3] if i + 3 < len(lines) else ""})
    return rows


def serp_both(base, times=2):
    """短词和长词各查一遍。

    为什么要分开：`rap dance` 的首页是歌单和舞步教程，一个工具站都没有；
    而 `ai rap dance generator` 的首页有 11 个 AI 工具站。
    只看短词会以为空着，只看长词会以为红海。两个一起看才知道落在哪一行。
    """
    sys.path.insert(0, str(HERE.parents[1]))
    from radar import competition
    PLAT = re.compile(r"(youtube|instagram|tiktok|facebook|reddit|pinterest|play\.google|"
                      r"apps\.apple|wikipedia|medium|linkedin|spotify|hackernoon|forbes)", re.I)
    TL = re.compile(r"\.(ai|io|app)$", re.I)
    AIW = re.compile(r"\b(ai|generator|generate|maker|create)\b", re.I)
    MED = re.compile(r"\b(dance|video|photo|image|picture|clip|avatar)\b", re.I)

    out = {}
    for label, query in (("短词", base), ("长词", f"{base} ai generator")):
        tools, total = set(), 0
        for _ in range(times):
            try:
                page, _c = competition.page_one(query, 2840, "en")
            except Exception:
                continue
            total = max(total, len(page["results"]))
            for r in page["results"]:
                d, t = r.get("domain") or "", r.get("title") or ""
                if not d or PLAT.search(d):
                    continue
                if TL.search(d) or (AIW.search(t) and MED.search(t)):
                    tools.add(d)
        out[label] = {"query": query, "total": total, "tools": sorted(tools)}
    return out


def verdict(short, long_):
    """三条判断。"""
    s_tools, l_tools = len(short["tools"]), len(long_["tools"])
    if s_tools <= 2 and l_tools <= 2:
        return "需求还没起来", "短词和长词都空 → 放观察名单，等长词长出来"
    if s_tools <= 2 and l_tools >= 3:
        return "机会已过", f"短词空但长词 {l_tools} 个工具 → 别人已经把「用 AI 做」这段吃完了"
    if s_tools >= 3 and l_tools <= 2:
        return "★ 就是它", "短词已经很挤、长词还空 → 现在是抢长词的时候"
    return "红海", f"短词 {s_tools} 个、长词 {l_tools} 个工具站 → 跳过"


def wanzheng():
    if not SUB.exists():
        return set()
    text = SUB.read_text(errors="replace")
    return {z.split("/zone/")[-1] for z in re.findall(r"<loc>(.*?)</loc>", text) if "/explore/zone/" in z}


def strip_tail(topic):
    return re.sub(r"\s+(challenge|trend|tutorials?|moves?|ideas?|songs?|steps)$", "", topic, flags=re.I).strip()


def has_ai(topic):
    base = strip_tail(topic)
    if len(base) < 4:
        return None
    first = base.lower().split()[0]
    for q in (f"{base} ai", f"ai {base}"):
        hits = [x for x in suggest(q) if re.search(r"\bai\b", x, re.I) and first in x.lower()]
        if hits:
            return hits[0]
    return None


def main():
    sections = [a for a in sys.argv[1:] if not a.startswith("--")] or ["dances"]
    serp_n = 8
    if "--serp" in sys.argv:
        serp_n = int(sys.argv[sys.argv.index("--serp") + 1])
    date = __import__("datetime").date.today().isoformat()

    print(f"抓 TikTok 搜索榜：{', '.join(sections)}")
    rows = []
    for sec in sections:
        got = board(sec)
        print(f"  {sec}: {len(got)} 行")
        rows += got
    if not rows:
        sys.exit("没抓到数据，页面结构可能变了")

    seen, topics = set(), []
    for r in rows:
        key = r["topic"].lower()
        if key in seen or len(key) < 4 or re.search(r"\b(and|for|with|of|to|the|in|on)$", key):
            continue
        seen.add(key)
        topics.append(r)
    print(f"\n{len(topics)} 个不重复搜索词，查 Google 补全有没有 ai 版本…")

    with cf.ThreadPoolExecutor(6) as ex:
        hints = list(ex.map(lambda r: has_ai(r["topic"]), topics))
    for r, h in zip(topics, hints):
        r["ai_hint"] = h or ""
        r["base"] = strip_tail(r["topic"])
    ready = [r for r in topics if r["ai_hint"]]
    print(f"有 ai 版本的 {len(ready)} 个")

    slugs = wanzheng()
    for r in topics:
        r["wanzheng"] = bool(slugs) and any(r["base"].lower().replace(" ", "-") in x for x in slugs)

    # 只对「有 ai 版本 + 万兴没做」的查 SERP，省钱
    probe = [r for r in ready if not r["wanzheng"]][:serp_n]
    print(f"对其中 {len(probe)} 个查短词/长词 SERP（每个 ${0.002 * 4:.3f}）…")
    for r in probe:
        got = serp_both(r["base"])
        r["serp"] = got
        r["verdict"], r["why"] = verdict(got["短词"], got["长词"])

    OUT.mkdir(exist_ok=True)
    path = OUT / f"{date}.md"
    lines = [
        f"# {date} TikTok 搜索榜候选（{', '.join(sections)}）",
        "",
        "在最后一列写 **Y**（能做）或 **N**（不能做）。不写 = 待定。",
        "",
        "| # | 词 | TikTok 7天 | 涨幅 | 短词工具 | 长词工具 | 我的判断 | 依据 | 你的标注 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(probe, 1):
        sp = r.get("serp") or {}
        st = len(sp["短词"]["tools"]) if sp else ""
        lt = len(sp["长词"]["tools"]) if sp else ""
        lines.append(f"| {i} | `{r['base']}` | {r['volume']} | {r['trend']} | {st} | {lt} | "
                     f"{r.get('verdict','')} | {r.get('why','')} |  |")
    rest = [r for r in ready if r["wanzheng"]] + [r for r in ready if not r["wanzheng"] and r not in probe]
    if rest:
        lines += ["", "## 有 ai 版本但没查 SERP 的", "",
                  "| 词 | TikTok 7天 | 涨幅 | 补全里的样子 | 万兴 | 你的标注 |",
                  "|---|---|---|---|---|---|"]
        for r in rest[:20]:
            w = "已做" if r["wanzheng"] else ""
            lines.append(f"| `{r['base']}` | {r['volume']} | {r['trend']} | {r['ai_hint'][:40]} | {w} |  |")
    no_ai = [r for r in topics if not r["ai_hint"]]
    if no_ai:
        lines += ["", f"## 没有 ai 版本的 {len(no_ai)} 个（时机没到，只列不判断）", "",
                  "| 词 | TikTok 7天 | 涨幅 |", "|---|---|---|"]
        for r in no_ai[:25]:
            lines.append(f"| `{r['base']}` | {r['volume']} | {r['trend']} |")
    path.write_text("\n".join(lines) + "\n")

    print(f"\n结果：{path}")
    for r in probe:
        sp = r["serp"]
        print(f"  {r['base'][:30]:30s} 短词 {len(sp['短词']['tools'])} 长词 {len(sp['长词']['tools'])}  → {r['verdict']}")
    print(f"\n另外 {len(no_ai)} 个没有 ai 版本（时机没到），{len(rest)} 个有但没细查")


if __name__ == "__main__":
    main()
