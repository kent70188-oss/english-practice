from core import podcast, transcript

BBC = """<html><body><nav>menu</nav><div class="widget"><h3><strong>TRANSCRIPT</strong></h3>
<p><strong>Note: This is not a word-for-word transcript.</strong></p>
<p><strong>Phil</strong><br>Hello. This is 6 Minute English from BBC Learning English. I'm Phil.</p>
<p><strong>Georgie</strong><br>And I'm Georgie. When was the last time you read a physical book?</p>
<p><strong>Phil</strong><br>Hmm, probably last week.</p>
<p><strong>Georgie</strong><br>Many schools have replaced textbooks with laptops.</p>
<p><strong>Phil</strong><br>Let's hear more.</p><p><strong>Georgie</strong><br>Here is the clip.</p>
<p><strong>Phil</strong><br>Interesting.</p><p><strong>Georgie</strong><br>Bye for now!</p>
<h3>VOCABULARY</h3><p>screen time – time spent on screens</p></div></body></html>"""


def test_bbc_transcript_merges_speakers():
    assert transcript.has_marker(BBC)
    en = transcript.extract(BBC)
    assert en[0] == "Phil: Hello. This is 6 Minute English from BBC Learning English. I'm Phil."
    assert len(en) == 8 and not any("VOCAB" in t or "Note:" in t for t in en)


def test_links_in_description_and_date_guess():
    raw = ('Georgie and Phil discuss this. Find a full transcript at: '
           '&lt;a href="https://www.bbc.co.uk/learningenglish/english/features/6-minute-english_2026/ep-261126"&gt;here&lt;/a&gt; '
           'Follow us https://www.bbc.co.uk/learningenglish/followus')
    assert podcast.page_links(raw) == ["https://www.bbc.co.uk/learningenglish/english/features/6-minute-english_2026/ep-261126"]
    g = podcast.guess_pages("https://podcasts.files.bbci.co.uk/p02pc9tn.rss", "Thu, 26 Nov 2026 15:00:00 GMT")
    assert g[0].endswith("6-minute-english_2026/ep-261126")
    assert podcast.guess_pages("https://example.com/feed", "Thu, 26 Nov 2026 15:00:00 GMT") == []


def test_backend_tries_candidates(tmp_path, monkeypatch):
    from core import backend as bk, translate
    b = bk.Backend.__new__(bk.Backend)

    class R:
        def __init__(s, ok, text): s.ok, s.text, s.status = ok, text, 200 if ok else 404
    seen = []

    def http(u, timeout=0, **k):
        seen.append(u)
        return R(True, BBC) if u.endswith("ep-261126") else R(False, "")
    b.http = http
    b.progress = lambda *a: None

    class S:
        d = {}
        def read(s, n, d=None): return s.d.get(n, d)
        def write(s, n, v): s.d[n] = v
    b.store = S()
    monkeypatch.setattr(translate, "translate_lines", lambda h, lines: ["中" for _ in lines])
    res = b.get_transcript("https://www.bbc.co.uk/programmes/p0abc", False,
                           {"audio": "a.mp3", "title": "Is Gen Z getting less intelligent?", "date": "Thu, 26 Nov 2026 15:00:00 GMT",
                            "pages": [], "feed": "https://podcasts.files.bbci.co.uk/p02pc9tn.rss"})
    assert res["url"].endswith("ep-261126") and len(res["lines"]) == 8


def test_cached_transcript_fills_missing_chinese(monkeypatch):
    from core import backend as bk, translate
    b = bk.Backend.__new__(bk.Backend)
    b.progress = lambda *a: None
    b.http = None

    class S:
        d = {}
        def read(s, n, d=None): return s.d.get(n, d)
        def write(s, n, v): s.d[n] = v
    b.store = S()
    import hashlib
    name = "podcast/tr-" + hashlib.sha1(b"a.mp3").hexdigest()[:16] + ".json"
    b.store.d[name] = {"url": "u", "lines": [{"en": "Hi.", "zh": ""}, {"en": "Bye.", "zh": "再見。"}]}
    monkeypatch.setattr(translate, "translate_lines", lambda h, lines, raise_error=False: ["嗨。" for _ in lines])
    res = b.get_transcript("u", False, {"audio": "a.mp3"})
    assert [l["zh"] for l in res["lines"]] == ["嗨。", "再見。"]


def test_resolve_url_falls_back_to_search():
    from core import podcast

    class R:
        def __init__(s, t): s.ok, s.text, s.status = True, t, 200
    def http(u, timeout=0):
        if "lookup" in u:
            return R('{"results": [{"collectionName": "x"}]}')
        return R('{"results": [{"collectionName": "Other", "feedUrl": "https://a/x"}, {"collectionName": "Aussie English", "artistName": "Pete", "feedUrl": "https://feeds.example/aussie.rss"}]}')
    assert podcast.resolve_url(http, "itunes:1|Aussie English|aussie english") == "https://feeds.example/aussie.rss"
    assert all(f["url"].startswith(("https://", "itunes")) for f in podcast.FEEDS)
