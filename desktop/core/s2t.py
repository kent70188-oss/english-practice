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


# 大陸用語 → 台灣用語（OpenCC 沒換到的常見說法；renderer 端 bridge_web.js 的 TW_TERMS 要跟這裡一樣）
TW_TERMS = [
    (r"(\d)\s*平方米", r"\1平方公尺"), (r"(\d)\s*立方米", r"\1立方公尺"), (r"(\d)\s*厘米", r"\1公分"), (r"(\d)\s*毫米", r"\1公釐"),
    (r"(\d)\s*千米", r"\1公里"), (r"(\d)\s*米(?![飯粉糕酒])", r"\1公尺"),
    ("要么", "要嘛"), ("答复", "答覆"), ("反复", "反覆"),
    ("視頻", "影片"), ("軟件", "軟體"), ("硬件", "硬體"), ("網絡", "網路"), ("互聯網", "網際網路"), ("數據庫", "資料庫"),
    ("鼠標", "滑鼠"), ("短信", "簡訊"), ("打印", "列印"), ("屏幕", "螢幕"), ("激光", "雷射"), ("服務器", "伺服器"),
    ("智能手機", "智慧型手機"), ("數碼", "數位"), ("博客", "部落格"), ("鏈接", "連結"), ("默認", "預設"),
    ("出租車", "計程車"), ("自行車", "腳踏車"), ("西紅柿", "番茄"), ("菠蘿", "鳳梨"), ("酸奶", "優格"), ("方便面", "泡麵"),
    ("土豆泥", "馬鈴薯泥"), ("U盤", "隨身碟"), ("充電寶", "行動電源"),
    ("播客", "Podcast"), ("澳大利亞", "澳洲"), ("印度尼西亞", "印尼"), ("新西蘭", "紐西蘭"), ("悉尼", "雪梨"), ("堪培拉", "坎培拉"), (r"(?<!科)珀斯", "伯斯"), ("繫統", "系統"), ("信息", "訊息"), ("托託", "托托"), ("登錄", "登入"), ("賬戶", "帳戶"),
]
# 「質量」在台灣也是物理的「質量（mass）」，只換表示品質的搭配（高質量、睡眠質量、質量很好……）
TW_TERMS.append((r"(高|低|優|生活|睡眠|空氣|教育|服務|產品|水|音|畫|影像|醫療|工作|研究|資料|數據)質量|質量(?=(很|太|不)?(好|差|佳|高|低|標準|問題|保證|控制|管理|不錯))", lambda m: (m.group(1) or "") + "品質"))
_TW_RE = [(re.compile(a), b) for a, b in TW_TERMS]


def tw_terms(text):
    """把大陸用語換成台灣說法"""
    if not text or not isinstance(text, str) or not CJK.search(text):
        return text
    for r, b in _TW_RE:
        text = r.sub(b, text)
    return text


_FIX = {}


def _fix():
    """常見的錯轉（發生瞭、英裡、錶達、嶽父…）改回來的規則：data/s2t_fix.json，手機版 bridge_web.js 用同一份"""
    if not _FIX:
        import json
        f = Path(__file__).resolve().parents[2] / "data/s2t_fix.json"
        d = json.loads(f.read_text("utf-8")) if f.exists() else {"a": "", "t": "", "w": []}
        _FIX.update(a=set(d["a"]), t=set(d["t"]), w=[(re.compile(a), b, set(re.sub(r"\(\?<?[=!](?:\([^)]*\)|\[[^\]]*\]|[^)])*\)", "", a)) & set(d["t"])) for a, b in d["w"]])  # 第三個：句子裡沒有這些字就不用比對
    return _FIX


def trad_fix(text):
    d = _fix()
    if not d["t"].isdisjoint(text):
        for a, b, c in d["w"]:
            if not c or not c.isdisjoint(text):
                text = a.sub(b, text)
    return text


def convert(text):
    """把文字裡的簡體字換成繁體（沒有對照表時原樣回傳），再換成台灣用語"""
    if not text or not isinstance(text, str) or not CJK.search(text):
        return text
    chars, phrases, maxlen = _state["chars"], _state["phrases"], _state["maxlen"]
    if chars is None:
        return tw_terms(text)
    keep = _fix()["a"]  # 「岳、占、丑、范」繁體裡本來就有：句子已經是繁體時不動
    if "trad" not in _state or _state.get("of") is not chars:
        _state.update(of=chars, trad={v for k, v in chars.items() if v != k and v not in chars} - keep)
    mixed = not _state["trad"].isdisjoint(text)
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
            out.append(text[i] if mixed and text[i] in keep else chars.get(text[i], text[i]))
            i += 1
    return tw_terms(trad_fix("".join(out)))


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
