"""手機網頁版的資料：先把考卷、聽力、Podcast、逐字稿、翻譯下載好，存成靜態檔案放上 GitHub。

用法：python tools/build_web_data.py <輸出資料夾> [--papers] [--podcasts] [--translate]
- 已經下載過的會跳過（可以每天重跑，只抓新的）。
- 只收官方公開的考試（心測中心、大考中心、技專校院招生委員會、警專），不收 ETS／劍橋等有版權的樣題。
- Podcast 音檔不複製：VOA（美國政府作品）以外的都在手機上直接從原網站串流。
"""
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.backend import Backend  # noqa: E402
from core.net import Http  # noqa: E402
from core.storage import Store  # noqa: E402

OFFICIAL = {"cap", "bctest", "gsat", "ast", "tvet", "police", "listen", "listen_hs"}


def dump(path: Path, obj):
    from core import s2t

    obj = s2t.deep(obj)  # 跟電腦版一樣：所有中文都轉成繁體
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def build_papers(b, out: Path, log):
    old = load(out / "catalog.json", {"papers": []})
    try:
        cat = b.refresh_catalog()
    except Exception as e:  # 連不上就用上次的清單
        log(f"清單更新失敗：{e}")
        cat = old
    keep = {p["id"]: p for p in old.get("papers", []) if p.get("web")}
    papers = []
    for p in cat["papers"]:
        if p.get("exam") not in OFFICIAL:
            continue
        pid = p["id"]
        d = out / "papers" / pid
        if (d / "paper.pdf").exists() and pid in keep:
            papers.append(keep[pid])
            continue
        try:
            r = b.load_paper(pid)
        except Exception as e:
            log(f"  ✗ {pid}：{e}")
            if pid in keep:
                papers.append(keep[pid])
            continue
        import base64

        d.mkdir(parents=True, exist_ok=True)
        (d / "paper.pdf").write_bytes(base64.b64decode(r["paper"]))
        if r.get("answer"):
            (d / "answer.pdf").write_bytes(base64.b64decode(r["answer"]))
        meta = dict(r["meta"])
        audio = []
        for i, a in enumerate(meta.get("audio") or []):
            src = Path(b.media_root) / a.split("/", 1)[1]
            dst = out / "media" / a.split("/", 1)[1]
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            audio.append(a)
        meta["audio"] = audio
        dump(d / "meta.json", {"meta": meta, "manualKey": r.get("manualKey"), "hasAnswer": bool(r.get("answer"))})
        papers.append({**p, "web": True})
        log(f"  ✓ {pid}（{(d / 'paper.pdf').stat().st_size // 1024} KB，音檔 {len(audio)} 個）")
    dump(out / "catalog.json", {"papers": papers, "errors": [], "updatedAt": time.strftime("%Y-%m-%d")})
    log(f"考卷 {len(papers)} 份")


def build_podcasts(b, out: Path, log, per_feed=15):
    """每個節目：集數清單（音檔直接從原網站串流）＋最新幾集的逐字稿和中文翻譯"""
    import hashlib

    feeds = b.podcast_feeds()
    dump(out / "podcast" / "feeds.json", feeds)
    n_tr = 0
    for f in feeds:
        try:
            p = b.get_podcast(f["url"], True)
        except Exception as e:
            log(f"  ✗ {f['id']}：{e}")
            continue
        for e in p.get("episodes", []):
            if (e.get("audio") or "").startswith("http://"):
                e["audio"] = "https://" + e["audio"][7:]  # 手機網頁是 https，音檔也要 https
        dump(out / "podcast" / f"{f['id']}.json", p)
        got = 0
        for e in p.get("episodes", [])[:per_feed]:
            key = hashlib.sha1((e.get("audio") or e.get("link") or "").encode()).hexdigest()[:16]
            dst = out / "podcast" / "tr" / f"{key}.json"
            if dst.exists():
                got += 1
                continue
            try:
                tr = b.get_transcript(e.get("link", ""), False, e)
            except Exception:
                tr = None
            if tr and tr.get("lines"):
                dump(dst, tr)
                got += 1
                n_tr += 1
        log(f"  ✓ {f['id']}：{len(p.get('episodes', []))} 集，逐字稿 {got} 集")
    log(f"新增逐字稿 {n_tr} 集")


def export_extra(b, out: Path, log):
    """題庫索引（每份考卷的文字，查單字出現在哪一題）和已經翻好的整份考卷中文"""
    ids = {p["id"] for p in load(out / "catalog.json", {"papers": []})["papers"]}
    corpus = {k: v for k, v in b.get_corpus().items() if k in ids}
    old = load(out / "corpus.json", {})
    dump(out / "corpus.json", {**old, **corpus})
    n = 0
    for pid in ids:
        zh = b.store.read(f"papers/{pid}/zh.json", None)
        if zh:
            dump(out / "papers" / pid / "zh.json", {k: v.get("zh", "") for k, v in zh.items()})
            n += 1
    log(f"題庫索引 {len(corpus)} 份，中文翻譯 {n} 份")


def main():
    out = Path(sys.argv[1]).resolve()
    args = set(sys.argv[2:]) or {"--papers", "--podcasts", "--translate"}
    store = Store(out.parent / (out.name + "-cache"))
    b = Backend(Http(), store, lambda m: None)
    from core import s2t

    s2t.ensure(b.http, store.root / "opencc")
    b.media_root = Path(__file__).resolve().parents[1] / "renderer" / "media"
    log = lambda m: print(m, flush=True)  # noqa: E731
    if "--papers" in args:
        build_papers(b, out, log)
    if "--papers" in args or "--extra" in args:
        export_extra(b, out, log)
    if "--podcasts" in args:
        build_podcasts(b, out, log)


if __name__ == "__main__":
    main()
