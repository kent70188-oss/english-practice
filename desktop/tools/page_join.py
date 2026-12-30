"""sacred-texts 抓來的書：內文夾著頁碼（p. 77），一句話被切成兩半；每章最後還有「Next: 下一篇」的網頁連結（2026-12-29）。
頁碼和連結拿掉，被切開的句子接回來（接起來的那句重翻）。
用法：python page_join.py data [--write]；抓新書時 web_books.py 也會先跑 clean()"""
import json
import re
import sys
from pathlib import Path

PAGE = re.compile(r"^\[?p\. ?\d+\]?\.?$")
OPEN = re.compile(r"[A-Za-zÀ-ɏ,;(\[—–-]$")  # 句子還沒完


def clean(lines):
    """回傳 (新的句子, 拿掉的句子編號)"""
    tail = [i for i in range(max(0, len(lines) - 8), len(lines)) if re.match(r"^Next: ?", lines[i]["en"])]
    end = tail[-1] if tail else len(lines)  # 最後一個才是真的「下一篇」；前面還有的，是很短的一頁併在這章裡，那行是它的標題
    out, gone, join = [], list(range(end, len(lines))), False

    def heir(x):
        """拿掉的那行剛好是放原文的那句：前面標 next（同一段原文）的接手"""
        if x.get("o") and out and out[-1].get("next") and out[-1]["zh"] == x["zh"]:
            out[-1].pop("next")
            out[-1].update({k: x[k] for k in ("o", "bh") if k in x})

    for i, x in enumerate(lines[:end]):
        if PAGE.match(x["en"].strip()):
            gone.append(i)
            heir(x)
            join = bool(out) and bool(OPEN.search(out[-1]["en"].strip()))
            if out and x.get("para") and not join:
                out[-1]["para"] = True
            continue
        x = dict(x)
        if i in tail:
            x["en"], x["zh"] = re.sub(r"^Next: ?", "", x["en"]), re.sub(r"^下一[^：:]{0,3}[：:]\s*", "", x.get("zh") or "")
        cont = re.match(r"^\[paragraph continues\]\s*", x["en"])
        if cont:
            x["en"] = x["en"][cont.end():]
        if join and out and x["en"] and not re.match(r"^(\d{1,3}:\d|\[?\d+\]? [A-Z])", x["en"]):
            p = out[-1]
            en = p["en"].rstrip() + ("" if p["en"].rstrip().endswith("-") else " ") + x["en"].lstrip()
            lab = {k: x[k] for k in ("o", "next", "bh") if k in x}  # 對過中文原文的記號
            if not any(q.get(k) for q in (p, x) for k in ("o", "next")):
                new = {"zh": ""}  # 兩半各翻各的，不能接起來用：重翻
            elif p.get("next") and x["zh"] == p["zh"] or not (p.get("o") or p.get("next")):
                new = {"zh": x["zh"], **lab}  # 兩半同一段原文，或只有後半有原文
            elif p.get("o") and not (x.get("o") or x.get("next")):
                new = {k: p[k] for k in ("zh", "o", "bh") if k in p}
            else:  # 前後是兩段不同的原文：不接
                out.append(x)
                join = False
                continue
            out[-1] = {"en": en, **new, **({"para": True} if x.get("para") else {})}
            gone.append(i)
        else:
            out.append(x)
        join = False
    for x in lines[end:]:
        heir(x)
    if out and end < len(lines):
        out[-1]["para"] = True
    return out, sorted(gone)


def remap(moved, bid, m):
    """換上新的對照表，舊的留在 p：手機可能還停在更早那版，要一版一版搬（renderer/bookmove.js）"""
    old = moved.get(bid)
    if old:
        m["p"] = old.pop("p", []) + [old]
    moved[bid] = m


def run(root, write=False):
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
    import web_books as w
    from core import gzjson
    books = root / "books"
    idx = json.loads((books / "index.json").read_text("utf-8"))
    moved = json.loads((books / "moved.json").read_text("utf-8"))
    done = {}
    for b in idx["books"]:
        if not any(x[2].startswith("url:") for x in w.COLLECTIONS.get(b["id"], [])):  # 只有從網頁抓的書才有這種東西
            continue
        o, n, d, at, new = [], [], [], 0, []
        for c in b["chapters"]:
            p = books / b["id"] / f"{c['n']}.json"
            x = gzjson.read(p, None)
            if not x or not any(l["en"].startswith(("p.", "[p.", "Next:")) for l in x["lines"]):
                ls, gone = (x or {"lines": []})["lines"], []
            else:
                ls, gone = clean(x["lines"])
            o.append(at)
            n.append(at - len(d))
            d += [at + i for i in gone]
            at += len(x["lines"]) if x else 0
            if gone:
                new.append((p, x, ls, c))
        if not new or any(not ls for *_, ls, _ in new):
            continue
        done[b["id"]] = len(d)
        if not write:
            continue
        for p, x, ls, c in new:
            x["lines"] = ls
            c["lines"] = len(ls)
            c["words"] = sum(len(l["en"].split()) for l in ls)
            c["done"] = round(sum(1 for l in ls if l.get("zh")) / max(1, len(ls)), 2)
            (gzjson.write if gzjson.gz_path(p).exists() else w.save)(p, x)
        b["cut"] = b.get("cut", 0) + 1  # 手機上的閱讀位置照 moved.json 換過去
        remap(moved, b["id"], {"v": b["cut"], "o": o, "n": n, "d": d})
    if write:
        w.save(books / "index.json", idx)
        w.save(books / "moved.json", moved)
    return done


if __name__ == "__main__":
    r = run(Path(sys.argv[1]), "--write" in sys.argv)
    print("書", len(r), "拿掉或接起來", sum(r.values()), "句")
