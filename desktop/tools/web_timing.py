"""手機版 Podcast 逐字稿對時：用離線語音辨識（Vosk）聽每一集，找出每個字的時間，存進逐字稿（timing）。
手機上播放時就能一字一字跟著聲音反白（跟電腦版「自動校正」一樣）。
用法：python tools/web_timing.py <data 資料夾> [最多幾分鐘]（需要 vosk、ffmpeg、node）"""
import hashlib
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import gzjson  # noqa: E402

HERE = Path(__file__).resolve().parent
data = Path(sys.argv[1]).resolve()
limit = float(sys.argv[2]) if len(sys.argv) > 2 else 35
MODEL = Path.home() / ".cache" / "vosk-model-small-en-us-0.15"


def model():
    if not (MODEL / "conf").exists():
        MODEL.parent.mkdir(parents=True, exist_ok=True)
        z = MODEL.parent / "m.zip"
        urllib.request.urlretrieve("https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip", z)
        zipfile.ZipFile(z).extractall(MODEL.parent)
        z.unlink()
    import vosk

    vosk.SetLogLevel(-1)
    return vosk.Model(str(MODEL))


def words_of(m, url):
    import vosk

    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "a"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            src.write_bytes(r.read())
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    rec = vosk.KaldiRecognizer(m, 16000.0)
    rec.SetWords(True)
    out = []

    def collect(res):
        for w in json.loads(res).get("result", []) or []:
            out.append({"w": w.get("word", ""), "s": round(float(w["start"]), 2), "e": round(float(w["end"]), 2)})

    for i in range(0, len(pcm), 8000):
        if rec.AcceptWaveform(pcm[i:i + 8000]):
            collect(rec.Result())
    collect(rec.FinalResult())
    return out, len(pcm) / 32000


def main():
    start = time.time()
    audio, rank = {}, {}
    for f in (data / "podcast").glob("*.json"):
        if f.name in ("feeds.json", "updated.json"):
            continue
        for n, e in enumerate(json.loads(f.read_text("utf-8")).get("episodes", [])):
            a = e.get("audio") or e.get("link") or ""
            k = hashlib.sha1(a.encode()).hexdigest()[:16]
            audio[k] = (e.get("audio") or "").replace("/proto/http/", "/proto/https/")
            rank[k] = min(rank.get(k, 99), n)  # 每個節目最新的集數先對時
    m = None
    done = 0
    for f in sorted(gzjson.files(data / "podcast" / "tr"), key=lambda f: rank.get(f.stem, 99)):
        if time.time() - start > limit * 60:
            break
        tr = gzjson.read(f)
        url = audio.get(f.stem)
        if tr.get("timing") or tr.get("noTiming") or not url or not tr.get("lines"):
            continue
        try:
            m = m or model()
            ws, dur = words_of(m, url)
            res = subprocess.run(["node", str(HERE / "web_align.mjs")], input=json.dumps({"lines": [l.get("en", "") for l in tr["lines"]], "words": ws, "dur": dur}),
                                 capture_output=True, text=True, check=True)
            tm = json.loads(res.stdout)
        except Exception as e:
            print("  ✗", f.stem, e)
            continue
        if tm:
            tr["timing"] = tm
            print(f"  ✓ {f.stem} 對到 {tm['rate']}")
        else:
            tr["noTiming"] = True  # 逐字稿跟聲音對不起來（可能不是同一集），不再試
            print(f"  － {f.stem} 對不起來")
        gzjson.write(f, tr)
        done += 1
    print(f"這次對時 {done} 集")


if __name__ == "__main__":
    main()
