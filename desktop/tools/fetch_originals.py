"""自譯用的中文原文：從古騰堡（公共領域）下載，切出要翻的那一卷，存在 desktop/tools/books_src/<書>/original.txt。

例行檢查的時候 Claude 照這份原文自己翻成英文（不看有版權的現代譯本），
譯好的每一回存成 books_src/<書>/<回>.txt，每行「英文 || 中文原文」。
已經下載過就不會再抓。GitHub 自動更新會跑這支。"""
import re
import sys
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "books_src"

# 書代號: (古騰堡編號, 開頭標記, 結尾標記)；標記是原文裡的字，結尾標記之前就停（None＝到書尾）
SOURCES = {
    "white-snake": (24141, "白娘子永鎮雷峰塔", "第二十九卷"),
    "shanhaijing": (25288, None, None),
    "journey-west": (23962, None, None),
}


def fetch(n):
    for url in (f"https://www.gutenberg.org/cache/epub/{n}/pg{n}.txt", f"https://www.gutenberg.org/files/{n}/{n}-0.txt"):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "english-practice-app (learning; contact via GitHub)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8-sig", errors="replace")
        except Exception as e:  # noqa: BLE001
            err = e
    raise RuntimeError(f"下載不到古騰堡 {n}：{err}")


def body(t):
    t = t.replace("\r\n", "\n")
    a = re.search(r"\*\*\* ?START OF.*?\*\*\*", t)
    b = re.search(r"\*\*\* ?END OF", t)
    return t[a.end() if a else 0:b.start() if b else len(t)].strip()


def cut(t, start, end):
    """找開頭標記：目錄裡也會出現，要選後面真的有內文（離結尾標記夠遠）的那一個"""
    if not start:
        return t
    for m in re.finditer(re.escape(start), t):
        j = t.find(end, m.end()) if end else len(t)
        j = len(t) if j < 0 else j
        if j - m.start() > 5000:
            # 往回找到這一卷的卷名那行開頭
            k = t.rfind("\n", 0, m.start()) + 1
            return t[k:j].strip()
    raise ValueError(f"找不到「{start}」的內文")


# 第二份原文（維基文庫）：古騰堡的中文本有不少 OCR 錯字，兩份對照校正後才翻
# 值是 (前綴, 關鍵字)：用前綴搜尋、挑標題含關鍵字的那頁；或是 [頁名, …]：照順序抓這幾頁接起來（第一個抓不到的頁名就換下一組）
SHJ = ["南山經", "西山經", "北山經", "東山經", "中山經", "海外南經", "海外西經", "海外北經", "海外東經",
       "海內南經", "海內西經", "海內北經", "海內東經", "大荒東經", "大荒南經", "大荒西經", "大荒北經", "海內經"]
WIKISOURCE = {
    "white-snake": ("警世通言/", ("二十八", "28")),
    "shanhaijing": [f"山海經/{x}" for x in SHJ],
    "tao-te-ching-new": ["道德經 (王弼本)"],
}


def ws_get(params):
    import json
    import urllib.parse
    url = "https://zh.wikisource.org/w/api.php?" + urllib.parse.urlencode({**params, "format": "json"})
    import time
    req = urllib.request.Request(url, headers={"User-Agent": "english-practice-app (learning; contact via GitHub)"})
    for k in range(4):  # 維基文庫連續抓太快會回 429：每次間隔 2 秒，被擋就等久一點再試
        time.sleep(2 + k * 10)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == 3:
                raise


def ws_page(title):
    data = ws_get({"action": "parse", "page": title, "prop": "wikitext", "variant": "zh-hant"})
    t = data["parse"]["wikitext"]["*"]
    t = re.sub(r"<ref[^>]*>.*?</ref>|<[^>]+>", "", t, flags=re.S)
    t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", t)
    return t.strip()


def ws_text(prefix, keys=None):
    if isinstance(prefix, list):
        parts = [f"## {t}\n" + ws_page(t) for t in prefix]
        return prefix[0], "\n\n".join(parts)
    pages = ws_get({"action": "query", "list": "prefixsearch", "pssearch": prefix, "pslimit": 100})["query"]["prefixsearch"]
    title = next((p["title"] for p in pages if any(k in p["title"] for k in keys)), None)
    if not title:
        raise ValueError(f"維基文庫找不到 {prefix}{keys}")
    return title, ws_page(title)


def main(only=None):
    for bid, (n, start, end) in SOURCES.items():
        if only and bid not in only:
            continue
        f = ROOT / bid / "original.txt"
        if f.exists():
            continue
        try:
            text = cut(body(fetch(n)), start, end)
        except Exception as e:  # noqa: BLE001
            print(f"{bid}：{e}", flush=True)
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text + "\n", "utf-8")
        print(f"{bid}：存了 {len(text)} 字", flush=True)
    for bid, spec in WIKISOURCE.items():
        prefix, keys = (spec, None) if isinstance(spec, list) else spec
        if only and bid not in only:
            continue
        f = ROOT / bid / "original_ws.txt"
        if f.exists():
            continue
        try:
            title, text = ws_text(prefix, keys)
        except Exception as e:  # noqa: BLE001
            print(f"{bid}（維基文庫）：{e}", flush=True)
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"# 維基文庫：{title}\n" + text + "\n", "utf-8")
        print(f"{bid}（維基文庫 {title}）：存了 {len(text)} 字", flush=True)


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
