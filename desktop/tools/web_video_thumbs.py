"""影片頁的預覽圖：VOA 影片節目的 RSS 每集沒有自己的圖，用 ffmpeg 從影片第幾秒截一張小圖。
輸出 data/podcast/thumbs/<代號>.jpg 和 data/podcast/thumbs.json（影片網址 → 圖檔名）。
每次最多做 N 張（預設 60），做過的不重做。用法：python web_video_thumbs.py data [N]
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

READ = ["voa-asitis", "voa-science", "voa-words", "voa-teacher"]  # 要跟 app.js 的 READ_FEEDS 一樣
FEEDS = ["voa-minute", "voa-movies", "voa-grammar-tv", "voa-pron"]  # 要跟 app.js 的 VIDEO_FEEDS 一樣


def covers(root):
    """聽力頁每個 Podcast 節目的封面小圖（RSS 的原圖常常 3000×3000，手機載很久）：縮成 160 寬"""
    out = root / "podcast" / "covers"
    out.mkdir(parents=True, exist_ok=True)
    cf = root / "podcast" / "covers.json"
    idx = json.loads(cf.read_text("utf-8")) if cf.exists() else {}
    feeds = json.loads((root / "podcast" / "feeds.json").read_text("utf-8")) if (root / "podcast" / "feeds.json").exists() else []
    n = 0
    for f in feeds:
        fid = f["id"]
        p = root / "podcast" / f"{fid}.json"
        if not p.exists():
            continue
        img = (json.loads(p.read_text("utf-8")) or {}).get("image") or ""
        if not img or (idx.get(fid, {}).get("src") == img and (out / f"{fid}.jpg").exists()):
            continue
        try:
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", img, "-vf", "scale=160:-2", "-q:v", "5", str(out / f"{fid}.jpg")], timeout=40, check=True)
            idx[fid] = {"src": img, "f": f"{fid}.jpg"}
            n += 1
        except Exception as e:  # noqa: BLE001
            print(f"{fid}：封面縮圖失敗（{e.__class__.__name__}）")
    cf.write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"節目封面：新做 {n} 張，共 {len(idx)} 張")


def read_thumbs(root, limit=80):
    """閱讀頁文章的預覽圖：RSS 每篇只有節目封面，所以去文章網頁讀 og:image 的網址（只記網址、不存圖檔）"""
    import re
    import urllib.request
    f = root / "podcast" / "read-thumbs.json"
    idx = json.loads(f.read_text("utf-8")) if f.exists() else {}
    n = tried = 0
    for fid in READ:
        p = root / "podcast" / f"{fid}.json"
        if not p.exists():
            continue
        for ep in json.loads(p.read_text("utf-8")).get("episodes", [])[:30]:
            url, link = ep.get("audio") or "", ep.get("link") or ""
            if not url or not link.startswith("https://learningenglish.voanews.com/") or url in idx:
                continue
            if tried >= limit:
                break
            tried += 1
            try:
                req = urllib.request.Request(link, headers={"User-Agent": "Mozilla/5.0 english-practice"})
                html = urllib.request.urlopen(req, timeout=20).read(300000).decode("utf-8", "replace")
                m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html) or re.search(r'<meta[^>]+content="([^"]+)"[^>]+property="og:image"', html)
                img = m.group(1) if m else ""
                # VOA 圖片網址可以指定寬度：改成 w320 比較省流量
                img = re.sub(r"_w\d+(_r\d+)?(_\w+)?\.(jpg|png)$", r"_w320_r1.\3", img)
                idx[url] = img
                n += 1
            except Exception as e:  # noqa: BLE001
                print(f"{fid}：讀不到文章圖片 {link[-30:]}（{e.__class__.__name__}）")
    f.write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"閱讀預覽圖：新找到 {n} 張，共 {len(idx)} 張")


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
    covers(root)
    read_thumbs(root)
    print(f"影片預覽圖：新做 {done} 張，失敗 {fail} 張，共 {len(idx)} 張")


if __name__ == "__main__":
    main()
