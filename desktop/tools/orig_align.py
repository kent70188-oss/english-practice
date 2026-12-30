"""從中文翻成英文的書：中文欄換成中文原文（使用者 2026-12-29 要的，不要機器把英譯本翻回中文）。

用多語句向量（LaBSE）加上舊的機器中文比字，把英文句子和原文句子照順序對起來。英譯本斷句不同，
所以一組可能是幾句英文對一段原文：最後一句放原文（o=1），前面幾句標 next=1（畫面上不另外顯示）。
對不上的句子保留原本的中文。文言書另外留白話（bh，原本的機器翻譯）。
用法：python orig_align.py data 模型夾 輸出夾 --part 0/8 [--only 書,書]     （雲端：.github/workflows/orig-align.yml）
      python orig_align.py data --merge 輸出夾
"""
import gzip
import json
import re
import sys
import time
from pathlib import Path

from orig_map import MAP  # noqa: E402

# 英譯本: (原文書, 英文章 → 原文章；None＝照篇名、內容找, 是不是文言)
PAIRS = {
    "red-chamber": ("hongloumeng-cn", lambda n: n if n <= 24 else 0, False),
    "red-chamber-2": ("hongloumeng-cn", lambda n: n + 24, False),
    "three-kingdoms": ("sanguo-cn", lambda n: n - 1, False),
    "liaozhai": ("liaozhai-cn", None, True),
    "liaozhai-2": ("liaozhai-cn", None, True),
    # 原文不是書庫裡的書：放在 tools/orig_src/<名字>.txt（## 章，一行一句）
    "analects": ("src:analects", lambda n: n, True),
    "mencius": ("src:mencius", lambda n: n, True),
    "zhuangzi": ("src:zhuangzi", lambda n: n - 1, True),
    "xiaojing-legge": ("src:xiaojing", lambda n: n, True),
    "art-of-war": ("src:art-of-war", lambda n: n, True),
    "tao-te-ching": ("tao-te-ching-new", lambda n: n, True),
    # 一章對到哪幾篇寫在 orig_map.py
    "shu-king": ("src:shangshu", MAP["shu-king"].get, True),
    "li-ki": ("src:liji", MAP["li-ki"].get, True),
    "shijing": ("src:shangshu", MAP["shijing"].get, True),
    "texts-taoism-1": ("src:zhuangzi", MAP["texts-taoism-1"].get, True),
    "texts-taoism-2": ("src:zhuangzi", MAP["texts-taoism-2"].get, True),
}
# 聊齋自動找會找錯篇的（多半是短篇），照 Giles 的英文篇名指定原文篇名
STORY = {
    "liaozhai": {7: "長清僧", 8: "狐嫁女", 13: "畫皮", 22: "俠女", 25: "阿寶", 28: "三仙", 29: "趙城虎", 30: "紅玉", 35: "陳雲犧", 42: "嘉平公子", 44: "姊妹易嫁",
                 45: "保住", 46: "阿纖", 53: "賭符", 54: "阿霞", 55: "毛狐"},
    "liaozhai-2": {2: "促織", 5: "郭秀才", 7: "西湖主", 9: "鍾生", 12: "賈奉雉", 16: "周克昌", 17: "龍戲蛛", 18: "鳳仙", 19: "佟客", 21: "布商", 22: "跳神", 23: "司文郎",
                   25: "王桂庵", 26: "寄生", 27: "褚遂良", 28: "公孫夏", 29: "偷桃", 31: "屍變", 32: "王六郎", 33: "僧孽", 34: "三生", 35: "王十", 36: "青蛙神", 38: "西僧",
                   39: "單道士", 40: "酆都御史", 41: "柳秀才", 42: "董公子", 45: "金姑夫", 46: "酒蟲", 47: "義犬", 48: "棋鬼", 49: "布客", 51: "柳氏子", 52: "顛道人",
                   54: "畫馬", 55: "醫術", 57: "河間生", 58: "狼", 61: "真生", 63: "堪輿", 64: "王子安", 65: "金陵乙", 66: "折獄", 67: "禽俠", 68: "李八缸", 69: "老龍船戶",
                   71: "太原獄"},
}
SKIP = 0.10       # 跳過一句的代價
STOP = set("的了是，。．“”\"、他她我你在不一有這那個：；？！也「」『』")
BEADS = [(a, b) for a in range(5) for b in range(6) if a + b and (a <= 1 or b <= 3) and a + b <= 6]


def rd(root, book, n):
    p = root / "books" / book / f"{n}.json"
    g = Path(str(p) + ".gz")
    return json.loads(gzip.decompress(g.read_bytes()) if g.exists() else p.read_text("utf-8"))


def chapter(root, src, k):
    """原文第 k 章的句子；沒有這一章就回傳空的"""
    if k is None:
        return []
    if isinstance(k, list):
        return [x for y in k for x in chapter(root, src, y)]
    if src.startswith("src:"):
        d = Path(__file__).resolve().parent / "orig_src"
        t = "\n\n".join((d / f"{x}.txt").read_text("utf-8").strip() for x in {"shangshu": ["shangshu", "shijing"], "zhuangzi": ["zhuangzi", "daodejing"]}.get(src[4:], [src[4:]]))
        return next((p.split("\n")[1:] for p in t.strip().split("\n\n") if p.startswith(f"## {k}\n")), [])
    if not any((root / "books" / src / f"{k}.json{x}").exists() for x in ("", ".gz")):
        return []
    ls = [{"zh": x["zh"].split("\n（註")[0]} for x in rd(root, src, k)["lines"]]  # 自譯書的註解不是原文
    return sents([x for x in ls if not re.fullmatch(r"第[一二三四五六七八九十百]+章", x["zh"])] if src == "tao-te-ching-new" else ls)


def yun(t):
    """簡轉繁把「自云」轉成「自雲」的，改回來"""
    return re.sub(r"(?<=[自皆又詩曰語書常俗笑問答經子回人])雲(?=[：，:“「\"])", "云", t)


def sents(lines):
    out = []
    for ln in lines:
        out += [x for x in re.findall(r"[^．。！？；]*[．。！？；]+[”」』\"’']*|[^．。！？；]+$", ln["zh"]) if re.search(r"[\u4e00-\u9fff]", x)]
    return out


class Emb:
    def __init__(self, d):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.np = np
        self.t = Tokenizer.from_file(str(Path(d) / "tokenizer.json"))
        self.t.enable_truncation(256)
        self.t.enable_padding()
        self.s = ort.InferenceSession(str(Path(d) / "model_quantized.onnx"))
        self.names = {i.name for i in self.s.get_inputs()}

    def __call__(self, xs):
        np, out, idx = self.np, [None] * len(xs), sorted(range(len(xs)), key=lambda i: len(xs[i]))
        for k in range(0, len(xs), 32):
            b = idx[k:k + 32]
            e = self.t.encode_batch([xs[i] for i in b])
            f = {"input_ids": [x.ids for x in e], "attention_mask": [x.attention_mask for x in e], "token_type_ids": [x.type_ids for x in e]}
            h = self.s.run(None, {a: np.array(v, np.int64) for a, v in f.items() if a in self.names})[0][:, 0]
            for i, q in zip(b, h):
                out[i] = q / np.linalg.norm(q)
        return np.array(out)


def norm(np, a):
    return a / np.linalg.norm(a, axis=1, keepdims=True)


def align(emb, en, zh, mt):
    """回傳 [(英文起, 迄, 原文起, 迄, 分數)]"""
    np, n, m = emb.np, len(en), len(zh)
    js = [[" ".join(en[i:i + a]) for i in range(n - a + 1)] for a in range(1, 5)]
    ks = [["".join(zh[j:j + b]) for j in range(m - b + 1)] for b in range(1, 6)]

    def cut(flat, rows):
        v, p, out = emb(flat), 0, []
        for r in rows:
            out.append(v[p:p + len(r)])
            p += len(r)
        mu = out[0].mean(0)
        return [norm(np, x - mu) if len(x) else x for x in out]
    ev, zv = cut([x for r in js for x in r], js), cut([x for r in ks for x in r], ks)
    band = max(60, int(0.2 * m))
    mts = [[set("".join(mt[i:i + a])) - STOP for i in range(n - a + 1)] for a in range(1, 5)]
    kss = [[set(x) - STOP for x in r] for r in ks]
    sim = {}
    for a, b in BEADS:
        if a and b and a <= n and b <= m:
            sim[a, b] = ev[a - 1] @ zv[b - 1].T + np.array(
                [[.8 * len(p & q) / (1 + (len(p) * len(q)) ** .5) if abs(i * m / n - j) <= band + 5 else 0 for j, q in enumerate(kss[b - 1])] for i, p in enumerate(mts[a - 1])])
    le, lz = np.cumsum([0] + [len(x) for x in en]), np.cumsum([0] + [len(x) for x in zh])
    ratio, cost, back = le[-1] / lz[-1], np.full((n + 1, m + 1), -1e9), {}
    cost[0, 0] = 0
    for i in range(n + 1):
        c = i * m / n
        for j in range(max(0, int(c - band)), min(m, int(c + band)) + 1):
            for a, b in BEADS:
                if a > i or b > j or cost[i - a, j - b] < -1e8:
                    continue
                if a and b:
                    x, y = (le[i] - le[i - a]) / ratio, lz[j] - lz[j - b]
                    v = (float(sim[a, b][i - a, j - b]) - .12 * abs(np.log((x + 4) / (y + 4))) - .22) * (a + b) - .16 * (a + b - 2)
                else:
                    v = -SKIP * (a + b)
                if cost[i - a, j - b] + v > cost[i, j]:
                    cost[i, j] = cost[i - a, j - b] + v
                    back[i, j] = (a, b)
    i, j, out = n, m, []
    while i or j:
        a, b = back[i, j]
        out.append((i - a, i, j - b, j, round(float(sim[a, b][i - a, j - b]), 2) if a and b else 0))
        i, j = i - a, j - b
    return out[::-1]


LABEL = re.compile(r"^(CHAP(TER)?\.?|\(?([IVXLC]+|\d+)[.)]?|CHAP(TER)?\.? [IVXLC]+\.?)$")


def notes(en):
    """譯者的註解和頁碼（304:1 …、[1. …]、p. 305、Next:）：不拿去對原文。回傳要對的行號"""
    out, inside = [], False
    for i, x in enumerate(en):
        x = x.strip()
        if re.match(r"^\d{2,3}:\d", x):  # 註解都放在最後
            break
        if re.match(r"^\[\d", x):
            inside = True
        if not inside and not re.match(r"^(p\. ?\d+|Next:.*|\d+\.|\[?\d*\]?)$", x):
            out.append(i)
        if inside and x.endswith("]"):
            inside = False
    return out


def plain(ls):
    """白話（原本的翻譯）接成一段；章節編號（CHAP.、3.）不接進去"""
    t = "".join(x.get("zh") or "" for x in ls if not LABEL.match(x["en"].strip()))
    return re.sub(r"\n?\d+[.．]\s*$", "", t).strip()


def apply(lines, zh, beads, classical=False, low=.35):
    """把對好的原文放進中文欄；回傳 (新的句子, 對上幾句)"""
    out, n = [dict(x) for x in lines], 0
    for a, b, c, d, s in beads:
        if a == b or c == d or s < low:
            continue
        t = yun("".join(zh[c:d]).replace("．", "。"))
        old = plain(lines[a:b])
        for k in range(a, b):
            out[k]["zh"] = t
            out[k].pop("bh", None)
            if k < b - 1:
                out[k]["next"] = 1
            else:
                out[k]["o"] = 1
                if classical and old:
                    out[k]["bh"] = old
        n += b - a
    return out, n


def unlabel(lines):
    """原文不要掛在下一章的編號（CHAP.、XII.、3.）下面：移到前一句，編號自己放編號"""
    from web_books import roman, zh_num
    for i in range(len(lines) - 1, 0, -1):
        x, p = lines[i], lines[i - 1]
        if x.get("o") and p.get("next") and LABEL.match(x["en"].strip()):
            p.pop("next")
            p["o"] = x.pop("o")
            if "bh" in x:
                p["bh"] = x.pop("bh")
            n = re.sub(r"[^IVXLC\d]", "", re.sub("CHAP(TER)?", "", x["en"]))
            x.update(zh="章" if not n else n if n.isdigit() else zh_num(roman(n) or 0) or n)
    return lines


def stories(root, book):
    """聊齋：照〈篇名〉切"""
    idx = next(b for b in json.loads((root / "books/index.json").read_text("utf-8"))["books"] if b["id"] == book)
    out = []
    for c in idx["chapters"]:
        for ln in rd(root, book, c["n"])["lines"]:
            m = re.match(r"^〈(.+?)〉$", ln["zh"].strip())
            if m:
                out.append((m[1], []))
            elif out:
                out[-1][1].append(ln)
    return [(t, s) for t, x in out if (s := sents(x))]


def find(emb, en, st, vec):
    """英文這一篇是原文的哪一篇：每句英文找最像的一句，平均最高的那篇"""
    np = emb.np
    e = emb(en)
    e = norm(np, e - e.mean(0) * .5)
    size, best = sum(map(len, en)), []
    for k, (_, s) in enumerate(st):
        r = size / max(1, sum(map(len, s)))
        if 1.8 < r < 14:
            q = e @ vec[k].T
            best.append((float(q.max(1).mean() + q.max(0).mean()), k))
    best.sort(reverse=True)
    return best[:2]


def main():
    root = Path(sys.argv[1])
    if sys.argv[2] == "--merge":
        return merge(root, Path(sys.argv[3]))
    emb, out = Emb(sys.argv[2]), Path(sys.argv[3])
    part, of = map(int, sys.argv[sys.argv.index("--part") + 1].split("/"))
    idx = {b["id"]: b for b in json.loads((root / "books/index.json").read_text("utf-8"))["books"]}
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else list(PAIRS)
    if any(idx[b].get("cut") or idx.get(PAIRS[b][0], {}).get("cut") for b in only if b not in MAP):
        raise SystemExit("這本書照原書重新分過章，上面的章號對照和 STORY 要先改成新的章號才能重跑")
    jobs = [(b, c["n"]) for b in only for c in idx[b]["chapters"] if "--story" not in sys.argv or c["n"] in STORY.get(b, {})]  # --story：只重做指定篇名的
    cache = {}
    for book, n in jobs[part::of]:
        src, to, classical = PAIRS[book]
        d, t0, note = rd(root, book, n), time.time(), ""
        en, mt = [x["en"] for x in d["lines"]], [x.get("zh") or "" for x in d["lines"]]
        if any(x.get("o") for x in d["lines"]) or not en:
            continue
        if to:
            zh = chapter(root, src, to(n))
            if not zh:
                continue
        elif n in STORY.get(book, {}):
            note = STORY[book][n]
            zh = next(s for t, s in stories(root, src) if t == note)
        else:
            if src not in cache:
                st = stories(root, src)
                v = emb([x for _, s in st for x in s])
                v = norm(emb.np, v - v.mean(0) * .5)
                p, vec = 0, []
                for _, s in st:
                    vec.append(v[p:p + len(s)])
                    p += len(s)
                cache[src] = st, vec
            st, vec = cache[src]
            b2 = find(emb, en, st, vec)
            if not b2:
                continue
            zh, note = st[b2[0][1]][1], f"{st[b2[0][1]][0]} {b2[0][0]:.2f}/{b2[-1][0]:.2f}"
        ix = notes(en) if to and isinstance(to(n), list) else list(range(len(en)))
        if not ix:
            continue
        beads = align(emb, [en[i] for i in ix], zh, [mt[i] for i in ix])
        beads = [(ix[a] if a < b else 0, ix[b - 1] + 1 if a < b else 0, *x) for a, b, *x in beads]
        fixed = []
        for a, b, c, e, s in beads:  # 中間夾了一大段註解：只算後面那半
            k = next((i for i in range(b - 1, a, -1) if i in ix and i - max(j for j in ix if j < i) > 3), a) if b - a > 6 else a
            fixed.append((k, b, c, e, s))
        beads = fixed
        d["lines"], hit = apply(d["lines"], zh, beads, classical, .15 if to and isinstance(to(n), list) else .35)
        print(f"{book} {n} 對上 {hit}/{len(en)} {hit / len(en):.0%} 原文用到 {sum(x[3] - x[2] for x in beads if x[1] > x[0])}/{len(zh)} {note} {time.time() - t0:.0f} 秒", flush=True)
        f = out / book / f"{n}.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({**d, "_hit": round(hit / len(en), 3), "_note": note}, ensure_ascii=False), "utf-8")


def merge(root, out):
    """指定原文的對上一半就放（譯者會增刪），篇名自動找的要八成五：找錯篇也會對上五、六成，其他保留原樣"""
    n = low = 0
    for f in sorted(out.glob("*/*.json")):
        d = json.loads(f.read_text("utf-8"))
        hit, note = d.pop("_hit"), d.pop("_note")
        unlabel(d["lines"])
        if hit < (.85 if " " in note else .5) and not PAIRS[f.parent.name][0].startswith(("src:", "tao")):
            low += 1
            print("對太少，不換：", f.parent.name, f.stem, hit, note)
            continue
        g = root / "books" / f.parent.name / f"{f.stem}.json.gz"
        raw = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode()
        if g.exists():
            g.write_bytes(gzip.compress(raw, 9, mtime=0))
        else:
            g.with_suffix("").write_bytes(raw)
        n += 1
    print("換成原文", n, "章，沒換", low, "章")


if __name__ == "__main__":
    main()
