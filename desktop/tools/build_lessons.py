"""教學：把 tools/lessons_src/*.txt 轉成 renderer/lessons.json
格式：
  @cat 代號|分類名稱|圖示|說明
  === 代號|課名|圖示|程度
  第一段文字＝這課的簡介
  ## 小標題
  說明文字（可多行）
  - 清單項目
  > 英文例句 || 中文
  !: 小心歧義（有別的意思、容易誤會或冒犯人的用法；寫在小標題下）
  TIP: 小提醒
  Q: 題目 || *正確答案 || 錯的選項 || 錯的選項 || 解說
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORDER = ["learn", "talk", "job", "grammar", "phrasal", "confusing", "proverbs"]
SIMP = set("这们说过还会来时么样问题对开发东车长门间见现让认识请谢读学习听写语词汇")  # 常見簡體字（有就報錯）


def parse(text, fname):
    cat, lesson, point = None, None, None
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        where = f"{fname}:{n}"
        if not line.strip():
            continue
        if line.startswith("@cat "):
            cid, name, icon, desc = [x.strip() for x in line[5:].split("|", 3)]
            cat = {"id": cid, "name": name, "icon": icon, "desc": desc, "lessons": []}
        elif line.startswith("=== "):
            lid, title, icon, level = [x.strip() for x in line[4:].split("|", 3)]
            lesson = {"id": f"{cat['id']}-{lid}", "title": title, "icon": icon, "level": level, "intro": "", "points": [], "tip": "", "quiz": []}
            cat["lessons"].append(lesson)
            point = None
        elif line.startswith("## "):
            point = {"h": line[3:].strip(), "text": [], "list": [], "ex": [], "warn": []}
            lesson["points"].append(point)
        elif line.startswith("> "):
            en, zh = [x.strip() for x in line[2:].split("||", 1)]
            (point or lesson)["ex" if point else "intro_ex"].append([en, zh]) if point else lesson.setdefault("intro_ex", []).append([en, zh])
        elif line.startswith("- "):
            assert point, where
            point["list"].append(line[2:].strip())
        elif line.startswith("!:"):
            assert point, f"{where} !: 要寫在某個 ## 小標題下面"
            point["warn"].append(line[2:].strip())
        elif line.startswith("TIP:"):
            lesson["tip"] = line[4:].strip()
        elif line.startswith("Q:"):
            parts = [x.strip() for x in line[2:].split("||")]
            q, opts, why = parts[0], parts[1:-1], parts[-1]
            ans = [i for i, o in enumerate(opts) if o.startswith("*")]
            assert len(ans) == 1 and len(opts) >= 3, f"{where} 題目要有 3 個以上選項、剛好 1 個正確答案"
            lesson["quiz"].append({"q": q, "opts": [o.lstrip("*") for o in opts], "ans": ans[0], "why": why})
        else:
            assert lesson, where
            if point:
                point["text"].append(line.strip())
            else:
                lesson["intro"] += line.strip()
    return cat


def main():
    cats = {}
    for f in sorted((ROOT / "tools" / "lessons_src").glob("*.txt")):
        c = parse(f.read_text("utf-8"), f.name)
        cats[c["id"]] = c
    bad = []
    for c in cats.values():
        for l in c["lessons"]:
            s = json.dumps(l, ensure_ascii=False)
            if SIMP & set(s):
                bad.append((l["id"], "".join(sorted(SIMP & set(s)))))
            assert l["intro"] and l["points"] and l["quiz"], l["id"]
    if bad:
        print("⚠ 有簡體字：", bad)
        sys.exit(1)
    out = {"cats": [cats[k] for k in ORDER if k in cats] + [c for k, c in cats.items() if k not in ORDER]}
    # 不能有重複的課（同一個代號，或同樣的主題換個順序，例如 see-look-watch 和 look-see-watch）
    ids = [l["id"] for c in out["cats"] for l in c["lessons"]]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    topic = {}
    for i in ids:
        topic.setdefault("-".join(sorted(i.split("-", 1)[1].split("-"))), []).append(i)
    dup += [v for v in topic.values() if len(v) > 1 and len(set(v)) > 1]
    assert not dup, f"有重複的課：{dup}"
    (ROOT / "renderer" / "lessons.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print("教學：", "、".join(f"{c['name']} {len(c['lessons'])} 課" for c in out["cats"]), f"，共 {sum(len(c['lessons']) for c in out['cats'])} 課")


if __name__ == "__main__":
    main()
