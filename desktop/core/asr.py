"""離線英文語音辨識（Vosk，開放原始碼，Apache-2.0）：只用來找出逐字稿每個字在音檔裡的時間，不需要 AI 服務。

第一次使用時才安裝：
  1. pip 安裝 vosk 套件（約 7MB）
  2. 下載英文小模型 vosk-model-small-en-us-0.15（約 40MB）
音檔由介面解碼成 16kHz 單聲道 16-bit PCM，分段送進來辨識，回傳 [{w, s, e}]（字、開始秒、結束秒）。
"""
import base64
import importlib
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import uuid
import zipfile
from pathlib import Path

MODEL_NAME = "vosk-model-small-en-us-0.15"
MODEL_URLS = [
    f"https://alphacephei.com/vosk/models/{MODEL_NAME}.zip",
    f"https://huggingface.co/rhasspy/vosk-models/resolve/main/en/{MODEL_NAME}.zip",
]

_sessions = {}
_model = None
_lock = threading.Lock()


def _ascii_writable(d):
    try:
        str(d).encode("ascii")
    except UnicodeEncodeError:
        return False
    try:
        d.mkdir(parents=True, exist_ok=True)
        t = d / ".w"
        t.write_text("ok")
        t.unlink()
        return True
    except OSError:
        return False


def _short_path(p):
    """Windows 的 8.3 短路徑（全英文），找不到就回傳原路徑"""
    if os.name != "nt":
        return str(p)
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(1024)
        if ctypes.windll.kernel32.GetShortPathNameW(str(p), buf, 1024):
            return buf.value
    except Exception:
        pass
    return str(p)


def model_dir(root):
    """語音辨識的程式庫（Kaldi）打不開含中文的路徑（例如資料夾「英文歷屆考題」、中文使用者名稱），
    所以模型放在全英文的資料夾"""
    cands = [Path(root) / "asr"]
    env = os.environ
    for key, sub in (("LOCALAPPDATA", "EnglishPastExams"), ("PUBLIC", "EnglishPastExams"), ("PROGRAMDATA", "EnglishPastExams")):
        if env.get(key):
            cands.append(Path(env[key]) / sub / "asr")
    cands.append(Path(Path.home().anchor or "C:\\") / "EnglishPastExams" / "asr")
    for c in cands:
        if _ascii_writable(c):
            return c / MODEL_NAME
    return Path(root) / "asr" / MODEL_NAME


def _old_dir(root):
    return Path(root) / "asr" / MODEL_NAME


def has_pkg():
    try:
        importlib.invalidate_caches()
        import vosk  # noqa: F401
        return True
    except Exception:
        return False


def status(root):
    m = model_dir(root)
    return {"pkg": has_pkg(), "model": (m / "conf").exists() and (m / "am").exists()}


def install_pkg(progress):
    if has_pkg():
        return
    progress("安裝語音辨識套件（約 7MB）…")
    exe = sys.executable
    # 用 pythonw 執行時改用同一個資料夾的 python.exe，pip 才看得到輸出
    if exe.lower().endswith("pythonw.exe") and Path(exe[:-5] + ".exe").exists():
        exe = exe[:-5] + ".exe"
    flags = 0x08000000 if os.name == "nt" else 0  # 不跳出黑色視窗
    r = subprocess.run([exe, "-m", "pip", "install", "--disable-pip-version-check", "vosk"], capture_output=True, text=True, creationflags=flags, timeout=600)
    if r.returncode != 0 or not has_pkg():
        tail = (r.stderr or r.stdout or "").strip().splitlines()[-3:]
        raise RuntimeError("安裝語音辨識套件失敗：" + " / ".join(tail))


def install_model(http, root, progress):
    m = model_dir(root)
    if (m / "conf").exists():
        return
    old = _old_dir(root)
    if old != m and (old / "conf").exists():  # 舊版下載到中文路徑的模型，搬過去就好
        m.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old), str(m))
        return
    err = None
    for url in MODEL_URLS:
        try:
            progress("下載英文語音辨識模型（約 40MB，只要下載一次）…")
            r = http(url, timeout=600)
            if not r.ok or len(r.content) < 10_000_000:
                raise RuntimeError(f"HTTP {r.status}")
            tmp = m.parent / "_unzip"
            shutil.rmtree(tmp, ignore_errors=True)
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                z.extractall(tmp)
            inner = next((p for p in tmp.rglob("conf") if p.is_dir()), None)
            if not inner:
                raise RuntimeError("模型壓縮檔內容不對")
            shutil.rmtree(m, ignore_errors=True)
            m.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(inner.parent), str(m))
            shutil.rmtree(tmp, ignore_errors=True)
            return
        except Exception as e:
            err = e
    raise RuntimeError(f"下載語音辨識模型失敗：{err}")


def _get_model(root):
    global _model
    with _lock:
        if _model is None:
            import vosk
            try:
                vosk.SetLogLevel(-1)
            except Exception:
                pass
            m = model_dir(root)
            if not (m / "conf").exists():
                install_model_hint = "語音辨識模型還沒下載完成，請再按一次「自動校正」"
                raise RuntimeError(install_model_hint)
            try:
                _model = vosk.Model(_short_path(m))
            except Exception as e:
                raise RuntimeError(f"語音辨識模型讀取失敗（{e}）。模型位置：{m}。可以刪除這個資料夾後再按一次「自動校正」重新下載。")
        return _model


def _collect(res, out):
    try:
        for w in json.loads(res).get("result", []) or []:
            out.append({"w": w.get("word", ""), "s": round(float(w["start"]), 2), "e": round(float(w["end"]), 2)})
    except Exception:
        pass


def begin(root, rate=16000):
    import vosk
    rec = vosk.KaldiRecognizer(_get_model(root), float(rate))
    rec.SetWords(True)
    sid = uuid.uuid4().hex[:12]
    _sessions[sid] = {"rec": rec, "words": []}
    return sid


def feed(sid, b64):
    s = _sessions.get(sid)
    if not s:
        raise RuntimeError("辨識已經中斷，請再按一次")
    data = base64.b64decode(b64)
    rec = s["rec"]
    step = 8000  # 每次 0.25 秒，避免一段裡面有好幾句時漏掉結果
    for i in range(0, len(data), step):
        if rec.AcceptWaveform(data[i:i + step]):
            _collect(rec.Result(), s["words"])
    return len(s["words"])


def end(sid):
    s = _sessions.pop(sid, None)
    if not s:
        return []
    _collect(s["rec"].FinalResult(), s["words"])
    return s["words"]
