"""手機版 Podcast：用 AI 語音辨識（Whisper）聽每一集，得到每個字唸出來的時間（精確到 0.01 秒）。
- 有官方逐字稿的集數：把逐字稿每一句、每個字對到聲音的時間（講快講慢、中間停頓都對得上）；
  逐字稿沒寫到的片頭、片尾（節目開場白等），用聽到的話補進逐字稿，標成「片頭」「片尾」。
- 沒有逐字稿的集數：直接用 AI 聽寫出英文逐字稿（有標點），時間一起對好。
官方逐字稿跟聲音對不起來（可能不是同一集）時，改用 AI 聽寫的逐字稿。
中文翻譯交給之後的「翻譯」步驟補上。
用法：python tools/web_asr.py <data 資料夾> [最多幾分鐘] [每個節目最新幾集]
需要：faster-whisper、ffmpeg、node"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX_MIN = 32  # 太長的集數（超過 32 分鐘）先不做，免得一集就把時間用完
MAX_MIN_AU = 60  # 澳洲、打工度假的節目（使用者最需要）放寬到 60 分鐘
MODEL_NAME = "small.en"
VER = 2  # 規則改了就加一，之前做過的集數會重做（2：記錄音檔長度、對到 <60% 改用 AI 聽寫、片頭不收廣告）


def secs(d):
    d = str(d or "").strip()
    if re.fullmatch(r"\d+", d):
        return int(d)
    if re.fullmatch(r"\d+(:\d+){1,2}", d):
        n = 0
        for p in d.split(":"):
            n = n * 60 + int(p)
        return n
    return 0


def download(url, dst):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        dst.write_bytes(r.read())


def to_lines(words):
    """把聽到的字分成一句一句：遇到句號、問號、驚嘆號斷句；太長的句子在逗號或 30 個字斷開"""
    lines, cur = [], []
    for w in words:
        cur.append(w)
        t = w["w"]
        n = len(cur)
        if re.search(r"[.?!]['\"”’)]*$", t) and n >= 3 or (n >= 30 and re.search(r"[,;:]$", t)) or n >= 45:
            lines.append(cur)
            cur = []
    if cur:
        if lines and len(cur) < 3:
            lines[-1] += cur
        else:
            lines.append(cur)
    return lines


def align(lines, words, dur, extra):
    res = subprocess.run(["node", str(HERE / "web_align.mjs")],
                         input=json.dumps({"lines": lines, "words": words, "dur": dur, "extra": extra}),
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def plan(data, per_feed):
    """要做的集數：每個節目最新的幾集，還沒用 AI 對過時間的"""
    todo = []
    try:
        group = {x["id"]: x.get("group") for x in json.loads((data / "podcast" / "feeds.json").read_text("utf-8"))}
    except Exception:
        group = {}
    for f in sorted((data / "podcast").glob("*.json")):
        if f.name in ("feeds.json", "updated.json"):
            continue
        eps = json.loads(f.read_text("utf-8")).get("episodes", [])
        for rank, e in enumerate(eps[:per_feed]):
            if not e.get("audio"):
                continue
            key = hashlib.sha1((e.get("audio") or e.get("link") or "").encode()).hexdigest()[:16]
            dst = data / "podcast" / "tr" / f"{key}.json"
            tr = json.loads(dst.read_text("utf-8")) if dst.exists() else None
            if tr and ((tr.get("timingBy") == "whisper" and tr.get("timingVer", 1) >= VER) or tr.get("aiFailed", 0) >= 2):
                continue
            d = secs(e.get("duration"))
            if d and d > (MAX_MIN_AU if group.get(f.stem) in ("au", "whv") else MAX_MIN) * 60:
                continue
            todo.append((rank, f.stem, e, dst, tr))
    # 每個節目最新的集數先做；完全沒做過的優先於要照新規則重做的
    todo.sort(key=lambda x: (x[0], bool(x[4] and x[4].get("timingBy") == "whisper"), x[4] is None))  # 每個節目最新的集數先做
    return todo


def write_index(data):
    """data/podcast/ai.json：哪些集數已經用 AI 對好時間（sync）、哪些是 AI 聽寫的（ai）。手機版用來顯示標籤和「有更新」提示"""
    idx = {}
    for f in (data / "podcast" / "tr").glob("*.json"):
        try:
            t = json.loads(f.read_text("utf-8"))
        except Exception:
            continue
        if t.get("timingBy") == "whisper":
            idx[f.stem] = "ai" if t.get("engine") == "whisper" else "sync"
    (data / "podcast" / "ai.json").write_text(json.dumps(idx, separators=(",", ":")), "utf-8")
    return idx


def main():
    data = Path(sys.argv[1]).resolve()
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 30
    per_feed = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    start = time.time()
    todo = plan(data, per_feed)
    print(f"要用 AI 語音辨識的集數：{len(todo)}（有逐字稿要對時 {sum(1 for x in todo if x[4])}，沒有逐字稿要聽寫 {sum(1 for x in todo if not x[4])}）")
    if not todo:
        write_index(data)
        return
    import numpy as np
    from faster_whisper import WhisperModel


    model = WhisperModel(MODEL_NAME, device="cpu", compute_type="int8")
    done = 0
    for rank, feed, e, dst, tr in todo:
        if time.time() - start > limit * 60:
            break
        t0 = time.time()
        title = e.get("title", "")[:40]
        try:
            with tempfile.TemporaryDirectory() as d:
                src = Path(d) / "a"
                download(e["audio"].replace("/proto/http/", "/proto/https/"), src)
                # 自己用 ffmpeg 轉成 16kHz 單聲道再交給 Whisper（不靠 PyAV，套件改版也不會壞）
                pcm = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(src), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                                     capture_output=True, check=True).stdout
                audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
                segs, info = model.transcribe(audio, language="en", word_timestamps=True, vad_filter=True,
                                              beam_size=1, condition_on_previous_text=False)
                words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)}
                         for s in segs for w in (s.words or []) if w.word.strip()]
                dur = info.duration
        except Exception as ex:
            print(f"  ✗ {feed}：{title}　{ex}")
            if tr:
                tr["aiFailed"] = tr.get("aiFailed", 0) + 1
                dst.write_text(json.dumps(tr, ensure_ascii=False, separators=(",", ":")), "utf-8")
            continue
        if len(words) < 20:
            print(f"  － {feed}：{title}　聽不到說話")
            continue
        msg = ""
        tm = None
        if tr and tr.get("lines"):
            # 有逐字稿：先拿掉之前補的片頭片尾，再整份重新對
            body = [l for l in tr["lines"] if not l.get("intro") and not l.get("outro")]
            try:
                tm = align([l.get("en", "") for l in body], words, dur, True)
            except Exception as ex:
                print("    對時失敗：", ex)
            if tm and int(str(tm.get("rate", "0")).rstrip("%") or 0) < 60:
                tm = None  # 官方逐字稿不是逐字的（例如 SBS 會註明 not a word-for-word transcript），改用 AI 聽寫比較準
            if tm:
                pre, post = tm.pop("pre", []), tm.pop("post", [])
                tr["lines"] = ([{"en": x["en"], "zh": "", "intro": True} for x in pre] + body
                               + [{"en": x["en"], "zh": "", "outro": True} for x in post])
                tm["lines"] = [x["times"] for x in pre] + tm["lines"] + [x["times"] for x in post]
                msg = f"對時 {tm['rate']}" + (f"，補片頭 {len(pre)} 句" if pre else "") + (f"，補片尾 {len(post)} 句" if post else "")
            else:
                msg = "官方逐字稿跟聲音對不起來（不是逐字稿或不是同一集），改用 AI 聽寫"
                tr = None
        if not tm:
            lines = [" ".join(w["w"] for w in g) for g in to_lines(words)]
            try:
                tm = align(lines, words, dur, False)
            except Exception as ex:
                print("    對時失敗：", ex)
            tr = {"url": e.get("link", ""), "source": "asr", "engine": "whisper", "lines": [{"en": l, "zh": ""} for l in lines]}
            msg = msg or f"AI 聽寫 {len(lines)} 句"
        tr.pop("noTiming", None)
        if tm:
            tm["dur"] = round(dur, 2)  # 手機上的音檔長度跟這個不一樣（廣告長度不同）時，會自動整段移動
            tr["timing"] = tm
            tr["timingBy"] = "whisper"
            tr["timingVer"] = VER
            tr.pop("aiFailed", None)
        else:
            tr["aiFailed"] = tr.get("aiFailed", 0) + 1  # 失敗兩次就不再試
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(tr, ensure_ascii=False, separators=(",", ":")), "utf-8")
        done += 1
        print(f"  ✓ {feed}：{title}　{msg}（{round(dur / 60)} 分鐘的音檔，花 {round(time.time() - t0)} 秒）")
    idx = write_index(data)
    print(f"這次 AI 語音辨識 {done} 集（累計對好 {len(idx)} 集）")


if __name__ == "__main__":
    main()
