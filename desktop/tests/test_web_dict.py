"""網路詳解與字典的測試（使用模擬網頁）"""
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import dictionary, webexplain  # noqa: E402
from core.net import Response  # noqa: E402

DDG = """<div class="result"><a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fschool.example.tw%2F113%E6%9C%83%E8%80%83%E8%8B%B1%E6%96%87%E8%A9%B3%E8%A7%A3.html&amp;rut=x">113會考英文詳解｜明德國中</a></div>
<div class="result"><a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3Dabc">113會考英文 影片</a></div>
<div class="result"><a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fother.example.tw%2Fmath.html">113會考數學詳解</a></div>"""

PAGE = """<html><body><nav>選單</nav><h1>113會考英文詳解</h1>
<p>第一部分：單題</p>
<p>1. Tom usually ___ to school.<br>(A) go (B) goes (C) going (D) went</p><p>【解析】usually 表示習慣，主詞第三人稱單數，故選 (B)。</p>
<p>2. She is good ___ math.<br>(A) in (B) at (C) on (D) for</p><p>【中譯】她數學很好。be good at 擅長。</p>
<p>(3-4)</p><p>【文章翻譯】這是第 3-4 題題組的文章翻譯。</p>
<p>3. What is the passage about?</p><p>【解析】由第一段可知主旨，故選 (C)。</p>
<p>4. Which is TRUE?</p><p>【解析】文中第三行提到，故選 (A)。</p>
<script>var x = "1. 不是題目";</script></body></html>"""


def fake_http(url, method="GET", headers=None, **kw):
    if "duckduckgo" in url:
        return Response(200, {}, DDG.encode())
    if "school.example.tw" in url:
        return Response(200, {"content-type": "text/html; charset=utf-8"}, PAGE.encode())
    return Response(404, {}, b"")


def test_web_explanations():
    meta = {"exam": "cap", "year": 113}
    res = webexplain.find_explanations(fake_http, meta)
    assert len(res["sources"]) == 1 and res["sources"][0]["domain"] == "school.example.tw"
    pq = res["perQuestion"]
    assert set(pq) == {"1", "2", "3", "4"}
    assert "第三人稱單數" in pq["1"][0]["text"]
    assert "be good at" in pq["2"][0]["text"]
    assert "題組的文章翻譯" in pq["3"][0]["text"] and "題組的文章翻譯" in pq["4"][0]["text"]
    assert "不是題目" not in pq["1"][0]["text"]


def test_relevance_filter():
    meta = {"exam": "gsat", "year": 114}
    ok = {"url": "https://a.tw/114學測英文詳解.pdf", "title": "114學測英文詳解"}
    assert webexplain.relevant(ok, meta)
    assert not webexplain.relevant({"url": "https://a.tw/x", "title": "114學測數學詳解"}, meta)
    assert not webexplain.relevant({"url": "https://a.tw/x", "title": "113學測英文詳解"}, meta)
    assert not webexplain.relevant({"url": "https://youtube.com/x", "title": "114學測英文"}, meta)


def test_bing_parse():
    import base64
    target = "https://pub.example.tw/115學測英文解析.pdf"
    u = "a1" + base64.urlsafe_b64encode(target.encode()).decode().rstrip("=")
    html = f'<li class="b_algo"><h2><a href="https://www.bing.com/ck/a?!&amp;u={u}&amp;ntb=1">115學測英文解析</a></h2></li>'
    res = webexplain.parse_bing(html)
    assert res[0]["url"] == target


def test_pdf_explanations():
    data = (Path(__file__).parent / "fixtures" / "cap_explain.pdf").read_bytes()
    blocks = webexplain.good_blocks(webexplain.split_blocks(webexplain.pdf_to_lines(data)))
    assert {"1", "3", "5", "6", "7"} <= set(blocks)
    assert "題組的文章翻譯" in blocks["6"]


OXFORD = """<html><body><div class="webtop"><h1 class="headword">proud</h1> <span class="pos">adjective</span>
<div class="phons_br"><span class="phon">/praʊd/</span></div><div class="phons_n_am"><span class="phon">/praʊd/</span></div></div>
<ol class="senses_multiple">
<li class="sense" sensenum="1"><span class="grammar">[usually before noun]</span><span class="def">feeling pleased and satisfied about something you own or have done</span>
 <ul class="examples"><li><span class="x">proud parents</span></li><li><span class="cf">proud of somebody</span><span class="x">Your achievements make me proud of you.</span></li></ul></li>
<li class="sense" sensenum="2"><span class="grammar">[only before noun]</span><span class="def">causing somebody to feel proud</span><ul class="examples"><li><span class="x">a proud day</span></li></ul></li>
</ol><div id="relatedentries"><a href="https://www.oxfordlearnersdictionaries.com/definition/english/proud_2">proud adverb</a></div></body></html>"""

OXFORD2 = """<h1 class="headword">proud</h1><span class="pos">adverb</span><ol><li class="sense"><span class="def">do somebody proud: to treat somebody very well</span></li></ol>"""

CAMBRIDGE = """<div class="pr entry-body__el"><div class="pos-header dpos-h"><span class="pos dpos">adjective</span>
<span class="uk dpron-i"><span class="pron dpron">/<span class="ipa dipa">praʊd</span>/</span></span><span class="us dpron-i"><span class="pron dpron">/<span class="ipa dipa">praʊd</span>/</span></span></div>
<div class="def-block ddef_block"><div class="ddef_h"><div class="def ddef_d db">feeling pleasure and satisfaction because you have done something good: </div></div>
<div class="def-body ddef_b"><span class="trans dtrans dtrans-se break-cj" lang="zh-Hant">自豪的；驕傲的</span>
<div class="examp dexamp"><span class="eg deg">I'm very proud of you.</span><span class="trans dtrans dtrans-se hdb break-cj">我為你感到非常驕傲。</span></div></div></div></div>"""


def dict_http(url, method="GET", headers=None, **kw):
    if url.endswith("/english/proud"):
        return Response(200, {}, OXFORD.encode())
    if url.endswith("/english/proud_2"):
        return Response(200, {}, OXFORD2.encode())
    if "cambridge" in url:
        return Response(200, {}, CAMBRIDGE.encode())
    return Response(404, {}, b"")


def test_dictionary_lookup():
    d = dictionary.lookup(dict_http, "Proud")
    ox = d["oxford"]
    assert ox[0]["word"] == "proud" and ox[0]["pos"] == "adjective"
    assert ox[0]["phon"] == {"英": "/praʊd/", "美": "/praʊd/"}
    s1 = ox[0]["senses"][0]
    assert s1["grammar"] == "[usually before noun]" and s1["patterns"] == ["proud of somebody"]
    assert "proud parents" in s1["examples"]
    assert len(ox) == 2 and ox[1]["pos"] == "adverb"
    cam = d["cambridge"][0]
    assert cam["pos"] == "adjective" and cam["ipa"]["英"] == "/praʊd/"
    assert cam["senses"][0]["zh"] == "自豪的；驕傲的"
    assert cam["senses"][0]["examples"][0] == {"en": "I'm very proud of you.", "zh": "我為你感到非常驕傲。"}


def test_dictionary_fallback():
    def http(url, **kw):
        if "dictionaryapi" in url:
            return Response(200, {}, b'[{"word":"salt","phonetic":"/salt/","meanings":[{"partOfSpeech":"noun","definitions":[{"definition":"A common substance","example":"Add salt."}]}]}]')
        return Response(404, {}, b"")
    d = dictionary.lookup(http, "salt")
    assert d["oxford"][0]["senses"][0]["def"] == "A common substance"
