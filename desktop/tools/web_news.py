"""今日時事的「整篇文章」→ data/news.json。
來源 Global Voices（CC BY 3.0：可以轉載、翻譯，要標作者、原文連結、授權、有沒有改過）。
轉載自合作媒體的文章授權不同，跳過。只留最近 30 天（使用者 2026-12-29 要的；不到 5 篇時補到 5 篇），舊的自動刪除。
用法：python web_news.py data"""
import datetime as dt
import json
import re
import sys
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.net import Http  # noqa: E402
from core.translate import translate_context  # noqa: E402
from core.s2t import tw_terms  # noqa: E402

FEED = "https://globalvoices.org/feed/"
KEEP_DAYS = 30
KEEP_MIN = 5
CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"
CREATOR = "{http://purl.org/dc/elements/1.1/}creator"
PARTNER = re.compile(r"originally (?:written|published|appeared)|content[- ](?:sharing|partnership)|republish|was published on .{4,60} in |under a (?:partnership|media)", re.I)
SKIP = re.compile(r"rape|sexual (?:abuse|assault|violence)|child porn|porn|suicide", re.I)
GRAPHIC = re.compile(r"\brap(?:e|ed|ist)\b|child (?:sexual|porn)", re.I)
BOILER = re.compile(r"^(?:Originally published on|This (?:post|article|story) is part of|You can support this coverage|Subscribe to|Read more:|Photo |Image |Screenshot )", re.I)
ABBR = re.compile(r"(?:\b(?:Mr|Mrs|Ms|Dr|Prof|St|Jr|Sr|vs|etc|No|Gen|Sen|Rep|Gov|Inc|Ltd|Co|[A-Z])|\b(?:e\.g|i\.e|U\.S|U\.K|U\.N|a\.m|p\.m))\.$")


def text(h):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", h))).strip()


def sentences(p):
    out, cur = [], ""
    for bit in re.split(r"(?<=[.!?])(?=[\s”’\"')])|(?<=[.!?][”’\"')])(?=\s)", p):
        cur += bit
        s = cur.strip()
        if not s or not re.search(r"[.!?][”’\"')]*$", s) or ABBR.search(s) or s.count("“") > s.count("”") and len(s) < 400:
            continue
        out.append(s)
        cur = ""
    if cur.strip():
        out.append(cur.strip())
    res = []
    for s in out:  # 只剩引號的碎片接回上一句
        if res and not re.search(r"\w", s):
            res[-1] += s
        else:
            res.append(s)
    return res


def paragraphs(h):
    h = re.sub(r"(?s)<(script|style|iframe|figure|table|noscript)\b.*?</\1>", " ", h)
    h = re.sub(r'(?s)<div[^>]*class="[^"]*(?:wp-caption|embed|twitter)[^"]*".*?</div>', " ", h)
    h = re.sub(r"(?s)<p class=.originally-published.*?</p>", " ", h)
    out = []
    for tag, body in re.findall(r"(?s)<(p|h2|h3|h4|li)\b[^>]*>(.*?)</\1>", h):
        t = text(body)
        if re.search(r"[A-Za-z]{2}", t) and not BOILER.search(t):
            out.append((tag, t))
    return out


def article(item):
    raw = item.findtext(CONTENT) or ""
    title, url = text(item.findtext("title") or ""), (item.findtext("link") or "").split("?")[0]
    ps = paragraphs(raw)
    body = " ".join(t for _, t in ps)
    n = len(body.split())
    if PARTNER.search(re.sub(r"Originally published on Global Voices", " ", text(raw))) or SKIP.search(title) or GRAPHIC.search(body) or not 250 <= n <= 1600 or not re.match(r"https://globalvoices\.org/\d{4}/", url):
        return None
    day = parsedate_to_datetime(item.findtext("pubDate")).astimezone(dt.timezone(dt.timedelta(hours=8))).date().isoformat()
    lines = []
    for tag, t in ps:
        ss = [t] if tag.startswith("h") else sentences(t)
        for k, s in enumerate(ss):
            lines.append({"en": s, "zh": "", **({"h": 1} if tag.startswith("h") else {}), **({"p": 1} if k == len(ss) - 1 else {})})
    return {"id": url.rstrip("/").rsplit("/", 1)[1], "date": day, "title": title, "zh": "", "by": text(item.findtext(CREATOR) or ""), "url": url, "words": n, "lines": lines}


def fill_zh(http, x, tr=translate_context):
    """補上標題和每句的中文，並轉成台灣用語（12/29：機器翻譯會出現「網絡、屏幕、信息」，舊資料也一起修）。"""
    if not x["zh"]:
        x["zh"] = tr(http, [x["title"]])[0]
    x["zh"] = tw_terms(x["zh"])
    todo = [l for l in x["lines"] if not l["zh"]]
    if todo:
        for l, z in zip(todo, tr(http, [l["en"] for l in todo], [bool(l.get("p")) for l in todo])):
            l["zh"] = z
    for l in x["lines"]:
        l["zh"] = tw_terms(l["zh"])


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "data") / "news.json"
    http = Http()
    old = json.loads(path.read_text("utf-8")) if path.exists() else {"items": []}
    by = {x["id"]: x for x in old["items"]}
    try:
        r = http(FEED, timeout=40)
        if not r.ok:
            raise RuntimeError(f"HTTP {r.status}")
        for it in ET.fromstring(r.text.encode("utf-8")).iter("item"):
            a = article(it)
            if a and a["id"] not in by:
                by[a["id"]] = a
    except Exception as e:  # 抓不到就只整理舊的
        print("這次沒抓到新文章：", str(e)[:120])
    items = sorted(by.values(), key=lambda x: x["date"], reverse=True)
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
    edge = (today - dt.timedelta(days=KEEP_DAYS - 1)).isoformat()
    items = [x for i, x in enumerate(items) if x["date"] >= edge or i < KEEP_MIN]
    for x in items:
        fill_zh(http, x)
    new = {"license": "CC BY 3.0", "items": items}
    if new != old:
        path.write_text(json.dumps(new, ensure_ascii=False, separators=(",", ":")), "utf-8")
    for x in items:
        print(x["date"], x["words"], "字", sum(1 for l in x["lines"] if l["zh"]), "/", len(x["lines"]), "句有中文", x["zh"] or x["title"])


if __name__ == "__main__":
    main()
