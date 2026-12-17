# 英文練習（手機版）維護說明

給接手的人（或新的 Claude 對話）：看完這份就知道網站怎麼運作、怎麼檢查、怎麼修。

- 網站：https://kent70188-oss.github.io/english-practice/
- 全部使用繁體中文（畫面、翻譯、說明都不能出現簡體字）。
- 這個倉庫同時放：電腦版「英文練習」（Windows，pywebview）的原始碼（`desktop/`），以及由它建置出來的手機網頁版（根目錄）。
- **只改 `desktop/` 裡的原始碼**，再用 `desktop/tools/build_web.py` 建出手機版，複製到根目錄。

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
| `data/papers/<考卷>/listen.json` | 聽力考卷的 AI 聽寫：`{"tracks": {"音檔名": {"lines": [{en, zh}], "timing": {...}}}}`，考卷音檔列的「原文」用。 |
| 逐字稿裡的 `ad: true` | AI 標出的廣告句子（有官方逐字稿的：聽到逐字稿沒有的一大段話；AI 聽寫的：用廣告用語判斷），手機版顯示「廣告」和「跳過廣告」。 |
| `data/corpus.json` 裡的 `ocr: true` | 掃描版考卷用 tesseract 文字辨識產生的題庫（`desktop/tools/ocr_corpus.mjs`），電腦版也會下載這幾筆。 |
| `data/podcast/ai.json` | 哪些集數 AI 對好時間（sync）／AI 聽寫（ai）。 |
| `data/words/` | 單字真人發音（維基共享資源），`index.json` 是索引。 |
| `data/dict/` | 字典。 |
| `data/s2t.json` | 簡轉繁對照表（手機上顯示前會再轉一次）。 |
| `desktop/` | **電腦版原始碼**：`app.py`、`core/`（後端）、`renderer/`（畫面，手機版也用）、`tools/`（手機版建置、自動更新、打包）、`tests/`。`desktop/README.md` 最上面的「下一版（尚未發布）」記錄還沒打包的改動。 |
| `desktop/core/podcast.py` | **Podcast 節目清單（FEEDS）**，group：`au` 澳洲生活／新聞／文化／澳洲英語，`whv` 澳洲打工度假，`general` 一般英語，`bbc`，`voa`。 |
| `desktop/tools/` | 手機版建置（`build_web.py`、`bridge_web.js`、`web.js`、`web.css`）、自動更新（見下面）、打包（`package.py`）、例行檢查（`routine/check.sh`）。 |

## 自動更新（.github/workflows/update.yml）

每 2 小時（UTC 每雙數小時 41 分），或改 `.github/run-now` 推上去時，GitHub Actions 會依序：

1. 抓新的 Podcast 集數和官方逐字稿（`build_web_data.py --podcasts`）
2. 檢查新考卷、壓縮聽力音檔、產生 7000 單字例句
3. **AI 語音辨識**（`desktop/tools/web_asr.py`，faster-whisper small.en）：每個節目最新 15 集，聽出每個字的時間；有官方逐字稿就對時並補片頭片尾，沒有就整集聽寫。音檔用 ffmpeg 解碼（不要改回 PyAV，新版 PyAV 會讓它每集都失敗）。
4. 先存一次
5. 翻譯考卷和逐字稿（`--zh`，補缺的中文）
6. 經典小說（`web_books.py data 10`）：古騰堡計畫的公共領域小說，第一次下載原文切章節，之後每次翻 15 分鐘中文（每本書從第 1 章輪流翻）。書單在 `BOOKS`；只能放公共領域的書，哈利波特這類有版權的不行。
7. 7000 單字真人發音（`web_words_audio.py`）
8. 存回網站

需要 ffmpeg（workflow 裡有安裝）。單一集失敗會在逐字稿標 `aiFailed`，失敗兩次就不再試。

## 例行檢查清單

1. Actions 最近幾次有沒有失敗：`gh run list -w update.yml`，看 log 裡的 `✗`。
2. 資料：逐字稿缺中文、簡體字、時間軸倒退或對到比例 <60%、片頭有沒有補、單字發音檔是否存在、新節目抓不抓得到（RSS 失效或 itunes-search 找錯節目）。
3. 手機版（390×844）：每個分頁、每個按鈕點一次，沒有錯誤、不超出畫面、沒有 undefined／NaN。
4. 自己寫的內容（教學、情境對話、場景單字例句）：使用者叫 Sebastian，例句裡代表「你／我自己」的人名一律用 Sebastian（暱稱 Seb，需要姓氏時用 Sebastian Cennius，全名 Sebastian Gaius Cennius（Gaius 是中間名））；考古題原文不改。
5. 考卷清單（data/catalog.json）不能變少：考試網站暫時連不上時 build_web_data.py 會保留舊的。
6. 上網找：澳洲各方面、澳洲打工度假各方面、一般英語學習的新 Podcast（加到 `desktop/core/podcast.py`，同時寫進 `desktop/README.md`「下一版」，先確認 RSS 能開、是英文、還在更新）；大考中心、心測中心、統測、警專的新英文考卷。

## 使用者資料（都只存在使用者的裝置）

- 手機版：localStorage 的 `ep-*`（成績、錯題、單字、7000 單字 `ep-v7000`、聽到哪裡 `ep-kv-listen`…），匯出／雲端備份都用同一種格式 `{app, version, ls, files}`。
- 電腦版：資料夾裡的 `history.json`、`v7000.json`、`kv-listen.json`…，備份格式跟手機版相同，可以互相匯入（`core/backend.py` 的 `backup_data`／`import_backup_data`）。
- 雲端備份：`renderer/cloud.js`，用使用者自己的 GitHub 私人倉庫（設定在手機 `gh-backup`、電腦 `kv-cloud.json`，**不會放進備份檔**），每天第一次打開自動備份一次，倉庫 `backups/` 保留最近 60 個。

## 手機版建置

```
cd desktop
python3 tools/build_web.py ../../ep-web        # 建到倉庫外面的資料夾
cd ../../ep-web && ln -sfn ../english-practice/data data   # 測試時把資料接上（不要把這個連結複製進倉庫）
# 把 ep-web 裡 data 以外的檔案複製到倉庫根目錄
```

## 電腦版

- 測試：`cd desktop && python3 -m pytest -q tests`
- **使用者說「下次改」**：不要打包，把改動寫進 `desktop/README.md` 的「下一版（尚未發布）」。
- **使用者回報問題（沒說下次）或說「開始做」**：修好後打包。
- 打包：先把 `desktop/core/version.py` 的版本號加一，把 README「下一版（尚未發布）」改成新版本的更新紀錄，再跑 `python3 desktop/tools/package.py <輸出資料夾>`，產生 `英文練習_v<版本>.zip`（安裝檔範本在 `desktop/release-template/`）。把 zip 交給使用者。
- 電腦版安裝檔放在這個倉庫的 **`releases` 分支**（不在手機版網站裡）。2026-12-03 使用者要求只留最新版、舊版連同歷史刪除以節省空間；之後要不要留舊版先問使用者。新打包的版本加進去：
  ```
  git clone -b releases --single-branch https://github.com/kent70188-oss/english-practice rel
  cp 英文練習_v<版本>.zip rel/ && cd rel && git add . && git commit -m "英文練習 v<版本>" && git push origin releases
  ```
- 考卷聽力的原始音檔（`desktop/renderer/media/`，約 250MB）沒有放進 GitHub；打包不需要它。

## 例行檢查

`bash desktop/tools/routine/check.sh`（約 15–20 分鐘）：Actions 狀態、資料完整性（`routine/data_audit.py`）、手機版全頁點擊測試、網站檔案跟原始碼是否一致、電腦版測試。第一次跑需要 `npm install playwright`、`npx playwright install chromium`（在 `desktop/` 裡）。

## 推送

```
git -c user.name="kent70188-oss" -c user.email="kent70188-oss@users.noreply.github.com" commit -m "…"
git pull --rebase && git push origin main
```
Actions 也會推資料上來，推之前先 `pull --rebase`。

## 使用者已經說不要的功能建議（例行檢查回報時不要再提）

盲聽模式、跟讀錄音模式、聽寫模式、電影字幕匯入、Netflix／Language Reactor 相關、只放連結的影片平台、澳洲俚語小字典、錯題和單字本印成 PDF、緊急狀況英文卡、拍照翻譯（先不用）、首頁「今日任務」加「寫一段英文」、教學課做完提示去作文批改、單字頁「今天大概要做幾題」預估。

## 今日名言

`desktop/renderer/quotes.js` 的 QUOTES。只放作者過世很久、出處查得到的名言（寫清楚出自哪本書、哪篇演說、哪一年）；網路上常見但出處不明或被誤傳的（哈佛圖書館訓言、很多「馬克吐溫名言」）不放。現代譯本有版權，翻譯的名言要用舊的公共領域譯本。每句名言都要在 `desktop/renderer/quotes_story.js` 的 STORIES 寫「由來」（用名言開頭的字當代號；英文一句、中文一句，自己寫、內容要查證；經典好書裡有全文就寫 book）。

## 推薦過的書（例行檢查推薦好書時不要重複）

- 已在 App（經典小說）：見 `desktop/tools/web_books.py` 的 BOOKS。
- 中國名著英譯：西遊記、水滸傳在古騰堡沒有公共領域英譯本（Waley 的 Monkey 1942、賽珍珠的 All Men Are Brothers 1933 都還有版權），只能推薦書名。
- 有版權、只推薦過書名：Wonder（奇蹟男孩）、Holes（洞）、The Rosie Project（擁抱羅西計畫）、Oxford Bookworms／Penguin Readers 分級讀本、The Little Prince（小王子，英譯本）、Tuesdays with Morrie（最後14堂星期二的課）、Educated（Tara Westover 的自傳）、Man's Search for Meaning（活出意義來）。
- 文章網站：News in Levels、Breaking News English、SBS News in Easy English。

## 小心歧義（粗話、歧視字、各國意思不同）

- 單字：renderer/slang_warn.js 的 SLANG，每個字寫 kind（粗話／歧視／容易誤會）、ok（平常意思）、bad（要小心的意思並說明）、use（建議說法）。查單字小卡和單字頁會自動顯示。
- 教學課：在 ## 小標題下面寫 `!: 說明`，會顯示紅色「⚠️ 小心歧義」框。新增諺語、慣用語、片語時，如果有雙關、粗俗、冒犯或各國不同的意思，一定要加上並說明意思。
- 只寫查證過的意思（字典、Macquarie、Wiktionary 等）；不確定就寫「少見」或不寫。說明要點到為止，不寫露骨細節。

## 經典好書章節切法（2026-12-15 改）

- html_chapters：h2、h3、h4 依序試，選第一個「切得出 8 章以上、最大一章不超過 15000 字」的那層；都不符合才選章數最多的那層。短於 300 字的段落併進前一章（前一章超過 2500 字就另開一章），併完還是不到 300 字的（目錄、前言標題）不算一章。
- 沒有章節標題的書用 SPECIAL 的 "PARTS"（每約 2500 字一段），例如富蘭克林自傳、吉檀迦利。
- build_book、build_collection 重抓時會保留已經翻好的句子（英文一樣就沿用原本的中文），所以改規則、加版本號不會讓翻譯歸零。

## 西遊記自譯（2026-12-16 使用者同意）
- 從中文原文（古騰堡 #23962，公共領域）自己英譯，每次例行檢查翻 1～2 回，從第 1 回開始。
- 不看、不比對有版權的譯本（Anthony Yu、Arthur Waley、W. J. F. Jenner）的句子。
- 核對方式：
  1. 疑難字詞查公共領域的注本和辭典（維基文庫、教育部辭典）。
  2. 專有名詞用英文世界通行的叫法（Sun Wukong、Jade Emperor、Flower-Fruit Mountain 等；名稱不受版權保護），可以參考維基百科和 Richard 1913。
  3. 翻完後逐句對回原文，檢查漏譯、誤譯。
  4. 另外找一個沒看過翻譯過程的子代理，只拿原文和譯文做審稿，挑出可疑的句子再修。
- 確認無誤（使用者要求「但要確認無誤」）：每回放上 App 前一定要通過全部核對。審稿挑出的問題全部修好；查不到確切意思的字句不要猜，先記在 desktop/tools/books_src/<書>/待查.txt，查清楚才放上那一回。人名、地名、官職、典故前後要一致，另外列一份對照表 desktop/tools/books_src/<書>/名詞表.txt。使用者回報讀起來怪的句子，下一次例行檢查一定要先修。
- 中文欄直接放原文，不用機翻；詩詞也要翻，標註「詩」。
- 自譯原則（2026-12-16 使用者：「沒有英譯你自己翻」）：沒有公共領域英譯的中國名著，一律從中文原文自己翻。
- 自譯順序（每次例行檢查翻 1～2 回，做完一本再換下一本）：
  1. 白蛇傳〈白娘子永鎮雷峰塔〉（警世通言卷二十八，約 1.5 萬字）
  1-2. 道德經現代英譯版（使用者同意，2026-12-16）：81 章約五千字，2 次例行檢查翻完。根據王弼注、河上公注翻；歷代解讀不同的地方加「註」說明另一種讀法；跟 Legge 版（tao-te-ching）分開成另一本書（id: tao-te-ching-new），書介紹寫明可以跟 Legge 版對照。
  2. 山海經 18 卷（古騰堡 #25288 中文原文，約 3 萬字；英譯 Birrell 1999、Strassberg 2002 都有版權，不參考）
  3. 搜神記（干寶，20 卷，短篇神怪故事；DeWoskin 譯本有版權）
  4. 浮生六記（沈復，四記，約 4 萬字；林語堂譯本有版權，不參考）
  5. 西遊記 100 回（古騰堡 #23962）
  6. 水滸傳（七十回本，先翻到梁山大聚義）
  7. 紅樓夢第 57～120 回（Joly 只翻到 56 回，接著翻）
  8. 封神演義 100 回（沒有公共領域英譯）
  9. 儒林外史 56 回
  10. 好逑傳 18 回（古騰堡 #27414）
- 三國演義後半部（第 61～120 回）：Brewitt-Taylor 第二冊是公共領域（他 1938 年過世），但古騰堡還沒上架；每月查一次，上架就直接加，到西遊記翻完還沒有才自己翻。
- 金瓶梅不翻（大量露骨性描寫，不適合放進學習 App）。
- 來源不限古騰堡（使用者：「不一定只要古騰堡，上網搜尋全部網站」）：英文維基文庫、ctext.org（中國哲學書電子化計劃，有 Legge 等舊譯）、sacred-texts.com、archive.org（只用已校對的文字，OCR 亂碼多的不用）、大學或圖書館的數位典藏都可以找。每個來源都要確認：譯本本身是公共領域（譯者過世超過 70 年、美國也過期），網站沒有禁止轉載文字的條款，文字品質夠好。整本書不在古騰堡時，web_books.py 要支援「每章一個 ws:／url: 來源」的書（第一次遇到時建好機制並寫測試）。中文原文（自譯用）也可以用 ctext.org、中文維基文庫。
- 神話類（使用者：「山海經等等神話故事也要」）：搜尋古典名著時神話傳說優先，新找到沒有英譯的神話典籍（例如穆天子傳、列仙傳、神仙傳、拾遺記）排進自譯清單。
- 查過但不能放的：好逑傳 Davis 1829 譯本只有 archive.org 掃描；Chinese Fables and Folk Stories（1908）作者 Chow-Leung 卒年不明。

## 西方哲學（2026-12-16 使用者：「那西方哲學的書呢？」「黑格爾等等」）
- 經典好書分類（renderer/app.js 的 BK_GROUPS；web_books.py 的 KIND 是小分類、REGION 是地區）：文學（經典小說、短篇小說、兒童文學與童話、經典詩歌、戲劇、散文與隨筆）、神話與民間故事（神話與史詩、民間故事與奇譚）、哲學與思想（東方經典與思想、西方哲學、宗教經典、科學經典）、歷史與人物（歷史經典、傳記與自傳、名言與名篇）。地區：中國、日本・印度・亞洲、歐洲、美洲、澳洲、非洲與中東。新書一定要同時設 KIND 和 REGION。沒有書的分類不會顯示。（renderer/app.js 的 BK_KINDS、web_books.py 的 KIND）。
- 已加：理想國（Jowett）、愛比克泰德手冊（Higginson）、哲學的慰藉（H. R. James）、君王論（Marriott）、方法導論（Veitch）、洛克政府論下篇、休謨人類理解研究、康德道德形上學基礎（Abbott）、黑格爾哲學史講演錄第一卷（Haldane）、叔本華人生的智慧（Saunders）、彌爾論自由；原本就有沉思錄、蘇格拉底的申辯。
- 待處理：
  - 黑格爾《歷史哲學》（Sibree 譯，Sibree 1909 年過世）不在古騰堡，marxists.org 有全文，要用「每章一個 url: 來源」的機制加。
  - 尼采《查拉圖斯特拉如是說》（Thomas Common 譯 #1998）可以用，但書後附的 Ludovici 註解有版權（Ludovici 1971 年過世），要用 SPECIAL 把附錄切掉再加。
  - 亞里斯多德《尼各馬可倫理學》F. H. Peters 譯本（#8438）：Peters 卒年查不到，先不放；可以找 W. D. Ross 以外、譯者確定過世超過 70 年的版本。
  - 盧梭《社會契約論》古騰堡的 G. D. H. Cole 譯本 Cole 1959 年過世，2030 年才能放；找更早的譯本（例如 1895 Tozer）。
  - 之後可以考慮：斯賓諾莎《倫理學》（Elwes）、帕斯卡、蒙田隨筆（Cotton）、奧古斯丁懺悔錄（Pusey）、霍布斯利維坦、愛默生、梭羅。

## 古典名著輪流搜尋紀錄
每次例行檢查輪流挑 2～3 個分類搜尋，記一行：日期｜分類｜找到什麼／加了什麼。
- 2026-12-17 01:30｜歷史經典、科學經典｜加了希臘羅馬名人傳 #674、高盧戰記 #10657、伯羅奔尼撒戰爭史 #7142、物種起源 #1228、蠟燭的化學史 #14474。下次輪：宗教經典、散文與隨筆、民間故事與奇譚。
- 2026-12-17 07:30｜宗教經典、散文與隨筆、民間故事與奇譚｜加了古蘭經（Rodwell 譯，#2800；導言 Margoliouth 1924 年過世，已是公共領域）、培根論說文集 #575、俄羅斯民間故事（Ralston 譯，#22373）。白蛇傳第一段自譯完成，經獨立審稿修正。下次輪：經典詩歌、傳記與自傳、東方經典與思想。Culips 新 RSS 位址還沒找到可驗證的（podnews 說是 Blubrry 供稿），下次再查。
- 2026-12-17 13:30｜經典詩歌、傳記與自傳、東方經典與思想｜加了草葉集 #1322、切利尼自傳（Symonds 譯，#4028）。東方經典：孟子 Legge 全譯不在古騰堡（只有 chinese-lit 裡的節選；nothingistic.org 有 HTML 全文，要用每章 url: 來源機制，之後做）。下次輪：神話與史詩、戲劇、經典小說。
- 2026-12-17 19:30｜神話與史詩、戲劇、經典小說｜加了馬比諾吉昂（Lady Guest 譯，#5160）、白鯨記 #2701。戲劇這輪沒加（希臘悲劇 E. P. Coleridge 譯本要再查古騰堡編號）。下次輪：短篇小說、兒童文學與童話、歷史經典。
- 2026-12-16｜中國名著、神話、西方哲學｜加了道德經、莊子、紅樓夢兩冊、三國第一冊、聊齋兩冊、詩經、中國文學選、中國童話等 4 本、薄伽梵歌、荷馬兩本、西方哲學 11 本

## 章節切錯待修（2026-12-16 發現）
- ~~道德經（tao-te-ching）只切成 2 章~~（12/17 確認：現在 9 頁，每頁 9 章，標題「第 a～b 章」）。原：只切成 2 章、標題是「Contents — PART 1.」，應該是 81 章（可以幾章合一頁，但標題要寫第幾章到第幾章）。
- 玉琵琶（lute-jade）章名都是「A LUTE OF JADE — I」重複（還沒修；只有 4 章，要看 HTML 實際結構），要用詩人或詩名當章名。
- ~~薄伽梵歌（gita）章名多了「PREFACE — 」前綴~~（12/16 晚修 html_chapters，莊子同樣問題一起修；12/17 確認莊子、薄伽梵歌、莎劇都對了；紅樓夢章名原本變成「書名 — CHAPTER I」，12/17 改成只留「CHAPTER I」，版本 4 重抓待確認）。
- 紅樓夢 v4 重抓後仍是「書名 — CHAPTER I」（標題來自 parent 追蹤），12/17 晚加 tidy_chapters 拿掉書名前綴，v5 待確認。草葉集章名只有數字（6、12），已改成數字小節併回前一章，v2 待確認。切利尼自傳開頭混進舊版古騰堡說明，strip_gutenberg 已處理，v2 待確認。
- 古蘭經、俄羅斯民間故事章名夾著註腳編號（SURA1、[18]），12/17 加 clean_title 修正，版本 2 重抓待確認。
- 詩經（shijing）前面幾章是 Legge 的導論，要確認詩的部分有照國風、小雅、大雅、頌切。

## 西方文學（2026-12-16 使用者：「莎士比亞文學等等有加入嗎？」）
- 已加：莎士比亞故事集（Lamb）、哈姆雷特、馬克白、羅密歐與茱麗葉、李爾王、仲夏夜之夢、威尼斯商人、凱撒大帝、十四行詩、玩偶之家、偽君子、不可兒戲、傲慢與偏見、簡愛、雙城記、遠大前程、科學怪人、湯姆歷險記、格雷的畫像、罪與罰。
- 劇本要確認章節照「幕／場」切，章名寫成「第一幕 第一場」。
- 之後例行檢查可以接著加（每次 1～3 本，先確認古騰堡編號和譯者卒年）：奧賽羅、暴風雨、第十二夜、哈克歷險記、白鯨記、格列佛遊記、魯賓遜漂流記、唐吉訶德（Ormsby 譯）、悲慘世界（Hapgood 譯）、基度山恩仇記、戰爭與和平（Maude 譯）、卡拉馬助夫兄弟（Garnett 譯）、神曲（Longfellow 譯）、浮士德、包法利夫人、咆哮山莊、孤雛淚、小婦人以外的美國小說（紅字、黑奴籲天錄）、希臘悲劇（E. P. Coleridge 譯的尤里比底斯；Gilbert Murray 譯本 2028 年才能放）。

## 世界文學與世界哲學（2026-12-16 使用者：「其他著名文學…全世界的」「還有全球哲學著作」）
- 已加 30 本（見 README 下一版）。新書第一次抓會比對古騰堡書名（web_books.py 的 title_ok），對不起來會在 Actions log 寫「可能編號錯了」，要修正編號。
- 查過但現在不能放：夏目漱石《少爺》古騰堡 #8868 的譯者森八十太郎 1959 年過世，2030 年才能放；塞內卡書信 Gummere 譯本（Gummere 1956 年過世）2027 年可以放；韓國《九雲夢》Gale 1922 譯本（Gale 1937 年過世，可以用）只在 archive.org，要等「每章一個網址」的機制或找校對過的文字。
- 之後可以接著找：日本（源氏物語末松譯、平家物語、方丈記、古事記 Chamberlain 譯）、韓國（春香傳舊譯）、越南（金雲翹傳舊譯）、阿拉伯（伊本・巴杜達遊記舊譯、卡里來和笛木乃）、波斯（魯米、薩迪《薔薇園》）、非洲（松迪亞塔史詩舊譯）、拉丁美洲（瑪麗亞 Isaacs、聶魯達以前的詩人）、北歐（埃達、冰島薩迦）、凱爾特（馬比諾吉昂 Guest 譯）、吉爾伽美什（R. Campbell Thompson 1928 譯）。

## 自譯的作法（2026-12-16 建好機制）
- 每段檔案第二行起要寫「本段人物」：`人物: 英文名 || 中文名 || 一句說明`（只寫這段出場的重要人物，說明不要劇透後面的情節），App 會在段落開頭顯示人物表。
- 原文要兩份對照（2026-12-17 發現古騰堡中文本 OCR 錯字很多，例如白蛇傳「姐大家」「素鋇梳」、山海經「鮭」應為「鯥」、罕見字變成【□生】）：fetch_originals.py 的 WIKISOURCE 另抓維基文庫版存成 original_ws.txt，兩份逐字對照、改正後才翻，改了哪些字記在 修訂紀錄.txt；兩份不一樣又判斷不了的記在 待查.txt。
- 原文：desktop/tools/fetch_originals.py 的 SOURCES（古騰堡編號＋開頭／結尾標記），GitHub 自動更新會下載到 books_src/<書>/original.txt（已經有就不抓）。原文一定要用這份下載的檔，不要用網頁摘要或憑記憶。
- 譯文：books_src/<書>/<回>.txt，第一行「# English title || 中文標題」，之後每行「英文 || 中文原文 || 白話解釋」（使用者要求：文言文一定要有第三欄白話解釋，例如道德經、山海經、搜神記；白話小說像白蛇傳、西遊記，只在難懂的句子加），空行＝分段，「註: …」接在上一句。web_books.py 的 LOCAL 要有這本書的代號，BOOKS 裡編號寫 0。
- 檔案改了（hash 變了）下次自動更新就會重建那本書。
- 道德經現代英譯的原文：古騰堡中文版道德經編號還沒確認，用 ctext.org 或中文維基文庫，確認版本（王弼本）後再加進 SOURCES。

## 使用者說不要的建議（例行檢查回報不要再提）
- 2026-12-17：書單顯示「大約幾小時讀完」、自譯書放「看原文校對紀錄」的連結。
- 2026-12-17：經典好書每章讀完跳出這章的生字、讓使用者加進單字本。
- 其他不要的見例行檢查第 10 項的清單。
