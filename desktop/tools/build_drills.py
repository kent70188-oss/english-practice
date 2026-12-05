"""聽力小練習：數字聽力（價錢、電話、時間、日期、地址、容易聽錯的數字）、發音分辨（ship／sheep…）→ renderer/drills.json
題目用固定的亂數產生（每次建出來都一樣），整句會用 AI 語音錄好（web_ex_audio.py）。"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
R = random.Random(20261205)
ONES = "zero one two three four five six seven eight nine".split()
DIG = {str(i): w for i, w in enumerate(ONES)}
DIG["0"] = "oh"
MONTHS = "January February March April May June July August September October November December".split()
ORD = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth", 10: "tenth", 11: "eleventh", 12: "twelfth", 13: "thirteenth", 14: "fourteenth", 15: "fifteenth", 16: "sixteenth", 17: "seventeenth", 18: "eighteenth", 19: "nineteenth", 20: "twentieth", 21: "twenty-first", 22: "twenty-second", 23: "twenty-third", 24: "twenty-fourth", 25: "twenty-fifth", 26: "twenty-sixth", 27: "twenty-seventh", 28: "twenty-eighth", 29: "twenty-ninth", 30: "thirtieth", 31: "thirty-first"}


TEENS = "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def words(n):
    """數字唸法（AI 語音直接唸文字，不會把 $、: 唸錯）"""
    if n < 10:
        return ONES[n]
    if n < 20:
        return TEENS[n - 10]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else "-" + ONES[n % 10])
    return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " and " + words(n % 100))


def money(d, c):
    return f"{words(d)} dollar{'s' if d != 1 else ''}" + (f" {words(c)}" if c else "")


def opts(ans, wrong):
    w = []
    for x in wrong:
        if x != ans and x not in w:
            w.append(x)
    return [ans] + w[:3]


def price():
    d = R.choice([2, 3, 4, 5, 7, 8, 9, 12, 13, 14, 15, 16, 17, 18, 19, 23, 34, 45, 60, 85])
    c = R.choice([0, 5, 15, 20, 30, 40, 50, 60, 75, 80, 90, 95])
    ans = f"${d}.{c:02d}"
    swap = {13: 30, 14: 40, 15: 50, 16: 60, 17: 70, 18: 80, 19: 90, 30: 13, 40: 14, 50: 15, 60: 16, 70: 17, 80: 18, 90: 19}
    wrong = [f"${swap.get(d, d + 1)}.{c:02d}", f"${d}.{swap.get(c, (c + 10) % 100):02d}", f"${swap.get(d, d + 2)}.{swap.get(c, (c + 5) % 100):02d}", f"${d + 1}.{c:02d}"]
    sp = money(d, c)
    say = R.choice([f"That'll be {sp}, thanks.", f"It's {sp} altogether.", f"The total comes to {sp}."])
    return {"say": say, "ans": ans, "opts": opts(ans, wrong)}


def phone():
    n = "04" + "".join(R.choice("0123456789") for _ in range(8))
    show = f"{n[:4]} {n[4:7]} {n[7:]}"
    spoken = ", ".join(" ".join(DIG[c] for c in part) for part in show.split())
    wrong = []
    for _ in range(6):
        k = R.randrange(2, 10)
        m = n[:k] + R.choice([c for c in "0123456789" if c != n[k]]) + n[k + 1:]
        wrong.append(f"{m[:4]} {m[4:7]} {m[7:]}")
    return {"say": f"My number is {spoken}.", "ans": show, "opts": opts(show, wrong)}


def tm():
    h = R.randrange(1, 13)
    m = R.choice([0, 5, 10, 15, 20, 30, 40, 45, 50])
    ans = f"{h}:{m:02d}"
    if m == 0:
        spoken = f"{words(h)} o'clock"
    elif m == 15:
        spoken = f"quarter past {words(h)}"
    elif m == 30:
        spoken = f"half past {words(h)}"
    elif m == 45:
        spoken = f"quarter to {words(h % 12 + 1)}"
    else:
        spoken = f"{words(h)} {'oh ' + ONES[m] if m < 10 else words(m)}"
    wrong = [f"{h}:{(m + 15) % 60:02d}", f"{h % 12 + 1}:{m:02d}", f"{(h - 2) % 12 + 1}:{m:02d}", f"{h}:{(m + 30) % 60:02d}"]
    if m == 45:
        wrong.insert(0, f"{h % 12 + 1}:15")
    if m == 30:
        wrong.insert(0, f"{h % 12 + 1}:30")
    say = R.choice([f"Your shift starts at {spoken}.", f"The bus leaves at {spoken}.", f"Can you come in at {spoken}?"])
    return {"say": say, "ans": ans, "opts": opts(ans, wrong)}


def date():
    mo = R.randrange(12)
    d = R.randrange(1, 29)
    ans = f"{d} {MONTHS[mo]}"
    near = {13: 30, 14: 24, 15: 5, 3: 13, 30: 13, 12: 20, 20: 12}
    wrong = [f"{near.get(d, d + 1)} {MONTHS[mo]}", f"{d} {MONTHS[(mo + 1) % 12]}", f"{d + 10 if d < 19 else d - 10} {MONTHS[mo]}", f"{d} {MONTHS[(mo + 6) % 12]}"]
    say = R.choice([f"The inspection is on the {ORD[d]} of {MONTHS[mo]}.", f"Your visa starts on the {ORD[d]} of {MONTHS[mo]}.", f"We pay you on the {ORD[d]} of {MONTHS[mo]}."])
    return {"say": say, "ans": ans, "opts": opts(ans, wrong)}


def addr():
    no = R.choice([12, 13, 14, 15, 16, 17, 18, 19, 30, 40, 50, 60, 70, 80, 90, 7, 23, 41, 56, 115, 250])
    st = R.choice(["George Street", "King Street", "Beach Road", "Hill Avenue", "Park Lane", "Ocean Drive", "River Road"])
    ans = f"{no} {st}"
    swap = {13: 30, 14: 40, 15: 50, 16: 60, 17: 70, 18: 80, 19: 90, 30: 13, 40: 14, 50: 15, 60: 16, 70: 17, 80: 18, 90: 19}
    wrong = [f"{swap.get(no, no + 1)} {st}", f"{no + 2} {st}", f"{swap.get(no, no + 10)} {st}", f"{no + 100} {st}"]
    sp = words(no) if no < 100 else f"{ONES[no // 100]} {words(no % 100)}"
    return {"say": f"The address is {sp} {st}.", "ans": ans, "opts": opts(ans, wrong)}


def teen():
    pairs = [(13, 30), (14, 40), (15, 50), (16, 60), (17, 70), (18, 80), (19, 90)]
    a, b = R.choice(pairs)
    n = R.choice([a, b])
    thing = R.choice(["dollars an hour", "kilos", "minutes", "people", "boxes", "kilometres"])
    ans = f"{n} {thing}"
    wrong = [f"{b if n == a else a} {thing}", f"{n + 1} {thing}", f"{(b if n == a else a) + 1} {thing}"]
    return {"say": f"It's about {words(n)} {thing}.", "ans": ans, "opts": opts(ans, wrong)}


GEN = [("price", "價錢", price), ("phone", "電話號碼", phone), ("time", "時間", tm), ("date", "日期", date), ("addr", "地址", addr), ("teen", "13 還是 30？", teen)]

PAIRS = [
    ("ship", "sheep", "i 短、ee 長"), ("live", "leave", "i 短、ea 長"), ("sit", "seat", "i 短、ea 長"), ("fill", "feel", "i 短、ee 長"),
    ("full", "fool", "u 短、oo 長"), ("pull", "pool", "u 短、oo 長"), ("bed", "bad", "e 嘴巴小、a 嘴巴張大"), ("pen", "pan", "e 嘴巴小、a 嘴巴張大"),
    ("men", "man", "e 嘴巴小、a 嘴巴張大"), ("cap", "cup", "a 嘴巴張大、u 短而放鬆"), ("hat", "hut", "a 嘴巴張大、u 短而放鬆"), ("light", "right", "l 舌尖頂上牙齦、r 舌頭捲起不碰"),
    ("lice", "rice", "l 舌尖頂上牙齦、r 舌頭捲起不碰"), ("play", "pray", "l 舌尖頂上牙齦、r 舌頭捲起不碰"), ("glass", "grass", "l 舌尖頂上牙齦、r 舌頭捲起不碰"), ("fly", "fry", "l 舌尖頂上牙齦、r 舌頭捲起不碰"), ("collect", "correct", "l 舌尖頂上牙齦、r 舌頭捲起不碰"),
    ("fan", "van", "f 不出聲、v 喉嚨震動"), ("fine", "vine", "f 不出聲、v 喉嚨震動"), ("berry", "very", "b 雙唇、v 上齒碰下唇"), ("best", "vest", "b 雙唇、v 上齒碰下唇"),
    ("think", "sink", "th 舌尖放齒間、s 舌尖在齒後"), ("thing", "sing", "th 舌尖放齒間、s 舌尖在齒後"), ("three", "tree", "th 舌尖放齒間、t 舌尖頂牙齦"), ("mouth", "mouse", "th 舌尖放齒間、s 舌尖在齒後"),
    ("walk", "work", "walk 的 al 像「喔」、work 的 or 捲舌"), ("law", "low", "aw 嘴巴張開、ow 嘴巴變圓"), ("sell", "shell", "s 舌尖在齒後、sh 嘴唇噘起"), ("sip", "ship", "s 舌尖在齒後、sh 嘴唇噘起"),
    ("bit", "beat", "i 短、ea 長"), ("bat", "bet", "a 嘴巴張大、e 嘴巴小"), ("sad", "said", "a 嘴巴張大、ai 唸 e"), ("cut", "cart", "u 短、ar 長"), ("hot", "hut", "o 嘴巴圓、u 放鬆"),
]


def main():
    num = []
    for key, name, f in GEN:
        seen = set()
        while len([x for x in num if x["k"] == key]) < 25:
            it = f()
            if it["say"] in seen or len(it["opts"]) < 3:
                continue
            seen.add(it["say"])
            num.append({"k": key, **it})
    pairs = [{"a": a, "b": b, "tip": t} for a, b, t in PAIRS]
    out = {"num": {"cats": [{"k": k, "name": n} for k, n, _ in GEN], "items": num}, "pairs": pairs}
    (ROOT / "renderer" / "drills.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"數字聽力 {len(num)} 題、發音分辨 {len(pairs)} 組")


if __name__ == "__main__":
    main()
