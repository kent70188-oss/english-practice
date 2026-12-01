"""準備手機版資料用：在本機開一個網頁伺服器，介面（renderer）照常執行，api 呼叫轉給真正的 Python 後端。
用法：python tools/prebuild_server.py <資料快取資料夾> [port]"""
import base64
import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.backend import Backend  # noqa: E402
from core.net import Http  # noqa: E402
from core.storage import Store  # noqa: E402

from core import s2t  # noqa: E402

B = Backend(Http(), Store(sys.argv[1]), lambda m: None)
s2t.ensure(B.http, B.store.root / "opencc")


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT / "renderer"), **k)

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        try:
            res = {"ok": s2t.deep(getattr(B, body["fn"])(*body.get("args", [])))}
        except Exception as e:
            res = {"err": str(e)}
        data = json.dumps(res, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2]) if len(sys.argv) > 2 else 8799), H).serve_forever()
