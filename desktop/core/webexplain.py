"""從網路上找試題詳解（不使用 AI，不花 token）

流程：搜尋引擎（DuckDuckGo，失敗時改用 Bing）→ 找出標題含年份與考試名稱的詳解網頁或 PDF
     → 下載並轉成文字 → 依題號切成每題一段 → 只保留含「解析／中譯／故選」等字樣的段落
"""
import base64
import io
import re
from datetime import datetime
from html import unescape
from urllib.parse import parse_qs, quote, unquote, urlparse

EXAM_WORDS = {"cap": "會考", "bctest": "基測", "saa": "學力檢測", "gsat": "學測", "ast": "指考", "tvet": "統測", "police": "警專", "listen": "會考英聽"}
SKIP_DOMAINS = ("youtube.com", "youtu.be", "facebook.com", "instagram.com", "scribd.com", "slideshare.net",
                "dcard.tw", "ptt.cc", "threads.net", "x.com", "twitter.com", "tiktok.com")
GOOD = re.compile(r"解析|中譯|翻譯|故選|故答案|答案為|詳解|考點|【|解：|說明：")
FW = str.maketrans("０１２３４５６７８９ＡＢＣＤＥＦＧＨＩＪＫＬ", "0123456789ABCDEFGHIJKL")


def queries_for(meta):
    y, ex = meta.get("year"), meta.get("exam")
    w = EXAM_WORDS.get(ex, "")
    if ex == "bctest":
        r = meta.get("round") or ""
        return [f"{y}年{r}基測 英文 解析", f"{y}{r}基測英語 詳解"]
    if ex == "cert":
        return ["TOEIC 多益 官方樣題 閱讀 解析", "TOEIC sample test 101 解析"]
    if ex == "cap":
        return [f"{y}會考英文 詳解", f"{y}會考 英語 閱讀 解析 pdf"]
    if ex == "listen":
        # 聽力：找學校／老師整理的「英聽文字稿＋中譯＋解析」
        return [f"{y}會考英聽 文字稿 中譯", f"{y}會考 英語聽力 詳解 pdf", f"{y}會考英聽 解析"]
    return [f"{y}{w}英文 詳解", f"{y}{w} 英文考科 解析 pdf"]


# ---------- 搜尋 ----------
def parse_ddg(html):
    out = []
    for m in re.finditer(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, flags=re.S):
        href = unescape(m.group(1))
        if "uddg=" in href:
            href = unquote(parse_qs(urlparse(href if href.startswith("http") else "https:" + href).query).get("uddg", [""])[0])
        out.append({"url": href, "title": strip_tags(m.group(2))})
    return out


def parse_bing(html):
    out = []
    for m in re.finditer(r'<li class="b_algo".*?<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, flags=re.S):
        href = unescape(m.group(1))
        if "bing.com/ck/a" in href:
            u = parse_qs(urlparse(href).query).get("u", [""])[0]
            if u.startswith("a1"):
                try:
                    href = base64.urlsafe_b64decode(u[2:] + "=" * (-len(u[2:]) % 4)).decode()
                except Exception:
                    continue
        out.append({"url": href, "title": strip_tags(m.group(2))})
    return out


def search(http, query):
    try:
        r = http(f"https://html.duckduckgo.com/html/?q={quote(query)}&kl=tw-tzh")
        res = parse_ddg(r.text) if r.ok else []
        if res:
            return res
    except Exception:
        pass
    r = http(f"https://www.bing.com/search?q={quote(query)}&setlang=zh-TW&cc=TW")
    return parse_bing(r.text) if r.ok else []


def relevant(item, meta):
    url = item["url"]
    if not url.startswith("http"):
        return False
    host = urlparse(url).netloc.lower()
    if any(host.endswith(d) for d in SKIP_DOMAINS):
        return False
    text = (item["title"] + " " + unquote(url)).replace(" ", "")
    if str(meta.get("year")) not in text:
        return False
    w = EXAM_WORDS.get(meta.get("exam"))
    if w and w not in text and not (meta.get("exam") == "ast" and "指定科目" in text) and not (meta.get("exam") == "gsat" and "學科能力" in text):
        return False
    if re.search(r"國文|數學|數甲|數乙|社會|自然|物理|化學|生物|歷史|地理|公民", item["title"]):
        return False
    if meta.get("exam") == "cap" and "聽力" in item["title"]:
        return False
    return True


# ---------- 文字擷取 ----------
def strip_tags(s):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def html_to_lines(html):
    html = re.sub(r"<(script|style|noscript|nav|header|footer)[\s\S]*?</\1>", " ", html, flags=re.I)
    html = re.sub(r"<br\s*/?>|</(p|div|li|h[1-6]|tr|section|article|blockquote)>", "\n", html, flags=re.I)
    text = unescape(re.sub(r"<[^>]+>", "", html))
    return [re.sub(r"[ \t　\xa0]+", " ", ln).strip() for ln in text.splitlines() if ln.strip()]


def pdf_to_lines(data):
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    lines = []
    for page in reader.pages[:60]:
        try:
            t = page.extract_text() or ""
        except Exception:
            continue
        lines += [re.sub(r"[ \t　]+", " ", ln).strip() for ln in t.splitlines() if ln.strip()]
    return lines


# ---------- 依題號切段 ----------
GROUP_RE = [re.compile(r"^[（(]?\s*(\d{1,2})\s*[-–~～至]\s*(\d{1,2})\s*[）)]?\s*(題組|題)?\s*$"),
            re.compile(r"^第?\s*(\d{1,2})\s*[-–~～至]\s*(\d{1,2})\s*題")]
Q_RE = re.compile(r"^(?:第\s*)?(\d{1,2})\s*(?:題)?\s*[.．、:：)）]\s*\S")


def split_blocks(lines):
    blocks, cur, buf, group = {}, 0, [], None

    def flush():
        if cur > 0 and buf:
            blocks[cur] = "\n".join(buf).strip()

    for raw in lines:
        text = re.sub(r"^[（(]\s*[A-L]\s*[）)]\s*", "", raw.translate(FW))
        g = next((m for m in (r.match(text) for r in GROUP_RE) if m), None)
        if g and int(g.group(1)) == cur + 1 and int(g.group(2)) > int(g.group(1)):
            flush()
            buf = []
            group = {"from": int(g.group(1)), "to": int(g.group(2)), "text": [raw]}
            continue
        q = Q_RE.match(text)
        if q and int(q.group(1)) in (cur + 1, cur + 2):
            flush()
            buf = []
            cur = int(q.group(1))
            if group and group["from"] <= cur <= group["to"]:
                buf += ["\n".join(group["text"]), "────────"]
                if cur == group["to"]:
                    group = None
            buf.append(raw)
            continue
        if group and cur < group["from"]:
            group["text"].append(raw)
        elif cur > 0:
            buf.append(raw)
    flush()
    return blocks


def good_blocks(blocks):
    out = {}
    for q, t in blocks.items():
        if len(t) >= 25 and GOOD.search(t):
            out[str(q)] = t[:2500] + ("…" if len(t) > 2500 else "")
    return out


# ---------- 主要功能 ----------
def fetch_lines(http, url):
    r = http(url, timeout=40)
    if not r.ok:
        return []
    ct = r.headers.get("content-type", "").lower()
    if r.content[:4] == b"%PDF" or "pdf" in ct:
        return pdf_to_lines(r.content)
    enc = "utf-8"
    m = re.search(r"charset=([\w-]+)", ct) or re.search(rb'charset=["\']?([\w-]+)', r.content[:3000])
    if m:
        enc = m.group(1) if isinstance(m.group(1), str) else m.group(1).decode()
    try:
        html = r.content.decode(enc, errors="replace")
    except LookupError:
        html = r.content.decode("utf-8", errors="replace")
    return html_to_lines(html)


def find_explanations(http, meta, progress=None, max_pages=6, extra_urls=()):
    cands, seen = [], set()
    for u in extra_urls:
        if u and u not in seen:
            seen.add(u)
            cands.append({"url": u, "title": "學校整理的詳解"})
    for q in queries_for(meta):
        progress and progress(f"在網路上搜尋詳解：{q}")
        try:
            for it in search(http, q):
                if it["url"] not in seen and relevant(it, meta):
                    seen.add(it["url"])
                    cands.append(it)
        except Exception:
            continue
    sources, per_q = [], {}
    for i, c in enumerate(cands[:max_pages], 1):
        progress and progress(f"讀取詳解來源 {i}/{min(len(cands), max_pages)}")
        try:
            blocks = good_blocks(split_blocks(fetch_lines(http, c["url"])))
        except Exception:
            continue
        if len(blocks) < 3:  # 太少題，可能不是詳解
            continue
        domain = urlparse(c["url"]).netloc.replace("www.", "")
        src = {"url": c["url"], "title": c["title"][:80], "domain": domain, "count": len(blocks)}
        sources.append(src)
        for q, t in blocks.items():
            per_q.setdefault(q, []).append({"text": t, "url": c["url"], "domain": domain})
    for lst in per_q.values():
        lst.sort(key=lambda e: -len(GOOD.findall(e["text"])))
        del lst[2:]
    return {"sources": sources, "perQuestion": per_q, "searchedAt": datetime.now().isoformat()}
