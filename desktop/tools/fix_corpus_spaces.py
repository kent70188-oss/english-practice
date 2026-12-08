"""考卷 PDF 讀出來的文字有時字跟字黏在一起（例如 Whatcanwelearn、thepeopleinthecomics）。
用內建字典＋7000 單字表把黏在一起的字拆開（越常用的字越優先），只處理字典裡查不到的長字。
用法：python tools/fix_corpus_spaces.py <data 資料夾> <v7000.json>"""
import json
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.offline_dict import db_path  # noqa: E402

data = Path(sys.argv[1])
v7 = json.loads(Path(sys.argv[2]).read_text("utf-8"))
cost = {}
c = sqlite3.connect(db_path())
for (w,) in c.execute("SELECT word FROM words WHERE word NOT LIKE '% %'"):
    if re.fullmatch(r"[a-z]+", w) and len(w) > 1:
        cost[w] = 6.0
for (f,) in c.execute("SELECT form FROM forms"):
    if re.fullmatch(r"[a-z]+", f) and len(f) > 1:
        cost.setdefault(f, 5.0)
for x in v7:
    for v in re.sub(r"\(.*?\)", "", x["w"]).split("/"):
        v = v.strip().lower()
        if re.fullmatch(r"[a-z]+", v):
            cost[v] = min(cost.get(v, 9), [0, 1, 1.3, 1.8, 2.3, 2.8, 3.3][x["l"]])
            for suf in ("s", "es", "ed", "d", "ing", "er", "est", "ly"):
                cost.setdefault(v + suf, cost[v] + 0.6)
for w in ("a", "i"):
    cost[w] = 1.0
for w in "the of to and in is it you that he was for on are as with his they at be this have from or one had by but not what all were we when your can said there use an each which she do how their if will up other about out many then them these so some her would make like him into time has look two more write go see number no way could people my than first been call who its now find long down day did get come made may part".split():
    cost[w] = 0.5
for w in ("it'll won't you're i'm don't can't isn't he's she's it's that's there's i've we're they're i'll you'll we'll "
          "didn't doesn't aren't wasn't weren't haven't hasn't couldn't wouldn't shouldn't let's what's who's i'd you'd he'll she'll they'll "
          "you've we've they've where's here's how's mom's dad's").split():
    cost[w] = 0.8
known = lambda w: w.replace("’", "'") in cost  # noqa: E731


def split(tok):
    low = tok.lower().replace("’", "'")
    n = len(low)
    best = [(0.0, [])] + [(1e9, None)] * n
    for i in range(1, n + 1):
        for j in range(max(0, i - 20), i):
            piece = low[j:i]
            pc = cost.get(piece)
            if pc is None or best[j][1] is None:
                continue
            c_ = best[j][0] + pc + 1.0
            if c_ < best[i][0]:
                best[i] = (c_, best[j][1] + [(j, i)])
    return best[n][1]


def fix_word(w):
    if known(w.lower()) or re.search(r"[A-Z]{2,}", w):
        return w  # 查得到的字、或有連續大寫（縮寫）就不動
    if re.search(r"[a-z][A-Z]", w):  # 例如 asPicasso、StephenCurry：在大寫前面斷開
        return " ".join(fix_word(x) for x in re.split(r"(?<=[a-z])(?=[A-Z])", w))
    parts = split(w)
    if not parts or len(parts) < 2:
        return w
    costs = [cost[w.lower().replace("’", "'")[a:b]] for a, b in parts]
    if (w[0].isupper() and len(w) < 14) or len(w) < 7:
        # 大寫開頭（可能是人名、地名）或比較短的字：要拆成 3 個以上常用字才拆（Yellowstone、Oddsson 不會被拆）
        if len(parts) < 3 or max(costs) > 3.4 or sum(costs) / len(costs) > 2.4:
            return w
    return " ".join(w[a:b] for a, b in parts)


# 反過來的情況：一個字被拆開（fruit i ness、mill i liters、harmonic ally）
JOIN = {"harmonic ally": "harmonically", "i Phones": "iPhones", "i Phone": "iPhone", "He i an": "Heian"}


def join_split(t):
    for a, b in JOIN.items():
        t = re.sub(r"\b" + re.escape(a) + r"\b", b, t)
    # 小寫的 i 單獨夾在兩個字中間，接起來是查得到的字 → 接回去
    return re.sub(r"\b([a-z]{2,}) i ([a-z]{2,})\b", lambda m: m.group(1) + "i" + m.group(2) if known(m.group(1) + "i" + m.group(2)) else m.group(0), t)


def fix_text(t):
    return join_split(re.sub(r"[A-Za-z][A-Za-z’']{4,}", lambda m: fix_word(m.group(0)), t))


p = data / "corpus.json"
corpus = json.loads(p.read_text("utf-8"))
changed = 0
examples = []
for pid, cc in corpus.items():
    for q, t in list((cc.get("questions") or {}).items()):
        nt = fix_text(t)
        if nt != t:
            changed += 1
            if len(examples) < 12:
                examples.append((pid, q, t[:80], nt[:90]))
            cc["questions"][q] = nt
    for g in cc.get("passages") or []:
        nt = fix_text(g.get("text", ""))
        if nt != g.get("text"):
            changed += 1
            g["text"] = nt
p.write_text(json.dumps(corpus, ensure_ascii=False, separators=(",", ":")), "utf-8")
print("修正了", changed, "段")
for e in examples:
    print(" ", e[0], e[1], "\n    ", e[2], "\n  → ", e[3])
