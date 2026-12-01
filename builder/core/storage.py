"""本機資料：題庫清單、下載快取、作答進度、成績、設定"""
import json
import os
import shutil
import sys
import threading
import time
from pathlib import Path

APP_NAME = "英文歷屆考題"  # 資料夾和密碼管理員用的名稱：軟體改名「英文練習」後仍沿用，成績、錯題才不會不見


def data_dir():
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    d = base / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


class Store:
    def __init__(self, root=None):
        self.root = Path(root) if root else data_dir()
        self.root.mkdir(parents=True, exist_ok=True)
        # 好幾個動作同時存檔（例如一次翻譯很多句）時要排隊，不然 Windows 會出現「檔案正在使用中」
        self.lock = threading.RLock()

    def path(self, *parts):
        return self.root.joinpath(*parts)

    def read(self, name, default):
        with self.lock:
            p = self.path(name)
            for i in range(4):
                try:
                    return json.loads(p.read_text("utf-8"))
                except FileNotFoundError:
                    return default
                except PermissionError:  # 防毒或備份程式正在讀這個檔案，稍等再試
                    time.sleep(0.05 * (i + 1))
                except Exception:
                    return default
            return default

    def write(self, name, obj):
        with self.lock:
            p = self.path(name)
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_name(f"{p.name}.{os.getpid()}.{threading.get_ident()}.tmp")
            tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), "utf-8")
            for i in range(6):
                try:
                    os.replace(tmp, p)
                    return
                except PermissionError:
                    if i == 5:
                        raise
                    time.sleep(0.05 * (i + 1))

    def paper_dir(self, pid):
        d = self.path("papers", pid)
        d.mkdir(parents=True, exist_ok=True)
        return d

    def remove_paper(self, pid):
        shutil.rmtree(self.path("papers", pid), ignore_errors=True)


# API 金鑰：優先存到系統的認證管理員（Windows 認證管理員 / macOS 鑰匙圈）
def get_secret(store):
    try:
        import keyring

        v = keyring.get_password(APP_NAME, "anthropic")
        if v:
            return v
    except Exception:
        pass
    return store.read("secret.json", {}).get("k", "")


def set_secret(store, value):
    try:
        import keyring

        if value:
            keyring.set_password(APP_NAME, "anthropic", value)
        else:
            try:
                keyring.delete_password(APP_NAME, "anthropic")
            except Exception:
                pass
        store.write("secret.json", {})
        return
    except Exception:
        store.write("secret.json", {"k": value})
