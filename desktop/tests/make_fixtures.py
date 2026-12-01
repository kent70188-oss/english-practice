"""產生仿真的試題/答案 PDF，供解析器測試（內容為自編，非官方試題）"""
import json, os, random
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont('ZH', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', subfontIndex=0))
OUT = os.path.join(os.path.dirname(__file__), 'fixtures')
os.makedirs(OUT, exist_ok=True)
random.seed(7)
W, H = A4
L = 'ABCD'

def rand_key(n, letters=L):
    return [random.choice(letters) for _ in range(n)]

# ---------- 會考答案表：國文 42、英閱 43、英聽 21、數學 25、社會 54、自然 50 ----------
counts = {'國文': 42, '閱讀': 43, '聽力': 21, '數學': 25, '社會': 54, '自然': 50}
keys = {k: rand_key(v) for k, v in counts.items()}
cols = {'國文': 130, '閱讀': 200, '聽力': 260, '數學': 330, '社會': 400, '自然': 470}

c = canvas.Canvas(os.path.join(OUT, 'cap_answer.pdf'), pagesize=A4)
for page_rows in [range(1, 31), range(31, 55)]:
    c.setFont('ZH', 14)
    c.drawString(120, H - 50, '113年國中教育會考選擇題參考答案一覽表')
    c.setFont('ZH', 11)
    for name, x in cols.items():
        if name in ('閱讀', '聽力'):
            c.drawCentredString(x, H - 100, name)
        else:
            c.drawCentredString(x, H - 90, name)
    c.drawCentredString(230, H - 80, '英語')
    c.drawString(60, H - 90, '題號')
    y = H - 125
    for r in page_rows:
        c.drawRightString(80, y, str(r))
        for name, x in cols.items():
            if r <= counts[name]:
                c.drawCentredString(x, y, keys[name][r - 1])
        y -= 21
    c.showPage()
c.save()

# ---------- 會考英語試題本 ----------
c = canvas.Canvas(os.path.join(OUT, 'cap_paper.pdf'), pagesize=A4)
c.setFont('ZH', 20)
c.drawString(180, H - 120, '英語科閱讀試題本')
c.setFont('ZH', 12)
c.drawString(60, H - 200, '這是國中教育會考英語科閱讀試題本，試題本採雙面印刷，共 12 頁，有')
c.drawString(60, H - 218, '43 題選擇題，每題都只有一個正確或最佳的答案。')
c.showPage()
q = 1
while q <= 43:
    c.setFont('ZH', 11)
    y = H - 60
    if q == 1:
        c.drawString(50, y, '第一部分：單題 (第1-21題，共21題)'); y -= 30
    for _ in range(8):
        if q > 43: break
        c.drawString(50, y, f'{q}. Tom usually ______ to school by bus in the morning.')
        c.drawString(65, y - 16, '(A) go   (B) goes   (C) going   (D) went')
        y -= 80
        q += 1
    c.showPage()
c.save()

# ---------- 學測英文試題 ----------
c = canvas.Canvas(os.path.join(OUT, 'gsat_paper.pdf'), pagesize=A4)
lines = [
    '第 壹 部 分 ： 選 擇 題 （ 占 6 2 分 ）',
    '一 、 詞 彙 題 （ 占 1 0 分 ）',
    '說明：第1題至第10題，每題有4個選項，其中只有一個是正確或最適當的選項。',
]
for i in range(1, 11):
    lines += [f'{i}. The weather was so ______ that we stayed home.', '(A) pleasant (B) awful (C) mild (D) sunny']
lines += ['二 、 綜 合 測 驗 （ 占 1 0 分 ）', '說明：第11題至第20題，每題一個空格，請依文意選出最適當的一個選項。',
          'Many people enjoy hiking because it is ___11___ and healthy.']
for i in range(11, 21):
    lines += [f'{i}. (A) cheap (B) loud (C) rare (D) heavy']
lines += ['三 、 文 意 選 填 （ 占 1 0 分 ）',
          '說明：第21題至第30題，每題一個空格，請依文意在文章後所提供的(A)到(J)選項中分別選出最適當者。',
          'The museum ___21___ opened last year has become popular.']
lines += ['(A) which (B) visitors (C) ancient (D) display (E) rarely', '(F) famous (G) attract (H) since (I) local (J) designed']
lines += ['四 、 篇 章 結 構 （ 占 8 分 ）', '說明：第31題至第34題，每題一個空格。請依文意在文章後所提供的(A)到(D)選項中分別選出最適當者。']
for i in range(31, 35):
    lines += [f'Paragraph with blank ___{i}___ here.']
lines += ['五 、 閱 讀 測 驗 （ 占 2 4 分 ）', '說明：第35題至第46題，每題請分別根據各篇文章之文意選出最適當的一個選項。']
for i in range(35, 47):
    lines += [f'{i}. What is the main idea of the passage?', '(A) Food (B) Travel (C) Music (D) Sports']
lines += ['第 貳 部 分 ： 混 合 題 （ 占 1 0 分 ）', '說明：本部分共有1題組，選填題每題均不倒扣；非選擇題請在答案卷上作答。']
lines += ['47. Which word best fits? (A) yes (B) no (C) maybe (D) never', '48. 請寫出文中的一個英文單詞']
c.setFont('ZH', 10)
y = H - 50
for ln in lines:
    if y < 60:
        c.showPage(); c.setFont('ZH', 10); y = H - 50
    c.drawString(45, y, ln)
    y -= 17
c.showPage(); c.save()

gsat_key = {}
for i in range(1, 21): gsat_key[i] = random.choice(L)
letters_j = list('ABCDEFGHIJ'); random.shuffle(letters_j)
for i, ch in zip(range(21, 31), letters_j): gsat_key[i] = ch
for i, ch in zip(range(31, 35), random.sample('ABCD', 4)): gsat_key[i] = ch
for i in range(35, 48): gsat_key[i] = random.choice(L)

# ---------- 學測答案（直式三欄） ----------
c = canvas.Canvas(os.path.join(OUT, 'gsat_answer.pdf'), pagesize=A4)
c.setFont('ZH', 14)
c.drawString(150, H - 50, '115學年度學科能力測驗 英文考科選擇題答案')
c.setFont('ZH', 11)
for col, x in enumerate([80, 230, 380]):
    c.drawString(x, H - 90, '題號'); c.drawString(x + 50, H - 90, '答案')
for i in range(1, 48):
    col = (i - 1) // 16; row = (i - 1) % 16
    x = [80, 230, 380][col]; y = H - 115 - row * 20
    c.drawRightString(x + 20, y, str(i)); c.drawString(x + 58, y, gsat_key[i])
c.drawString(80, H - 470, '48 非選擇題')
c.showPage(); c.save()

json.dump({'cap_english': {str(i + 1): a for i, a in enumerate(keys['閱讀'])},
           'gsat': {str(k): v for k, v in gsat_key.items()}},
          open(os.path.join(OUT, 'expected.json'), 'w'), ensure_ascii=False, indent=1)
print('ok')

# ---------- 基測解答卷（答案印在題號前，有些與題號同一個文字塊，有些分開） ----------
bct_key = rand_key(45)
c = canvas.Canvas(os.path.join(OUT, 'bctest_paper.pdf'), pagesize=A4)
c.setFont('ZH', 13)
c.drawString(120, H - 50, '95學年度國中第一次基本學力測驗  英文領域')
c.setFont('ZH', 10)
c.drawString(50, H - 75, '第一部分：下列各題（題號1.～20.），請依據題意選出一個正確或最佳的答案。')
y = H - 100
FWL = {'A': 'Ａ', 'B': 'Ｂ', 'C': 'Ｃ', 'D': 'Ｄ'}
for i, a in enumerate(bct_key, 1):
    if y < 70:
        c.showPage(); c.setFont('ZH', 10); y = H - 50
    if i % 3 == 0:  # 答案與題號分成兩個文字塊
        c.drawString(50, y, f'（{FWL[a]}）')
        c.drawString(82, y, f'{i}. Spring is a wonderful season because ___ is warm.')
    else:
        c.drawString(50, y, f'（{FWL[a]}）{i}. This water is too hot to drink. Put some ___ in it.')
    c.drawString(70, y - 15, '(A) ice (B) oil (C) salt (D) sugar')
    y -= 38
c.showPage(); c.save()

# ---------- 學校整理的會考解析 ----------
c = canvas.Canvas(os.path.join(OUT, 'cap_explain.pdf'), pagesize=A4)
c.setFont('ZH', 10)
y = H - 50
lines = ['105 學年度國中會考 英語領域', '第一部分：單題（第1-15 題，共15 題）']
for i in range(1, 6):
    lines += [f'{i}. My cat got excited when it saw the boy ___ the birds.', '(A) catches (B) catching (C) to catch (D) caught',
              f'【中譯】第{i}題的中文翻譯。', f'【解析】第{i}題：see + 受詞 + Ving，故選【B】。']
lines += ['(6-7)', '【文章翻譯】這是第6-7題題組的文章翻譯。']
for i in range(6, 8):
    lines += [f'{i}. What is the reading mainly about?', '(A) Food (B) Travel (C) Music (D) Sports', f'【解析】第{i}題的解析。']
for ln in lines:
    if y < 60:
        c.showPage(); c.setFont('ZH', 10); y = H - 50
    c.drawString(45, y, ln); y -= 17
c.showPage(); c.save()

exp = json.load(open(os.path.join(OUT, 'expected.json')))
exp['bctest'] = {str(i + 1): a for i, a in enumerate(bct_key)}
json.dump(exp, open(os.path.join(OUT, 'expected.json'), 'w'), ensure_ascii=False, indent=1)
print('ok2')
