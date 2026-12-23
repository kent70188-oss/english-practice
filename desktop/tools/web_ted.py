"""TED 雙字幕清單：TED 官方播放清單裡「有官方英文＋繁體中文字幕、也有 YouTube 官方影片」的演講，存成 data/videos-ted.json。
影片用 YouTube 官方嵌入播放器播，字幕由手機直接向 TED 的公開字幕讀；這裡只存標題和編號，不下載影片、不存字幕。
TED 規定（CC BY-NC-ND）：非商業、標明出處並連回 TED、不改內容。所以沒有官方繁中字幕的演講不收，也不用機器翻譯補。
用法：python web_ted.py <data 資料夾>（清單很少變，不排進自動更新，要加演講時再跑）"""
import concurrent.futures as cf
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

# TED 官方播放清單（編號/網址名稱），前面的排前面
PLAYLISTS = ["655/great_ted_talks_for_language_practice", "171/the_most_popular_ted_talks_of_all_time", "81/ted_in_3_minutes",
             "865/10_inspiring_talks_on_travel_and_culture", "337/talks_for_the_thoughtful_traveler", "691/the_way_we_work",
             "8/a_better_you", "300/the_love_of_lifelong_learning", "228/how_language_changes_over_time", "321/a_simple_guide_to_forming_healthy_habits",
             "259/talks_to_give_you_a_confidence", "467/short_talks_to_watch_during_your_coffee_break", "55/talks_for_foodies",
             "59/animals_that_amaze", "181/the_most_popular_science_talks", "244/on_friendship", "137/shawn_achor_work_happier", "60/work_smarter"]
UA = {"User-Agent": "Mozilla/5.0 (english-practice)"}
# YouTube 版比 TED 原版多的秒數（固定片頭＋片尾）；不在這個範圍代表片頭不一樣或剪接不同，字幕對不準，不收
DIFF = (12, 22)


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def page(slug, lang=""):
    h = get(f"https://www.ted.com/talks/{slug}" + (f"?language={lang}" if lang else ""))
    v = json.loads(re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S)[1])["props"]["pageProps"]["videoData"]
    return v


def talk(slug):
    try:
        v = page(slug)
        p = v["videoPlayerData"]
        p = json.loads(p) if isinstance(p, str) else p
        ext, langs = p.get("external") or {}, {x["languageCode"] for x in p["languages"]}
        m = re.search(r"project_masters/(\d+)/", ((p["resources"].get("hls") or {}).get("stream") or ""))
        if not m or ext.get("service") != "YouTube" or not {"en", "zh-tw"} <= langs or p.get("nativeLanguage") != "en":
            return slug, "沒有 YouTube 版或繁中字幕"
        dur = json.loads(get(f"https://hls.ted.com/project_masters/{m[1]}/metadata.json"))["domains"][0]["duration"]
        diff = round(float(ext["duration"]) - dur, 1)
        if not DIFF[0] <= diff <= DIFF[1]:
            return slug, f"片頭長度不同（{diff}）"
        z = page(slug, "zh-tw")
        zh = z["title"] if re.search(r"[\u4e00-\u9fff]", z["title"]) else ""
        return slug, {"id": ext["code"], "title": v["title"], "zh": zh, "sp": v["presenterDisplayName"], "date": v["publishedAt"][:10],
                      "len": round(dur), "m": int(m[1]), "d": diff, "k": slug}
    except Exception as e:  # noqa: BLE001
        return slug, f"讀不到（{e}）"


def main(data):
    slugs = []
    for pl in PLAYLISTS:
        try:
            slugs += re.findall(r"/talks/([a-z0-9_]+)", get(f"https://www.ted.com/playlists/{pl}"))
        except Exception as e:  # noqa: BLE001
            print(pl, e)
        time.sleep(.3)
    slugs = [s for s in dict.fromkeys(slugs) if not re.fullmatch(r"talk_\d+", s)]
    vids, seen, no = [], set(), {}
    with cf.ThreadPoolExecutor(4) as ex:
        for s, r in ex.map(talk, slugs):
            if isinstance(r, str):
                no[r[:6]] = no.get(r[:6], 0) + 1
            elif r["id"] not in seen:
                seen.add(r["id"])
                vids.append(r)
    f = Path(data) / "videos-ted.json"
    print(f"候選 {len(slugs)}，收 {len(vids)}；不收：{no}")
    if len(vids) < 30:
        sys.exit("太少，可能網站改版，不覆蓋")
    f.write_text(json.dumps({"updated": time.strftime("%Y-%m-%d"), "channel": {
        "id": "yt-ted2", "group": "app", "name": "TED 雙字幕", "yt": "", "level": "中級～高級",
        "desc": "經典 TED 演講，影片下面有英文和繁體中文兩行字幕（TED 官方翻譯），不會擋到畫面。", "videos": vids}}, ensure_ascii=False, separators=(",", ":")), "utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
