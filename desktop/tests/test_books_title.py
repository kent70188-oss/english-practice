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
