"""不需金鑰：在 YouTube 搜尋講解影片，並從影片的「說明欄時間標記」「章節」「標題」找出每一題的講解時間點"""
import json
import re
from datetime import datetime
from urllib.parse import quote

YT_HEADERS = {"Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8", "Cookie": "CONSENT=YES+1; SOCS=CAI"}
EXAM_WORDS = {"cap": "會考", "bctest": "基測", "saa": "學力檢測", "gsat": "學測", "ast": "指考", "tvet": "統測", "police": "警專", "listen": "會考英聽"}


def queries_for(meta):
    y = meta.get("year")
    exam = meta.get("exam")
    if exam == "cap":
        return [f"{y}會考英文 詳解", f"{y}會考 英語 閱讀 解析"]
    if exam == "bctest":
        return [f"{y}年{meta.get('round') or ''}基測 英文 詳解", f"{y}基測英文"]
    if exam == "gsat":
        return [f"{y}學測英文 詳解", f"{y}學測 英文 解題"]
    if exam == "ast":
        return [f"{y}指考英文 詳解", f"{y}指考 英文 解題"]
    if exam == "listen":
        return [f"{y}會考英聽 詳解", f"{y}會考 英語聽力 解析"]
    if exam == "tvet":
        return [f"{y}統測英文 詳解", f"{y}統測 英文 解析"]
    if exam == "cert":
        return ["TOEIC 多益 官方樣題 閱讀 解析", "TOEIC sample test reading answers explained"]
    if exam == "police":
        return [f"警專{meta.get('round') or ''} 英文 詳解", f"{y}警專英文 解析"]
    return [f"{meta.get('title', '')} 英文 詳解"]


def extract_json_var(html, name):
    """取出網頁中的 JSON，例如 var ytInitialData = {...};"""
    idx = html.find(name)
    if idx < 0:
        return None
    start = html.find("{", idx)
    if start < 0:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(html[start:])
        return obj
    except ValueError:
        return None


def walk(obj, key):
    out = []
    stack = [obj]
    while stack:
        o = stack.pop()
        if isinstance(o, dict):
            for k, v in o.items():
                if k == key:
                    out.append(v)
                else:
                    stack.append(v)
        elif isinstance(o, list):
            stack.extend(reversed(o))
    return out


def text_of(t):
    if not t:
        return ""
    return t.get("simpleText") or "".join(r.get("text", "") for r in t.get("runs", []))


def parse_search_results(html):
    data = extract_json_var(html, "ytInitialData")
    if not data:
        return []
    vids = []
    for v in walk(data, "videoRenderer"):
        if isinstance(v, dict) and v.get("videoId"):
            vids.append({
                "videoId": v["videoId"],
                "title": text_of(v.get("title")),
                "channel": text_of(v.get("ownerText")) or text_of(v.get("longBylineText")),
                "length": text_of(v.get("lengthText")),
            })
    return vids


def relevance(video, meta):
    """依標題判斷影片是否在講這份試卷（0 表示不相關）"""
    t = re.sub(r"\s+", "", video["title"])
    if str(meta.get("year")) not in t:
        return 0
    word = EXAM_WORDS.get(meta.get("exam"))
    if word and word not in t:
        return 0
    if not re.search(r"英文|英語|English", t, re.I):
        return 0
    if re.search(r"國文|數學|社會|自然|物理|化學", t):
        return 0
    rnd = meta.get("round")
    if meta.get("exam") == "bctest" and rnd and re.search(r"第[一二]次", t) and rnd not in t:
        return 0
    s = 8
    if re.search(r"詳解|解析|解題|講解|解答|完整", t):
        s += 1
    if meta.get("exam") == "cap" and "聽力" in t:
        s -= 2
    return s


def to_seconds(ts):
    p = [int(x) for x in ts.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]


FW = str.maketrans("０１２３４５６７８９", "0123456789")


def questions_in(text):
    """從一行文字找出題號，支援：第1題、Q21、1.、第11-15題、41~44、(11-20)、第3、4題"""
    t = text.translate(FW)
    out = set()

    def add(a, b=None):
        a = int(a)
        b = int(b) if b is not None else a
        if 1 <= a <= b <= 80 and b - a <= 20:
            out.update(range(a, b + 1))

    rest = t
    for m in re.finditer(r"(?:第|Q|q|#)?\s*(\d{1,2})\s*(?:題)?\s*[-~～至到]\s*(?:第)?\s*(\d{1,2})(?!\d)\s*題?", t):
        add(m.group(1), m.group(2))
        rest = rest.replace(m.group(0), " ", 1)
    for m in re.finditer(r"第\s*([\d、,，\s]+?)\s*題", rest):
        for n in re.split(r"[、,，\s]+", m.group(1)):
            if n:
                add(n)
    rest2 = re.sub(r"第\s*[\d、,，\s]+?\s*題", " ", rest)
    for m in re.finditer(r"(?:Q|q|#)\s*(\d{1,2})(?!\d)|(?:^|\s|\()(\d{1,2})\s*[.、)）](?!\d)", rest2):
        add(m.group(1) or m.group(2))
    return sorted(out)


TS_RE = re.compile(r"(?<![\d:])((?:\d{1,2}:)?\d{1,2}:\d{2})(?![\d:])")


def parse_description_stamps(desc):
    stamps = []
    for line in (desc or "").splitlines():
        ts = TS_RE.findall(line)
        if not ts:
            continue
        qs = questions_in(TS_RE.sub(" ", line))
        if qs:
            stamps.append({"seconds": to_seconds(ts[0]), "qs": qs, "label": line.strip()[:60]})
    return stamps


def parse_chapters(data):
    out = []
    for c in walk(data or {}, "chapterRenderer"):
        if isinstance(c, dict):
            out.append({"seconds": round((c.get("timeRangeStartMillis") or 0) / 1000), "title": text_of(c.get("title"))})
    return out


def video_details(http, video_id):
    r = http(f"https://www.youtube.com/watch?v={video_id}&hl=zh-TW", headers=YT_HEADERS)
    if not r.ok:
        raise RuntimeError(f"YouTube HTTP {r.status}")
    html = r.text
    player = extract_json_var(html, "ytInitialPlayerResponse") or {}
    data = extract_json_var(html, "ytInitialData") or {}
    vd = player.get("videoDetails") or {}
    return {"description": vd.get("shortDescription", ""), "chapters": parse_chapters(data)}


def find_explanations(http, meta, progress=None, max_videos=6):
    seen = {}
    last_err = None
    for q in queries_for(meta):
        progress and progress(f"YouTube 搜尋：{q}")
        try:
            r = http(f"https://www.youtube.com/results?search_query={quote(q)}&hl=zh-TW", headers=YT_HEADERS)
            for v in parse_search_results(r.text):
                s = relevance(v, meta)
                if s > 0 and v["videoId"] not in seen:
                    seen[v["videoId"]] = {**v, "score": s}
        except Exception as e:
            last_err = e
    if not seen and last_err:
        raise RuntimeError(f"無法連到 YouTube：{last_err}")
    videos = sorted(seen.values(), key=lambda v: -v["score"])[:max_videos]
    per_q = {}

    def add(q, entry):
        lst = per_q.setdefault(str(q), [])
        if not any(x["videoId"] == entry["videoId"] for x in lst):
            lst.append(entry)

    for i, v in enumerate(videos, 1):
        progress and progress(f"讀取影片時間標記 {i}/{len(videos)}")
        try:
            det = video_details(http, v["videoId"])
        except Exception:
            det = {"description": "", "chapters": []}
        stamps = parse_description_stamps(det["description"])
        for ch in det["chapters"]:
            qs = questions_in(ch["title"])
            if qs:
                stamps.append({"seconds": ch["seconds"], "qs": qs, "label": ch["title"]})
        v["stampCount"] = len(stamps)
        base = {"videoId": v["videoId"], "title": v["title"], "channel": v["channel"]}
        for st in stamps:
            for q in st["qs"]:
                add(q, {**base, "seconds": st["seconds"], "label": st["label"]})
        if not stamps:  # 一題一支影片：標題含「第 N 題」
            tq = questions_in(re.sub(r"\d{2,3}\s*(年|學年度)?", " ", v["title"], count=1))
            if 0 < len(tq) <= 10:
                v["stampCount"] = len(tq)
                for q in tq:
                    add(q, {**base, "seconds": 0, "label": "整支影片講解此題"})
    for lst in per_q.values():
        lst.sort(key=lambda x: x["seconds"] == 0)
    return {
        "videos": [{k: v.get(k) for k in ("videoId", "title", "channel", "length", "stampCount")} for v in videos],
        "perQuestion": per_q,
        "searchedAt": datetime.now().isoformat(),
    }
