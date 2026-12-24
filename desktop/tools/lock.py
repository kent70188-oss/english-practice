"""把建好的手機版上鎖（build_web.py 有 tools/web_lock.txt 時自動呼叫）。
web_lock.txt 是使用者在自己手機上產生的鎖：裡面有公鑰（這裡用來上鎖）和「用密碼加密過的私鑰」。這裡沒有密碼，也打不開。
加密檔格式：EPE1 + 內容代號 8 + 臨時公鑰 65 + iv 12 + AES-256-GCM（gzip 過的內容）；金鑰＝SHA-256(ECDH 共同秘密 + 臨時公鑰)
用法：python tools/lock.py setpage <資料夾>（產生設定密碼頁）"""
import base64
import gzip
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK_FILE = Path(os.environ.get("EP_LOCK_FILE") or HERE / "web_lock.txt")
OPEN = {"manifest.json", "v7000.json"}  # 不用鎖的 json：自動更新要讀 v7000.json（公開的字表）


def lock_text():
    t = LOCK_FILE.read_text("utf-8").strip() if LOCK_FILE.exists() else ""
    if t:
        u = _raw(t)
        assert t.startswith("EPLOCK1.") and len(u) == 142 and u[0] == 1 and u[77] == 4, "web_lock.txt 不完整"
    return t


def _raw(t):
    s = t.split(".")[1]
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def seal(data, lock, tag):
    from cryptography.hazmat.primitives import serialization as ser
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), _raw(lock)[77:])
    eph = ec.generate_private_key(ec.SECP256R1())
    ep = eph.public_key().public_bytes(ser.Encoding.X962, ser.PublicFormat.UncompressedPoint)
    iv = os.urandom(12)
    key = hashlib.sha256(eph.exchange(ec.ECDH(), pub) + ep).digest()
    return b"EPE1" + tag + ep + iv + AESGCM(key).encrypt(iv, gzip.compress(data, 9, mtime=0), None)


def page(kind):
    h = (HERE / "web_lock.html").read_text("utf-8")
    show = '<label class="c"><input type="checkbox" id="show" />顯示密碼</label>'
    if kind == "open":
        head = '<meta name="apple-mobile-web-app-capable" content="yes" /><meta name="apple-mobile-web-app-title" content="英文練習" /><link rel="manifest" href="manifest.json" /><link rel="apple-touch-icon" href="icon-180.png" />'
        body = f'<h1>英文練習</h1><p>這是私人的 App，需要密碼。每支手機只要輸入一次。</p><form hidden><label class="f">密碼<input class="pw" id="pw" type="password" autocomplete="current-password" autocapitalize="off" spellcheck="false" /></label>{show}<button id="go">打開</button></form>'
    else:
        head = ""
        body = ('<h1>設定 App 密碼</h1><p>密碼只留在這支手機，不會傳出去，也不會存起來。請先記在安全的地方（例如手機的「密碼」App）。</p>'
                '<form><label class="f">新密碼（至少 12 個字）<input class="pw" id="pw" type="password" autocomplete="new-password" autocapitalize="off" spellcheck="false" /></label>'
                '<label class="f">再輸入一次<input class="pw" id="pw2" type="password" autocomplete="new-password" autocapitalize="off" spellcheck="false" /></label>'
                f'{show}<button id="go">產生鎖</button></form>'
                '<section id="done" hidden><h2>完成，請複製下面這段</h2><p>把它貼到跟 Claude 的對話裡。這段不是密碼，看到的人沒有密碼也打不開。</p><textarea id="out" readonly aria-label="鎖的內容"></textarea><button type="button" id="copy">複製</button><p id="copied" role="status"></p></section>')
    return h.replace("__PAGE__", kind).replace("__HEAD__", head).replace("__BODY__", body)


def lock_js(lock):
    return (HERE / "web_lock.js").read_text("utf-8").replace("__LOCK__", lock)


def lock_dir(out, root, lock, shell_body):
    """out：剛建好、沒上鎖的版本；root：倉庫根目錄（內容沒變的加密檔沿用，手機才不用重新下載）。回傳 (sw-shell 編號, 加密的 json 清單)"""
    fp = hashlib.sha1(lock.encode()).digest()

    def tag(b):
        return hashlib.sha1(fp + b).digest()[:8]

    def enc(b, old):
        t = tag(b)
        return old if old and old[:12] == b"EPE1" + t else seal(b, lock, t)

    shell_body = shell_body.encode()
    names = list(json.loads(shell_body))
    prev = b""
    try:
        t = (root / "sw-shell.js").read_text("utf-8")
        prev = base64.b64decode(json.loads(t[t.index("{"): t.rindex("}") + 1])["e"])
    except (OSError, ValueError, KeyError):
        pass
    blob = enc(shell_body, prev)
    sid = hashlib.sha1(blob).hexdigest()[:10]
    (out / "sw-shell.js").write_text("self.SHELL = " + json.dumps({"id": sid, "n": names, "e": base64.b64encode(blob).decode()}, ensure_ascii=False) + ";\n", "utf-8")
    jsons = []
    for p in sorted(out.iterdir()):
        if not p.is_file():
            continue
        if p.suffix == ".json" and p.name not in OPEN:
            old = root / (p.name + ".enc")
            (out / (p.name + ".enc")).write_bytes(enc(p.read_bytes(), old.read_bytes() if old.exists() else b""))
            jsons.append(p.name)
            p.unlink()
        elif p.suffix in (".js", ".css") and p.name not in ("sw.js", "sw-shell.js", "sw-reg.js"):
            p.unlink()
    (out / "index.html").write_text(page("open"), "utf-8")
    (out / "lock.js").write_text(lock_js(lock), "utf-8")
    return sid, jsons


if __name__ == "__main__" and sys.argv[1:2] == ["setpage"]:
    d = Path(sys.argv[2])
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(page("set"), "utf-8")
    (d / "lock.js").write_text(lock_js(""), "utf-8")
    print("ok", d)
