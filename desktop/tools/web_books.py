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
    ("peter-rabbit", 14838, "The Tale of Peter Rabbit", "彼得兔的故事", "Beatrix Potter", "初級", "調皮的小兔子彼得偷跑進麥奎格先生的菜園。很短、很簡單，十分鐘就能讀完，適合當第一本。"),
    ("velveteen", 11757, "The Velveteen Rabbit", "絨毛兔", "Margery Williams", "初級", "一隻絨布玩具兔子想知道怎樣才能變成「真的」。短篇，句子簡單、很溫暖。"),
    ("aesop", 11339, "Aesop's Fables", "伊索寓言", "Aesop（V. S. Vernon Jones 英譯）", "初級", "狐狸與葡萄、龜兔賽跑……一則一兩分鐘就能讀完，每則最後有一句寓意。"),
    ("oz", 55, "The Wonderful Wizard of Oz", "綠野仙蹤", "L. Frank Baum", "初中級", "桃樂絲被龍捲風吹到奧茲國，跟稻草人、錫樵夫和膽小獅一起去找魔法師。句子短、用字簡單，最適合第一本。"),
    ("alice", 11, "Alice's Adventures in Wonderland", "愛麗絲夢遊仙境", "Lewis Carroll", "中級", "愛麗絲追著兔子掉進洞裡，遇到各種奇怪的角色。有很多文字遊戲，對話多。"),
    ("peter-pan", 16, "Peter Pan", "小飛俠彼得潘", "J. M. Barrie", "中級", "不會長大的男孩帶溫蒂和弟弟們飛到夢幻島，跟虎克船長對抗。"),
    ("secret-garden", 113, "The Secret Garden", "祕密花園", "Frances Hodgson Burnett", "中級", "孤單任性的瑪麗在英國鄉下大宅發現一座被鎖起來的花園。"),
    ("christmas-carol", 46, "A Christmas Carol", "小氣財神", "Charles Dickens", "中高級", "吝嗇的老闆史古基在聖誕夜被三個鬼魂帶去看過去、現在和未來。篇幅短。"),
    ("sherlock", 1661, "The Adventures of Sherlock Holmes", "福爾摩斯探案", "Arthur Conan Doyle", "中高級", "名偵探福爾摩斯和華生的 12 個短篇推理故事，一章就是一個案子。"),
    ("anne", 45, "Anne of Green Gables", "清秀佳人", "L. M. Montgomery", "中高級", "話很多、想像力豐富的孤兒安妮被加拿大愛德華王子島上的一對兄妹收養。"),
    ("black-beauty", 271, "Black Beauty", "黑神駒", "Anna Sewell", "中級", "一匹黑馬用自己的口吻說牠一生遇到的主人，有好有壞。句子平順，很適合練閱讀。"),
    ("jungle-book", 236, "The Jungle Book", "叢林奇譚", "Rudyard Kipling", "中級", "在叢林裡被狼養大的男孩毛克利，跟熊巴魯、黑豹巴希拉一起對抗老虎謝利汗。"),
    ("railway-children", 1874, "The Railway Children", "鐵路邊的孩子們", "E. Nesbit", "中級", "三個孩子搬到鄉下的鐵路旁邊，每天跟火車揮手，慢慢解開爸爸失蹤的祕密。"),
    ("little-women", 514, "Little Women", "小婦人", "Louisa May Alcott", "中高級", "馬區家四姊妹在美國南北戰爭時期一起長大的故事。篇幅比較長。"),
    ("dot-kangaroo", 3703, "Dot and the Kangaroo", "小桃與袋鼠", "Ethel C. Pedley", "初級", "五歲的小桃在澳洲叢林迷路，袋鼠給她吃了能聽懂動物說話的果子，帶她認識鴨嘴獸、笑翠鳥等澳洲動物。"),
    ("happy-prince", 902, "The Happy Prince and Other Tales", "快樂王子", "Oscar Wilde", "初中級", "王爾德的童話集：快樂王子雕像和小燕子、夜鶯與玫瑰、自私的巨人……一篇十幾分鐘。"),
    ("four-million", 2776, "The Four Million", "歐亨利短篇集（含〈聖誕禮物〉）", "O. Henry", "中級", "紐約小人物的短篇故事，篇篇很短、結局常有反轉，最有名的是〈聖誕禮物〉（The Gift of the Magi）。"),
    ("seven-aussies", 4731, "Seven Little Australians", "七個澳洲小孩", "Ethel Turner", "中級", "1894 年的澳洲經典：雪梨一個大家庭裡七個調皮小孩的故事，可以看到以前澳洲的生活。"),
    ("call-wild", 215, "The Call of the Wild", "野性的呼喚", "Jack London", "中級", "家犬巴克被賣到阿拉斯加拉雪橇，慢慢找回野性。一百多頁，節奏很快。"),
    ("lawson", 7144, "While the Billy Boils", "亨利・勞森短篇集", "Henry Lawson", "中高級", "澳洲最有名的短篇作家，寫內陸叢林、剪羊毛工人、牧場的生活。用字比較老，有不少澳洲方言。"),
    ("treasure-island", 120, "Treasure Island", "金銀島", "Robert Louis Stevenson", "中高級", "少年吉姆拿到藏寶圖，跟一群海盜出海找寶藏。"),
]

HEAD_RE = re.compile(r"^(chapter|stave|adventure|book|part)\b[\s.:—-]*([0-9]+|[ivxlc]+|one|two|three|four|five|six|seven|eight|nine|ten|first|second|third|fourth|fifth)\b.*$|^[IVXLC]+\.\s+[A-Z].{0,60}$|^[0-9]{1,2}\.?$", re.I)
ABBR = r"(?<!\bMr\.)(?<!\bMrs\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bMs\.)(?<!\bMt\.)(?<!\bNo\.)"
# 有些書的章節標題格式比較特別：(額外的標題規則, 版本)；改了規則就把版本加 1，那本書會重新下載切章節
CAPS = r"^[A-Z][A-Z'’\"“” ,.!?&-]{3,60}$"  # 全大寫的篇名（短篇集：THE HAPPY PRINCE、MOWGLI'S BROTHERS）
SPECIAL = {"treasure-island": (r"^[IVXLC]+$", 2), "lawson": (CAPS, 1), "happy-prince": (CAPS, 1), "four-million": (CAPS, 1), "jungle-book": (CAPS, 1)}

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


def is_subtitle(t):
    """章節標題下一行的章名：短、像標題（全大寫或結尾不是句號逗號）"""
    t = t.strip()
    return 0 < len(t) < 70 and (t.isupper() or not re.search(r"[.,;:]\s*$", t))


def split_chapters(text, extra=None):
    """找章節標題（Chapter I、STAVE ONE、I. A SCANDAL IN BOHEMIA…）；目錄裡的標題後面沒什麼內容，會被丟掉"""
    lines = text.split("\n")
    xre = re.compile(extra) if extra else None
    heads = [i for i, l in enumerate(lines) if len(l.strip()) < 80 and (HEAD_RE.match(l.strip()) or (xre and xre.match(l.strip()))) and (i == 0 or not lines[i - 1].strip())]
    chaps = []
    for k, i in enumerate(heads):
        j = heads[k + 1] if k + 1 < len(heads) else len(lines)
        # 標題下一行常常是章名（Chapter I / Down the Rabbit-Hole）
        title = lines[i].strip()
        body_start = i + 1
        nxt = [x for x in range(i + 1, min(j, i + 4)) if lines[x].strip()]
        if nxt and is_subtitle(lines[nxt[0]]) and (nxt[0] + 1 >= j or not lines[nxt[0] + 1].strip()):
            title += " — " + lines[nxt[0]].strip()
            body_start = nxt[0] + 1
        paras = paragraphs("\n".join(lines[body_start:j]))
        words = sum(len(p.split()) for p in paras)
        if words < 300:
            # 第一章之前的（目錄、插圖清單）丟掉；之後的短段落（詩、小標題）併到前一章，內容不會不見
            if chaps:
                chaps[-1]["paras"] += [re.sub(r"\s+", " ", title)] + paras
                chaps[-1]["words"] += words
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
    chaps = split_chapters(text, SPECIAL.get(bid, (None, 1))[0])
    if (root / bid).exists():
        for f in (root / bid).glob("*.json"):
            f.unlink()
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


def fix_titles(root, b):
    """舊版切章節時，章名在下一行而且結尾是 ! 或 ? 的（COME AWAY, COME AWAY!、Who Stole the Tarts?）沒有接到標題：補上，並從內文拿掉"""
    for c in b["chapters"]:
        if " — " in c["title"] or not re.fullmatch(r"(chapter|stave)\s+[0-9ivxlc]+\.?", c["title"].strip(), re.I):
            continue
        f = root / b["id"] / f"{c['n']}.json"
        ch = load(f, None)
        if not ch or not ch["lines"]:
            continue
        first = ch["lines"][0]
        if first.get("para") and is_subtitle(first["en"]) and len(first["en"].split()) <= 10:
            ch["title"] = c["title"] = f"{c['title']} — {first['en']}"
            ch["lines"] = ch["lines"][1:]
            if first.get("zh"):
                ch["zh_title"] = c["zh_title"] = ch.get("zh_title") or first["zh"]
            c["lines"] = len(ch["lines"])
            f.write_text(json.dumps(ch, ensure_ascii=False, separators=(",", ":")), "utf-8")


_S2T = {}


def to_trad(t, data_dir):
    """翻譯服務偶爾會回簡體：用網站的 data/s2t.json（簡轉繁對照表）轉成繁體；看起來已經是繁體就不動"""
    if not _S2T:
        try:
            d = json.loads((data_dir / "s2t.json").read_text("utf-8"))
            _S2T.update(m=d["m"], p=d["p"], n=max(len(k) for k in d["p"]))
        except Exception:  # noqa: BLE001
            _S2T.update(m={}, p={}, n=1)
    m, ph, n = _S2T["m"], _S2T["p"], _S2T["n"]
    from core.s2t import AMBIGUOUS
    if not any(c in m and m[c] != c and c not in AMBIGUOUS for c in t):
        return t
    out, i = [], 0
    while i < len(t):
        for L in range(min(n, len(t) - i), 1, -1):
            if t[i:i + L] in ph:
                out.append(ph[t[i:i + L]])
                i += L
                break
        else:
            out.append(m.get(t[i], t[i]))
            i += 1
    return "".join(out)


def tidy_zh(root, b):
    """翻譯換成繁體、台灣用語；Stave（小氣財神的「節」）不是五線譜"""
    from core import s2t
    for c in b["chapters"]:
        f = root / b["id"] / f"{c['n']}.json"
        ch = load(f, None)
        if not ch:
            continue
        before = json.dumps(ch, ensure_ascii=False)
        for l in ch["lines"]:
            if l.get("zh"):
                l["zh"] = s2t.tw_terms(to_trad(l["zh"], root.parent))
        z = ch.get("zh_title") or ""
        if re.match(r"stave", ch["title"], re.I):
            z = re.sub(r"^[^：:]*?[IVXLC一二三四五0-9]+\s*[:：]\s*", f"第 {c['n']} 節：", z)
        if z:
            ch["zh_title"] = c["zh_title"] = s2t.tw_terms(to_trad(z, root.parent))
        if json.dumps(ch, ensure_ascii=False) != before:
            f.write_text(json.dumps(ch, ensure_ascii=False, separators=(",", ":")), "utf-8")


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
        ver = SPECIAL.get(bid, (None, 1))[1]
        if b and b.get("chapters"):
            fix_titles(root, b)
        if not b or not b.get("chapters") or b.get("ver", 1) < ver:
            try:
                ch = build_book(root, bid, n)
                print(f"{zh}：{len(ch)} 章", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"{zh}：{e}", flush=True)
                ch = []
            b = {"chapters": ch, "ver": ver}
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
        tidy_zh(root, bk)
        for c in bk["chapters"]:
            if "done" not in c:
                ch = load(root / bk["id"] / f"{c['n']}.json", {"lines": []})
                c["done"] = round(sum(1 for l in ch["lines"] if l.get("zh")) / max(1, len(ch["lines"])), 2)
                c["zh_title"] = ch.get("zh_title", "")
    (root / "index.json").write_text(json.dumps({"books": books}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"小說：{len(books)} 本；這次翻了 {got} 句", flush=True)


if __name__ == "__main__":
    main()
