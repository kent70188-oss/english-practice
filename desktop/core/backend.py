"""介面呼叫的所有功能（與視窗程式分開，方便測試）"""
import base64
import os
import sys
import shutil
import time
import webbrowser
from pathlib import Path

import json
import re

from . import ai, dictionary, offline_dict, sources, translate, webexplain, youtube
from .storage import Store, get_secret, set_secret


def b64(data):
    return base64.b64encode(data).decode() if data else None


class Backend:
    def __init__(self, http, store=None, progress=None):
        self.http = http
        self.store = store or Store()
        self.progress = progress or (lambda msg: None)

    # ---------- 題庫 ----------
    def get_catalog(self):
        c = self.store.read("catalog.json", {"papers": [], "errors": [], "updatedAt": None})
        custom = self.store.read("custom.json", [])
        errors = c.get("errors", [])
        papers = [p for p in c.get("papers", []) if p.get("exam") != "cert"]  # 檢定樣題已拿掉
        return {**c, "errors": errors, "papers": custom + papers}

    def refresh_catalog(self):
        res = sources.crawl_all(self.http, self.progress)
        old = [p for p in self.store.read("catalog.json", {"papers": []}).get("papers", []) if p.get("exam") != "cert"]
        # 某一類這次抓不到（網路不穩），就保留上次的清單
        for exam, n in res["counts"].items():
            if n == 0:
                have = {p["id"] for p in res["papers"]}
                kept = [p for p in old if p.get("exam") == exam and p["id"] not in have]
                if kept:
                    res["papers"] += kept
                    res["errors"].append(f"{sources.EXAMS[exam]['short']}這次沒有連上，先保留上次找到的 {len(kept)} 份。")
        order = {"cap": 0, "bctest": 1, "saa": 2, "gsat": 3, "ast": 4, "tvet": 5, "police": 6, "cert": 7, "listen": 8, "listen_hs": 9, "listen_toefl": 10}
        res["papers"] = [p for p in res["papers"] if p.get("exam") != "cert"]
        res["papers"].sort(key=lambda p: (order.get(p["exam"], 10), -(p.get("year") or 0), p["id"]))
        self.progress("")
        self.store.write("catalog.json", res)
        return self.get_catalog()

    def _find(self, pid):
        for p in self.get_catalog()["papers"]:
            if p["id"] == pid:
                return p
        raise RuntimeError("找不到這份試題")

    def _download(self, url, dest: Path):
        if dest.exists() and dest.stat().st_size > 1000:
            return dest.read_bytes()
        r = self.http(url, timeout=60)
        if not r.ok:
            raise RuntimeError(f"下載失敗（HTTP {r.status}）：{url}")
        if not r.content.startswith(b"%PDF"):
            raise RuntimeError(f"下載的檔案不是 PDF，網站格式可能已變更：{url}")
        dest.write_bytes(r.content)
        return r.content

    def load_paper(self, pid):
        p = self._find(pid)
        d = self.store.paper_dir(pid)
        self.progress("下載試題中…")
        try:
            if p.get("custom"):
                paper = (d / "paper.pdf").read_bytes()
                answer = (d / "answer.pdf").read_bytes() if (d / "answer.pdf").exists() else None
            elif p.get("split"):
                paper, answer = self._load_split(p, d)
            else:
                paper = self._download(p["paperUrl"], d / "paper.pdf")
                answer = None
                if p.get("answerUrl"):
                    self.progress("下載答案中…")
                    answer = self._download(p["answerUrl"], d / "answer.pdf")
        finally:
            self.progress("")
        if p.get("audioUrl"):
            au = self._load_audio(p)
            p = {**p, "audio": au} if isinstance(au, list) else {**p, "audio": [], "audioError": au.get("error", "")}
            if p.get("listen") and not p["audio"] and not p.get("audioError"):
                p["audioError"] = "找不到這份試題的語音檔"
        return {
            "meta": p,
            "paper": b64(paper),
            "answer": b64(answer),
            "manualKey": self.store.read(f"papers/{pid}/answers.json", None),
            "explanations": self.store.read(f"papers/{pid}/explanations.json", {}),
            "youtube": self.store.read(f"papers/{pid}/youtube.json", None),
            "web": self.store.read(f"papers/{pid}/web.json", None),
        }

    AUDIO_EXT = (".mp3", ".m4a", ".wav", ".aac", ".ogg")

    @staticmethod
    def _zip_audio(data, prefix=""):
        """壓縮檔裡的所有音檔（壓縮檔裡面又包壓縮檔也會打開），回傳 [(路徑, 內容)]"""
        import io
        import zipfile

        out = []
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for n in z.namelist():
                low = n.lower()
                if low.startswith("__macosx") or "/." in n or n.endswith("/"):
                    continue
                if low.endswith(Backend.AUDIO_EXT):
                    out.append((prefix + n, z.read(n)))
                elif low.endswith(".zip"):
                    try:
                        out += Backend._zip_audio(z.read(n), prefix + n[:-4] + "/")
                    except Exception:
                        pass
        return sorted(out, key=lambda x: [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", x[0])])

    def _load_audio(self, p):
        """聽力語音檔：下載 mp3 或壓縮檔，解開後放到介面資料夾（renderer/media/<id>/），回傳可以播放的網址"""
        media = Path(__file__).resolve().parents[1] / "renderer" / "media" / p["id"]
        have = lambda: sorted(f for f in media.glob("*") if f.suffix.lower() in self.AUDIO_EXT)  # noqa: E731
        if media.exists() and have():
            return [f"media/{p['id']}/{f.name}" for f in have()]
        import hashlib

        d = self.store.paper_dir("audio-" + hashlib.sha1(p["audioUrl"].encode()).hexdigest()[:10])  # 同一個壓縮檔只下載一次
        self.progress("下載聽力語音檔中…（檔案比較大，請稍候）")
        try:
            url = p["audioUrl"]
            ext = ".zip" if url.lower().split("?")[0].endswith(".zip") else Path(url.split("?")[0]).suffix.lower() or ".mp3"
            dest = d / ("audio" + ext)
            if not (dest.exists() and dest.stat().st_size > 1000):
                r = self.http(url, timeout=300)
                if not r.ok:
                    raise RuntimeError(f"下載語音檔失敗（HTTP {r.status}）")
                dest.write_bytes(r.content)
            media.mkdir(parents=True, exist_ok=True)
            data = dest.read_bytes()
            if data[:2] == b"PK":
                files = self._zip_audio(data)
                # 托福練習卷的壓縮檔有各科的音檔：只留聽力（有分模組就只留這個模組）
                if p.get("split") == "toefl":
                    lis = [f for f in files if re.search(r"listen", f[0], re.I)] or files
                    m = p.get("module", 1)
                    mod = [f for f in lis if re.search(rf"(module|mod|m)[ _-]?{m}(?!\d)", f[0], re.I)]
                    files = mod or lis
                for i, (n, b) in enumerate(files, 1):
                    base = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(n).stem)[:60]
                    (media / f"{i:02d}_{base}{Path(n).suffix.lower()}").write_bytes(b)
                if not files:
                    raise RuntimeError("壓縮檔裡找不到音檔")
            else:
                shutil.copyfile(dest, media / ("01" + (ext if ext in self.AUDIO_EXT else ".mp3")))
        except Exception as e:
            # 音檔有問題時還是可以打開試卷，播放列會顯示原因；壞掉的下載檔刪掉，下次重新下載
            self.progress("")
            try:
                (d / "audio.zip").unlink(missing_ok=True)
                for f in d.glob("audio.*"):
                    f.unlink()
            except OSError:
                pass
            return {"error": str(e)}
        finally:
            self.progress("")
        return [f"media/{p['id']}/{f.name}" for f in have()]

    def _load_split(self, p, d):
        """警專：各科合併的 PDF → 只留英文科試題頁；答案從答案表讀出存成 answers.json"""
        from . import splitpdf

        split_file = d / "paper_en.pdf"
        key_file = f"papers/{p['id']}/answers.json"
        if split_file.exists() and self.store.read(key_file, None):
            return split_file.read_bytes(), None
        whole = self._download(p["paperUrl"], d / "paper_all.pdf")
        ans = None
        if p.get("answerUrl") and p["answerUrl"] != p["paperUrl"]:
            self.progress("下載答案中…")
            ans = self._download(p["answerUrl"], d / "answer_all.pdf")
        self.progress("挑出要作答的頁面…")
        if p.get("split") == "toeic":
            paper, key = splitpdf.split_toeic(whole)
        elif p.get("split") == "cambridge":
            paper, key = splitpdf.split_cambridge(whole, ans)
        elif p.get("split") == "toefl":
            paper, key = splitpdf.split_toefl_listening(whole, p.get("module", 1))
        else:
            paper, key = splitpdf.split_police(whole, ans, p.get("split") or "英文")
        split_file.write_bytes(paper)
        if len(key) >= (5 if p.get("split") in ("cambridge", "toefl") else 10):
            self.store.write(key_file, {str(k): v for k, v in key.items()})
            return paper, None
        # 讀不出答案表時，把答案檔交給介面再試一次
        return paper, ans

    def load_school_explain(self, pid):
        """學校網站的文字詳解 PDF（有的話）"""
        p = self._find(pid)
        if not p.get("explainUrl"):
            return None
        try:
            return b64(self._download(p["explainUrl"], self.store.paper_dir(pid) / "explain.pdf"))
        except Exception:
            return None

    def import_files(self, title, exam, key_text, paper_path, answer_path=None):
        pid = f"custom-{int(time.time() * 1000)}"
        d = self.store.paper_dir(pid)
        shutil.copyfile(paper_path, d / "paper.pdf")
        if answer_path:
            shutil.copyfile(answer_path, d / "answer.pdf")
        if key_text:
            self.store.write(f"papers/{pid}/answers.json", key_text)
        level = "senior" if exam in ("gsat", "ast", "tvet", "police", "cert") else "junior"
        meta = {"id": pid, "custom": True, "exam": exam or "other", "examName": "自行匯入", "level": level, "year": None,
                "title": title or Path(paper_path).stem, "minutes": 100 if level == "senior" else 60}
        custom = self.store.read("custom.json", [])
        self.store.write("custom.json", [meta] + custom)
        return meta

    def delete_paper(self, pid):
        self.store.write("custom.json", [p for p in self.store.read("custom.json", []) if p["id"] != pid])
        self.store.remove_paper(pid)
        return True

    # ---------- 設定與 AI ----------
    def _settings(self):
        s = self.store.read("settings.json", {})
        return {"apiKey": get_secret(self.store), "model": s.get("model") or ai.MODELS[0]["id"], "explainAll": bool(s.get("explainAll")),
                "theme": s.get("theme", "system"), "speechRate": float(s.get("speechRate", 0.8)), "voice": s.get("voice", ""), "color": s.get("color", "blue")}

    def get_settings(self):
        s = self._settings()
        k = s["apiKey"]
        return {"hasKey": bool(k), "keyPreview": (k[:10] + "…") if k else "", "model": s["model"], "explainAll": s["explainAll"], "models": ai.MODELS,
                "theme": s["theme"], "speechRate": s["speechRate"], "voice": s["voice"], "color": s["color"]}

    def set_settings(self, patch):
        s = self.store.read("settings.json", {})
        if "model" in patch:
            s["model"] = patch["model"]
        if "explainAll" in patch:
            s["explainAll"] = bool(patch["explainAll"])
        if patch.get("theme") in ("light", "dark", "system"):
            s["theme"] = patch["theme"]
        if patch.get("color") in ("blue", "teal", "green", "purple", "pink", "orange", "red", "gray"):
            s["color"] = patch["color"]
        if "speechRate" in patch:
            s["speechRate"] = max(0.4, min(1.5, float(patch["speechRate"])))
        if isinstance(patch.get("voice"), str):
            s["voice"] = patch["voice"][:200]
        self.store.write("settings.json", s)
        if patch.get("apiKey") is not None:
            set_secret(self.store, patch["apiKey"].strip())
        return True

    def test_ai(self, api_key=None, model=None):
        s = self._settings()
        return ai.test_key(self.http, api_key or s["apiKey"], model or s["model"])

    def explain(self, pid, questions):
        s = self._settings()
        if not s["apiKey"]:
            raise RuntimeError("尚未設定 AI 金鑰")
        p = self._find(pid)
        name = f"papers/{pid}/explanations.json"
        cache = self.store.read(name, {})
        todo = [q for q in questions if str(q["q"]) not in cache]
        if todo:
            try:
                pdf = (self.store.paper_dir(pid) / "paper.pdf").read_bytes()
                cache.update(ai.explain(self.http, s["apiKey"], s["model"], p["title"], pdf, todo, self.progress))
                self.store.write(name, cache)
            finally:
                self.progress("")
        return cache

    def ai_answer_key(self, pid):
        s = self._settings()
        ap = self.store.paper_dir(pid) / "answer.pdf"
        if not s["apiKey"] or not ap.exists():
            return None
        self.progress("用 AI 讀取答案表中…")
        try:
            key = ai.extract_answer_key(self.http, s["apiKey"], s["model"], ap.read_bytes(), self._find(pid)["exam"])
            self.store.write(f"papers/{pid}/answers.json", key)
            return key
        finally:
            self.progress("")

    # ---------- 網路詳解 ----------
    def paper_zh(self, pid, units):
        """整份考卷的中文翻譯：units = [[代號, 英文]]（文章、每一題）。翻過的存在 papers/<id>/zh.json，下次直接用"""
        name = f"papers/{pid}/zh.json"
        cache = self.store.read(name, {})
        todo = [(k, re.sub(r"\s+", " ", t or "").strip()) for k, t in units or []]
        todo = [(k, t) for k, t in todo if t and (cache.get(k) or {}).get("en") != t]
        if todo:
            # 長文章切成一句一句（每段最多約 450 字元）再翻，最後接回去
            pieces, owner = [], []
            for k, t in todo:
                buf = ""
                for sen in re.split(r"(?<=[.!?\"”])\s+(?=[A-Z(“\"])", t):
                    if buf and len(buf) + len(sen) > 450:
                        pieces.append(buf)
                        owner.append(k)
                        buf = ""
                    buf += (" " if buf else "") + sen
                if buf:
                    pieces.append(buf)
                    owner.append(k)
            zh = []
            for i in range(0, len(pieces), 20):
                self.progress(f"翻譯考卷…（{min(i + 20, len(pieces))}/{len(pieces)}）")
                try:
                    zh += translate.translate_lines(self.http, pieces[i:i + 20], raise_error=(i == 0))
                finally:
                    self.progress("")
            out = {}
            for k, z in zip(owner, zh):
                out[k] = out.get(k, "") + z
            for k, t in todo:
                if out.get(k):
                    cache[k] = {"en": t, "zh": out[k]}
            self.store.write(name, cache)
        return {k: v.get("zh", "") for k, v in cache.items()}

    def find_essays(self, pid, refresh=False):
        """作文參考範文（網路上的高分範文、大考中心樣卷），存起來下次直接用"""
        from . import essays

        name = f"papers/{pid}/essays.json"
        cached = self.store.read(name, None)
        if cached is not None and not refresh:
            return cached
        try:
            res = essays.find_essays(self.http, self._find(pid), self.progress)
        finally:
            self.progress("")
        self.store.write(name, res)
        return res

    def find_web_explanations(self, pid, refresh=False):
        name = f"papers/{pid}/web.json"
        cached = self.store.read(name, None)
        if cached and not refresh:
            return cached
        p = self._find(pid)
        try:
            res = webexplain.find_explanations(self.http, p, self.progress, extra_urls=[p.get("explainUrl")])
        finally:
            self.progress("")
        self.store.write(name, res)
        return res

    # ---------- YouTube ----------
    def find_youtube(self, pid, refresh=False):
        name = f"papers/{pid}/youtube.json"
        cached = self.store.read(name, None)
        if cached and not refresh:
            return cached
        try:
            res = youtube.find_explanations(self.http, self._find(pid), self.progress)
        finally:
            self.progress("")
        self.store.write(name, res)
        return res

    # ---------- 錯題本 ----------
    def get_wrongbook(self):
        return self.store.read("wrongbook.json", {})

    def add_wrong(self, items):
        """交卷後加入錯題；同一題再錯會累計次數。答對已在錯題本的題目，也會記錄一次「答對」。"""
        book = self.get_wrongbook()
        for it in items:
            key = f"{it['paperId']}#{it['q']}"
            old = book.get(key)
            if it.get("correct"):
                if old:
                    import datetime

                    old["streak"] = old.get("streak", 0) + 1
                    old["mastered"] = old["streak"] >= 4
                    gap = [1, 2, 4, 7, 15, 30][min(old["streak"] - 1, 5)]
                    old["due"] = (datetime.date.today() + datetime.timedelta(days=gap)).isoformat()
                continue
            if old:
                old.update({k: v for k, v in it.items() if k not in ("addedAt",)})
                old["wrongCount"] = old.get("wrongCount", 1) + 1
                old["streak"] = 0
                old["mastered"] = False
                old["due"] = it.get("lastWrong")
            else:
                book[key] = {**it, "key": key, "wrongCount": 1, "streak": 0, "mastered": False, "due": it.get("lastWrong")}
        self.store.write("wrongbook.json", book)
        return book

    def update_wrong(self, key, patch):
        book = self.get_wrongbook()
        if key in book:
            book[key].update(patch)
            self.store.write("wrongbook.json", book)
        return book.get(key)

    def delete_wrong(self, key):
        book = self.get_wrongbook()
        book.pop(key, None)
        self.store.write("wrongbook.json", book)
        return True

    # 7000 單字測驗的進度（遺忘曲線排程）
    def get_v7k(self):
        return self.store.read("v7000.json", {})

    def save_v7k(self, data):
        self.store.write("v7000.json", data if isinstance(data, dict) else {})
        return True

    def get_vocab_state(self):
        return self.store.read("vocab.json", {})

    def set_vocab_state(self, word, patch):
        v = self.get_vocab_state()
        v.setdefault(word, {}).update(patch)
        self.store.write("vocab.json", v)
        return v[word]

    # ---------- 字典 ----------
    def lookup_word(self, word, refresh=False):
        w = dictionary.clean_word(word)
        name = "dict/" + re.sub(r"[^a-z0-9\-]", "_", w.replace(" ", "-")) + ".json"
        cached = self.store.read(name, None)
        # 字典資料會自動更新：存超過 30 天就重新上網查一次（查不到時沿用舊的）
        ts = cached.get("fetchedAt") if cached else None
        fresh = isinstance(ts, (int, float)) and time.time() - ts < 30 * 86400
        if cached and not refresh and "zh" in cached and fresh:
            return cached
        self.progress(f"查字典：{w}")
        try:
            res = dictionary.lookup(self.http, w)
        except Exception:
            if cached:
                return cached
            raise
        finally:
            self.progress("")
        res["fetchedAt"] = time.time()
        self.store.write(name, res)
        return res

    def lookup_offline(self, word):
        return offline_dict.lookup(word)

    def search_words(self, q):
        return offline_dict.search_words(q)

    # ---------- 英語 Podcast（公開的 RSS） ----------
    def podcast_feeds(self):
        from . import podcast

        return podcast.FEEDS + self.store.read("podcast_custom.json", [])

    def add_podcast_feed(self, url, name=""):
        feeds = self.store.read("podcast_custom.json", [])
        res = self.get_podcast(url, True)
        feeds.append({"id": "custom-%d" % int(time.time()), "group": "general", "name": name or res.get("title") or url, "level": "自己加的", "url": url})
        self.store.write("podcast_custom.json", feeds)
        return feeds[-1]

    # ---------- 逐字稿自動校正（離線語音辨識找出每個字的時間） ----------
    def asr_status(self):
        from . import asr
        return asr.status(self.store.root)

    def asr_prepare(self):
        from . import asr
        try:
            asr.install_pkg(self.progress)
            asr.install_model(self.http, self.store.root, self.progress)
        finally:
            self.progress("")
        return asr.status(self.store.root)

    def asr_begin(self, rate=16000):
        from . import asr
        return asr.begin(self.store.root, rate)

    def asr_feed(self, sid, b64):
        from . import asr
        return asr.feed(sid, b64)

    def asr_end(self, sid):
        from . import asr
        return asr.end(sid)

    def podcast_audio(self, url):
        """把 Podcast 這一集的音檔存到介面資料夾，讓逐字稿可以分析音檔裡的停頓來對時（最多保留 20 集）"""
        import hashlib

        folder = Path(__file__).resolve().parents[1] / "renderer" / "media" / "podcast"
        folder.mkdir(parents=True, exist_ok=True)
        f = folder / (hashlib.sha1(url.encode()).hexdigest()[:16] + ".mp3")
        if not f.exists() or f.stat().st_size < 1000:
            r = self.http(url, timeout=90)
            if not r.ok or len(r.content) < 1000:
                raise RuntimeError(f"下載音檔失敗（HTTP {r.status}）")
            tmp = f.with_suffix(".part")
            tmp.write_bytes(r.content)
            os.replace(tmp, f)
            olds = sorted(folder.glob("*.mp3"), key=lambda x: x.stat().st_mtime)
            for o in olds[:-150]:
                try:
                    o.unlink()
                except OSError:
                    pass
        return f"media/podcast/{f.name}"

    def get_podcast(self, url, refresh=False):
        import hashlib

        from . import podcast

        name = "podcast/" + hashlib.sha1(url.encode()).hexdigest()[:16] + ".json"
        cached = self.store.read(name, None)
        if cached and not refresh and time.time() - cached.get("fetchedAt", 0) < 6 * 3600:
            return cached
        try:
            spec = url
            if url.startswith("itunes"):
                # 第一次：用 Apple Podcasts 的公開查詢找到 RSS 網址，記下來
                known = self.store.read("podcast/resolved.json", {})
                url = known.get(spec) or podcast.resolve_url(self.http, spec)
                if known.get(spec) != url:
                    known[spec] = url
                    self.store.write("podcast/resolved.json", known)
            r = self.http(url, timeout=20)
            if not r.ok:
                raise RuntimeError(f"HTTP {r.status}")
            res = podcast.parse_rss(r.text, podcast.skip_of(spec), podcast.keep_of(spec), podcast.only_of(spec))
        except Exception as e:
            if cached:
                return cached
            raise RuntimeError(f"讀不到這個 Podcast：{e}")
        res["fetchedAt"] = time.time()
        res["url"] = url
        res["spec"] = spec
        self.store.write(name, res)
        return res

    def kv_get(self, name):
        """小筆資料（例如聽到哪裡），檔名 kv-名稱.json（跟手機版 localStorage 的 ep-kv-名稱 對應，會一起備份）"""
        return self.store.read("kv-" + re.sub(r"[^\w-]", "_", name) + ".json", None)

    def kv_set(self, name, value):
        self.store.write("kv-" + re.sub(r"[^\w-]", "_", name) + ".json", value)
        return True

    def get_listen_script(self, pid):
        """聽力考卷的 AI 聽寫和中文（手機版網站每 2 小時自動更新產生），下載後存起來，一天更新一次"""
        import time
        import urllib.parse

        name = "listen/" + re.sub(r"[^\w.-]", "_", pid) + ".json"
        cur = self.store.read(name, None)
        if cur and time.time() - cur.get("_at", 0) < 86400 and cur.get("tracks"):
            return cur
        url = "https://kent70188-oss.github.io/english-practice/data/papers/" + urllib.parse.quote(pid) + "/listen.json"
        try:
            r = self.http(url, timeout=30)
            if r.ok:
                d = json.loads(r.content.decode("utf-8"))
                d["_at"] = time.time()
                self.store.write(name, d)
                return d
        except Exception:
            pass
        return cur

    def get_transcript(self, url, refresh=False, ep=None):
        """Podcast 某一集的逐字稿＋中文翻譯（存起來，下次直接用）。
        依序試：說明文字裡的網址 → BBC 用日期推的單集網址 → 節目網頁 → 網路搜尋標題"""
        import hashlib

        from . import podcast, transcript, webexplain
        from . import translate as tr

        ep = ep or {}
        key = ep.get("audio") or url
        name = "podcast/tr-" + hashlib.sha1(key.encode()).hexdigest()[:16] + ".json"
        cached = self.store.read(name, None)
        if cached and cached.get("source") != "asr" and ep.get("title"):
            en0 = [l.get("en", "") for l in cached.get("lines", [])]
            if transcript.looks_like_code(en0) or not transcript.relevant(en0, ep["title"]):
                cached = None  # 之前抓錯的網頁（不是這一集的內容），重新找
        if cached and not refresh:
            # 之前有句子沒翻成中文（例如當時翻譯網站連不上）→ 補翻
            miss = [i for i, l in enumerate(cached.get("lines", [])) if l.get("en") and not l.get("zh")]
            if miss:
                self.progress("翻譯逐字稿…")
                try:
                    for k in range(0, len(miss), 25):
                        part = miss[k:k + 25]
                        zh = tr.translate_lines(self.http, [cached["lines"][i]["en"] for i in part], raise_error=(k == 0))
                        for i, z in zip(part, zh):
                            cached["lines"][i]["zh"] = z
                finally:
                    self.progress("")
                self.store.write(name, cached)
            return cached
        tried = set()

        def attempt(u, strict, need_rel=False):
            if not u or u in tried or len(tried) >= 16:
                return None
            tried.add(u)
            try:
                r = self.http(u, timeout=15)
                if not r.ok:
                    return None
                if strict and not transcript.has_marker(r.text):
                    return None
                en = transcript.extract(r.text)
                if len(en) < (8 if strict else 3) or transcript.looks_like_code(en):
                    return None
                if need_rel and not transcript.relevant(en, ep.get("title", "")):
                    return None
                return en
            except Exception:
                return None

        self.progress("讀取逐字稿…")
        try:
            found, page = None, url
            cands = [(u, True) for u in ep.get("pages") or []]
            cands += [(u, True) for u in podcast.guess_pages(ep.get("feed"), ep.get("date"))]
            cands += [(url, False)]
            for u, strict in cands:
                found = attempt(u, strict, need_rel=not strict)
                if found:
                    page = u
                    break
            if not found and ep.get("title"):
                self.progress("在網路上找逐字稿…")
                try:
                    hits = webexplain.search(self.http, f'"{ep["title"]}" transcript')
                except Exception:
                    hits = []
                links = [h.get("url") if isinstance(h, dict) else h for h in hits]
                links.sort(key=lambda u: 0 if "bbc.co.uk/learningenglish" in (u or "") else 1)
                for u in links[:4]:
                    found = attempt(u, True, need_rel=True)
                    if found:
                        page = u
                        break
            if not found:
                raise RuntimeError("NO_TRANSCRIPT:網路上沒有這一集公開的逐字稿")
            self.progress("翻譯逐字稿…")
            zh = []
            for i in range(0, len(found), 25):
                zh += tr.translate_lines(self.http, found[i:i + 25])
        finally:
            self.progress("")
        res = {"url": page, "source": "page", "lines": [{"en": a, "zh": b} for a, b in zip(found, zh)]}
        self.store.write(name, res)
        return res

    def save_transcript(self, audio, en_lines, link=""):
        """用語音辨識產生的逐字稿：翻成中文後存起來（和網頁逐字稿放在同一個地方）"""
        import hashlib

        from . import translate as tr

        en = [re.sub(r"\s+", " ", t).strip() for t in en_lines]
        name = "podcast/tr-" + hashlib.sha1(audio.encode()).hexdigest()[:16] + ".json"
        self.progress("翻譯逐字稿…")
        try:
            zh = []
            for i in range(0, len(en), 25):
                zh += tr.translate_lines(self.http, en[i:i + 25])
        finally:
            self.progress("")
        res = {"url": link, "source": "asr", "lines": [{"en": a, "zh": b} for a, b in zip(en, zh)]}
        self.store.write(name, res)
        return res

    def extend_transcript(self, audio, pre, post):
        """逐字稿沒寫到的片頭、片尾（語音辨識聽到的話）：翻成中文後補在逐字稿前面、後面"""
        import hashlib

        from . import translate as tr

        name = "podcast/tr-" + hashlib.sha1(audio.encode()).hexdigest()[:16] + ".json"
        cur = self.store.read(name, None)
        if not cur or not cur.get("lines"):
            raise RuntimeError("找不到這一集的逐字稿")
        lines = [l for l in cur["lines"] if not l.get("intro") and not l.get("outro")]
        pre = [re.sub(r"\s+", " ", t).strip() for t in pre or [] if t.strip()]
        post = [re.sub(r"\s+", " ", t).strip() for t in post or [] if t.strip()]
        try:
            zh = tr.translate_lines(self.http, pre + post) if pre or post else []
        except Exception:
            zh = []
        zh += [""] * (len(pre) + len(post) - len(zh))
        cur["lines"] = ([{"en": a, "zh": zh[i], "intro": True} for i, a in enumerate(pre)] + lines
                        + [{"en": a, "zh": zh[len(pre) + i], "outro": True} for i, a in enumerate(post)])
        self.store.write(name, cur)
        return cur

    def podcast_cache_info(self, audios):
        """每一集已經下載了什麼：{音檔網址: {tr: "page"/"asr"/"", local: 本機音檔網址}}"""
        import hashlib

        folder = Path(__file__).resolve().parents[1] / "renderer" / "media" / "podcast"
        out = {}
        for a in audios or []:
            h = hashlib.sha1(a.encode()).hexdigest()[:16]
            c = self.store.read("podcast/tr-" + h + ".json", None)
            f = folder / (h + ".mp3")
            out[a] = {"tr": (c.get("source") or "page") if c and c.get("lines") else "", "local": f"media/podcast/{f.name}" if f.exists() and f.stat().st_size > 1000 else ""}
        return out

    # ---------- 題庫索引（掃描所有考卷的文字，查單字出現在哪一題） ----------
    # ---------- 備份：跟手機版同一種格式，電腦和手機可以互相匯入 ----------
    SYNC = ("history", "progress", "wrongbook", "vocab", "v7000", "settings", "translations", "kv-listen", "kv-lessons", "kv-path")

    def backup_data(self):
        """手機版備份格式：{"app", "version", "at", "ls": {"ep-名稱": JSON 字串}, "files": []}"""
        import time

        ls = {}
        for k in self.SYNC:
            v = self.store.read(k + ".json", None)
            if v is None:
                continue
            if k == "settings":
                v = {x: y for x, y in v.items() if x not in ("apiKey", "model")}  # AI 金鑰不放進備份
            ls["ep-" + k] = json.dumps(v, ensure_ascii=False)
        return {"app": "english-practice", "version": 1, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "ls": ls, "files": []}

    def export_backup(self, path):
        Path(path).write_text(json.dumps(self.backup_data(), ensure_ascii=False), "utf-8")
        return str(path)

    def import_backup(self, path):
        """匯入手機（或另一台電腦）的備份檔，取代這台電腦的紀錄；匯入前先把目前的紀錄另存一份"""
        return self.import_backup_data(json.loads(Path(path).read_text("utf-8")))

    def import_backup_data(self, data):
        """用備份內容（手機版備份格式）還原；雲端還原也用這個"""
        import time

        if data.get("app") != "english-practice" or not isinstance(data.get("ls"), dict):
            raise RuntimeError("這不是「英文練習」的備份檔")
        safe = "backups/匯入前_" + time.strftime("%Y%m%d_%H%M%S") + ".json"
        self.store.write(safe, self.backup_data())
        n = 0
        for k, v in data["ls"].items():
            name = k[3:] if k.startswith("ep-") else None
            if name not in self.SYNC:
                continue
            try:
                obj = json.loads(v) if isinstance(v, str) else v
            except Exception:
                continue
            if name == "settings":
                cur = self.store.read("settings.json", {})
                obj = {**cur, **{x: y for x, y in obj.items() if x not in ("apiKey", "model")}}
            self.store.write(name + ".json", obj)
            n += 1
        return {"items": n, "saved": str(self.store.root / safe)}

    def get_corpus(self):
        c = self.store.read("corpus.json", {})
        # 掃描版考卷（PDF 只有圖片、讀不到字）：用手機版網站文字辨識（OCR）好的內容補上
        for pid, d in self._site_ocr().items():
            cur = c.get(pid)
            if not cur or not (cur.get("passages") or cur.get("questions")):
                c[pid] = d
        return c

    def _site_ocr(self):
        import time

        cache = self.store.read("site-ocr.json", None)
        if cache and time.time() - cache.get("_at", 0) < 86400:
            return cache.get("items", {})
        items = (cache or {}).get("items", {})
        try:
            r = self.http("https://kent70188-oss.github.io/english-practice/data/corpus.json", timeout=60)
            if r.ok:
                items = {k: v for k, v in json.loads(r.content.decode("utf-8")).items() if v.get("ocr")}
        except Exception:
            pass
        self.store.write("site-ocr.json", {"_at": time.time(), "items": items})
        return items

    def save_corpus_paper(self, pid, data):
        with self.store.lock:
            c = self.store.read("corpus.json", {})
            c[pid] = data
            self.store.write("corpus.json", c)
        return True

    def search_phrases(self, q):
        return offline_dict.search_phrases(q)

    def offline_gloss(self, words):
        return {w: offline_dict.short_gloss(w) for w in (words or [])[:500]}

    def _save_translations(self, new):
        """把新翻好的句子存進快取；存不進去也不影響翻譯結果"""
        if not new:
            return
        try:
            with self.store.lock:
                cache = self.store.read("translations.json", {})
                cache.update(new)
                if len(cache) > 3000:
                    cache = dict(list(cache.items())[-2000:])
                self.store.write("translations.json", cache)
        except Exception:
            pass

    def grammar_check(self, text, lang="en-US"):
        """句子／作文批改：送到 LanguageTool 免費服務檢查文法、拼字、時態（要有網路）"""
        text = (text or "")[:3000]
        if not text.strip():
            return {"matches": []}
        r = self.http("https://api.languagetool.org/v2/check", method="POST",
                      data={"text": text, "language": lang if lang in ("en-US", "en-AU", "en-GB") else "en-US", "motherTongue": "zh-TW"})
        r.raise_for_status()
        return r.json()

    def translate_text(self, text):
        """整段翻譯（反白句子時使用），結果會存起來"""
        text = re.sub(r"\s+", " ", text or "").strip()[:2000]
        if not text:
            return ""
        cache = self.store.read("translations.json", {})
        if text in cache:
            return cache[text]
        zh = translate.translate(self.http, text)
        if zh:
            self._save_translations({text: zh})
        return zh

    def translate_many(self, texts):
        """一次翻譯很多句（錯題列表用）：沒翻過的合併成幾次連線，回傳 {原句: 中文}"""
        texts = [re.sub(r"\s+", " ", t or "").strip()[:600] for t in texts or []]
        cache = self.store.read("translations.json", {})
        out = {t: cache[t] for t in texts if t in cache}
        todo = list(dict.fromkeys(t for t in texts if t and t not in out))
        new, err = {}, None
        for i in range(0, len(todo), 20):
            part = todo[i:i + 20]
            try:
                zh = translate.translate_lines(self.http, part, raise_error=True)
            except Exception as e:
                err, zh = e, []
            for a, b in zip(part, zh):
                if b:
                    new[a] = b
        self._save_translations(new)
        out.update(new)
        if todo and not new and err:
            raise RuntimeError(f"翻譯失敗：{err}")
        return out

    def add_custom_word(self, word):
        w = dictionary.clean_word(word)
        if not w:
            raise RuntimeError("請選一個英文單字")
        import datetime

        return self.set_vocab_state(w, {"custom": True, "addedAt": datetime.datetime.now().isoformat()})

    def get_all_progress(self):
        return self.store.read("progress.json", {})

    # ---------- 紀錄 ----------
    def get_history(self):
        return self.store.read("history.json", [])

    def add_history(self, rec):
        self.store.write("history.json", ([rec] + self.get_history())[:500])
        return True

    def delete_history(self, date):
        self.store.write("history.json", [h for h in self.get_history() if h.get("date") != date])
        return True

    def clear_history(self):
        self.store.write("history.json", [])
        return True

    def clear_wrongbook(self):
        self.store.write("wrongbook.json", {})
        self.store.write("vocab.json", {})
        return True

    def clear_progress(self, pid=None):
        if pid:
            return self.save_progress(pid, None)
        self.store.write("progress.json", {})
        return True

    def clear_cache(self):
        """刪除下載的試卷、詳解與字典快取（自行匯入的試卷保留）"""
        import shutil

        custom = {p["id"] for p in self.store.read("custom.json", [])}
        root = self.store.path("papers")
        if root.exists():
            for d in root.iterdir():
                if d.name not in custom:
                    shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(self.store.path("dict"), ignore_errors=True)
        return True

    def get_progress(self, pid):
        return self.store.read("progress.json", {}).get(pid)

    def save_progress(self, pid, state):
        allp = self.store.read("progress.json", {})
        if state:
            allp[pid] = state
        else:
            allp.pop(pid, None)
        self.store.write("progress.json", allp)
        return True

    def open_external(self, url):
        if str(url).startswith(("http://", "https://")):
            webbrowser.open(url)
        elif url == "ms-settings:speech" and sys.platform == "win32":
            os.startfile(url)  # 開啟 Windows「語音」設定，可以新增英文語音
        return True
