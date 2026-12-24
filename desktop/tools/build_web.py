"""做手機網頁版：renderer 複製一份，換成網頁版的資料連接（bridge_web.js），加上手機排版。
用法：python tools/build_web.py <輸出資料夾> [--plain]（資料 data/ 由 build_web_data.py 另外產生）
有 tools/web_lock.txt（使用者的密碼鎖）時，建出來的程式是加密的，只能拿來上傳；測試用 --plain 建沒上鎖的，絕對不要上傳 --plain 的版本"""
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.version import VERSION  # noqa: E402

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
for item in out.iterdir():  # 上次建的（可能是另一種：有鎖／沒鎖）先清掉，data 和其他資料夾不動
    if item.is_file() and item.suffix in (".js", ".css", ".json", ".enc", ".html"):
        item.unlink()
for item in (ROOT / "renderer").iterdir():
    if item.name in ("media",):
        continue
    dst = out / item.name
    if item.is_dir():
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(item, dst)
    else:
        shutil.copyfile(item, dst)
import time as _t
stamp = _t.strftime("%m/%d %H:%M", _t.localtime(_t.time() + 8 * 3600 - (-_t.timezone if _t.localtime().tm_isdst == 0 else -_t.altzone)))  # 台灣時間
(out / "bridge.js").write_text((ROOT / "tools" / "bridge_web.js").read_text("utf-8"), "utf-8")
shutil.copyfile(ROOT / "tools" / "web.css", out / "web.css")
shutil.copyfile(ROOT / "tools" / "web_sw.js", out / "sw.js")
shutil.copyfile(ROOT / "tools" / "web.js", out / "web.js")

h = (out / "index.html").read_text("utf-8")
h = h.replace('<html lang="zh-Hant">', '<html lang="zh-Hant" class="web">', 1)
h = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*/>', '''<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <meta http-equiv="Content-Security-Policy"
    content="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https:; font-src 'self' data:; worker-src 'self' blob:; connect-src 'self' data: blob: https:  https://api.github.com https://translate.googleapis.com https://api.mymemory.translated.net https://api.dictionaryapi.dev; frame-src https://www.youtube-nocookie.com; media-src 'self' data: blob: https: http:" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-title" content="英文練習" />
  <meta name="theme-color" content="#0f6cbd" />
  <link rel="manifest" href="manifest.json" />
  <link rel="apple-touch-icon" href="icon-180.png" />''', h, count=1, flags=re.S)
h = h.replace('<link rel="stylesheet" href="styles.css" />', '<link rel="stylesheet" href="styles.css" />\n  <link rel="stylesheet" href="web.css" />', 1)
h = h.replace("跟隨 Windows", "跟隨手機")
# 匯入 PDF：手機上直接在視窗裡選檔案（存在這支手機，不會上傳）
h = h.replace('<p class="muted">適合學校段考、模擬考。接著會請你選擇試題 PDF，再選答案 PDF；也可以直接在下面輸入答案。</p>',
              '<p class="muted">適合學校段考、模擬考、補習班或出版社的試卷。檔案只存在這支手機裡，不會上傳。PDF 裡的字可以選取的（電子檔）最好用；掃描檔要先做文字辨識才能直接點選項作答。</p>'
              '\n      <label>試卷 PDF<input type="file" id="imp-file" accept="application/pdf,.pdf" /></label>'
              '\n      <label>答案 PDF（選填，或在下面直接輸入答案）<input type="file" id="imp-ans" accept="application/pdf,.pdf" /></label>', 1)
h = h.replace('<button class="btn accent" value="ok">選擇檔案</button>', '<button class="btn accent" value="ok">匯入</button>', 1)
h = re.sub(r"<p>試題來源：.*?</p>", "<p>試題來源：心測中心（會考）、大考中心（學測、指考、高中英聽）、技專校院招生委員會聯合會（統測）、臺灣警察專科學校（警專）。7000 單字：大考中心《高中英文參考詞彙表》（111 學年度起適用），著作權屬大考中心，僅供非營利使用；KK 音標由卡內基美隆大學 CMU Pronouncing Dictionary（BSD 授權）轉換。Podcast 音檔從各節目官方網站串流，逐字稿來自節目網頁，中文為機器翻譯。內建離線字典來自 ECDICT（MIT 授權），繁體轉換使用 OpenCC（Apache-2.0）。版權屬於原作者，僅供個人練習。</p>", h, count=1, flags=re.S)
h = h.replace('<script type="module" src="app.js"></script>', '''<script type="module" src="app.js"></script>
  <script type="module" src="web.js"></script>''')
h = h.replace('<title>', '<meta name="color-scheme" content="light dark" />\n  <style>html{background:#f3f3f3}html[data-theme=dark]{background:#1c1c1c}</style>\n  <script src="sw-reg.js"></script>\n  <title>', 1)  # 最先載入：才不會漏掉使用者剛打開就按的那一下
(out / "index.html").write_text(h, "utf-8")
# 手機上沒有滑鼠：說明文字改成用手指
for name in ("app.js", "pop.js", "words.js", "wrong.js"):
    f = out / name
    t = f.read_text("utf-8")
    t = t.replace("直接用滑鼠點卷子上的選項", "直接用手指點卷子上的選項").replace("用滑鼠反白句子", "用手指反白句子").replace("用滑鼠反白一句話", "用手指反白一句話").replace("滑鼠", "手指")
    t = t.replace("跟隨 Windows", "跟隨手機")
    if name == "app.js":
        t = t.replace("這台電腦沒有英文語音，唸出來可能會有中文口音。請按右邊「新增英文語音」，在 Windows 設定裡加入「English (United States)」。",
                      "這支手機沒有找到英文語音，唸出來可能會有中文口音。iPhone 可以到「設定 → 輔助使用 → 朗讀內容 → 聲音 → 英文」下載英文語音。")
        t = t.replace("`這台電腦有 ${list.length} 個英文聲音。想要更多，可以到 Windows 設定新增。`",
                      "`這支手機有 ${list.length} 個英文聲音。iPhone 想要更多，可以到「設定 → 輔助使用 → 朗讀內容 → 聲音」下載。`")
        t = t.replace("、托福官方練習卷聽力（試題、語音檔和答案）", "")
        t = t.replace("沒有逐字稿的集數可以用語音辨識產生。", "沒有逐字稿的集數，AI 會自動聽寫並對好每個字的時間。")
    f.write_text(t, "utf-8")

(out / "manifest.json").write_text(json.dumps({
    "name": "英文練習", "short_name": "英文練習", "start_url": "./", "display": "standalone", "background_color": "#ffffff", "theme_color": "#0f6cbd",
    "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"}],
}, ensure_ascii=False), "utf-8")
try:
    from PIL import Image

    ico = Image.open(ROOT / "icon.ico")
    ico.size = max(ico.ico.sizes())
    big = ico.convert("RGBA")
    for s in (180, 192, 512):
        bg = Image.new("RGBA", (s, s), (255, 255, 255, 255))
        im = big.resize((s, s), Image.LANCZOS)
        bg.alpha_composite(im)
        bg.convert("RGB").save(out / f"icon-{s}.png")
except Exception as e:  # 沒有圖示也能用
    print("圖示：", e)
(out / "sw-reg.js").write_text((ROOT / "tools" / "web_swreg.js").read_text("utf-8"), "utf-8")
(out / ".nojekyll").write_text("")
shutil.copyfile(ROOT / "tools" / "web_offline.js", out / "web_offline.js")
shutil.copyfile(ROOT / "tools" / "web_snap.js", out / "web_snap.js")
# 離線：App 本身的所有檔案（data 以外）安裝時就存進手機；檔案內容變了就換新的快取名稱
import hashlib as _h, json as _j
import lock as _lk
_lock, _locked = "" if "--plain" in sys.argv else _lk.lock_text(), []
_files = sorted(str(p.relative_to(out)).replace("\\", "/") for p in out.rglob("*") if p.is_file() and p.parts[len(out.parts)] not in ("data",) and p.name not in ("sw.js", "sw-shell.js", ".nojekyll") and p.suffix != ".map")
_files = ["./"] + _files
# 版本：3.9.第幾版。內容有變才加 1；上一版的號碼記在倉庫根目錄的 sw.js 最後一行（重複建置不會一直加）
_core = _h.sha1(b"".join((out / f).read_bytes() for f in _files[1:]) + _lock.encode()).hexdigest()[:10]
_old = "".join((ROOT.parent / f).read_text("utf-8") for f in ("sw.js", "bridge.js") if (ROOT.parent / f).exists())
_m = re.search(r"const VERSION = '\d+\.\d+\.(\d+)（手機版 ([^）]*) 更新）'; // (\w{10})", _old)
_n, _stamp = (int(_m[1]), _m[2]) if _m and _m[3] == _core else ((int(_m[1]) if _m else 132) + 1, stamp)
_ver = ".".join(VERSION.split(".")[:2]) + f".{_n}"
_b = (out / "bridge.js").read_text("utf-8")
assert _b.count("const VERSION = '__VERSION__';") == 1
(out / "bridge.js").write_text(_b.replace("const VERSION = '__VERSION__';", f"const VERSION = '{_ver}（手機版 {_stamp} 更新）'; // {_core}"), "utf-8")
_hash = _h.sha1(b"".join((out / f).read_bytes() for f in _files[1:])).hexdigest()[:10]
_line = re.search(r"const VERSION = '.*", (out / "bridge.js").read_text("utf-8"))[0]
_files = [[f, _h.sha1((out / ("index.html" if f == "./" else f)).read_bytes()).hexdigest()[:10]] for f in _files]
# App 的文字檔整包放進 sw-shell.js（背景程式一起讀進記憶體，打開不用等手機的暫存）。大資料、PDF 工具照舊放暫存
_shell = {f: (out / ("index.html" if f == "./" else f)).read_text("utf-8") for f, _ in _files if f == "./" or ("/" not in f and f.endswith((".js", ".css")))}
_cat = ROOT.parent / "data" / "catalog.json"
if _cat.exists():
    _shell["data/catalog.json"] = _cat.read_text("utf-8")
_body = _j.dumps(_shell, ensure_ascii=False).replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
_sid = _h.sha1(_body.encode()).hexdigest()[:10]
(out / "sw-shell.js").write_text(f'self.SHELL = {{ id: "{_sid}", f: {_body} }};\n', "utf-8")
if _lock:  # 使用者設了密碼：程式加密，網站上只剩密碼畫面
    _sid, _locked = _lk.lock_dir(out, ROOT.parent, _lock, _body)
    _files = sorted(str(p.relative_to(out)).replace("\\", "/") for p in out.rglob("*") if p.is_file() and p.parts[len(out.parts)] != "data" and p.name not in ("sw.js", "sw-shell.js", ".nojekyll") and p.suffix != ".map")
    _files = [[f, _h.sha1((out / ("index.html" if f == "./" else f)).read_bytes()).hexdigest()[:10]] for f in ["./"] + _files]
    _hash = _h.sha1((_hash + _lock).encode()).hexdigest()[:10]
_sw = (ROOT / "tools" / "web_sw.js").read_text("utf-8").replace("__BUILD__", _hash).replace("__VER__", _ver).replace("__SHELL__", _sid).replace("/*APP_FILES*/[]", _j.dumps(_files, ensure_ascii=False)).replace("/*LOCKED*/[]", _j.dumps(_locked))
if _lock:
    _bw = (ROOT / "tools" / "bridge_web.js").read_text("utf-8")
    _i = _bw.index("function inflate(")
    _sw = _sw.replace("/*INFLATE*/", _bw[_i:_bw.index("\n}\n", _i) + 2])
_sw += f"// {_line}\n"
(out / "sw.js").write_text(_sw, "utf-8")
print("離線：App 檔案", len(_files), "個")
print("版本", _ver, "（已上鎖）" if _lock else "（沒上鎖）" if _lk.lock_text() else "")
print("ok", out)
