"""閱讀（VOA 短文）的文章標題翻成繁體中文 → data/podcast/titles-zh.json（{英文標題: 中文}）。
只翻還沒翻過的；已經不在清單上的刪掉。人工翻譯寫在 voa_titles_zh.txt（優先）。用法：python web_titles.py data"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.net import Http  # noqa: E402
from core.translate import translate_lines  # noqa: E402

FEEDS = ["voa-asitis", "voa-science", "voa-words", "voa-teacher"]  # 跟 app.js 的 READ_FEEDS 一樣
FIX = dict(l.split("\t", 1) for l in Path(__file__).with_name("voa_titles_zh.txt").read_text("utf-8").splitlines() if "\t" in l)


def clean(t):  # 標題後面的「 - March 14, 2025」跟日期重複，拿掉（app.js 的 rTitle 同一條規則）
    return re.sub(r"\s+-\s+\w+ \d{1,2},? \d{4}\s*$", "", t or "").strip()


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "data") / "podcast"
    path = root / "titles-zh.json"
    old = json.loads(path.read_text("utf-8")) if path.exists() else {}
    titles = []
    for f in FEEDS:
        p = root / f"{f}.json"
        if p.exists():
            titles += [clean(e.get("title")) for e in json.loads(p.read_text("utf-8")).get("episodes", [])]
    titles = [t for t in dict.fromkeys(titles) if t]
    if not titles:
        return print("沒有讀到文章，保留原來的")
    new = {t: FIX.get(t) or old.get(t, "") for t in titles}
    todo = [t for t in titles if not new[t]]
    for i in range(0, len(todo), 20):
        part = todo[i : i + 20]
        for t, z in zip(part, translate_lines(Http(), part)):
            new[t] = z or ""
    new = {t: z for t, z in new.items() if z}
    if new != old:
        path.write_text(json.dumps(new, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"文章標題 {len(titles)} 篇，有中文 {len(new)} 篇，這次翻 {len(todo)} 篇")


if __name__ == "__main__":
    main()
