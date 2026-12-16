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
    assert w.html_chapters(R)[1]["title"].endswith("CHAPTER 2.")


def test_para_chapters():
    txt = "Intro.\n\nCh. 1.\n\n1. The Tao " + "w " * 40 + "\n\n2. 1. All " + "y " * 50 + "\n\n3. 1. Not " + "z " * 50
    c = w.para_chapters(txt, w.SPECIAL["tao-te-ching"][0][5:], per=2)
    assert [x["title"] for x in c] == ["Chapters 1–2", "Chapter 3"]
