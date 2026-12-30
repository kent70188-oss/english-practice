"""內建離線英漢字典（data/dict.sqlite，約 3.7 萬個常用字＋2.5 萬個片語，台灣繁體中文）

資料來源：ECDICT（MIT 授權）＋ OpenCC 簡轉台灣繁體（Apache-2.0）。不需網路，查詢幾乎是瞬間完成。
"""
import json
import re
import unicodedata
import sqlite3
import sys
import threading
from pathlib import Path

_local = threading.local()


def db_path():
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return base / "data" / "dict.sqlite"


def _conn():
    c = getattr(_local, "conn", None)
    if c is None:
        p = db_path()
        if not p.exists():
            return None
        c = sqlite3.connect(f"file:{p}?mode=ro", uri=True, check_same_thread=False)
        _local.conn = c
    return c


def available():
    return _conn() is not None


def _row(c, word):
    r = c.execute("SELECT word, phon, zh, en, levels, forms, kind FROM words WHERE word=?", (word,)).fetchone()
    if not r:
        return None
    return {"word": r[0], "phon": r[1], "zh": json.loads(r[2]), "en": json.loads(r[3]), "levels": r[4].split() if r[4] else [],
            "forms": json.loads(r[5]), "kind": r[6] or ("phrase" if " " in r[0] else "word"),
            "phrases": [] if " " in r[0] else related_phrases(r[0], 12, c)}


def _base(c, tok):
    f = c.execute("SELECT base FROM forms WHERE form=?", (tok,)).fetchone()
    return f[0] if f else tok


def _phrase(c, w):
    """片語：brought up as → bring up as → bring up；也試 sb/sth 版本（bring sb up）"""
    toks = w.split()
    bases = [toks, [_base(c, toks[0])] + toks[1:]]
    for t in bases:
        for n in range(len(t), 1, -1):
            cand = " ".join(t[:n])
            hit = _row(c, cand)
            if hit:
                if cand != w:
                    hit["from"] = {"word": w, "kind": "片語"}
                return hit
            if n == 2:
                for holder in ("sb", "sth"):
                    hit = _row(c, f"{t[0]} {holder} {t[1]}")
                    if hit:
                        hit["from"] = {"word": w, "kind": "片語"}
                        return hit
    return None


def related_phrases(word, limit=12, c=None):
    """含有這個字的常用片語（給單字頁顯示）"""
    c = c or _conn()
    if c is None:
        return []
    rows = c.execute("SELECT w.word, w.zh FROM phrase_tok p JOIN words w ON w.word=p.phrase WHERE p.tok=? "
                     "ORDER BY (w.word LIKE ?) DESC, length(w.word), w.word LIMIT ?", (word, word + " %", limit)).fetchall()
    return [{"word": r[0], "gloss": _gloss_text(json.loads(r[1]))} for r in rows]


def search_phrases(q, limit=60):
    """片語搜尋：英文（任一個字開頭）或中文"""
    c = _conn()
    q = (q or "").strip().lower()
    if c is None or not q:
        return []
    if re.search(r"[a-z]", q):
        toks = q.split()
        first = _base(c, toks[0])
        rows = c.execute("SELECT word, zh FROM words WHERE kind='phrase' AND (word LIKE ? OR word LIKE ? OR word LIKE ?) "
                         "ORDER BY (word LIKE ?) DESC, length(word) LIMIT ?",
                         (q + "%", "% " + q + "%", " ".join([first] + toks[1:]) + "%", q + "%", limit)).fetchall()
    else:
        rows = c.execute("SELECT word, zh FROM words WHERE kind='phrase' AND zh LIKE ? ORDER BY (zh LIKE ?) DESC, length(word) LIMIT ?",
                         ("%" + q + "%", '%"text": "' + q + "%", limit)).fetchall()
    return [{"word": r[0], "gloss": _gloss_text(json.loads(r[1]))} for r in rows]


def search_words(q, limit=60):
    """查字典：英文開頭相符（單字在前、片語在後），或用中文找英文"""
    c = _conn()
    q = (q or "").strip().lower()
    if c is None or not q:
        return []
    if re.search(r"[a-z]", q):
        rows = c.execute("SELECT word, zh, kind FROM words WHERE word LIKE ? ORDER BY (word = ?) DESC, (kind = 'phrase'), (levels != '') DESC, length(word), word LIMIT ?",
                         (q + "%", q, limit)).fetchall()
        base = lookup(q)
        out = [{"word": r[0], "gloss": _gloss_text(json.loads(r[1])), "kind": r[2] or "word"} for r in rows]
        if base and not any(o["word"] == base["word"] for o in out):  # went → go
            out.insert(0, {"word": base["word"], "gloss": _gloss_text(base["zh"]), "kind": base["kind"], "from": q})
        return out
    rows = c.execute("SELECT word, zh, kind FROM words WHERE zh LIKE ? ORDER BY (kind = 'phrase'), (zh LIKE ?) DESC, (levels != '') DESC, length(word) LIMIT ?",
                     ("%" + q + "%", '%"text": "' + q + "%", limit)).fetchall()
    return [{"word": r[0], "gloss": _gloss_text(json.loads(r[1])), "kind": r[2] or "word"} for r in rows]


def _gloss_text(zh):
    if not zh:
        return ""
    parts = [x.strip() for x in re.split(r"[;；,，]", zh[0]["text"]) if x.strip()]
    return "、".join(parts[:2])[:40]


def lookup(word):
    """回傳 dict 或 None；變化形（went、children）會連到原形（go、child）"""
    c = _conn()
    if c is None:
        return None
    word = "".join(c for c in unicodedata.normalize("NFD", word or "") if not unicodedata.combining(c)).replace("’", "'").replace("‘", "'")  # café、o’clock
    w = re.sub(r"\s+", " ", re.sub(r"[\u2010-\u2015\u2212]", "-", word).strip().lower())  # landing–gear 的長破折號
    w = re.sub(r"^[^a-z]+|[^a-z]+$", "", w)
    if not w:
        return None
    hit = _row(c, w)
    if hit:
        return hit
    if " " in w:
        return _phrase(c, w)
    f = c.execute("SELECT base, kind FROM forms WHERE form=?", (w,)).fetchone()
    if f:
        base = _row(c, f[0])
        if base:
            base["from"] = {"word": w, "kind": f[1]}
            return base
    # 簡單的字尾還原（例如 dreads → dread）
    for suf, rep in (("ies", "y"), ("es", ""), ("s", ""), ("ed", ""), ("ed", "e"), ("ing", ""), ("ing", "e"), ("ly", "")):
        if w.endswith(suf) and len(w) > len(suf) + 2:
            base = _row(c, w[: -len(suf)] + rep)
            if base:
                base["from"] = {"word": w, "kind": "變化形"}
                return base
    if "." in w:  # O.K. → ok
        h = lookup(w.replace(".", ""))
        if h:
            h.setdefault("from", {"word": w, "kind": "寫法"})
            return h
    if "-" in w:  # landing-gear、well-known：字典裡常常寫成分開或連在一起
        for v in (w.replace("-", " "), w.replace("-", "")):
            h = lookup(v)
            if h:
                h.setdefault("from", {"word": w, "kind": "寫法"})
                return h
    return None


def short_gloss(word):
    d = lookup(word)
    return _gloss_text(d["zh"]) if d else ""
