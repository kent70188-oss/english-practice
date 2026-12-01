"""作文參考範文：上網找大考中心「非選擇題評分原則」的高分樣卷、補習班／老師公布的範文，挑出英文作文段落。
不使用 AI：只挑出網頁上的英文作文，並依來源標示（大考中心官方樣卷優先）。"""
import re
from urllib.parse import urlparse

from . import webexplain

GOOD_WORDS = ("範文", "高分", "佳作", "滿分", "樣卷", "優等", "參考答案", "示範", "model essay", "sample essay")
EXAM_NAME = {"gsat": "學測", "ast": "指考", "tvet": "統測", "police": "警專", "bctest": "基測", "cap": "會考"}


def queries(meta):
    y = meta.get("year") or ""
    name = EXAM_NAME.get(meta.get("exam"), "")
    return [f"{y} {name} 英文作文 範文", f"{y}{name}英文作文 高分 範文", f"{y} {name} 英文 非選擇題 評分原則 樣卷"]


def english_paragraphs(lines):
    """連續的英文行合成段落；中文說明、題目選項不算"""
    paras, buf = [], []

    def flush():
        if buf:
            # 一行很長多半就是一整段（網頁的 <p>），段落之間空一行；短行（PDF 換行）接起來
            txt = buf[0]
            for t in buf[1:]:
                txt += ("\n\n" if len(t) > 200 and len(txt.split("\n\n")[-1]) > 200 else " ") + t
            paras.append(txt)
            buf.clear()
    for ln in lines:
        t = ln.strip()
        letters = len(re.findall(r"[A-Za-z]", t))
        cjk = len(re.findall(r"[一-鿿]", t))
        if letters >= 20 and cjk <= 2 and not re.match(r"^\(?[A-L]\)", t):
            buf.append(t)
        else:
            flush()
    flush()
    return [re.sub(r"[ \t]+", " ", p).strip() for p in paras]


def essays_from(lines):
    """一頁裡像作文的英文（120～500 字）；相鄰的段落合在一起（作文通常有兩段）"""
    paras = english_paragraphs(lines)
    out = []
    i = 0
    while i < len(paras):
        words = len(paras[i].split())
        if words >= 50:
            text = paras[i]
            j = i + 1
            while j < len(paras) and len(text.split()) < 420 and len(paras[j].split()) >= 40:
                text += "\n\n" + paras[j]
                j += 1
            n = len(text.split())
            if 120 <= n <= 520 and text.count(".") >= 5:
                out.append(text)
            i = j
        else:
            i += 1
    return out


def find_essays(http, meta, progress=None, max_pages=8):
    seen, cands = set(), []
    for q in queries(meta):
        try:
            for r in webexplain.search(http, q)[:6]:
                u = r.get("url")
                if u and u not in seen:
                    seen.add(u)
                    cands.append(r)
        except Exception:
            continue
    # 大考中心、技專校院招策會等官方網站排前面
    cands.sort(key=lambda r: 0 if re.search(r"ceec\.edu\.tw|tcte\.edu\.tw", r.get("url", "")) else 1)
    found, keys = [], set()
    for r in cands[:max_pages]:
        if progress:
            progress(f"找作文範文…（{urlparse(r['url']).netloc}）")
        try:
            lines = webexplain.fetch_lines(http, r["url"])
        except Exception:
            continue
        page = "\n".join(lines)
        official = bool(re.search(r"ceec\.edu\.tw|tcte\.edu\.tw", r["url"]))
        good = official or any(w.lower() in page.lower() for w in GOOD_WORDS)
        for text in essays_from(lines):
            k = text[:80].lower()
            if k in keys:
                continue
            keys.add(k)
            found.append({"text": text, "url": r["url"], "title": r.get("title", ""), "domain": urlparse(r["url"]).netloc,
                          "official": official, "words": len(text.split()), "score": (3 if official else 0) + (2 if good else 0)})
    found.sort(key=lambda x: (-x["score"], abs(x["words"] - 200)))
    return found[:5]
