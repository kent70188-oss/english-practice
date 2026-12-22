"""例行資料檢查：逐字稿（翻譯、對時、時間軸合理性、片頭）、簡體字、單字發音、字典、考卷翻譯"""
import collections
import glob
import json
import os
import re
import sys

data, repo = sys.argv[1], sys.argv[2]
s2t = json.load(open(f"{data}/s2t.json"))
# 只抓繁體幾乎不用的簡體字（們這個說時對會來還沒過頭發）
SIMP = set("们这个说时对会来还没过发经么为样问题现实学习练话语听读写难点见让给爱觉认识让员动声体国东车门长马鸟鱼风飞")
c = collections.Counter()
probs = collections.defaultdict(list)
for f in glob.glob(f"{data}/podcast/tr/*.json"):
    k = os.path.basename(f)[:-5]
    t = json.load(open(f))
    ls = t.get("lines", [])
    c["逐字稿"] += 1
    miss = sum(1 for l in ls if not (l.get("zh") or "").strip())
    if miss:
        c["有句子缺中文"] += 1
    if any(ch in SIMP for l in ls for ch in l.get("zh", "")):
        c["中文有簡體字（手機會自動轉，但資料應該修）"] += 1
    if t.get("timingBy") == "whisper":
        c["AI 對時"] += 1
        tm = t.get("timing") or {}
        tl = tm.get("lines") or []
        if len(tl) != len(ls):
            probs["時間軸句數跟逐字稿不同"].append(k)
            continue
        flat = [x for ws in tl for x in ws]
        back = sum(1 for a, b in zip(flat, flat[1:]) if b < a - 0.05)
        if back > len(flat) * 0.02:
            probs["時間軸倒退（字的時間沒有由小到大）"].append(k)
        try:
            rate = int(str(tm.get("rate", "100")).rstrip("%"))
            if rate < 60:
                probs[f"對到的比例偏低（<60%）"].append(f"{k} {rate}%")
        except ValueError:
            pass
        # 一句很長時間只有一個字、或一句唸太快（每秒超過 6 個字）
        for i, ws in enumerate(tl[:-1]):
            if len(ws) >= 8 and tl[i + 1] and ws[0] < tl[i + 1][0]:
                sp = len(ws) / max(0.1, tl[i + 1][0] - ws[0])
                if sp > 10:
                    probs["有句子擠在很短時間（多半是文字稿有、音檔沒唸的補充說明，例如 SBS 老師註解；不是時間軸跑掉）"].append(k)
                    break
        if any(l.get("intro") for l in ls):
            c["補了片頭"] += 1
        if t.get("engine") == "whisper":
            c["AI 聽寫"] += 1
    elif t.get("timing"):
        c["舊方法對時"] += 1
    else:
        c["還沒對時"] += 1
    if t.get("aiFailed"):
        c["AI 失敗過"] += 1
print("Podcast 逐字稿：", dict(c))
for p, v in probs.items():
    print(f"  ⚠ {p}：{len(v)} 集，例如 {v[:3]}")

# 每個節目最新幾集有沒有逐字稿
import hashlib

no_tr = []
try:
    _silent = set(json.load(open(f"{data}/podcast/silent.json")).get("silent", []))
except Exception:
    _silent = set()
for f in sorted(glob.glob(f"{data}/podcast/*.json")):
    if os.path.basename(f) in ("feeds.json", "updated.json", "ai.json", "silent.json"):
        continue
    eps = [e for e in json.load(open(f)).get("episodes", []) if e.get("audio") not in _silent]  # 整集沒聲音的不算
    def _mins(d):
        try:
            p = [int(x) for x in str(d or "").split(":")]
            return (p[0] * 60 + p[1] + p[2] / 60) if len(p) == 3 else (p[0] + p[1] / 60) if len(p) == 2 else p[0] / 60
        except Exception:
            return 0
    for e in eps[:3]:
        if _mins(e.get("duration")) > 180:  # 超過 3 小時的集數不做 AI 聽寫（web_asr.py 的 LONG_MAX_MIN）
            continue
        key = hashlib.sha1((e.get("audio") or e.get("link") or "").encode()).hexdigest()[:16]
        if os.path.exists(f"{data}/podcast/asr-part/{key}.json"):  # 長集數正在分段聽，還沒聽完
            continue
        if not os.path.exists(f"{data}/podcast/tr/{key}.json"):
            no_tr.append(os.path.basename(f)[:-5])
            break
print("最新 3 集裡還有沒逐字稿的節目：", len(set(no_tr)), sorted(set(no_tr))[:12])
print("ai.json：", "有" if os.path.exists(f"{data}/podcast/ai.json") else "還沒有（AI 步驟跑完新版才會產生）")

# 單字真人發音
try:
    w = json.load(open(f"{data}/words/index.json"))
    v7 = json.load(open(f"{repo}/v7000.json"))
    words = {x["w"].lower() for x in v7}
    missing_files = [k for k, v in w.items() if not os.path.exists(f"{data}/words/{v[0] if isinstance(v, list) else v}")]
    print(f"單字真人發音：{len(w)} / {len(words)} 個；索引指到不存在的檔案 {len(missing_files)} 個")
except Exception as ex:
    print("單字真人發音：還沒有", ex)

# 考卷翻譯
zh = glob.glob(f"{data}/papers/*/zh.json")
papers = json.load(open(f"{data}/catalog.json"))["papers"]
print(f"考卷：{len(papers)} 份，有翻譯 {len(zh)} 份")
bad = 0
for f in zh:
    t = open(f, encoding="utf-8").read()
    if any(ch in SIMP for ch in t):
        bad += 1
if bad:
    print(f"  ⚠ 考卷翻譯有簡體字：{bad} 份")

# 字典
d = glob.glob(f"{data}/dict/*.json.gz")
print(f"字典檔：{len(d)} 個")

# 網站大小：GitHub Pages 上限 1 GB，超過就不能更新網站
import subprocess
try:  # 只算有放進倉庫的檔案（本機沒進倉庫的音檔、快取不會發布）
    tracked = subprocess.run(["git", "-C", repo, "ls-files", "-z"], capture_output=True, check=True).stdout.decode().split("\0")
    size = sum(os.path.getsize(os.path.join(repo, f)) for f in tracked if f and os.path.isfile(os.path.join(repo, f)))
except Exception:
    size = sum(os.path.getsize(os.path.join(r, f)) for r, ds, fs in os.walk(repo) if ".git" not in r.split(os.sep) and "node_modules" not in r.split(os.sep) for f in fs)
print(f"網站大小：{size / 1e6:.0f} MB（上限 1000 MB）" + ("　⚠ 快滿了，要先清出空間再加新內容" if size > 940e6 else ""))
