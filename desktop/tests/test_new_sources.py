"""統測、警專爬蟲與警專合併 PDF 的測試（網頁內容為仿真的簡化版本）"""
import base64
import json
from pathlib import Path
from urllib.parse import quote

from core import sources, splitpdf

FX = Path(__file__).parent / "fixtures"


def obj(name):
    return base64.b64encode(quote(name).encode()).decode()


def test_tcte_year_page_with_icon_links():
    html = f"""<table><tr><th>考科代碼</th><th>群(類)別</th><th>科目</th><th>試題</th><th>標準答案</th></tr>
    <tr><td>4-00-C</td><td>共同科</td><td>國文</td><td><a href="downloader.php?obj={obj('113-4-00-C.pdf')}"><img src="pdf.gif"></a></td>
        <td><a href="downloader.php?obj={obj('113-4-00-C-答案.pdf')}"><img src="pdf.gif"></a></td></tr>
    <tr><td>4-00-E</td><td>共同科</td><td>英文</td><td><a href="downloader.php?obj={obj('113-4-00-E.pdf')}"><img src="pdf.gif" alt="PDF"></a>
        <a href="downloader.php?obj={obj('113-4-00-E.docx')}">Word</a></td>
        <td><a href="downloader.php?obj={obj('113-4-00-E-答案.pdf')}"><img src="pdf.gif"></a></td>
        <td><a href="downloader.php?obj={obj('113-試題研討會-4-00-E-英文.pdf')}">研討會</a></td></tr></table>"""
    paper, answer = sources.parse_tcte_year_page(html, "https://web1.tcte.edu.tw/EXAM/113_4y/")
    assert sources.decode_link(paper) == "113-4-00-E.pdf"
    assert sources.decode_link(answer) == "113-4-00-E-答案.pdf"


def test_tcte_old_page_text_links():
    html = """<tr><td>共同科目</td><td>英文科</td><td><a href="102-4y-00-e.pdf">試題</a></td><td><a href="102-4y-00-e-ans.pdf">答案</a></td>
    <td><a href="score.pdf">共同科目組距</a></td></tr>"""
    paper, answer = sources.parse_tcte_year_page(html, "https://exam2.tcte.edu.tw/EXAM/102_4y/")
    assert paper.endswith("102-4y-00-e.pdf") and answer.endswith("102-4y-00-e-ans.pdf")


def test_tpa_list_and_items():
    html = """<a href="https://exam.tpa.edu.tw/p/406-1022-9163,r639.php?Lang=zh-tw">專科警員班第44期正期組各科試題及答案</a>
    <a href="/p/406-1022-8000,r639.php">專科警員班第43期正期組各科試題及答案</a>
    <a href="/p/406-1022-7000,r639.php">專科警員班第43期進修組各科試題</a>"""
    items = sources.parse_tpa_list(html)
    assert [n for n, _ in items] == [44, 43] and items[1][1].startswith("https://exam.tpa.edu.tw/p/")
    item = """<a href="/var/file/22/1022/img/327/804714427.pdf" title="各科試題與答案.pdf">各科試題與答案 (PDF檔)</a>"""
    paper, answer = sources.parse_tpa_item(item, "https://exam.tpa.edu.tw/p/406-1022-9163.php")
    assert paper == answer and paper.endswith("804714427.pdf")
    old = """<a href="/var/file/22/1022/img/1/en.pdf">英文科試題</a><a href="/var/file/22/1022/img/1/zh.pdf">國文科試題</a>
    <a href="/var/file/22/1022/img/1/ans.pdf">各科標準答案</a>"""
    paper, answer = sources.parse_tpa_item(old, "https://exam.tpa.edu.tw/p/x.php")
    assert paper.endswith("en.pdf") and answer.endswith("ans.pdf")


def test_split_police_combined_pdf():
    data = (FX / "police_all.pdf").read_bytes()
    paper, key = splitpdf.split_police(data)
    expected = {int(k): v for k, v in json.loads((FX / "police_key.json").read_text()).items()}
    assert key == expected  # 包含「第38題原答案CE，更正為C」
    assert len(splitpdf.page_texts(paper)) == 3


def test_police_answer_row_glued():
    text = "科目：英文 一、單選題 題號 第1題 第2題 第3題 第4題 第5題 答案 CBDDA 題號 第31題 第32題 答案 ACD | BE"
    assert splitpdf.parse_answer_text(text) == {1: "C", 2: "B", 3: "D", 4: "D", 5: "A", 31: "ACD", 32: "BE"}


def test_split_toeic_reading_only():
    data = (FX / "toeic_sample.pdf").read_bytes()
    paper, key = splitpdf.split_toeic(data)
    texts = splitpdf.page_texts(paper)
    assert "READING TEST" in texts[0] and not any("SCRIPT" in t or "Correct Answers" in t for t in texts)
    assert sorted(key) == list(range(101, 201))
    exp = json.loads((FX / "toeic_key.json").read_text())
    assert all(key[int(k)] == v for k, v in exp.items())


def test_crawl_cert_uses_first_reachable_url():
    class R:
        def __init__(self, ok):
            self.ok, self.status, self.headers = ok, 200 if ok else 404, {"content-type": "application/pdf"}

    def http(url, method="GET", **kw):
        return R("mx.ets.org" in url)

    papers = sources.crawl_cert(http)
    assert papers[0]["id"] == "cert-toeic-sample" and "mx.ets.org" in papers[0]["paperUrl"] and papers[0]["split"] == "toeic"


def test_cap_listen_year_page():
    html = """<ul><li><a href="113P_English.pdf">英語（閱讀）</a></li>
    <li><a href="113P_Listen.pdf">英語（聽力）</a>（<a href="113P_Listen.zip">含音檔壓縮檔</a>）</li></ul>"""
    paper, audio = sources.parse_cap_year_page(html, "https://cap.rcpet.edu.tw/exam/113/113exam.html")
    assert paper.endswith("113P_Listen.pdf") and audio.endswith("113P_Listen.zip")


def test_cambridge_key_and_pages(tmp_path):
    from reportlab.pdfgen import canvas
    f = tmp_path / "hb.pdf"
    c = canvas.Canvas(str(f))
    c.drawString(50, 800, "About the exam  Reading tasks")
    c.showPage()
    c.drawString(50, 800, "Reading Paper-based sample test")
    c.drawString(50, 780, "Part 1 Questions 1-5  1 Look at the text. A yes B no C maybe")
    c.showPage()
    c.drawString(50, 800, "Reading Answer key  Part 1 1 B 2 C 3 A 4 A 5 B Part 2 6 F 7 G")
    c.drawString(50, 780, "Listening Answer key 1 A 2 A")
    c.showPage()
    c.save()
    paper, key = splitpdf.split_cambridge(f.read_bytes())
    assert len(splitpdf.page_texts(paper)) == 1
    assert key == {1: "B", 2: "C", 3: "A", 4: "A", 5: "B", 6: "F", 7: "G"}


def test_cap_listen_audio_label_without_word_listen():
    html = """<li><a href="113P_EnglishListening.pdf">英語（聽力）</a><a href="113P_EnglishListening.zip">（含音檔壓縮檔）</a></li>
    <li><a href="voice.zip">英語（閱讀）語音報讀</a></li>"""
    paper, audio = sources.parse_cap_year_page(html, "https://cap.rcpet.edu.tw/exam/113/113exam.html")
    assert paper.endswith("113P_EnglishListening.pdf") and audio.endswith("113P_EnglishListening.zip")


def test_ceec_listen_rows():
    html = """<table><tr><th>適用課綱</th><th>公布年度</th><th>試題示例</th><th>參考答案</th></tr>
    <tr><td>108課綱</td><td>113</td><td><a href="/files/a9.pdf">試題示例9</a> <a href="/files/a9.mp3">語音檔</a></td>
    <td><a href="/files/k9.pdf">參考答案</a></td><td><a href="/files/n9.pdf">試題示例９（NVDA版）</a></td></tr></table>"""
    rows = sources.parse_ceec_listen(html, "https://www.ceec.edu.tw/xmdoc/cont")
    assert rows == [{"n": "試題示例9", "year": 113, "paper": "https://www.ceec.edu.tw/files/a9.pdf",
                     "audio": "https://www.ceec.edu.tw/files/a9.mp3", "answer": "https://www.ceec.edu.tw/files/k9.pdf"}]


def test_toefl_listening_modules(tmp_path):
    from reportlab.pdfgen import canvas
    f = tmp_path / "toefl.pdf"
    c = canvas.Canvas(str(f))
    for title, lines in [
        ("Reading Section, Module 1", ["1. Complete the words (A) a (B) b (C) c (D) d"]),
        ("Listening Section, Module 1", ["1. Listen and choose a response. (A) yes (B) no (C) ok (D) maybe", "2. What is the talk about? (A) x (B) y (C) z (D) w"]),
        ("Listening Section, Module 2", ["1. Why does the man call? (A) x (B) y (C) z (D) w"]),
        ("Listening Section, Module 1 Answer Key", ["Question Number Answer", "1 A", "2 C"]),
        ("Listening Section, Module 2 Answer Key", ["Question Number Answer", "1 B"]),
        ("Writing Section", ["Write an email."]),
    ]:
        c.drawString(50, 800, title)
        for i, l in enumerate(lines):
            c.drawString(50, 770 - i * 20, l)
        c.showPage()
    c.save()
    data = f.read_bytes()
    p1, k1 = splitpdf.split_toefl_listening(data, 1)
    p2, k2 = splitpdf.split_toefl_listening(data, 2)
    assert k1 == {1: "A", 2: "C"} and k2 == {1: "B"}
    assert len(splitpdf.page_texts(p1)) == 1 and "Module 2" in splitpdf.page_texts(p2)[0]


def test_toefl_audio_nested_zip(tmp_path, monkeypatch):
    import io
    import zipfile
    from pathlib import Path
    from core import backend as bk, storage

    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as z:
        z.writestr("Listening Module 1/Track 2.m4a", b"a2")
        z.writestr("Listening Module 1/Track 10.m4a", b"a10")
        z.writestr("Listening Module 2/Track 1.m4a", b"b1")
    outer = io.BytesIO()
    with zipfile.ZipFile(outer, "w") as z:
        z.writestr("Practice Test 1/Listening.zip", inner.getvalue())
        z.writestr("Practice Test 1/Speaking/Q1.mp3", b"s")
    files = bk.Backend._zip_audio(outer.getvalue())
    assert [n for n, _ in files][:2] == ["Practice Test 1/Listening/Listening Module 1/Track 2.m4a", "Practice Test 1/Listening/Listening Module 1/Track 10.m4a"]

    b = bk.Backend.__new__(bk.Backend)
    b.store = storage.Store(tmp_path)
    b.progress = lambda *a: None

    class R:
        ok, status, content = True, 200, outer.getvalue()
    b.http = lambda u, timeout=0: R()
    media = Path(bk.__file__).resolve().parents[1] / "renderer" / "media" / "t-toefl-test"
    import shutil
    shutil.rmtree(media, ignore_errors=True)
    try:
        res = b._load_audio({"id": "t-toefl-test", "audioUrl": "https://x/y.zip", "split": "toefl", "module": 1})
        assert len(res) == 2 and res[0].endswith("01_Track_2.m4a")
        b2 = b._load_audio({"id": "t-toefl-test2", "audioUrl": "https://x/z.zip", "split": "toefl", "module": 1}) if False else None
    finally:
        shutil.rmtree(media, ignore_errors=True)


def test_essays_extract_and_rank():
    from core import essays

    essay = ("Last summer I joined a volunteer program in a small village. " * 6 + "It changed how I see the world. ") 
    lines = ["115學測英文作文 高分範文", "題目：一次難忘的經驗", essay, ("Looking back, I learned that helping others is also helping myself. " * 5), "(A) not this", "本文由某老師提供"]
    out = essays.essays_from(lines)
    assert len(out) == 1 and 120 <= len(out[0].split()) <= 520 and "\n\n" in out[0]

    class R:
        def __init__(s, t): s.ok, s.status, s.text, s.content, s.headers = True, 200, t, t.encode(), {"content-type": "text/html"}
    page = "<p>115 學測 英文作文 範文</p><p>" + essay + "</p><p>" + ("Looking back, I learned that helping others is also helping myself. " * 5) + "</p>"

    def http(u, **k):
        if "duckduckgo" in u:
            return R('<a class="result__a" href="https://www.ceec.edu.tw/x.html">評分原則</a><a class="result__a" href="https://blog.example.com/a">範文</a>')
        return R(page)
    res = essays.find_essays(http, {"exam": "gsat", "year": 115})
    assert res and res[0]["official"] and res[0]["words"] >= 120
