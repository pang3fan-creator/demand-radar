"""盯新注册的域名——比搜索信号早几个月的那一层。

为什么做这个：
  2026-11-14 三次验证同一个结构：
    claude watermark remover  域名 2026-08-10 注册，我们 11-08 才看见（差 3 个月）
    synthid remover           域名 2026-08-14 注册，我们 11-14 才看见（差 3 个月）
    c2pa remover              域名 2026-06-18 注册，我们 11-14 才看见（差 5 个月）
  每一次都是域名注册在前、搜索信号在后。
  **搜索量是「结果」，域名注册是「判断」。**

  DataForSEO 的 whois overview 支持按注册日期 + 域名 LIKE 模式筛，
  一次查询约 $0.12，最多返回 30 个域名。

用法:
  python3 local/radar-probe/newdomains.py                  # 默认 %remover%，最近 14 天
  python3 local/radar-probe/newdomains.py --days 30
  python3 local/radar-probe/newdomains.py --patterns %remover% %watermark%   # 每个都算一次钱
  python3 local/radar-probe/newdomains.py --dry            # 只算钱，不调接口
"""
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "newdomains"
# 2026-11-14 实测：成本随窗口变，不是一个固定值
COST_7D = 0.1212      # %remover% 最近 7 天
COST_30D = 0.1510     # %remover% 最近 30 天（含一次上游 500）
COST_PER_QUERY = COST_7D

# 域名里带这些词的，说明有人在下注一个「动作」
PATTERNS = ["%remover%", "%watermark%", "%detector%", "%humanizer%",
            "%generator%", "%downloader%", "%converter%", "%upscaler%"]


def main():
    sys.path.insert(0, str(HERE))
    from env import load
    load()
    args = sys.argv[1:]
    days = 14
    if "--days" in args:
        days = int(args[args.index("--days") + 1])
    patterns = [PATTERNS[0]]
    if "--patterns" in args:
        i = args.index("--patterns")
        patterns = [a for a in args[i + 1:] if not a.startswith("--")]
    dry = "--dry" in args

    print(f"{len(patterns)} 个模式 · 最近 {days} 天 · 预计 ${COST_PER_QUERY * len(patterns):.2f}")
    for p in patterns:
        print(f"   {p}")
    if dry:
        print("\n--dry：没调接口，没花钱")
        return

    sys.path.insert(0, str(HERE))
    from spend import meter
    sys.path.insert(0, str(HERE.parent))
    from radar import aisa

    m = meter("newdomains")
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat() + " 00:00:00 +00:00"
    total_cost, rows = 0, []
    for p in patterns:
        task = {"limit": 30, "order_by": ["created_datetime,desc"],
                "filters": [["created_datetime", ">", since], "and",
                            ["domain", "like", p]]}
        try:
            res, cost = aisa.rest("domain_analytics/whois/overview/live", task)
        except Exception as e:
            print(f"   {p} 失败：{str(e)[:120]}")
            continue
        total_cost += cost
        items = res.get("items") or []
        print(f"   {p} → {len(items)} 个域名，接口报 ${cost / 1e6:.4f}")
        for it in items:
            rows.append({"pattern": p, "domain": it.get("domain"),
                         "created": str(it.get("created_datetime"))[:10]})

    # 接口自报的 cost 比 AISA 日账准，而且 AISA 日账会延迟结算，所以以接口为准
    m.done(f"{len(patterns)} 个模式，命中 {len(rows)} 个域名",
           extra_micros=total_cost, extra_label="DataForSEO")

    if not rows:
        print("\n一个都没有。")
        print("含义：要么这 {days} 天真的没人注册这类域名，".replace("{days}", str(days)))
        print("      要么 DataForSEO 的 whois 库只收录已经有流量的站（那就看不到刚注册的空站）。")
        return

    OUT.mkdir(exist_ok=True)
    (OUT / f"{dt.date.today()}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    print(f"\n=== 新注册的 ===")
    for r in sorted(rows, key=lambda x: x["created"], reverse=True)[:30]:
        print(f"   {r['created']}  {r['domain']:34s} {r['pattern']}")
    print(f"\n写进 {OUT / f'{dt.date.today()}.json'}")
    print("\n下一步：挑看着像「动作词」的，用 judge.py 验第一页（$0.006/个）")


if __name__ == "__main__":
    main()
