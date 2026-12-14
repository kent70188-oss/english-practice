"""閱讀 → 經典小說：版權已經過期（公共領域）的英文小說，從古騰堡計畫（Project Gutenberg）下載原文，
切成章節、句子，再慢慢翻成中文（每次自動更新翻一部分，翻好的章節就能看中文）。

只收公共領域的書（作者過世超過 70 年、美國也已經過期），哈利波特這類還有版權的書不能放。
輸出：data/books/index.json（書單、章節）、data/books/<書>/<章>.json（{"title","lines":[{"en","zh","para"}]}）
用法：python web_books.py data [翻譯分鐘數]"""
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# (代號, 古騰堡編號, 英文書名, 中文書名, 作者, 程度, 介紹)；簡單、短的放前面
BOOKS = [
    ("oz", 55, "The Wonderful Wizard of Oz", "綠野仙蹤", "L. Frank Baum", "初中級", "桃樂絲被龍捲風吹到奧茲國，跟稻草人、錫樵夫和膽小獅一起去找魔法師。句子短、用字簡單，最適合第一本。"),
    ("alice", 11, "Alice's Adventures in Wonderland", "愛麗絲夢遊仙境", "Lewis Carroll", "中級", "愛麗絲追著兔子掉進洞裡，遇到各種奇怪的角色。有很多文字遊戲，對話多。"),
    ("peter-pan", 16, "Peter Pan", "小飛俠彼得潘", "J. M. Barrie", "中級", "不會長大的男孩帶溫蒂和弟弟們飛到夢幻島，跟虎克船長對抗。"),
    ("secret-garden", 113, "The Secret Garden", "祕密花園", "Frances Hodgson Burnett", "中級", "孤單任性的瑪麗在英國鄉下大宅發現一座被鎖起來的花園。"),
    ("christmas-carol", 46, "A Christmas Carol", "小氣財神", "Charles Dickens", "中高級", "吝嗇的老闆史古基在聖誕夜被三個鬼魂帶去看過去、現在和未來。篇幅短。"),
    ("sherlock", 1661, "The Adventures of Sherlock Holmes", "福爾摩斯探案", "Arthur Conan Doyle", "中高級", "名偵探福爾摩斯和華生的 12 個短篇推理故事，一章就是一個案子。"),
    ("anne", 45, "Anne of Green Gables", "清秀佳人", "L. M. Montgomery", "中高級", "話很多、想像力豐富的孤兒安妮被加拿大愛德華王子島上的一對兄妹收養。"),
    ("treasure-island", 120, "Treasure Island", "金銀島", "Robert Louis Stevenson", "中高級", "少年吉姆拿到藏寶圖，跟一群海盜出海找寶藏。"),
]

HEAD_RE = re.compile(r"^(chapter|stave|adventure|book|part)\b[\s.:—-]*([0-9]+|[ivxlc]+|one|two|three|four|five|six|seven|eight|nine|ten|first|second|third|fourth|fifth)\b.*$|^[IVXLC]+\.\s+[A-Z].{0,60}$|^[0-9]{1,2}\.?$", re.I)
ABBR = r"(?<!\bMr\.)(?<!\bMrs\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bMs\.)(?<!\bMt\.)(?<!\bNo\.)"
SENT_RE = re.compile(ABBR + r"(?:(?<=[.!?])|(?<=[.!?][\"'”’)]))\s+(?=[\"'“‘(]*[A-Z])")


def fetch_text(n):
    for url in (f"https://www.gutenberg.org/cache/epub/{n}/pg{n}.txt", f"https://www.gutenberg.org/files/{n}/{n}-0.txt", f"https://www.gutenberg.org/files/{n}/{n}.txt"):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "english-practice-app (learning; contact via GitHub)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8-sig", errors="replace")
        except Exception as e:  # noqa: BLE001
            err = e
    raise RuntimeError(f"下載不到古騰堡 {n}：{err}")


def strip_gutenberg(t):
    t = t.replace("\r\n", "\n")
    a = re.search(r"\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG.*?\*\*\*", t, re.I)
    b = re.search(r"\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG", t, re.I)
    return t[a.end() if a else 0:b.start() if b else len(t)]


def paragraphs(block):
    out = []
    for p in re.split(r"\n\s*\n", block):
        p = re.sub(r"\s+", " ", p.replace("_", "")).strip()
        if not p or re.fullmatch(r"[*\s.]+", p) or re.match(r"^\[?(illustration|footnote)", p, re.I):
            continue
        out.append(p)
    return out


def split_chapters(text):
    """找章節標題（Chapter I、STAVE ONE、I. A SCANDAL IN BOHEMIA…）；目錄裡的標題後面沒什麼內容，會被丟掉"""
    lines = text.split("\n")
    heads = [i for i, l in enumerate(lines) if len(l.strip()) < 80 and HEAD_RE.match(l.strip()) and (i == 0 or not lines[i - 1].strip())]
    chaps = []
    for k, i in enumerate(heads):
        j = heads[k + 1] if k + 1 < len(heads) else len(lines)
        # 標題下一行常常是章名（Chapter I / Down the Rabbit-Hole）
        title = lines[i].strip()
        body_start = i + 1
        nxt = [x for x in range(i + 1, min(j, i + 4)) if lines[x].strip()]
        if nxt and len(lines[nxt[0]].strip()) < 70 and not re.search(r"[.!?,;]\s*$", lines[nxt[0]].strip()) and (nxt[0] + 1 >= j or not lines[nxt[0] + 1].strip()):
            title += " — " + lines[nxt[0]].strip()
            body_start = nxt[0] + 1
        paras = paragraphs("\n".join(lines[body_start:j]))
        words = sum(len(p.split()) for p in paras)
        if words < 300:  # 目錄、插圖清單
            continue
        chaps.append({"title": re.sub(r"\s+", " ", title), "paras": paras, "words": words})
    if not chaps:  # 找不到章節：整本切成每段約 2500 字
        paras, cur, n = paragraphs(text), [], 0
        for p in paras:
            cur.append(p)
            n += len(p.split())
            if n > 2500:
                chaps.append({"title": f"Part {len(chaps) + 1}", "paras": cur, "words": n})
                cur, n = [], 0
        if cur:
            chaps.append({"title": f"Part {len(chaps) + 1}", "paras": cur, "words": n})
    return chaps


def sentences(p):
    ss = [s.strip() for s in SENT_RE.split(p) if s and s.strip()]
    out = []
    for s in ss:  # 太長的句子在分號、冒號斷開
        while len(s) > 400 and re.search(r"[;:] ", s[150:]):
            m = re.search(r"[;:] ", s[150:])
            out.append(s[:150 + m.start() + 1])
            s = s[150 + m.end():]
        out.append(s)
    return out


def build_book(root, bid, n):
    text = strip_gutenberg(fetch_text(n))
    chaps = split_chapters(text)
    d = root / bid
    d.mkdir(parents=True, exist_ok=True)
    out = []
    for k, c in enumerate(chaps, 1):
        lines = []
        for p in c["paras"]:
            ss = sentences(p)
            for q, s in enumerate(ss):
                lines.append({"en": s, "zh": "", **({"para": True} if q == len(ss) - 1 else {})})
        (d / f"{k}.json").write_text(json.dumps({"title": c["title"], "lines": lines}, ensure_ascii=False, separators=(",", ":")), "utf-8")
        out.append({"n": k, "title": c["title"], "words": c["words"], "lines": len(lines)})
    return out


def load(p, d):
    try:
        return json.loads(p.read_text("utf-8"))
    except Exception:  # noqa: BLE001
        return d


def main():
    data = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
    minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 10
    root = data / "books"
    root.mkdir(parents=True, exist_ok=True)
    idx = load(root / "index.json", {"books": []})
    have = {b["id"]: b for b in idx.get("books", [])}
    books = []
    for bid, n, title, zh, author, level, desc in BOOKS:
        b = have.get(bid)
        if not b or not b.get("chapters"):
            try:
                ch = build_book(root, bid, n)
                print(f"{zh}：{len(ch)} 章", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"{zh}：{e}", flush=True)
                ch = []
            b = {"chapters": ch}
        b.update({"id": bid, "gutenberg": n, "title": title, "zh": zh, "author": author, "level": level, "desc": desc})
        if b["chapters"]:
            books.append(b)
    # 翻譯：每本書從第 1 章開始，大家輪流翻（每本都能先看前面幾章）
    from core import translate
    from core.backend import Backend
    from core.net import Http
    from core.storage import Store

    b0 = Backend(Http(), Store(data.parent / (data.name + "-cache")), lambda m: None)
    start, got, blocked = time.time(), 0, False
    todo = [(bk, c) for k in range(max((len(bk["chapters"]) for bk in books), default=0)) for bk in books if k < len(bk["chapters"]) for c in [bk["chapters"][k]]]
    for bk, c in todo:
        if blocked or time.time() - start > minutes * 60:
            break
        f = root / bk["id"] / f"{c['n']}.json"
        ch = load(f, None)
        if not ch:
            continue
        miss = [l for l in ch["lines"] if not l.get("zh")]
        if not miss and ch.get("zh_title"):
            c.update(done=1, zh_title=ch["zh_title"])
            continue
        try:
            if not ch.get("zh_title"):
                ch["zh_title"] = (translate.translate_lines(b0.http, [ch["title"]], raise_error=True) or [""])[0]
            for i in range(0, len(miss), 20):
                if time.time() - start > minutes * 60:
                    break
                part = miss[i:i + 20]
                res = translate.translate_lines(b0.http, [l["en"] for l in part], raise_error=True)
                for l, z in zip(part, res):
                    if z and re.search(r"[一-鿿]", z):
                        l["zh"] = z.strip()
                        got += 1
                time.sleep(1.5)
        except Exception as e:  # noqa: BLE001
            print(f"  小說翻譯被擋，下次再接著翻：{e}", flush=True)
            blocked = True
        f.write_text(json.dumps(ch, ensure_ascii=False, separators=(",", ":")), "utf-8")
        c["zh_title"] = ch.get("zh_title", "")
        c["done"] = round(sum(1 for l in ch["lines"] if l.get("zh")) / max(1, len(ch["lines"])), 2)
    for bk in books:
        for c in bk["chapters"]:
            if "done" not in c:
                ch = load(root / bk["id"] / f"{c['n']}.json", {"lines": []})
                c["done"] = round(sum(1 for l in ch["lines"] if l.get("zh")) / max(1, len(ch["lines"])), 2)
                c["zh_title"] = ch.get("zh_title", "")
    (root / "index.json").write_text(json.dumps({"books": books}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"小說：{len(books)} 本；這次翻了 {got} 句", flush=True)


if __name__ == "__main__":
    main()
