"""書籍壓縮：翻好查過的章壓成 .json.gz，內容一樣；還在翻的不動；分工翻譯時不碰壓好的章"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import web_books as w  # noqa: E402


def make(tmp_path):
    d = tmp_path / "b"
    d.mkdir()
    for n in (1, 2, 3):
        (d / f"{n}.json").write_text(json.dumps({"title": f"第{n}章", "lines": [{"en": "Hi.", "zh": "嗨。"}]}, ensure_ascii=False), "utf-8")
    return d, [{"id": "b", "chapters": [{"n": 1, "done": 1, "qc": 1}, {"n": 2, "done": 0.5}, {"n": 3, "done": 1}]}]


def test_pack(tmp_path):
    d, books = make(tmp_path)
    before = w.load(d / "1.json", None)
    w.pack(tmp_path, books)
    assert sorted(f.name for f in d.iterdir()) == ["1.json.gz", "2.json", "3.json"]
    assert w.load(d / "1.json", None) == before
    assert [c.get("gz") for c in books[0]["chapters"]] == [1, None, None]
    assert len({f.name for f in w.chapter_files(d)}) == 3


def test_save(tmp_path, monkeypatch):
    d, books = make(tmp_path)
    w.pack(tmp_path, books)
    monkeypatch.setenv("SHARD", "0/8")
    w.save(d / "1.json", {"lines": []})
    assert not (d / "1.json").exists()  # 分工時不動壓好的，打包改過的檔案才不會出錯
    monkeypatch.delenv("SHARD")
    w.save(d / "1.json", {"lines": [1]})
    assert w.load(d / "1.json", None) == {"lines": [1]} and not (d / "1.json.gz").exists()
    w.pack(tmp_path, books)
    assert w.load(d / "1.json", None) == {"lines": [1]} and (d / "1.json.gz").exists()
