"""读项目根目录的 .env。

独立成项目以后不再依赖外面 export。每个脚本 main() 开头调 load()，
重复调用无害（setdefault，不覆盖已有的环境变量）。
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load() -> list[str]:
    """把 .env 里的键塞进 os.environ。返回这次新加的键名（不打印值）。"""
    f = ROOT / ".env"
    if not f.exists():
        return []
    added = []
    for line in f.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v
            added.append(k)
    return added
