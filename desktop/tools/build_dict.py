"""產生內建的離線英漢字典 data/dict.sqlite

資料來源：
  ECDICT（https://github.com/skywind3000/ECDICT，MIT 授權）：單字、音標、中文、英文解釋、詞形變化、程度標籤
  OpenCC（https://github.com/BYVoid/OpenCC，Apache-2.0）：簡體轉台灣繁體用字

用法：python tools/build_dict.py <ECDICT 資料夾> <OpenCC 資料夾> <輸出 sqlite>
"""
import csv
import json
import re
import sqlite3
import sys
from pathlib import Path


# ---------- 簡體 → 台灣繁體（OpenCC s2twp 流程：詞組→單字→台灣用詞→台灣異體字） ----------
def load_table(path):
    d = {}
    for line in Path(path).read_text("utf-8").splitlines():
        if not line or line.startswith("#") or "\t" not in line:
            continue
        k, v = line.split("\t", 1)
        d[k] = v.split(" ")[0]
    return d


class Converter:
    def __init__(self, opencc_dir):
        base = Path(opencc_dir) / "data" / "dictionary"
        self.st = [load_table(base / "STPhrases.txt"), load_table(base / "STCharacters.txt")]
        self.tw = [load_table(base / "TWPhrases.txt")]
        self.var = load_table(base / "TWVariants.txt")

    @staticmethod
    def max_match(text, tables):
        maxlen = max(max((len(k) for k in t), default=1) for t in tables)
        maxlen = min(maxlen, 12)
        out, i = [], 0
        while i < len(text):
            for L in range(min(maxlen, len(text) - i), 0, -1):
                seg = text[i: i + L]
                hit = next((t[seg] for t in tables if seg in t), None)
                if hit is not None:
                    out.append(hit)
                    i += L
                    break
            else:
                out.append(text[i])
                i += 1
        return "".join(out)

    def convert(self, text):
        t = self.max_match(text, self.st)
        t = self.max_match(t, self.tw)
        return "".join(self.var.get(ch, ch) for ch in t)


# ---------- 整理 ----------
POS = {"n.": "名詞", "v.": "動詞", "vt.": "及物動詞", "vi.": "不及物動詞", "a.": "形容詞", "adj.": "形容詞", "ad.": "副詞", "adv.": "副詞",
       "prep.": "介系詞", "conj.": "連接詞", "pron.": "代名詞", "int.": "感嘆詞", "interj.": "感嘆詞", "num.": "數詞", "art.": "冠詞",
       "aux.": "助動詞", "abbr.": "縮寫", "pl.": "複數", "phr.": "片語", "suf.": "字尾", "pref.": "字首"}
LEVEL = {"zk": "國中", "gk": "高中", "cet4": "大學", "cet6": "大學", "ky": "研究所", "toefl": "托福", "ielts": "雅思", "gre": "GRE"}


def parse_translation(text, conv):
    items = []
    for line in text.replace("\\n", "\n").split("\n"):
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^([a-z]+\.)\s*(.*)$", line)
        if m and m.group(1) in POS:
            pos, body = POS[m.group(1)], m.group(2)
        elif line.startswith("[网络]"):
            pos, body = "網路", line[4:].strip()
        else:
            pos, body = "", line
        body = conv.convert(body).strip()
        if body:
            items.append({"pos": pos, "text": body[:160]})
    return items[:6]


def parse_definition(text):
    out = []
    for line in text.replace("\\n", "\n").split("\n"):
        line = line.strip()
        m = re.match(r"^([a-z]+)\.?\s+(.*)$", line)
        if m and len(m.group(1)) <= 4:
            out.append({"pos": m.group(1), "text": m.group(2)[:160]})
        elif line:
            out.append({"pos": "", "text": line[:160]})
    return out[:3]


def parse_exchange(text):
    forms = {}
    for part in (text or "").split("/"):
        if ":" in part:
            k, v = part.split(":", 1)
            forms[k] = v
    return forms


def useful(row):
    frq = int(row["frq"] or 0)
    bnc = int(row["bnc"] or 0)
    return bool(row["tag"] or row["oxford"] == "1" or (row["collins"] and row["collins"] != "0") or 0 < frq <= 30000 or 0 < bnc <= 30000)


PART = set("up down in out of to on off away back over for with at by about after into from as through around along across under".split())
LEAD = PART | {"a", "an", "the", "all", "no", "not", "once", "so", "what", "how", "every", "each", "one", "more", "less", "little", "few", "too", "be"}
HOLDERS = {"sb", "sth", "one's", "oneself", "someone", "something", "somebody", "sb's"}
COMMON_VERBS = {"be", "make", "take", "have", "get", "keep", "do", "give", "go", "come", "put", "set", "turn", "run"}


def _int(x):
    try:
        return int(x or 0)
    except ValueError:
        return 0


def phrase_ok(w, tr, core, verbs):
    """片語：2～5 個常用字組成的動詞片語或慣用語（排除專業名詞）"""
    t = w.split()
    if not (2 <= len(t) <= 5) or w != w.lower() or not all(x in core for x in t):
        return False
    if re.match(r"\s*\[", tr):
        return False
    if t[0] in LEAD:
        return True
    return (t[0] in verbs or t[0] in COMMON_VERBS) and (bool(PART & set(t[1:])) or len(t) >= 3 or t[0] in COMMON_VERBS)


def build(ecdict_dir, opencc_dir, out):
    conv = Converter(opencc_dir)
    csv.field_size_limit(10 ** 8)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    db = sqlite3.connect(out)
    db.execute("CREATE TABLE words (word TEXT PRIMARY KEY, phon TEXT, zh TEXT, en TEXT, levels TEXT, forms TEXT, kind TEXT)")
    db.execute("CREATE TABLE phrase_tok (tok TEXT, phrase TEXT)")
    db.execute("CREATE TABLE forms (form TEXT PRIMARY KEY, base TEXT, kind TEXT)")
    db.execute("CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT)")
    kinds = {"p": "過去式", "d": "過去分詞", "i": "現在分詞", "3": "第三人稱單數", "s": "複數", "r": "比較級", "t": "最高級"}
    n = 0
    with open(Path(ecdict_dir) / "ecdict.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    core, verbs = set(HOLDERS), set()
    for r in rows:
        w = r["word"]
        if " " not in w and w.isalpha() and (r["tag"] or r["oxford"] == "1" or 0 < _int(r["frq"]) <= 15000 or 0 < _int(r["bnc"]) <= 15000):
            core.add(w.lower())
            if re.search(r"(^|\\n)v[ti]?\.", r["translation"]) or "v:" in r["pos"]:
                verbs.add(w.lower())
    n_phrase = 0
    if True:
        for row in rows:
            w = row["word"].strip()
            if not w or not row["translation"]:
                continue
            is_phrase = " " in w and phrase_ok(w, row["translation"], core, verbs)
            if not is_phrase and (len(w.split()) > 3 or not useful(row)):
                continue
            zh = parse_translation(row["translation"], conv)
            if not zh:
                continue
            levels = []
            for t in (row["tag"] or "").split():
                lv = LEVEL.get(t)
                if lv and lv not in levels:
                    levels.append(lv)
            ex = parse_exchange(row["exchange"])
            forms = {kinds[k]: v for k, v in ex.items() if k in kinds}
            phon = row["phonetic"].replace("ә", "ə").strip()
            db.execute("INSERT OR REPLACE INTO words VALUES (?,?,?,?,?,?,?)",
                       (w.lower(), phon, json.dumps(zh, ensure_ascii=False), json.dumps(parse_definition(row["definition"]), ensure_ascii=False),
                        " ".join(levels), json.dumps(forms, ensure_ascii=False), "phrase" if " " in w else "word"))
            if " " in w:
                n_phrase += 1
                for tok in set(w.lower().split()) - HOLDERS - PART - {"a", "an", "the", "be"}:
                    db.execute("INSERT INTO phrase_tok VALUES (?,?)", (tok, w.lower()))
            for k, v in ex.items():
                if k in kinds and v and v.lower() != w.lower():
                    db.execute("INSERT OR IGNORE INTO forms VALUES (?,?,?)", (v.lower(), w.lower(), kinds[k]))
            n += 1
    db.execute("INSERT INTO meta VALUES ('source', 'ECDICT (MIT) + OpenCC s2twp (Apache-2.0)')")
    db.execute("INSERT INTO meta VALUES ('count', ?)", (str(n),))
    db.execute("INSERT INTO meta VALUES ('phrases', ?)", (str(n_phrase),))
    db.execute("CREATE INDEX phrase_tok_i ON phrase_tok(tok)")
    db.commit()
    db.execute("VACUUM")
    db.close()
    return n


if __name__ == "__main__":
    print(build(*sys.argv[1:4]), "entries")
