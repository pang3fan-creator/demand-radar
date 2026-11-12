"""Free-only harvest: what ordinary people are typing, in their own words.

Sources:
  - Google autocomplete (real-time, volume-gated, plain language)
  - Google Trends daily RSS for US (today's actual spikes)
No API key, no cost. Output: candidates.json next to this file
"""
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

# Consumer jobs, not AI releases. Each seed is a stem a normal person types.
SEEDS = [
    # home / repair
    "how to get rid of", "why is my house", "how to fix a", "how much does it cost to replace",
    "my dishwasher", "my washing machine", "my dryer",
    # phone / tech-support (consumer, not developer)
    "why is my iphone", "why does my phone", "how to fix my phone", "my phone keeps",
    "how to free up space on", "why is my wifi",
    # money / household
    "how to save money on", "is it worth it to", "how much is", "why is my electric bill",
    "how to lower my", "can i get rid of",
    # health / body (the biggest consumer demand there is)
    "why do i", "how to stop", "why does my body", "how long does it take to",
    # food / kitchen
    "how to cook", "why is my chicken", "how long to bake", "can you freeze",
    # pets
    "why does my dog", "why does my cat", "how much should i feed",
    # car
    "why is my car", "how often should i change", "what does it mean when my car",
    # travel / shopping
    "is it cheaper to", "do i need", "how early should i",
    # appearance / self (huge consumer volume)
    "how to make my hair", "why is my skin", "how to get rid of dark",
]

# Anything that smells like the 1%: AI labs, models, dev tooling.
DEV = re.compile(
    r"\b(api|sdk|cli|repo|github|llm|gpu|cuda|pytorch|huggingface|fine-?tun\w*|quantiz\w*|"
    r"transformer|embedding|inference|checkpoint|benchmark|token|prompt|agent|mcp|server|"
    r"kubernetes|docker|npm|pypi|openai|anthropic|claude|gpt|gemini|llama|qwen|deepseek|"
    r"mistral|sora|veo|kling|nemotron|lfm\d?|flux|midjourney)\b", re.I)


def suggest(q: str) -> list[str]:
    url = ("https://suggestqueries.google.com/complete/search?client=firefox&hl=en&gl=us&q="
           + urllib.parse.quote(q))
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        raw = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "replace")
        return json.loads(raw)[1]
    except Exception as e:
        print(f"  ! suggest failed {q!r}: {e}")
        return []


def trends_rss(geo="US") -> list[dict]:
    url = f"https://trends.google.com/trending/rss?geo={geo}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        xml = urllib.request.urlopen(req, timeout=15).read()
    except Exception as e:
        print(f"  ! rss failed: {e}")
        return []
    ns = {"ht": "https://trends.google.com/trending/rss"}
    out = []
    for item in ElementTree.fromstring(xml).iter("item"):
        title = (item.findtext("title") or "").strip()
        traffic = (item.findtext("ht:approx_traffic", namespaces=ns) or "").strip()
        if title:
            out.append({"query": title, "traffic": traffic, "src": "trends-rss"})
    return out


def main() -> None:
    found: dict[str, dict] = {}
    for seed in SEEDS:
        hits = suggest(seed)
        for h in hits:
            found.setdefault(h, {"query": h, "seed": seed, "src": "autocomplete"})
        print(f"{len(hits):2d}  {seed}")
        time.sleep(0.25)

    # one more level on the most consumer-looking suggestions (more specific long tails)
    level2 = [q for q in list(found) if len(q.split()) >= 4][:20]
    for q in level2:
        for h in suggest(q):
            found.setdefault(h, {"query": h, "seed": q, "src": "autocomplete-2"})
        time.sleep(0.25)

    spikes = trends_rss("US")

    rows = list(found.values())
    dev = [r for r in rows if DEV.search(r["query"])]
    clean = [r for r in rows if not DEV.search(r["query"])]

    # Shape: is it a question / a job, in plain words?
    question = re.compile(r"^(how|why|what|when|where|which|can|do|does|is|are|should|will|my)\b", re.I)
    clean.sort(key=lambda r: (not question.search(r["query"]), r["query"]))

    out = {
        "autocomplete_total": len(rows),
        "dev_smelling": len(dev),
        "clean": len(clean),
        "candidates": clean,
        "dev_examples": [d["query"] for d in dev[:15]],
        "trends_us_today": spikes[:20],
        "seeds": SEEDS,
    }
    with open(Path(__file__).resolve().parent / "candidates.json", "w") as f:
        json.dump(out, f, indent=1)

    print(f"\nautocomplete {len(rows)}  dev-smelling {len(dev)}  clean {len(clean)}")
    print(f"trends US today: {len(spikes)}")
    print("\n--- clean sample (question-shaped first) ---")
    for r in clean[:25]:
        print("  ", r["query"])
    print("\n--- dev-smelling sample (what the radar would have caught) ---")
    for d in dev[:10]:
        print("  ", d["query"])
    print("\n--- US spikes today ---")
    for s in spikes[:12]:
        print(f"   {s['traffic']:>7}  {s['query']}")


if __name__ == "__main__":
    main()
