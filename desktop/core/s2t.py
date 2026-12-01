"""簡體 → 繁體（台灣用字）。軟體裡所有中文（離線字典、機器翻譯）都經過這裡，不會出現簡體字。

用 OpenCC（開放原始碼，Apache-2.0）的對照表：STPhrases（詞）、STCharacters（字）、TWVariants（台灣用字）。
第一次使用時下載（約 1MB），存在資料夾裡，之後離線也能用。下載不到時就先不轉換，下次再試。
"""
import re
import threading
from pathlib import Path

FILES = ("STPhrases.txt", "STCharacters.txt", "TWVariants.txt")
MIRRORS = (
    "https://raw.githubusercontent.com/BYVoid/OpenCC/master/data/dictionary/{}",
    "https://cdn.jsdelivr.net/gh/BYVoid/OpenCC@master/data/dictionary/{}",
)
CJK = re.compile(r"[㐀-鿿]")

_lock = threading.Lock()
_state = {"phrases": None, "chars": None, "maxlen": 1, "tried": False}


def _parse(text):
    out = {}
    for line in text.splitlines():
        if "\t" not in line or line.startswith("#"):
            continue
        k, v = line.split("\t", 1)
        v = v.split()
        if k and v:
            out[k] = v[0]
    return out


def _load_files(folder):
    data = {}
    for name in FILES:
        f = folder / name
        if not f.exists() or f.stat().st_size < 10:
            return None
        data[name] = _parse(f.read_text("utf-8"))
    return data


def ensure(http, folder):
    """載入對照表（沒有就下載）。成功回傳 True"""
    folder = Path(folder)
    with _lock:
        if _state["chars"] is not None:
            return True
        data = _load_files(folder)
        if data is None and http and not _state["tried"]:
            _state["tried"] = True
            folder.mkdir(parents=True, exist_ok=True)
            for name in FILES:
                for m in MIRRORS:
                    try:
                        r = http(m.format(name), timeout=30)
                        if r.ok and len(r.text) > 100 and "\t" in r.text:
                            (folder / name).write_text(r.text, "utf-8")
                            break
                    except Exception:
                        continue
            data = _load_files(folder)
        if data is None:
            return False
        chars = data["STCharacters.txt"]
        # 台灣用字（例如 裏→裡、綫→線）
        tw = data["TWVariants.txt"]
        for k, v in list(chars.items()):
            chars[k] = tw.get(v, v)
        for k, v in tw.items():
            chars.setdefault(k, v)
        phrases = {k: "".join(tw.get(c, c) for c in v) for k, v in data["STPhrases.txt"].items()}
        _state.update(chars=chars, phrases=phrases, maxlen=max((len(k) for k in phrases), default=1))
        return True


def convert(text):
    """把文字裡的簡體字換成繁體（沒有對照表時原樣回傳）"""
    if not text or not isinstance(text, str) or not CJK.search(text):
        return text
    chars, phrases, maxlen = _state["chars"], _state["phrases"], _state["maxlen"]
    if chars is None:
        return text
    out = []
    i, n = 0, len(text)
    while i < n:
        if not CJK.match(text[i]):
            out.append(text[i])
            i += 1
            continue
        for L in range(min(maxlen, n - i), 1, -1):  # 詞：最長的先比對
            seg = text[i:i + L]
            if seg in phrases:
                out.append(phrases[seg])
                i += L
                break
        else:
            out.append(chars.get(text[i], text[i]))
            i += 1
    return "".join(out)


def deep(obj):
    """字典、清單裡所有的字串都轉成繁體"""
    if isinstance(obj, str):
        return convert(obj)
    if isinstance(obj, list):
        return [deep(x) for x in obj]
    if isinstance(obj, tuple):
        return tuple(deep(x) for x in obj)
    if isinstance(obj, dict):
        return {k: deep(v) for k, v in obj.items()}
    return obj


# 簡繁共用、意思會因詞而不同的字：只有這些不同時不判定為簡體
AMBIGUOUS = set("里干后余台系只面发复云才周么凶向准松板制征致划冲尽历借斗汇伙卷采")


def looks_simplified(text):
    """這段文字是不是簡體（有兩個以上明確的簡體字）"""
    chars = _state["chars"]
    if not chars or not isinstance(text, str):
        return False
    n = 0
    for c in text:
        if c in chars and chars[c] != c and c not in AMBIGUOUS:
            n += 1
            if n >= 2:
                return True
    return False


def deep_auto(obj):
    """只轉換看起來是簡體的字串（網路上找到的詳解、影片標題等，台灣的內容維持原樣）"""
    if isinstance(obj, str):
        return convert(obj) if looks_simplified(obj) else obj
    if isinstance(obj, list):
        return [deep_auto(x) for x in obj]
    if isinstance(obj, dict):
        return {k: deep_auto(v) for k, v in obj.items()}
    return obj
