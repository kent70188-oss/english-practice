"""英語影片：抓官方 YouTube 頻道的最新影片清單（YouTube 官方公開的頻道 RSS），存成 data/videos-yt.json。
App 用 YouTube 官方嵌入播放器播放（youtube-nocookie.com），不下載影片。
用法：python web_youtube.py <data 資料夾>"""
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

# id、分類（跟 renderer/videos.json 的地區一致）、名稱、頻道（UC 開頭的 ID 或 @帳號）、程度、說明（自己寫的）
CHANNELS = [
    ("yt-btn", "au", "BTN Behind the News", "UCcbE7twlpJfQVF2dO21fB1A", "初中級",
     "澳洲 ABC 給學生看的新聞，每則幾分鐘，講話清楚，最適合練澳洲腔。"),
    ("yt-abcin", "au", "ABC News In-depth", "UCxcrzzhQDj5zKJbXfIscCtg", "中高級",
     "澳洲 ABC 的深度報導：澳洲社會、生活費、工作、環境議題，講得清楚、有英文字幕。"),
    ("yt-aussie", "au", "Aussie English", "video:q3bj7Cey5ns", "初中級",
     "澳洲老師 Pete 的頻道：澳洲口音、俚語、文化，很多打工度假和移居的主題。"),
    ("yt-bbcle", "uk", "BBC Learning English", "@bbclearningenglish", "初級～中高級",
     "BBC 的英語教學頻道：6 Minute English、新聞英語、日常會話、職場短劇。"),
    ("yt-dwdoc", "uk", "DW Documentary", "UCW39zufHfsuGgpLviKh297Q", "中高級",
     "德國之聲的英語紀錄片：歷史、科學、旅遊、社會議題。"),
    ("yt-ted", "world", "TED", "UCAuUUnT6oDeKwE6v1NGQxug", "中級～高級",
     "各國講者的演講，大多有英文字幕，也常有中文字幕。"),
    ("yt-teded", "world", "TED-Ed", "UCsooa4yRKGN_zEE8iknghZA", "中級",
     "TED 的教育動畫：每支約五分鐘，用動畫講科學、歷史、語言的小知識，英文清楚、有字幕。"),
    # 12/24 使用者要求影片頁也加成人節目：只收性學家、治療師的官方頻道（性教育、伴侶關係），不收色情內容
    ("yt-perel", "night", "Esther Perel（18+）", "UC4eN7PS9mi8__4EYxy6VpFw", "中高級",
     "伴侶治療師 Esther Perel 的官方頻道：慾望、外遇、長期關係裡的親密感，有真實諮商片段和問答。18 歲以上。"),
    ("yt-sexplanations", "night", "Sexplanations（18+）", "UCkxMlA7rt-mnIc1AjbyAsPw", "中級",
     "臨床性學家 Lindsey Doe 博士的性教育頻道：用科學、直接的方式回答各種性與身體的問題，每支幾分鐘。18 歲以上。"),
    ("yt-drjess", "night", "Sex with Dr. Jess（18+）", "UCJxRSLUEy_zK0YWaH1iiiUQ", "中級",
     "加拿大性學家 Jess O'Reilly 博士的頻道：伴侶溝通、性生活、關係建議（頻道 2023 年後沒有新影片，以前的影片都可以看）。18 歲以上。"),
    ("yt-fraser", "night", "Dr. Cheryl Fraser（18+）", "UCxUrfX3mFzjTmu2WtdSOeYw", "中級",
     "加拿大心理學家、性治療師 Cheryl Fraser 博士的頻道：長期伴侶怎麼維持熱情、性慾不合、溝通技巧。18 歲以上。"),
]
# 不放的影片（例如跟未成年有關的主題）
SKIP_VIDEOS = {"-jPoxBqpT_g"}  # 已經從 YouTube 下架（media_check.py 查到 404）
SHORT = re.compile(r"(?i)#shorts?\b")  # Shorts 不收（MEDIA_RULES.md）
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "media": "http://search.yahoo.com/mrss/"}
UA = {"User-Agent": "Mozilla/5.0 (english-practice; +https://github.com/kent70188-oss/english-practice)", "Accept-Language": "en"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def channel_id(spec):
    if spec.startswith("UC"):
        return spec
    if spec.startswith("video:"):  # 用頻道上的某一支影片找出頻道 ID
        html = get(f"https://www.youtube.com/watch?v={spec[6:]}")
        m = re.search(r'"channelId":"(UC[\w-]{22})"', html) or re.search(r'"externalChannelId":"(UC[\w-]{22})"', html)
        if not m:
            raise ValueError(f"找不到 {spec} 的頻道 ID")
        return m.group(1)
    html = get(f"https://www.youtube.com/{spec}")
    # 先看頁面本身的頻道（canonical、externalId），頁面上推薦的其他頻道 ID 不能拿來用（之前 @TEDEd 誤抓成 TED）
    m = (re.search(r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', html)
         or re.search(r'"externalId":"(UC[\w-]{22})"', html)
         or re.search(r'"channelId":"(UC[\w-]{22})"', html))
    if not m:
        raise ValueError(f"找不到 {spec} 的頻道 ID")
    return m.group(1)


def fetch(spec):
    cid = channel_id(spec)
    root = ET.fromstring(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"))
    out = []
    for e in root.findall("a:entry", NS):
        vid = e.findtext("yt:videoId", "", NS)
        title = e.findtext("a:title", "", NS)
        if not vid or not title:
            continue
        desc = (e.findtext("media:group/media:description", "", NS) or "").strip().split("\n")[0][:200]
        out.append({"id": vid, "title": title, "date": e.findtext("a:published", "", NS)[:10], "desc": desc})
    return cid, out


def zh_titles(chans):
    """影片標題的中文：在這裡先翻好（App 打開影片頁就不用等翻譯，也不會被翻譯網站擋）"""
    todo = [v for c in chans for v in c["videos"] if not v.get("zh")]
    if not todo:
        return
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from core import translate
        from core.net import Http
        from core.s2t import tw_terms  # 標題翻譯常出現大陸用語（視頻、播客……），換成台灣用語
        http = Http()
        for i in range(0, len(todo), 20):
            part = todo[i:i + 20]
            res = translate.translate_lines(http, [v["title"] for v in part], raise_error=True)
            for v, z in zip(part, res):
                if z and re.search(r"[\u4e00-\u9fff]", z):
                    v["zh"] = tw_terms(z.strip())
            time.sleep(1.5)
    except Exception as e:  # noqa: BLE001
        print(f"影片標題翻譯被擋，下次再翻：{e}")


def main(data):
    f = Path(data) / "videos-yt.json"
    old = json.loads(f.read_text("utf-8")) if f.exists() else {}
    old_ch = {c["id"]: c for c in old.get("channels", [])}
    chans = []
    used = {}
    for cid_, group, name, spec, level, desc in CHANNELS:
        try:
            ytid, vids = fetch(spec)
            if ytid in used:  # 兩個項目對到同一個頻道，代表頻道 ID 找錯了
                raise ValueError(f"頻道 ID 跟「{used[ytid]}」重複，可能找錯頻道")
            used[ytid] = name
            if not vids:
                raise ValueError("頻道沒有影片")
            # 留住以前抓過的影片（RSS 只有最新 15 支），最多 40 支
            vids = [v for v in vids if v["id"] not in SKIP_VIDEOS]
            seen = {v["id"] for v in vids}
            vids += [v for v in old_ch.get(cid_, {}).get("videos", []) if v["id"] not in seen]
            oldzh = {v["id"]: v.get("zh") for v in old_ch.get(cid_, {}).get("videos", []) if v.get("zh")}
            for v in vids:
                v.setdefault("zh", oldzh.get(v["id"], ""))
            vids = [v for v in vids if not SHORT.search(v["title"] + " " + v.get("desc", ""))][:40]
            print(f"{name}：{len(vids)} 支")
        except Exception as e:
            print(f"{name}：抓不到（{e}），沿用上次的清單")
            ytid, vids = old_ch.get(cid_, {}).get("yt", ""), old_ch.get(cid_, {}).get("videos", [])
        chans.append({"id": cid_, "group": group, "name": name, "yt": ytid, "level": level, "desc": desc, "videos": vids})
        time.sleep(1)
    zh_titles(chans)
    f.write_text(json.dumps({"updated": time.strftime("%Y-%m-%d %H:%M"), "channels": chans}, ensure_ascii=False, separators=(",", ":")), "utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
