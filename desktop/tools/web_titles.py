"""標題翻成繁體中文：閱讀（VOA 短文）→ data/podcast/titles-zh.json；聽力、影片每個節目 → data/podcast/titles/<節目>.json（{英文標題: 中文}）。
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

HTTP = Http()


def clean(t):  # 標題後面的「 - March 14, 2025」跟日期重複，拿掉（app.js 的 rTitle 同一條規則）
    return re.sub(r"\s+-\s+\w+ \d{1,2},? \d{4}\s*$", "", t or "").strip()


SERIES = [(r"English in a Minute", "一分鐘英語"), (r"English @ the Movies", "看電影學英語"), (r"The English We Speak", "道地英語"),
          (r"Everyday Grammar(?: TV| Video)?", "日常文法"), (r"The Global Story", "全球故事"), (r"The Happy Pod", "好消息")]


def polish(en, zh):
    """機器翻譯常見的毛病：#407 變成「第407章」、固定單元名稱每次翻得不一樣、引號和空格"""
    if en.startswith("Word Up: "):
        return "人物訪談：" + en[9:]  # 後面都是人名，不翻
    n = re.match(r"^(#?\d+)\b", en)
    if n:
        zh = re.sub(r"^第\s*" + n[1].lstrip("#") + r"\s*[章集]\s*", n[1] + " ", zh)
    for pat, name in SERIES:
        if re.match(pat + r"\s*:", en, re.I) and re.match(r"^[^：:]{2,24}[：:]", zh):
            zh = name + "：" + re.split(r"[：:]", zh, maxsplit=1)[1].strip()
    zh = re.sub(r"“([^”]*)”", r"「\1」", zh).replace("過山車", "雲霄飛車").replace("快樂豆莢", "好消息")
    zh = re.sub(r"\[(\d+)\D\]", r"[\1]", zh)
    return re.sub(r"([，。：；？！])\s+", r"\1", re.sub(r"\s*\|\s*", "｜", zh)).strip()


def titles_of(path):
    eps = json.loads(path.read_text("utf-8")).get("episodes", []) if path.exists() else []
    return [t for t in dict.fromkeys(clean(e.get("title")) for e in eps) if t]


def update(path, titles, label):
    """只翻還沒翻過的，翻好 20 個就存一次（時間到被停掉也不會白翻）"""
    if not titles:
        return 0
    old = json.loads(path.read_text("utf-8")) if path.exists() else {}
    new = {t: FIX.get(t) or polish(t, old.get(t, "")) for t in titles}
    todo = [t for t in titles if not new[t]]

    def save():
        got = {t: z for t, z in new.items() if z}
        if got and got != old:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(got, ensure_ascii=False, separators=(",", ":")), "utf-8")
        return len(got)

    for i in range(0, len(todo), 20):
        part = todo[i : i + 20]
        for t, z in zip(part, translate_lines(HTTP, part)):
            new[t] = polish(t, z) if z and re.search(r"[\u4e00-\u9fff]", z) else ""  # 沒有中文字的不算翻好，下次再試
        save()
    n = save()
    if todo:
        print(f"{label}：{len(titles)} 個標題，有中文 {n} 個，這次翻 {len(todo)} 個", flush=True)
    return len(titles) - n


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "data") / "podcast"
    update(root / "titles-zh.json", list(dict.fromkeys(t for f in FEEDS for t in titles_of(root / f"{f}.json"))), "閱讀文章")
    left = 0
    for f in json.loads((root / "feeds.json").read_text("utf-8")):
        if f["id"] not in FEEDS:
            left += update(root / "titles" / f"{f['id']}.json", titles_of(root / f"{f['id']}.json"), f["id"])
    print(f"聽力、影片還沒有中文的標題：{left} 個")


if __name__ == "__main__":
    main()
