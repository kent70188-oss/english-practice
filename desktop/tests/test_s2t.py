from core import s2t


def test_convert_with_small_table(tmp_path):
    (tmp_path / "STCharacters.txt").write_text("发\t發 髮\n头\t頭\n里\t裏 里\n简\t簡\n体\t體\n这\t這\n个\t個\n词\t詞\n", "utf-8")
    (tmp_path / "STPhrases.txt").write_text("头发\t頭髮\n公里\t公里\n" + "#\n" * 50, "utf-8")
    (tmp_path / "TWVariants.txt").write_text("裏\t裡\n" + "#\n" * 60, "utf-8")
    s2t._state.update(chars=None, phrases=None, maxlen=1, tried=True)
    assert s2t.ensure(None, tmp_path)
    assert s2t.convert("这个词是头发，五公里，这里") == "這個詞是頭髮，五公里，這裡"
    assert s2t.deep({"a": ["简体"], "b": 3}) == {"a": ["簡體"], "b": 3}
    assert s2t.deep_auto("台灣的內容") == "台灣的內容" and s2t.deep_auto("这个简体") == "這個簡體"
    s2t._state.update(chars=None, phrases=None, maxlen=1, tried=False)
