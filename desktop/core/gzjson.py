"""手機版網站的 JSON 壓縮檔（.json.gz）：內容不變、檔案小約七成（網站上限 1 GB）
App 端在 tools/bridge_web.js 的 getGz 解開。"""
import gzip
import json
from pathlib import Path


def gz_path(path):
    return Path(str(path) + ".gz")


def read(path, default=None):
    """path 是沒有 .gz 的名字；還有舊的未壓縮檔就先讀它（只有舊程式會寫，內容比較新）"""
    path = Path(path)
    for f in (path, gz_path(path)):
        try:
            b = f.read_bytes()
            return json.loads(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)
        except (OSError, ValueError):
            continue
    return default


def write(path, obj):
    path = Path(path)
    b = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    gz_path(path).write_bytes(gzip.compress(b, 9, mtime=0))  # mtime=0：內容一樣，檔案就一樣
    path.unlink(missing_ok=True)
