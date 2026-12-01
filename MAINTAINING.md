# 英文練習（手機版）維護說明

給接手的人（或新的 Claude 對話）：看完這份就知道網站怎麼運作、怎麼檢查、怎麼修。

- 網站：https://kent70188-oss.github.io/english-practice/
- 全部使用繁體中文（畫面、翻譯、說明都不能出現簡體字）。
- 這是電腦版「英文練習」（Windows，pywebview）的手機網頁版。**電腦版原始碼不在這個倉庫**；這裡只有建置好的網頁和自動更新用的工具。

## 檔案結構

| 位置 | 內容 |
|---|---|
| 根目錄的 `*.js`、`*.css`、`index.html` | 建置好的網頁（由電腦版的 renderer 加上手機版的 `bridge.js`、`web.js`、`web.css` 組成）。直接改這裡會在下次從原始碼建置時被蓋掉，原始碼也要一起改。 |
| `bridge.js` | 手機版的資料來源：讀 `data/` 的靜態 JSON，進度存在手機的 localStorage／IndexedDB。 |
| `web.js`、`web.css` | 手機專用：下方選單自動隱藏、上方播放列、考卷縮放、逐字稿全螢幕、「上次打開之後的更新」提示。 |
| `v7000.json` | 7000 單字（大考中心高中英文參考詞彙表 6 級，含 KK 音標）。 |
| `data/catalog.json`、`data/papers/` | 歷屆考卷（PDF、翻譯 `zh.json`）。 |
| `data/media/` | 考卷聽力音檔。 |
| `data/podcast/*.json` | 每個 Podcast 節目的集數；`feeds.json` 節目清單；`updated.json` 最近更新時間和集數清單。 |
| `data/podcast/tr/<sha1(音檔網址)前16碼>.json` | 每一集的逐字稿：`lines`（en、zh，`intro`／`outro` 是 AI 補的片頭片尾），`timing`（每句每個字的開始秒數），`timingBy: "whisper"` 表示 AI 對過時間，`engine: "whisper"` 表示整份是 AI 聽寫。 |
| `data/podcast/ai.json` | 哪些集數 AI 對好時間（sync）／AI 聽寫（ai）。 |
| `data/words/` | 單字真人發音（維基共享資源），`index.json` 是索引。 |
| `data/dict/` | 字典。 |
| `data/s2t.json` | 簡轉繁對照表（手機上顯示前會再轉一次）。 |
| `builder/core/podcast.py` | **Podcast 節目清單（FEEDS）**，group：`au` 澳洲生活／新聞／文化／澳洲英語，`whv` 澳洲打工度假，`general` 一般英語，`bbc`，`voa`。 |
| `builder/tools/` | 自動更新用的程式（見下面）。 |

## 自動更新（.github/workflows/update.yml）

每 2 小時（UTC 每雙數小時 41 分），或改 `.github/run-now` 推上去時，GitHub Actions 會依序：

1. 抓新的 Podcast 集數和官方逐字稿（`build_web_data.py --podcasts`）
2. 檢查新考卷、壓縮聽力音檔、產生 7000 單字例句
3. **AI 語音辨識**（`web_asr.py`，faster-whisper small.en）：每個節目最新 15 集，聽出每個字的時間；有官方逐字稿就對時並補片頭片尾，沒有就整集聽寫。音檔用 ffmpeg 解碼（不要改回 PyAV，新版 PyAV 會讓它每集都失敗）。
4. 先存一次
5. 翻譯考卷和逐字稿（`--zh`，補缺的中文）
6. 7000 單字真人發音（`web_words_audio.py`）
7. 存回網站

需要 ffmpeg（workflow 裡有安裝）。單一集失敗會在逐字稿標 `aiFailed`，失敗兩次就不再試。

## 例行檢查清單

1. Actions 最近幾次有沒有失敗：`gh run list -w update.yml`，看 log 裡的 `✗`。
2. 資料：逐字稿缺中文、簡體字、時間軸倒退或對到比例 <60%、片頭有沒有補、單字發音檔是否存在、新節目抓不抓得到（RSS 失效或 itunes-search 找錯節目）。
3. 手機版（390×844）：每個分頁、每個按鈕點一次，沒有錯誤、不超出畫面、沒有 undefined／NaN。
4. 上網找：澳洲各方面、澳洲打工度假各方面、一般英語學習的新 Podcast（加到 `builder/core/podcast.py`，先確認 RSS 能開、是英文、還在更新）；大考中心、心測中心、統測、警專的新英文考卷。

## 推送

```
git -c user.name="kent70188-oss" -c user.email="kent70188-oss@users.noreply.github.com" commit -m "…"
git pull --rebase && git push origin main
```
Actions 也會推資料上來，推之前先 `pull --rebase`。
