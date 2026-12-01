"""離線字典 → 手機網頁用的小檔案（依前兩個字母分檔，查哪個字就只下載那一小份）
用法：python tools/build_web_dict.py <輸出資料夾>"""
import json
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.offline_dict import _gloss_text, db_path  # noqa: E402

out = Path(sys.argv[1]) / "dict"
out.mkdir(parents=True, exist_ok=True)
c = sqlite3.connect(db_path())
key = lambda w: re.sub(r"[^a-z]", "_", (w[:2] + "__")[:2])  # noqa: E731

words = defaultdict(dict)
index = []
for word, phon, zh, en, levels, forms, kind in c.execute("SELECT word, phon, zh, en, levels, forms, kind FROM words"):
    z = json.loads(zh)
    words[key(word)][word] = [phon or "", z, json.loads(en), levels or "", json.loads(forms), kind or ""]
    index.append([word, _gloss_text(z), kind or ("phrase" if " " in word else "word"), 1 if levels else 0, " ".join(x["text"] for x in z)[:120]])
for k, v in words.items():
    (out / f"w-{k}.json").write_text(json.dumps(v, ensure_ascii=False, separators=(",", ":")), "utf-8")

forms = defaultdict(dict)
for form, base, kind in c.execute("SELECT form, base, kind FROM forms"):
    forms[key(form)][form] = [base, kind]
for k, v in forms.items():
    (out / f"f-{k}.json").write_text(json.dumps(v, ensure_ascii=False, separators=(",", ":")), "utf-8")

gl = {w[0]: w[1] for w in index}
toks = defaultdict(lambda: defaultdict(list))
for tok, phrase in c.execute("SELECT tok, phrase FROM phrase_tok"):
    toks[key(tok)][tok].append(phrase)
for k, v in toks.items():
    data = {}
    for tok, ph in v.items():
        ph = sorted(set(ph), key=lambda p: (not p.startswith(tok + " "), len(p), p))[:12]
        data[tok] = [[p, gl.get(p, "")] for p in ph]
    (out / f"p-{k}.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8")

(out / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), "utf-8")
print("files", len(list(out.iterdir())))
