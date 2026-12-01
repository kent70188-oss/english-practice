"""仿警專「各科試題與答案」合併 PDF（內容為自編，非官方試題）：國文 1 頁、英文 3 頁、答案表 1 頁（含各科）"""
import json, os, random
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont('ZH', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', subfontIndex=0))
OUT = os.path.join(os.path.dirname(__file__), 'fixtures')
random.seed(11)
W, H = A4
single = [random.choice('ABCD') for _ in range(30)]
multi = [''.join(sorted(random.sample('ABCDE', random.randint(1, 4)))) for _ in range(10)]
key = {i + 1: a for i, a in enumerate(single + multi)}
key[38] = 'C'  # 備註更正
multi_print = list(multi)
multi_print[7] = 'CE'

c = canvas.Canvas(os.path.join(OUT, 'police_all.pdf'), pagesize=A4)
def head(subject, page, total):
    c.setFont('ZH', 10)
    c.drawString(50, H - 40, f'第 {page} 頁，共 {total} 頁')
    c.drawString(50, H - 58, f'臺灣警察專科學校 114 學年度專科警員班第 44 期正期學生組新生入學考試{subject}科試題')
head('國文', 1, 1)
c.drawString(50, H - 90, '壹、單選題：（一）30 題，題號自第 1 題至第 30 題，每題 2 分，計 60 分。')
c.drawString(50, H - 110, '1. 下列文句何者正確？ (A) 甲 (B) 乙 (C) 丙 (D) 丁')
c.showPage()
words = 'apple banana cherry grape lemon mango melon orange peach pear'.split()
q = 1
for pg in range(1, 4):
    head('英文', pg, 3)
    y = H - 90
    if pg == 1:
        c.drawString(50, y, '壹、單選題：（一）30 題，題號自第 1 題至第 30 題，每題 2 分，計 60 分。'); y -= 18
        c.drawString(50, y, '（二）未作答者不給分，答錯者不倒扣。'); y -= 24
    while y > 90 and q <= 40:
        if q == 31:
            if pg == 3 or y < 200:
                pass
            c.drawString(50, y, '貳、多重選擇題：（一）10 題，題號自第 31 題至第 40 題，每題 4 分，計 40 分。'); y -= 18
            c.drawString(50, y, '（二）每題五個選項各自獨立，只錯一個選項可得一半分數，錯兩個或兩個以上選項不給分。'); y -= 24
        c.setFont('Helvetica', 11)
        c.drawString(50, y, f'{q}. The {words[q % 10]} on the table is ______ than the one in the box.'); y -= 16
        opts = 'ABCDE' if q > 30 else 'ABCD'
        x = 70
        for L in opts:
            c.drawString(x, y, f'({L}) {words[(q + ord(L)) % 10]}'); x += 90
        y -= 24
        c.setFont('ZH', 10)
        q += 1
        if q == 16 and pg == 1: break
        if q == 31 and pg == 2: break
    c.showPage()
# 答案頁：各科
c.setFont('ZH', 10)
y = H - 50
c.drawString(50, y, '臺灣警察專科學校 114 學年度專科警員班第 44 期正期學生組新生入學考試'); y -= 18
c.drawString(50, y, '科目：國文'); y -= 16
c.drawString(50, y, '題號 ' + ' '.join(f'第{i}題' for i in range(1, 11))); y -= 14
c.drawString(50, y, '答案 ' + ' '.join(random.choice('ABCD') for _ in range(10))); y -= 26
c.drawString(50, y, '科目：英文'); y -= 16
c.drawString(50, y, '一、單選題'); y -= 16
for r in range(3):
    nums = range(r * 10 + 1, r * 10 + 11)
    c.drawString(50, y, '題號 ' + ' '.join(f'第{i}題' for i in nums)); y -= 14
    c.drawString(50, y, '答案 ' + '   '.join(single[i - 1] for i in nums)); y -= 20
c.drawString(50, y, '二、多重選擇題'); y -= 16
for r in range(2):
    nums = range(31 + r * 5, 36 + r * 5)
    c.drawString(50, y, '題號 ' + ' '.join(f'第{i}題' for i in nums)); y -= 14
    c.drawString(50, y, '答案 ' + '   '.join(multi_print[i - 31] for i in nums)); y -= 20
c.drawString(50, y, '備註：第38題原答案CE，更正為C。 114/5/27'); y -= 26
c.drawString(50, y, '科目：甲組數學'); y -= 16
c.drawString(50, y, '題號 ' + ' '.join(f'第{i}題' for i in range(1, 6))); y -= 14
c.drawString(50, y, '答案 A B C D A')
c.showPage()
c.save()
json.dump({str(k): v for k, v in key.items()}, open(os.path.join(OUT, 'police_key.json'), 'w'))
print('ok', key)
