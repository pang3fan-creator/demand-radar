"""读项目根目录的 .env。

独立成项目以后不再依赖外面 export。每个脚本 main() 开头调 load()，
重复调用无害（setdefault，不覆盖已有的环境变量）。

2026-12-14 起这几把 key 只在 macOS 登录钥匙串里（account 是 $USER），不再放 .env。
load() 从钥匙串补，.env 里就算还留着同名旧值也不用——旧值会把调用打回 401。

2026-12-22：Cloudflare 的两项合并存在一条 `CLOUDFLARE_CREDENTIALS_JSON` 里（一行 JSON，
字段 CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN）。优先读它；读不到再退回旧的
`CLOUDFLARE_API_TOKEN` 单条，旧条目删掉也不影响。
"""
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYCHAIN = ("GITHUB_TOKEN", "AISA_API_KEY")
CLOUDFLARE_ITEM = "CLOUDFLARE_CREDENTIALS_JSON"
SECRETS = ("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "GITHUB_TOKEN", "AISA_API_KEY")


def keychain(name: str) -> str | None:
    """从 macOS 登录钥匙串取一把 key，取不到返回 None。"""
    try:
        r = subprocess.run(["security", "find-generic-password",
                            "-a", os.environ.get("USER", ""), "-s", name, "-w"],
                           capture_output=True, text=True, timeout=10)
    except Exception:
        return None
    return (r.stdout.strip() or None) if r.returncode == 0 else None


def load() -> list[str]:
    """把 .env 和钥匙串里的键塞进 os.environ。返回这次新加的键名（不打印值）。"""
    f = ROOT / ".env"
    added = []
    if f.exists():
        for line in f.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if k and k not in os.environ and k not in SECRETS:
                os.environ[k] = v
                added.append(k)
    for k in KEYCHAIN:
        if not os.environ.get(k):
            v = keychain(k)
            if v:
                os.environ[k] = v
                added.append(k)
    if not os.environ.get("CLOUDFLARE_API_TOKEN") or not os.environ.get("CLOUDFLARE_ACCOUNT_ID"):
        raw = keychain(CLOUDFLARE_ITEM)
        if raw:
            try:
                cf = json.loads(raw)
            except ValueError:
                cf = {}
            for k in ("CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"):
                if not os.environ.get(k) and cf.get(k):
                    os.environ[k] = str(cf[k])
                    added.append(k)
    if not os.environ.get("CLOUDFLARE_API_TOKEN"):      # 兜底：旧单条还在就读它
        v = keychain("CLOUDFLARE_API_TOKEN")
        if v:
            os.environ["CLOUDFLARE_API_TOKEN"] = v
            added.append("CLOUDFLARE_API_TOKEN")
    return added
