"""手機版「離線使用」要下載的檔案清單 → data/offline.json（自動更新時重新產生）。
每一包：名稱、說明、檔案（相對 data/ 的路徑）、總大小。App 依清單一個一個存進手機。
用法：python web_offline_manifest.py data"""
import json
import sys
from pathlib import Path

PACKS = [
    ("core", "基本資料", "單字例句、題庫索引、節目清單等小檔案（建議一定要下載）", ["catalog.json", "corpus.json", "s2t.json", "v7000_ex.json*", "videos-yt.json", "news.json", "words/index.json", "exsay/index.json", "podcast/*.json", "podcast/titles/*.json"]),
    ("dict", "字典", "查單字、反白看解釋（沒網路也能查）", ["dict/*.json.gz"]),
    ("words", "單字真人發音", "單字測驗、字典的真人發音", ["words/*.mp3", "words/*.ogg", "words/*.m4a"]),
    ("exsay", "例句 AI 語音", "考古題例句、教學例句、場景例句的整句發音", ["exsay/*.mp3"]),
    ("podcast-tr", "Podcast 和影片的逐字稿", "所有節目的英文逐字稿和中文翻譯（沒網路也能看，反白也能看到這句的翻譯）；音檔要在每一集按「下載到手機」", ["podcast/tr/*.json"]),
    ("books", "經典小說", "閱讀頁的英文小說原文和中文翻譯（綠野仙蹤、愛麗絲夢遊仙境、福爾摩斯……）", ["books/*.json", "books/*/*.json", "books/*/*.json.gz"]),
    ("papers", "考卷和聽力測驗", "所有考卷、答案、中文翻譯和聽力測驗語音檔", ["papers/*/*", "media/**/*"]),
]


def main():
    data = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
    out = {"packs": []}
    for pid, name, desc, globs in PACKS:
        files = sorted({p for g in globs for p in data.glob(g) if p.is_file() and p.name != "offline.json" and not p.name.startswith(".")})
        out["packs"].append({"id": pid, "name": name, "desc": desc, "files": [str(p.relative_to(data)) for p in files], "sizes": [p.stat().st_size for p in files], "bytes": sum(p.stat().st_size for p in files)})
    (data / "offline.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    for p in out["packs"]:
        print(f"{p['name']}：{len(p['files'])} 個檔案，{p['bytes'] / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
