"""在 GitHub Actions 上跑：每集 Podcast 的音檔、每支影片還在不在（這裡的環境連不到那些網站）。只印結果，不改資料。
用法：python tools/media_check.py <data 資料夾>"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15"}


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def code(url, stay=False, **h):
    """HTTP 狀態碼；連不上回傳 0。失敗的再試一次"""
    op = urllib.request.build_opener(*([Stay] if stay else []))
    for _ in range(2):
        try:
            with op.open(urllib.request.Request(url, headers={**UA, **h}), timeout=25) as r:
                r.read(64)
                return r.status
        except urllib.error.HTTPError as e:
            c = e.code
        except Exception:
            c = 0
    return c


def main(data):
    data, jobs = Path(data), []
    for f in sorted((data / "podcast").glob("*.json")):
        d = json.loads(f.read_text("utf-8"))
        if isinstance(d, dict) and isinstance(d.get("episodes"), list):
            jobs += [("audio", f.stem, e["title"], e["audio"]) for e in d["episodes"]]
    vids = [(c["id"], v) for c in json.loads((data / "videos-yt.json").read_text("utf-8"))["channels"] for v in c["videos"]]
    vids += [("yt-ted2", v) for v in json.loads((data / "videos-ted.json").read_text("utf-8"))["channel"]["videos"]]
    for cid, v in vids:
        jobs += [("video", cid, v["title"], v["id"]), ("shorts", cid, v["title"], v["id"])]

    def run(j):
        kind, _, _, u = j
        if kind == "audio":
            return code(u, Range="bytes=0-63")
        if kind == "video":
            return code("https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(f"https://www.youtube.com/watch?v={u}", safe=""))
        return code(f"https://www.youtube.com/shorts/{u}", stay=True)

    with ThreadPoolExecutor(40) as ex:
        res = list(ex.map(run, jobs))
    # 第一次沒過的慢慢再試（同時連太多會被擋），也換成一般下載程式的名稱；兩種都不行才算壞
    def again(k):
        j = jobs[k]
        if j[0] == "audio":
            return next((c for c in (code(j[3], Range="bytes=0-63"), code(j[3], **{"User-Agent": "AppleCoreMedia/1.0.0"}), code(j[3], **{"User-Agent": "Podcasts/1.0"})) if c in (200, 206)), res[k])
        return run(j)
    slow = [k for k, (j, c) in enumerate(zip(jobs, res)) if j[0] != "shorts" and c not in (200, 206)]
    with ThreadPoolExecutor(3) as ex:
        for k, c in zip(slow, ex.map(again, slow)):
            res[k] = c
    # 對照組：這支確定是 Shorts，應該回 200；不是的話這次的 Shorts 結果不能用（12/29 在 Actions 上回 302，所以那次不算）
    print("CONTROL shorts", code("https://www.youtube.com/shorts/4JItWxuy2is", stay=True))
    print("RETRY", len(slow))
    for (kind, src, title, u), c in zip(jobs, res):
        if (kind == "shorts" and c == 200) or (kind != "shorts" and c not in (200, 206)):
            print("BAD", json.dumps([kind, src, c, title[:80], u], ensure_ascii=False))
    print("DONE", {k: sum(j[0] == k for j in jobs) for k in ("audio", "video", "shorts")})


if __name__ == "__main__":
    main(sys.argv[1])
