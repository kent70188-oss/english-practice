"""長集數分段聽：時間不夠先存起來、下次接著聽，最後拼起來的字時間要連續"""
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import web_asr  # noqa: E402


def fake_rec(audio, name=None):
    # 每 2 秒一個字（時間從這一段的開頭算）
    n = len(audio) / 16000
    return [{"w": f"w{i}", "s": float(i * 2), "e": float(i * 2 + 1)} for i in range(int(n // 2))], n


def test_listen_parts(tmp_path, monkeypatch):
    monkeypatch.setattr(web_asr, "PART_SEC", 60)
    audio = np.zeros(16000 * 200, np.float32)  # 200 秒
    # 第一次：時間快到了，一段都不能聽
    assert web_asr.listen_parts(tmp_path, "k", audio, fake_rec, time.time()) is None
    # 第二次：時間夠，全部聽完
    words, dur = web_asr.listen_parts(tmp_path, "k", audio, fake_rec, time.time() + 3600)
    assert round(dur) == 200
    starts = [w["s"] for w in words]
    assert starts == sorted(starts) and len(set(starts)) == len(starts)  # 不重複、不倒退
    assert starts[0] == 0 and starts[-1] >= 190
    gaps = [b - a for a, b in zip(starts, starts[1:])]
    assert max(gaps) <= 4  # 切點附近沒有漏字


def test_resume_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(web_asr, "PART_SEC", 60)
    audio = np.zeros(16000 * 200, np.float32)
    calls = []

    def rec(a, name=None):
        calls.append(len(a) / 16000)
        return fake_rec(a, name)

    # 只給一段的時間：deadline 設在「聽完一段後就不夠」
    t = [0]
    monkeypatch.setattr(web_asr.time, "time", lambda: t[0])
    def rec_tick(a, name=None):
        t[0] += 10 * 60  # 每聽一段過 10 分鐘
        return rec(a, name)
    assert web_asr.listen_parts(tmp_path, "k", audio, rec_tick, 12 * 60 + 6 * 60) is None
    p = json.loads((tmp_path / "podcast" / "asr-part" / "k.json").read_text())
    assert 0 < p["next"] < 200 and p["words"]
    n1 = len(calls)
    words, _ = web_asr.listen_parts(tmp_path, "k", audio, rec_tick, t[0] + 3600)
    assert len(calls) > n1 and words[-1]["s"] >= 190
