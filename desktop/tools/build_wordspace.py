"""詞彙空間：把 tools/wordspace_src/*.txt 的詞條和 news.txt 的時事表達整理成 renderer/wordspace.json。

詞條格式（每個字一段，段落之間空一行；# 開頭是註解）：
  @ analyze                     英文單字
  deck academic-method          屬於哪一組（見 DECKS）
  pos v.                        詞性，多個用 / 分開
  uk ˈæn.əl.aɪz                 英式音標（不用加斜線）
  us ˈæn.əl.aɪz                 美式音標
  zh 分析                        中文釋義
  en to examine something ...    英文釋義
  pre ana- | 希臘文 ana「徹底」   前綴｜說明（沒有寫 —）
  root ly | 希臘文 lyein「鬆開」  詞根｜說明
  suf -ize | 構成動詞             後綴｜說明（沒有寫 —）
  ety 詞源、構詞邏輯（有根據的；不能硬拆的字要寫清楚「不拆」與原因）
  mem 詞根聯想記憶（用同根字串起來）
  col analyze data | 分析資料     常見搭配，可以有很多行
  syn examine; evaluate           同義詞，用 ; 分開
  ant synthesize                  反義詞（沒有寫 —）
  ex 英文例句，單字用 {} 包起來 | 中文翻譯 | 語境說明（至少 2 句）
"""
import json
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SRC = TOOLS / "wordspace_src"
NEWS_KEEP = 8
OUT = TOOLS.parent / "renderer" / "wordspace.json"

# 學習計畫的階段順序就是這個順序
DECKS = [
    ("daily-talk", "日常溝通與情緒", "聊天、表達感受和態度最常用的字", "日常"),
    ("daily-life", "工作與生活", "上班、辦事、安排生活會遇到的字", "日常"),
    ("academic-method", "研究與方法", "論文裡描述研究怎麼做的字", "學術"),
    ("academic-argue", "論證與觀點", "提出主張、引用、反駁時用的字", "學術"),
    ("academic-data", "數據、變化與因果", "描述趨勢、比較和因果關係的字", "學術"),
    ("news", "時事新聞常用字", "看國際新聞一定會碰到的字", "時事"),
]
DECK_IDS = {d[0] for d in DECKS} | {f"v7-{l}" for l in range(1, 7)}  # 7000 單字補完整詞條：deck 寫 v7-級別
ONE = {"deck", "pos", "uk", "us", "zh", "en", "pre", "root", "suf", "ety", "mem", "syn", "ant"}
NEED = ["deck", "pos", "uk", "us", "zh", "en", "pre", "root", "suf", "ety", "mem", "syn", "ant"]
# 常見的簡體字或大陸用語（台灣用語檢查）
SIMP = set("这们说时会对发现经过还进问题关于为与见门长东车马风书买卖亲听间学让请认识语读写钱单词习复记忆释义态级")


def part(v):
    if v.strip() in ("—", "-", ""):
        return None
    a, _, b = v.partition("|")
    return {"m": a.strip(), "d": b.strip()}


def parse_words():
    words, errs = [], []
    for f in sorted(SRC.glob("*.txt")):
        if f.name == "news.txt":
            continue
        for block in re.split(r"\n\s*\n", f.read_text("utf-8")):
            lines = [l.rstrip() for l in block.strip().splitlines() if l.strip() and not l.startswith("#")]
            if not lines:
                continue
            if not lines[0].startswith("@ "):
                errs.append(f"{f.name}：段落沒有用「@ 單字」開頭：{lines[0][:30]}")
                continue
            w = {"w": lines[0][2:].strip(), "col": [], "ex": []}
            for l in lines[1:]:
                k, _, v = l.partition(" ")
                v = v.strip()
                if k == "col":
                    a, _, b = v.partition("|")
                    w["col"].append([a.strip(), b.strip()])
                elif k == "ex":
                    p = [x.strip() for x in v.split("|")]
                    if len(p) != 3:
                        errs.append(f"{w['w']}：例句要有「英文 | 中文 | 語境」三段：{v[:40]}")
                        continue
                    w["ex"].append(p)
                elif k in ONE:
                    if k in w:
                        errs.append(f"{w['w']}：{k} 重複")
                    w[k] = v
                else:
                    errs.append(f"{w['w']}：看不懂的欄位 {k}")
            for k in NEED:
                if k not in w:
                    errs.append(f"{w['w']}：缺 {k}")
            if w.get("deck") not in DECK_IDS:
                errs.append(f"{w['w']}：deck 不對 {w.get('deck')}")
            if len(w["ex"]) < 2:
                errs.append(f"{w['w']}：例句少於 2 句")
            if len(w["col"]) < 2:
                errs.append(f"{w['w']}：搭配少於 2 個")
            for e in w["ex"]:
                if not re.search(r"\{[^{}]+\}", e[0]):
                    errs.append(f"{w['w']}：例句沒有用 {{}} 標出單字：{e[0][:40]}")
            text = json.dumps(w, ensure_ascii=False)
            bad = sorted({c for c in text if c in SIMP})
            if bad:
                errs.append(f"{w['w']}：可能是簡體字 {''.join(bad)}")
            for k in ("pre", "root", "suf"):
                w[k] = part(w.get(k, "—"))
            w["syn"] = [x.strip() for x in w.get("syn", "").split(";") if x.strip() and x.strip() != "—"]
            w["ant"] = [x.strip() for x in w.get("ant", "").split(";") if x.strip() and x.strip() != "—"]
            words.append(w)
    seen = {}
    for w in words:
        k = w["w"].lower()
        if k in seen:
            errs.append(f"{w['w']}：重複的單字")
        seen[k] = 1
    return words, errs


def parse_news():
    """news.txt：每則一段
    date 2026-12-11
    topic 美國參議院通過臨時撥款法案，避免政府週末停擺
    src Reuters，2026-12-11
    exp stopgap bill | 臨時撥款法案、權宜之計的法案
    note 說明
    ex 英文例句（用 {} 標出表達）| 中文
    """
    f = SRC / "news.txt"
    out, errs = [], []
    if not f.exists():
        return out, errs
    for block in re.split(r"(?m)^(?=date )", f.read_text("utf-8")):  # 每則從 date 那行開始；中間少了空行也不會黏在一起
        lines = [l.rstrip() for l in block.strip().splitlines() if l.strip() and not l.startswith("#")]
        if not lines:
            continue
        n, story = {}, []
        for l in lines:
            k, _, v = l.partition(" ")
            if k == "s":  # 新聞內容（自己的話寫，一句英文 | 中文）
                e, _, z = v.partition("|")
                story.append([e.strip(), z.strip()])
                continue
            n[k] = v.strip()
        miss = [k for k in ("date", "topic", "src", "exp", "note", "ex") if k not in n]
        if miss:
            errs.append(f"時事 {n.get('exp', '?')}：缺 {miss}")
            continue
        a, _, b = n["exp"].partition("|")
        e, _, z = n["ex"].partition("|")
        if not re.search(r"\{[^{}]+\}", e):
            errs.append(f"時事 {a}：例句沒有用 {{}} 標出表達")
        if not 3 <= len(story) <= 5:
            errs.append(f"時事 {n['date']} {a.strip()}：內容要 3～5 句，現在 {len(story)} 句")
        out.append({"date": n["date"], "topic": n["topic"], "src": n["src"], "exp": a.strip(), "zh": b.strip(), "note": n["note"], "ex": [e.strip(), z.strip()], "story": story})
    out.sort(key=lambda x: x["date"])
    return out, errs


def main():
    words, errs = parse_words()
    news, e2 = parse_news()
    errs += e2
    if errs:
        print("詞彙空間有錯：", *errs, sep="\n  ")
        sys.exit(1)
    news = news[-NEWS_KEEP:]  # App 只留最近幾天的（news.txt 留著，避免重複寫同一則）
    data = {"decks": [{"id": a, "name": b, "desc": c, "kind": d} for a, b, c, d in DECKS], "words": words, "news": news}
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8")
    by = {d[0]: sum(1 for w in words if w["deck"] == d[0]) for d in DECKS}
    print(f"詞彙空間：{len(words)} 個字（" + "、".join(f"{d[1]} {by[d[0]]}" for d in DECKS) + f"），時事表達 {len(news)} 則")


if __name__ == "__main__":
    main()
