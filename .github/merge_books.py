"""書單 data/books/index.json 兩邊都改了：一本一本合併（12/29 自動更新跑 3 小時，存檔時用舊書單蓋掉剛修好的紅樓夢）。
只有一邊改的用改過的那邊；兩邊都改同一本，用網站上的（下次自動更新會重算進度）。用法：python3 merge_books.py 原本 網站上 這次 輸出"""
import json
import sys

base, up, mine = ({b["id"]: b for b in json.load(open(p, encoding="utf-8"))["books"]} for p in sys.argv[1:4])
out = []
for i in [*up, *(k for k in mine if k not in up)]:
    a, u, m = base.get(i), up.get(i), mine.get(i)
    x = m if u == a else u
    if x:
        out.append(x)
open(sys.argv[4], "w", encoding="utf-8").write(json.dumps({"books": out}, ensure_ascii=False, separators=(",", ":")))
