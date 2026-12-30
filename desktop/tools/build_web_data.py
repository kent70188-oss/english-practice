"""手機網頁版的資料：先把考卷、聽力、Podcast、逐字稿、翻譯下載好，存成靜態檔案放上 GitHub。

用法：python tools/build_web_data.py <輸出資料夾> [--papers] [--podcasts] [--translate]
- 已經下載過的會跳過（可以每天重跑，只抓新的）。
- 只收官方公開的考試（心測中心、大考中心、技專校院招生委員會、警專），不收 ETS／劍橋等有版權的樣題。
- Podcast 音檔不複製：VOA（美國政府作品）以外的都在手機上直接從原網站串流。
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.backend import Backend  # noqa: E402
from core import gzjson, s2t  # noqa: E402
from core.podcast import clean  # noqa: E402
from core.net import Http  # noqa: E402
from core.storage import Store  # noqa: E402

OFFICIAL = {"cap", "bctest", "saa", "gsat", "ast", "tvet", "police", "listen", "listen_hs"}


def dump(path: Path, obj, tw=False):
    # 跟電腦版一樣：所有中文都轉成繁體。tw＝本來就是台灣的繁體（中文節目），只轉真的是簡體的，不然「雙面人」會變「雙麵人」
    obj = (s2t.deep_auto if tw else s2t.deep)(obj)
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
        # PDF 可能已經搬到音檔倉庫（2026-12-25），有 meta.json 就算下載過
        if ((d / "paper.pdf").exists() or (d / "meta.json").exists()) and pid in keep:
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
    # 考試網站暫時連不上時，清單會少掉一些考卷：已經下載好的舊考卷要留著，不能因此從網站消失
    have = {p["id"] for p in papers}
    lost = [p for pid, p in keep.items() if pid not in have and ((out / "papers" / pid / "paper.pdf").exists() or (out / "papers" / pid / "meta.json").exists())]
    if lost:
        log(f"  這次清單少了 {len(lost)} 份（考試網站可能暫時連不上），保留之前下載好的")
        papers += lost
    dump(out / "catalog.json", {"papers": papers, "errors": [], "updatedAt": time.strftime("%Y-%m-%d")})
    log(f"考卷 {len(papers)} 份")


def prune(out: Path, feeds):
    """節目從清單拿掉以後，留下的集數檔也刪掉（逐字稿留著，換回來不用重做）"""
    keep = {f["id"] for f in feeds}
    for p in (out / "podcast").glob("*.json"):
        d = load(p, {})
        if isinstance(d, dict) and isinstance(d.get("episodes"), list) and p.stem not in keep:
            p.unlink()


def build_podcasts(b, out: Path, log, per_feed=15, minutes=14):
    """每個節目：集數清單（音檔直接從原網站串流）＋最新幾集的逐字稿和中文翻譯
    先把所有節目的集數清單抓完（很快），再抓逐字稿（比較慢，有時間上限）；
    抓不到逐字稿的集數記在 notr.json，3 天內不再重試（交給 AI 語音辨識聽寫）"""
    import hashlib

    feeds = b.podcast_feeds()
    dump(out / "podcast" / "feeds.json", feeds)
    got_feeds = []
    silent = set(load(out / "podcast" / "silent.json", {}).get("silent", []))
    prune(out, feeds)
    for f in feeds:
        try:
            p = b.get_podcast(f["url"], True)
        except Exception as e:
            log(f"  ✗ {f['id']}：{e}")
            continue
        for e in p.get("episodes", []):
            if (e.get("audio") or "").startswith("http://"):
                e["audio"] = "https://" + e["audio"][7:]  # 手機網頁是 https，音檔也要 https
        p["episodes"] = clean(p.get("episodes", []), silent)
        dump(out / "podcast" / f"{f['id']}.json", p, f.get("group") == "zh")
        if f.get("group") != "zh":  # 中文節目不用逐字稿
            got_feeds.append((f, p))
        log(f"  ✓ {f['id']}：{len(p.get('episodes', []))} 集")
    notr_file = out / "podcast" / "notr.json"
    try:
        notr = json.loads(notr_file.read_text("utf-8"))
    except Exception:
        notr = {}
    today = time.time()
    notr = {k: v for k, v in notr.items() if today - v < 3 * 86400}
    deadline = today + minutes * 60
    n_tr = 0
    # 輪流抓：每個節目先抓最新一集，再抓第二新的……，時間到了每個節目都至少有最新幾集
    for rank in range(per_feed):
        if time.time() > deadline:
            log(f"逐字稿抓到時間上限，剩下的下次再抓")
            break
        for f, p in got_feeds:
            eps = p.get("episodes", [])
            if rank >= len(eps) or time.time() > deadline:
                continue
            e = eps[rank]
            key = hashlib.sha1((e.get("audio") or e.get("link") or "").encode()).hexdigest()[:16]
            dst = out / "podcast" / "tr" / f"{key}.json"
            if gzjson.exists(dst) or key in notr:
                continue
            try:
                tr = b.get_transcript(e.get("link", ""), False, e)
            except Exception:
                tr = None
            if tr and tr.get("lines"):
                gzjson.write(dst, s2t.deep(tr))
                n_tr += 1
            else:
                notr[key] = today
    dump(notr_file, notr)
    # 每個節目目前有哪幾集（短代號 → 節目名稱）：手機版打開時比對，告訴你新增了哪些集數
    eps = {}
    for f in feeds:
        try:
            p = json.loads((out / "podcast" / f"{f['id']}.json").read_text("utf-8"))
        except Exception:
            continue
        for e in p.get("episodes", []):
            k = hashlib.sha1((e.get("audio") or e.get("link") or "").encode()).hexdigest()[:8]
            eps[k] = f.get("name") or f["id"]
    dump(out / "podcast" / "updated.json", {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "newTranscripts": n_tr, "eps": eps})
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


_CJK = None


def clean_en(text):
    """考卷英文文章翻譯前先清掉 PDF 裡混進來的中文頁首、說明（例如「99年學測第2頁」「二、綜合測驗」），
    PDF 的粗體字會重複印好幾次，不清掉的話翻譯會出現「二、二二二、綜合測驗、、綜合測驗」這種亂碼"""
    import re

    global _CJK
    _CJK = _CJK or re.compile(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]")
    text = re.sub(r"-\s*\d+\s*-", " ", text or "")
    toks = text.split()
    cjk = [bool(_CJK.search(w)) for w in toks]
    words = []
    for i, w in enumerate(toks):
        if cjk[i]:
            continue
        # 夾在中文頁首中間的數字（第 2 頁、共 7 頁、1 5 分）也一起拿掉
        if re.fullmatch(r"[\d()（）.]+", w) and ((i and cjk[i - 1]) or (i + 1 < len(toks) and cjk[i + 1])):
            continue
        words.append(w)
    return re.sub(r"\s+", " ", " ".join(words)).strip()


def garbled(zh):
    """舊的翻譯裡有沒有 PDF 頁首重複的亂碼"""
    import re

    t = json.dumps(zh, ensure_ascii=False)
    # 只算中文字重複三次以上、重複的標點、頁首頁碼（底線空格「____」、數字「000」是正常內容，不算）
    return len(re.findall(r"([\u4e00-\u9fff])\1\1|（（|、、|第\s*\d+\s*頁|共\s*\d+\s*頁", t)) > 3


def ex_zh(b, out: Path, log, minutes=15):
    """7000 單字考古題例句的中文：事先翻好存在 v7000_zh.json（手機不用再連翻譯網站，沒網路也能看），
    再寫進 v7000_ex.json 每一句的第 3 欄。"""
    import re

    from core import translate

    start = time.time()
    exf, zf = out / "v7000_ex.json", out / "v7000_zh.json"
    ex, zh = gzjson.read(exf, {}), gzjson.read(zf, {})
    todo = sorted({e[1] for v in ex.values() for e in v if len(e) > 1 and e[1] not in zh})
    got = 0
    for i in range(0, len(todo), 20):
        if time.time() - start > minutes * 60:
            break
        part = todo[i:i + 20]
        try:
            res = translate.translate_lines(b.http, part, raise_error=True)
        except Exception as e:
            log(f"  例句翻譯被擋，下次再接著翻：{e}")
            break
        for en, z in zip(part, res):
            if z and re.search(r"[\u4e00-\u9fff]", z):
                zh[en] = z.strip()
                got += 1
        time.sleep(2)
    if got or zf.exists():
        gzjson.write(zf, s2t.deep(zh))
    for v in ex.values():
        for e in v:
            if len(e) > 1 and e[1] in zh:
                e[2:] = [zh[e[1]]]
    gzjson.write(exf, s2t.deep(ex))
    log(f"例句翻譯：這次 {got} 句，還剩 {len(todo) - got} 句")


def untranslated(l):
    """這一句還要翻嗎：沒有中文，或「中文」其實是英文原句（人名、縮寫這種短句不算；試過兩次還是英文就不再試）"""
    import re

    en, zh = l.get("en") or "", l.get("zh") or ""
    if not en:
        return False
    if not zh:
        return True
    return not re.search(r"[\u4e00-\u9fff]", zh) and len(re.findall(r"[a-z]{2,}", en)) >= 3 and l.get("zhTry", 0) < 2


def build_zh(b, out: Path, log, minutes=40):
    """整份考卷的中文翻譯（用題庫索引裡的文章和題目），還有逐字稿缺的中文。
    翻譯網站有次數限制：每次最多跑 minutes 分鐘，被擋就先停，下次接著翻。"""
    import re

    from core import translate

    start = time.time()
    ex_zh(b, out, log, min(15, minutes / 2))
    corpus = load(out / "corpus.json", {})
    done = 0
    for pid, c in corpus.items():
        dst = out / "papers" / pid / "zh.json"
        if not (out / "papers" / pid).exists():
            continue
        if dst.exists() and not garbled(load(dst, {})):
            continue
        if time.time() - start > minutes * 60:
            break
        units = [[f"p{i}", clean_en(p.get("text", ""))] for i, p in enumerate(c.get("passages") or [])]
        units += [[f"q{n}", clean_en(t)] for n, t in (c.get("questions") or {}).items()]
        # 至少要有 3 個英文字才翻（掃描版考卷的文字辨識會有一些雜訊）
        units = [u for u in units if len(re.findall(r"[A-Za-z]{3,}", u[1])) >= 3]
        if not units:
            continue
        try:
            zh = b.paper_zh(pid, units)
        except Exception as e:
            log(f"  翻譯被擋，下次再接著翻：{e}")
            break
        if len([v for v in zh.values() if v]) < len(units) * 0.8:  # 只翻到一部分：先不存，下次重翻
            log(f"  {pid} 只翻了 {len(zh)}/{len(units)}，下次再試")
            continue
        dump(dst, zh)
        done += 1
        log(f"  ✓ {pid} 翻好 {len(zh)} 段")
        time.sleep(3)
    left = sum(1 for pid in corpus if (out / "papers" / pid).exists() and not (out / "papers" / pid / "zh.json").exists())
    log(f"考卷翻譯：這次 {done} 份，還剩 {left} 份")
    # 逐字稿缺中文的補上
    fixed = 0
    # 聽力考卷的 AI 聽寫（papers/*/listen.json）也一起補中文
    for f in sorted((out / "papers").glob("*/listen.json")) + gzjson.files(out / "podcast" / "tr"):
        if time.time() - start > (minutes + 10) * 60:
            break
        tr = gzjson.read(f)
        lines = [l for t in (tr or {}).get("tracks", {}).values() for l in t.get("lines", [])] if "tracks" in (tr or {}) else (tr or {}).get("lines", [])
        miss = [l for l in lines if untranslated(l)]
        if not miss:
            continue
        try:
            zh = []
            for i in range(0, len(miss), 20):
                zh += translate.translate_lines(b.http, [re.sub(r"\s+", " ", l["en"]) for l in miss[i:i + 20]], raise_error=True)
                time.sleep(2)
        except Exception as e:
            log(f"  逐字稿翻譯被擋：{e}")
            break
        for l, z in zip(miss, zh):
            if z and not re.search(r"[\u4e00-\u9fff]", z):
                l["zhTry"] = l.get("zhTry", 0) + 1
            else:
                l.pop("zhTry", None)
            l["zh"] = z or l.get("zh", "")
        (gzjson.write if f.parent.name == "tr" else dump)(f, s2t.deep(tr))
        fixed += 1
    log(f"逐字稿補中文：{fixed} 集")


def main():
    out = Path(sys.argv[1]).resolve()
    args = set(sys.argv[2:]) or {"--papers", "--podcasts", "--zh"}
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
    if "--feeds" in args:  # 只重寫節目清單
        dump(out / "podcast" / "feeds.json", b.podcast_feeds())
    if "--podcasts" in args:
        build_podcasts(b, out, log, per_feed=int(os.environ.get("PER_FEED", "30")), minutes=int(os.environ.get("POD_MIN", "18")))
    if "--zh" in args:
        build_zh(b, out, log, int(next((a.split("=")[1] for a in args if a.startswith("--minutes=")), 40)))


if __name__ == "__main__":
    main()
