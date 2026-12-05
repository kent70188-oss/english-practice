"""情境對話練習：tools/dialogs_src.txt → renderer/dialogs.json"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIMP = set("这说时们会对过还没问题让给们请吗为于发经实现点从当间东车门见长开关单")


def main():
    out, cur = [], None
    for ln in (ROOT / "tools" / "dialogs_src.txt").read_text("utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        if ln.startswith("=== "):
            i, t, ic, who = [x.strip() for x in ln[4:].split("|")]
            cur = {"id": i, "title": t, "icon": ic, "who": who, "intro": "", "steps": []}
            out.append(cur)
        elif ln.startswith("O:"):
            en, zh = [x.strip() for x in ln[2:].split("||")]
            cur["steps"].append({"t": "o", "en": en, "zh": zh})
        elif ln.startswith("R:"):
            p = [x.strip() for x in ln[2:].split("||")]
            assert p[0].startswith("*") and len(p) == 5, ln
            cur["steps"].append({"t": "r", "en": p[0][1:].strip(), "zh": p[1], "wrong": p[2:4], "why": p[4]})
        else:
            cur["intro"] = ln
    bad = [c for d in out for s in d["steps"] for c in (s["zh"] + s.get("why", "")) if c in SIMP]
    assert not bad, f"有簡體字：{set(bad)}"
    (ROOT / "renderer" / "dialogs.json").write_text(json.dumps({"dialogs": out}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"情境對話 {len(out)} 個，回答題 {sum(1 for d in out for s in d['steps'] if s['t'] == 'r')} 題")


if __name__ == "__main__":
    main()
