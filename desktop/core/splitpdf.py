"""從「各科試題與答案」合併的 PDF（警專）挑出英文科的試題頁，並讀出英文科答案

警專近年把國文、英文、數學……所有科目的試題與答案放在同一個 PDF：
  ・試題頁的頁首寫「……新生入學考試英文科試題」
  ・答案頁是表格：「科目：英文」「題號 第1題 第2題 …」「答案 C B D …」，多重選擇題的答案像「ACD」
  ・有時會有「備註：第38題原答案CE，更正為C」
"""
import io
import re

SUBJECT_HEAD = re.compile(r"(國文|英文|甲組數學|乙組數學|數學|物理與化學|物理|化學|歷史與地理|歷史|地理)科?(?:試題|試卷)")
SUBJECT_LABEL = re.compile(r"科目[:：]([^\s0-9第題]{2,8})")


def _reader(data):
    from pypdf import PdfReader

    return PdfReader(io.BytesIO(data))


def page_texts(data):
    out = []
    for p in _reader(data).pages:
        try:
            out.append(p.extract_text() or "")
        except Exception:  # noqa: BLE001
            out.append("")
    return out


def _compact(t):
    return re.sub(r"\s+", "", t)


def is_answer_page(text):
    c = _compact(text)
    return "題號" in c and "答案" in c and len(re.findall(r"第\d+題", c)) >= 5 and not re.search(r"\(A\).{0,80}\(B\)", c)


def subject_of(text):
    c = _compact(text)[:400]
    m = SUBJECT_HEAD.search(c)
    if m:
        return m.group(1)
    m = SUBJECT_LABEL.search(c)
    return m.group(1) if m else None


def english_page_numbers(texts, subject="英文"):
    """回傳英文科試題所在的頁碼（0 起算）；檔案本身只有英文科時回傳全部非答案頁"""
    pages, cur = [], None
    for i, t in enumerate(texts):
        if is_answer_page(t):
            cur = None
            continue
        s = subject_of(t)
        if s:
            cur = s
        if cur and subject in cur:
            pages.append(i)
    if not pages and not any(subject_of(t) for t in texts):
        pages = [i for i, t in enumerate(texts) if not is_answer_page(t)]
    return pages


def extract_pages(data, numbers):
    from pypdf import PdfWriter

    r = _reader(data)
    w = PdfWriter()
    for i in numbers:
        w.add_page(r.pages[i])
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def _answer_tokens(s, n):
    toks = [t for t in re.split(r"[\s|｜,，、]+", s) if t]
    ans = []
    for t in toks:
        t = t.replace("（", "(").replace("）", ")")
        if re.fullmatch(r"[A-E]{1,5}", t):
            ans.append(t)
        elif ans and not re.fullmatch(r"[A-E或/()]+", t):
            break  # 表格之後的其他文字
    # 單選題整列黏在一起：CBDDABCABB
    if len(ans) == 1 and len(ans[0]) == n and n > 1:
        ans = list(ans[0])
    return ans[:n]


def parse_answer_text(text, subject="英文"):
    """從答案頁的文字讀出 {題號: 答案}；找不到時回傳 {}"""
    t = text.replace("：", ":")
    # 只取英文科那一段（合併檔裡有各科答案）
    parts = re.split(r"科\s*目\s*:", t)
    seg = None
    if len(parts) > 1:
        for p in parts[1:]:
            if _compact(p).startswith(subject) or _compact(p)[:6].find(subject) >= 0:
                seg = p
                break
        if seg is None:
            return {}
    else:
        seg = t
    key = {}
    chunks = re.split(r"題\s*號", seg)
    for ch in chunks[1:]:
        m = re.search(r"答\s*案", ch)
        if not m:
            continue
        nums = [int(x) for x in re.findall(r"第\s*(\d{1,2})\s*題", ch[: m.start()])]
        if not nums:
            continue
        ans = _answer_tokens(ch[m.end():], len(nums))
        if len(ans) != len(nums):
            continue
        for n, a in zip(nums, ans):
            key.setdefault(n, a)
    for m in re.finditer(r"第\s*(\d{1,2})\s*題原答案\s*([A-E]+)\s*[,，、]?\s*更正為\s*([A-E]+)", _compact(seg)):
        key[int(m.group(1))] = m.group(3)
    return key


def split_police(paper_pdf, answer_pdf=None, subject="英文"):
    """回傳 (英文科試題 PDF bytes, {題號: 答案})"""
    texts = page_texts(paper_pdf)
    nums = english_page_numbers(texts, subject)
    if not nums:
        raise ValueError("在這份 PDF 裡找不到英文科試題。")
    paper = paper_pdf if len(nums) == len(texts) else extract_pages(paper_pdf, nums)
    ans_texts = texts if answer_pdf is None or answer_pdf == paper_pdf else page_texts(answer_pdf)
    answer_pages = [t for t in ans_texts if is_answer_page(t)] or ans_texts
    return paper, parse_answer_text("\n".join(answer_pages), subject)


# ---------- TOEIC 官方樣題：只留閱讀測驗（101～200 題），答案在同一個 PDF 最後 ----------
def _is_key_page(text):
    c = _compact(text).lower()
    return "correctanswers" in c or "itemnumberkey" in c or "answerkey" in c


def _is_script_page(text):
    c = _compact(text).upper()
    return "SCRIPTFORTHE" in c or "SAMPLEFORMSCRIPT" in c


def parse_numbered_key(text, lo=1, hi=200):
    key = {}
    for m in re.finditer(r"(?<!\d)(\d{1,3})\s*[.)]?\s+([A-D])(?![A-Za-z])", text):
        n = int(m.group(1))
        if lo <= n <= hi:
            key.setdefault(n, m.group(2))
    return key


def split_toeic(pdf, lo=101, hi=200):
    """回傳 (閱讀測驗頁的 PDF, {題號: 答案})"""
    texts = page_texts(pdf)
    start = next((i for i, t in enumerate(texts) if re.search(r"(?<!AND)READINGTEST", _compact(t).upper())), None)
    if start is None:
        start = next((i for i, t in enumerate(texts) if re.search(rf"(?<!\d){lo}\s*\.", t)), None)
    if start is None:
        raise ValueError("在這份 PDF 裡找不到閱讀測驗。")
    pages = []
    for i in range(start, len(texts)):
        t = texts[i]
        if _is_key_page(t) or _is_script_page(t):
            break
        pages.append(i)
    key = {}
    for t in texts:
        if _is_key_page(t):
            key.update({k: v for k, v in parse_numbered_key(t, lo, hi).items() if k not in key})
    return extract_pages(pdf, pages), key


# ---------- 劍橋英檢 A2 Key／B1 Preliminary：從教師手冊挑出「紙本樣題」的閱讀頁＋手冊裡的答案 ----------
def _cambridge_key(text, hi=40):
    """「Part 1 1 B 2 C …」→ {1: 'B', …}；只取 A～H 的選擇題答案（填空題略過）"""
    key = {}
    for m in re.finditer(r"(?<![\d/])(\d{1,2})\s+([A-H])(?![A-Za-z])", text):
        n = int(m.group(1))
        if 1 <= n <= hi:
            key.setdefault(n, m.group(2))
    return key


def split_cambridge(pdf, answer_pdf=None):
    texts = page_texts(pdf)
    comp = [_compact(t).lower() for t in texts]
    pages = [i for i, c in enumerate(comp)
             if "paper-basedsampletest" in c and "reading" in c and "listening" not in c
             and "candidateanswersheet" not in c and "answerkey" not in c]
    if not pages:  # 舊版手冊：「Sample paper」＋「Reading」
        pages = [i for i, c in enumerate(comp) if ("samplepaper" in c or "sampletest" in c) and "reading" in c
                 and re.search(r"questions?\d", c) and "answerkey" not in c and "candidateanswersheet" not in c]
    if not pages:
        raise ValueError("在教師手冊裡找不到紙本樣題的閱讀頁。")
    key = {}
    if answer_pdf:
        key = _cambridge_key("\n".join(page_texts(answer_pdf)))
    if len(key) < 5:
        for i, t in enumerate(texts):
            c = comp[i]
            if "answerkey" in c and "reading" in c:
                part = re.split(r"(?i)listening", t)[0]
                key.update({k: v for k, v in _cambridge_key(part).items() if k not in key})
    return extract_pages(pdf, pages), key


# ---------- TOEFL iBT 官方練習卷：挑出聽力 Module 1／2 的頁面＋該模組的答案 ----------
def split_toefl_listening(pdf, module=1):
    texts = page_texts(pdf)
    comp = [_compact(t).lower() for t in texts]
    head = f"listeningsection,module{module}"
    key_pages = [i for i, c in enumerate(comp) if "answerkey" in c and head in c]
    q_pages = []
    on = False
    for i, c in enumerate(comp):
        if i in key_pages or ("answerkey" in c and "questionnumber" in c):
            on = False
            continue
        if head in c or (f"module{module}" in c and "listening" in c and "answerkey" not in c):
            on = True
        elif on and (re.search(r"(listeningsection,module(?!%d))|readingsection|writingsection|speakingsection" % module, c)):
            on = False
        if on:
            q_pages.append(i)
    if not q_pages:
        raise ValueError(f"在練習卷裡找不到聽力 Module {module}。")
    key = {}
    for i in key_pages:
        t = texts[i]
        # 同一頁可能有兩個模組的答案：只取這個模組標題之後、下一個標題之前
        parts = re.split(r"(?i)listening\s+section,?\s*module\s*(\d)", t)
        for j in range(1, len(parts), 2):
            if parts[j] == str(module):
                key.update({k: v for k, v in parse_numbered_key(parts[j + 1], 1, 60).items() if k not in key})
    return extract_pages(pdf, q_pages), key
