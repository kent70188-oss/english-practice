"""7000 單字的真人發音：維基共享資源（Wikimedia Commons）的美式發音錄音 En-us-<字>.ogg（CC BY-SA 等自由授權）。
轉成 mp3（iPhone 才能播放）存在 data/words/，index.json 記錄每個字的檔名和原始檔案（標示出處用）。
沒有錄音的字，手機會改用內建語音。已經下載過的跳過，可以分很多次跑。
用法：python tools/web_words_audio.py <data 資料夾> <v7000.json> [最多幾分鐘]"""
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_word_audio import clean, VER as CLEAN_VER  # noqa: E402

data = Path(sys.argv[1]).resolve()
words_file = Path(sys.argv[2])
limit = float(sys.argv[3]) if len(sys.argv) > 3 else 30
out = data / "words"
out.mkdir(parents=True, exist_ok=True)
idx_file = out / "index.json"
idx = json.loads(idx_file.read_text("utf-8")) if idx_file.exists() else {}
miss_file = out / "missing.json"
missing = set(json.loads(miss_file.read_text("utf-8"))) if miss_file.exists() else set()
UA = {"User-Agent": "EnglishPracticeBot/1.0 (https://kent70188-oss.github.io/english-practice/)"}


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and k < tries - 1:
                time.sleep(10 * (k + 1))
                continue
            raise


def heads():
    out_ = []
    for x in json.loads(words_file.read_text("utf-8")):
        for v in re.sub(r"\(.*?\)", "", x["w"]).split("/"):
            v = v.strip()
            if re.fullmatch(r"[A-Za-z][A-Za-z' -]*", v) and v.lower() not in out_:
                out_.append(v.lower())
    return out_


def file_url(name):
    """Commons 檔案的實際位置：upload.wikimedia.org/wikipedia/commons/<md5 第 1 碼>/<前 2 碼>/<檔名>（不用查詢 API）"""
    import hashlib

    name = name.replace(" ", "_")
    h = hashlib.md5(name.encode()).hexdigest()
    return f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{urllib.parse.quote(name)}"


def fetch(url):
    """慢慢下載（維基有流量限制）：429 就等一下再試；404 表示沒有這個錄音"""
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 429:
                time.sleep(30 * (k + 1))
                continue
            raise
    raise RuntimeError("一直被限制流量")


def main():
    cleaned_f = out / ".cleaned.json"
    cleaned = json.loads(cleaned_f.read_text("utf-8")) if cleaned_f.exists() else {}
    start = time.time()
    todo = [w for w in heads() if w not in idx and w not in missing]
    print(f"還要找 {len(todo)} 個字")
    n = 0
    for w in todo:
        if time.time() - start > limit * 60:
            break
        title = f"En-us-{w}.ogg"
        try:
            data_ = fetch(file_url(title))
        except Exception as e:
            print("  下載被擋，下次再試：", e)
            break
        if data_ is None:
            missing.add(w)
        else:
            name = re.sub(r"[^a-z0-9-]+", "_", w) + ".mp3"
            with tempfile.NamedTemporaryFile(suffix=".ogg") as tmp:
                tmp.write(data_)
                tmp.flush()
                clean(tmp.name, out / name)  # 去雜音、頭尾淡入淡出、修爆音、音量統一
                cleaned[name] = CLEAN_VER
            idx[w] = [name, title]
        n += 1
        if n % 25 == 0:
            idx_file.write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), "utf-8")
            miss_file.write_text(json.dumps(sorted(missing), ensure_ascii=False), "utf-8")
            print(f"  {n}/{len(todo)}：有錄音 {len(idx)} 個，沒有 {len(missing)} 個", flush=True)
        time.sleep(2.5)
    idx_file.write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), "utf-8")
    miss_file.write_text(json.dumps(sorted(missing), ensure_ascii=False), "utf-8")
    cleaned_f.write_text(json.dumps(cleaned, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"真人錄音 {len(idx)} 個字，沒有錄音 {len(missing)} 個字，還沒找 {len(todo) - n} 個")


if __name__ == "__main__":
    main()
