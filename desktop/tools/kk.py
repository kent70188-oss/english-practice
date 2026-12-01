"""美式發音（CMU Pronouncing Dictionary，BSD 授權）→ KK 音標。用法：from kk import kk; kk("about") → "[əˋbaʊt]" """
import re
from pathlib import Path

V = {"AA": "ɑ", "AE": "æ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ", "EH": "ɛ", "EY": "e", "IH": "ɪ", "IY": "i", "OW": "o", "OY": "ɔɪ", "UH": "ʊ", "UW": "u"}
C = {"B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f", "G": "g", "HH": "h", "JH": "dʒ", "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "r",
     "S": "s", "SH": "ʃ", "T": "t", "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ"}
ONSET = {"pl", "bl", "kl", "gl", "fl", "sl", "pr", "br", "tr", "dr", "kr", "gr", "fr", "θr", "ʃr", "sw", "tw", "kw", "dw", "gw", "θw", "sk", "sp", "st", "sm", "sn",
         "str", "spr", "skr", "spl", "skw", "pj", "bj", "kj", "fj", "mj", "vj", "hj", "gj", "nj", "lj"}
_D = None


def load(path=Path(__file__).with_name("cmudict.dict")):
    global _D
    if _D is None:
        _D = {}
        for line in path.read_text("utf-8").splitlines():
            w, _, ph = line.partition(" ")
            if "(" in w or w in _D:  # 只用第一種唸法
                continue
            _D[w] = ph.split("#")[0].split()
    return _D


def one(word):
    ph = load().get(word.lower())
    if not ph:
        return None
    segs = []  # [(音, 是母音, 重音)]
    for i, p in enumerate(ph):
        base, st = re.match(r"([A-Z]+)(\d?)", p).groups()
        if st:
            nxt = ph[i + 1][:2] if i + 1 < len(ph) else ""
            if base == "AH":
                s = "ʌ" if st != "0" else "ə"
            elif base == "ER":
                s = "ɝ" if st != "0" else "ɚ"
            elif base == "IY" and st == "0" and i == len(ph) - 1:
                s = "ɪ"  # happy → ˋhæpɪ
            elif base == "AO" and nxt == "R":
                s = "o"  # four → for
            else:
                s = V[base]
            segs.append([s, True, int(st)])
        else:
            segs.append([C[base], False, 0])
    vowels = [i for i, s in enumerate(segs) if s[1]]
    marks = {}
    if len(vowels) > 1:
        for k, vi in enumerate(vowels):
            st = segs[vi][2]
            if st not in (1, 2):
                continue
            prev = vowels[k - 1] if k else -1
            cons = [s[0] for s in segs[prev + 1:vi]]
            n = 0
            for m in range(min(3, len(cons)), 0, -1):  # 最長的合法字首子音
                cl = "".join(cons[-m:])
                if m == 1 and cons[-1] != "ŋ" or cl in ONSET:
                    n = m
                    break
            if k == 0:
                n = len(cons)
            marks[vi - n] = "ˋ" if st == 1 else "ˏ"
    return "".join(marks.get(i, "") + s[0] for i, s in enumerate(segs))


def kk(text):
    parts = []
    for w in re.findall(r"[A-Za-z']+", text):
        p = one(w)
        if p is None:
            return ""
        parts.append(p)
    return "[" + " ".join(parts) + "]" if parts else ""


if __name__ == "__main__":
    import sys

    for w in sys.argv[1:]:
        print(w, kk(w))
