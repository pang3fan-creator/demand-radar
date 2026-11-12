"""补上补全的另一半：`<词干> ai`（后缀形）。

我们的快照只抓「ai + 空格 + 字母」，只能看见 `ai hotel lobby`；
而 `hotel lobby ai` 是另一个独立的建议串，完全看不见。

这个脚本拿已知的词干（来自快照里的 `ai xxx` 补全），反过来查一次 `<词干> ai`，
把后缀形补进语料。免费，只是慢。

用法:
  python3 local/radar-probe/suffix.py [词干数上限]
"""
import concurrent.futures as cf
import datetime as dt
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from demand import heads, suggest  # noqa: E402

OUT = HERE / "suffix"
STOP = re.compile(r"^(ai|the|a|an|how|what|why|when|which|best|free)$")


def load_heads():
    """最近一份快照里所有的词干，按出现次数排。"""
    files = sorted((HERE / "snapshots").glob("*.json"))
    if not files:
        sys.exit("先跑 demand.py snapshot")
    state = json.loads(files[-1].read_text())
    ranked = sorted(heads(state).items(), key=lambda kv: -kv[1][0])
    return [h for h, _ in ranked if h and not STOP.match(h)]


def probe(head):
    """查 `<词干> ai`，只留真的带 ai 的建议。"""
    got = suggest(f"{head} ai")
    return head, [s for s in got if re.search(r"\bai\b", s, re.I)]


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    hs = load_heads()
    if limit:
        hs = hs[:limit]
    print(f"{len(hs)} 个词干，逐个查「<词干> ai」（免费，但慢）")

    started = time.time()
    results, done = {}, 0
    with cf.ThreadPoolExecutor(8) as ex:
        for head, hits in ex.map(probe, hs):
            done += 1
            if hits:
                results[head] = hits
            if done % 200 == 0:
                print(f"  {done}/{len(hs)}  有后缀形的 {len(results)} 个  用时 {time.time() - started:.0f}s")

    today = dt.date.today().isoformat()
    OUT.mkdir(exist_ok=True)
    (OUT / f"{today}.json").write_text(json.dumps(results, ensure_ascii=False, indent=1))

    print(f"\n{len(hs)} 个词干里，{len(results)} 个有后缀形（{len(results) / max(1, len(hs)):.0%}）")
    print(f"结果：{OUT / f'{today}.json'}  用时 {time.time() - started:.0f}s\n")
    for head, hits in list(results.items())[:25]:
        print(f"  {head:22s} {hits[:2]}")


if __name__ == "__main__":
    main()
