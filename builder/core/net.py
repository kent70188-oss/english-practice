"""網路連線：使用作業系統的憑證（台灣政府網站常用 TWCA 憑證，Python 內建憑證清單有時不認得）"""
import requests

try:
    import truststore

    truststore.inject_into_ssl()
except Exception:  # 沒裝 truststore 也能用，只是少數網站可能出現憑證錯誤
    pass

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
)


class Response:
    """統一的回應格式，讓爬蟲可以接受真實或模擬的連線"""

    def __init__(self, status, headers, content):
        self.status = status
        self.headers = {k.lower(): v for k, v in (headers or {}).items()}
        self.content = content

    @property
    def ok(self):
        return 200 <= self.status < 300

    @property
    def text(self):
        return self.content.decode("utf-8", errors="replace")


class Http:
    def __init__(self, timeout=25):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": UA, "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8"})
        self.timeout = timeout

    def __call__(self, url, method="GET", headers=None, data=None, json=None, timeout=None):
        r = self.s.request(method, url, headers=headers, data=data, json=json, timeout=timeout or self.timeout, allow_redirects=True)
        return Response(r.status_code, dict(r.headers), r.content if method != "HEAD" else b"")
