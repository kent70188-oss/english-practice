"""翻譯模組測試（模擬 Google、Yahoo、MyMemory 的回應）"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import dictionary, translate  # noqa: E402
from core.backend import Backend  # noqa: E402
from core.net import Response  # noqa: E402
from core.storage import Store  # noqa: E402

G_WORD = [[["鹽", "salt", None, None, 10]], [["noun", ["鹽", "食鹽", "鹽類"], [["鹽", ["salt"]]], "salt", 1], ["verb", ["加鹽"], [], "salt", 2]], "en"]
YAHOO = """<div class="compList"><ul><li class="lh-22"><div class="pos_button fz-14">n.</div><div class="fz-16 dictionaryExplanation">鹽；食鹽</div></li>
<li><div class="pos_button">n.</div><div class="dictionaryExplanation">刺激；風趣</div></li>
<li><div class="pos_button">vt.</div><div class="dictionaryExplanation">給……加鹽</div></li></ul></div>"""


def http(url, method="GET", headers=None, **kw):
    if "translate.googleapis.com" in url and "dt=bd" in url:
        return Response(200, {}, json.dumps(G_WORD, ensure_ascii=False).encode())
    if "translate.googleapis.com" in url:
        from urllib.parse import unquote
        q = unquote(url.split("&q=")[1])
        segs = [[f"〈{line}〉" + ("\n" if i < len(q.split("\n")) - 1 else ""), line, None] for i, line in enumerate(q.split("\n"))]
        return Response(200, {}, json.dumps([segs, None, "en"], ensure_ascii=False).encode())
    if "yahoo" in url:
        assert headers and "Referer" in headers
        return Response(200, {}, YAHOO.encode())
    return Response(404, {}, b"")


def test_word_zh():
    z = translate.word_zh(http, "salt")
    assert z["short"] == "鹽"
    assert z["google"][0] == {"pos": "名詞", "terms": ["鹽", "食鹽", "鹽類"]}
    assert z["yahoo"][0] == {"pos": "n.", "meanings": ["鹽；食鹽", "刺激；風趣"]}
    assert z["yahoo"][1]["pos"] == "vt."


def test_translate_lines_keeps_order():
    out = translate.translate_lines(http, ["first line", "second line", "third"])
    assert out == ["〈first line〉", "〈second line〉", "〈third〉"]


def test_mymemory_fallback():
    def h(url, **kw):
        if "googleapis" in url:
            return Response(429, {}, b"")
        return Response(200, {}, json.dumps({"responseData": {"translatedText": "你好世界"}}).encode())
    assert translate.translate(h, "Hello world") == "你好世界"


def test_dictionary_adds_chinese():
    OX = """<h1 class="headword">salt</h1><span class="pos">noun</span><ol><li class="sense"><span class="def">a white substance</span>
    <ul><li><span class="x">Pass the salt.</span></li></ul></li></ol>"""

    def h(url, method="GET", headers=None, **kw):
        if "oxfordlearners" in url and url.endswith("/salt"):
            return Response(200, {}, OX.encode())
        return http(url, method, headers, **kw)
    d = dictionary.lookup(h, "salt")
    s = d["oxford"][0]["senses"][0]
    assert s["def_zh"] == "〈a white substance〉" and s["examples_zh"][0] == "〈Pass the salt.〉"
    assert d["zh"]["google"][0]["terms"][0] == "鹽"


def test_backend_translate_cache(tmp_path):
    b = Backend(http, Store(tmp_path))
    assert b.translate_text("I like  apples.") == "〈I like apples.〉"
    b.http = lambda *a, **k: (_ for _ in ()).throw(OSError("offline"))
    assert b.translate_text("I like apples.") == "〈I like apples.〉"  # 從快取
    b.http = http
    b.add_custom_word("Brutal!")
    assert b.get_vocab_state()["brutal"]["custom"] is True


def test_offline_dictionary():
    from core import offline_dict
    assert offline_dict.available()
    d = offline_dict.lookup("Proud")
    assert d["word"] == "proud" and "驕傲" in d["zh"][0]["text"] and "國中" in d["levels"]
    went = offline_dict.lookup("went")
    assert went["word"] == "go" and went["from"] == {"word": "went", "kind": "過去式"}
    assert offline_dict.lookup("look after")["zh"][0]["text"].startswith("目送")
    assert offline_dict.short_gloss("salt").startswith("鹽")
    assert offline_dict.lookup("dreads")["word"] == "dread"
    assert offline_dict.lookup("qwertyzzz") is None


def test_offline_phrases():
    from core import offline_dict
    d = offline_dict.lookup("brought up as")
    assert d["word"] == "bring up" and d["kind"] == "phrase"
    assert offline_dict.lookup("gave up")["word"] == "give up"
    assert any(p["word"] == "give up" for p in offline_dict.search_phrases("放棄"))
    assert offline_dict.search_phrases("look forward")[0]["word"].startswith("look forward")
    assert any(p["word"].startswith("bring ") for p in offline_dict.lookup("bring")["phrases"])
