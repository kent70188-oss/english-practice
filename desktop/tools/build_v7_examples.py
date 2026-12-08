"""7000 單字的考古題例句：從題庫索引（每份考卷的文章和題目）找出每個字出現在哪一份考卷、哪一句。
用法：python tools/build_v7_examples.py <data 資料夾> <v7000.json>  → data/v7000_ex.json {字: [[考卷名稱, 句子], ...]}"""
import json
import re
import sys
from pathlib import Path

data = Path(sys.argv[1])
words = json.loads(Path(sys.argv[2]).read_text("utf-8"))
corpus = json.loads((data / "corpus.json").read_text("utf-8"))
cat = {p["id"]: p for p in json.loads((data / "catalog.json").read_text("utf-8"))["papers"]}
SHORT = {"cap": "會考", "gsat": "學測", "ast": "指考", "tvet": "統測", "police": "警專"}
PRI = {"gsat": 0, "ast": 1, "cap": 2, "tvet": 3, "police": 4}


def label(pid, q=None):
    p = cat.get(pid, {})
    ex = SHORT.get(p.get("exam"), "")
    y = p.get("year") or ""
    rnd = p.get("round") if p.get("exam") == "police" else ""
    return f"{y} {ex}{(' ' + rnd) if rnd else ''}{f' 第 {q} 題' if q else ''}".strip()


sents = []  # (優先順序, 考卷, 題號, 句子)
for pid, c in corpus.items():
    p = cat.get(pid)
    if not p:
        continue
    pr = (PRI.get(p.get("exam"), 9), -(p.get("year") or 0))
    for n, t in (c.get("questions") or {}).items():
        stem = re.split(r"\(A\)", t)[0]
        for s in re.split(r"(?<=[.!?])\s+", stem):
            s = re.sub(r"^[^A-Za-z“\"]+", "", re.sub(r"\s+", " ", s).strip())
            if 25 <= len(s) <= 200 and "___" not in s and "__" not in s:
                sents.append((pr, pid, n, s))
    for psg in c.get("passages") or []:
        for s in re.split(r"(?<=[.!?])\s+", psg.get("text", "")):
            s = re.sub(r"\s+", " ", s).strip()
            s = re.sub(r"^[^A-Za-z“\"]+", "", s)  # 去掉前面的題號、「第 21 至 25 題為題組」
            if re.search(r"(?<=\s)\d{1,2}(?=\s)|_{2,}|\(\s*\d+\s*\)", s):
                continue  # 克漏字的空格（題號），句子不完整
            if 25 <= len(s) <= 200 and not re.search(r"\d{2,}\.|\(\s*[A-D]\s*\)", s):
                sents.append((pr, pid, None, s))
sents.sort(key=lambda x: x[0])
low = [s[3].lower() for s in sents]


def forms(w):
    out = {w}
    if w.endswith("e"):
        out |= {w + "s", w + "d", w[:-1] + "ing", w + "r", w + "st"}
    elif w.endswith("y") and len(w) > 2 and w[-2] not in "aeiou":
        out |= {w[:-1] + "ies", w[:-1] + "ied", w + "ing", w[:-1] + "ier", w[:-1] + "iest"}
    else:
        out |= {w + "s", w + "es", w + "ed", w + "ing", w + "er", w + "est"}
        if len(w) >= 3 and w[-1] not in "aeiouwxy" and w[-2] in "aeiou" and w[-3] not in "aeiou":
            out |= {w + w[-1] + "ed", w + w[-1] + "ing"}
    return out


out = {}
for x in words:
    h = x["h"].lower()
    if len(h) < 2:
        continue
    pat = re.compile(r"\b(" + "|".join(re.escape(f) for f in sorted(forms(h), key=len, reverse=True)) + r")\b") if " " not in h else re.compile(r"\b" + re.escape(h) + r"\b")
    got, seen = [], set()
    for i, s in enumerate(low):
        if pat.search(s):
            pr, pid, q, orig = sents[i]
            if orig in seen:
                continue
            seen.add(orig)
            got.append([label(pid, q), orig])
            if len(got) >= 2:
                break
    if got:
        out[x["w"]] = got
# 已經翻好的中文（build_web_data.py --zh 慢慢翻）放在第 3 欄
zh = json.loads((data / "v7000_zh.json").read_text("utf-8")) if (data / "v7000_zh.json").exists() else {}
for v in out.values():
    for e in v:
        if e[1] in zh:
            e.append(zh[e[1]])
(data / "v7000_ex.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
print(f"有考古題例句的字：{len(out)}／{len(words)}，檔案 {(data / 'v7000_ex.json').stat().st_size // 1024} KB")
