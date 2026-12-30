"""手機版「離線使用」要下載的檔案清單 → data/offline.json（自動更新時重新產生）。
每一包：名稱、說明、檔案（相對 data/ 的路徑；有 base 的是相對 base）、每個檔案的大小、總大小。App 依清單一個一個存進手機。
例句語音、考卷聽力在音檔倉庫 english-practice-media，用那邊的 files.json 列清單。
用法：python web_offline_manifest.py data [--clean]　--clean：刪掉 data/media 裡音檔倉庫已經有的（一樣大小才刪）"""
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import gzjson  # noqa: E402

MEDIA = "https://kent70188-oss.github.io/english-practice-media/"
BASE = "../english-practice-media/"
PACKS = [
    ("core", "基本資料", "單字例句、題庫索引、節目清單等小檔案（建議一定要下載）", ["catalog.json", "corpus.json", "s2t.json", "s2t_fix.json", "v7000_ex.json*", "videos-yt.json", "videos-ted.json", "news.json", "exsay/index.json", "podcast/*.json", "podcast/titles/*.json"]),
    ("dict", "字典", "查單字、反白看解釋（沒網路也能查）", ["dict/*.json.gz"]),
    ("exsay", "例句 AI 語音", "考古題例句、教學例句、場景例句的整句發音", ["exsay/*.mp3"]),
    ("podcast-tr", "Podcast 和影片的逐字稿", "所有節目的英文逐字稿和中文翻譯（沒網路也能看，反白也能看到這句的翻譯）；音檔要在每一集按「下載到手機」", ["podcast/tr/*.json.gz"]),
    ("books", "經典小說", "閱讀頁的英文小說原文和中文翻譯（綠野仙蹤、愛麗絲夢遊仙境、福爾摩斯……）", ["books/*.json", "books/*/*.json", "books/*/*.json.gz"]),
    ("papers", "考卷", "所有考卷、答案、中文翻譯", ["papers/*/*"]),
    ("media", "考卷聽力", "剛加入的考卷聽力語音檔", ["media/**/*.mp3"]),
]


def moved(old):
    """音檔倉庫有哪些檔案 {路徑: 大小}；連不上就沿用上一次的清單，不能讓 App 以為檔案不見了"""
    try:
        with urllib.request.urlopen(MEDIA + "files.json", timeout=40) as r:
            d = json.loads(r.read())
        if len(d) > 5000:
            return d
    except Exception as e:  # noqa: BLE001
        print("音檔倉庫的清單讀不到，沿用上次的：", e)
    return {f: s for p in old.get("packs", []) if p.get("base") for f, s in zip(p["files"], p["sizes"])}


def main():
    data = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
    path = data / "offline.json"
    try:
        old = json.loads(path.read_text("utf-8"))
    except Exception:  # noqa: BLE001
        old = {}
    far = moved(old)
    if "--clean" in sys.argv and far:
        gone = [f for f in (data / "media").rglob("*.mp3") if far.get(f.relative_to(data).as_posix()) == f.stat().st_size]
        for f in gone:
            f.unlink()
        if gone:
            print(f"已經搬到音檔倉庫、從這裡拿掉：{len(gone)} 個")
    n = gzjson.pack(data / "podcast" / "tr")
    if n:
        print(f"逐字稿壓縮：{n} 集")
    out = {"packs": []}
    for pid, name, desc, globs in PACKS:
        files = sorted({p for g in globs for p in data.glob(g) if p.is_file() and p.name != "offline.json" and not p.name.startswith(".")})
        files = [p for p in files if p.relative_to(data).as_posix() not in far]
        if files:
            out["packs"].append({"id": pid, "name": name, "desc": desc, "files": [p.relative_to(data).as_posix() for p in files], "sizes": [p.stat().st_size for p in files], "bytes": sum(p.stat().st_size for p in files)})
    for p in out["packs"]:
        if p["id"] == "podcast-tr":  # 解開後的大小：App 用來認出手機裡以前存的、沒壓縮的同一份，不用重新下載
            p["raw"] = [gzjson.raw_size(data / f) for f in p["files"]]
    for pid, name, desc in (("wordsay", "單字發音", "單字、字典、片語的發音（同一個女聲）"), ("newssay", "今日時事語音", "最近幾天時事的整句發音，每天自動換新"), ("exsay", "例句 AI 語音", "考古題例句、教學例句、場景例句的整句發音"), ("media", "考卷聽力", "聽力測驗語音檔"), ("papers", "考卷 PDF", "考卷和答案的 PDF 檔（2026-12-25 搬到音檔倉庫）")):
        files = sorted(f for f in far if f.startswith(pid + "/"))
        if files:
            out["packs"].append({"id": pid + "2", "name": name, "desc": desc, "base": BASE, "files": files, "sizes": [far[f] for f in files], "bytes": sum(far[f] for f in files)})
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    for p in out["packs"]:
        print(f"{p['name']}：{len(p['files'])} 個檔案，{p['bytes'] / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
