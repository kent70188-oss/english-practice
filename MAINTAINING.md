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
| `data/media/` | （已搬到音檔倉庫 english-practice-media，這裡只暫放剛抓到的新考卷聽力）考卷聽力音檔（一律單聲道 32kbps，`desktop/tools/shrink_audio.sh`；要重轉請從官方原檔轉，不要對壓過的再壓）。 |
| `data/podcast/*.json` | 每個 Podcast 節目的集數；`feeds.json` 節目清單；`updated.json` 最近更新時間和集數清單。 |
| `data/podcast/tr/<sha1(音檔網址)前16碼>.json` | 每一集的逐字稿：`lines`（en、zh，`intro`／`outro` 是 AI 補的片頭片尾），`timing`（每句每個字的開始秒數），`timingBy: "whisper"` 表示 AI 對過時間，`engine: "whisper"` 表示整份是 AI 聽寫。 |
| `data/papers/<考卷>/listen.json` | 聽力考卷的 AI 聽寫：`{"tracks": {"音檔名": {"lines": [{en, zh}], "timing": {...}}}}`，考卷音檔列的「原文」用。 |
| 逐字稿裡的 `ad: true` | AI 標出的廣告句子（有官方逐字稿的：聽到逐字稿沒有的一大段話；AI 聽寫的：用廣告用語判斷），手機版顯示「廣告」和「跳過廣告」。 |
| `data/corpus.json` 裡的 `ocr: true` | 掃描版考卷用 tesseract 文字辨識產生的題庫（`desktop/tools/ocr_corpus.mjs`），電腦版也會下載這幾筆。 |
| `data/podcast/ai.json` | 哪些集數 AI 對好時間（sync）／AI 聽寫（ai）。 |
| `data/words/` | 單字真人發音（維基共享資源），`index.json` 是索引。 |
| `data/dict/*.json.gz` | 字典（`desktop/tools/build_web_dict.py` 產生）。 |
| `data/v7000_ex.json.gz`、`v7000_zh.json.gz` | 7000 單字的考古題例句和中文。壓縮檔用 `desktop/core/gzjson.py` 讀寫，App 用 `bridge_web.js` 的 getGz 解開（舊手機用自己寫的 inflate）。 |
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
python3 tools/build_web.py ../../ep-web --plain   # 測試用（沒加密），建到倉庫外面的資料夾
cd ../../ep-web && ln -sfn ../english-practice/data data   # 測試時把資料接上（不要把這個連結複製進倉庫）
# 上傳：sh desktop/tools/publish.sh <另一個資料夾>（加密、複製到倉庫根目錄、清掉沒加密的檔案），再 commit。
# **絕對不要把 --plain 建的檔案複製到倉庫根目錄**：使用者設了密碼，這樣做等於把鎖拿掉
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

## 詞彙空間（2026-12-22 使用者要求）
- 選單「單字」就是詞彙空間（背單字），標題列切換單字本、字典；畫面在 desktop/renderer/wordspace.js，資料是 desktop/tools/wordspace_src/*.txt → `python3 desktop/tools/build_wordspace.py` → desktop/renderer/wordspace.json（格式寫在 build_wordspace.py 開頭）。進度存在 kv「wordspace」（會跟著雲端備份）。
- 使用者要求：每個字都要有英美音標、中英釋義、詞性、前綴／詞根／後綴、詞源、詞根聯想記憶、搭配、同反義詞、至少兩個例句（有中文翻譯，單字用 {} 標出，加語境說明）。**詞根詞綴一定要有語言學根據，不能為了好記硬拆**：複合字寫明是複合字；來源不明或民間字源（例如 sincere＝sine cera）要寫清楚「說法不一／民間字源」，不拆。說明、例句全部自己寫，不照抄字典。
- 六個階段（DECKS 的順序就是學習計畫）：日常溝通與情緒、工作與生活、研究與方法、論證與觀點、數據變化與因果、時事新聞常用字。例行檢查每次加 15～20 個字（輪流補各階段，學術字優先挑 Academic Word List 常見字），不能跟已有的重複（build 會檢查）。
- 每日時事表達在 wordspace_src/news.txt：每次例行檢查加 1～2 則，要先上網查證新聞（寫來源和日期），立場中立，說明和例句自己寫。
- 2026-12-22 使用者要求「今日時事要可以點進去看內容，不是只有表達」：每則一定要有 3～5 行「s 英文 | 中文」的新聞內容，用自己的話寫、中級英文、只寫查證過的事實（不照抄新聞原文），首頁「今日時事」點進去會顯示。
- 記憶方式（混合、翻卡、英→中、中→英、聽音、例句、遮釋義）在學的時候可以隨時切換（使用者原話：「這 10 個單詞我選擇了一個模式，那其他的模式都用不了了」）。複習間隔：當天、1、2、4、7、15、30 天；完成當天的新字和複習就自動打卡，也會勾首頁「今日任務」的單字。
- 測試：desktop/tests/_wordspace.mjs（W=1280 可測電腦寬度）。
- 2026-12-22 起 7000 單字、場景單字、單字本都併進詞彙空間（使用者：「所有單字系統」都要照這套）。沒有完整詞條的字只顯示 KK、中文、考古題例句。補完整詞條：在 wordspace_src/v7-<級別>.txt 寫，deck 填 v7-1～v7-6（使用者要求先補高頻字：第 1、2 級先補完）。
- 12/23 20:07 使用者「心理學的書有找嗎？」：新增「心理學」小分類（BK_GROUPS 哲學與思想底下），加 7 本：心理學簡明教程、心理學原理上下冊、給教師的心理學講話（William James）、夢的心理學（Freud，Eder 譯）、無意識心理學（Jung，Hinkle 譯）、烏合之眾（Le Bon）；宗教經驗之種種改歸心理學。之後衝刺和例行找書也要輪到心理學。
- 12/23 19:30 例行：教學 4 課（airport-checkin、pp-continuous、sometime-sometimes、russia-proverbs）、對話 airport-checkin、場景 hospital（醫院急診 30 字）、詞彙空間 mix-8 16 字、時事 1 則（新州學校禁智慧眼鏡）、書 5 本（新月集、園丁集、純真年代、亞瑟王宮廷裡的康州美國佬、桅杆前的兩年）、名篇 1 篇（潘克斯特〈不自由，毋寧死〉，Fordham 現代史資料庫）、名言 3 句（梭羅、愛默生、柯勒律治）。自譯照使用者要求 12/25 後再做。
- 12/23 19:54 使用者「上網找」那 3 本抓不到的書：紅樓夢、隋唐演義古騰堡只有簡體版 → cn_chapters 遇到簡體字太多時用 OpenCC（opencc-python-reimplemented，s2t）轉繁體再放（workflow 已裝）；邏輯哲學論古騰堡 5740 只有 PDF／TeX → 改用 wittgensteinproject.org 的英文版（公共領域，COLLECTIONS 單頁）。
- 12/23 18:09 衝刺：加 20 本書——古騰堡以外 5 本（哈吉・穆拉特 ccel.org、詩體埃達／日本書紀／幸福的煉金術／靈的日本 sacred-texts.com）；古騰堡 15 本（遠離塵囂、卡斯特橋市長、碧廬冤孽、仕女圖、伊坦・弗洛美、我的安東妮亞、屠場、紅色英勇勳章、海華沙之歌、婦女的屈從地位、公民不服從、宗教經驗之種種、基姆、所羅門王的寶藏、惡之華（18+））。修正：祭司王約翰 900→611、羅克珊娜 2052→30344（舊編號抓不到）；Stuff You Should Know 改 itunes:278981407；Better Sex 的 RSS 回 403，拿掉。節目新增 The Sex Doctors、Dr. Jeff Talks about Sex and Intimacy（night）、Speak English with Tiffani（general）。
- 12/23 16:07 衝刺：加 20 本書——古騰堡以外 5 本（伊凡・伊里奇之死改用英文維基文庫、埃及亡靈書和古事記用 sacred-texts.com、恩格斯《社會主義從空想到科學的發展》用 marxists.org，都是 COLLECTIONS 每章一個 url:／ws: 來源；古事記 kj001～kj185 不存在的段會自動略過）；古騰堡 15 本（埃涅阿斯紀、坎特伯里故事集、尼各馬可倫理學、顯微圖譜、光學、索傑納・特魯斯自述、格蘭特回憶錄、論出版自由、公主與妖精、小公子、杜立德醫生、天真與經驗之歌、祭司王約翰、契訶夫劇作集二、羅克珊娜（18+））。節目：Shades of Pleasure（night）、ABC Ladies, We Need To Talk（au）、Radiolab（native）。
- 12/23 16:06 使用者「成人節目及書籍過少，再找」：加成人書 3 本（金驢記、奧維德《情傷良方》、勞倫斯《戀愛中的女人》）、深夜節目 5 個（Sexology Podcast、Better Sex、Pillow Talks、Sex For Couples、Normalizing Non-Monogamy；night 組共 12 個）。查過不放：Lysistrata 古騰堡 #7700 是 Jack Lindsay 譯（1990 年過世，台灣還有版權）；Nana 古騰堡 #5250 是法文版；The Perfumed Garden 12/23 確認後排除（年齡不明確），已列入「排除的書」。
- 12/23 15:53 使用者「不要只找古騰堡的，還要上網去其他網站搜尋」（之後一直適用）：衝刺每輪 20 本書至少 5 本來自古騰堡以外的網站（英文／中文維基文庫、sacred-texts.com、ctext.org、archive.org 已校對文字、marxists.org、大學圖書館數位典藏等），用 BOOKS 編號 0＋COLLECTIONS 每章一個 ws:／url: 來源；例行檢查第 8b、8c 項找書也一樣，不能只找古騰堡。
- 12/23 15:49「先抓一次」：加 20 本書（綁架、古堡藏龍、織工馬南傳、北與南、紅花俠、最後的摩希根人、艱難時世、浮華世界、艾凡里的安妮、伊凡・伊里奇之死、天路歷程、烏托邦、愛默生散文集、人類和動物的表情、海達・蓋柏樂、理想丈夫、古舟子詠、維多利亞時代名人傳、奧維德《愛的藝術》《戀歌》（18+））、深夜節目 Multiamory、Brave Love Great Sex。
- 12/24 19:52 加倍衝刺第 10 輪：加書 40 本（非古騰堡 10：sacred-texts 東方聖典 SBE 系列——耆那教經典上下、佛教經典選、彌蘭王問經、書經、禮記上、阿維斯陀經三冊、班達希申；頁碼範圍抓寬，抓不到的頁會自動略過，下一輪檢查章數）；成人 2 本：La Fiammetta、His Hour。節目 night-ziskind、night-sexaddiction、nat-shorthistory、nat-deadtome。排除 5 本（見「排除的書」）；20,000 Leagues（2488）是在世譯者 F. P. Walter 的譯本、2 B R 0 2 B 作者 2007 年才過世，不收；Nana、Carmilla 有同性情節不收。單字 v7-1 加 shorts…soon 40 字。
- 12/25 17:xx 衝刺第 20 輪：加書 41 本（古騰堡一般 25：生命與習慣、旁遮普故事、希臘人的人生觀、愛默生《代表人物》、尼加拉瓜的博物學家、霍布森的選擇、威爾斯《現代烏托邦》、梅斯菲爾德《皇家正道》、泰戈爾《採果集》、觀天者、無意識的記憶、古代中國簡說、基爾塔坦詩集、席勒《強盜》《美學論文集》、黎剎〈論菲律賓人的懶惰〉、屠格涅夫《前夜》《叩叩叩》、猶太教、渥太華族與齊佩瓦族史、廷吉安族民間故事、黑鷹自傳、赫胥黎《科學與教育》、德弗里斯《物種與變種》、米恩《皮姆先生路過》；成人 6（阿拉伯情詩、被禁小說、女同性戀情詩方向）：伯頓譯《一千零一夜》一、二卷、左拉《一夜之愛》、蘇德曼《雅歌》（列給使用者：莉莉開頭是少女，年齡沒寫清楚，稍微帶過）、卡門《莎芙：一百首抒情詩》、阿諾德《印度雅歌》（牧童歌）；非古騰堡 10：德布斯演說選（15 篇）、拉布里奧拉 2 本、狄慈根 2 本、海德門 2 本（marxists.org）、psychclassics 3 篇（卡爾金斯 1896、鐵欽納 1899、休姆 1922））。沒加：Satyricon 伯頓本（男男為主題，書單已有 Firebaugh 本）、Les liaisons dangereuses Dowson 本（已有 liaisons）。詞彙 v7-2 補 40 個（childish～couple），共 1543 字。西遊記 38、39 回上架；第 2、3 回整理完。update.yml 16:19 又失敗：sync-push.sh 用管線一邊 git diff 一邊 git add，搶 .git/index.lock；改成先存清單再處理（本機模擬 8 個 modify/delete 衝突測過可推送）。Podcast 加 4（night-fulfillment、night-loveyourpeople、au-topstories、au-am），共 193 個。上一輪 40 本都已上架。本輪沒有排除的書。
- 12/25 15:xx 衝刺第 19 輪：加書 40 本（古騰堡一般 25：球與十字架、達爾文論集、康丁斯基《藝術中的精神》、出賣影子的人、果園裡的基爾梅妮、被了解的貝琪、四千年農夫、雪萊《為詩辯護》、美味的饗宴、蕭伯納《結婚》、燧石與羽毛、每個女人都知道、代議政府論、康德《倫理學的形上學原理》、貴族之家、朗費羅《許珀里翁》、被踩碎的花、文體的哲學、西非遊記、小泉八雲《日本》、我們緊張的朋友、人類活動改變的地球、哈吉・阿布杜之歌、西班牙悲劇、野生動物的心思與習性；成人 5（性學史與審查史方向）：催情與抑情、女人的性與愛、高德曼《婚姻與愛情》、健全的性生活、明水花園（亞洲情詩）；非古騰堡 10：marxists.org reference 區——溫斯坦萊《自由法》《真平等派宣言》、麥克塔加特 2 本、貝利、坎寧安、拉美特利《人是機器》（CC BY-SA）、摩爾根《古代社會》、霍爾巴赫 2 篇（CC BY-SA））。Oceana 已有（oceana 2801）沒重複加。sacred-texts 從這台機器抓會被 Cloudflare 擋（GitHub 上可以），這輪沒用。詞彙 v7-2 補 40 個（brush～childhood），共 1503 字。西遊記 36、37 回上架；道德經新譯 9 和西遊記第 1 回整理完。Podcast 加 4（night-reconciling、night-sexedwithdb、eng-likenative、eng-snacks），共 189 個。上一輪 40 本都已上架。本輪沒有排除的書。
- 12/25 13:xx 衝刺第 18 輪：加書 40 本（一般 24：伊斯梅利亞、尼伯龍根的覆滅、莫琳、人各有癖、七星寶石、察沃食人獅、莫札特書信、澳洲小說 Madame Midas、醫生的兩難、強納森・魏爾德等；成人 5：卡薩諾瓦歸鄉、輪舞、蘇珊・雷諾克斯（列給使用者：17 歲被迫成婚，稍微帶過）、光與暗的角落、關於女人的真相；非古騰堡 11：marxists.org 巴克斯 4 本、威廉・莫里斯 7 本）。詞彙 v7-2 補 40 個（barber～brilliant、broad、better），共 1447 字。Podcast 加 4（RN Breakfast、Pastoral Poddy、深夜 That's Orgasmic、The Penis Project），共 183 個。道德經 7、8 整理完。西遊記 34、35 回上架（審稿各修 13、6 處）。本輪沒有排除的書。
- 12/25 12:15 網站 data 972 MB（超過 950）：沒有搬倉庫，改成把 data/books 裡還沒壓縮的 25847 章（575 MB）全部壓成 .json.gz，index.json 補 gz:1，data 降到 647 MB。程式本來就支援：web_books.py 用 gzjson.read 讀（有 .json 先讀、沒有就讀 .gz），翻譯存檔時會寫回 .json，翻好再由 pack 壓；App 的 bookGz 讀 .json 失敗會改讀 .gz。離線清單同步重做。之後若又快滿，可以再跑一次同樣的壓縮（還在翻的章會再變回 .json）。
- 12/25 11:40 使用者看到 App 顯示「內容自動更新已經 6 小時沒有跑了」：update.yml 12/25 06:16 那次跑了 3 小時，最後推送時跟 books-turbo 同時翻書衝突（一邊把章節壓成 .json.gz、另一邊又改了同一章的 .json，-X theirs 解不開的修改／刪除衝突）而失敗；08:00 那次排程被取消；10:06 那次還在跑（Whisper 聽寫）。修法：新增 .github/sync-push.sh，pull --rebase 解不開時自動把衝突檔收掉再繼續，update.yml 和 books-turbo.yml 的推送都改用它（本機模擬修改／刪除衝突測過）。正在跑的那次用的是舊寫法，跑完如果又失敗要再觸發一次。
- 12/25 10:40 加倍衝刺第 17 輪（08:20 用量到上限，第 16 輪的審稿中斷，10:00 恢復後補完）：加書 40 本（非古騰堡 10：marxists 莫里斯《保護古建築書信集》《藝術與圖案講座》《藝術與人民》《早期政論》、巴克斯《中世紀末的德國社會》《巴黎公社簡史》《再洗禮派的興衰》《社會主義新舊論文集》、康諾利《愛爾蘭的希望》《社會主義與民族主義》；成人 5 本，方向是維多利亞「新女性」與被禁的寫實小說：左拉《土地》（Vizetelly 譯，出版商因此入獄）、George Moore《戲子的妻子》《女傭艾絲特》、Sarah Grand《天上的雙胞胎》、George Egerton《主調》；其他：萊佛士、馬克・吐溫四本、薛曼回憶錄、達爾文《珊瑚礁》、哈格德兩本、《大洋國》、高爾斯華綏、薩巴蒂尼兩本、托爾斯泰《那我們該怎麼辦？》、蘭格兩本、切斯特菲爾德、王爾德散文、林肯文集一等）。照 12/25 07:40 指示先加、列給使用者：《土地》（女主角法蘭索瓦絲開場 14 歲，牽母牛去配種的場景有性暗示、稍微帶過；後來被姊夫騷擾、強暴時已成年）。不收 The Green Carnation（24499，諷刺王爾德和道格拉斯的男同性戀小說）。西遊記 32、33 回審稿補完上架。道德經新譯 5、6 整理完（改 53 行＋審稿修 4 處）；下一個 7、8（審稿列出：7 檔 我無為／為無為／自化、8 檔 萬物／自然／成器長、9 檔 爭 要統一；取天下、塞其兌閉其門要跟 48、52 章一致）。詞條 v7-2 加 39（alive～barbecue，argue 已在學術字組所以跳過），共 1407；下一個 barber。節目 2 個深夜：night-relsmart、night-healingrel（iTunes 搜尋被限流，其他類這輪沒加）。
- 12/25 08:30 加倍衝刺第 16 輪：加書 39 本（非古騰堡 10：marxists 巴克斯《人民之友馬拉》、巴克斯 1900 評論選、德里昂《論政治》、莫里斯《藝術與社會主義》、拉法格《馬的權利》（Kerr 譯）、康諾利 1900 評論選和《新福音》、德布斯 1900 兩篇、Eleanor Marx《美國的工人運動》《雪萊與社會主義》；成人 5 本，方向是英國十六～十八世紀諧謔情色詩文＋古典情色學：納許《情人的選擇》、《淑女的歡愉》、《婚姻的十五種安慰》、路易斯《比利提斯之歌》（Buck 1926 譯）、Forberg《古典情色學手冊》；其他：亨利・詹姆斯、史蒂文生、蒙哥馬利、狄更斯、愛倫・凱、色諾芬、米蕾、艾略特《荒原》、丁尼生、巴爾札克兩本、蕭伯納等）。照 12/25 07:40 指示先加、列給使用者：《比利提斯之歌》（第一部分比利提斯「不到 16 歲」的初戀和被追求，散文詩含蓄帶過；後面有女同性戀詩）、《古典情色學手冊》（逐條引用希臘羅馬文獻，有一章談男男性行為和少年，學術整理、引原文）。排除 Kate Percival（見「排除的書」）。Erotica Romana（7889）譯者 Harry Haile 是現代人，不收。上輪 burgess-birds 23709、hegel-mind 5740 在 GitHub 上 404 → 改 3074、換成 The Conflict（433）；texts-taoism-2（sbe40）改兩種位數都試。節目 4 個：night-renamalik、night-marriedther、au-expanse、au-noonesaw。詞條：7000 第 1 級補完（doctor、taxi、o'clock、OK 和 and、but、or 等 12 個功能字；第 1 級剩下的只有代名詞、冠詞、Mr./Mrs./Ms.、a.m./p.m. 和 be、any 這類斜線寫法已收過的），開始第 2 級 v7-2.txt：absence～alike 24 字，共 1368；下一個 alive。道德經新譯 3、4 整理完（改 95 行＋審稿修 10 處，統一 1、2 檔用語）；下一個 5、6（審稿列出 5～9 檔還要統一：無為、萬物、自然、爭、赤子、利器）。
- 12/25 07:48 使用者同意建議 2：書的頁面加「中文翻譯完成約幾 %」（app.js bkZhSum；每章都翻完才寫「全書都翻好了」，不然最多寫 99%）。建議 1（今日時事「看過了」）沒選。
- 12/25 18:xx 使用者：「未決定的都加」→ 第 20 輪回報裡沒加的道森譯《危險關係》上下冊加入（liaisons-dowson-1/2；Cécile 15 歲被瓦爾蒙誘惑，書信體、稍微帶過）；《雅歌》（蘇德曼）本來就已加。伯頓版 Satyricon 是男男為主題（照 12/24 21:40「男同性戀的才不加」），沒加，問使用者。
- 12/25 07:40 使用者：「未決定的書都先加進去」→ 第 12～15 輪「請你決定」的 19 本全部加入（使用者決定的，以後絕對不可以自己刪）：Flaming Youth 61582、An American Tragedy 上下 75181／75182、Elmer Gantry 72609、Là-bas 14323、Against the Grain 12341、Harriette Wilson 43617、India's Love Lyrics 8197、Ellis 第 1、3、5 冊 13610／13612／13614、Rabelais 1200、Dreiser《天才》31824、Hope《Last Poems》5125、Vidyapati 38174、Uchard 21868、The Nightless City 69328、The Magnificent Montez 21421、Weininger《Sex & Character》61729（Diderot《泄密的珠寶》早就有 bijoux-indiscrets）。同時說「書單隨機推薦一本」不用做。
- 12/25 13:30 例行檢查：教學 laundry、past-perfect、dessert-desert、tree-idioms；對話 laundromat；場景 outback（內陸自駕 32 字）；詞彙空間 mix-15（16 字）＋時事 has been contained（Reuters 12/19 Kmart、Aldi 資安事件）；名言約翰生（包斯威爾《約翰生傳》）、George Eliot《米德鎮的春天》第 72 章、卡萊爾《論英雄》第一講（都對過書裡原文）；名篇林肯〈春田告別演說〉1861（speeches，LINCOLN_FAREWELL）；節目 au-rnhour、au-smallfarms；修 5 個抓不到的節目（nat-witness、nat-inourtime 改 BBC 直接 RSS；nat-revisionist、nat-shorthistory、thinking 改 itunes:ID）；update.yml 02:06 那次又因舊推送方式衝突失敗，已重新觸發（新的 sync-push）。抽查：逐字稿翻譯 803 句去掉零寬字元、391 句「搜索」改「搜尋」、25 句 Program 誤譯「專案」改「節目」；《約翰生傳》第 1 章 3 句機翻錯（hunger for men 譯成「對男人的渴望」等）；學力檢測 115 八年級閱讀第 24–26 題對話翻譯重寫（原本把題號當成數字、答案翻出來）。考卷 PDF 改先讀音檔倉庫（_crawl 不再報 data/papers 404）。整體翻譯約 39.7%（以字數算），213 本全書翻完。
- 12/25 07:30 例行檢查：教學 pay-phrasal、job-ads、utilities、music-idioms；對話 power-bill；場景 footy（30 字，footy 的 KK 寫在 build_scenes.py MANUAL_KK）；詞彙空間 mix-14（16 字）＋時事 hold off（Finder 12/21 Boxing Day 調查）；名言 Poe〈A Dream Within a Dream〉、Tolstoy〈五月的塞瓦斯托波爾〉（Hapgood）、Huxley〈A Liberal Education〉（都對過書裡原文）；名篇 Chief Joseph 1877（speeches）；節目 au-countryhour；抽查修《約翰生傳》第 33 章、《印度文學》第 15 章機翻錯句。check.sh：_crawl 的音檔倉庫路徑改用 EP_MEDIA（預設 /home/claude/epm），會考 PDF 在測試裡不再 404；say-mini、tr-go 這類「看起來小、::after 點擊範圍夠大」的按鈕不再算太小，.tr-btns .tr-go 加 40px 點擊範圍。網站 915 MB／1000 MB（check.sh 算法），快到 950 MB。
- 12/25 01:30 例行檢查：教學 back-to-work、shall-lets、on-in-time、home-idioms；對話 cleaning-roster；場景 fishing（30 字）；詞彙空間 mix-13（15 字）＋時事 unseasonable（SBS 澳洲聖誕天氣兩極）；名言 Cicero《論友誼》、Masters〈Lucinda Matlock〉、Brooke〈士兵〉；修 5 個抓不到的節目（itunes-search 在 GitHub 上找不到 → 改直接 RSS 或 itunes:ID：nat-monkeycage、nat-intelligence、nat-psychcentral、nat-documentary、miss-honey）；_safety 測試改成接受密碼鎖版 sw 0.4 秒就用存過的 catalog。名篇這次沒加（維基文庫的 Rizal〈My Last Farewell〉不是 Derbyshire 1912 譯本，譯者不明，不收）。
- 12/24 19:30 例行檢查：教學 farm-idioms、plans-progressive、ago-before、sun-safety；對話 toothache（dentist 代號已有，改用 toothache）；場景 bbq；詞彙空間 mix-12（18 字）＋時事 at capacity（Mirage News 12/22）；名言孟子（Legge）、李普曼《輿論》、柏格森《笑》（都對過原文）；Podcast au-blueprint、au-minefield；抽查修《傲慢與偏見》第 55 章、《罪與罰》第 13 章機翻錯句和彎引號。check.sh：Actions 只有 Sex Talk Cafe 失敗（已移除）；網站 805 MB／1000 MB。
- 12/24 17:50 加倍衝刺第 9 輪：加書 40 本（非古騰堡 10：marxists.org 僱傭勞動與資本、價值價格和利潤；psychclassics 艾賓浩斯《記憶》；sacred-texts 瑪斯納維、百鳥朝鳳、吉普賽民間故事、美國本土神話傳說、塞內卡族神話、納瓦霍賭徒神話、The Navajo Indians；成人 2 本：One of Cleopatra's Nights、Love Poems and Others）。Roxana 早就列在「排除的書」卻還在書單，這輪從 BOOKS 拿掉。節目加 The Trouble with Sex、The Erotic Philosopher（night）、Law Report、Desert Island Discs；Sex Talk Cafe（night-pleasurekeys）換 iTunes 編號後還是「Exceeded 30 redirects」，移除。排除 7 本（見「排除的書」）；Kafka 兩本古騰堡版是在世譯者 David Wyllie 譯的、Swann's Way 有同性情節、Metamorphoses 年齡不明，都不收。單字 v7-1 加 rose…short 40 字（代名詞 she 跳過，照之前 he 的做法）。
- 12/24 15:48 加倍衝刺第 8 輪：加書 44 本（非古騰堡 11：sacred-texts 北美原住民 11 本〔切羅基神話、祖尼民間故事、霍皮族傳統、彩虹之路、印第安人的靈魂、為什麼故事、Compton 童話、墨西哥與祕魯神話、美湖先知、納瓦霍山歌祭典、納瓦霍神話祈禱與歌〕；成人 3 本：The House of Life、Three Weeks、The Dangerous Age）；修編號：sawyer-abroad 70→91、sawyer-detective 91→93（SPECIAL 重抓）；In Ghostly Japan 原本就有（sacred-texts 版）。節目加 Evolve Your Intimacy、Untangling Intimacy（night）、Philosopher's Zone、The Documentary；拿掉 Australian Story（沒有 podcast）、Better Sex（RSS 一直 403）；Sex Talk Cafe、Erectile Dysfunction Radio 改用 iTunes 編號。排除 6 本（見「排除的書」）；Aaron's Rod 有同性暗示、Anthem 作者 1982 年過世（台灣還有版權），不收。單字 v7-1 加 quarter…rope 40 字（relative 已在學術字組，跳過）。
- 12/24 13:47 加倍衝刺第 7 輪：加書 43 本（非古騰堡 10：sacred-texts 非洲 9 本〔奈及利亞、科薩、豪薩、布希曼、南非、剛果費約特民間故事、西非人的思想世界、宗教與神話、杜波依斯 The Negro〕＋印加祭典；成人 3 本：Radiant Motherhood、The Lost Girl、The Trespasser）；修編號：東林怨 3698→3322、賽拉斯叔叔 14714→14851、梅莫斯 53046→53685（第一卷）、單子論改用維基文庫 Latta 譯本。節目加 Sex and the Psyche、Sex, Love & Elephants（night）、Late Night Live、In Our Time。排除 6 本（見「排除的書」）；Carmilla 是同性題材，不收。
- 12/24 13:30 例行：nat-moreorless→itunes:267300884、nat-ologies→simplecast 直連、au-themoney→itunes:1079687720（節目已改名 The Economy, Stupid）、night-bettersex→itunes:1329973865（原本 RSS 回 403，若還是不行就移除）。
- 12/24 11:46 加倍衝刺第 6 輪：加書 46 本（非古騰堡 10：sacred-texts 夏威夷三本〔Legends of Maui、Hawaiian Folk Tales、Hawaiian Legends of Volcanoes〕、psychclassics 7 部；成人 2 本：Sons and Lovers、Camille）；修編號：國家風俗 11030→11052、婚姻生理學 4558→16205（4558 是 Barry Lyndon，這輪也加了）。節目加 The Pleasure Keys、Erection IQ（night）、Australian Story、Inside Mental Health。排除 8 本（見「排除的書」）。
- 12/24 09:44 加倍衝刺第 5 輪：加書 42 本（非古騰堡 10：玻里尼西亞神話〔sacred-texts〕、psychclassics 9 部；成人 2 本：Stendhal On Love、Balzac Physiology of Marriage）；幾何原本 21076 只有 TeX／PDF，拿掉。節目加 Sexual Wellness Sessions、Better Sex（night）、The Money、Revisionist History。排除 4 本（見「排除的書」）。
- 12/24 07:38 加倍衝刺第 4 輪：加書 43 本（非古騰堡 10：孝經理雅各譯〔sacred-texts〕、與神同在的操練〔ccel〕、psychclassics 8 篇；成人 2 本 Sanger 兩本）；拿掉牛頓原理（28233 是拉丁文）；奧維德戀歌、情傷良方原本就有。節目加 Dear Prudence、The Language of Love（night）、ABC Big Ideas、The Intelligence。排除 3 本（見「排除的書」）。
- 12/24 07:30 例行：night-goop（Apple 找不到 RSS）、nat-guardian-today（衛報 RSS 對 GitHub 回 403）移除；抽查 BBC Learning English「sack off」一集的翻譯把片語誤譯成「解僱」，已改。
- 12/24 05:37 加倍衝刺第 3 輪：加書 42 本（psychclassics 9 部：佛洛伊德克拉克大學演講、巴夫洛夫條件反射 23 講、馮德心理學大綱、桑代克動物的智力、鮑德溫心理學史、比奈、推孟、霍林沃斯 2 篇；sacred-texts 1 部：列王的榮耀 117 章；成人 2 本 Lysistrata、Love—Marriage—Birth Control）；查第格改成古騰堡 18972；牛頓原理 28233 是拉丁文原版，拿掉；Ockham's Razor 已停播、換成 ABC All in the Mind；節目加 Reimagining Love、Relationship Alive（night）、Infinite Monkey Cage、More or Less。排除 5 本（見「排除的書」）。
- 12/24 03:40 加倍衝刺第 2 輪：加書 40 本（psychclassics 10 篇；成人 2 本 Love and Marriage、Little Essays of Love and Virtue）；排除 5 本（見「排除的書」）；節目加 4 個（Let's Talk About Sex、Sex Love & goop、Today in Focus、Throughline）。ccel 的謝爾蓋神父只有 6 頁內文，是網站本身這樣分，內容齊全。
- 12/24 00:15 加倍衝刺第 1 輪：加書 40 本（非古騰堡 10：ccel 正統、伍爾曼日記；psychclassics 安吉爾、鐵欽納、卡特爾、榮格心理類型、詹姆士兩篇、桑代克、卡爾金斯；成人 1 本 Thérèse Raquin）。psychclassics 頁尾「(Return to Menu)」改成在 fetch_part 濾掉，四本心理學文章 SPECIAL 版本 2 重抓。節目加 5 個（Love Happiness & Success、Modern Love、The Daily、Ologies、Ockham's Razor），Dr. Jess 改用 itunes-search。
- 12/23 22:27 使用者重置用量（1/5 前有兩倍用量）：衝刺延到 2027-01-05 22:00，每 2 小時一輪、內容加倍（書 40 本含非古騰堡 ≥10、成人 2～4 本；節目 4～6 個含深夜 2 個；詞條 40 個）。翻譯照原本 12/25 開始：當天把 books-turbo.yml translate／merge 的「false && 」拿掉；之後每輪自譯西遊記 2 回（從第 25 回）。
- 12/23 22:15 衝刺：加書 20 本（ccel.org 3：懺悔錄、謝爾蓋神父、克羅采奏鳴曲後記；psychclassics 2：小艾伯特實驗、杜威反射弧；成人 1 本 Love's Coming-of-Age）；皮爾・金書名改成配合古騰堡檔頭後已上架；節目加 Small Things Often（Gottman，night）、The Rest Is History。排除：Venus and Adonis、Catullus 詩集（年齡不明確）。拉丁美洲這輪還是沒找到符合版權的英譯。
- 12/23 21:49 使用者要求詞彙空間之後也加：托福、雅思、GRE 會考的字（字典 levels 標記；扣掉 7000 單字後托福 3,761、雅思 1,809、GRE 5,719，三種合計 8,349，只有 GRE 標記的 3,421），以及工程、新聞會用到的字；另外待做：常用片語約 1,000 個（動詞片語約 435、固定說法約 700）、古典英文、現代口語。12/23 21:50 使用者（沒有要考試）決定順序：① 7000 單字（第 1～6 級）→ ② 常用片語（從書和逐字稿統計出現次數排；寫字面意思和實際意思，不拆字根）→ ③ 新聞用字（從新聞節目逐字稿和 news.json 統計，併進「時事新聞常用字」）和工程用字（電機電子、機械、土木營建、軟體與資訊、材料、通用工程，自己整理）→ ④ 托福、雅思 → ⑤ 古典英文（thou、whence…）和現代口語（vibe、takeaway…）→ ⑥ GRE。衍生字（-ly、-ness）和英式拼法寫在原字詞條裡，不另外開詞條。速度維持每輪 20 個，不加快。12/23 21:51 使用者同意初步目標 2 萬個詞條：上面六組約 17,700（含所有有級別、不在 7000 的字約 9,200），GRE 之後再補 ⑦ 書和節目裡常出現、沒有級別的字（20 本書或 20 集以上，扣掉衍生字約 1,000～1,500）、⑧ 更多片語（50 本書或 50 集以上、有特別意思的約 500～800）、⑨ 工程每個領域加到約 150 個、新聞再加深（約 500）。
- 12/23 21:41 使用者同意：字典畫面加「看詳細詞條」（words.js addRich → wordspace.js wsRichHtml），測試 desktop/tests/_rich.mjs。
- 12/23 20:13 使用者要求衝刺「照我改好的版本執行」：成人書可收情色文學經典、深夜節目可收直接坦白談性的節目（仍由性學家、心理師、伴侶治療師或正式媒體主持；不收情色音訊故事或色情內容本身）；未成年排除規則不變；金瓶梅、肉蒲團 12/25 後翻一般段落，露骨段落保留原文、加註「此段保留原文」。
- 12/23 20:15 使用者「幫我做更詳細的分類就好」：書單大類改成 小說／詩歌與戲劇／兒童與散文／神話與民間故事／哲學與思想／心理學與社會科學／科學／歷史與人物／成人讀物（18+）；「經典小說」拆成愛情與婚姻、社會寫實與成長、冒險與歷史、推理懸疑與恐怖、科幻奇幻與諷刺、中國古典小說；西方哲學拆成古希臘羅馬、近代；另分出莎士比亞、中文詩詞與戲曲（web_books.py 檔尾 NOVEL_SUB）。新書沒指定分類時仍歸「經典小說」，加書時請直接用細分類。
- 12/23 20:16 使用者：書單搜尋欄改成 🔍 按鈕，按了才展開輸入框。
- 12/23 20:20 衝刺：加書 20 本（psychclassics.yorku.ca 2、ccel.org 2、marxists.org 1；成人 1 本 Married Love）；節目刪 Full Story、Shades of Pleasure（RSS 403），加 Sex With Dr. Jess、ABC The Science Show、Download This Show。哈吉・穆拉特 ccel 的 HTML 把第 17～25 章併在最後一頁，內容是完整的。
- 12/23 15:43 使用者要求深夜節目（含成人）和成人書籍也加入搜尋（之後一直適用）：衝刺每輪的 20 本書裡 1～2 本「成人文學（18+）」、每輪 1 個深夜節目（podcast.py group "night"）；每 6 小時例行檢查的第 7a 項（找 Podcast）也要輪到 night 組，第 8b 項（找書）也要輪到成人文學。規則：只收成年人之間的內容，有任何涉及未成年性內容或年齡不明確的一律不收（Fanny Hill、Romance of Lust、Laura Middleton、Convent School、Josefine Mutzenbacher、Satyricon 不收）；因為涉及未成年而排除的書，每次回報都要列出書名給使用者（使用者 12/23 15:44 要求「以後有未成年被排除的書籍列出書名給我」；只列書名和作者，不描述內容），並記在 MAINTAINING.md「推薦過的書」附近的「排除的書」清單；中文成人書只放原文、不自譯露骨段落；深夜節目要由性學家、心理師、伴侶治療師或正式媒體主持，談性與感情，不收色情內容本身。
- 12/23 15:41 使用者「Podcast也是加強抓取，25之後翻譯」：update.yml 抓 Podcast 每節目 50 集（PER_FEED=50）、AI 聽寫每次 85 分鐘／每節目 50 集；「翻譯考卷和逐字稿」改成台灣時間 12/25 起自動恢復。新增 6 個母語節目：NPR Short Wave、Life Kit、The Indicator、99% Invisible、Stuff You Should Know、BBC Witness History。
- 12/23 15:37 使用者「優先抓書並上架，12/25後再執行翻譯」：12/24 前所有翻譯暫停——books-turbo.yml 的 translate、merge 用 `if: false &&` 關掉（只剩每小時抓新書）；update.yml 的 M 在 12/25（台灣時間）起自動變回 15；衝刺改成每輪抓 20 本書＋補 20 個字，不做自譯；例行檢查的自譯（8e）也先跳過。12/25 起：自譯從西遊記第 25 回接著翻；要再開加速翻譯就把 books-turbo.yml 的 `false &&` 拿掉並放寬日期。
- 12/23 15:36 使用者「加強抓書頻率」：衝刺每輪多加 10 本新書（BOOKS 接在最後），例行檢查照舊每次 5 本。12/23 先加 10 本：諾桑覺寺、曼斯菲爾德莊園、四簽名、月光石、三人同舟、白牙、小公主、撒克遜英雄傳、白衣女人、少女波麗安娜。
- 12/24 前衝刺（使用者：「在 12/24 前我能重設使用量，能在那之前幫我加快單字翻譯、抓書及翻譯嗎」）：每 2 小時多一次「衝刺」排程補 40 個高頻字詞條＋道德經自譯；GitHub 另外用 books-turbo.yml 同時 8 台機器翻書、跑完自動接下一輪（12/24 後自動停；這段期間 update.yml 只抓新書不翻）。道德經新譯進度：1.txt 第一～九章、2.txt 第十～十八章、3.txt 第十九～二十七章、4.txt 第二十八～三十六章、5.txt 第三十七～四十五章、6.txt 第四十六～五十四章（12/22），下一個 7.txt 第五十五～六十三章。西遊記自譯：第 1～6 回（12/22，books_src/journey-west/1～6.txt），下一回第 7 回。

## 使用者已經說不要的功能建議（例行檢查回報時不要再提）

盲聽模式、跟讀錄音模式、聽寫模式、電影字幕匯入、Netflix／Language Reactor 相關、只放連結的影片平台、澳洲俚語小字典、錯題和單字本印成 PDF、緊急狀況英文卡、拍照翻譯（先不用）、首頁「今日任務」加「寫一段英文」、教學課做完提示去作文批改、單字頁「今天大概要做幾題」預估。

## 今日名言

`desktop/renderer/quotes.js` 的 QUOTES。只放作者過世很久、出處查得到的名言（寫清楚出自哪本書、哪篇演說、哪一年）；網路上常見但出處不明或被誤傳的（哈佛圖書館訓言、很多「馬克吐溫名言」）不放。現代譯本有版權，翻譯的名言要用舊的公共領域譯本。每句名言都要在 `desktop/renderer/quotes_story.js` 的 STORIES 寫「由來」（用名言開頭的字當代號；英文一句、中文一句，自己寫、內容要查證；經典好書裡有全文就寫 book）。

## 推薦過的書（例行檢查推薦好書時不要重複）

- 已在 App（經典小說）：見 `desktop/tools/web_books.py` 的 BOOKS。
- 中國名著英譯：西遊記、水滸傳在古騰堡沒有公共領域英譯本（Waley 的 Monkey 1942、賽珍珠的 All Men Are Brothers 1933 都還有版權），只能推薦書名。
- 有版權、只推薦過書名：Wonder（奇蹟男孩）、Holes（洞）、The Rosie Project（擁抱羅西計畫）、Oxford Bookworms／Penguin Readers 分級讀本、The Little Prince（小王子，英譯本）、Tuesdays with Morrie（最後14堂星期二的課）、Educated（Tara Westover 的自傳）、Man's Search for Meaning（活出意義來）。
- 12/25 13:30 推薦：Cloudstreet（Tim Winton，澳洲伯斯兩家人二十年的故事）、The Remains of the Day（石黑一雄，英國老管家回顧一生）。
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
- 先上架、後翻譯（使用者 2026-12-22：「所有你抓到的書都比照處理，先上架、後翻譯」）：沒有公共領域英譯的中文書，用 web_books.py 的 CN_ORIG 先放古騰堡中文原文（每回一章、每句一行，只有中文、標示「還沒英譯」），books_src/<書>/<回>.txt 翻好的回自動換成中英對照（檔名就是回數）。目前 CN_ORIG：西遊記、水滸傳、封神演義、儒林外史、搜神記、浮生六記、山海經、好逑傳。原文是簡體字的不放。英文書本來就是先上架、再由自動翻譯慢慢補中文。
- 18+ 的書也要全文翻譯（2026-12-22 使用者「還有18+的也是」）：英文的查泰萊夫人的情人、愛經、八卦珠寶、穿裘皮的維納斯由自動翻譯照常補中文；中文的金瓶梅、肉蒲團排進自譯清單最後面，劇情、對話、詩詞都照翻，露骨的性描寫段落不逐句翻，改用一句英文概述並標「（此段為露骨性描寫，略譯）」。
- 自譯速度（2026-12-22 14:11 使用者：「所有內容請幫我全文翻譯」，選「只用自譯，加快速度」）：中文原文書不用機器翻譯；12/24 前的衝刺每輪翻 3 回（3 個子代理同時翻、另外 3 個沒看過翻譯過程的子代理審稿），例行檢查每次 1～2 回。
- 自譯順序（2026-12-22 使用者要求西遊記、水滸傳提前；道德經翻完就接西遊記，再水滸傳，之後照下面順序；每次例行檢查翻 1～2 回，做完一本再換下一本）：
  1. ~~白蛇傳〈白娘子永鎮雷峰塔〉（警世通言卷二十八，約 1.5 萬字）~~ 2026-12-18 全篇六段完成，每段都經獨立審稿。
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
  11. 資治通鑑精選（名篇，例如卷一三家分晉與「臣光曰」）、史記精選（項羽本紀、刺客列傳等）：都沒有公共領域英譯，原文用中文維基文庫，文言文要附白話。
- 三國演義後半部（第 61～120 回）：Brewitt-Taylor 第二冊是公共領域（他 1938 年過世），但古騰堡還沒上架；每月查一次，上架就直接加，到西遊記翻完還沒有才自己翻。
- 金瓶梅、肉蒲團（2026-12-22 使用者要求「露骨的也幫我翻譯」）：排在自譯清單最後（西遊記翻完再開始）。**譯法已改**（12/24 23:05～23:13 使用者）：一般段落完整翻；露骨段落偏向精準翻譯，比喻、詩詞、意象照實翻，保留中國意象，用文學語氣不用粗俗字眼，只有直接寫器官的少數句子用文學性說法帶過（範例見下方 12/24 23:10 紀錄）；中文欄保留完整原文。原文寫明未成年的段落先查年齡、列給使用者決定。
- 來源不限古騰堡（使用者：「不一定只要古騰堡，上網搜尋全部網站」）：英文維基文庫、ctext.org（中國哲學書電子化計劃，有 Legge 等舊譯）、sacred-texts.com、archive.org（只用已校對的文字，OCR 亂碼多的不用）、大學或圖書館的數位典藏都可以找。每個來源都要確認：譯本本身是公共領域（譯者過世超過 70 年、美國也過期），網站沒有禁止轉載文字的條款，文字品質夠好。整本書不在古騰堡時，web_books.py 要支援「每章一個 ws:／url: 來源」的書（第一次遇到時建好機制並寫測試）。中文原文（自譯用）也可以用 ctext.org、中文維基文庫。
- 神話類（使用者：「山海經等等神話故事也要」）：搜尋古典名著時神話傳說優先，新找到沒有英譯的神話典籍（例如穆天子傳、列仙傳、神仙傳、拾遺記）排進自譯清單。
- 查過但不能放的：好逑傳 Davis 1829 譯本只有 archive.org 掃描；Chinese Fables and Folk Stories（1908）作者 Chow-Leung 卒年不明。

## 西方哲學（2026-12-16 使用者：「那西方哲學的書呢？」「黑格爾等等」）
- 2026-12-18 版權規則放寬（使用者：「類似這種，但有開放版權的要加」）：只要在美國已是公共領域（例如 1930 年以前出版），而且在台灣也已過期（台灣是作者／譯者過世滿 50 年），或有開放授權（CC BY 等），就可以放；不再要求「過世超過 70 年」。依這條加了：海倫・凱勒自傳（#2397）、黑人的靈魂（#408）、太陽依舊升起（#67138）、小熊維尼兩本（#67098、#73011）、愛因斯坦相對論淺說（#30155）、羅素哲學問題（#5827）、紀伯倫先知（#58585）。
  - 甘地自傳（Mahadev Desai 譯，譯者 1942、甘地 1948 年過世，美國也已過期）：古騰堡沒有，Standard Ebooks 有但不能用程式抓（會封 IP），英文維基文庫還在轉錄中 → 等維基文庫轉錄完成後用 COLLECTIONS 每章 ws: 來源放。
  - 之前記「以後才能放」的書要用新規則重新看：列子（Giles 1958 年過世 → 台灣已過期，美國 1912 年出版也已過期 → 可以放，要找文字來源，sacred-texts.com 有）、盧梭社約論 Cole 譯（1959 年過世 → 台灣已過期；美國 1913 年出版已過期 → 可以放）、少爺 Mori 譯（1959 → 可以放，要確認美國狀態）。
- 2026-12-18 查中國經典與各國同類書（使用者要求「大學、中庸、資治通鑑等等，以及全球類似的書籍，自己上網搜尋」）：
  - 已加：大學・中庸（含論語，Legge，古騰堡 #3100）、孟子（Legge，英文維基文庫 The Chinese Classics/Volume 2/The Works of Mencius/chapter1～14，用 COLLECTIONS 每章一個 ws: 來源，第一次用這個方式整本放書，下次確認抓到的內容沒有夾中文原文或註解雜訊）、神道（Aston #55973）、長征記（#1170）、李維羅馬史 1–3 卷（#10828）、塔西佗編年史・提比略（#7959）。
  - 資治通鑑：294 卷、約 300 萬字，沒有公共領域英譯（只有 Fang、de Crespigny 等有版權的部分譯本），整部自譯不可行 → 排進自譯清單「資治通鑑精選」（例如卷一三家分晉與「臣光曰」、赤壁、玄武門等名篇）。史記同樣沒有公共領域英譯 → 自譯清單「史記精選」（項羽本紀、刺客列傳等）。
  - 列子：Lionel Giles 1912 年譯本，Giles 1958 年過世，2029 年才能放。
  - 古事記：Chamberlain 譯本（1882，公共領域）只在 sacred-texts.com，古騰堡沒有；之後用 url: 每章來源放。日本書紀（Aston）同樣在 sacred-texts。
- 2026-12-18 使用者要求：優先充實書庫（各類都要，含宗教信仰、人文、歷史、政治經濟社會），不再有「翻譯不到 30% 不加書」的限制，每次例行加 5～10 本；使用者說想先看哪本，就加進 web_books.py 的 PRIORITY，自動翻譯會先整本翻完那幾本。
- 經典好書分類（renderer/app.js 的 BK_GROUPS；web_books.py 的 KIND 是小分類、REGION 是地區）：文學（經典小說、短篇小說、兒童文學與童話、經典詩歌、戲劇、散文與隨筆）、神話與民間故事（神話與史詩、民間故事與奇譚）、哲學與思想（東方經典與思想、西方哲學、心理學（12/23 新增）、宗教經典、政治、經濟與社會、科學經典）、歷史與人物（歷史經典、傳記與自傳、名言與名篇）、成人讀物（18+）（成人文學（18+）：使用者 2026-12-22 要求「成人讀物（18+）的也放上去」；只放公共領域的文學經典，牽涉未成年人性內容的一律不放，例如 Fanny Hill（女主角 15 歲）、金瓶梅、The Romance of Lust）。地區：中國、日本・印度・亞洲、歐洲、美洲、澳洲、非洲與中東。新書一定要同時設 KIND 和 REGION。沒有書的分類不會顯示。（renderer/app.js 的 BK_KINDS、web_books.py 的 KIND）。
- 已加：理想國（Jowett）、愛比克泰德手冊（Higginson）、哲學的慰藉（H. R. James）、君王論（Marriott）、方法導論（Veitch）、洛克政府論下篇、休謨人類理解研究、康德道德形上學基礎（Abbott）、黑格爾哲學史講演錄第一卷（Haldane）、叔本華人生的智慧（Saunders）、彌爾論自由；原本就有沉思錄、蘇格拉底的申辯。
- 待處理：
  - 黑格爾《歷史哲學》（Sibree 譯，Sibree 1909 年過世）不在古騰堡，marxists.org 有全文，要用「每章一個 url: 來源」的機制加。
  - 尼采《查拉圖斯特拉如是說》（Thomas Common 譯 #1998）可以用，但書後附的 Ludovici 註解有版權（Ludovici 1971 年過世），要用 SPECIAL 把附錄切掉再加。
  - 亞里斯多德《尼各馬可倫理學》F. H. Peters 譯本（#8438）：Peters 卒年查不到，先不放；可以找 W. D. Ross 以外、譯者確定過世超過 70 年的版本。
  - 盧梭《社會契約論》古騰堡的 G. D. H. Cole 譯本 Cole 1959 年過世，2030 年才能放；找更早的譯本（例如 1895 Tozer）。
  - 之後可以考慮：斯賓諾莎《倫理學》（Elwes）、帕斯卡、蒙田隨筆（Cotton）、奧古斯丁懺悔錄（Pusey）、霍布斯利維坦、愛默生、梭羅。

## 古典名著輪流搜尋紀錄
每次例行檢查輪流挑 2～3 個分類搜尋，記一行：日期｜分類｜找到什麼／加了什麼。
- 2026-12-23 13:30｜散文與隨筆、民間故事與奇譚、東方經典與思想｜加了哈茲里特《席間閒談》#3020、史蒂文生《給少男少女》#386、切斯特頓《了不起的小事》#8092、米特福《古日本物語》#13015、《印度文學選》（Edwin Arnold 譯嘉言集等）#13268。Babbitt《本生經故事》#62514 作者卒年不明先不放；Ryder 譯《五卷書》（1925，Ryder 1938 年過世）在古騰堡沒找到，維基文庫有，之後可以用 COLLECTIONS 放。下次輪：傳記與自傳、戲劇、經典詩歌。
- 2026-12-23 07:30｜西方哲學、科學經典、宗教經典｜加了光論（惠更斯，Thompson 譯 #14725）、純粹理性批判（Meiklejohn 譯 #4280）、邏輯哲學論（Ogden 譯 #5740）、佛陀的福音（Carus #35895）、神道（Aston #46038）。巴斯卡《思想錄》#18269 譯者不明、導讀是 T. S. Eliot（1931 版權待確認），先不放。古事記 Chamberlain 譯在古騰堡沒找到編號（sacred-texts 有），之後再看。下次輪：東方經典與思想、散文與隨筆、傳記與自傳。
- 2026-12-22 19:30｜短篇小說、兒童文學與童話、歷史經典｜加了原來如此的故事 #2781、五個孩子和沙精 #778、薩基短篇集 #269、父與子（Hogarth 譯，#47935）、馬可波羅遊記第一冊（Yule 譯、Cordier 修訂，#10636）；名篇加威爾遜十四點（維基文庫）。下次輪：西方哲學、科學經典、東方經典與思想。
- 2026-12-17 01:30｜歷史經典、科學經典｜加了希臘羅馬名人傳 #674、高盧戰記 #10657、伯羅奔尼撒戰爭史 #7142、物種起源 #1228、蠟燭的化學史 #14474。下次輪：宗教經典、散文與隨筆、民間故事與奇譚。
- 2026-12-17 07:30｜宗教經典、散文與隨筆、民間故事與奇譚｜加了古蘭經（Rodwell 譯，#2800；導言 Margoliouth 1924 年過世，已是公共領域）、培根論說文集 #575、俄羅斯民間故事（Ralston 譯，#22373）。白蛇傳第一段自譯完成，經獨立審稿修正。下次輪：經典詩歌、傳記與自傳、東方經典與思想。Culips 新 RSS 位址還沒找到可驗證的（podnews 說是 Blubrry 供稿），下次再查。
- 2026-12-17 13:30｜經典詩歌、傳記與自傳、東方經典與思想｜加了草葉集 #1322、切利尼自傳（Symonds 譯，#4028）。東方經典：孟子 Legge 全譯不在古騰堡（只有 chinese-lit 裡的節選；nothingistic.org 有 HTML 全文，要用每章 url: 來源機制，之後做）。下次輪：神話與史詩、戲劇、經典小說。
- 2026-12-17 19:30｜神話與史詩、戲劇、經典小說｜加了馬比諾吉昂（Lady Guest 譯，#5160）、白鯨記 #2701。戲劇這輪沒加（希臘悲劇 E. P. Coleridge 譯本要再查古騰堡編號）。下次輪：短篇小說、兒童文學與童話、歷史經典。
- 2026-12-18 01:30｜短篇小說、兒童文學與童話、歷史經典｜加了希羅多德歷史上下冊（Macaulay 譯，#2707、#2456）。木偶奇遇記古騰堡 #500 是 Carol Della Chiesa 譯（1972 年過世，要到 2043 年才滿 70 年），不能放。短篇小說這輪沒加。下次輪：西方哲學、科學經典、東方經典與思想。
- 2026-12-18 07:30｜西方哲學、科學經典、東方經典與思想｜加了小獵犬號航海記 #944、柏拉圖會飲篇（Jowett 譯，#1600）。東方經典這輪沒有新的（孟子全譯仍待 url 機制）。下次輪：宗教經典、散文與隨筆、經典詩歌。
- 2026-12-18 13:30｜宗教經典、散文與隨筆、經典詩歌｜加了湖濱散記 #205、伊利亞隨筆（蘭姆，#10343，Lucas 編，1938 年過世）。宗教經典這輪沒加新書（聖經 KJV 之後再評估）。經典詩歌沒加。白蛇傳全篇完成，下一本自譯：道德經現代英譯。下次輪：神話與史詩、戲劇、經典小說。
- 2026-12-18 19:30｜神話與史詩、戲劇、經典小說｜加了貝武夫 #16328、吉爾伽美什（古巴比倫版，Jastrow/Clay 1920，#11000）、列王紀（Zimmern 改寫，#2788）、失樂園 #26、十日談（Rigg 譯，#23700）、柳林風聲 #289。修了：目錄章節拿掉、所有章節超長就切、孟子章號補零重試、高盧戰記書名、維基文庫 429 會等一下再重試（道德經原文）。下次輪：短篇小說、兒童文學與童話、歷史經典。
- 2026-12-16｜中國名著、神話、西方哲學｜加了道德經、莊子、紅樓夢兩冊、三國第一冊、聊齋兩冊、詩經、中國文學選、中國童話等 4 本、薄伽梵歌、荷馬兩本、西方哲學 11 本

- 2026-12-23 使用者：「抓節目一樣上去，但先不用翻譯中文」：update.yml 的「翻譯考卷和逐字稿」加了 if: false 暫停；每節目改抓 30 集（PER_FEED）、AI 對時也做 30 集。網站空間（GitHub Pages 1 GB 上限）約剩 70 MB，使用者在研究擴充；要恢復翻譯就刪掉 if: false。

## 章節切錯待修（2026-12-16 發現）
- ~~封神演義（fengshen）只切成 7 回~~（12/22 修好：古騰堡版的回目黏在上一回最後一句後面，而且用不換行空白；cn_chapters 先斷行，hsh 改 cn2 讓全部中文書重切，現在 99 回）。
- 儒林外史（rulin）古騰堡 #24032 本身缺第 2～11 回、第 21 回重複、回目和內文黏在同一行，還有簡體字（复）。要改用中文維基文庫逐回抓（還沒做）。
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
- 書單隨機推薦一本（12/25 07:40 使用者：不用）
- 成人讀物（18+）加「我已滿 18 歲」確認（2026-12-22 使用者：不用）
- 書單加「有英譯／只有原文」篩選（2026-12-22 使用者：不用）
- 書單最上面加一排「最近新增」（2026-12-23 使用者：不用，改做更詳細的分類）
- 2026-12-17：書單顯示「大約幾小時讀完」、自譯書放「看原文校對紀錄」的連結。
- 2026-12-17：經典好書每章讀完跳出這章的生字、讓使用者加進單字本。
- 其他不要的見例行檢查第 10 項的清單。

- 穿裘皮的維納斯（Venus in Furs，古騰堡 #6852）：Fernanda Savage 英譯 1921 年出版，譯者生平查不到（可能是筆名）。美國已是公共領域；台灣著作權法第 32 條，別名或不具名著作保護到公開發表後 50 年（1971 年已過），使用者 2026-12-22 要求加入。如果之後查到譯者真名且 1976 年後才過世，要拿掉。
- 不放：Fanny Hill（女主角 15 歲就有性情節）、The Romance of Lust、Laura Middleton、The Convent School、Josefine Mutzenbacher 等牽涉未成年人或亂倫性內容的書，使用者要求也不放。

## 自己上傳的書（2026-12-22 使用者要求）
- renderer/mybooks.js：匯入 txt／md／html／epub（用內建 DecompressionStream 解 zip）／pdf（pdf.js），切章（CHAPTER、羅馬數字等標題；每章最多 400 句）、切句，存在 IndexedDB「ep-mybooks」，不上傳。背景用 api.translateMany 一次 30 句翻成繁中（機器翻譯）。
- 校正：讀書時打開中文按「修改翻譯」；自己上傳的書直接改在書裡（fixed），內建書的校正存在 kv「bkfix」（key：書:章:句），會跟著備份。
- renderer/bookfile.js：讀檔、切章切句、譯名替換（applyNames）、檢查譯文（suspicious）、整理標點（tidyZh）。純計算，App 和下面的 AI 頁共用，不可以 import 其他模組。
- 寫入一律用 mybooks.js 的 modify()（同一個交易裡讀、改、寫），不然背景翻譯和使用者的修改會互相蓋掉。
- 匯出入格式 .epbook.json：`{format:'ep-book', src, title, author, names:[{en,zh,alt}], chapters:[{title,zh_title,lines:[{en,zh,para?,fixed?}]}]}`。src 相同就是同一本：再匯入會更新，並留住 fixed 的句子。書不在雲端備份裡，要靠匯出。
- 翻譯品質：App 裡是機器翻譯；要更準就用 AI 頁，或把公共領域的書加進書庫（有審稿）。
- 「AI 書籍翻譯」頁：原始碼 desktop/tools/ai_book/（index.html、app.js），加上 renderer/bookfile.js 三個檔案一起發布到 https://claude.ai/artifact/2DrH3sN7hnGBRoePPRAQnU （使用者的 claude.ai artifact，不在 GitHub Pages 上；改了要重新發布）。用看頁面的人的 Claude 帳號翻譯，不用金鑰；遇到用量上限就停，不可以自動重試。書存在頁面資料庫的私人區 data/users/<id>/lists/books、text（每 40 句一份）。
- 測試：desktop/tests/_mybooks.mjs、_mybooks2.mjs、_aibook.mjs（AI 頁，用假的 Claude）、_safety.mjs（備份退回、慢網路）。

## 畫面規則（2026-12-22 使用者要求檢查冗餘）
- 手機下方選單要大、可以左右滑（2026-12-22 使用者要求），不要再縮小塞成一排。
- 首頁「最近更新」：renderer/updates.js。**每次改版或加內容，在 renderer/updates.json 最上面加一條**（`t` 用 UTC 時間、`text` 一句話，留最近 12 條）；新集數、考卷、單字發音由 web.js 比對後自動加，不用寫。
- 選單 8 項；併在一起的頁面由 renderer/titletabs.js 在標題列切換（TAB_IN 記每一頁屬於哪個選單項）。新功能先放進現有頁面，不要多加選單項，也不要同一個入口放很多頁。
- tests/_crawl.mjs：`EP_WEB=<建置資料夾> node tests/_crawl.mjs [desk] [分頁,…]`，每種按鈕點一次再往下一層，檢查錯誤、超出畫面、undefined、重複選項、太小的按鈕。
- 時事 news.txt 每則以 `date ` 開頭切段，內容要 3～5 句，build_wordspace.py 會檢查。
- **網站大小**：GitHub Pages 上限 1 GB，2026-12-22 約 915 MB；data_audit.py 超過 940 MB 會警告。加書、加例句音檔前先看。

## 翻譯準確度（2026-12-22 使用者選 1、3）
- core/translate.py：translate_context（同段最多 6 句合起來翻，用 split_zh 切回；句數對不上那段改逐句）、suspicious（沒翻、沒中文、中文裡留一大段英文、長度比例不合理）。web_books.py 翻譯用 translate_context；每次留 QC_SHARE（預設 15%）時間檢查已翻好的章，可疑句重翻，查過的章在章檔和目錄記 qc:1；使用者校正過（fixed）的句子不動。自己上傳的書在 mybooks.js 用同樣做法（每段最多 520 字元）。

- 西遊記自譯進度（2026-12-23 下午）：第 1～24 回全部上架（第 10 回的兩條待查在 12/23 查清楚；第 19～24 回的待查依新唐人連載本補缺字或加註「說法不一」）。第 12 回古騰堡本缺的兩段已在 12/23 依維基文庫本補譯（審稿過）。維基文庫第 20 回以後的網頁常打不開，可改用新唐人網站的中文連載對缺字（只看中文原文）。下一輪從第 25 回接著翻。
- 西遊記自譯進度（2026-12-25 03:30）：第 25、26、27 回上架（照「保留中國意象」，各經獨立審稿；26 回 12 條、27 回 7 條待查辭典查不到，註寫說法不一並記在待查.txt）。下一個：第 28、29 回。
- 西遊記自譯進度（2026-12-25 06:xx）：第 28、29 回上架（各經獨立審稿，28 回修 12 處、29 回修 17 處；波月洞 Moon-in-Waves Cave、黃袍怪 Yellow Robe Demon、寶象國 Precious Image Kingdom）。下一個：第 30、31 回。
- 西遊記自譯進度（2026-12-25 08:30）：第 30、31 回上架（各經獨立審稿，30 回修 11 處、31 回修 15 處；銀安殿 Hall of Silver Peace、奎木狼 Kui the Wood Wolf）。第 27 回註「逼法的」解作勉強，審稿依書中三處用法認為是「認真、起勁」，之後整理舊檔時可改。下一個：第 32、33 回。
- 西遊記自譯進度（2026-12-25 10:30）：第 32、33 回上架（各經獨立審稿，32 回修 17 處、33 回修 26 行；平頂山 Level-Top Mountain、蓮花洞 Lotus Flower Cave、金角／銀角大王 the Great King Golden Horn／Silver Horn、精細鬼／伶俐蟲 Shrewd Ghost／Clever Bug）。第 34、35 回上架（審稿修 13、6 處；壓龍洞 Dragon-Crushing Cave、幌金繩 Shimmering Golden Rope、者行孫 Novice the Sun、行者孫 Novice Sun）；第 36、37 回上架（審稿修 8、21 處；寶林寺 Precious Grove Monastery、烏雞國 Black Rooster Kingdom、道人 temple servant）；第 38、39 回上架（審稿修 18、12 處；荼蘼 tea roses、那話兒 you-know-what，第 16、31 回一起改）；下一個：第 40、41 回。
- 道德經新譯進度（2026-12-23）：全部八十一章完成（1.txt～9.txt），每份都經獨立審稿。

## 例句 AI 語音（音檔倉庫 english-practice-media 的 audio.yml）
- 2026-12-17 起一直失敗：torch 2.16 拿掉 torch.jit.script，kokoro 用到的 curated-transformers 會打不開。12/22 固定 `torch<2.16`；要放寬之前，先確認 `import kokoro` 能成功。

## 試卷作答（2026-12-22 改版）
- 使用者要求：**文章、題目上不可以蓋任何東西**；作答列放在題目下面，跟考卷同字體同大小、有題號。
- renderer/answerrows.js：決定每一列放在哪裡（gaps）；空白不夠時 app.js 的 splitCanvas 把卷面切開往下推，選項、文字層、跳題都用 shiftOf 算位移。
- renderer/keys.js：答案檔讀不到（掃描圖、特殊字型、多科合併）的答案、掃描卷選項座標、讀不出來的大題配分。`B|C`＝都給分，`*`＝一律給分。警專 41 第 31～35 題官方檔讀不到，是自己解的，畫面上有註明。
- 新增考卷或改 parser.js 後一定要跑：`EP_WEB=<建置資料夾> node tests/_papers.mjs [desk] [id 開頭,…]`（照答案點完要滿分、選項不能被蓋住）。全部一次約 2～3 分鐘，分成 4 組平行跑約 1 分鐘。
- 手動整理的官方考卷（基測、會考補考／試辦、大考中心參考試卷、115 會考）：清單在 `desktop/core/official.json`（`origin` 是官方來源），檔案在 `data/papers/`，爬蟲不會覆蓋。要再加：放好 paper.pdf／answer.pdf／meta.json，official.json 和 data/catalog.json（加 `"web": true`）各加一筆，再跑 `node tools/pdf_corpus.mjs` 補題庫索引；中文翻譯由每天的更新自動補。
- 基測掃描卷（90～99、102）的 PDF 是頁面圖＋隱形文字層，選項位置逐題校正過；答案在 keys.js，照官方答案表的欄位座標讀出並抽查過。
- 會考官網 115 年起把檔案放在 Google 雲端硬碟：閱讀卷會自動從年度頁抓；聽力是壓縮檔，要手動加。
- 學力檢測（`saa-年-年級`）：已收 109～115 年七、八年級。109～111 年選項是①②③④，也由 parser.js 的 circled 轉成 (A)～(D)；109-8 題號字型讀不到，PDF 另外疊了看不見的題號。題本、答案在 https://saaassessment.ntcu.edu.tw/ExamReleases ，只收閱讀那幾頁（使用者說聽力不用），答案寫在 `keys.js`；選項是「○」疊字母，由 `parser.js` 的 circled 合成「(A)」。
- 新考卷的 PDF 超過 1 MB 先用 gs 壓（圖片 150dpi），壓完要比對文字和畫面、再跑 `_papers.mjs`；網站上限 1 GB。
- 出版社、學校聯合模擬考（北模、全模、新詮達、妙妙卷…）不放進網站，請使用者自己用「匯入 PDF」。2026-12-22 使用者說可以放，查過的結果：近年北模是翰林自行命題的廠商出版品（新北市教育局 2025-09 說明），不能放；101～107 年學校輪流命題的北模、中模，找到的 31 個雲端連結都失效，其他網站要登入或已下架。使用者有檔案再處理。
- **例句聲音與反白翻譯（全 App 都要有，使用者要求）**：新的英文例句旁邊一律放 `sayBtn(英文)`（ui.js，全域處理 `data-speak`，不用接事件）；反白翻譯在 `pop.js` 的 `inSelectArea`，預設整個 App 都可以，只有還沒作答的畫面由 `examLocked` 鎖住，新增測驗畫面要記得加。例句不要放在 `<button>` 裡（iPhone 選不起來），答完的選項改用 `div.opt-done`。新的蓋版畫面加進 `OVERLAYS`。改完跑 `EP_WEB=… node tests/_select.mjs [desk]`。
- **今日時事整篇**（2026-12-22 使用者要求看整篇、最少留 5 天、超過自動刪除）：`desktop/tools/web_news.py` → `data/news.json`，由 `.github/workflows/news.yml` 每 4 小時跑。只收 Global Voices 自己寫的文章（CC BY 3.0，頁尾要標作者、原文、授權、中文是自動翻譯），合作媒體轉載的跳過。路透、法新這類有著作權，不能整篇放。自己寫的短篇仍寫在 news.txt，build_wordspace.py 只輸出最新 8 則，App 再濾成最近 5 天。
- **背單字進度**：`wordspace.js` 的 saveRun／loadRun（localStorage `ep-wsrun`），每畫一題就存。測試：`EP_WEB=… node tests/_wsresume.mjs`。
- 閱讀頁工具列用 `rdBtn`（app.js）做大按鈕，不要再用 `btn sm`；使用者要大、要明顯。
- **閱讀首頁要精簡**（2026-12-22 使用者說太亂）：不要再加說明文字、標籤或新的一排按鈕；新的篩選條件放進「篩選」裡。
- **VOA 文章標題中文**：`desktop/tools/voa_titles_zh.txt`（人工翻，優先）＋`web_titles.py`（新文章機器翻）→ `data/podcast/titles-zh.json`。
- **聽力一集的頁面**：逐字稿按鈕用 `trTool`（一排、左右滑、`L.trToolX` 記住滑到哪）；測試 `EP_WEB=… node tests/_eptools.mjs`。手機下方選單捲動：`tests/_navscroll.mjs`。
- **正在播放列**：`renderer/nowplaying.js`（畫面）＋ app.js 的 `NOW`／`initNowPlaying`。影片播放器放在 `#vid-live`（在清單外面，重畫清單不會中斷），換頁時用 CSS（`body.np-video`）固定到播放列；YouTube 的 iframe 不可以搬動，一搬就重新載入。位置都存在 `LPOS.d.eps`（kind：沒有＝Podcast、video、yt）。YouTube 進度靠 `enablejsapi=1` 的 postMessage。測試：`EP_WEB=… node tests/_nowplay.mjs [截圖資料夾] [desk]`（YouTube 用假的播放器）。
- 閱讀頁不可以左右滑：書的內容（尤其自己匯入的）常有超長的字，測試 `EP_WEB=… node tests/_readwide.mjs`。
- **聽力、影片標題中文**：`web_titles.py` → `data/podcast/titles/<節目>.json`；翻不好的在 `voa_titles_zh.txt` 加一行（英文<Tab>中文）推上去，`titles.yml` 會重跑。App 用 `tMain/tZh`。測試 `_titles.mjs`。
- **離線資料**：`offline.json` 有每個檔案的大小（sizes），`web_offline.js` 的 `tidy()` 用它清重複、清舊檔、找出要重抓的；下載時帶 `x-ep-off` 標頭，service worker 就不會再存一份。測試 `_offclean.mjs`。
- **書籍壓縮**（2026-12-23）：翻好查過的章由 `web_books.py` 的 `pack()` 壓成 `data/books/<書>/<章>.json.gz`，目錄記 `gz:1`；還在翻的維持 `.json`，翻完下次自動壓。讀寫一律用 `load()`／`save()`，不要直接開檔。App 用 `bookJSON(p, gz)`，兩種都會試。測試 `test_books_pack.py`、`_bookgz.mjs`。
- **音檔倉庫** `english-practice-media`（2026-12-23）：主倉庫網站上限 1 GB，例句語音（exsay/）和考卷聽力（media/）搬到那邊，網址 `../english-practice-media/`（同一個網站來源）。例句錄音、清單由那邊的 `audio.yml` 做；新考卷的聽力先進主倉庫 `data/media`，那邊每 3 小時複製過去。App：`ui.js` 的 exBase、`bridge_web.js` 的 mediaMoved，讀不到就退回 `data/`。離線清單的 `base` 表示檔案在音檔倉庫。測試 `_media.mjs`、`_offclean.mjs`。
- 作答畫面（手機）捲動時不可以改變 `#pdf-scroll` 的高度，否則 iPhone 會閃。測試 `_exambar.mjs`。
- **YouTube 字幕按鈕**：`ytSubApply()` 用嵌入播放器的訊息 `setOption captions track`（YouTube 沒有正式寫在文件裡，哪天失效就退回叫使用者按 CC）；中文優先用影片附的，沒有就用自動翻譯 zh-Hant。畫質沒有辦法從外面指定。
- **TED 雙字幕**：清單 `data/videos-ted.json`（`tools/web_ted.py`，手動跑）。TED 規定：不可以把影片檔抓進自己的播放器、要標出處連回 TED、不可改字幕，所以影片用 YouTube 官方播放器、字幕由手機直接讀 `hls.ted.com`，不存進倉庫。TED 自己的嵌入播放器不回報秒數，不能用。YouTube 版片頭秒數是估的（`TED_INTRO`），使用者回報調了幾秒就改這裡。一般 YouTube 影片做不到雙字幕（拿不到字幕文字）。測試 `_tedsub.mjs`。


## 不收同性戀題材的書（2026-12-23 22:23 使用者：「同性戀的書先不要放進來」）
- **12/24 21:40 使用者更正：「以後男同性戀的才不加」** → 只有以男同性戀為主題或有明顯男男情節的書不收；女同性戀情節不再排除（The Rainbow 已加）。不確定的列給使用者判斷，不要自己排除。
- 12/24 20:23 使用者：Savage Lovecast「再放回去，以後只有書不要放同性戀」。已放回。**這條規則只管書**；Podcast（含深夜節目）不用排除同志主題。
- 12/24 20:24 網站空間：data 約 821 MB（上限 1000 MB；書 527、考卷 125、Podcast 123）。使用者決定「25以後翻譯完的書都壓縮」＝維持現行規則（翻好、檢查過的章壓成 .json.gz），還沒翻的章不壓、Podcast 逐字稿不搬。衝刺每輪回報網站空間。12/24 20:25 使用者：「太滿就放另一個倉庫」——data 超過 950 MB 時不用再問，直接把最大、最少變動的部分（優先：已翻好壓縮的書章，其次考卷 PDF）搬到音檔倉庫 english-practice-media 或新開的資料倉庫（Public、不放任何權杖），App 照 ui.js exBase／bridge_web.js mediaMoved 的做法先讀主倉庫、讀不到再讀另一個倉庫，離線清單用 base 標出位置，搬完回報。
- 12/24 20:25 使用者：「太滿就放另一個倉庫」→ data 超過 950 MB 時不用再問，直接把比較不會再變動的內容（例如已翻完壓縮好的書章、舊考卷 PDF）搬到另一個倉庫（先用音檔倉庫 english-practice-media，做法照例句語音：App 先讀主倉庫、讀不到再讀 ../english-practice-media/；自動更新流程和離線清單要一起改、測試要過），回報搬了什麼。
- **12/25 03:30 已搬**：data 到 942 MB，把考卷 PDF（data/papers/*/paper.pdf、answer.pdf，253 個、126 MB）搬到音檔倉庫 english-practice-media 的 papers/；主倉庫 data 降到 822 MB。bridge_web.js 的 getBytes：papers/ 先讀 data/、沒有再讀 ../english-practice-media/（新抓到的考卷還放 data/）；build_web_data.py 有 meta.json 就算下載過，不會重抓 PDF；離線清單多一包「考卷 PDF」（base 是音檔倉庫）；音檔倉庫的 tools/index.py 把 papers/*.pdf 列進 files.json，audio.yml 會 git add papers；tests/_papers.mjs 用 EP_MEDIA（預設 /home/claude/epm，音檔倉庫的本機副本）。下次再滿可以搬：已翻完壓縮好的書章。
- 12/24 20:58 使用者要影片頁也有成人節目：web_youtube.py CHANNELS 加 group "night" 的 yt-perel（UC4eN7PS9mi8__4EYxy6VpFw）、yt-sexplanations（UCkxMlA7rt-mnIc1AjbyAsPw）、yt-fraser（UCxUrfX3mFzjTmu2WtdSOeYw），名稱加（18+），app.js vSources 把 night 排最後。只收性學家、治療師的官方頻道，不收色情內容。年齡限制的影片不能嵌入：伺服器端查不了（YouTube 會擋機器人），改在 App 收到 YouTube 的 onError 時顯示「到 YouTube 看」並記在 ep-ytbad，清單不再顯示。Sex with Dr. Jess（UCJxRSLUEy_zK0YWaH1iiiUQ，2023 年後沒更新）使用者說沒更新也能加，12/24 21:06 加入；SKIP_VIDEOS 可放不顯示的影片（目前沒有）；12/24 21:09 使用者：只談女兒交往、沒講到性的影片不用拿掉，要看內容判斷，不能只看標題。

以後找書、成人書、深夜節目都不收以同性戀為主題或有明顯同性情節的作品；查不清楚的先不收。因此沒收：Swann's Way（Marcel Proust）。已上架、有相關內容的（會飲篇、格雷的畫像、草葉集、莎士比亞十四行詩；12/24 03:36 加上戀愛中的女人）使用者說「先留著」「留」，不下架。

## 排除的書（涉及未成年，不收）

**12/24 21:38 使用者：「以後有不確定的都給我判斷，不要再自己排除了」** → 只有查過原文、確定寫明未成年而且有性情節的才排除（附原文的年紀當依據）；只憑記憶、查不到原文、年齡沒寫、只在背景提到的，列出書名和原因請使用者決定。使用者決定放進來或留著的書不可以自己刪除。

Fanny Hill（John Cleland）、The Romance of Lust（作者不詳）、Laura Middleton（作者不詳）、The Convent School（作者不詳）、Josefine Mutzenbacher（作者不詳）、Poems of Catullus（Catullus）。（這 5 本都是未成年性行為的詳細露骨描寫；Poems of Catullus 是因為男同志題材）
- 12/25 08:20 第 16 輪：The Life and Amours of the Beautiful, Gay and Dashing Kate Percival（古騰堡 29827，作者署名 Kate Percival，1850 年代美國情色回憶錄）不收：主角自述「17 歲以前沒有性慾」，第一段露骨性描寫就是她 17 歲在寄宿學校和老師，之後還偷看修院院長和寄宿女學生（年齡沒寫），屬於跟 Fanny Hill 同類、以露骨描寫未成年性行為開場的情色小說。

- 12/24 21:11 使用者要求重新審查（判斷要看內容：真的有未成年的性內容才排除，只提到孩子、交往或年齡沒寫但沒有性內容的不排除）。審查後放回 14 本：Resurrection、The Old Curiosity Shop、Mary Barton、The Mystery of Edwin Drood、The Vicar of Wakefield、Roxana、Bel-Ami、Green Mansions、Quo Vadis、Pan Tadeusz（Noyes 譯本）、Poor Folk、The Possessed（Garnett 譯本沒有「在吉洪那裡」那一章）、Tales and Traditions of the Eskimo、Kwakiutl Tales。其餘維持排除（重複的已合併）。
- 12/24 21:15 使用者：審查後沒把握的 6 本「放進去」：Motherhood and the Relationships of the Sexes、Amores、The Laws of Manu、Salammbô、Madame Chrysanthème、Jurgen 已放回（排除名單剩 41 本）。Podcast 也審查過：之前拿掉的節目都是技術原因（沒有 RSS、403、轉址太多、根本沒有 podcast），沒有因內容排除的；12/24 一度因同志主題沒收的 Smart Sex, Smart Love（Joe Kort）補加為 night-kort。
- 12/24 21:31 再精確審查（有原文的直接查年齡和情節）後，使用者對「無法判斷」的 15 本說「都加」：已加 The Idiot、Sentimental Education（上下冊）、Lazarillo、Moll Flanders、Adam Bede、Une Vie、Manon Lescaut、Venus and Adonis、Aphrodite、The Perfumed Garden（sacred-texts）、Three Contributions、The Sexual Question；Venus in Furs 本來就在書單。Psychopathia Sexualis 的英譯本副標是「特別針對同性性傾向」，後來使用者說「先加好了」已加（psychopathia）；The Sexual Life of Savages 古騰堡沒有，待找來源。排除名單剩 26 本。Rousseau Confessions 使用者決定留著。**12/24 21:35 使用者：「我看完不要再自己刪掉」→ 使用者決定放進來或留著的書，以後不可以自己刪除；有疑慮只能回報、請使用者決定。**
- 12/24 21:38 第三輪：剩下 25 本逐本查原文；17 本原文寫明未成年且有性情節（確定排除）、2 本因同志題材排除；原文查不到年齡的 6 本使用者說「都加」：Genji（19264 日本文學選，末松謙澄譯）、Dangerous Connections（45512）、Charlotte Temple（171）、Exemplary Novels（14420）、A Chambermaid's Diary（44303）、Ananga Ranga（sacred-texts sex/ar）。排除名單剩 19 本。
- 12/24 21:46 第四輪（使用者要確認「內容是講述未成年性交」，逐本 grep 古騰堡原文）：直接寫出性行為的 11 本：Fanny Hill（15 歲；插敘 13 歲）、Romance of Lust（12–15 歲及更小）、Laura Middleton（弟弟約 14–15）、Convent School（14 歲前、16 歲婚後）、Mutzenbacher（9–13）、Satyricon（Pannychis 約 7 歲；另有男同志）、Casanova（Tonine 15、Quinson 15–16 等）、Heptameron 第 30 篇（14–15、12–13）、The Monk（Antonia 約 15 被強暴）、Germinal（Catherine 15）、Maupassant 全集（〈小羅克〉12 歲被強暴殺害，只有這一篇）。有發生但只隱晦帶過：Don Juan（16）、Tess（16）、Cousin Betty（Atala 15 被包養）。沒有發生：Notre-Dame（16，只有未遂）、Pamela（15，只有未遂，婚後才有且沒寫）。只在背景一句：Thaïs（童年一句帶過）。後三類交給使用者決定，還沒改書單。
- 12/24 21:50 使用者對第四輪「請你決定」的 6 本說「都加」：Don Juan（21700）、Tess（110）、Cousin Betty（1749）、Notre-Dame de Paris（2610）、Pamela（6124）、Thaïs（2078）已加。排除名單剩 12 本（11 本未成年＋Catullus）。
- 12/24 21:52 加倍衝刺第 11 輪：加書 40 本（非古騰堡 10：Fordham 查理曼傳；psychclassics 榮格聯想法、Sanford 實驗心理學課程、Calkins 聯想、早期心理學實驗室論文選、馮特生理心理學原理、Chauncey Wright 達爾文主義論文；marxists 拉法格懶惰的權利、倍倍爾婦女與社會主義、考茨基階級鬥爭；成人 1 本 The Sheik）。Fordham 的維拉杜安、儒安維爾、圖爾的格列高利、阿歷克塞傳內文在 <table> 裡，Blocks 會略過抓不到，先不收。新排除 3 本（見「排除的書」）。請使用者決定：Brantôme《風流貴婦傳》上下（9 歲懷孕、14 歲小廝的軼事各一段）、Havelock Ellis《性心理學研究》第 4、6 冊（病例自述有童年性經驗）、Gautier《莫班小姐》（女扮男裝、女女情節，男主角以為自己愛上男人）、Louÿs《女人與玩偶》（集子裡有 11 歲女孩的段落，沒查清楚情節）、Bloch《我們時代的性生活》（性學，含兒童與同性戀章節）、Abelard《我的苦難史》（Fordham 導言寫 Héloïse 約 1100 年生，原文沒寫年齡）、Balzac《都蘭趣話》（有 16 歲少女的故事，沒查清楚）。books-turbo.yml 的日期門檻從 12/24 改到 1/5（原本過了 12/24 整個流程就不跑，衝刺期間抓書會停）。yasna 頁碼改 sbe31002～122；Salammbô 書名改 Salammbo 對得上古騰堡；愛之舞台只留 ar02～13。節目加 5 個：night-inbedscience、night-mtr、au-whv-tara、grammar-girl、nat-allusionist。詞條 v7-1 加 40（sore～sweet），共 1133。
- 12/24 22:32 使用者對第 11 輪「請你決定」的 7 本說「都加」：Brantôme 上下（67025、67026）、Ellis 第 4、6 冊（13613、13615）、莫班小姐上下（48893、48894）、女人與玩偶（51107）、Bloch（60968）、我的苦難史（古騰堡 14268，Bellows 譯；Fordham 那頁抓不到）、都蘭趣話（13260）。
- 12/24 22:33 使用者要再審第 11 輪排除的 3 本，重查原文：La Fontaine〈搖籃〉Coletta「Just fifteen summers」，當晚和 Pinucio 發生關係；Cent Nouvelles 第 80 篇新娘「about 15 or 16」，整篇講夫妻房事，第 86 篇新娘「aged fifteen」、新婚夜；Procopius 寫狄奧多拉「still too young」時被奴隸性侵。3 本都確定，維持排除。
- 12/24 22:36 使用者問「有詳細描述還是稍微帶過？」→ 三本都是比喻或一句帶過、沒有露骨描寫；使用者說「加進去」：拉封丹故事詩集（5300）、百篇新故事（18575）、祕史（古騰堡 12916；Fordham 那頁抓不到）已加。之後回報未成年排除時，要一併說明是詳細描寫還是稍微帶過。
- 12/24 22:39 使用者要求再審之前排除的 11 本：分成「詳細露骨」5 本（Fanny Hill、Romance of Lust、Laura Middleton、Convent School、Mutzenbacher，維持排除）和「帶過或含蓄」6 本；使用者對後 6 本說「都加」：Satyricon（5225，含男同志情節，使用者決定收）、Casanova（2981）、Heptameron 五冊（17701～17705）、The Monk（601）、Germinal（56528）、Maupassant 全集（3090）。排除名單剩 6 本。
- 12/24 22:44 使用者「我想要更加全面」→「可以」：衝刺每輪成人書提高到 4～6 本，輪流找十八世紀法國放蕩派小說、維多利亞時代成人之間的情色作品、阿拉伯與波斯情詩和愛經、日本江戶好色物英譯、二十世紀初被禁過的現代小說、情色出版史／審查史、性學史。排除只限「以露骨描寫未成年性行為為主要內容」的書（目前 5 本，Claude 的底線，使用者要也不收）；其他有未成年情節的都列出年齡和描寫程度請使用者決定。
- **12/24 23:05 使用者：金瓶梅等成人中文書「含蓄筆法就好，西遊記完再來」** → 取代原本「露骨段落保留原文、加註『此段保留原文』」：自譯時一般段落完整翻，露骨段落用含蓄的文學筆法翻，但「更加偏向精準翻譯」（使用者 23:05 補充）：原文的比喻、詩詞、意象照實翻，動作照原文交代，不刪減也不額外加料，用文學語氣、不用粗俗字眼；只有最直白的生理描寫才稍作含蓄處理；遇到原文寫明未成年的段落先查年齡、列給使用者決定。金瓶梅、肉蒲團等西遊記自譯完再開始，不參考 Egerton《The Golden Lotus》等有版權疑慮的英譯。
- 12/24 23:10 使用者看過試譯（第四回「交頸鴛鴦戲水……櫻桃口微微氣喘」）後說「照精準版的」：比喻照譯（鴛鴦交頸→mandarin ducks with necks entwined、兩彎新月→two crescent moons showed above his shoulders、一朵烏雲→a dark cloud of hair），不改成白話直說；連比喻都不用、直接寫器官的少數句子才用文學性說法帶過。範例：Her silk stockings raised high, two crescent moons showed above his shoulders; her golden hairpin slipped askew, and a dark cloud of hair heaped beside the pillow.
- 12/24 23:13 使用者「保留中國意象」：鴛鴦、鸞鳳、連理枝、雲雨等照中國原本的意象譯（mandarin ducks、phoenixes、two branches grown into one、clouds and rain），不換成英文的 turtledoves、ivy and oak 之類；句子用英詩的節奏和典雅用字，讓意象自己說話（例：Necks entwined like mandarin ducks at play upon the water; side by side like paired phoenixes among the flowers.）。太難懂的典故第一次出現時加一個很短的註解。西遊記等其他中文書自譯也照這個原則。
- 12/24 23:22 使用者：已翻完的三本「之後做」→ 從 12/25 起每輪衝刺另外整理 2 個檔（順序：白蛇傳 white-snake 1～6 → 道德經新譯 tao-te-ching-new 1～9 → 西遊記 journey-west 1～24）：偏西方的字眼改回中國意象（例：第 16、17 回「老死鬼」old devil → old dead ghost）、難懂典故第一次出現加短註、句子更典雅；改完交給沒看過的子代理審稿，通過才上架。進度記在這裡：12/25 白蛇傳 1、2 整理完（改 43 行＋審稿修 6 處）；12/25 03:30 白蛇傳 3、4 整理完（改 50 行＋審稿修 9 處，補回「顛鸞倒鳳」「百媚千嬌」、「登東」改 eastern privy）；12/25 06:xx 白蛇傳 5、6 整理完（改 136 行＋審稿修 6 處，業畜 beast of evil karma、青魚 black carp、閻王 King Yama）——白蛇傳整理完畢；12/25 08:xx 道德經新譯 1、2 整理完（改 83 行＋審稿修 12 處；無為 non-action、萬物 the ten thousand things、百姓 the hundred families、仁 benevolence、樸 the uncarved block、玄 mysterious）。審稿發現 3～9 檔用語不一致（無為 not forcing／does not act、萬物 all things、百姓 the people、爭 compete、天下 the world、自然 natural、仁 kindness），整理 3～9 時統一成 1、2 檔的譯法（天下沿用 the world、爭用 contend）；下一個：tao-te-ching-new/3.txt、4.txt。12/25 08:30 道德經新譯 3、4 整理完（改 95 行＋審稿修 10 處）；下一個：tao-te-ching-new/5.txt、6.txt。12/25 10:40 道德經新譯 5、6 整理完（改 53 行＋審稿修 4 處）；下一個：tao-te-ching-new/7.txt、8.txt。12/25 13:xx 道德經新譯 7、8 整理完（審稿修 10 處：悶悶／察察 dull and slow／sharp and searching、妖 the uncanny、順 accord、成器長 head of vessels；第二檔第十章「專氣」breath 改 qi）。9 檔待修：第 73、81 章「爭」改 contend、第 76 章萬物改 the ten thousand things、白話「天之道」不要寫成「自然的法則」；下一個：tao-te-ching-new/9.txt、journey-west/1.txt。12/25 15:xx 道德經新譯 9 整理完（改 55 行＋審稿修 4 處；天之道白話改「天的道」，1、6 檔也一起改）——道德經新譯整理完畢；西遊記 journey-west/1.txt 整理（改 338 行：會／元 hui／yuan、double-hour、kalpa、Daoist、黃精 yellow-essence root、蜃 shen-dragon、斗府 the Dipper Palace）＋審稿修 14 處（黛 brow-paint、霄漢 River of Heaven、獼 macaque；三三行依第 43、99 回解決）；下一個：journey-west/2.txt、3.txt。12/25 17:xx 第 2、3 回整理完（改 289、246 行＋審稿修 8、9 處：Taoist→Daoist、公案 gong'an、斗 dou measure、斤 catties、森羅殿 Hall of Darkness、旄 banner-spears、抬鼓弄解決）；下一個：journey-west/4.txt、5.txt。
- 12/24 23:54 加倍衝刺第 12 輪：加書 40 本（非古騰堡 12：sacred-texts 東方聖典 吠檀多經商羯羅注二、阿闥婆吠陀、雅利安聖法上下、百道梵書一、家庭經一、大乘佛經選、佛本行讚、律藏一〔頁碼範圍抓寬〕；marxists 德國農民戰爭、考茨基倫理學與唯物史觀、拉法格財產的演化；成人 5 本〔格拉蒙伯爵回憶錄、科菲蘭國王的風流史、寂寞之井、歡樂之子、死之勝利〕）；ccel 頁面現在多半是 JS 產生、抓不到內文，先不用。請使用者決定：Diderot《泄密的珠寶》（15～16 歲修女的「珠寶」說她偷看軍官；諷刺說要給 13 歲的配口套，都是一兩句）、Flaming Youth（女主角說「第一次被親不到 15 歲」，其他年齡沒查清楚）、An American Tragedy（主角 16～17 歲跟朋友去妓院，帶過）、Elmer Gantry（親吻房東 14 歲女兒，一句）、Là-bas（吉爾・德・雷的兒童謀殺史料、15 歲被神父侵犯，背景）、Against the Grain（16 歲少年被帶去妓院一段，另有男同志暗示）、Harriette Wilson 回憶錄（開頭一句「15 歲成為伯爵的情婦」）。12/25 00:00 起：books-turbo.yml 拿掉 false && 恢復翻譯；update.yml 12/25 起自動 M=15。節目加 4 個（night-rabbithole、night-pasciucco、au-squiz、au-sundayextra）。詞條 v7-1 加 40（table～ticket，跳過 the、they），共 1173。
- 12/25 01:56 加倍衝刺第 13 輪：加書 40 本（非古騰堡 15：sacred-texts 東方聖典 毗濕奴法典、薄伽梵歌三篇、家庭經二、次要法典、吠陀讚歌一、百道梵書二三、律藏二三、巴列維文獻二～五、道家經典上下；成人 3 本：擇妻的藝術、性與社會、史雲朋詩與歌謠——這輪方向是性學史和情色詩）。請使用者決定：India's Love Lyrics（Laurence Hope：一首寫 10 歲童婚被綁在床邊、一首寫 13～14 歲少女睡著有危險，都是一兩節詩帶過）、Ellis《性心理學研究》第 1、3、5 冊（病例自述有童年性經驗）、Rabelais《巨人傳》（嬰兒期的巨人被保母逗弄下體的諧謔段落）。Mantegazza《愛之書》（57423）英譯者不明，版權不確定，不收。節目 5 個：night-finlayson、night-rise、kayla-vocab、nat-bbchistory、nat-100objects。詞條 v7-1 加 44（tidy～useful），共 1232。
- 12/25 06:30 加倍衝刺第 14 輪：加書 40 本（非古騰堡 10：marxists 巴黎公社史〔Lissagaray，Eleanor Marx 譯〕、法蘭西內戰、拉法格社會與哲學研究；psychclassics 勒芙蕾絲分析機註解、拉胥里、詹姆斯幻肢、霍爾青春期女孩、朗格情緒機制、早期心理學論文選 1884–1916；sacred-texts Westropp 生殖崇拜；成人 6 本：沙寧、包法利夫人猥褻案、娼妓史、原始民族性崇拜、尤爾根與法律、生殖崇拜——這輪方向是禁書與審查史、阿拉伯波斯〔哈吉巴巴、瓦岱克、柏頓朝聖記、魯米、開儼、麥阿里〕）。修東方聖典 17 本網址：sbe02/12/13/14/26/41/49 改兩位數頁碼、sbe42 改 avNNN、sbe24/39/40 改 sacred-texts.com 三位數、sbe08/19/32/33/37/47 兩種位數都列。請使用者決定：Dreiser《天才》（Suzanne 18～19 歲、男主角 17 歲和同學親吻，帶過）、Laurence Hope《Last Poems》（一首寫童婚少婦回憶，帶過）、Vidyapati《羅陀與黑天情歌》（描寫羅陀少女成長，未查清楚）。Plato《斐德羅篇》主題是男子愛少年，照規則不收。節目 5 個：night-betito、night-kinsey、au-fearandgreed、au-britishstole、nat-sciencevs。詞條 v7-1 加 40（usually～will，跳過 we），共 1272。_wsresume 的「整篇文章」檢查假設最新一則是整篇（data/news.json 最新 12/23、短篇 12/24 排前面），是測試假設不是錯誤。
- 12/25 08:30 加倍衝刺第 15 輪：加書 40 本（非古騰堡 10：marxists 康諾利愛爾蘭勞工史、社會主義淺說、普列漢諾夫無政府主義與社會主義〔Eleanor Marx 譯〕、考茨基取得政權之路、社會革命、莫里斯有用的工作、藝術的希望與憂慮、變革的徵兆、Eleanor Marx 婦女問題；sacred-texts 陽性十字架與古代性崇拜；成人 5 本：陽性十字架、Kisch 女性的性生活、Jennings 生殖崇拜史、Talmey 愛：性吸引的科學、Wheeler 聖經與生殖崇拜——方向：性學史＋宗教性崇拜史；其他：契訶夫四冊、愛倫坡全集三～五與詩全集、俄國小說〔盲音樂家、紅笑、懸崖、蒲寧、塞瓦斯托波爾〕、柏格森、黑格爾、尼采反基督〔Mencken 譯〕、赫胥黎、丁達爾、Ball 天空的故事）。東方聖典：www.sacred-texts.com 在 GitHub 上回 403，全部改用 archive.sacred-texts.com；上輪 17 本裡阿闥婆吠陀、百道梵書二三、巴列維三已抓到。請使用者決定：Uchard《French and Oriental Love in a Harem》（姑姑 15 歲時嫁給叔叔、少女 12 歲被送去寄養後賣作妾，帶過）、De Becker《The Nightless City》（吉原史，有禿〔kamuro，女童侍從〕和女童被賣的史料，背景）、Wyndham《The Magnificent Montez》（蘿拉・蒙特茲 16 歲私奔結婚，帶過）。Weininger《Sex & Character》有一章談同性戀，不確定，列給使用者。不收 Ludovici 譯的尼采（譯者 1971 年過世）、Wyllie 譯的卡夫卡（譯者在世）。節目 4 個：night-showup、night-intimatejud、luke-phrasal、nat-apa。詞條 v7-1 加 40（win～zoo，第 1 級最後一段，跳過 you；補 piano、pick、both、nobody、nothing、any、anything、must、now、off、over、into、may、out），共 1312；第 1 級剩下多半是斜線寫法（actor/actress 等），下一輪先查有沒有用別的寫法收過，再接第 2 級。
- 12/25 00:10 另一個工作階段加了密碼鎖（還沒上鎖）：之後建手機版一律用 `sh desktop/tools/publish.sh /home/claude/ep-web`（會加密、清掉舊檔），不要再用 build_web.py＋手動複製；測試用 `--plain` 建到倉庫外。 **12/25 00:25 已上鎖**：測試先 `python3 tools/build_web.py /home/claude/ep-web --plain`（ep-web 有 data 連結，測試都用這個），上傳用 `sh desktop/tools/publish.sh /home/claude/ep-pub`（不要再 publish 到 ep-web，會把測試資料夾變成加密版，測試全部失敗）。
- **手機版打開速度**（`tools/web_sw.js`）：App 檔案直接用手機裡的那一版，新版在背景裝（逐檔比 sha1，只下載有變的；對不上就不換），裝好時使用者還沒碰畫面才自動重新整理，否則下次打開生效。節目／影片清單（`LIST`）先給手機裡的，再去拿新的，有變才通知 `ep-data` 事件重畫。畫清單前不可以 `await EP_OFFLINE.list()`（iPhone 要數好幾秒）。測試 `_faststart.mjs`。
- **匯入書籍的分章**：`bookfile.js` 的 `falseHeads`／`regroup` 判斷單獨的數字是不是章名；規則改了要把 `mybooks.js` 的 `SPLIT` 加 1，手機裡已匯入的書才會重新整理一次。測試 `_mybooks2.mjs`。
- **匯入書籍的翻譯速度**：手機鎖屏或切走時網頁會被暫停，翻譯一定會停；`focusBook()` 用 wakeLock 讓螢幕亮著。瓶頸是免費 Google 翻譯的連線次數，所以一批 3500 字元、行數對不上就對半分；不要改成同時開很多連線，會被擋更久。
- **手機版換新版（曾經讓使用者黑屏）**：`web_sw.js` 裝好後等 App 關掉才換；`activate` 裡不可做慢的事（刪快取），舊檔等新版回報 `ep-ready` 才刪；`web_swreg.js` 發現程式沒載入會清 App 暫存重開。改這幾個檔一定要跑 `_upgrade.mjs <舊版> <新版>` 和 `_faststart.mjs`。
- **手機版版本號**：`build_web.py` 自動算（3.9.第幾版，記在根目錄 `bridge.js`，內容有變才加 1），不用手動改。自動換版在 `renderer/webupdate.js`；新增會被打斷的功能時，記得加進 `app.js` 的 `safe()`。測試 `_autoupdate.mjs`。
- **備份裡的書**：備份檔放在 `books`；雲端每本存成 `books/<id>.json`（內容有變才傳），每天的備份只記 `bookIds`，不要把書塞進每天那份（留 60 份會爆掉）。測試 `_bkbooks.mjs`。
- **打開速度**：`sw-shell.js`（build_web.py 自動產生）裝著 App 所有程式文字，`sw.js` 用 importScripts 讀進來、不經過 Cache Storage（iPhone 離線檔很多時第一次讀要好幾秒＝黑屏）。不要在啟動時 `import` 大檔（PDF 用 `renderer/pdf.js` 的 `needPdf()`），首頁畫出來前不要多等資料。測試 `_boot.mjs [CPU 倍數] [暫存延遲毫秒]`。sw.js／bridge.js／sw-shell.js 衝突時重建即可。
- **排版檢查**：`EP_WEB=… node tests/_layout.mjs [寬度,…] [截圖資料夾]`，每頁和常用內頁 × 亮深色，找左右滑、重疊、太小、切字、字太淡。刪程式碼前後都用 ESLint 的 `no-undef` 檢查一次（曾誤刪同檔案裡還在用的函式）。
- **每一頁重開就有內容**：`tools/web_snap.js` 包住 `fetch`，清單（節目、影片、書單、單字例句）和最近看的 40 章／逐字稿存在 IndexedDB `ep-snap`，先給快照、背景抓新的，有變發 `ep-data`。新增一打開就要讀的資料檔時，要加進那裡的 LIST／APP。測試 `_tabs.mjs`（模擬手機暫存要 5 秒）。
- **清單不可以變舊**：`web_snap.js` 背景更新要帶 `x-ep-fresh`，`sw.js` 看到就只給網站上的（不可以用離線檔頂替）；`sw.js` 的 LIST 要跟 `web_snap.js` 一致，才會通知畫面換新。測試 `_bklist.mjs`。
- **密碼鎖**（2026-12-24 使用者要求：路人不能用、程式不要被抄走）：`tools/web_lock.txt` 是使用者自己在 `data/lock/`（設定密碼頁）產生的鎖，只含公鑰和「用密碼加密的私鑰」，沒有密碼誰也打不開，我們也不行。`lock.py` 上鎖、`web_lock.js` 密碼畫面、`web_sw.js` 的 unseal 解開。每台裝置只輸入一次，更新不用再輸入。換密碼或忘記密碼：使用者重新產生一段，換掉 web_lock.txt 再發布（紀錄不受影響）。測試 `node tests/_lock.mjs <暫存資料夾>`；其他測試都用 `--plain` 的版本。需要 `pip install cryptography`。
