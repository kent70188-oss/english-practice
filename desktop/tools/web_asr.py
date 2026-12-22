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
MAX_MIN = 75  # 超過 75 分鐘才算長集數、排到最後（12/23 使用者要「長集數也先做」，從 36 放寬到 75）
MAX_MIN_AU = 90  # 澳洲、打工度假的節目（使用者最需要）放寬到 90 分鐘
# 比上面還長的集數：切成一段一段聽（每段 15 分鐘），這次沒聽完的段落存起來，下次接著聽，全部聽完才做逐字稿
LONG_MAX_MIN = 180  # 超過 3 小時的還是不做
LONG_RANK = 3  # 只做每個節目最新的 3 集長集數（免得把每次的時間都用在長集數）
PART_SEC = 15 * 60
MODEL_NAME = "small.en"  # 聽寫用（比較準）
FAST_MODEL = "base.en"  # 已經有官方逐字稿、只要對時間時用（快 2–3 倍，對時間夠準）
VER = 3  # 規則改了就加一，之前做過的集數會重做（2：記錄音檔長度、對到 <60% 改用 AI 聽寫、片頭不收廣告；3：標出節目中間的廣告）
VER_AI = 2  # AI 聽寫的集數不用重聽：廣告用文字判斷（mark_ads）就好
# 廣告用語（AI 聽寫的集數沒有官方逐字稿可以比對，用這些字判斷）
AD_RE = re.compile(r"\b(sponsored by|brought to you by|supported by ads|promo code|use (the )?code(?!s)|terms and conditions apply|terms apply|visit [a-z0-9-]+\.(com|com\.au|org)|learn more at|download (the )?app|free trial|% off|per cent off|percent off|shop (now|today|in[- ]store|in the app)|shop online,? (and|or|in)|shop (now )?(on|at) [a-z0-9-]+ ?\.com|order (now|today) at|this episode is sponsored)", re.I)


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


ADS_VER = 2  # 改了廣告判斷就加 1，舊的集數會重新標


def mark_ads(tr):
    """AI 聽寫的集數：有廣告用語的句子標成廣告；回傳標了幾句"""
    ls = tr.get("lines", [])
    hit = [i for i, l in enumerate(ls) if AD_RE.search(l.get("en", ""))]
    for l in ls:
        l.pop("ad", None)
    for i in hit:
        ls[i]["ad"] = True
    tr["adsVer"] = ADS_VER
    return sum(1 for l in ls if l.get("ad"))


def mark_all_ads(data):
    """之前 AI 聽寫好的集數，不用重聽，直接用文字標廣告"""
    n = 0
    for f in (data / "podcast" / "tr").glob("*.json"):
        t = json.loads(f.read_text("utf-8"))
        if t.get("engine") != "whisper" or (t.get("adsVer") or 0) >= ADS_VER:
            continue
        if mark_ads(t):
            n += 1
        f.write_text(json.dumps(t, ensure_ascii=False, separators=(",", ":")), "utf-8")
    if n:
        print(f"AI 聽寫的集數用文字標出廣告：{n} 集")


class Recognizer:
    """Whisper 模型（用到才載入，載入一次重複用）。rec(audio, 模型名稱) → (每個字的時間, 音檔秒數)"""

    def __init__(self):
        self.models = {}

    def __call__(self, audio, name=MODEL_NAME):
        if name not in self.models:
            from faster_whisper import WhisperModel

            self.models[name] = WhisperModel(name, device="cpu", compute_type="int8")
        segs, info = self.models[name].transcribe(audio, language="en", word_timestamps=True, vad_filter=True,
                                                  beam_size=1, condition_on_previous_text=False)
        words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)}
                 for s in segs for w in (s.words or []) if w.word.strip()]
        return words, info.duration


def align(lines, words, dur, extra):
    res = subprocess.run(["node", str(HERE / "web_align.mjs")],
                         input=json.dumps({"lines": lines, "words": words, "dur": dur, "extra": extra}),
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def do_exams(data, rec, minutes):
    """聽力考卷：每一段音檔用 AI 聽寫成英文、對好時間，存成 data/papers/<考卷>/listen.json
    {"tracks": {"檔名": {"lines": [{"en", "zh"}], "timing": {...}}}}，中文交給之後的翻譯步驟。
    每做完一段就存，時間到了下次接著做。"""
    import numpy as np

    start = time.time()
    n = 0
    for mdir in sorted((data / "media").iterdir()) if (data / "media").exists() else []:
        if not mdir.is_dir() or not (data / "papers" / mdir.name).exists():
            continue
        dst = data / "papers" / mdir.name / "listen.json"
        cur = json.loads(dst.read_text("utf-8")) if dst.exists() else {"tracks": {}}
        for f in sorted(mdir.glob("*.mp3")):
            if f.name in cur["tracks"]:
                continue
            if time.time() - start > minutes * 60:
                print(f"聽力考卷 AI 聽寫：這次 {n} 段，時間到了下次接著做")
                return n
            pcm = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(f), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                                 capture_output=True, check=True).stdout
            audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
            words, dur = rec(audio, MODEL_NAME)
            item = {"lines": [], "dur": round(dur, 2)}
            if words:
                lines = [" ".join(w["w"] for w in g) for g in to_lines(words)]
                item["lines"] = [{"en": l, "zh": ""} for l in lines]
                try:
                    tm = align(lines, words, dur, False)
                    if tm:
                        tm["dur"] = round(dur, 2)
                        item["timing"] = tm
                except Exception as ex:
                    print("    對時失敗：", ex)
            cur["tracks"][f.name] = item
            dst.write_text(json.dumps(cur, ensure_ascii=False, separators=(",", ":")), "utf-8")
            n += 1
            print(f"  ✓ {mdir.name}／{f.name}：{len(item['lines'])} 句（{round(dur)} 秒）")
    print(f"聽力考卷 AI 聽寫：這次 {n} 段，全部做完了")
    return n


def silent_set(data):
    """原始音檔整集都沒有聲音的集數（例如 VOA 2025 年 3 月停播後的空白節目）"""
    try:
        return set(json.loads((data / "podcast" / "silent.json").read_text("utf-8")).get("silent", []))
    except Exception:
        return set()


def mark_silent(data, audio):
    s = silent_set(data)
    s.add(audio)
    # 存成 {"silent": [...]}（不是清單），其他讀 podcast/*.json 的程式用 .get("episodes") 才不會壞
    (data / "podcast" / "silent.json").write_text(json.dumps({"silent": sorted(s)}, ensure_ascii=False, indent=0), "utf-8")


def plan(data, per_feed):
    """要做的集數：每個節目最新的幾集，還沒用 AI 對過時間的"""
    todo = []
    silent = silent_set(data)
    try:
        group = {x["id"]: x.get("group") for x in json.loads((data / "podcast" / "feeds.json").read_text("utf-8"))}
    except Exception:
        group = {}
    for f in sorted((data / "podcast").glob("*.json")):
        if f.name in ("feeds.json", "updated.json", "silent.json", "ai.json"):
            continue
        eps = json.loads(f.read_text("utf-8")).get("episodes", [])
        eps = [e for e in eps if e.get("audio") not in silent]
        for rank, e in enumerate(eps[:per_feed]):
            if not e.get("audio"):
                continue
            key = hashlib.sha1((e.get("audio") or e.get("link") or "").encode()).hexdigest()[:16]
            dst = data / "podcast" / "tr" / f"{key}.json"
            tr = json.loads(dst.read_text("utf-8")) if dst.exists() else None
            need = VER_AI if tr and tr.get("engine") == "whisper" else VER
            if tr and ((tr.get("timingBy") == "whisper" and tr.get("timingVer", 1) >= need) or tr.get("aiFailed", 0) >= 2):
                continue
            d = secs(e.get("duration"))
            long = bool(d and d > (MAX_MIN_AU if group.get(f.stem) in ("au", "whv") else MAX_MIN) * 60)
            if long and (d > LONG_MAX_MIN * 60 or rank >= LONG_RANK or (tr and tr.get("timingBy") == "whisper")):
                continue
            todo.append((rank, f.stem, e, dst, tr, long))
    # 一般長度的先做（每個節目最新的集數先做；完全沒做過的優先於要照新規則重做的），長集數排最後、分段慢慢聽
    todo.sort(key=lambda x: (x[5], x[0], bool(x[4] and x[4].get("timingBy") == "whisper"), x[4] is None))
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


def part_file(data, key):
    return data / "podcast" / "asr-part" / f"{key}.json"


def part_progress(data, key):
    try:
        p = json.loads(part_file(data, key).read_text("utf-8"))
        return f"{round(p['next'] / 60)}／{round(p['dur'] / 60)} 分鐘"
    except Exception:
        return "0 分鐘"


def listen_parts(data, key, audio, rec, deadline):
    """長集數一段一段聽（每段 15 分鐘）：聽到的字（含時間）存在 data/podcast/asr-part/，時間快用完就先停，下次接著聽。
    全部聽完回傳 (每個字的時間, 音檔秒數)；還沒聽完回傳 None"""
    sr = 16000
    dur = len(audio) / sr
    pf = part_file(data, key)
    p = json.loads(pf.read_text("utf-8")) if pf.exists() else {"next": 0.0, "words": []}
    p["dur"] = round(dur, 2)
    if not pf.exists():  # 先建好暫存檔，例行檢查就知道這集正在分段聽（不是漏掉）
        pf.parent.mkdir(parents=True, exist_ok=True)
        pf.write_text(json.dumps(p, ensure_ascii=False, separators=(",", ":")), "utf-8")
    while p["next"] < dur - 1:
        if time.time() > deadline - 6 * 60:  # 一段大約要 4–5 分鐘，時間不夠就留到下次
            break
        s0 = p["next"]
        s1 = min(dur, s0 + PART_SEC + 10)  # 多聽 10 秒，切點附近的字才不會被切斷
        ws, _ = rec(audio[int(s0 * sr):int(s1 * sr)], MODEL_NAME)
        cut = s0 + PART_SEC
        keep = [dict(w, s=round(w["s"] + s0, 2), e=round(w["e"] + s0, 2)) for w in ws if w["s"] + s0 < cut or s1 >= dur]
        p["words"] += keep
        p["next"] = dur if s1 >= dur else (keep[-1]["e"] if keep else cut)
        pf.parent.mkdir(parents=True, exist_ok=True)
        pf.write_text(json.dumps(p, ensure_ascii=False, separators=(",", ":")), "utf-8")
    if p["next"] < dur - 1:
        return None
    return p["words"], dur


def main():
    data = Path(sys.argv[1]).resolve()
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 30
    per_feed = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    start = time.time()
    mark_all_ads(data)
    rec = Recognizer()
    # 先做聽力考卷（最多用三分之一的時間），再做 Podcast
    try:
        do_exams(data, rec, limit / 3)
    except Exception as ex:
        print("聽力考卷 AI 聽寫失敗：", ex)
    todo = plan(data, per_feed)
    print(f"要用 AI 語音辨識的集數：{len(todo)}（有逐字稿要對時 {sum(1 for x in todo if x[4])}，沒有逐字稿要聽寫 {sum(1 for x in todo if not x[4])}，其中長集數分段聽 {sum(1 for x in todo if x[5])}）")
    if not todo:
        write_index(data)
        return
    import numpy as np
    done = 0
    for rank, feed, e, dst, tr, long in todo:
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
                if long:
                    used = MODEL_NAME
                    res = listen_parts(data, dst.stem, audio, rec, start + limit * 60)
                    if res is None:
                        print(f"  … {feed}：{title}　長集數分段聽，這次聽到 {part_progress(data, dst.stem)}，下次接著聽")
                        continue
                    words, dur = res
                else:
                    used = FAST_MODEL if tr and tr.get("lines") else MODEL_NAME
                    words, dur = rec(audio, used)
        except Exception as ex:
            print(f"  ✗ {feed}：{title}　{ex}")
            if tr:
                tr["aiFailed"] = tr.get("aiFailed", 0) + 1
                dst.write_text(json.dumps(tr, ensure_ascii=False, separators=(",", ":")), "utf-8")
            continue
        if len(words) < 20:
            print(f"  － {feed}：{title}　聽不到說話（整集都沒聲音，記進 silent.json，App 不會列出這一集）")
            mark_silent(data, e["audio"])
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
                pre, post, ads = tm.pop("pre", []), tm.pop("post", []), tm.pop("ads", [])
                # 節目中間的廣告：插在那一句前面，標成廣告（後面的先插，前面的位置才不會跑掉）
                times = tm["lines"]
                for ad in sorted(ads, key=lambda a: -a["at"]):
                    body[ad["at"]:ad["at"]] = [{"en": x["en"], "zh": "", "ad": True} for x in ad["lines"]]
                    times[ad["at"]:ad["at"]] = [x["times"] for x in ad["lines"]]
                tm["lines"] = times
                tr["lines"] = ([{"en": x["en"], "zh": "", "intro": True} for x in pre] + body
                               + [{"en": x["en"], "zh": "", "outro": True} for x in post])
                tm["lines"] = [x["times"] for x in pre] + tm["lines"] + [x["times"] for x in post]
                msg = f"對時 {tm['rate']}" + (f"，補片頭 {len(pre)} 句" if pre else "") + (f"，補片尾 {len(post)} 句" if post else "") + (f"，中間廣告 {len(ads)} 段" if ads else "")
            else:
                msg = "官方逐字稿跟聲音對不起來（不是逐字稿或不是同一集），改用 AI 聽寫"
                tr = None
        if tr and tr.get("engine") == "whisper":
            mark_ads(tr)
        if not tm:
            if used != MODEL_NAME:  # 要整集聽寫：改用比較準的模型重聽一次（分段聽的長集數本來就用準的模型）
                words, dur = rec(audio, MODEL_NAME)
            lines = [" ".join(w["w"] for w in g) for g in to_lines(words)]
            try:
                tm = align(lines, words, dur, False)
            except Exception as ex:
                print("    對時失敗：", ex)
            tr = {"url": e.get("link", ""), "source": "asr", "engine": "whisper", "lines": [{"en": l, "zh": ""} for l in lines]}
            mark_ads(tr)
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
        (data / "podcast" / "asr-part" / f"{dst.stem}.json").unlink(missing_ok=True)  # 分段聽的暫存可以刪了
        done += 1
        print(f"  ✓ {feed}：{title}　{msg}（{round(dur / 60)} 分鐘的音檔，花 {round(time.time() - t0)} 秒）")
    idx = write_index(data)
    print(f"這次 AI 語音辨識 {done} 集（累計對好 {len(idx)} 集）")


if __name__ == "__main__":
    main()
