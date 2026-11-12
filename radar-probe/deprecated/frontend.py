"""Front-end prototype (free): a feed of "what just changed" -> consumer questions.

No keys, no paid calls. Three stages:
  triggers  Google News RSS, one search per consumer-facing change word, last 24h
  seeds     the short phrases in those headlines people would actually type
  candidates  Google autocomplete on each seed, kept when it is a question an ordinary
              person asks (why/can/do/ho w much...), no developer vocabulary

The point is not the list; it is the yield: how many real consumer questions a free
feed produces per day, and what share of them are an ordinary person's job.
"""
from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent / "frontend"
OUT.mkdir(exist_ok=True)
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36"

CHANGES = [  # what a change looks like, in the words a news feed uses
    "new rule", "new law", "price increase", "tariff", "recall", "shortage", "deadline",
    "tax change", "fee increase", "insurance change", "rent increase", "interest rate",
    "passport rule", "student loan", "medicare change", "social security", "minimum wage",
    "ban on", "class action settlement", "data breach", "phone update", "app update",
    "eligibility", "stimulus", "benefit cut", "waitlist",
]

ANCHOR = re.compile(r"\b(tariff|tax|fee|price|rate|rule|law|deadline|recall|ban|shortage|"
                    r"update|eligibility|benefit|loan|rent|insurance|passport|visa|"
                    r"settlement|refund|wage|subsidy|quota)\w*", re.I)
STOP = {"the", "a", "an", "and", "or", "but", "of", "for", "to", "in", "on", "at", "by", "with",
        "from", "as", "is", "are", "was", "were", "be", "been", "it", "its", "this", "that",
        "these", "those", "will", "would", "can", "could", "may", "might", "new", "says", "say",
        "after", "over", "into", "amid", "about", "up", "down", "out", "how", "why", "what",
        "who", "when", "where", "your", "you", "my", "we", "our", "their", "his", "her"}
QUESTION = re.compile(r"^(why|what|how|when|where|which|who|can|do|does|did|is|are|will|should|am)\b", re.I)
DEV = re.compile(r"\b(api|sdk|llm|gpu|token|checkpoint|hugging ?face|repo|repo's|prompt|agentic|"
                 r"fine-?tun\w*|inference|embedding|quantiz\w*|mcp|openai|anthropic|github|npm|pip)\b", re.I)
NONASCII = re.compile(r"[^\x00-\x7f]")


def get(url: str, tries: int = 2) -> str:
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=15) as res:
                return res.read().decode("utf-8", "replace")
        except Exception as exc:                                    # noqa: BLE001
            if n == tries - 1:
                print(f"  ! {url[:70]}: {exc}", file=sys.stderr)
                return ""
            time.sleep(1)
    return ""


def headlines() -> list[dict]:
    """One search per change word: (headline, the change word that found it)."""
    got = []
    for word in CHANGES:
        q = urllib.parse.quote(f"{word} when:1d")
        xml = get(f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en")
        titles = re.findall(r"<title>(.*?)</title>", xml, re.S)[1:]          # [0] is the feed's own
        for t in titles:
            t = html.unescape(re.sub(r"\s+", " ", t)).strip()
            t = re.sub(r"\s+-\s+[^-]{2,40}$", "", t)                          # "- Yahoo" outlet tail
            if 25 <= len(t) <= 160:
                got.append({"headline": t, "change": word})
        time.sleep(0.2)
    seen, out = set(), []
    for g in got:
        key = re.sub(r"[^a-z0-9]", "", g["headline"].lower())
        if key not in seen:
            seen.add(key)
            out.append(g)
    return out


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z][A-Za-z'’-]+", text)


def seeds(headline: str) -> list[str]:
    """Short phrases from a headline that someone would type: the words around a change
    anchor ("beef tariffs"), and any proper-noun run ("Real ID", "Meta AI")."""
    ws, out = words(headline), []
    low = [w.lower() for w in ws]
    for i, w in enumerate(ws):
        if ANCHOR.match(w):
            for span in (2, 3):
                start = max(0, i - span + 1)
                chunk = " ".join(ws[start:i + 1]).strip("'’")
                if 1 < len(chunk.split()) <= 3 and not STOP & {x.lower() for x in chunk.split()}:
                    out.append(chunk)
    runs, cur = [], []
    for i, w in enumerate(ws):
        if w[:1].isupper() and w.lower() not in STOP:
            cur.append(w)
        else:
            if len(cur) >= 2:
                runs.append(" ".join(cur))
            cur = []
    if len(cur) >= 2:
        runs.append(" ".join(cur))
    out += runs
    return [re.sub(r"[^A-Za-z0-9 '&-]", "", s).strip().lower() for s in out if 2 < len(s) < 40]


def suggest(q: str) -> list[str]:
    url = ("https://suggestqueries.google.com/complete/search?client=firefox&hl=en&gl=us&q="
           + urllib.parse.quote(q))
    raw = get(url)
    try:
        return [str(s) for s in json.loads(raw)[1]]
    except Exception:                                                # noqa: BLE001
        return []


def keep(s: str) -> bool:
    s = s.strip()
    if not (3 <= len(s.split()) <= 9) or NONASCII.search(s) or DEV.search(s):
        return False
    return bool(QUESTION.match(s))


def main() -> None:
    trig = headlines()
    print(f"triggers: {len(trig)} headlines from {len(CHANGES)} change words")
    seed_rows, seen, pools = [], set(), defaultdict(list)
    for t in trig:
        for s in seeds(t["headline"]):
            if s not in seen:
                seen.add(s)
                pools[t["change"]].append({"seed": s, "headline": t["headline"], "change": t["change"]})
    print(f"seeds: {sum(len(v) for v in pools.values())} distinct")
    queues = [list(v) for v in pools.values()]            # round robin: every change word gets its turn
    while queues and len(seed_rows) < 260:
        for q in list(queues):
            if q and len(seed_rows) < 260:
                seed_rows.append(q.pop(0))
            if not q:
                queues.remove(q)
    print(f"probing: {len(seed_rows)} seeds from {len(pools)} change words")

    cands, by_seed = [], defaultdict(list)
    for i, row in enumerate(seed_rows, 1):
        for q in (row["seed"], "why " + row["seed"]):
            for s in suggest(q):
                s = s.strip()
                if keep(s) and s.lower() != row["seed"] and s not in by_seed[row["seed"]]:
                    by_seed[row["seed"]].append(s)
                    cands.append({"query": s, "seed": row["seed"], "headline": row["headline"],
                                  "change": row["change"]})
            time.sleep(0.15)
        if i % 40 == 0:
            print(f"  {i}/{len(seed_rows)} seeds -> {len(cands)} candidates", flush=True)

    (OUT / "candidates.json").write_text(json.dumps(cands, indent=1))
    (OUT / "seeds.json").write_text(json.dumps(seed_rows, indent=1))
    print(f"\ncandidates: {len(cands)} from {len([k for k, v in by_seed.items() if v])} seeds")
    print(f"change words that produced any: "
          f"{dict(Counter(c['change'] for c in cands).most_common(8))}")
    print(f"\nseeds with the most: ")
    for seed, qs in sorted(by_seed.items(), key=lambda kv: -len(kv[1]))[:12]:
        print(f"  {seed:34s} {len(qs):>3}  e.g. {qs[0][:60]}")


if __name__ == "__main__":
    main()
