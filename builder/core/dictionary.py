"""單字查詢（不使用 AI）：
  牛津學習者字典 Oxford Learner's Dictionaries：音標、詞性、英文解釋、用法句型、例句
  劍橋英漢字典（繁體）Cambridge：中文意思、例句翻譯
  兩者都查不到時，改用免費的 dictionaryapi.dev
查過的字會存在電腦裡，下次不用再上網。
"""
import json
import re
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import quote

VOID = {"br", "img", "input", "meta", "link", "hr", "source", "wbr", "area", "col", "embed", "track", "param"}


class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag, attrs, parent=None):
        self.tag, self.attrs, self.children, self.parent = tag, dict(attrs), [], parent

    @property
    def classes(self):
        return (self.attrs.get("class") or "").split()

    def has(self, cls):
        return cls in self.classes

    def text(self):
        out = []
        for c in self.children:
            out.append(c if isinstance(c, str) else c.text())
        return re.sub(r"\s+", " ", "".join(out)).strip()

    def walk(self):
        for c in self.children:
            if isinstance(c, Node):
                yield c
                yield from c.walk()

    def find_all(self, cls=None, tag=None):
        return [n for n in self.walk() if (cls is None or n.has(cls)) and (tag is None or n.tag == tag)]

    def find(self, cls=None, tag=None):
        for n in self.walk():
            if (cls is None or n.has(cls)) and (tag is None or n.tag == tag):
                return n
        return None


class TreeBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root", {})
        self.cur = self.root
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
            return
        n = Node(tag, attrs, self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
            return
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        if not self.skip:
            self.cur.children.append(data)


def parse_html(html):
    b = TreeBuilder()
    b.feed(html)
    return b.root


# ---------- 牛津 ----------
OXFORD = "https://www.oxfordlearnersdictionaries.com/definition/english/"


def parse_oxford(html):
    root = parse_html(html)
    head = root.find("headword")
    if not head:
        return None
    entry = {"word": head.text(), "pos": "", "phon": {}, "senses": [], "related": []}
    pos = root.find("pos")
    entry["pos"] = pos.text() if pos else ""
    for key, cls in (("英", "phons_br"), ("美", "phons_n_am")):
        box = root.find(cls)
        ph = box.find("phon") if box else None
        if ph:
            entry["phon"][key] = ph.text()
    for li in root.find_all("sense", "li")[:8]:
        d = li.find("def")
        if not d:
            continue
        gram = li.find("grammar")
        cf = [c.text() for c in li.find_all("cf")][:3]
        labels = li.find("labels")
        exs = [x.text() for x in li.find_all("x")][:3]
        entry["senses"].append({
            "def": d.text(),
            "grammar": gram.text() if gram else "",
            "label": labels.text() if labels else "",
            "patterns": cf,
            "examples": exs,
        })
    for a in root.walk():
        href = a.attrs.get("href", "") if a.tag == "a" else ""
        m = re.search(r"/definition/english/([a-z\-]+_\d+)", href)
        if m and m.group(1) not in entry["related"]:
            entry["related"].append(m.group(1))
    return entry if entry["senses"] else None


# ---------- 劍橋英漢（繁體） ----------
CAMBRIDGE = "https://dictionary.cambridge.org/zht/%E8%A9%9E%E5%85%B8/%E8%8B%B1%E8%AA%9E-%E6%BC%A2%E8%AA%9E-%E7%B9%81%E9%AB%94/"


def parse_cambridge(html):
    root = parse_html(html)
    out = []
    for block in root.find_all("entry-body__el")[:4]:
        pos = block.find("pos")
        ipa = {}
        for key, cls in (("英", "uk"), ("美", "us")):
            box = next((n for n in block.walk() if n.has(cls) and n.has("dpron-i")), None)
            ip = box.find("ipa") if box else None
            if ip:
                ipa[key] = "/" + ip.text() + "/"
        senses = []
        for db in block.find_all("def-block")[:6]:
            d = db.find("def")
            tr = next((n for n in db.walk() if n.has("trans") and (n.parent.has("def-body") or n.parent.has("ddef_b"))), None)
            exs = []
            for ex in db.find_all("examp")[:2]:
                eg = ex.find("eg")
                et = ex.find("trans")
                if eg:
                    exs.append({"en": eg.text(), "zh": et.text() if et else ""})
            if d:
                senses.append({"def": d.text().rstrip(":："), "zh": tr.text() if tr else "", "examples": exs})
        if senses:
            out.append({"pos": pos.text() if pos else "", "ipa": ipa, "senses": senses})
    return out or None


# ---------- 備援：dictionaryapi.dev ----------
def parse_free_api(data):
    try:
        arr = json.loads(data)
    except ValueError:
        return None
    if not isinstance(arr, list) or not arr:
        return None
    e = arr[0]
    senses = []
    for m in e.get("meanings", [])[:3]:
        for d in m.get("definitions", [])[:3]:
            senses.append({"def": d.get("definition", ""), "grammar": m.get("partOfSpeech", ""), "label": "", "patterns": [],
                           "examples": [d["example"]] if d.get("example") else []})
    phon = e.get("phonetic") or next((p.get("text") for p in e.get("phonetics", []) if p.get("text")), "")
    return {"word": e.get("word", ""), "pos": "", "phon": {"": phon} if phon else {}, "senses": senses, "related": []}


# ---------- 開放授權的字典：維基詞典（Wiktionary，CC BY-SA）、Free Dictionary API、Datamuse 同義字 ----------
def strip_html(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    from html import unescape

    return re.sub(r"\s+", " ", unescape(s)).strip()


def parse_wiktionary(data, limit=8):
    """en.wiktionary.org REST：/api/rest_v1/page/definition/{word} → [{pos, defs:[{def, examples}]}]"""
    try:
        obj = json.loads(data)
    except ValueError:
        return []
    out = []
    for item in (obj.get("en") or [])[:4]:
        defs = []
        for d in item.get("definitions", []):
            t = strip_html(d.get("definition"))
            if not t or len(defs) >= limit:
                continue
            ex = [strip_html(x) for x in (d.get("examples") or [])[:2] if strip_html(x)]
            defs.append({"def": t[:300], "examples": ex})
        if defs:
            out.append({"pos": item.get("partOfSpeech", ""), "defs": defs})
    return out


def parse_datamuse(data, limit=12):
    try:
        arr = json.loads(data)
    except ValueError:
        return []
    return [x["word"] for x in arr if isinstance(x, dict) and x.get("word")][:limit]


def open_dicts(http, w):
    """回傳 {wiktionary, freeDict, synonyms}；任何一個查不到都沒關係"""
    res = {"wiktionary": [], "freeDict": None, "synonyms": [], "antonyms": []}
    try:
        r = http("https://en.wiktionary.org/api/rest_v1/page/definition/" + quote(w.replace(" ", "_")), timeout=12)
        if r.ok:
            res["wiktionary"] = parse_wiktionary(r.text)
    except Exception:
        pass
    try:
        r = http("https://api.dictionaryapi.dev/api/v2/entries/en/" + quote(w), timeout=12)
        if r.ok:
            res["freeDict"] = parse_free_api(r.text)
    except Exception:
        pass
    for rel, k in (("rel_syn", "synonyms"), ("rel_ant", "antonyms")):
        try:
            r = http(f"https://api.datamuse.com/words?{rel}=" + quote(w) + "&max=12", timeout=8)
            if r.ok:
                res[k] = parse_datamuse(r.text)
        except Exception:
            pass
    return res


def clean_word(w):
    w = re.sub(r"[^A-Za-z' \-]", " ", w or "").strip().lower()
    return re.sub(r"\s+", " ", w)


def lookup(http, word):
    w = clean_word(word)
    if not w:
        raise RuntimeError("沒有可以查詢的英文單字")
    slug = w.replace(" ", "-")
    result = {"word": w, "oxford": [], "cambridge": None, "links": {
        "oxford": OXFORD + quote(slug), "cambridge": CAMBRIDGE + quote(w.replace(" ", "-"))}, "fetchedAt": datetime.now().timestamp()}
    # 牛津：主要詞條＋其他詞性（例如 _2）
    try:
        r = http(OXFORD + quote(slug))
        e = parse_oxford(r.text) if r.ok else None
        if e:
            result["oxford"].append(e)
            for rel in e["related"]:
                if len(result["oxford"]) >= 3 or not rel.startswith(slug + "_") or rel.endswith("_1"):
                    continue
                r2 = http(OXFORD + rel)
                e2 = parse_oxford(r2.text) if r2.ok else None
                if e2:
                    result["oxford"].append(e2)
    except Exception:
        pass
    try:
        r = http(CAMBRIDGE + quote(w.replace(" ", "-")))
        result["cambridge"] = parse_cambridge(r.text) if r.ok else None
    except Exception:
        pass
    result.update(open_dicts(http, w))
    if not result["oxford"] and not result["cambridge"] and result.get("freeDict"):
        result["oxford"].append(result["freeDict"])
        result["source"] = "dictionaryapi.dev"
    # 中文：Google 字典＋Yahoo 字典，並把牛津的解釋與例句翻成中文
    from . import translate as tr

    try:
        result["zh"] = tr.word_zh(http, w)
    except Exception:
        result["zh"] = {"google": [], "yahoo": [], "short": ""}
    try:
        slots, lines = [], []
        for blk in result.get("wiktionary", [])[:3]:
            for d in blk["defs"][:5]:
                slots.append((d, "def_zh", None))
                lines.append(d["def"])
        for e in result["oxford"][:3]:
            for s in e["senses"][:8]:
                slots.append((s, "def_zh", None))
                lines.append(s["def"])
                for i, x in enumerate(s["examples"][:3]):
                    slots.append((s, "examples_zh", i))
                    lines.append(x)
        if lines:
            zh = tr.translate_lines(http, lines)
            for (s, k, i), t in zip(slots, zh):
                if i is None:
                    s[k] = t
                else:
                    s.setdefault(k, ["", "", ""])[i] = t
    except Exception:
        pass
    z = result["zh"]
    from . import offline_dict

    result["offline"] = offline_dict.lookup(w)
    if not result["oxford"] and not result["cambridge"] and not result.get("wiktionary") and not (z["google"] or z["yahoo"] or z["short"]) and not result["offline"]:
        raise RuntimeError(f"查不到「{w}」，請確認網路連線或拼字。")
    return result
