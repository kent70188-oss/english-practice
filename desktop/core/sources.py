"""自動上網尋找歷屆英文試題

國中
  會考（103 年起）：心測中心 https://cap.rcpet.edu.tw/exam/{年}/{年}P_English.pdf、{年}P_Answer.pdf
  基測（90～102 年）：官方網站已關閉，改用學校網站 mtjh.tp.edu.tw 保存的「基測英文解答」PDF
                    （答案標在題號前面，作答時程式會遮住）
  文字詳解：同一學校網站的「會考英文閱讀解析」「基測英文解析」PDF（有才附上）
高中
  學測：大考中心「學測歷屆試題」列表
  指考（91～110 年）：大考中心「分科測驗（110 前指考）」列表
  統測：技專校院入學測驗中心「各科試題與標準答案公布」網頁（web1.tcte.edu.tw/EXAM/{年}_4y/），共同科目英文（4-00-E）
  警專：臺灣警察專科學校「歷屆考題」（exam.tpa.edu.tw），專科警員班正期學生組英文科；
        近年是「各科試題與答案」合併成一個 PDF，下載後再挑出英文科的頁面與答案
"""
import datetime
import re
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from urllib.parse import quote, unquote, urljoin

CAP_BASE = "https://cap.rcpet.edu.tw/exam"
SCHOOL_BASE = "https://www.mtjh.tp.edu.tw/wp-content/uploads/doc/basicexam"
CEEC_ORIGIN = "https://www.ceec.edu.tw"
CEEC_LISTS = {
    "gsat": f"{CEEC_ORIGIN}/xmfile?xsmsid=0J052424829869345634",
    "ast": f"{CEEC_ORIGIN}/xmfile?xsmsid=0J052427633128416650",
}

EXAMS = {
    "cap": {"name": "國中教育會考", "short": "會考", "level": "junior", "minutes": 60},
    "bctest": {"name": "國中基本學力測驗", "short": "基測", "level": "junior", "minutes": 60},
    "gsat": {"name": "大學學科能力測驗", "short": "學測", "level": "senior", "minutes": 100},
    "ast": {"name": "大學指定科目考試", "short": "指考", "level": "senior", "minutes": 80},
    "tvet": {"name": "四技二專統一入學測驗", "short": "統測", "level": "senior", "minutes": 100},
    "police": {"name": "警專入學考試", "short": "警專", "level": "senior", "minutes": 80},
    "cert": {"name": "英文檢定官方樣題", "short": "檢定", "level": "senior", "minutes": 75},
    "listen": {"name": "國中教育會考 英語聽力", "short": "會考聽力", "level": "junior", "minutes": 25},
    "listen_hs": {"name": "高中英語聽力測驗（大考中心）", "short": "高中英聽", "level": "senior", "minutes": 50},
    "listen_toefl": {"name": "TOEFL 托福聽力（ETS 官方練習卷）", "short": "托福聽力", "level": "senior", "minutes": 36},
}
TOEIC_URLS = [
    "https://www.ets.org/content/dam/ets-org/pdfs/toeic/toeic-listening-reading-sample-test.pdf",
    "https://www.mx.ets.org/content/dam/ets-org/pdfs/toeic/toeic-listening-reading-sample-test.pdf",
]
TCTE_BASE = "https://web1.tcte.edu.tw/EXAM"
TCTE_OLD = "https://exam2.tcte.edu.tw/EXAM"
TCK = "https://www.tck.com.tw/sites/exam"  # 補習班網站保存的統測試題與公告參考答案表（官網連結抓不到時的備援）
TPA_ORIGIN = "https://exam.tpa.edu.tw"
TPA_LIST = TPA_ORIGIN + "/p/403-1022-223-{page}.php?Lang=zh-tw"


def current_roc_year(today=None):
    return (today or datetime.date.today()).year - 1911


def school(name):
    return f"{SCHOOL_BASE}/{quote(name)}"


def url_exists(http, url):
    try:
        r = http(url, method="HEAD")
        if r.status in (403, 405):
            r = http(url)
        if not r.ok:
            return False
        return "html" not in r.headers.get("content-type", "").lower()
    except Exception:
        return False


def first_existing(http, urls):
    for u in urls:
        if url_exists(http, u):
            return u
    return None


def make_paper(exam, year, title, **extra):
    e = EXAMS[exam]
    return {
        "id": f"{exam}-{year}",
        "exam": exam,
        "examName": e["name"],
        "level": e["level"],
        "year": year,
        "title": title,
        "minutes": e["minutes"],
        **extra,
    }


# ---------- 會考 ----------
def cap_candidates(year):
    return {
        "paper": [f"{CAP_BASE}/{year}/{year}P_English.pdf", f"{CAP_BASE}/{year}/{year}P_English150dpi.pdf",
                  f"{CAP_BASE}/{year}/{year}P_English_150dpi.pdf", f"{CAP_BASE}/{year}/{year}P_English(150dpi).pdf",
                  f"{CAP_BASE}/{year}/{year}_English.pdf", school(f"{year}年會考英語試題.pdf"), school(f"{year}年會考英文試題.pdf"),
                  school(f"{year}年會考英語閱讀試題.pdf"), school(f"{year}年會考英文閱讀試題.pdf")],
        "answer": [f"{CAP_BASE}/{year}/{year}P_Answer.pdf", f"{CAP_BASE}/{year}/{year}_Answer.pdf"],
        "explain": [school(f"{year}年會考英文閱讀解析.pdf"), school(f"{year}年會考英語閱讀解析.pdf"), school(f"{year}年會考英文解析.pdf")],
    }


JR_NTNU = "https://jr.hs.ntnu.edu.tw/wp-content/uploads/2022/01"


def crawl_cap_reference(http, progress=None):
    """心測中心 111 年會考英語科閱讀參考試題本（心測中心同意非營利練習使用）"""
    paper = first_existing(http, [
        f"{CAP_BASE}/111c/" + quote("111年教育會考英語科閱讀參考試題本.pdf"),
        f"{CAP_BASE}/111c/" + quote("111年教育會考英語科參考試題本.pdf"),
        f"{JR_NTNU}/" + quote("05-111年教育會考英語科閱讀參考試題本.pdf"),
    ])
    answer = first_existing(http, [
        f"{CAP_BASE}/111c/" + quote("111年教育會考參考試題本答案一覽表.pdf"),
        f"{JR_NTNU}/" + quote("06-111年教育會考參考試題本答案一覽表10902修正公告版.pdf"),
    ]) if paper else None
    if not (paper and answer):
        return []
    p = make_paper("cap", 111, "111 年會考 英語閱讀參考試題本", paperUrl=paper, answerUrl=answer, source="心測中心參考試題本", round="參考題本")
    p["id"] = "cap-111-ref"
    return [p]


def crawl_cap(http, progress=None, from_year=103, to_year=None):
    to_year = to_year or current_roc_year()
    years = list(range(to_year, from_year - 1, -1))
    done = [0]

    def job(y):
        c = cap_candidates(y)
        paper = first_existing(http, c["paper"])
        answer = first_existing(http, c["answer"]) if paper else None
        explain = first_existing(http, c["explain"]) if paper and answer else None
        done[0] += 1
        progress and progress(f"會考：已檢查 {done[0]}/{len(years)} 個年度")
        if not (paper and answer):
            return None
        src = "心測中心" if paper.startswith(CAP_BASE) else "心測中心答案＋學校網站保存的試題"
        return make_paper("cap", y, f"{y} 年國中教育會考 英語（閱讀）", paperUrl=paper, answerUrl=answer, explainUrl=explain, source=src)

    with ThreadPoolExecutor(4) as ex:
        res = [p for p in ex.map(job, years) if p]
    try:
        res += crawl_cap_reference(http, progress)
    except Exception:
        pass
    return res


# ---------- 基測 ----------
def bctest_candidates(year):
    rounds = ["第一次", "第二次"] if year <= 100 else ["", "第一次"]
    return [
        {
            "round": r,
            "paper": [school(f"{year}年{r}基測{k}.pdf") for k in ("英文解答", "英語解答", "英文試題解答")],
            "explain": [school(f"{year}年{r}基測{k}.pdf") for k in ("英文解析", "英語解析")],
        }
        for r in rounds
    ]


def crawl_bctest(http, progress=None, from_year=90, to_year=102):
    jobs = [(y, c) for y in range(to_year, from_year - 1, -1) for c in bctest_candidates(y)]
    done = [0]

    def job(arg):
        y, c = arg
        paper = first_existing(http, c["paper"])
        explain = first_existing(http, c["explain"]) if paper else None
        done[0] += 1
        progress and progress(f"基測：已檢查 {done[0]}/{len(jobs)} 份")
        if not paper:
            return None
        rnd = c["round"] or "第一次"
        p = make_paper("bctest", y, f"{y} 年{c['round']}國中基測 英語", paperUrl=paper, answerUrl=None, inlineKey=True,
                       explainUrl=explain, source="學校網站保存（mtjh.tp.edu.tw）", round=c["round"])
        p["id"] = f"bctest-{y}-{2 if rnd == '第二次' else 1}"
        return p

    with ThreadPoolExecutor(4) as ex:
        res = [p for p in ex.map(job, jobs) if p]
    out, seen = [], set()
    for p in res:  # 101 年後「X年基測」與「X年第一次基測」可能是同一份
        if p["id"] not in seen:
            seen.add(p["id"])
            out.append(p)
    return out


# ---------- 學測、指考 ----------
EXAM_WORDS = {"gsat": re.compile(r"學測|學科能力"), "ast": re.compile(r"指考|指定科目")}
OTHER_SUBJECT = re.compile(r"國文|數學|數甲|數乙|社會|自然|國寫|歷史|地理|公民|物理|化學|生物")


def strip_tags(s):
    s = re.sub(r"<script[\s\S]*?</script>", " ", s, flags=re.I)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", s)))


SUBJECTS = ["國文", "英文", "數學", "數甲", "數乙", "社會", "自然", "國寫", "歷史", "地理", "公民", "物理", "化學", "生物"]


def _last_subject(text):
    best, pos = None, -1
    for sub in SUBJECTS:
        i = text.rfind(sub)
        if i > pos:
            best, pos = sub, i
    return best


def parse_ceec_list_html(html, exam="gsat", base_url=CEEC_ORIGIN):
    found = []
    for m in re.finditer(r"<a\b[^>]*href\s*=\s*[\"']([^\"']+?\.pdf)[\"'][^>]*>(.*?)</a>", html, flags=re.I | re.S):
        href = m.group(1).replace("&amp;", "&")
        link_text = strip_tags(m.group(2))
        url = urljoin(base_url, href)
        name = re.sub(r"\s+", "", unquote(href.split("/")[-1]))
        before = strip_tags(html[max(0, m.start() - 900): m.start()])
        # 科目：檔名 > 檔名代碼 02- > 這一列最近出現的科目名稱
        if OTHER_SUBJECT.search(name):
            continue
        if "英文" in name or re.search(r"english", name, re.I):
            english = True
        elif re.match(r"02-", name):
            english = True
        else:
            english = _last_subject(before[-400:]) == "英文"
        if not english:
            continue
        other = EXAM_WORDS["ast" if exam == "gsat" else "gsat"]
        if other.search(name) or (not EXAM_WORDS[exam].search(name) and other.search(before[-300:]) and not EXAM_WORDS[exam].search(before[-300:])):
            continue
        both = name + " " + link_text
        if re.search(r"評分|非選|答題卷|答案卷", both):
            continue
        if re.search(r"答案|解答|ans", both, re.I):
            kind = "answer"
        elif re.search(r"試卷|試題|題本|paper", both, re.I) or re.match(r"^(\d{2}-)?\d{2,3}(english)?\.pdf$", name, re.I):
            kind = "paper"
        else:
            continue
        ym = (re.search(r"(\d{2,3})(?:學測|指考)", name) or re.match(r"(?:\d{2}-)?(\d{2,3})", name)
              or re.search(r"(\d{2,3})\s*學年度[^\d]*$", before[-300:]) or re.search(r"(\d{2,3})\s*學年度", before[-300:]))
        if not ym:
            continue
        year = int(ym.group(1))
        if 80 <= year <= 200:
            found.append({"year": year, "kind": kind, "url": url, "name": name})
    return found


def merge_ceec(found, exam="gsat"):
    by_year = {}
    for f in found:
        by_year.setdefault(f["year"], {}).setdefault(f["kind"], f["url"])
    out = []
    for year, e in by_year.items():
        if "paper" in e and "answer" in e:
            label = "學測" if exam == "gsat" else "指考"
            out.append(make_paper(exam, year, f"{year} 學年度{label} 英文考科", paperUrl=e["paper"], answerUrl=e["answer"], source="大考中心"))
    return sorted(out, key=lambda p: -p["year"])


def crawl_ceec(http, exam="gsat", progress=None, max_pages=30):
    label = EXAMS[exam]["short"]
    found, last_sig, empty = [], None, 0
    for page in range(1, max_pages + 1):
        progress and progress(f"{label}：讀取大考中心列表第 {page} 頁")
        try:
            r = http(f"{CEEC_LISTS[exam]}&page={page}")
        except Exception:
            break
        if not r.ok:
            break
        html = r.text
        sig = "|".join(re.findall(r"href\s*=\s*[\"'][^\"']+?\.pdf[\"']", html, flags=re.I))
        if sig and sig == last_sig:  # 超過最後一頁時網站會重複回傳同一頁
            break
        last_sig = sig
        found += parse_ceec_list_html(html, exam)
        empty = 0 if ".pdf" in html.lower() else empty + 1
        if empty >= 2:
            break
    return merge_ceec(found, exam)


# ---------- 統測（四技二專統一入學測驗，共同科目英文） ----------
SKIP_LINK = re.compile(r"研討會|疑義|確認說明|組距|簡章|\.docx?$|\.odt$", re.I)
ANSWER_LINK = re.compile(r"答案|ans|standard|標準", re.I)


def decode_link(href):
    """web1.tcte.edu.tw 的下載連結是 downloader.php?obj=<base64(網址編碼的檔名)>，解出檔名方便判斷"""
    m = re.search(r"[?&]obj=([^&#]+)", href)
    if not m:
        return unquote(href.rsplit("/", 1)[-1])
    try:
        import base64

        raw = unquote(m.group(1))
        raw += "=" * (-len(raw) % 4)
        return unquote(base64.b64decode(raw).decode("utf-8", "replace"))
    except Exception:
        return href


def anchors(html, base_url):
    """(網址, 連結文字＋圖片說明＋title, 檔名)"""
    out = []
    for m in re.finditer(r"<a\b([^>]*)>(.*?)</a>", html, flags=re.S | re.I):
        attrs, inner = m.group(1), m.group(2)
        h = re.search(r"href\s*=\s*[\"']([^\"']+)[\"']", attrs, flags=re.I)
        if not h or h.group(1).startswith(("#", "javascript:", "mailto:")):
            continue
        href = urljoin(base_url, unescape(h.group(1)).strip())
        extra = " ".join(re.findall(r"(?:title|alt)\s*=\s*[\"']([^\"']*)[\"']", attrs + inner, flags=re.I))
        out.append((href, (strip_tags(inner) + " " + extra).strip(), decode_link(href)))
    return out


def parse_tcte_year_page(html, base_url):
    """在「共同科 英文（4-00-E）」這一列找出試題與答案的連結"""
    paper = answer = None
    rows = re.split(r"<tr\b", html, flags=re.I)
    for row in rows:
        text = strip_tags(row)
        compact = re.sub(r"\s+", "", text)
        if not (re.search(r"4-00-E|00-E", compact, re.I) or ("共同" in compact and "英文" in compact and "國文" not in compact)):
            continue
        links = [a for a in anchors(row, base_url) if not SKIP_LINK.search(a[1] + " " + a[2])]
        # 有的連結只有圖示，依欄位順序：試題在前、答案在後
        for href, label, fname in links:
            key = label + " " + fname
            if ANSWER_LINK.search(key):
                answer = answer or href
            elif re.search(r"\.pdf$|downloader|試題|題目", key + href, re.I):
                paper = paper or href
        if paper and not answer and len(links) >= 2:
            answer = links[1][0] if links[0][0] == paper else None
        if paper and answer:
            break
    return paper, answer


def crawl_tvet(http, progress=None, from_year=99, to_year=None):
    to_year = to_year or current_roc_year()
    years = list(range(to_year, from_year - 1, -1))
    done = [0]

    def job(y):
        found = None
        for url in (f"{TCTE_BASE}/{y:03d}_4y/", f"{TCTE_BASE}/{y:03d}_4y/index.html"):
            try:
                r = http(url)
            except Exception:
                continue
            if r.ok and "html" in r.headers.get("content-type", "html").lower():
                paper, answer = parse_tcte_year_page(r.text, url)
                if paper and answer:
                    found = (paper, answer)
                    break
        if not found:  # 固定檔名：官網 {年}_4y/{年}-4y-00-e.pdf；答案另外找（官網或補習班公告的參考答案表）
            paper = first_existing(http, [f"{TCTE_BASE}/{y:03d}_4y/{y}-4y-00-e.pdf", f"{TCTE_OLD}/{y:03d}_4y/{y}-4y-00-e.pdf",
                                          f"{TCK}/{y}_4g/e/{y}-4y-00-e.pdf"])
            if paper:
                stem = f"{TCTE_BASE}/{y:03d}_4y/{y}-4y-00-e"
                answer = first_existing(http, [f"{stem}-ans.pdf", f"{stem}-standard.pdf", f"{stem}_ans.pdf", f"{TCTE_BASE}/{y:03d}_4y/{y}-4y-ans-00-e.pdf",
                                               f"{TCK}/{y}_4g/e/tck-{y}-4y-00-e.pdf"])
                if answer:
                    found = (paper, answer)
        done[0] += 1
        progress and progress(f"統測：已檢查 {done[0]}/{len(years)} 個年度")
        if not found:
            return None
        return make_paper("tvet", y, f"{y} 學年度統測 共同科目英文", paperUrl=found[0], answerUrl=found[1], source="技專校院入學測驗中心")

    with ThreadPoolExecutor(4) as ex:
        return [p for p in ex.map(job, years) if p]


# ---------- 警專（專科警員班正期學生組，英文科） ----------
def parse_tpa_list(html, base_url=TPA_ORIGIN):
    """歷屆考題列表：回傳 [(期別, 文章網址)]"""
    out = []
    for href, label, _ in anchors(html, base_url):
        if "正期" not in label or not re.search(r"試題|考題", label):
            continue
        m = re.search(r"第\s*(\d+)\s*期", label)
        if m and re.search(r"/p/40[1-6]-", href):
            out.append((int(m.group(1)), href))
    return out


def parse_tpa_item(html, base_url):
    """單一期別的頁面：找英文科試題／答案，或「各科試題與答案」合併檔"""
    paper = answer = combined = None
    for href, label, fname in anchors(html, base_url):
        if not re.search(r"\.pdf", href + fname, re.I) and "/var/file/" not in href:
            continue
        key = label + " " + fname
        if "英文" in key and not ANSWER_LINK.search(key):
            paper = paper or href
        elif ANSWER_LINK.search(key) and re.search(r"各科|英文|答案", key) and "試題" not in key:
            answer = answer or href
        elif re.search(r"各科", key) or ("試題" in key and ANSWER_LINK.search(key)):
            combined = combined or href
    paper = paper or combined
    answer = answer or combined
    return paper, answer


def crawl_police(http, progress=None, max_pages=6):
    items = {}
    for page in range(1, max_pages + 1):
        progress and progress(f"警專：讀取歷屆考題列表第 {page} 頁")
        try:
            r = http(TPA_LIST.format(page=page))
        except Exception:
            break
        if not r.ok:
            break
        new = [(n, u) for n, u in parse_tpa_list(r.text) if n not in items]
        if not new:
            break
        items.update(dict(new))

    def job(arg):
        n, url = arg
        try:
            r = http(url)
            paper, answer = parse_tpa_item(r.text, url) if r.ok else (None, None)
        except Exception:
            paper = answer = None
        if not (paper and answer):
            return None
        year = n + 70  # 第 44 期 = 114 學年度
        return make_paper("police", year, f"警專第 {n} 期（{year} 學年度）正期組 英文", paperUrl=paper, answerUrl=answer,
                          source="臺灣警察專科學校", round=f"第 {n} 期", period=n, split="英文", **{"id": f"police-{n}"})

    with ThreadPoolExecutor(4) as ex:
        return [p for p in ex.map(job, sorted(items.items(), reverse=True)) if p]


# ---------- 會考英語聽力：試題本 PDF＋語音檔（mp3 或壓縮檔）＋參考答案（答案表的「聽力」欄） ----------
def parse_cap_year_page(html, base_url):
    """會考年度頁：找「英語（聽力）」試題本 PDF 和語音檔（mp3／壓縮檔，連結文字常是「含音檔壓縮檔」）"""
    paper = audio = None
    links = anchors(html, base_url)
    for i, (href, label, fname) in enumerate(links):
        key = label + " " + fname
        if "報讀" in key or "點字" in key or "NVDA" in key.upper():
            continue
        is_audio = bool(re.search(r"\.(zip|mp3)(\?|$)", href, re.I)) or "音檔" in key or "語音" in key
        near_listen = "聽力" in key or "listen" in key.lower() or (i > 0 and "聽力" in links[i - 1][1])
        if is_audio and near_listen:
            audio = audio or href
        elif is_audio and not audio and "英" in key:
            audio = href
        elif not is_audio and re.search(r"\.pdf(\?|$)", href, re.I) and ("聽力" in key or re.search(r"listen", fname, re.I)):
            paper = paper or href
    return paper, audio


def cap_listen_guesses(y):
    base = f"{CAP_BASE}/{y}/{y}"
    papers = [f"{base}P_Listen.pdf", f"{base}P_Listening.pdf", f"{base}P_EnglishListening.pdf", f"{base}P_English_Listening.pdf",
              f"{base}P_EnglishL.pdf", f"{base}P_ListenEnglish.pdf"]
    audios = [f"{base}P_Listen.zip", f"{base}P_Listening.zip", f"{base}P_EnglishListening.zip", f"{base}P_Listen.mp3",
              f"{base}P_Listening.mp3", f"{base}_Listen.zip", f"{base}P_EnglishListening.mp3"]
    return papers, audios


def crawl_cap_listen(http, progress=None, from_year=102, to_year=None):
    to_year = to_year or current_roc_year()
    years = list(range(to_year, from_year - 1, -1))

    def job(y):
        paper = audio = None
        for page in (f"{CAP_BASE}/{y}/{y}exam.html", f"https://cap.rcpet.edu.tw/{y}capexam.html", f"{CAP_BASE}/{y}/index.html"):
            try:
                r = http(page)
            except Exception:
                continue
            if r.ok:
                pp, aa = parse_cap_year_page(r.text, page)
                paper, audio = paper or pp, audio or aa
            if paper and audio:
                break
        if not (paper and audio):  # 網頁讀不到時，試常見的檔名
            gp, ga = cap_listen_guesses(y)
            paper = paper or first_existing(http, gp)
            audio = audio or (first_existing(http, ga) if paper else None)
        if not (paper and audio):
            return None
        answer = first_existing(http, [f"{CAP_BASE}/{y}/{y}P_Answer.pdf", f"{CAP_BASE}/{y}/{y}_Answer.pdf"])
        if not answer:
            return None
        p = make_paper("listen", y, f"{y} 年國中教育會考 英語（聽力）", paperUrl=paper, answerUrl=answer, audioUrl=audio,
                       source="心測中心", listen=True)
        p["id"] = f"listen-cap-{y}"
        return p

    progress and progress("聽力：檢查會考英語聽力")
    with ThreadPoolExecutor(4) as ex:
        return [p for p in ex.map(job, years) if p]


# ---------- 高中英語聽力測驗（大考中心）：試題示例＋語音檔＋參考答案 ----------
CEEC_LISTEN_PAGES = [
    f"{CEEC_ORIGIN}/xmdoc/cont?xsmsid=0J018576253614017417&sid=0M200595497962808262",  # 108 課綱試題示例
    f"{CEEC_ORIGIN}/xmfile?xsmsid=0J018576253614017417",
]


def parse_ceec_listen(html, base_url):
    out = []
    for row in re.split(r"<tr\b", html, flags=re.I)[1:]:
        text = re.sub(r"\s+", "", strip_tags(row))
        m = re.search(r"(試題示例|參考試卷)(\d+|[一二三四五六七八九十]+)", text)
        y = re.search(r"(1\d\d|9\d)", re.sub(r"\d+課綱", "", text))
        if not m:
            continue
        paper = audio = answer = None
        for href, label, fname in anchors(row, base_url):
            key = label + " " + fname
            if "NVDA" in key.upper():
                continue
            if re.search(r"\.(mp3|zip)(\?|$)", href, re.I) or "語音" in key or "音檔" in key:
                audio = audio or href
            elif "答案" in key:
                answer = answer or href
            elif re.search(r"試題|示例|試卷", key) or re.search(r"\.pdf(\?|$)", href, re.I):
                paper = paper or href
        if paper and audio and answer:
            out.append({"n": m.group(1) + m.group(2), "year": int(y.group(1)) if y else None, "paper": paper, "audio": audio, "answer": answer})
    return out


def crawl_ceec_listen(http, progress=None):
    progress and progress("聽力：檢查大考中心高中英聽試題示例")
    found = {}
    for url in CEEC_LISTEN_PAGES:
        try:
            r = http(url)
        except Exception:
            continue
        if r.ok:
            for x in parse_ceec_listen(r.text, url):
                found.setdefault(x["n"], x)
    out = []
    for n, x in found.items():
        p = make_paper("listen_hs", x["year"], f"高中英語聽力測驗 {n}", paperUrl=x["paper"], answerUrl=x["answer"], audioUrl=x["audio"],
                       source="大考中心", listen=True, round=n)
        p["id"] = "listen-hs-" + re.sub(r"\W", "", n)
        out.append(p)
    return sorted(out, key=lambda p: -(p.get("year") or 0))


# ---------- TOEFL iBT 官方練習卷（ETS 教師資源）：聽力 Module 1、2，含音檔 ----------
ETS_TOEFL = "https://www.ets.org/content/dam/ets-org/pdfs/toefl/"
TOEFL_TESTS = [
    ("pt1", "練習卷 1", "toefl-ibt-full-length-practice-test-1.pdf", "student-practice-test-1-audio-files.zip"),
    ("pt2", "練習卷 2", "toefl-ibt-full-length-practice-test-2.pdf", "student-practice-test-2-audio-files.zip"),
    ("tp1", "教師版練習卷 1", "toefl-ibt-teachers-resources-practice-test-1.pdf", "teacher-practice-test-1-audio-file.zip"),
    ("tp2", "教師版練習卷 2", "toefl-ibt-teachers-resources-practice-test-2.pdf", "teacher-practice-test-2-audio-file.zip"),
    ("tp3", "教師版練習卷 3", "toefl-ibt-teachers-resources-practice-test-3.pdf", "teacher-practice-test-3-audio.zip"),
    ("tp4", "教師版練習卷 4", "toefl-ibt-teachers-resources-practice-test-4.pdf", "teacher-practice-test-4-audio-files.zip"),
    ("tp5", "教師版練習卷 5", "toefl-ibt-teachers-resources-practice-test-5.pdf", "teacher-practice-test-5-audio-files.zip"),
]


def crawl_toefl_listen(http, progress=None):
    progress and progress("聽力：檢查 TOEFL 官方練習卷")

    def job(t):
        tid, name, pdf, zipf = t
        if not url_exists(http, ETS_TOEFL + pdf):
            return []
        out = []
        for m in (1, 2):
            p = make_paper("listen_toefl", None, f"TOEFL {name} 聽力 Module {m}", paperUrl=ETS_TOEFL + pdf, answerUrl=ETS_TOEFL + pdf,
                           audioUrl=ETS_TOEFL + zipf, source="ETS 官網", listen=True, split="toefl", module=m,
                           label=f"TOEFL {name}", round=f"{name}・Module {m}")
            p["id"] = f"listen-toefl-{tid}-m{m}"
            out.append(p)
        return out

    with ThreadPoolExecutor(4) as ex:
        return [p for res in ex.map(job, TOEFL_TESTS) for p in res]


# ---------- 英文檢定：官方公開樣題（只供個人練習，從官網下載，不另外散布） ----------
CAMBRIDGE = [
    # (id, 名稱, 教師手冊（內含紙本樣題）, 閱讀樣題答案, 時間)
    ("cert-a2-key", "劍橋 A2 Key（KET）", "504505-a2-key-handbook-2020.pdf", "697380-a2-key-reading-sample-1-answer-key.pdf", 60),
    ("cert-a2-key-schools", "劍橋 A2 Key for Schools（KET）", "504506-a2-key-for-schools-handbook-2020.pdf", "697384-a2-key-for-schools-reading-sample-1-answer-key.pdf", 60),
    ("cert-b1-preliminary", "劍橋 B1 Preliminary（PET）", "168150-b1-preliminary-teachers-handbook.pdf", "697388-b1-preliminary-reading-sample-test-1-answer-key.pdf", 45),
    ("cert-b1-preliminary-schools", "劍橋 B1 Preliminary for Schools（PET）", "168143-cambridge-english-preliminary-for-schools-teachers-handbook.pdf",
     "697392-b1-preliminary-for-schools-reading-sample-test-1-answer-key.pdf", 45),
]
CAMBRIDGE_BASES = ["https://www.cambridgeenglish.org/Images/", "https://www.cambridgeenglish.org/images/"]


def crawl_cert(http, progress=None):
    out = []
    for pid, name, handbook, key, minutes in CAMBRIDGE:
        paper = first_existing(http, [b + handbook for b in CAMBRIDGE_BASES])
        if not paper:
            continue
        answer = first_existing(http, [b + key for b in CAMBRIDGE_BASES]) or paper
        p = make_paper("cert", None, f"{name} 官方紙本樣題（閱讀）", paperUrl=paper, answerUrl=answer, source="Cambridge English 官網",
                       split="cambridge", label=name.split("（")[0].replace("劍橋 ", "劍橋 "), round="官方樣題・閱讀", minutes=minutes)
        p["id"] = pid
        out.append(p)
    progress and progress("英文檢定：檢查官方樣題")
    toeic = first_existing(http, TOEIC_URLS)
    if toeic:
        p = make_paper("cert", None, "TOEIC 多益 官方樣題（閱讀 101～200 題）", paperUrl=toeic, answerUrl=toeic, source="ETS 官網",
                       split="toeic", label="TOEIC", round="多益官方樣題・閱讀", minutes=75)
        p["id"] = "cert-toeic-sample"
        out.insert(0, p)
    return out


def crawl_all(http, progress=None):
    errors = []
    jobs = {
        "cap": lambda: crawl_cap(http, progress),
        "bctest": lambda: crawl_bctest(http, progress),
        "gsat": lambda: crawl_ceec(http, "gsat", progress),
        "ast": lambda: crawl_ceec(http, "ast", progress),
        "tvet": lambda: crawl_tvet(http, progress),
        "listen": lambda: crawl_cap_listen(http, progress),
        "listen_hs": lambda: crawl_ceec_listen(http, progress),
        "listen_toefl": lambda: crawl_toefl_listen(http, progress),
        "police": lambda: crawl_police(http, progress),
        # 英文檢定官方樣題（多益、劍橋）版面沒辦法在卷子上作答，已經拿掉
    }
    results = {}
    with ThreadPoolExecutor(7) as ex:
        futs = {k: ex.submit(f) for k, f in jobs.items()}
        for k, f in futs.items():
            try:
                results[k] = f.result()
            except Exception as e:
                results[k] = []
                errors.append(f"{EXAMS[k]['short']}：{e}")
    papers = [p for k in jobs for p in results[k]]
    return {"papers": papers, "errors": errors, "counts": {k: len(v) for k, v in results.items()}, "sources": list(jobs),
            "updatedAt": datetime.datetime.now().isoformat()}
