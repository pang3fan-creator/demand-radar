"""Paid check (DataForSEO through AIsa, ~$0.14): for consumer-language queries, is there
a supply gap? Same metrics the radar uses on its own table, so the two are comparable.

US market, English. For each query: monthy searches, keyword difficulty, page one
(page kinds, exact-match titles, forum threads, ads, AI overview).
"""
import json
import os
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]   # local/radar-probe/ -> repo root
sys.path.insert(0, str(REPO))

# the repo's CLI loads .env; the modules only read os.environ
for line in (REPO / ".env").read_text().splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

from radar import competition, markets  # noqa: E402

QUERIES = [
    # policy / money — something changed for ordinary people
    "why is there tariffs on beef",
    "why is there tariffs on coffee",
    "why is there tariffs on brazil",
    "can i deduct tariffs on my taxes",
    "why is real id required to fly",
    "can i get real id same day",
    "why is student loan forgiveness taxable",
    "will mortgage rates get better",
    # a new feature landed on a mass-market product
    "can i disable meta ai on instagram",
    "can i remove meta ai from messenger",
    "can i delete meta ai",
    "ai overview google turn off",
    "can i get rid of ai overview on google",
    "why is windows 11 update stuck at 99",
    "windows 11 updates are underway stuck",
    # new device
    "why is samsung s26 expensive",
    # everyday consumer jobs (control group: old demand, plain language)
    "can i get rid of a uti on my own",
    "can i mix creatine with coffee",
    "can you freeze cream cheese",
]

US = 2840
WORDS = re.compile(r"[a-z0-9']+")
STOP = {"how", "to", "why", "is", "the", "a", "an", "i", "my", "on", "in", "for", "of",
        "do", "does", "can", "you", "it", "there", "with", "at", "and", "be", "get"}


def content(q: str) -> set[str]:
    return {w for w in WORDS.findall(q.lower()) if w not in STOP and len(w) > 2}


def main() -> None:
    print("volumes (one batch, ~$0.09)...")
    vol, c1 = markets.volumes(QUERIES, US)
    print("difficulty (~$0.012)...")
    kd, c2 = competition.difficulty(QUERIES, US, "en")

    rows = []
    for i, q in enumerate(QUERIES, 1):
        page, cost = competition.page_one(q, US, "en")
        res, c3 = page["results"], cost
        words = content(q)
        exact = sum(1 for r in res if q.lower() in (r["title"] or "").lower())
        cover = [len(words & content(r["title"])) / max(len(words), 1) for r in res] or [0]
        forums = sum(1 for r in res if r["kind"] == "forum")
        kinds = {}
        for r in res:
            kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
        rows.append({
            "query": q, "volume": vol.get(q, 0), "kd": kd.get(q),
            "exact_titles": exact, "best_cover": round(max(cover), 2),
            "forums": forums, "kinds": kinds, "ads": page["ads"],
            "ai_overview": any("ai_overview" in f for f in page["features"]),
            "top3": [f"{r['domain']}" for r in res[:3]],
        })
        print(f"  {i:2d}/{len(QUERIES)} {q[:52]:52s} vol={rows[-1]['volume']:>6} "
              f"kd={str(rows[-1]['kd']):>4} exact={exact} forums={forums}")
        time.sleep(0.3)

    spend = c1 + c2 + sum(0 for _ in rows)
    print(f"\ncost: volumes {c1/1e6:.3f} + kd {c2/1e6:.3f} + serp {len(rows)*0.002:.3f} = "
          f"${c1/1e6 + c2/1e6 + len(rows)*0.002:.3f}")

    Path(__file__).resolve().parent / "consumer-check.json".write_text(json.dumps(rows, indent=1))

    # the verdict: is there a page that already answers this, or is it open?
    print(f"\n{'query':44s} {'vol':>7} {'kd':>4} {'exact':>5} {'forum':>5} {'gap?':>5}")
    for r in rows:
        gap = (r["forums"] >= 2) or (r["exact_titles"] == 0 and r["best_cover"] < 0.75)
        r["gap"] = bool(gap)
        print(f"{r['query'][:44]:44s} {r['volume']:>7} {str(r['kd']):>4} "
              f"{r['exact_titles']:>5} {r['forums']:>5} {'GAP' if gap else '-':>5}   {', '.join(r['top3'])}")


if __name__ == "__main__":
    main()
