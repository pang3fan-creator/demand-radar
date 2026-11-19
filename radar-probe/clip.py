"""从一个梗名，到一套能直接喂给模型的源视频。

链路（全部实测过，2026-11-07）：
  1. Apify `logiover/tiktok-hashtag-video-scraper` 按 hashtag 搜视频，$0.005/条
  2. 挑一条（默认播放量最高），用 `clockworks/tiktok-video-scraper` 的下载 add-on 抓下来
  3. 从 Apify KV store 取回 mp4（带 token，免费）
  4. ffmpeg 转成 9:16（模糊背景填充，不裁掉画面内容）+ 切出 6 / 12 / 18 秒三段

成本：搜 2 条 $0.010 + 下载 1 条约 $0.04 ≈ **$0.05/词**。

用法:
  python3 local/radar-probe/clip.py knightcat                 # 下载并切好，落在 local/radar-probe/clips/knightcat/
  python3 local/radar-probe/clip.py knightcat --list          # 只看候选，不下载
  python3 local/radar-probe/clip.py knightcat --index 1       # 挑第 2 条
  python3 local/radar-probe/clip.py knightcat --start 8       # 从第 8 秒开始截

注意：切出来的片段还要人看一眼——模型会拒绝没有清晰人物的视频。
"""
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "clips"
SEARCH_ACTOR = "logiover~tiktok-hashtag-video-scraper"
FETCH_ACTOR = "clockworks~tiktok-video-scraper"
UA = {"content-type": "application/json"}
DURATIONS = (6, 12, 18)


def env(key):
    value = os.environ.get(key)
    if value:
        return value
    for line in (HERE.parent / ".env").read_text().splitlines():
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit(f"缺环境变量 {key}")


def healthy(token):
    """这个号的额度还能不能用。Free 计划用完会直接 403 平台级封锁。"""
    try:
        with urllib.request.urlopen(f"https://api.apify.com/v2/users/me/limits?token={token}", timeout=20) as r:
            data = json.loads(r.read().decode()).get("data", {})
        used = (data.get("current") or {}).get("monthlyUsageUsd") or 0
        cap = (data.get("limits") or {}).get("maxMonthlyUsageUsd") or 0
        return used < cap
    except Exception:
        return False


def pick_token(explicit=None):
    """显式给了就用；否则按主号、备用号的顺序挑第一个还有额度的。"""
    if explicit:
        return explicit
    for name in ("APIFY_TOKEN", "APIFY_TOKEN_BACKUP"):
        try:
            token = env(name)
        except SystemExit:
            continue
        if healthy(token):
            return token
    sys.exit("两个 Apify 号都没额度了，等下个月重置或再注册一个")


def run_actor(actor, payload, token, timeout=260):
    url = (f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items"
           f"?token={token}&timeout={timeout}")
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout + 30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:300]
        if e.code in (402, 403) and "usage" in body.lower():
            sys.exit(f"{actor}: 这个 Apify 号的额度用完了（换账号或等下月重置）")
        sys.exit(f"{actor} 出错 {e.code}: {body}")


def search(term, token, limit, sort="views"):
    rows = run_actor(SEARCH_ACTOR, {"terms": [term], "maxVideosPerTerm": limit,
                                    "maxResults": limit, "sortBy": sort}, token)
    if isinstance(rows, dict):
        sys.exit(f"搜索失败：{json.dumps(rows)[:300]}")
    return rows


def fetch(post_url, token):
    """下载视频到 Apify KV store，返回 mediaUrls。"""
    rows = run_actor(FETCH_ACTOR, {"postURLs": [post_url], "shouldDownloadVideos": True,
                                  "shouldDownloadCovers": False}, token, timeout=280)
    if isinstance(rows, dict):
        sys.exit(f"下载失败：{json.dumps(rows)[:300]}")
    for row in rows:
        for url in row.get("mediaUrls") or []:
            if url.endswith(".mp4"):
                return url
    sys.exit("下载成功但没拿到 mp4 地址")


def download(url, token, dest):
    # KV store 的地址要带 token，否则 insufficient-permissions
    sep = "&" if "?" in url else "?"
    req = urllib.request.Request(f"{url}{sep}token={token}", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        dest.write_bytes(r.read())
    return dest.stat().st_size


def content_box(src):
    """探出画面真正的区域，去掉源视频里自带的黑边。

    TikTok 上有大量「宽屏内容 + 上下黑边」的视频（knightcat 就是这样：容器 720x960，
    真实画面只有 720x324）。不先裁掉，后面怎么缩放都还是黑的。
    """
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(src), "-vf", "cropdetect=24:2:0",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    boxes = [m for m in (line.split("crop=")[-1].strip() for line in out.splitlines() if "crop=" in line)]
    if not boxes:
        return None
    # 取出现最多的那个，镜头切换时个别帧会给出别的框
    return max(set(boxes), key=boxes.count)


def vertical(src, dest, start, seconds, width=720, height=1280, crop=None):
    """9:16，用模糊放大版铺满背景，前景等比缩放居中，不裁掉内容。"""
    # 同一个输入流要用两次，必须先 split，否则第二路是空的（第一版就是这样，出来上下纯黑）
    cut = f"crop={crop}," if crop else ""
    vf = (
        f"[0:v]{cut}split=2[a][b];"
        f"[a]scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},boxblur=24:2[bg];"
        f"[b]scale={width}:-2[fg];"
        f"[bg][fg]overlay=0:(H-h)/2,format=yuv420p"
    )
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", str(seconds), "-i", str(src),
           "-filter_complex", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(dest)]
    subprocess.run(cmd, check=True)
    return dest


def main():
    sys.path.insert(0, str(HERE))
    from env import load
    load()
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    term = sys.argv[1]
    token = pick_token()

    def opt(name, default=None):
        if name not in sys.argv:
            return default
        return sys.argv[sys.argv.index(name) + 1]

    limit = int(opt("--limit", 3))
    rows = search(term, token, limit)
    if not rows:
        sys.exit(f"#{term} 没搜到视频")

    print(f"#{term} 搜到 {len(rows)} 条：\n")
    for i, r in enumerate(rows):
        print(f"  [{i}] {r.get('playCount', 0):>12,} 播放  {r.get('durationSec', 0):>3}s  "
              f"{r.get('width')}x{r.get('height')}  {(r.get('description') or '')[:44]}")
    if "--list" in sys.argv:
        return

    index = int(opt("--index", 0))
    pick = rows[index]
    target = OUT / term
    target.mkdir(parents=True, exist_ok=True)
    src = target / "source.mp4"

    print(f"\n下载 [{index}] {pick['url']}")
    size = download(fetch(pick["url"], token), token, src)
    print(f"  {src.name}  {size / 1024 / 1024:.1f} MB")

    total = float(pick.get("durationSec") or 0)
    start = float(opt("--start", 0))
    box = content_box(src)
    if box:
        print(f"  去掉自带黑边：{box}")
    made = []
    for seconds in DURATIONS:
        if seconds > total - start:
            print(f"  跳过 {seconds}s：源片从这个位置起只有 {total - start:.0f}s")
            continue
        out = target / f"{term}-{seconds}s.mp4"
        vertical(src, out, start, seconds, crop=box)
        made.append(out)
        print(f"  {out.name}  {out.stat().st_size / 1024 / 1024:.1f} MB")

    if not made:
        sys.exit("一个片段都没切出来，检查 --start 和源片长度")
    print(f"\n落在 {target}")
    print("下一步：看一眼片段里有没有清晰的人/角色，再把三段传到 R2 的 templates/")


if __name__ == "__main__":
    main()
