"""影片頁的預覽圖：VOA 影片節目的 RSS 每集沒有自己的圖，用 ffmpeg 從影片第幾秒截一張小圖。
輸出 data/podcast/thumbs/<代號>.jpg 和 data/podcast/thumbs.json（影片網址 → 圖檔名）。
每次最多做 N 張（預設 60），做過的不重做。用法：python web_video_thumbs.py data [N]
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

FEEDS = ["voa-minute", "voa-movies", "voa-grammar-tv", "voa-pron"]  # 要跟 app.js 的 VIDEO_FEEDS 一樣


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    out = root / "podcast" / "thumbs"
    out.mkdir(parents=True, exist_ok=True)
    idx_f = root / "podcast" / "thumbs.json"
    idx = json.loads(idx_f.read_text("utf-8")) if idx_f.exists() else {}
    done = fail = 0
    for fid in FEEDS:
        f = root / "podcast" / f"{fid}.json"
        if not f.exists():
            continue
        for ep in json.loads(f.read_text("utf-8")).get("episodes", [])[:60]:
            url = ep.get("audio") or ""
            if not url.endswith(".mp4") and ".mp4?" not in url:
                continue
            name = hashlib.sha1(url.encode()).hexdigest()[:16] + ".jpg"
            if url in idx and (out / name).exists():
                continue
            if done + fail >= limit:
                break
            # 第 4 秒通常已經過了片頭黑畫面；寬 320、品質中等，一張大約 10～20 KB
            cmd = ["ffmpeg", "-loglevel", "error", "-y", "-ss", "4", "-i", url, "-frames:v", "1", "-vf", "scale=320:-2", "-q:v", "6", str(out / name)]
            try:
                subprocess.run(cmd, timeout=60, check=True)
                if (out / name).stat().st_size > 1500:
                    idx[url] = name
                    done += 1
                else:
                    fail += 1
            except Exception as e:  # 影片抓不到就下次再試
                fail += 1
                print(f"{fid}：截圖失敗 {url[-40:]}（{e.__class__.__name__}）")
    idx_f.write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"影片預覽圖：新做 {done} 張，失敗 {fail} 張，共 {len(idx)} 張")


if __name__ == "__main__":
    main()
