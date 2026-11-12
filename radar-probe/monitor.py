"""盯大厂的更新日志，比趋势更早拿到模型名和新限制。

为什么这条比词根 rising 早：
  新模型/新限制上线 → 当天就有人遇到问题 → 搜索暴涨 → 趋势要再过几天才看得见。
  而 Runway 的 changelog 一页里同时挂着 Seedance 2.5、Kling 3.0、Wan 3.0、Nano Banana 2 Lite
  ——各家模型会在首批集成者的更新页上抢着出现，比自己的发布会更早。

价格：全免费。只是抓页面做 diff。

用法:
  python3 local/radar-probe/monitor.py            # 抓一轮，报告新增
  python3 local/radar-probe/monitor.py --reset    # 清掉基线，下次全部当新的
"""
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "monitor-state.json"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0"}

# 2026-11-08 实测可用性。可抓的才放这里；抓不到的记在下面「需要人工看」。
FEEDS = {
    # 模型名最早出现的地方：首批集成者会在自家 changelog 里抢着写
    "runway": "https://runway.com/changelog",
    "replicate": "https://replicate.com/changelog",
    # 官方发布
    "openai_news": "https://openai.com/news/rss.xml",   # 新闻页 403，RSS 可抓
    "xai_release": "https://docs.x.ai/developers/release-notes",
    # 限制类公告（水印 / 合规 / 政策）
    "anthropic_news": "https://www.anthropic.com/news",
    "elevenlabs": "https://elevenlabs.io/docs/changelog.md",
    "vertex": "https://docs.cloud.google.com/vertex-ai/generative-ai/docs/release-notes",
}

# 这些服务器抓不到，只能人工或浏览器看
MANUAL = [
    ("platform.openai.com/docs/changelog", "OpenAI API changelog", "403 Cloudflare"),
    ("docs.claude.com/en/release-notes/api", "Anthropic API release notes", "区域限制"),
    ("ai.google.dev/gemini-api/docs/changelog", "Gemini API changelog", "JS 空壳"),
    ("help.openai.com", "OpenAI 帮助中心（水印/C2PA）", "需 site: 搜索"),
]

# 只保留「像新东西」的行：带日期、或带模型名、或带限制类关键词
DATED = re.compile(r"(20\d{2}[-/年]\s?\d{1,2}|"
                   r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2})", re.I)
MODELISH = re.compile(r"\b(seedance|seedream|kling|wan\s?\d|nano banana|sora|veo|grok|"
                      r"midjourney|flux|higgsfield|gemini|claude|gpt-?\d|llama|qwen)\b", re.I)
LIMIT = re.compile(r"\b(watermark|c2pa|content credential|provenance|metadata|deprecat|"
                   r"retire|remove|policy|safeguard|limit)\b", re.I)


def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        return f"__ERR__{type(e).__name__}: {str(e)[:60]}"


def lines_of(html):
    """粗提取：去标签、去脚本、留有内容的行。不追求精确，只求 diff 稳定。"""
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", "\n", text)
    out = []
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        if 8 <= len(line) <= 200:
            out.append(line)
    return out


def interesting(lines):
    """挑出值得看的新行。"""
    return [l for l in lines if DATED.search(l) or MODELISH.search(l) or LIMIT.search(l)]


def main():
    reset = "--reset" in sys.argv
    state = {} if reset or not STATE.exists() else json.loads(STATE.read_text())
    print(f"抓 {len(FEEDS)} 个源\n")

    report = []
    for name, url in FEEDS.items():
        body = fetch(url)
        if body.startswith("__ERR__"):
            print(f"  ✗ {name:16s} {body[7:]}")
            continue
        lines = interesting(lines_of(body))
        digest = hashlib.sha256("\n".join(lines).encode()).hexdigest()
        old = state.get(name) or {}
        fresh = [l for l in lines if l not in set(old.get("lines") or [])]

        if old.get("digest") == digest:
            print(f"  · {name:16s} 无变化（{len(lines)} 行）")
        elif not old:
            print(f"  + {name:16s} 首次抓取，基线 {len(lines)} 行")
        else:
            print(f"  ★ {name:16s} 变了：{len(fresh)} 条新行")
            report.append((name, url, fresh[:12]))
        state[name] = {"digest": digest, "lines": lines[:800]}

    STATE.write_text(json.dumps(state, ensure_ascii=False))

    if report:
        print("\n=== 新增 ===")
        for name, url, items in report:
            print(f"\n【{name}】{url}")
            for it in items:
                print(f"   {it[:120]}")
    else:
        print("\n今天没有新增。")

    print("\n需要人工/浏览器看的：")
    for url, label, why in MANUAL:
        print(f"   {label:28s} {url}  （{why}）")
    print("\n更早的信号在帮助中心的定点搜索，每天一次：")
    for q in ('site:support.claude.com watermark', 'site:help.openai.com c2pa',
              'site:ai.google.dev synthid', 'site:help.openai.com watermark'):
        print(f"   {q}")


if __name__ == "__main__":
    main()
