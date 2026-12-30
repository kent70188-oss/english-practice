"""Podcast 逐字稿：從每一集的網頁找出「Transcript」段落（BBC Learning English 等節目都有公開逐字稿），再逐句附上中文翻譯"""
import re
from html import unescape

# 逐字稿到這裡結束（後面是網頁的訂閱、版權、或第二份帶 spk_0 標記的逐字稿）
STOP = re.compile(r"^(vocabulary|next|related|more from|share this|follow us|download|subscribe|©|sign up for previews|latest podcast episodes|end of transcript)", re.I)
# SBS 逐字稿每句前面的說話者代號（spk_0、spk_1…），單獨一行，拿掉
SPK = re.compile(r"^(transcript:\s*)?spk_\d+:?$", re.I)


def _paras(html):
    """把網頁拆成一行一行的文字，並記下是不是標題（h1～h6）"""
    html = re.sub(r"(?is)<(script|style|noscript|nav|footer|header)\b.*?</\1>", " ", html)
    html = re.sub(r"(?i)<br\s*/?>", "\n", html)
    html = re.sub(r"(?i)<h\d\b[^>]*>", "\n\x00", html)
    html = re.sub(r"(?i)</?(p|div|li|h\d|tr|td|section|article|ul|ol|blockquote)\b[^>]*>", "\n", html)
    out = []
    for part in unescape(re.sub(r"<[^>]+>", " ", html)).split("\n"):
        tag = "h" if "\x00" in part else "p"
        t = re.sub(r"\s+", " ", part.replace("\x00", "")).strip()
        if t:
            out.append((tag, t))
    return out


SPEAKER = re.compile(r"^[A-Z][a-zA-Z'-]{1,15}(\s[A-Z][a-zA-Z'-]{1,15})?:?$")


def merge_speakers(lines):
    """BBC 逐字稿把說話的人名單獨放一行（Phil／Hello…），合成「Phil: Hello…」"""
    out, i = [], 0
    while i < len(lines):
        t = lines[i]
        if SPEAKER.match(t) and i + 1 < len(lines) and not SPEAKER.match(lines[i + 1]):
            out.append(f"{t.rstrip(':')}: {lines[i + 1]}")
            i += 2
            continue
        out.append(t)
        i += 1
    return out


def has_marker(html):
    return bool(re.search(r"(?i)>\s*(<[^>]+>\s*)*(full\s+)?transcript\s*:?\s*<", html))


def extract(html):
    """回傳逐字稿的段落（英文）；找不到明確的 Transcript 段落時，取正文裡的長段落"""
    paras = _paras(html)
    start = next((i for i, (_, t) in enumerate(paras) if re.fullmatch(r"(?i)(full\s+)?transcript[:：]?", t) or re.match(r"(?i)^transcript\b", t) and len(t) < 40), None)
    lines = []
    if start is not None:
        for tag, t in paras[start + 1:]:
            if lines and (STOP.match(t) or (tag.startswith("h") and len(t) < 40 and not re.match(r"^[A-Z][a-z]+\s*$", t))):
                break
            lines.append(t)
    lines = [t for t in lines if not re.match(r"(?i)^\(?note:\s*this is not a word.for.word", t) and not SPK.match(t)]
    lines = merge_speakers(lines)
    if len(lines) < 3:
        lines = [t for tag, t in paras if tag == "p" and len(t) > 40 and re.search(r"[A-Za-z]{3,}\s+[A-Za-z]{3,}", t)]
    # 去掉重複
    seen, res = set(), []
    for t in lines:
        if t not in seen or len(t) < 40:
            seen.add(t)
            res.append(t[:600])
    return res[:160]


STOP_WORDS = set("""about after again also another because been before being between both could does doing down during each from further have having here into just more most other over same should some such than that their them then there these they this those through under until very what when where which while will with would your episode english podcast daily minute minutes lesson learn learning part show week""".split())


def title_words(title):
    return [w for w in re.findall(r"[a-z]{4,}", (title or "").lower()) if w not in STOP_WORDS]


def looks_like_code(lines):
    """網頁抓錯（程式說明、選單）：很多行有程式符號或駝峰命名"""
    if not lines:
        return True
    bad = sum(1 for t in lines if re.search(r"[{};<>=]|[a-z][A-Z][a-z]|\b(px|css|html|json|var|const|function)\b", t))
    return bad > len(lines) * 0.12


def relevant(lines, title):
    """逐字稿裡要出現標題的關鍵字，才算是這一集的逐字稿"""
    words = title_words(title)
    if not words:
        return True
    text = " ".join(lines).lower()
    hit = sum(1 for w in set(words) if w[:5] in text)
    return hit >= max(1, min(2, len(set(words)) // 2))
