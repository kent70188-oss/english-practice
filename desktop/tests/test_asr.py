import base64
import json
import sys
import types

from core import asr


def test_asr_session_with_fake_vosk(tmp_path, monkeypatch):
    fake = types.ModuleType("vosk")

    class Model:
        def __init__(self, p): self.p = p

    class Rec:
        def __init__(self, m, rate): self.n = 0
        def SetWords(self, v): pass
        def AcceptWaveform(self, b):
            self.n += 1
            return self.n == 2
        def Result(self): return json.dumps({"result": [{"word": "hello", "start": 1.0, "end": 1.4, "conf": 1}]})
        def FinalResult(self): return json.dumps({"result": [{"word": "world", "start": 2.0, "end": 2.3, "conf": 1}]})
    fake.Model, fake.KaldiRecognizer, fake.SetLogLevel = Model, Rec, lambda x: None
    monkeypatch.setitem(sys.modules, "vosk", fake)
    monkeypatch.setattr(asr, "_model", None)
    (tmp_path / "asr" / asr.MODEL_NAME / "conf").mkdir(parents=True)
    (tmp_path / "asr" / asr.MODEL_NAME / "am").mkdir()
    assert asr.status(tmp_path) == {"pkg": True, "model": True}
    sid = asr.begin(tmp_path, 16000)
    asr.feed(sid, base64.b64encode(b"\0" * 20000).decode())
    words = asr.end(sid)
    assert [w["w"] for w in words] == ["hello", "world"] and words[0]["s"] == 1.0
