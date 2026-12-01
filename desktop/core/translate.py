"""中文翻譯（不使用 AI）

1. Google 翻譯網頁版的免費介面（client=gtx）：整句翻譯（dt=t）與單字字典（dt=bd，依詞性列出中文）
2. MyMemory（免註冊，每天約 5000 字）：Google 失敗時的備援
3. Yahoo 奇摩字典：單字的中文解釋（資料來自牛津英漢字典）
"""
import json
import re
import time
from html import unescape
from urllib.parse import quote

from .dictionary import parse_html

GOOGLE = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=zh-TW&hl=zh-TW&ie=UTF-8&oe=UTF-8"
POS_ZH = {"noun": "名詞", "verb": "動詞", "adjective": "形容詞", "adverb": "副詞", "preposition": "介系詞", "conjunction": "連接詞",
          "pronoun": "代名詞", "interjection": "感嘆詞", "abbreviation": "縮寫", "phrase": "片語", "article": "冠詞", "prefix": "字首", "suffix": "字尾",
          "auxiliary verb": "助動詞"}


def _google(http, text, dict_mode=False):
    url = GOOGLE + "&dt=t" + ("&dt=bd" if dict_mode else "") + "&q=" + quote(text)
    r = http(url, timeout=20)
    if not r.ok:
        raise RuntimeError(f"Google 翻譯 HTTP {r.status}")
    return json.loads(r.text)


def parse_google(data):
    """回傳 (整句翻譯, [{pos, terms}])"""
    sent = "".join(seg[0] for seg in (data[0] or []) if seg and seg[0])
    dic = []
    if len(data) > 1 and isinstance(data[1], list):
        for entry in data[1]:
            if isinstance(entry, list) and len(entry) >= 2 and isinstance(entry[1], list):
                pos = entry[0] or ""
                dic.append({"pos": POS_ZH.get(pos, pos), "terms": [t for t in entry[1] if isinstance(t, str)][:8]})
    return sent, dic


def _mymemory(http, text):
    r = http("https://api.mymemory.translated.net/get?langpair=en|zh-TW&q=" + quote(text[:480]), timeout=20)
    data = json.loads(r.text)
    t = (data.get("responseData") or {}).get("translatedText") or ""
    if not t or "MYMEMORY WARNING" in t.upper() or "INVALID" in t.upper():
        raise RuntimeError("MyMemory 無法翻譯")
    return t


# ---------- 多個翻譯來源：一個被擋（例如 Google 短時間太多次回 429），自動換下一個 ----------
_down = {}  # 來源名稱 → 暫停到什麼時間
_ms_token = {"v": "", "t": 0}


def _gtx_batch(http, lines):
    data = _google(http, "\n".join(lines))
    out = [x.strip() for x in "".join(seg[0] for seg in (data[0] or []) if seg and seg[0]).split("\n")]
    if len(out) != len(lines):
        if len(lines) == 1:
            return ["".join(out)]
        # 行數對不上 → 一句一句翻
        return [parse_google(_google(http, l))[0] for l in lines]
    return out


def _microsoft_batch(http, lines):
    """Microsoft Edge 瀏覽器內建翻譯使用的免費介面，一次可以送很多句"""
    if not _ms_token["v"] or time.time() - _ms_token["t"] > 480:
        r = http("https://edge.microsoft.com/translate/auth", timeout=15)
        if not r.ok or len(r.text) < 20:
            raise RuntimeError(f"Microsoft 授權 HTTP {r.status}")
        _ms_token.update(v=r.text.strip(), t=time.time())
    r = http("https://api-edge.cognitive.microsofttranslator.com/translate?from=en&to=zh-Hant&api-version=3.0", method="POST",
             headers={"Authorization": "Bearer " + _ms_token["v"], "Content-Type": "application/json"},
             json=[{"Text": l} for l in lines], timeout=20)
    if not r.ok:
        _ms_token["v"] = ""
        raise RuntimeError(f"Microsoft HTTP {r.status}")
    data = json.loads(r.text)
    return [((d.get("translations") or [{}])[0].get("text") or "").strip() for d in data]


def _clients5_batch(http, lines):
    """Google 翻譯擴充功能使用的介面（和 Google 網頁版分開計算次數），可以一次送多句"""
    url = "https://clients5.google.com/translate_a/t?client=dict-chrome-ex&sl=en&tl=zh-TW&" + "&".join("q=" + quote(l) for l in lines)
    r = http(url, timeout=20)
    if not r.ok:
        raise RuntimeError(f"Google(擴充) HTTP {r.status}")
    data = json.loads(r.text)

    def one(x):
        while isinstance(x, list):
            x = x[0] if x else ""
        return (x or "").strip()
    if isinstance(data, dict):  # 舊格式 {"sentences":[{"trans":...}]}
        return [("".join(s.get("trans", "") for s in data.get("sentences", []))).strip()] if len(lines) == 1 else []
    if len(lines) == 1:
        return [one(data)]
    return [one(x) for x in data]


def _google_mobile(http, lines):
    """Google 翻譯手機版網頁，一句一句翻"""
    out = []
    for l in lines:
        r = http("https://translate.google.com/m?sl=en&tl=zh-TW&hl=zh-TW&q=" + quote(l), timeout=20)
        if not r.ok:
            raise RuntimeError(f"Google(手機版) HTTP {r.status}")
        m = re.search(r'(?s)class="result-container"[^>]*>(.*?)</div>', r.text)
        if not m:
            raise RuntimeError("Google(手機版) 讀不到結果")
        out.append(unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip())
    return out


def _mymemory_batch(http, lines):
    return [_mymemory(http, l) for l in lines]


PROVIDERS = [("Google", _gtx_batch), ("Microsoft", _microsoft_batch), ("Google(擴充)", _clients5_batch),
             ("Google(手機版)", _google_mobile), ("MyMemory", _mymemory_batch)]


def translate_lines(http, lines, raise_error=False):
    """一次翻譯多行，回傳同樣行數的中文。依序試各個翻譯來源，失敗的來源先暫停 10 分鐘"""
    lines = [re.sub(r"\s+", " ", l or "").strip() for l in lines]
    if not any(lines):
        return ["" for _ in lines]
    idx = [i for i, l in enumerate(lines) if l]
    todo = [lines[i] for i in idx]
    errors = []
    now = time.time()
    order = [p for p in PROVIDERS if _down.get(p[0], 0) < now] + [p for p in PROVIDERS if _down.get(p[0], 0) >= now]
    for name, fn in order:
        try:
            got = fn(http, todo)
            if len(got) == len(todo) and sum(1 for g in got if g) >= max(1, len(todo) // 2):
                _down.pop(name, None)
                res = ["" for _ in lines]
                for i, g in zip(idx, got):
                    res[i] = g
                return res
            raise RuntimeError(f"{name} 沒有回傳翻譯")
        except Exception as e:
            _down[name] = time.time() + 600
            errors.append(f"{name}：{str(e)[:60]}")
    if raise_error:
        raise RuntimeError("翻譯網站都連不上（" + "；".join(errors) + "）")
    return ["" for _ in lines]


def translate(http, text):
    """翻譯一段英文成繁體中文"""
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return ""
    if len(text) <= 1500:
        return translate_lines(http, [text], raise_error=True)[0]
    parts = re.split(r"(?<=[.!?])\s+", text)
    chunks, cur = [], ""
    for p in parts:
        if cur and len(cur) + len(p) > 1200:
            chunks.append(cur)
            cur = ""
        cur += (" " if cur else "") + p
    if cur:
        chunks.append(cur)
    return "".join(translate_lines(http, chunks, raise_error=True))


def parse_yahoo(html):
    """Yahoo 奇摩字典：[{pos, meanings}]"""
    root = parse_html(html)
    out = []
    for n in root.walk():
        cls = n.attrs.get("class", "")
        if "dictionaryExplanation" in cls or "exp-item" in cls.split():
            text = n.text()
            pos = ""
            parent = n.parent
            if parent is not None:
                p = next((c for c in parent.walk() if "pos_button" in c.attrs.get("class", "")), None)
                if p:
                    pos = p.text()
            if text and len(text) < 200:
                if out and out[-1]["pos"] == pos:
                    out[-1]["meanings"].append(text)
                else:
                    out.append({"pos": pos, "meanings": [text]})
    for o in out:
        o["meanings"] = o["meanings"][:6]
    return out[:6]


def word_zh(http, word):
    """單字的中文意思：Google 字典＋Yahoo 字典"""
    res = {"google": [], "yahoo": [], "short": ""}
    try:
        sent, dic = parse_google(_google(http, word, dict_mode=True))
        res["google"] = dic
        res["short"] = sent
    except Exception:
        pass
    try:
        r = http("https://tw.dictionary.yahoo.com/dictionary?p=" + quote(word), headers={"Referer": "https://tw.dictionary.yahoo.com/dictionary"}, timeout=20)
        if r.ok:
            res["yahoo"] = parse_yahoo(r.text)
    except Exception:
        pass
    if not res["short"]:
        try:
            res["short"] = _mymemory(http, word)
        except Exception:
            pass
    return res
