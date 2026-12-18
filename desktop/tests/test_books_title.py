import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import web_books as w  # noqa: E402


def test_title_ok():
    assert w.title_ok("Hamlet", "Title: Hamlet, Prince of Denmark\n")
    assert not w.title_ok("Pride and Prejudice", "Title: The Adventures of Tom Sawyer\n")
    assert w.title_ok("Anything", "no header here")


def test_every_book_has_kind_region():
    for b in w.BOOKS:
        assert b[0] in w.REGION, b[0]


def test_chapter_titles():
    B = [("h2", "PREFACE"), ("p", "a " * 400), ("h2", "CHAPTER I"), ("p", "b " * 400), ("h2", "CHAPTER II"), ("p", "c " * 400)]
    assert [x["title"] for x in w.html_chapters(B)] == ["PREFACE", "CHAPTER I", "CHAPTER II"]
    R = []
    for i in range(1, 10):
        R += [("h2", "THE DREAM OF THE RED CHAMBER"), ("h3", f"CHAPTER {i}."), ("p", "w " * 400)]
    assert w.html_chapters(R)[1]["title"] == "CHAPTER 2."


def test_clean_title_footnotes():
    assert w.clean_title("SURA1 XCVI.-THICK BLOOD [I.]") == "SURA XCVI. — THICK BLOOD [I.]"
    assert w.clean_title("The Fiend.[18]") == "The Fiend."
    assert w.clean_title("Chapter 12. The End") == "Chapter 12. The End"


def test_para_chapters():
    txt = "Intro.\n\nCh. 1.\n\n1. The Tao " + "w " * 40 + "\n\n2. 1. All " + "y " * 50 + "\n\n3. 1. Not " + "z " * 50
    c = w.para_chapters(txt, w.SPECIAL["tao-te-ching"][0][5:], per=2)
    assert [x["title"] for x in c] == ["Chapters 1–2", "Chapter 3"]
    t2 = "Ch. 1.\n\n1. A " + "w " * 30 + "\n\n2. B " + "x " * 30 + "\n\n2. 1. C " + "y " * 30 + "\n\n3.\n\n1.\n\nD " + "z " * 30 + "\n\n4. E " + "z " * 30
    c = w.para_chapters(t2, "numseq", per=1)
    assert [x["title"] for x in c] == ["Chapter 1", "Chapter 2", "Chapter 3", "Chapter 4"] and c[0]["words"] > 60


def test_play_and_repeated_titles():
    B = [("h2", "ACT I"), ("h3", "SCENE I. Elsinore."), ("p", "a " * 400), ("h3", "SCENE II. A room."), ("p", "b " * 400)] * 5
    assert w.html_chapters(B)[0]["title"] == "ACT I — SCENE I. Elsinore."
    R = []
    for i in range(1, 10):
        R += [("h2", "THE DREAM OF THE RED CHAMBER."), ("p", f"CHAPTER {i}."), ("p", "w " * 400)]
    assert w.html_chapters(R)[1]["title"] == "CHAPTER 2."


def test_clean_title_footnotes():
    assert w.clean_title("SURA1 XCVI.-THICK BLOOD [I.]") == "SURA XCVI. — THICK BLOOD [I.]"
    assert w.clean_title("The Fiend.[18]") == "The Fiend."
    assert w.clean_title("Chapter 12. The End") == "Chapter 12. The End"


def test_local_book(tmp_path, monkeypatch):
    d = tmp_path / "zz-local"
    d.mkdir()
    (d / "1.txt").write_text("# Part One || 第一段\nOnce upon a time. || 話說從前。\n註: 一個註解\n\nThe end. || 完。\n", "utf-8")
    monkeypatch.setattr(w, "LOCAL_DIR", tmp_path)
    c = w.local_chapters("zz-local")
    assert c[0]["title"] == "Part One" and c[0]["zh_title"] == "第一段"
    assert c[0]["lines"][0]["zh"].endswith("（註：一個註解）") and c[0]["lines"][0]["para"]
    out = w.build_local(tmp_path / "data", "zz-local")
    assert out[0]["lines"] == 2 and out[0]["done"] == 1.0


def test_local_baihua(tmp_path, monkeypatch):
    d = tmp_path / "zz-bh"
    d.mkdir()
    (d / "1.txt").write_text("# Ch 1 || 第一章\nThe Way that can be told... || 道可道，非常道。 || 可以說出來的道，就不是永恆的道。\n", "utf-8")
    monkeypatch.setattr(w, "LOCAL_DIR", tmp_path)
    assert w.local_chapters("zz-bh")[0]["lines"][0]["bh"].startswith("可以說出來")


def test_local_cast(tmp_path, monkeypatch):
    d = tmp_path / "zz-cast"
    d.mkdir()
    (d / "1.txt").write_text("# Ch 1 || 第一章\n人物: Xu Xuan || 許宣 || 生藥鋪主管\n人物：Qingqing || 青青\nHello. || 你好。\n", "utf-8")
    monkeypatch.setattr(w, "LOCAL_DIR", tmp_path)
    c = w.local_chapters("zz-cast")[0]
    assert c["cast"] == [{"en": "Xu Xuan", "zh": "許宣", "note": "生藥鋪主管"}, {"en": "Qingqing", "zh": "青青", "note": ""}]
    assert len(c["lines"]) == 1
    out = w.build_local(tmp_path / "data", "zz-cast")
    import json
    assert json.loads((tmp_path / "data" / "zz-cast" / "1.json").read_text("utf-8"))["cast"][0]["zh"] == "許宣"


def test_tidy_chapters_book_prefix_and_numbers():
    ch = [{"title": f"THE DREAM OF THE RED CHAMBER. — CHAPTER {r}.", "paras": ["x"], "words": 1} for r in ("I", "II", "III")]
    assert [c["title"] for c in w.tidy_chapters("red", ch, "The Dream of the Red Chamber")] == ["CHAPTER I.", "CHAPTER II.", "CHAPTER III."]
    plays = [{"title": f"ACT I — SCENE {r}", "paras": [], "words": 0} for r in ("I", "II", "III")]
    assert w.tidy_chapters("hamlet", plays, "Hamlet")[0]["title"] == "ACT I — SCENE I"
    lg = [{"title": "BOOK I. INSCRIPTIONS", "paras": ["a"], "words": 1}, {"title": "6", "paras": ["b"], "words": 2}, {"title": "BOOK II", "paras": ["c"], "words": 1}]
    out = w.tidy_chapters("leaves-grass", lg, "Leaves of Grass")
    assert [c["title"] for c in out] == ["BOOK I. INSCRIPTIONS", "BOOK II"] and out[0]["paras"] == ["a", "b"] and out[0]["words"] == 3


def test_strip_old_small_print():
    t = "*** START OF THE PROJECT GUTENBERG EBOOK X ***\n**The Project Gutenberg Etext**\nSMALL PRINT! FOR PUBLIC DOMAIN ETEXTS\nblah\nVer.10/04/01*END*\nReal text here.\n*** END OF THE PROJECT GUTENBERG EBOOK X ***"
    assert w.strip_gutenberg(t).strip() == "Real text here."
    t2 = "header\n*END*THE SMALL PRINT! FOR PUBLIC DOMAIN ETEXTS*\nVer.10/04/01*END*\nThis etext was produced by X.\nReal."
    assert w.strip_gutenberg(t2).strip().startswith("This etext")
    t3 = "*** START OF THE PROJECT GUTENBERG EBOOK C ***\nVer.10/04/01*END*\nThis etext was produced by N.\nAutobiography"
    assert w.strip_gutenberg(t3).strip().startswith("This etext")


def test_priority_list_exists():
    assert isinstance(w.PRIORITY, list)
    ids = {b[0] for b in w.BOOKS}
    assert all(p in ids for p in w.PRIORITY)
