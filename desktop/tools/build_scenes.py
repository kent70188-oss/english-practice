"""把 tools/scenes_src.py 的場景單字轉成 renderer/scenes.json（加上 KK 音標、標出是不是 7000 單字裡的字）"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from kk import kk  # noqa: E402
from scenes_src import GROUPS, SCENES  # noqa: E402

v7 = {x["w"].lower(): x.get("l") for x in json.loads((ROOT / "renderer" / "v7000.json").read_text("utf-8"))}
MANUAL_KK = {"hairbrush": "[ˋhɛrˏbrʌʃ]", "housemate": "[ˋhaʊsˏmet]", "dustpan": "[ˋdʌstˏpæn]", "clothesline": "[ˋkloðzˏlaɪn]",
    "beanbag": "[ˋbinˏbæg]", "unfurnished": "[ʌnˋfɝnɪʃt]", "hoodie": "[ˋhʊdɪ]", "singlet": "[ˋsɪŋglɪt]", "thongs": "[θɔŋz]",
    "smashed avo": "[smæʃt ˋævo]", "BYO": "[ˏbiwaɪˋo]", "GP": "[ˏdʒiˋpi]", "stomachache": "[ˋstʌməkˏek]", "toothache": "[ˋtuθˏek]",
    "bushfire": "[ˋbʊʃˏfaɪr]", "heatwave": "[ˋhitˏwev]", "rideshare": "[ˋraɪdˏʃɛr]", "ute": "[jut]", "campervan": "[ˋkæmpɚˏvæn]",
    "learner's permit": "[ˋlɝnɚz ˋpɝmɪt]"}  # 發音字典沒收的複合字
out = {"groups": [{"id": g, "name": n} for g, n in GROUPS], "scenes": []}
seen_ids = set()
nokk = []
for sid, group, name, icon, desc, body in SCENES:
    assert sid not in seen_ids, sid
    seen_ids.add(sid)
    words = []
    for line in body.strip().splitlines():
        parts = line.split("|")
        assert len(parts) == 4, f"{sid}: {line}"
        e, w, pos, zh = (p.strip() for p in parts)
        k = kk(w) or MANUAL_KK.get(w, "")
        if not k:
            nokk.append(w)
        words.append({"w": w, "pos": pos, "zh": zh, "e": e, "k": k, **({"l": v7[w.lower()]} if w.lower() in v7 else {})})
    out["scenes"].append({"id": sid, "group": group, "name": name, "icon": icon, "desc": desc, "words": words})
(ROOT / "renderer" / "scenes.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
n = sum(len(s["words"]) for s in out["scenes"])
print(f"場景 {len(out['scenes'])} 個、單字 {n} 個；沒有 KK 的：{nokk}")
