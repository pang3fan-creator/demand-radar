"""Round 2: does a *new* thing (policy, device, feature, price) create *consumer* questions?

The autocomplete round in harvest.py proves consumer language exists in volume, but those
queries are evergreen. This round seeds autocomplete with things that just changed, then
keeps only plain-language questions a normal person would type.
"""
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

# Things that changed recently for an ordinary person: rules, money, devices, features.
TRIGGERS = [
    "real id", "do i need a passport", "new tariff", "student loan forgiveness",
    "iphone 17", "ios 26", "galaxy s26", "windows 11 update",
    "ai overview", "chatgpt", "meta ai", "gemini",
    "ozempic", "creatine", "protein",
    "mortgage rates", "home insurance", "electricity bill",
    "tariffs on", "price increase", "recall",
    "how to turn off", "how to opt out", "how to delete",
    "is it safe to", "can i still",
]
PATTERNS = ["", "how to", "why is", "do i need", "is it", "can i"]

DEV = re.compile(
    r"\b(api|sdk|cli|repo|github|llm|gpu|cuda|pytorch|huggingface|fine-?tun\w*|quantiz\w*|"
    r"embedding|inference|checkpoint|benchmark|prompt|mcp|kubernetes|docker)\b", re.I)


def suggest(q: str) -> list[str]:
    url = ("https://suggestqueries.google.com/complete/search?client=firefox&hl=en&gl=us&q="
           + urllib.parse.quote(q))
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "replace"))[1]
    except Exception as e:
        print(f"  ! {q!r}: {e}")
        return []


def main() -> None:
    seen: dict[str, str] = {}
    for t in TRIGGERS:
        for p in PATTERNS:
            q = f"{p} {t}".strip()
            for h in suggest(q):
                if not DEV.search(h):
                    seen.setdefault(h, t)
            time.sleep(0.2)

    rows = sorted(seen.items())
    with open(Path(__file__).resolve().parent / "triggered.json", "w") as f:
        json.dump([{"query": q, "trigger": t} for q, t in rows], f, indent=1)
    print(f"{len(rows)} plain-language queries tied to a recent change\n")
    for q, t in rows:
        print(f"  [{t:22s}] {q}")


if __name__ == "__main__":
    main()
