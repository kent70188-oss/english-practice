"""照原書重新分章：從原書（古騰堡 HTML）的標題找出每章從哪一句開始，再把現有的句子重切。句子和中文一字不動，只換章的界線和章名。
用法：python rechapter.py data 原書夾 [--only 書,書] [--write]（不加 --write 只列出會怎麼改）"""
import gzip
import json
import re
import statistics
import sys
from pathlib import Path

import web_books as w

LIMIT = 20000   # 超過這麼多字、底下又有小標題的，再往下一層分
HUGE = 20000    # 原書沒有再分的超長章：手機一次開太重，切成（一）（二）
CHAP = re.compile(r"^\W*(chapter|chap\.|book|canto|letter|stave|act|part|volume|vol\.|lecture|essay|sermon|fable|tale|ode|elegy|c h a p|the (first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth))\b", re.I)
NUM = re.compile(r"^\W*((chapter|chap|book|part|canto|section|act|scene|letter|stave|volume|vol|sect|lecture|c h a p)?[\W_]*([ivxlcdm]+|\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|last)[\W_]*)+$", re.I)
PART = re.compile(r"^\W*(part|book|volume|vol\.|act|the (first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth) (part|book))\b.{0,60}$", re.I)
BARE = re.compile(r"^\W*([IVXLC]+|\d+)\W*$")
JUNK = re.compile(r"^\W*((table of )?contents|(list of )?illustrations|index|glossary|(foot)?notes|transcriber.*|errata|the end|end of .*|finis|bibliography|advertisements?|by|(translated|edited|illustrated|written|with) (by|from|into)\b.*|by [A-Z].*|a novel|(the )?full project gutenberg.*|works? by .*|books by .*)\W*$", re.I)
SUMMARY = re.compile(r"^\W*(chapter |book )?(summary|argument|synopsis|contents of (the )?chapter.*)\W*$", re.I)
norm = lambda t: re.sub(r"[^a-z0-9]+", "", t.lower())


_CC = []


def cnorm(t):
    """中文比對用：只留漢字，全部換成簡體（版本之間繁簡、異體字不同）"""
    if not _CC:
        import opencc
        _CC.append(opencc.OpenCC("t2s"))
    return _CC[0].convert(re.sub(r"[^\u3400-\u9fff]", "", t.split("\n（註")[0]))


def unnote(t):
    """章名後面的註腳號碼：.2、[30]、<1>、(41)、[596 a.d.]、*"""
    if " — " in t:
        return " — ".join(unnote(x) for x in t.split(" — "))
    t = re.sub(r"^\[pg \d+\]\s*", "", t)
    t = re.sub(r"^MOTLEY'S HISTORY OF THE NETHERLANDS, PG EDITION, VOLUME (\d+)\.?$", r"Volume \1", t)
    t = re.sub(r"(?i)(?<!no\.)(?<!vol\.)(?<!chap\.)(?<=[^\W\d_][,.;])\d{1,3}(?=\s|\[|$)", "", t)
    return re.sub(r"(?i)(\s*(\[(FN#)?\d+\*?\]|\[\d+[^\]]{0,12}a\.\s?d\.\]|<\d+>|(?<=\S)\(\d{1,3}\*?\)|(?<=\s)\(\d\d\)|\*))+$", "", t).strip() or t


class Node:
    def __init__(s, lv, title):
        s.lv, s.title, s.kids, s.text, s.own, s.pos = lv, title, [], [], 0, -1

    @property
    def words(s):
        return s.own + sum(k.words for k in s.kids)

    def first(s):
        """這一章第一段內文（自己沒有就往下找）"""
        if s.text:
            return s.text
        return next((f for k in s.kids if (f := k.first())), [])


def tree(blocks):
    root = Node(0, "")
    stack = [root]
    for k, t in blocks:
        t = re.sub(r"\bC H A P\b", "CHAP", " ".join(t.split()))
        if k.startswith("h") and not SUMMARY.match(t):
            lv = int(k[1])
            while stack[-1].lv >= lv:
                stack.pop()
            n = Node(lv, unnote(w.clean_title(t)))
            stack[-1].kids.append(n)
            stack.append(n)
        else:
            n = stack[-1]
            n.own += len(t.split())
            if len(n.text) < 3:
                n.text.append(t)
    return root


def join(a, b):
    a, b = a.strip(" .—-"), b.strip()
    if NUM.match(a):
        return b if norm(b).startswith(norm(a)) and NUM.match(b) else f"{a} — {b}"
    return b if not a or norm(a) in norm(b) else a if norm(b) in norm(a) else f"{a} — {b}"


def leaves(n, total, up="", force=False):
    """把標題樹攤平成章：[(章名, 節點, 字數)]"""
    kids = [k for k in n.kids if k.words or k.title]
    if len(kids) == 1 and n.own < 60 and n.lv:  # 「CHAPTER I」下一行才是章名
        k = kids[0]
        k.title = join(n.title, k.title) if CHAP.match(n.title) or NUM.match(n.title) else k.title
        return leaves(k, total, up, force or n.words > total * .6)
    heads = [k for k in kids if CHAP.match(k.title)]
    split = kids and (force or not n.lv or n.words > total * .6 or (n.words > LIMIT and statistics.median(k.words for k in kids) >= 300) or (len(heads) >= 2 and len(heads) >= len(kids) * .6 and n.words > 3000)
                      or (n.words > 3000 and len(kids) >= 3 and not CHAP.match(n.title) and not NUM.match(n.title) and statistics.median(k.words for k in kids) >= 500))
    if not split:
        t = n.title
        if kids and n.own < 60 and (NUM.match(t) or CHAP.match(t)) and len(kids[0].title) < 90 and not re.match(r"[\"“‘']", kids[0].title) and not NUM.match(kids[0].title) and kids[0].own < 30:
            t = join(t, kids[0].title)
        return [(t, n, n.words, up)]
    out = []
    if n.lv and n.own >= 200:
        out.append((n.title, Own(n), n.own, up))
    name = n.title if n.lv and n.words < total * .6 else up
    # 標題後面沒有內文的（部名、書名頁）：當下一章的上層名字
    label = part = named = ""
    for k in kids:
        if k.words < 40 and not k.kids:
            if k.title and not JUNK.match(k.title) and (CHAP.match(k.title) or NUM.match(k.title)):
                label = k.title
                if PART.match(label):
                    part = label
            continue
        if part and PART.match(k.title):
            part = ""
        if label and label != part and NUM.match(label) and not NUM.match(k.title) and not CHAP.match(k.title):
            k.title = join(label, k.title)
        elif BARE.match(k.title) and named and not part:  # 「導論」後面的 II、III：補上所屬那篇的名字
            k.title = f"{named} — {k.title}"
        elif not NUM.match(k.title):
            named = "" if CHAP.match(k.title) or JUNK.match(k.title) or len(k.title) > 60 else k.title.strip(" .")
        if part:
            out += leaves(k, total, join(name, part) if name else part)
            label = ""
            continue
        label = ""
        out += leaves(k, total, name)
    return out


class Own:  # 部名後面、第一章前面那段內文自己成一章
    def __init__(s, n):
        s.n = n

    def first(s):
        return s.n.text


def names(ls):
    """只有編號、而且重複的章名（每卷都有 CHAPTER I）前面加上卷名"""
    ts = [t for t, *_ in ls]
    dup = {t for t in ts if ts.count(t) > 1}
    out = [(join(up, t) if up and (t in dup or (NUM.match(t) and not NUM.match(up) and len(up) < 60)) else t, n, k) for t, n, k, up in ls]
    pre = [t.partition(" — ")[0] for t, *_ in out if " — " in t]
    top = max(set(pre), key=pre.count) if pre else ""
    if len(pre) >= 3 and pre.count(top) >= .7 * len(out) and not CHAP.match(top) and not NUM.match(top):
        cutp = [(t[len(top) + 3:] if t.startswith(top + " — ") else t) for t, *_ in out]
        if len(set(cutp)) >= len(cutp) - 1:
            out = [(c, n, k) for c, (_, n, k) in zip(cutp, out)]
    return out


# ---- 中文古書：原書的回、卷、篇名 ----
_N = "〇○零一二三四五六七八九十百廿卅0-9"
HUI = re.compile(rf"^\W?第\s*([{_N}]{{1,5}})\s*([回卷則齣章])(?![中了])[\s:：]*(.*)$")
_T = lambda *a: re.compile("^(" + "|".join(a) + ")$")
CN = {  # 書代號 → (標題行的樣子, 標題怎麼寫)；沒列的用「第幾回／第幾卷」
    "guwen": (re.compile(r"^(卷[一二三四五六七八九十]+)‧(\S+)\s*(\S*)$"), lambda m: f"{m[2]}（{m[3].split('‧')[0]}）" if m[3] else m[2]),
    "shiji-cn": (re.compile(r"^史記\s+(\S.*)$"), lambda m: m[1]),
    "shishuo": (re.compile(r"^(\S{2,4})(第[一二三四五六七八九十]+)$"), lambda m: f"{m[2]}　{m[1]}"),
    "tiangong": (re.compile(r"^(\S{2,4})(第[一二三四五六七八九十]+)$|^(自序)$"), lambda m: m[3] or f"{m[2]}　{m[1]}"),
    "mengxi": (re.compile(r"^(卷[一二三四五六七八九十]+)\s+(\S+)$"), lambda m: f"{m[1]}　{m[2]}"),
    "shanhaijing": (re.compile(r"^(\S{2,4}經)$"), lambda m: m[1]),
    "liaozhai-cn": (re.compile(r"^〈(.+)〉$"), lambda m: m[1]),
    "shijing-cn": (re.compile(r"^([^\d.、。，]{2,9})$"), lambda m: m[1]),
    "xuxiake": (re.compile(r"^(\S{2,14}日記\S{0,4})$"), lambda m: m[1]),
    "taoan": (re.compile(r"^((?:[^，。、：！？\s]\u3000?){2,8})$"), lambda m: m[1].replace("\u3000", "")),
    "yecao": (_T("《野草》題辭", "秋夜", "影的告別", "求乞者", "我的失戀", r"復仇", r"復仇 \(其二\)", "希望", "雪", "風箏", "好的故事", "過客", "死火", "狗的駁詰", "失掉的好地獄", "墓碣文", "頹敗線的顫動", "立論", "死後", "這樣的戰士", "聰明人和傻子和奴才", "臘葉", "淡淡的血痕中", "一覺"), lambda m: m[1]),
    "zhaohua": (_T("小引", "狗·貓·鼠", "阿長與山海經", "《二十四孝圖》", "五猖會", "無常", "從百草園到三味書屋", "父親的病", "瑣記", "藤野先生", "范愛農", "後記"), lambda m: m[1]),
    "panghuang": (_T("祝福", "在酒樓上", "幸福的家庭", "肥皂", "長明燈〔１〕", "示眾", "高老夫子〔１〕", "孤獨者", "傷逝.{0,3}\\s+──涓生的手記", "弟兄", "離婚"), lambda m: re.sub("[〔【].*", "", m[1])),
    "yijing-cn": (re.compile(r"^第\s*([一二三四五六七八九十]+)\s*卦$"), lambda m: f"第{m[1]}卦"),
    "nahan": (_T("《吶喊》自序", "狂人日記", "孔乙己", "藥", "明天", "一件小事", "頭髮的故事", "風波", "故鄉", "阿Q正傳", "端午節", "白光", "兔和貓", "鴨的喜劇", "社戲", "不周山"), lambda m: m[1]),
}


def cn_num(t):
    t = t.replace("○", "〇").replace("零", "〇")
    n = int(t) if t.isdigit() else w.cn_int(t)
    return ("一百" + ("" if n == 100 else ("零" if n < 110 else "") + ("一" if 110 <= n < 120 else "") + w.zh_num(n - 100))) if 100 <= n < 200 else w.zh_num(n)


def cn_outline(bid, text):
    """[(章名, 節點, 字數)]：節點只要能給第一段內文"""
    rx, name = CN.get(bid, (HUI, None))
    # 有些版本回目黏在上一回最後一句後面
    if not name:
        text = re.sub(rf"([。！？」』])[ \u3000]*(第[{_N}]+回[ \u3000\xa0]+\S)", r"\1\n\2", text.replace("\r", ""))
    if bid == "yijing-cn":
        text = "第 一 卦\n乾\n" + text
    L = [re.sub(r"-{6,}", "", x).strip(" \u3000\t\xa0") for x in text.replace("\r", "").split("\n")]
    L = [x for x in L if x]
    out, cur = [], None
    for x in L:
        m = rx.match(x) if len(x) < 70 else None
        if m and not (name is None and re.search(r"[，。]\S{12,}", x)):
            if name:
                t = name(m)
            else:
                t = f"第{cn_num(m[1])}{m[2]}"
                rest = re.sub(r"\s+", "\u3000", m[3].strip())
                a, _, z = rest.partition("\u3000")
                if len(z) > len(a) + 4 and "\u3000" not in z:  # 內文黏在回目後面：兩句回目一樣長
                    rest = f"{a}\u3000{z[:len(a)]}"
                t += f"\u3000{rest}" if rest else ""
            if cur and cur[0] == t:  # 目錄或重印一次的標題
                continue
            cur = [t, Text(), 0]
            out.append(cur)
        elif cur is None:
            continue
        elif (not name and bid not in ("zibuyu", "soushenji") or bid == "yijing-cn") and "\u3000" not in cur[0] and not cur[1].t and len(x) < 24 and not re.search(r"[，。？！」：]", x):
            cur[0] += "\u3000" + re.sub(r"\s+", "\u3000", x)  # 回目在下一行
            cur[1].h = x
        else:
            cur[2] += len(x)
            if len(cur[1].t) < 4:
                cur[1].t.append(x)
    if sum(t.count(c) for t, *_ in out for c in w.SIMP) > 3:
        import opencc
        cc = opencc.OpenCC("s2t")
        for x in out:
            x[0] = cc.convert(x[0])
    for x in out:  # 原書檔裡沒轉乾淨的簡體字、黏在回目後面的內文
        x[0] = re.sub(r"\u3000(話|卻|話說\S*)$", "", FIX.get(x[0].partition("\u3000")[0] + bid, x[0]) if bid == "hongloumeng-cn" else x[0]).translate(LEFT)
        if bid == "hongloumeng-cn":
            x[0] = x[0].replace("里", "裡").replace("余", "餘").replace("征詭", "徵詭").replace("忏", "懺").replace("党", "黨").replace("触", "觸").replace("划", "劃").replace("洒", "灑")
    return [(t, n, k) for t, n, k in out if k]


LEFT = str.maketrans("宁儿惊云复机怀种异仆离帘听虫么气体凄庄痴", "寧兒驚雲復機懷種異僕離簾聽蟲麼氣體淒莊癡")
FIX = {"第六十二回hongloumeng-cn": "第六十二回\u3000憨湘雲醉眠芍藥裀\u3000呆香菱情解石榴裙", "第一百零二回hongloumeng-cn": "第一百零二回\u3000寧國府骨肉病災祲\u3000大觀園符水驅妖孽"}


class Text:
    def __init__(s):
        s.t, s.h = [], ""

    def first(s):
        return s.t


def flat(root, b):
    L, starts = [], []
    for c in b["chapters"]:
        starts.append(len(L))
        L += w.load(root / b["id"] / f"{c['n']}.json", {}).get("lines", [])
    return L, starts


def near(s, key, cur, aim):
    """從 cur 往後找 key，有好幾處一樣的選離預期位置最近的"""
    best, j = -1, s.find(key, cur)
    while j >= 0:
        if best >= 0 and abs(j - aim) >= abs(best - aim):
            break
        best, j = j, s.find(key, j + 1)
    return best


SECOND = []  # 第一段沒對上、往回找的章（檢查用）


def locate(L, chs, cn=False):
    """每章第一段在現有句子裡的位置；找不到的章略過"""
    buf, at = [], []
    pos = 0
    key_of, low, big = (cnorm, 5, 16) if cn else (norm, 12, 70)
    for x in L:
        at.append(pos)
        s = key_of(x["zh" if cn else "en"])
        buf.append(s)
        pos += len(s)
    s = "".join(buf)
    import bisect
    cur, out, miss = 0, [], []
    scale = pos / max(1, sum(k for _, _, k in chs))  # 一個字平均幾個字母
    want = 0
    for t, n, k in chs:
        hit = None
        aim, want = want, want + k * scale
        for q, p in enumerate(n.first()):
            key = key_of(p)[:big]
            if len(key) < low:
                key = key_of(" ".join(n.first()[q:]))[:big]
            if len(key) < (4 if cn else 8):
                continue
            j = near(s, key, cur, aim)
            if j < 0 and len(key) > big * .57:
                j = near(s, key[:big // 2], cur, aim)
            if j - aim > .15 * pos and out and not cn:  # 一下跳太遠：是後面剛好一樣的句子，認了的話中間的章會全部對不上
                continue
            if j >= 0:
                want = j + k * scale
                hit = (j, q)
                break
        if hit is None:
            miss.append((t, k))
            continue
        i = bisect.bisect_right(at, hit[0]) - 1
        while i > 0 and at[i] == at[i - 1] and not buf[i - 1]:
            i -= 1
        if hit[1] and (back := sum(len(key_of(p)) for p in n.first()[:hit[1]])):  # 是第二、三段才對上的：往回找到第一段開頭（鍾生曾從第二段開始）
            import difflib
            head, best, top = key_of(n.first()[0])[:60], i, .6
            for j in range(i, out[-1][1] if out else -1, -1):
                if at[j] < hit[0] - 1.5 * back - 60:
                    break
                like = difflib.SequenceMatcher(None, head, s[at[j]:at[j] + len(head)], autojunk=False).ratio()
                if like > top:
                    best, top = j, like
            SECOND.append((t, i, best, back))
            i = best
        cur = hit[0] + 1
        # 章名在內文裡也有一份（以前併章時留下的）：併回章名
        h = i
        while h > 0 and h > i - 4 and (not out or h - 1 > out[-1][1]) and buf[h - 1] and len(buf[h - 1]) > 1 and buf[h - 1] in key_of(t):
            h -= 1
        out.append((t, i, list(range(h, i)), k))
    return out, miss


NOTBOOK = re.compile(r"^\W*(?:\[pg \d+\]\s*)?(.{0,30}\b)?(index|glossary|press|publisher|adverti\w+|catalogue|bibliograph\w+|errata|foot-?notes?|end-?notes|notes|contents|illustrations|transcriber\w*|gutenberg|bookmarks|books by|works by|by the same author|corrigenda|addenda)\b", re.I)


CREDIT = re.compile(r"^\W*(produced by|transcribed|e-?text|this (project gutenberg )?e?text|prepared by|the project gutenberg|the cover|cover image|please see|there is an editorial|\d+ \(return\)|\[?page \d)|prepared by|proofread|gutenberg", re.I)


def rising(hits):
    """位置要一路往後：留最長的一串，前後亂跳的（書名頁、引用、重複的句子）不拿來定位"""
    import bisect
    tail, ix, back = [], [], {}
    for i, h in enumerate(hits):
        if h is None:
            continue
        j = bisect.bisect_left(tail, h)
        back[i] = ix[j - 1] if j else None
        if j == len(tail):
            tail.append(h)
            ix.append(i)
        else:
            tail[j], ix[j] = h, i
    out, i = set(), ix[-1] if ix else None
    while i is not None:
        out.add(i)
        i = back[i]
    return out


def fill(blocks, L, starts, least=250):
    """逐段比對原書：匯入時漏掉的整段內文補回來（中文留空，自動翻譯會補）
    回傳 (新的句子, 新的舊章起點, [(插在舊的第幾句前, 幾句, 章名)], 補了幾個字)"""
    import bisect
    at, pos = [], 0
    for x in L:
        at.append(pos)
        pos += len(norm(x["en"]))
    s = "".join(norm(x["en"]) for x in L)
    line = lambda p: bisect.bisect_right(at, p) - 1
    rows, skip = [], 0  # [文字, 是標題, 在 s 的位置(-1 沒有、None 太短看不出來)]
    cur = 0
    for k, t in blocks:
        h = k.startswith("h")
        if h:
            lv = int(k[1])
            if not skip or lv <= skip:
                skip = lv if NOTBOOK.match(t) and not CHAP.match(t) else 0
        if skip:
            rows.append([t, h, None, None])
            continue
        q = norm(t)
        if not h and CREDIT.search(t):
            continue
        if h or len(q) < 25:
            rows.append([t, h, None, None])
            continue
        w0 = 30
        hit = None
        for i in sorted({0, len(q) // 2, max(0, len(q) - w0)}):
            j = s.find(q[i:i + w0], cur)
            if j < 0:
                j = s.find(q[i:i + w0])
            if j >= 0:
                hit = (j - i, j - i + len(q))
                if abs(j - cur) < 60000:
                    cur = max(cur, j)
                break
        rows.append([t, h, 1 if hit else 0, hit])
        if skip:
            rows[-1][2] = None
    good = rising([r[3][0] if r[3] else None for r in rows])
    for i, x in enumerate(rows):  # 位置對不上、前後又都缺的：只是剛好有一句一樣，也算缺
        if x[2] == 1 and i not in good:
            near2 = [next((rows[j][2] for j in rng if rows[j][2] is not None), 1) for rng in (range(i - 1, max(-1, i - 8), -1), range(i + 1, min(len(rows), i + 8)))]
            if near2[0] == 0 or near2[1] == 0:
                x[2] = 0
    # 連在一起的缺段
    runs, i, n = [], 0, len(rows)
    while i < n:
        if rows[i][2] != 0:
            i += 1
            continue
        a = i
        while a and rows[a - 1][2] is None and (rows[a - 1][1] or len(rows[a - 1][0]) < 90) and i - a < 6:
            a -= 1
        e = i
        while e < n and rows[e][2] != 1:
            e += 1
        z = e
        while z > a and rows[z - 1][2] is None and rows[z - 1][1]:  # 尾巴的標題是下一章的
            z -= 1
        if not any(j in good for j in range(a)):  # 書名頁：從第一段像樣的內文開始
            k = next((j for j in range(a, z) if len(rows[j][0].split()) >= 40), z)
            while k > a and k < z and (rows[k - 1][1] or len(rows[k - 1][0]) < 90) and (rows[k - 1][1] or not rows[k - 2][1]) and k - a < 3:
                k -= 1
            while k > a and k < z and rows[k - 1][1]:
                k -= 1
            a = k
        body = [r for r in rows[a:z] if r[2] == 0]
        if not body:
            i = max(e, i + 1)
            continue
        words = sum(len(r[0].split()) for r in body)
        digits = sum(bool(re.search(r"\d+(, \d+)*[.,]?$|\d+[–-]\d+", r[0])) for r in body)
        if words >= least and words / len(body) >= 9 and digits < .4 * len(body):
            runs.append((a, z, e))
        i = max(e, i + 1)
    if not runs:
        return L, starts, [], 0
    ins, total = [], 0
    for a, z, e in runs:
        prev = next((rows[j][3] for j in range(a - 1, -1, -1) if j in good), None)
        nxt = next((rows[j][3] for j in range(e, len(rows)) if j in good), None)
        name = ""
        for t, h, *_ in rows[a:z]:
            if not h:
                break
            last = w.clean_title(t)
            name = join(name, last) if name and len(name) + len(last) < 90 and CHAP.match(name) else last
        if prev:
            p = line(min(prev[1], pos - 1) - 1) + 1
            while 0 < p < len(L) and not L[p - 1].get("para"):
                p += 1
        else:
            p = line(max(0, nxt[0])) if nxt else 0
        new = []
        keep = [r for r in rows[a:z] if r[1] or r[2] is not None or len(r[0]) < 200]
        for t, *_ in keep:
            ss = w.sentences(t)
            new += [{"en": x, "zh": "", **({"para": True} if q == len(ss) - 1 else {})} for q, x in enumerate(ss)]
        total += sum(len(x["en"].split()) for x in new)
        ins.append((p, new, unnote(name)))
    ins.sort(key=lambda x: x[0])
    raw = sum(len(r[0].split()) for r in rows if r[2] is not None or r[1])
    if total > 1.25 * max(0, raw - sum(len(x["en"].split()) for x in L)) + 2500:  # 版本不同（每段都對不上），不是漏掉
        return L, starts, [], 0
    out, last, sh = [], 0, []
    for p, new, name in ins:
        out += L[last:p] + new
        last = p
        sh.append((p, len(new), name))
    out += L[last:]
    ns = [x + sum(c for p, c, _ in sh if p <= x) for x in starts]
    return out, ns, sh, total


def source(raw, bid):
    """原書的標題和段落"""
    t = gzip.decompress((raw / f"{bid}.html.gz").read_bytes()).decode("utf-8", "replace")
    if bid == "ulysses":  # 章名只寫 [ 1 ]，會被當成頁碼拿掉；報社那章的小標題不是章
        t = re.sub(r"\[ (\d+) \]\s*</h3>", r"Episode \1</h3>", t)
        t = re.sub(r"<h2[^>]*>(?:<a[^>]*></a>)?\s*— I+ —\s*</h2>", "", t)
        t = re.sub(r"<(/?)h4", r"<\1p", t)
    return marks(w.html_blocks(t))


MARK = re.compile(r"^\W*(chapter|chap\.?|letter|canto|book|part) ([ivxlc]+|\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b\.?(\W+[^.]{0,70}[.!?]?)?$", re.I)


def marks(bl):
    """有的書「CHAPTER I」只是一般段落，不是標題（查泰萊夫人、乞丐王子）：當成標題"""
    # 插圖說明黏在章名前面（傲慢與偏見：He rode a black horse. CHAPTER III.）：只留章名
    cap = [(i, m) for i, (k, t) in enumerate(bl) if k[0] == "h" and (m := re.match(r"^.{8,}[.!?”\"’\]]\s*(CHAPTER [IVXLC]+\.?)$", t))]
    if len(cap) >= 5:
        for i, m in cap:
            bl[i] = (bl[i][0], m[1])
    if sum(k[0] == "h" and bool(CHAP.match(t)) for k, t in bl) >= 4:
        return bl
    at = [i for i, (k, t) in enumerate(bl) if k == "p" and len(t) < 95 and MARK.match(t) and not re.search(r"[.…]{4}|\s\d+$", t.strip()) and i + 1 < len(bl)]
    if len(at) < 4:
        return bl
    lv = max((int(k[1]) for k, _ in bl if k[0] == "h"), default=1) + 1
    for i in at:
        bl[i] = (f"h{min(9, lv)}", bl[i][1])
    return bl


# 書名頁的字樣，不是章名
COVER = re.compile(r"^\W*(by\b.{3,}|(translated|edited|illustrated) .*|in (two|three|four) volumes.*|(london|new york|boston)\s*[:—].*|.*\b(ph\.? ?d|ll\.? ?d)\b.*|front matter)$", re.I)


def rename(new, b):
    """整本只有書名、作者名當章名的：改成 Part 1、Part 2…；只有一章的用書名"""
    for c in new:
        if b["id"] == "pride-prejudice":  # 插圖說明黏在章名前面
            if m := re.search(r"CHAPTER ([IVXL]+)\.?$", c["t"], re.I):
                k = w.roman(m[1].lower())
                c.update(t=f"Chapter {k}", zh=f"第{w.zh_num(k)}章", fix=1)
        elif b["id"] == "ulysses" and (m := re.match(r"Episode (\d+)", c["t"])):
            c.update(zh=f"第{w.zh_num(int(m[1]))}章", fix=1)
        elif x := RENAME.get(b["id"], {}).get(c["t"]):
            c.update(t=x[0], zh=x[1], fix=1)
    if b["id"] == "pride-prejudice" and new[0]["t"] == new[1]["t"]:  # 前面四千字是別人寫的序
        new[0].update(t="Preface", zh="序")
        new[1].pop("part", None)
    own = {norm(b["title"]), norm(b["title"].split(":")[0]), "the" + norm(b["title"])}
    base = [c["t"] for c in new]
    if len(new) == 1:
        new[0].update(t=b["title"], zh=b["zh"])
        return new
    top = max(set(base), key=base.count)
    for a, c in zip(new, new[1:]):  # 連著好幾章同名、沒標第幾份的：標上
        if a["t"] == c["t"] and c.get("part", 1) == 1 and "n" not in c:
            a.setdefault("part", 1)
            c["part"] = a["part"] + 1
            c["zh"] = c.get("zh") or a.get("zh")
    if COVER.match(new[0]["t"]) and base.count(new[0]["t"]) == 1:
        new[0].update(t="Front Matter", zh=None)
    k = 0
    for c in new:
        if c.get("n", 1) == 1 and (c["t"] == top and base.count(top) > max(3, .85 * len(new)) or base.count(c["t"]) > 1 and c.get("part") and (norm(c["t"]) in own or COVER.match(c["t"]))):
            k += 1
            c.update(t=f"Part {k}", zh=f"第 {k} 部分")
            c.pop("part", None)
    return new


def no_toc(blocks):
    """拿掉書前面的目錄：CONTENTS 之後，到第一段像樣的內文（往回留它的標題）為止"""
    for i, (tag, t) in enumerate(blocks[:300]):
        if re.match(r"^(table of |the )?contents[.:]?$", t.strip(), re.I):
            for j in range(i + 1, min(len(blocks), i + 700)):
                x = blocks[j][1]
                if blocks[j][0] == "p" and len(x.split()) >= 45 and x.count("—") < 3 and not re.search(r"\d+\s*$", x):
                    k = next((m for m in range(j - 1, max(i, j - 12), -1) if blocks[m][0] != "p"), j)
                    while k > i + 1 and blocks[k - 1][0] != "p":
                        k -= 1
                    heads = [re.sub(r"\W", "", blocks[m][1].lower()) for m in range(k, j)]
                    while len(heads) > 1 and heads[0] in heads[1:]:
                        k, heads = k + 1, heads[1:]
                    return blocks[:i] + blocks[k:]
            break
    return blocks


# 書前後的製作說明、書單、勘誤，不是漏掉的內文
NOFILL = {"red-laugh", "iroquois-rites", "heretics", "madame-chrysantheme", "public-opinion", "ptahhotep", "rumford-essays", "story-heavens", "lyell-geology", "volsungs", "zarathustra", "twelve-years-slave", "kashf-mahjub", "aphrodisiacs", "china-myths", "spoon-river", "english-lit-long", "innocents-abroad", "gilded-age"}


def plan(root, raw, b, lines=None):
    f = raw / f"{b['id']}.txt.gz"
    if f.exists():
        t = w.strip_gutenberg(gzip.decompress(f.read_bytes()).decode("utf-8", "replace"))
        chs = cn_outline(b["id"], t)
        L, starts = flat(root, b)
        got, miss = locate(L, chs, True)
        return chs, got, miss, L, starts
    blocks = source(raw, b["id"])
    r = tree(blocks)
    total = max(1, r.words)
    chs = [c for c in names(leaves(r, total)) if c[2] and not JUNK.match(c[0].split(" — ")[-1])]
    chs = unjunk(b["id"], chs)
    L, starts, ins = lines or (*flat(root, b), [])
    got, miss = locate(L, chs)
    return chs, got, miss, L, starts


GROUP = 1200


def cut(got, L, starts, chaps, whole=False):
    """定出新的章：太短的短篇湊成一組、零星的短段併進隔壁、超長又沒有分的切成（一）（二）
    回傳 [{title, zh, at, end, words}]，at/end 是句子編號"""
    wc = [len(x["en"].split()) or len(x.get("zh") or "") * 2 // 3 for x in L]
    old = dict(zip(starts, chaps))
    if not got:
        return []
    out = []
    if got[0][1] - len(got[0][2]) > 0:  # 原書標題之前的內容（序、題辭）留著
        c = chaps[0]
        out.append({"t": c["title"] if not JUNK.match(c["title"]) and not NUM.match(c["title"]) else "卷首" if not c.get("words") else "Front Matter", "at": 0, "drop": []})
    for t, i, drop, _ in got:
        a = drop[0] if drop else i
        if out and out[-1]["at"] == a:
            out.pop()
        out.append({"t": t, "at": a, "drop": drop})
    for k, c in enumerate(out):
        c["end"] = out[k + 1]["at"] if k + 1 < len(out) else len(L)
        c["words"] = sum(wc[c["at"]:c["end"]])
    med = statistics.median(c["words"] for c in out)
    small = 200 if med > 1000 else 30  # 整本都短的（寓言、詩）：一篇一章照原書，只有幾句話的才併
    tiny = med < 90 or med < 400 and sum(bool(NUM.match(c["t"])) for c in out) > .7 * len(out)
    res = []
    for k, c in enumerate(out):
        p = res[-1] if res else None
        if whole:
            pass
        elif tiny:  # 整本都是幾句話的（格言、短詩），或都很短又只有編號：湊成一組
            if p and p["words"] < GROUP and p["words"] + c["words"] < 3 * GROUP and c["words"] < GROUP:
                p.update(end=c["end"], words=p["words"] + c["words"], n=p.get("n", 1) + 1, last=c["t"])
                p["heads"] = p.get("heads", []) + [(c["at"], c["t"], c["drop"])]
                continue
        elif c["words"] < small and p and p["words"] < LIMIT:  # 零星幾句話：併進前一章，章名留在內文
            p.update(end=c["end"], words=p["words"] + c["words"])
            p["heads"] = p.get("heads", []) + [(c["at"], c["t"], c["drop"])]
            continue
        elif p and len(res) == 1 and p["words"] < max(small, 60):  # 開頭的題辭：併進第一章
            c.update(at=p["at"], words=p["words"] + c["words"], drop=[], heads=[(c["at"], c["t"], c["drop"])] + p.get("heads", []))
            res.pop()
        res.append(c)
    fin = []
    for c in res:
        if c["words"] <= HUGE:
            fin.append(c)
            continue
        size, a, n, parts = c["words"] / max(2, round(c["words"] / 7000)), c["at"], 0, []
        for i in range(c["at"], c["end"]):
            n += wc[i]
            if n >= size and (L[i].get("para") or n > size * 1.5) and c["end"] - i > 8 and sum(wc[i + 1:c["end"]]) > size * .4:
                parts.append((a, i + 1, n))
                a, n = i + 1, 0
        parts.append((a, c["end"], n))
        for k, (a, e, n) in enumerate(parts, 1):
            fin.append({**c, "at": a, "end": e, "words": n, "part": k, "drop": c["drop"] if k == 1 else [], "heads": [h for h in c.get("heads", []) if a <= h[0] < e]})
    pre = [c["title"].partition(" — ")[0] for c in chaps if " — " in c["title"]]
    pre = max(set(pre), key=pre.count) if pre else ""
    pre = pre if sum(c["title"].startswith(pre + " — ") for c in chaps) > .6 * len(chaps) and not CHAP.match(pre) and not NUM.match(pre) else None
    for c in fin:
        o = old.get(c["at"]) or old.get(c["at"] + len(c["drop"]))
        dup = [x["title"] for x in chaps].count(o["title"]) > 1 if o else 0
        if o and not dup and not re.search(r"\(Part \d+\)$", o["title"]) and "part" not in c and (norm(o["title"]) == norm(c["t"]) or not NUM.match(o["title"]) and norm(c["t"]) in norm(o["title"])):
            if not (pre and o["title"].startswith(pre + " — ")):  # 書名掛在每章前面的舊章名不用
                c["t"], c["zh"] = o["title"], o.get("zh_title")
    return fin


def title(c):
    t = c["t"]
    if c.get("n", 1) > 1:
        t = f"{t} … {c['last']}"
    return f"{t} (Part {c['part']})" if c.get("part", 1) > 1 else t


BASE = lambda t: re.sub(r"\s*\(Part \d+\)$", "", t)


def why(chaps):
    """現在的分章哪裡不對"""
    ts = [c["title"] for c in chaps]
    r = []
    if any(BASE(t) != t for t in ts):
        r.append("切成好幾份")
    if len(ts) > 1 and sum(bool(re.match(r"^(Part|Section) \d+$", t)) for t in ts) > .6 * len(ts):
        r.append("只有編號")
    if len(set(ts)) < len(ts):
        r.append("章名重複")
    if len(ts) > 1 and min(c.get("words") or c["lines"] * 12 for c in chaps) < 150:
        r.append("太短")
    return r


def bad(chaps, new, miss, b):
    """照原書分出來的能不能用：對不齊、丟了好章名、章名重複的都不用"""
    if len(new) < 2 or b["id"] == "egyptian-tales":  # 埃及故事：原書只有「導言」一個標題
        return "原書沒有標題"
    if b["id"] == "ulysses":  # 舊章名是報社那章的小標題，丟掉是對的
        return ""
    own = {norm(b["title"]), norm(b["title"].split(":")[0]), "the" + norm(b["title"])}
    total = sum(c["words"] for c in new)
    if len(new) < .7 * len({BASE(c["title"]) for c in chaps}):
        return "章反而變少"
    if sum(k for _, k in miss) > .03 * total:
        return "對不上"
    if sum(c["words"] for c in new if c.get("part")) > .5 * total:
        return "原書沒再分章"
    if new[0]["t"] == "Front Matter" and new[0]["words"] > .1 * total:
        return "開頭有一大段對不上"
    heads = [c["t"] for c in new if c.get("part", 1) == 1]
    if len(heads) - len(set(heads)) > .03 * len(heads):
        return "章名重複"
    named = lambda ts: [t for t in ts if not NUM.match(t) and not re.match(r"^(Part|Section) \d+$|Front Matter", t)]
    old = named({BASE(c["title"]) for c in chaps if not COVER.match(BASE(c["title"])) and norm(BASE(c["title"])) not in own})
    pool = [norm(x) for c in new for x in [c["t"], c.get("last", "")] + [h[1] for h in c.get("heads", [])] if x]
    lost = [t for t in old if not any(norm(t) in q or (len(q) > 5 and q in norm(t)) for q in pool)]
    if len(lost) > .1 * max(5, len(old)):
        return f"會弄丟章名：{lost[0][:30]}"
    if len(named(heads)) < .9 * len(old):
        return "章名變少"
    return ""


def glue(L, starts, chaps, bid="", ins=()):
    """原書對不上的：只把切開的「(Part 2)」併回同一章、太短的併進隔壁"""
    got, zh = [], {}
    for c, a in zip(chaps, starts):
        t = unnote(BASE(c["title"]))
        if got and got[-1][0] == t and BASE(c["title"]) != c["title"]:
            continue
        if not (keep := unjunk(bid, [(t, 0, 0)])) and got:
            continue
        t = unnote(keep[0][0]) if keep else "Front Matter"
        got.append((t, a, [], 0))
        zh[a] = re.sub(r"\s*[（(]\s*第?\s*[\d一二三四五六七八九十]+\s*(部分|部|節)?\s*[）)]$", "", c.get("zh_title") or "")
        zh[a] = re.sub(r"\s*([\[<]\d+\*?[\]>]|(?<=[\u4e00-\u9fff])[（(]\d{1,3}[）)]|(?<=[\u4e00-\u9fff。．.])\.?\d{1,2})$", "", zh[a])
    gap = 0
    for p, n, name in ins:  # 補回來的內文自己成一章
        a = p + gap
        gap += n
        if name and not any(x[1] == a for x in got):
            got.append((name, a, [], 0))
    got.sort(key=lambda x: x[1])
    new = cut(got, L, starts, tidy(bid, chaps))
    for c in new:
        c["zh"] = zh.get(c["at"]) or None
    return new


_U = {"chapter": "章", "chap": "章", "book": "卷", "part": "部", "canto": "章", "section": "節", "sect": "節", "act": "幕", "scene": "場", "letter": "封信", "stave": "節", "volume": "冊", "vol": "冊", "lecture": "講", "sura": "章", "elegy": "首", "ode": "首", "sonnet": "首", "psalm": "篇", "hymn": "首", "epistle": "封信", "episode": "部", "tale": "則", "story": "篇", "myth": "則", "fable": "則", "adventure": "歌"}
_W = {x: i for i, x in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(), 1)}
_O = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth".split()
_W |= {x: i for i, x in enumerate(_O, 1)}
for _i, _x in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2):
    _W |= {_x: _i * 10, _x[:-1] + "ieth": _i * 10}
    _W |= {f"{_x}-{y}": _i * 10 + j for ws in ("one two three four five six seven eight nine".split(), _O[:9]) for j, y in enumerate(ws, 1)}


def zh_num_name(x, lead=True):
    """BOOK I、THE FIRST PART、XIV 這種只有編號的一小段 → 第一卷；不是就回 None"""
    x = re.sub(r"\s*\(continued\)$", "", x.strip(" .:;,_[]*()—-").lower())
    m2 = re.fullmatch(r"(?:the )?([a-z-]+) (book|part|canto|letter|act|lecture|chapter|adventure)", x)
    m3 = re.fullmatch(r"(?:the |day the )?([a-z]+)( story| day)?", x)
    m = re.fullmatch(r"(?:([a-z]+)[^a-z0-9]+)?(?:the )?([ivxlc]+|\d+|[a-z-]+)", x)
    if m2 and m2[1] in _W:
        u, v = m2[2], m2[1]
    elif m3 and m3[1] in _W and (m3[2] or x.startswith("day")):
        return f"第{w.zh_num(_W[m3[1]])}{'個故事' if m3[2] == ' story' else '天'}"
    elif m:
        u, v = m[1], m[2]
    else:
        return None
    k = int(v) if v.isdigit() else _W.get(v) or w.roman(v)
    if not k or k > 400 or (u and u not in _U):
        return None
    z = cn_num(str(k)) if k < 200 else str(k)
    return f"第{z}{_U[u]}" if u else f"第{z}章" if lead else z


HEAD = re.compile(r"^(the [a-z-]+ chapter(?= [A-Z“])|(?:chapter|chap|book|part|canto|section|letter|lecture|act|scene|volume|vol|stave|sura|episode)\.?\s*(?:the )?(?:[ivxlc]+|\d+|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)-[a-z]+|[a-z]+)|[ivxlc]+(?=[.:)])|\d+(?=[.:)]))(?:\s*[.:;,)\]]*\s*[—–-]+\s*|\s*[.:;,)\]—–~-]*\s+)(\S.*)$", re.I)
ROMAN = re.compile(r"^([IVXLC]{2,}|[VXLC]) ([A-Z][A-Z’'].*)$")  # 「II PASTORAL SONG」
RAB = re.compile(r"^Chapter (\d+)\.([IVXLC]+)\.?[—–-]*\s*(.*)$")  # 「Chapter 1.IV.—-…」：第幾卷第幾章
_F = Path(__file__).parent / "title_zh.json"
_J = json.loads(_F.read_text("utf-8")) if _F.exists() else {}
TM, SKIP = _J.get("zh", {}), {k: set(v) for k, v in _J.get("skip", {}).items()}  # 直接翻好的章名（使用者 2026-12-29）
RENAME = _J.get("name", {})  # 個別的章：{書: {原章名: [新章名, 中文]}}


def pieces_zh(t, tm):
    """章名拆成一段一段翻：[(原文, 中文或 None)]"""
    out = []
    xs = [x for x in re.split(r"\s+—\s+", BASE(t)) if x.strip()]
    for x in xs:
        if z := TM.get(norm(x)):
            out.append((x, z))
            continue
        if m := re.match(r"^Scene (\d+)\.([IVXLC]+)\.?$", x):
            out.append((x, f"第{w.zh_num(int(m[1]))}幕第{w.zh_num(w.roman(m[2].lower()))}場"))
            continue
        if m := RAB.match(x):
            out.append((f"{m[1]}.{m[2]}", f"第{w.zh_num(int(m[1]))}卷第{w.zh_num(w.roman(m[2].lower()))}章"))
            x = m[3]
        if z := zh_num_name(x, len(xs) == 1):
            out.append((x, z))
            continue
        m = HEAD.match(x) or ((q := ROMAN.match(x)) and w.roman(q[1].lower()) and q)
        if m and (z := zh_num_name(m[1], False)):
            out.append((m[1], z if z.startswith("第") else z + "、"))
            x = m[2]
        out.append((x, TM.get(norm(x)) or tm.get(norm(x))))
    return out


def unjunk(bid, chs):
    """翻章名時看出來不是章名的標題（署名、日期、版本字樣）：拿掉，內文併回前一章"""
    sk = SKIP.get(bid)
    if not sk:
        return chs
    out = []
    for t, n, k in chs:
        xs = []
        if " — " in t:  # 「＋」開頭的：只在跟別的名字連在一起時才拿掉
            t = " — ".join([x for x in t.split(" — ") if "+" + norm(x) not in sk]) or t
        for x in re.split(r"\s+—\s+", t):
            m = HEAD.match(x)
            if norm(x) not in sk:
                xs.append(m[1] if m and norm(m[2]) in sk else x)
        if xs:
            out.append((" — ".join(xs), n, k))
        elif out:
            out[-1] = (*out[-1][:2], out[-1][2] + k)
    return out


def tidy(bid, chaps):
    """舊章名也拿掉註腳號和雜訊；名字變了的，中文重新給"""
    out = []
    for c in chaps:
        a = BASE(c["title"])
        k = unjunk(bid, [(unnote(a), 0, 0)])
        t = unnote(k[0][0]) if k else "Front Matter"
        out.append(c if t == a else {**c, "title": t + c["title"][len(a):], "zh_title": ""})
    return out


def zh_name(t, tm={}):
    ps = pieces_zh(t, tm)
    if not ps or any(z is None for _, z in ps):
        return None
    return "\u3000".join(z for _, z in ps).replace("、\u3000", "、")


def zh_title(c, tm):
    if c.get("n", 1) > 1:
        a, b = zh_name(c["t"], tm), zh_name(c["last"], tm)
        return f"{a} … {b}" if a and b else ""
    old = re.sub(r"\s*[（(]\s*第?\s*[\d一二三四五六七八九十]+\s*(部分|部|節)?\s*[）)]$", "", c.get("zh") or "")
    return (old if c.get("fix") else "") or zh_name(c["t"]) or old or zh_name(c["t"], tm) or ""  # 直接翻好的優先，再用舊的機翻


def memory(chaps, L):
    """這本書現成的章名翻譯：舊章名、內文裡自成一段的標題行"""
    tm = {}
    for x in L:
        if x.get("para") and x.get("zh") and len(x["en"]) < 90 and re.search(r"[\u4e00-\u9fff]", x["zh"]) and (x["en"].isupper() or not re.search(r"[.!?,;:]$", x["en"])):
            tm.setdefault(norm(x["en"]), x["zh"].strip(" 。"))
    for c in chaps:
        z = c.get("zh_title") or ""
        if z and BASE(c["title"]) == c["title"]:
            tm[norm(c["title"])] = z
            m = HEAD.match(c["title"]) or re.match(r"^(.*?) — (.*)$", c["title"])
            if m and "\u3000" in z:
                tm.setdefault(norm(m[2]), z.split("\u3000", 1)[1])
    return {k: v for k, v in tm.items() if k and re.search(r"[\u4e00-\u9fff]", v) and not re.search(r"CH ?A|^\W*[A-Za-z]", v)}


def write(root, b, new, L, tm, st, ins=()):
    """照新的分法重寫這本書；回傳搬家對照（舊章起點、新章起點、拿掉的行）"""
    d, old = root / b["id"], b["chapters"]
    files = [w.load(d / f"{c['n']}.json", {}) for c in old]
    n, o = 0, []
    for f in files:
        o.append(n)
        n += len(f["lines"])
    of = lambda i: max((k for k, a in enumerate(st) if a <= i), default=0)
    dele, ns, out, bodies = [], [], [], []
    for k, c in enumerate(new, 1):
        drop = set(c["drop"])
        dele += sorted(drop)
        ns.append(c["at"] - sum(x < c["at"] for x in dele))
        lines = [L[i] for i in range(c["at"], c["end"]) if i not in drop]
        if lines and lines[-1].pop("next", None):  # 原文本來標在下一行（被併進章名了）：改標在這一行
            lines[-1]["o"] = 1
        src = [files[j] for j in range(of(c["at"]), of(c["end"] - 1) + 1)]
        zh = zh_title(c, tm)
        if c.get("part", 1) > 1 and zh:
            zh += f"（{w.zh_num(c['part'])}）"
        cn = all(f.get("orig") for f in src)
        t = title(c)
        if cn:
            t, zh = f"Chapter {k}", re.sub(r" \(Part (\d+)\)$", r"（\1）", t) if c.get("part", 1) > 1 else t
        body = {"title": t, "zh_title": zh, "lines": lines}
        for key in w.LOCAL_EXTRA:
            v = [x for f in src for x in f.get(key) or []]
            if v:
                body[key] = v
        if cn:
            body["orig"] = True
        if src and all(f.get("qc") for f in src):
            body["qc"] = 1
        done = 1.0 if cn else round(sum(1 for x in lines if x.get("zh")) / max(1, len(lines)), 2)
        meta = {"n": k, "title": t, "zh_title": zh, "words": sum(len(x["en"].split()) for x in lines), "lines": len(lines), "done": done}
        meta |= {key: body[key] for key in ("orig", "qc") if key in body}
        out.append(meta)
        bodies.append(body)
    assert sum(len(x["lines"]) for x in bodies) + len(dele) == len(L), b["id"]
    for f in w.chapter_files(d):
        f.unlink()
    for m, body in zip(out, bodies):
        w.save(d / f"{m['n']}.json", body)
    b["chapters"] = out
    b["cut"] = b.get("cut", 0) + 1
    w.pack(root, [b])
    return {"v": b["cut"], "o": o, "n": ns, **({"d": dele} if dele else {}), **({"i": [[p, c] for p, c, _ in ins]} if ins else {})}


# 18+ 的書漏掉的內容不自動補（可能是刻意不收的），看過沒問題的才列在這裡
ADULT_OK = {"the-sheik", "his-hour", "esther-waters"}
# 不動：紅樓夢（整本語音照章號對應）、自譯的書（一回一回寫的）
KEEP = {"red-chamber", "red-chamber-2", "tao-te-ching-new", "white-snake", "journey-west", "water-margin", "daxue-zhongyong"}


def merge(root, parts):
    """幾份同時跑完（各寫一個結果檔）後，合進目錄和搬家對照"""
    idx, moved, cuts = w.load(root / "index.json", {}), w.load(root / "moved.json", {}), {}
    f = Path(__file__).parent / "cn_cut.json"
    cuts = json.loads(f.read_text("utf-8")) if f.exists() else {}
    new = {}
    for p in parts:
        d = json.loads(Path(p).read_text("utf-8"))
        moved |= d["moved"]
        cuts |= {b: x for b, x in d["cn"].items() if b in d["books"]}  # 沒動到的書那份是舊的
        new |= d["books"]
    idx["books"] = [new.get(b["id"], b) for b in idx["books"]]
    (root / "moved.json").write_text(json.dumps(moved, separators=(",", ":")), "utf-8")
    (root / "index.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), "utf-8")
    f.write_text(json.dumps(cuts, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"合好了：{len(new)} 本")


if __name__ == "__main__" and "--merge" in sys.argv:
    merge(Path(sys.argv[1]) / "books", sys.argv[sys.argv.index("--merge") + 1:])
    sys.exit()

if __name__ == "__main__":
    root, raw = Path(sys.argv[1]) / "books", Path(sys.argv[2])
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    from collections import Counter
    st, full, moved = Counter(), "--full" in sys.argv, {}
    idx = w.load(root / "index.json", {})
    cuts = Path(__file__).parent / "cn_cut.json"
    cn_cut = json.loads(cuts.read_text("utf-8")) if cuts.exists() else {}
    for b in idx["books"]:
        if (only and b["id"] not in only) or b["id"] in KEEP or b.get("cut"):
            continue
        cn = b["id"] in w.CN_ORIG
        r, no, new, miss, ins = why(b["chapters"]), "沒有原書", [], [], []
        if any((raw / f"{b['id']}.{x}.gz").exists() for x in ("html", "txt")):
            more = None
            if not cn and b["id"] not in NOFILL and ("18+" not in b.get("zh", "") or b["id"] in ADULT_OK):
                L, starts = flat(root, b)
                L, starts, ins, n = fill(no_toc(source(raw, b["id"])), L, starts)
                more = (L, starts, ins)
                if ins:
                    r.append(f"漏了 {n} 字")
                    st["補回字數"] += n
                    st["補內容的書"] += 1
            chs, got, miss, L, starts = plan(root, raw, b, more)
            new = cut(got, L, starts, tidy(b["id"], b["chapters"]), b["id"] == "yijing-cn")
            no = ("" if len(new) > 1 else "原書沒有標題") if cn else bad(tidy(b["id"], b["chapters"]), new, miss, b)
            if len(new) >= len(b["chapters"]) * 1.15 + 1:
                r.append("原書分得更細")
            if sum(bool(NUM.match(c["title"])) for c in b["chapters"]) > .6 * len(b["chapters"]) and sum(bool(NUM.match(title(c))) for c in new) < .4 * len(new):
                r.append("少了章名")
        if not r:
            st["原本就對"] += 1
            continue
        if no and cn:
            st["中文書不動"] += 1
            continue
        if no:
            if not ins:
                L, starts = flat(root, b)
            new = glue(L, starts, b["chapters"], b["id"], ins)
            if not ins and [(c["at"], title(c)) for c in new] == [(a, c["title"]) for a, c in zip(starts, b["chapters"])]:
                st["沒得改"] += 1
                print(f"{b['id']:20}－ {no}（{'、'.join(r)}）")
                continue
        if not cn:
            new = rename(new, b)
        st["只併回" if no else "照原書"] += 1
        tm = memory(b["chapters"], L)
        print(f"{b['id']:20}{'△' + no if no else '○'} {len(b['chapters'])}→{len(new)}（{'、'.join(r)}）最短 {min(c['words'] for c in new)} 最長 {max(c['words'] for c in new)} 缺{len(miss)}|", " ; ".join(title(c)[:36] + ("" if cn or zh_title(c, tm) else "*") for c in (new if full else new[1:6])))
        if not cn:
            for c in new:
                for t in ([c["t"], c["last"]] if c.get("n", 1) > 1 else [c["t"]]):
                    if not c.get("zh"):
                        for x, z in pieces_zh(t, tm):
                            if z is None:
                                print(f"＃{b['id']}\t{x}")
        if "--write" in sys.argv:
            if cn:
                cn_cut[b["id"]] = {"lines": len(L), "at": [[re.sub(r" \(Part (\d+)\)$", r"（\1）", title(c)), c["at"], c["drop"]] for c in new]}
            moved[b["id"]] = write(root, b, new, L, tm, starts, ins)
    print(dict(st))
    if "--write" in sys.argv:
        out = {"moved": moved, "cn": cn_cut, "books": {b["id"]: b for b in idx["books"] if b["id"] in moved}}
        Path(sys.argv[sys.argv.index("--write") + 1]).write_text(json.dumps(out, ensure_ascii=False), "utf-8")
