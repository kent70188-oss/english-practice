"""後端測試：python -m pytest tests"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import sources, youtube  # noqa: E402
from core.backend import Backend  # noqa: E402
from core.net import Response  # noqa: E402
from core.storage import Store  # noqa: E402

enc = lambda s: quote(s).lower()  # noqa: E731

GSAT_HTML = f"""
<tr><td>115學年度學科能力測驗</td><td>英文</td>
<a href="/files/file_pool/1/0q0545/{enc('02-115學測英文試卷.pdf')}">試題內容</a>
<a href="/files/file_pool/1/0q0545b/{enc('02-115學測英文試卷.docx')}">docx</a>
<a href="/files/file_pool/1/0q0405/{enc('02-115學測英文答案.pdf')}">答案</a>
<a href="/files/file_pool/1/x/{enc('02-115學測英文答題卷.pdf')}">答題卷</a>
<a href="/files/file_pool/1/x/{enc('02-115學測英文非選擇題評分原則.pdf')}">評分原則</a></tr>
<tr><td>114</td><a href="/files/file_pool/1/0p0564/{enc('02-114學測英文試題.pdf')}">試題</a>
<a href="/files/file_pool/1/0p0515/{enc('02-114學測英文答案.pdf')}">答案</a>
<a href="/files/file_pool/1/0p0516/{enc('01-114學測國文答案.pdf')}">國文答案</a></tr>"""

AST_HTML = f"""
<tr><td>110學年度指定科目考試</td><td>英文</td>
<a href="/files/file_pool/1/a1/{enc('02-110指考英文試卷.pdf')}">試題</a>
<a href="/files/file_pool/1/a2/{enc('02-110指考英文答案.pdf')}">答案</a>
<a href="/files/file_pool/1/a3/{enc('04-110指考數學甲答案.pdf')}">數甲</a></tr>
<tr><td>115學年度分科測驗</td><td>物理</td><a href="/files/file_pool/1/a4/{enc('06-115分科物理試卷.pdf')}">試題</a></tr>"""


def yt_search_html(videos):
    data = {"contents": {"sectionList": [{"videoRenderer": {"videoId": vid, "title": {"runs": [{"text": t}]},
                                                             "ownerText": {"runs": [{"text": "王老師英文"}]}, "lengthText": {"simpleText": "45:10"}}}
                                         for vid, t in videos]}}
    return f"<script>var ytInitialData = {json.dumps(data, ensure_ascii=False)};</script>"


def yt_watch_html(desc, chapters=()):
    player = {"videoDetails": {"shortDescription": desc, "lengthSeconds": "2700"}}
    data = {"x": [{"chapterRenderer": {"title": {"simpleText": t}, "timeRangeStartMillis": s * 1000}} for t, s in chapters]}
    return (f"<script>var ytInitialPlayerResponse = {json.dumps(player, ensure_ascii=False)};var meta=1;</script>"
            f"<script>var ytInitialData = {json.dumps(data, ensure_ascii=False)};</script>")


class FakeHttp:
    """模擬網路：會考 110–114、基測 95 第一次與 98 第二次、學測、指考、YouTube"""

    def __init__(self):
        self.calls = []

    def __call__(self, url, method="GET", headers=None, **kw):
        self.calls.append(url)
        pdf = Response(200, {"content-type": "application/pdf"}, b"%PDF-1.4 fake" + b"x" * 2000)
        miss = Response(404, {"content-type": "text/html"}, b"not found")
        if m := re.search(r"/exam/(\d+)/\1P_(English|Answer)\.pdf$", url):
            return pdf if 110 <= int(m.group(1)) <= 114 else miss
        if "basicexam" in url:
            if url.endswith(quote("95年第一次基測英文解答.pdf")) or url.endswith(quote("98年第二次基測英文解答.pdf")):
                return pdf
            if url.endswith(quote("112年會考英文閱讀解析.pdf")):
                return pdf
            return miss
        if "xsmsid=0J052424829869345634" in url:
            return Response(200, {}, (GSAT_HTML if url.endswith("page=1") else "<html>no</html>").encode())
        if "xsmsid=0J052427633128416650" in url:
            return Response(200, {}, (AST_HTML if url.endswith("page=1") else "<html>no</html>").encode())
        if "youtube.com/results" in url:
            return Response(200, {}, yt_search_html([
                ("vidA", "113會考英文 完整詳解"),
                ("vidB", "113 會考 數學 詳解"),
                ("vidC", "112會考英文詳解"),
                ("vidD", "113會考英文 第21題 解題"),
            ]).encode())
        if "watch?v=vidA" in url:
            return Response(200, {}, yt_watch_html("00:00 開場\n00:35 第1題\n第2-3題 02:10\nQ4 3:45\n", [("閱讀題組 30~32", 1500)]).encode())
        if "watch?v=vidD" in url:
            return Response(200, {}, yt_watch_html("歡迎訂閱").encode())
        return miss


def test_parse_ceec_gsat_and_ast():
    g = sources.merge_ceec(sources.parse_ceec_list_html(GSAT_HTML, "gsat"), "gsat")
    assert [p["year"] for p in g] == [115, 114]
    assert g[0]["paperUrl"].endswith(enc("02-115學測英文試卷.pdf"))
    assert g[0]["answerUrl"].endswith(enc("02-115學測英文答案.pdf"))
    a = sources.merge_ceec(sources.parse_ceec_list_html(AST_HTML, "ast"), "ast")
    assert [p["year"] for p in a] == [110]
    assert a[0]["level"] == "senior" and "指考" in a[0]["title"]
    # 學測頁面的連結不會被當成指考
    assert sources.parse_ceec_list_html(GSAT_HTML, "ast") == []


def test_crawl_all():
    http = FakeHttp()
    msgs = []
    res = sources.crawl_all(http, msgs.append)
    by = {}
    for p in res["papers"]:
        by.setdefault(p["exam"], []).append(p)
    assert sorted(p["year"] for p in by["cap"]) == [110, 111, 112, 113, 114]
    assert {p["id"] for p in by["bctest"]} == {"bctest-95-1", "bctest-98-2"}
    assert all(p["inlineKey"] and p["level"] == "junior" for p in by["bctest"])
    assert [p["year"] for p in by["gsat"]] == [115, 114]
    assert [p["year"] for p in by["ast"]] == [110]
    cap112 = next(p for p in by["cap"] if p["year"] == 112)
    assert cap112["explainUrl"] and next(p for p in by["cap"] if p["year"] == 113)["explainUrl"] is None
    assert msgs


def test_questions_in():
    q = youtube.questions_in
    assert q("第1題") == [1]
    assert q("第11-15題") == [11, 12, 13, 14, 15]
    assert q("閱讀測驗 41~44") == [41, 42, 43, 44]
    assert q("第 3、4 題") == [3, 4]
    assert q("Q21") == [21]
    assert q("(11-20)") == list(range(11, 21))
    assert q("綜合測驗") == []
    assert q("2024 115學測") == []


def test_relevance():
    meta = {"exam": "cap", "year": 113}
    assert youtube.relevance({"title": "113會考英文 完整詳解"}, meta) > 0
    assert youtube.relevance({"title": "113 會考 數學 詳解"}, meta) == 0
    assert youtube.relevance({"title": "112會考英文詳解"}, meta) == 0
    assert youtube.relevance({"title": "113學測英文詳解"}, meta) == 0
    b = {"exam": "bctest", "year": 95, "round": "第一次"}
    assert youtube.relevance({"title": "95年第二次基測英文"}, b) == 0
    assert youtube.relevance({"title": "95年第一次基測英文 詳解"}, b) > 0


def test_find_explanations():
    res = youtube.find_explanations(FakeHttp(), {"exam": "cap", "year": 113})
    ids = [v["videoId"] for v in res["videos"]]
    assert set(ids) == {"vidA", "vidD"}
    pq = res["perQuestion"]
    assert pq["1"][0]["seconds"] == 35 and pq["1"][0]["videoId"] == "vidA"
    assert pq["3"][0]["seconds"] == 130
    assert pq["4"][0]["seconds"] == 225
    assert pq["31"][0]["seconds"] == 1500  # 章節
    assert pq["21"][0]["videoId"] == "vidD" and pq["21"][0]["seconds"] == 0  # 一題一支影片


def test_backend(tmp_path):
    http = FakeHttp()
    b = Backend(http, Store(tmp_path))
    cat = b.refresh_catalog()
    assert len(cat["papers"]) == 10
    d = b.load_paper("cap-112")
    assert d["paper"] and d["answer"]
    assert b.load_school_explain("cap-112")
    assert b.load_paper("bctest-95-1")["answer"] is None
    yt = b.find_youtube("cap-113")
    n = len(http.calls)
    assert b.find_youtube("cap-113") == yt and len(http.calls) == n  # 有快取
    # 網路全斷時保留舊清單
    b.http = lambda *a, **k: (_ for _ in ()).throw(OSError("offline"))
    cat2 = b.refresh_catalog()
    assert len(cat2["papers"]) == 10 and any("保留" in e for e in cat2["errors"])
    # 設定與紀錄
    b.set_settings({"model": "claude-haiku-5-5", "apiKey": "sk-ant-test-123456"})
    s = b.get_settings()
    assert s["hasKey"] and s["model"] == "claude-haiku-5-5"
    b.set_settings({"apiKey": ""})
    assert not b.get_settings()["hasKey"]
    b.add_history({"paperId": "cap-112", "scoreText": "答對 30 / 43 題"})
    assert b.get_history()[0]["paperId"] == "cap-112"
    b.save_progress("cap-112", {"answers": {"1": "A"}})
    assert b.get_progress("cap-112")["answers"]["1"] == "A"
    b.save_progress("cap-112", None)
    assert b.get_progress("cap-112") is None


def test_wrongbook(tmp_path):
    b = Backend(FakeHttp(), Store(tmp_path))
    item = {"paperId": "cap-113", "q": 5, "answer": "B", "mine": "A", "category": "時態", "lastWrong": "2026-11-29T10:00:00"}
    book = b.add_wrong([item, {"paperId": "cap-113", "q": 6, "correct": True}])
    assert list(book) == ["cap-113#5"] and book["cap-113#5"]["wrongCount"] == 1
    book = b.add_wrong([item])  # 同一題再錯
    assert book["cap-113#5"]["wrongCount"] == 2
    for _ in range(4):  # 重做時連續答對 4 次就算熟練（間隔 1、2、4、7 天）
        book = b.add_wrong([{"paperId": "cap-113", "q": 5, "correct": True}])
    assert book["cap-113#5"]["mastered"] is True
    b.update_wrong("cap-113#5", {"mastered": False})
    assert b.get_wrongbook()["cap-113#5"]["mastered"] is False
    b.set_vocab_state("proud", {"known": True})
    assert b.get_vocab_state()["proud"]["known"]
    b.delete_wrong("cap-113#5")
    assert b.get_wrongbook() == {}


def test_clearing(tmp_path):
    b = Backend(FakeHttp(), Store(tmp_path))
    b.refresh_catalog()
    b.load_paper("cap-112")
    b.lookup_word = lambda *a, **k: None
    b.add_history({"date": "a", "paperId": "x"})
    b.add_history({"date": "b", "paperId": "y"})
    b.delete_history("a")
    assert [h["date"] for h in b.get_history()] == ["b"]
    b.clear_history()
    assert b.get_history() == []
    b.save_progress("cap-112", {"answers": {"1": "A"}})
    b.clear_progress()
    assert b.get_progress("cap-112") is None
    b.add_wrong([{"paperId": "cap-112", "q": 1, "lastWrong": "t"}])
    b.clear_wrongbook()
    assert b.get_wrongbook() == {}
    assert (tmp_path / "papers" / "cap-112" / "paper.pdf").exists()
    b.clear_cache()
    assert not (tmp_path / "papers" / "cap-112").exists()
    b.set_settings({"theme": "dark"})
    assert b.get_settings()["theme"] == "dark"


OLD_ROWS = f"""<tr><td>096</td><td>96學年度學科能力測驗－英文</td><td>
<a href="/files/file_pool/1/0j076567034255034586/02-96.pdf">試題內容</a>
<a href="/files/file_pool/1/0j076567035434882531/02-96satpaper.doc">試題內容</a>
<a href="/files/file_pool/1/0j076567035890903514/02-96ans.pdf">選擇題答案</a>
<a href="/files/file_pool/1/0j1994/{enc('96學測國英非選擇題評分標準說明.pdf')}">非選擇題評分標準</a></td></tr>
<tr><td>096</td><td>96學年度學科能力測驗－數學</td><td><a href="/files/file_pool/1/x/03-96.pdf">試題內容</a><a href="/files/file_pool/1/y/03-96ans.pdf">選擇題答案</a></td></tr>
<tr><td>095</td><td>95學年度學科能力測驗－英文</td><td>
<a href="/files/file_pool/1/0j0765/95english.pdf">試題內容</a>
<a href="/files/file_pool/1/0j1994/{enc('95學測ans.pdf')}">選擇題答案</a></td></tr>
<tr><td>095</td><td>95學年度學科能力測驗－社會</td><td><a href="/files/file_pool/1/z/{enc('95學測ans.pdf')}x.pdf">選擇題答案</a></td></tr>"""


def test_old_ceec_names():
    papers = sources.merge_ceec(sources.parse_ceec_list_html(OLD_ROWS, "gsat"), "gsat")
    by = {p["year"]: p for p in papers}
    assert set(by) == {95, 96}
    assert by[96]["paperUrl"].endswith("02-96.pdf") and by[96]["answerUrl"].endswith("02-96ans.pdf")
    assert by[95]["paperUrl"].endswith("95english.pdf") and by[95]["answerUrl"].endswith(enc("95學測ans.pdf"))
    # 新格式仍然正確
    assert [p["year"] for p in sources.merge_ceec(sources.parse_ceec_list_html(GSAT_HTML, "gsat"), "gsat")] == [115, 114]
    assert [p["year"] for p in sources.merge_ceec(sources.parse_ceec_list_html(AST_HTML, "ast"), "ast")] == [110]


def test_cap_school_fallback():
    def http(url, method="GET", **kw):
        pdf = Response(200, {"content-type": "application/pdf"}, b"%PDF")
        if url.endswith("/108/108P_Answer.pdf") or url.endswith(quote("108年會考英語試題.pdf")):
            return pdf
        return Response(404, {"content-type": "text/html"}, b"")
    res = sources.crawl_cap(http, from_year=108, to_year=108)
    assert res and res[0]["paperUrl"].endswith(quote("108年會考英語試題.pdf")) and "學校" in res[0]["source"]


def test_backup_roundtrip_with_phone_format(tmp_path):
    """電腦版備份跟手機版同一種格式：匯出不含 AI 金鑰；匯入手機備份會取代紀錄、保留這台的金鑰、先另存一份"""
    import json

    from core.backend import Backend
    from core.storage import Store

    b = Backend(lambda *a, **k: None, Store(tmp_path / "a"), None)
    b.store.write("history.json", [{"date": "2026-12-01", "score": 88}])
    b.store.write("settings.json", {"apiKey": "sk-secret", "color": "teal"})
    out = tmp_path / "out.json"
    b.export_backup(out)
    text = out.read_text("utf-8")
    assert "sk-secret" not in text
    data = json.loads(text)
    assert data["app"] == "english-practice" and isinstance(data["ls"]["ep-history"], str)

    b2 = Backend(lambda *a, **k: None, Store(tmp_path / "b"), None)
    b2.store.write("settings.json", {"apiKey": "mine"})
    r = b2.import_backup(out)
    assert r["items"] == 2
    assert b2.get_history() == [{"date": "2026-12-01", "score": 88}]
    assert b2.store.read("settings.json", {}) == {"apiKey": "mine", "color": "teal"}
    assert (tmp_path / "b" / "backups").exists()
