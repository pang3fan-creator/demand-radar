"""读项目根目录的 .env。

独立成项目以后不再依赖外面 export。每个脚本 main() 开头调 load()，
重复调用无害（setdefault，不覆盖已有的环境变量）。

2026-12-14 起 AISA_API_KEY 只在 macOS 登录钥匙串里（account 是 $USER），不再放 .env。
load() 从钥匙串补，.env 里就算还留着同名旧值也不用——旧值会把调用打回 401。

2026-12-22：只读本项目真正用到的 key。Cloudflare 和 GITHUB_TOKEN 没有代码用，已从
名单里删掉（钥匙串项还在，别的项目用）。需要时再加回来。
"""
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYCHAIN = ("AISA_API_KEY",)
SECRETS = ("AISA_API_KEY",)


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
    return added
