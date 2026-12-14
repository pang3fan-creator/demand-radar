"""每次跑付费脚本，前后各读一次 AISA 已用金额，差值记进 spend.md。

为什么要有这个：
  2026-11-08 有人在词根 rising 脚本里把 volumes() 的 cost 丢进 `_c`，
  脚本自报「花费 $0.048」，实际花了约 $4.9。查账时第一反应还怀疑是别人花的——
  因为脚本从没说过真话。

  这个模块不信脚本的自报，只信 AISA 的账。跑前跑后各读一次，差值就是真花的钱。

用法（在脚本里）:
    from spend import meter
    m = meter("monitor")
    ...跑...
    m.done("36 条候选")

单看当前已用:
    python3 radar-probe/spend.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "spend.md"
BASE = os.environ.get("AISA_API_BASE_URL", "https://api.aisa.one")


def _key() -> str:
    k = os.environ.get("AISA_API_KEY", "").strip()
    if k:
        return k
    # 单独跑 spend.py 时没人调过 env.load()，AISA_API_KEY 还在钥匙串里。
    try:
        import sys
        sys.path.insert(0, str(HERE))
        from env import load
        load()
        k = os.environ.get("AISA_API_KEY", "").strip()
        if k:
            return k
    except Exception:
        pass
    p = Path.home() / ".aisa" / "key"
    return p.read_text().strip() if p.exists() else ""


def used() -> int | None:
    """这个 key 过去 24 小时的已用金额（micros USD）。读不到返回 None。"""
    if not _key():
        return None
    now = int(dt.datetime.now().timestamp())
    url = f"{BASE}/v1/usage?start_time={now - 86400}&end_time={now}"
    try:
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {_key()}"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return int(json.loads(r.read())["totals"]["charged_micros_usd"])
    except Exception:
        return None


# 2026-11-14 实测：AISA 的日账是延迟结算的。
# 一次 whois 查询接口报了 $0.1212，但紧接着读日账差值还是 0，
# 五分钟后再看 11-14 那天是 $0.1392（= 0.006 + 0.008 + 0.1212），对得上。
# 所以：接口自己报了 cost 的，以接口为准（作为 extra_micros 传进来）；
# 日账差值只能当交叉校验，确认总数别漏。


class meter:
    """with 块或显式 done()，记一次运行的真实花费。"""

    def __init__(self, label: str):
        self.label = label
        self.t0 = dt.datetime.now()
        self.before = used()

    def done(self, note: str = "", extra_micros: int = 0, extra_label: str = "") -> float:
        """extra_micros：不走 AISA 的付费调用（如 GoAnyAPI 的 Trends），由脚本按
        API 返回的 costCredits 累计。GoAnyAPI 没有余额接口，但每次响应都带 costCredits，
        所以这个数可信。"""
        after = used()
        aisa = 0 if (self.before is None or after is None) else max(after - self.before, 0)
        if self.before is None or after is None:
            print("  注意：读不到 AISA 用量，AISA 那部分花费未知")
        total = aisa + extra_micros
        parts = []
        if extra_micros:
            parts.append(f"{extra_label or '其他'} ${extra_micros / 1e6:.4f}")
        parts.append(f"AISA ${aisa / 1e6:.4f}")
        print(f"  实花 ${total / 1e6:.4f}（{' + '.join(parts)}）")
        self._write(total / 1e6, note)
        return total / 1e6

    def _write(self, cost: float, note: str):
        new = not LEDGER.exists()
        with LEDGER.open("a") as f:
            if new:
                f.write("# 每次跑的真实花费（AISA 读数）\n\n"
                        "| 时间 | 脚本 | 花费 | 说明 |\n|---|---|---|---|\n")
            f.write(f"| {self.t0:%m-%d %H:%M} | `{self.label}` | ${cost:.4f} | {note} |\n")


if __name__ == "__main__":
    u = used()
    print("读不到用量" if u is None else f"过去 24 小时已用 ${u / 1e6:.4f}")
    if LEDGER.exists():
        rows = [l for l in LEDGER.read_text().splitlines() if l.startswith("| ")]
        body = [l for l in rows if not l.startswith("| 时间")]
        total = sum(float(l.split("|")[3].strip().lstrip("$")) for l in body if "$" in l)
        print(f"\n账本 {len(body)} 条，合计 ${total:.4f}")
        for l in body[-8:]:
            print(l)
