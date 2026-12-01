import threading

from core import storage, translate


def test_store_concurrent_writes(tmp_path):
    st = storage.Store(tmp_path)
    errs = []

    def work(i):
        try:
            for k in range(30):
                with st.lock:
                    c = st.read("t.json", {})
                    c[f"{i}-{k}"] = k
                    st.write("t.json", c)
        except Exception as e:
            errs.append(e)
    ts = [threading.Thread(target=work, args=(i,)) for i in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert not errs and len(st.read("t.json", {})) == 240


def test_translate_many_batches_and_caches(tmp_path, monkeypatch):
    from core import backend as bk
    b = bk.Backend.__new__(bk.Backend)
    b.store = storage.Store(tmp_path)
    b.http = None
    calls = []
    monkeypatch.setattr(translate, "translate_lines", lambda h, lines, raise_error=False: calls.append(len(lines)) or [f"中{x}" for x in lines])
    texts = [f"Sentence {i}." for i in range(45)]
    res = b.translate_many(texts)
    assert calls == [20, 20, 5] and res["Sentence 3."] == "中Sentence 3."
    assert b.translate_many(texts[:3]) and calls == [20, 20, 5]  # 第二次全部用快取


def test_provider_fallback_and_error(monkeypatch):
    translate._down.clear()

    def bad(http, lines): raise RuntimeError("HTTP 429")
    monkeypatch.setattr(translate, "PROVIDERS", [("Google", bad), ("Microsoft", lambda h, l: [f"微{x}" for x in l])])
    assert translate.translate_lines(None, ["a", "", "b"]) == ["微a", "", "微b"]
    assert translate._down.get("Google")  # 失敗的先暫停
    assert translate.translate_lines(None, ["c"]) == ["微c"]
    monkeypatch.setattr(translate, "PROVIDERS", [("Google", bad)])
    import pytest
    with pytest.raises(RuntimeError, match="429"):
        translate.translate(None, "hello")


def test_clients5_formats():
    class R:
        def __init__(s, t): s.ok, s.status, s.text = True, 200, t
    assert translate._clients5_batch(lambda u, timeout=0: R('[["你好","en"],["世界","en"]]'), ["hi", "world"]) == ["你好", "世界"]
    assert translate._clients5_batch(lambda u, timeout=0: R('["你好"]'), ["hi"]) == ["你好"]


def test_paper_zh_splits_and_caches(tmp_path, monkeypatch):
    from core import backend as bk
    b = bk.Backend.__new__(bk.Backend)
    b.store = storage.Store(tmp_path)
    b.http = None
    b.progress = lambda *a: None
    calls = []
    monkeypatch.setattr(translate, "translate_lines", lambda h, lines, raise_error=False: calls.append(list(lines)) or ["中" + x[:5] for x in lines])
    long = " ".join(f"Sentence number {i} is here." for i in range(40))
    res = b.paper_zh("p1", [["p0", long], ["q1", "What is it? (A) a (B) b"]])
    assert res["q1"].startswith("中") and res["p0"].count("中") >= 3
    n = len(calls)
    b.paper_zh("p1", [["p0", long], ["q1", "What is it? (A) a (B) b"]])
    assert len(calls) == n  # 第二次用存好的
