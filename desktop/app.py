"""英文練習 — 主程式（執行：python app.py）"""
import json
import sys
import traceback
from pathlib import Path

from core.version import APP_NAME, VERSION

APP_TITLE = f"{APP_NAME} v{VERSION}"


def resource_dir():
    # 打包成 exe 後，檔案會在 PyInstaller 的暫存資料夾
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


# 一定是機器產生的中文（離線字典 ECDICT 是簡體、機器翻譯）→ 全部轉繁體
ALWAYS_TW = ("lookup_word", "lookup_offline", "search_words", "search_phrases", "offline_gloss", "translate_text", "translate_many",
             "paper_zh", "get_transcript", "save_transcript", "explain")
# 網路上找到的內容（詳解、範文、影片、Podcast 介紹）→ 看起來是簡體才轉
AUTO_TW = ("find_web_explanations", "find_youtube", "find_essays", "get_podcast", "load_school_explain")


def _wrap_traditional(api):
    from core import s2t

    import types

    def wrap(fn, conv):
        def inner(self, *a, **k):
            return conv(fn(*a, **k))
        inner.__name__ = fn.__name__
        return types.MethodType(inner, api)  # 要是 method，pywebview 才會把它交給畫面使用
    for name in ALWAYS_TW:
        setattr(api, name, wrap(getattr(api, name), s2t.deep))
    for name in AUTO_TW:
        setattr(api, name, wrap(getattr(api, name), s2t.deep_auto))


class Api:
    """介面（JavaScript）可以呼叫的功能。名稱以底線開頭的不會公開給介面。"""

    def __init__(self):
        from core.backend import Backend
        from core.net import Http

        self._window = None
        self._b = Backend(Http(), progress=self._progress)
        # 軟體裡的中文一律用繁體：背景載入簡轉繁對照表（第一次會下載），之後機器翻譯、離線字典的結果都轉成繁體
        import threading

        from core import s2t

        threading.Thread(target=s2t.ensure, args=(self._b.http, self._b.store.root / "opencc"), daemon=True).start()
        _wrap_traditional(self)

    def get_app_info(self):
        return {"name": APP_NAME, "version": VERSION}

    def _progress(self, msg):
        if self._window:
            try:
                self._window.evaluate_js(f"window.__progress && window.__progress({json.dumps(msg)})")
            except Exception:
                pass

    # 題庫
    def get_catalog(self):
        return self._b.get_catalog()

    def refresh_catalog(self):
        return self._b.refresh_catalog()

    def load_paper(self, pid):
        return self._b.load_paper(pid)

    def load_school_explain(self, pid):
        return self._b.load_school_explain(pid)

    def delete_paper(self, pid):
        return self._b.delete_paper(pid)

    def import_paper(self, opts):
        types = ("PDF 檔案 (*.pdf)",)
        import webview

        open_dialog = webview.FileDialog.OPEN if hasattr(webview, "FileDialog") else webview.OPEN_DIALOG
        paper = self._window.create_file_dialog(open_dialog, file_types=types)
        if not paper:
            return None
        answer = None
        if not (opts or {}).get("keyText"):
            answer = self._window.create_file_dialog(open_dialog, file_types=types)
            if not answer:
                return None
            answer = answer[0]
        return self._b.import_files(opts.get("title"), opts.get("exam"), opts.get("keyText"), paper[0], answer)

    # 備份（跟手機版同一種格式）
    def export_backup(self):
        import time

        import webview

        save = webview.FileDialog.SAVE if hasattr(webview, "FileDialog") else webview.SAVE_DIALOG
        name = "英文練習備份_" + time.strftime("%Y%m%d") + ".json"
        path = self._window.create_file_dialog(save, save_filename=name, file_types=("備份檔 (*.json)",))
        if not path:
            return None
        path = path if isinstance(path, str) else path[0]
        return self._b.export_backup(path)

    def backup_data(self):
        return self._b.backup_data()

    def import_backup_data(self, data):
        return self._b.import_backup_data(data)

    def import_backup(self):
        import webview

        open_dialog = webview.FileDialog.OPEN if hasattr(webview, "FileDialog") else webview.OPEN_DIALOG
        path = self._window.create_file_dialog(open_dialog, file_types=("備份檔 (*.json)", "所有檔案 (*.*)"))
        if not path:
            return None
        return self._b.import_backup(path[0])

    # 設定與 AI
    def get_settings(self):
        return self._b.get_settings()

    def set_settings(self, patch):
        return self._b.set_settings(patch)

    def test_ai(self, opts):
        return self._b.test_ai((opts or {}).get("apiKey"), (opts or {}).get("model"))

    def explain(self, pid, questions):
        return self._b.explain(pid, questions)

    def ai_answer_key(self, pid):
        return self._b.ai_answer_key(pid)

    def paper_zh(self, pid, units):
        return self._b.paper_zh(pid, units)

    def find_essays(self, pid, refresh=False):
        return self._b.find_essays(pid, refresh)

    def find_web_explanations(self, pid, refresh=False):
        return self._b.find_web_explanations(pid, refresh)

    def find_youtube(self, pid, refresh=False):
        return self._b.find_youtube(pid, refresh)

    # 錯題本與字典
    def get_wrongbook(self):
        return self._b.get_wrongbook()

    def add_wrong(self, items):
        return self._b.add_wrong(items)

    def update_wrong(self, key, patch):
        return self._b.update_wrong(key, patch)

    def delete_wrong(self, key):
        return self._b.delete_wrong(key)

    def get_vocab_state(self):
        return self._b.get_vocab_state()

    def get_v7k(self):
        return self._b.get_v7k()

    def save_v7k(self, data):
        return self._b.save_v7k(data)

    def set_vocab_state(self, word, patch):
        return self._b.set_vocab_state(word, patch)

    def lookup_word(self, word, refresh=False):
        return self._b.lookup_word(word, refresh)

    def lookup_offline(self, word):
        return self._b.lookup_offline(word)

    def search_words(self, q):
        return self._b.search_words(q)

    def podcast_feeds(self):
        return self._b.podcast_feeds()

    def add_podcast_feed(self, url, name=""):
        return self._b.add_podcast_feed(url, name)

    def asr_status(self):
        return self._b.asr_status()

    def asr_prepare(self):
        return self._b.asr_prepare()

    def asr_begin(self, rate=16000):
        return self._b.asr_begin(rate)

    def asr_feed(self, sid, b64):
        return self._b.asr_feed(sid, b64)

    def asr_end(self, sid):
        return self._b.asr_end(sid)

    def save_transcript(self, audio, en_lines, link=""):
        return self._b.save_transcript(audio, en_lines, link)

    def kv_get(self, name):
        return self._b.kv_get(name)

    def kv_set(self, name, value):
        return self._b.kv_set(name, value)

    def get_listen_script(self, pid):
        return self._b.get_listen_script(pid)

    def extend_transcript(self, audio, pre, post):
        return self._b.extend_transcript(audio, pre, post)

    def podcast_cache_info(self, audios):
        return self._b.podcast_cache_info(audios)

    def podcast_audio(self, url):
        return self._b.podcast_audio(url)

    def get_podcast(self, url, refresh=False):
        return self._b.get_podcast(url, refresh)

    def get_transcript(self, url, refresh=False, ep=None):
        return self._b.get_transcript(url, refresh, ep)

    def get_corpus(self):
        return self._b.get_corpus()

    def save_corpus_paper(self, pid, data):
        return self._b.save_corpus_paper(pid, data)

    def search_phrases(self, q):
        return self._b.search_phrases(q)

    def offline_gloss(self, words):
        return self._b.offline_gloss(words)

    def translate_text(self, text):
        return self._b.translate_text(text)

    def grammar_check(self, text, lang="en-US"):
        return self._b.grammar_check(text, lang)

    def translate_many(self, texts):
        return self._b.translate_many(texts)

    def add_custom_word(self, word):
        return self._b.add_custom_word(word)

    def get_all_progress(self):
        return self._b.get_all_progress()

    # 紀錄
    def get_history(self):
        return self._b.get_history()

    def add_history(self, rec):
        return self._b.add_history(rec)

    def delete_history(self, date):
        return self._b.delete_history(date)

    def clear_history(self):
        return self._b.clear_history()

    def clear_wrongbook(self):
        return self._b.clear_wrongbook()

    def clear_progress(self, pid=None):
        return self._b.clear_progress(pid)

    def clear_cache(self):
        return self._b.clear_cache()

    def get_progress(self, pid):
        return self._b.get_progress(pid)

    def save_progress(self, pid, state):
        return self._b.save_progress(pid, state)

    def open_external(self, url):
        return self._b.open_external(url)

    def set_fullscreen(self, on):
        """作答專注模式：整個視窗全螢幕"""
        w = self._window
        if not w:
            return False
        on = bool(on)
        if getattr(self, "_full", False) != on:
            w.toggle_fullscreen()
            self._full = on
        return on


def show_error(msg):
    """啟動失敗時跳出訊息視窗（pythonw 執行時看不到黑色視窗的錯誤）"""
    try:
        from core.storage import data_dir

        (data_dir() / "error.log").write_text(msg, "utf-8")
    except Exception:
        pass
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, msg[-1500:], f"{APP_TITLE} 無法啟動", 0x10)
    else:
        print(msg, file=sys.stderr)


def main():
    try:
        import webview
    except ImportError:
        show_error("缺少 pywebview 套件。請重新執行「一鍵安裝_Windows.bat」。")
        return
    api = Api()
    index = resource_dir() / "renderer" / "index.html"
    window = webview.create_window(APP_TITLE, str(index), js_api=api, width=1400, height=900, min_size=(1000, 640),
                                   background_color="#f6f4ef", text_select=True)  # pywebview 預設禁止反白，要打開才能選取文字翻譯
    api._window = window
    kwargs = {"http_server": True, "private_mode": False}
    if sys.platform == "win32":
        kwargs["gui"] = "edgechromium"  # 需要 Microsoft Edge WebView2；舊的 IE 核心無法顯示本軟體
    try:
        webview.start(**kwargs)
    except Exception as e:  # noqa: BLE001
        hint = ""
        if sys.platform == "win32" and ("WebView2" in str(e) or "edgechromium" in str(e).lower() or "clr" in str(e).lower()):
            hint = "\n\n請安裝 Microsoft Edge WebView2 Runtime：https://go.microsoft.com/fwlink/p/?LinkId=2124703"
        raise RuntimeError(f"{e}{hint}") from e


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001
        show_error(traceback.format_exc())
