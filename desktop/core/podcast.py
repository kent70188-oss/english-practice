"""英語學習 Podcast：讀公開的 RSS，列出每一集的標題、日期、長度和音檔網址（直接串流播放，不另外保存）"""
import re
import xml.etree.ElementTree as ET
from html import unescape

ITUNES = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"

# 預設的節目（都是官方公開的 RSS）。group：bbc／voa／au（澳洲生活、文化、新聞、澳洲英語）／whv（澳洲打工度假）／general（其他英語學習）
# url 可以是 RSS 網址，或「itunes:Apple Podcasts 編號」「itunes-search:搜尋字|節目名稱要包含的字」，第一次打開時用 Apple 公開的查詢服務找到 RSS
FEEDS = [
    {"id": "bbc-6min", "group": "bbc", "name": "BBC 6 Minute English", "level": "中級", "url": "https://podcasts.files.bbci.co.uk/p02pc9tn.rss"},
    {"id": "bbc-grammar", "group": "bbc", "name": "BBC 6 Minute Grammar", "level": "中級", "url": "https://podcasts.files.bbci.co.uk/p02pc9wq.rss"},
    {"id": "bbc-wespeak", "group": "bbc", "name": "BBC The English We Speak", "level": "中級", "url": "https://podcasts.files.bbci.co.uk/p02pc9zn.rss"},
    {"id": "bbc-stories", "group": "bbc", "name": "BBC Learning English Stories", "level": "中高級", "url": "itunes-search:Learning English Stories BBC|stories"},
    {"id": "bbc-news", "group": "bbc", "name": "BBC Learning English from the News", "level": "中高級", "url": "itunes-search:Learning English from the News BBC|news"},
    # VOA 官方 RSS（learningenglish.voanews.com/podcasts）
    {"id": "voa-podcast", "group": "voa", "name": "VOA Learning English Podcast（每日 30 分鐘）", "level": "初中級", "url": "https://learningenglish.voanews.com/podcast/?zoneId=1689"},
    {"id": "voa-asitis", "group": "voa", "name": "VOA As It Is（新聞）", "level": "中級", "url": "https://learningenglish.voanews.com/podcast/?zoneId=3521"},
    {"id": "voa-grammar", "group": "voa", "name": "VOA Everyday Grammar", "level": "初中級", "url": "https://learningenglish.voanews.com/podcast/?zoneId=4456"},
    {"id": "voa-words", "group": "voa", "name": "VOA Words and Their Stories（俚語、片語）", "level": "初中級", "url": "https://learningenglish.voanews.com/podcast/?zoneId=987"},
    {"id": "voa-stories", "group": "voa", "name": "VOA American Stories（美國文學故事）", "level": "中級", "url": "https://learningenglish.voanews.com/podcast/?zoneId=1581"},
    {"id": "voa-teacher", "group": "voa", "name": "VOA Ask a Teacher", "level": "初中級", "url": "https://learningenglish.voanews.com/podcast/?zoneId=5535"},
    {"id": "voa-science", "group": "voa", "name": "VOA Science & Technology", "level": "中級", "url": "https://learningenglish.voanews.com/podcast/?zoneId=1579"},
    {"id": "voa-movies", "group": "voa", "name": "VOA English @ the Movies（電影台詞教學，影片）", "level": "初中級", "url": "https://learningenglish.voanews.com/podcast/video.aspx?zoneId=4691"},
    {"id": "voa-grammar-tv", "group": "voa", "name": "VOA Everyday Grammar Video（文法短片，影片）", "level": "初中級", "url": "https://learningenglish.voanews.com/podcast/video.aspx?zoneId=4716"},
    {"id": "voa-pron", "group": "voa", "name": "VOA How to Pronounce（發音教學，影片）", "level": "初中級", "url": "https://learningenglish.voanews.com/podcast/video.aspx?zoneId=6042"},
    {"id": "voa-minute", "group": "voa", "name": "VOA English in a Minute（影片）", "level": "初級", "url": "https://learningenglish.voanews.com/podcast/video.aspx?zoneId=3619"},
    {"id": "au-sbs", "group": "au", "name": "SBS Learn English（澳洲公共廣播）", "level": "初中級", "url": "itunes:1598253687|SBS Learn English|learn english"},
    {"id": "au-sbs-repeat", "group": "au", "name": "SBS English on Repeat（跟讀）", "level": "初級", "url": "itunes:1818527169|SBS English on Repeat|repeat"},
    {"id": "au-sbs-news", "group": "au", "name": "SBS News in Easy English", "level": "初中級", "url": "itunes-search:SBS News in Easy English|easy english"},
    {"id": "au-life", "group": "au", "name": "ABC Life Matters（澳洲生活：工作、金錢、人際，單篇約 15 分鐘）", "level": "中高級", "url": "itunes:319622948|Life Matters|life matters"},
    {"id": "au-word-ear", "group": "au", "name": "ABC A Word in Your Ear（英文用字的有趣小知識，澳洲教授主講）", "level": "中高級", "url": "itunes:336052520|A Word in Your Ear|word in your ear"},
    {"id": "au-biglap", "group": "au", "name": "Big Lap Chats（開車環澳旅行的經驗分享）", "level": "中級", "url": "itunes:1790592907|Big Lap Chats|big lap"},
    {"id": "au-chinwag", "group": "au", "name": "Chinwag Tuesdays（澳洲口音、新移民的生活聊天）", "level": "中高級", "url": "itunes:1729337047|Chinwag Tuesdays|chinwag"},
    {"id": "au-comprehensible", "group": "au", "name": "Comprehensible Australian Podcast（給英文學習者的澳洲英文）", "level": "初中級", "url": "itunes:1709771336|Comprehensible Australian|comprehensible"},
    {"id": "au-daily-eng", "group": "au", "name": "Daily English（澳洲主持人、每天 5 分鐘簡單英文介紹節日）", "level": "初級", "url": "itunes:1788140180|Daily English|daily english"},
    {"id": "au-conversations", "group": "au", "name": "ABC Conversations（澳洲人物長訪談，約 50 分鐘）", "level": "高級", "url": "itunes:94688506|Conversations|conversations"},
    {"id": "au-with-aussie", "group": "au", "name": "English With An Aussie（澳洲英文老師慢速介紹澳洲生活）", "level": "中級", "url": "https://feeds.buzzsprout.com/2359657.rss"},
    {"id": "au-rear-vision", "group": "au", "name": "ABC Rear Vision（用歷史看懂新聞，約 30 分鐘）", "level": "高級", "url": "itunes:135114451|Rear Vision|rear vision"},
    {"id": "au-background", "group": "au", "name": "ABC Background Briefing（澳洲調查報導）", "level": "高級", "url": "itunes:73330306|Background Briefing|background briefing"},
    {"id": "au-health", "group": "au", "name": "ABC Health Report（澳洲健康醫療新聞，約 30 分鐘）", "level": "中高級", "url": "itunes:74842478|Health Report|health report"},
    {"id": "au-aussie", "group": "au", "name": "Aussie English（Pete Smissen）", "level": "中高級", "url": "https://feeds.buzzsprout.com/2011718.rss"},
    {"id": "au-slow", "group": "au", "name": "Slow English（慢速介紹澳洲生活，有文字稿）", "level": "初中級", "url": "itunes:636405679|Slow English|slow english"},
    {"id": "au-ate", "group": "au", "name": "Australians Teach English", "level": "中高級", "url": "itunes:1522953548|Australians Teach English|australians teach"},
    # 打工度假、移居澳洲的真實經驗（英國腔、澳洲腔的一般對話，比較快）
    {"id": "au-explained", "group": "au", "name": "SBS Australia Explained（澳洲生活大小事：醫療、租屋、工作、簽證、法律）", "level": "中級", "url": "https://feeds.sbs.com.au/settlement-guide"},
    {"id": "au-sbs-examines", "group": "au", "name": "SBS Examines（澳洲社會議題、破解假消息）", "level": "中高級", "url": "https://feeds.sbs.com.au/sbs-examines"},
    {"id": "au-abc-daily", "group": "au", "name": "ABC News Daily（澳洲每日新聞）", "level": "中高級", "url": "itunes-search:ABC News Daily|abc news daily"},
    {"id": "au-daily-aus", "group": "au", "name": "The Daily Aus（年輕人看的澳洲新聞）", "level": "中高級", "url": "itunes-search:The Daily Aus|daily aus"},
    {"id": "au-history", "group": "au", "name": "ABC Rewind（澳洲歷史故事，原 The History Listen）", "level": "中高級", "url": "itunes:1337405260"},
    {"id": "au-word-up", "group": "au", "name": "ABC Word Up（澳洲原住民語言與文化）", "level": "中級", "url": "itunes-search:Word Up ABC|word up"},
    {"id": "au-keen", "group": "au", "name": "Keen on Australia（新移民的澳洲生活、俚語）", "level": "中級", "url": "https://feeds.buzzsprout.com/2398667.rss"},
    {"id": "au-7am", "group": "au", "name": "7am（Schwartz Media 澳洲每日新聞，約 15 分鐘）", "level": "中高級", "url": "itunes:1461999702"},
    {"id": "au-ladies", "group": "au", "name": "ABC Ladies, We Need To Talk（澳洲女性的身體、性與感情，約 30 分鐘）", "level": "中高級", "url": "itunes-search:Ladies We Need To Talk ABC|ladies, we need to talk"},
    {"id": "au-science", "group": "au", "name": "The Science Show（ABC 澳洲廣播公司的科學節目）", "level": "中高級", "url": "itunes:319623375"},
    {"id": "au-download", "group": "au", "name": "Download This Show（ABC 談科技、社群媒體與網路文化）", "level": "中高級", "url": "itunes:499804600"},
    {"id": "au-allinmind", "group": "au", "name": "All in the Mind（ABC：心理學、大腦和行為）", "level": "中高級", "url": "itunes-search:All In The Mind ABC|All In The Mind"},
    {"id": "au-bigideas", "group": "au", "name": "ABC Big Ideas（澳洲講座、論壇：社會、科學、思想）", "level": "母語", "url": "itunes-search:Big Ideas ABC|Big Ideas"},
    {"id": "au-themoney", "group": "au", "name": "The Economy, Stupid（ABC：原名 The Money，每週談澳洲人的錢、物價和經濟）", "level": "母語", "url": "itunes:1079687720"},
    {"id": "au-latenightlive", "group": "au", "name": "Late Night Live（ABC RN：國際時事、歷史和思想訪談）", "level": "母語", "url": "itunes-search:Late Night Live ABC|Late Night Live"},
    {"id": "au-philosophers", "group": "au", "name": "The Philosopher's Zone（ABC RN：用日常問題談哲學，約 30 分鐘）", "level": "母語", "url": "itunes-search:The Philosopher's Zone ABC|Philosopher"},
    {"id": "au-lawreport", "group": "au", "name": "The Law Report（ABC RN：澳洲法律新聞和你的權利，約 30 分鐘）", "level": "母語", "url": "itunes-search:The Law Report ABC Radio National|Law Report"},
    {"id": "au-blueprint", "group": "au", "name": "Blueprint for Living（ABC RN：住家、設計、飲食和城市生活，約 50 分鐘）", "level": "母語", "url": "itunes-search:Blueprint for Living ABC|Blueprint for Living"},
    {"id": "au-minefield", "group": "au", "name": "The Minefield（ABC RN：兩位主持人討論時事背後的道德難題，約 50 分鐘）", "level": "母語", "url": "itunes-search:The Minefield ABC Radio National|Minefield"},
    {"id": "au-squiz", "group": "au", "name": "Squiz Today（Squiz Media：澳洲每日新聞重點，約 10 分鐘）", "level": "中級", "url": "itunes:1385995581"},
    {"id": "au-sundayextra", "group": "au", "name": "Sunday Extra（ABC RN：週日長篇訪談、講座和時事分析）", "level": "母語", "url": "itunes:499806486"},
    {"id": "au-fearandgreed", "group": "au", "name": "Fear & Greed（澳洲每日商業新聞，約 20 分鐘，講股市、利率、公司和經濟）", "level": "高級", "url": "itunes:1513859159"},
    {"id": "au-britishstole", "group": "au", "name": "Stuff The British Stole（ABC 與 CBC 合製：一件件大英帝國帶走的文物和背後的故事）", "level": "高級", "url": "itunes:1540218461"},
    {"id": "au-rnbreakfast", "group": "au", "name": "ABC RN Breakfast（澳洲廣播電台早晨時事訪談：政治、經濟、社會議題）", "level": "高級", "url": "https://www.abc.net.au/feeds/2890360/podcast.xml"},
    {"id": "au-pastoralpoddy", "group": "au", "name": "Pastoral Poddy（新州西部牧場與農業：牛羊、乾旱、牧場生活，聽懂鄉下口音）", "level": "高級", "url": "https://anchor.fm/s/52488e2c/podcast/rss"},
    {"id": "au-rnhour", "group": "au", "name": "The Radio National Hour（ABC RN 每週精選：科學、歷史、社會的深度報導）", "level": "高級", "url": "https://www.abc.net.au/feeds/104812522/podcast.xml"},
    {"id": "au-smallfarms", "group": "au", "name": "Big Shift For Small Farms（新州小農：小農場經營、土壤、牲畜，聽澳洲鄉下人怎麼說話）", "level": "高級", "url": "https://anchor.fm/s/115bf5e8/podcast/rss"},
    {"id": "au-topstories", "group": "au", "name": "ABC News Top Stories Explained（ABC 每天挑一則澳洲大新聞，十幾分鐘講清楚）", "level": "高級", "url": "https://www.abc.net.au/feeds/101858056/podcast.xml"},
    {"id": "au-am", "group": "au", "name": "ABC AM（ABC 電台早晨新聞節目：澳洲和國際時事、訪談）", "level": "高級", "url": "https://www.abc.net.au/feeds/8486620/podcast.xml"},
    {"id": "au-countryhour", "group": "au", "name": "ABC NSW Country Hour（新州鄉村與農業新聞：收成、牲畜、天氣，想去農場打工可以先聽）", "level": "高級", "url": "https://www.abc.net.au/feeds/9722320/podcast.xml"},
    {"id": "au-expanse", "group": "au", "name": "ABC Expanse（ABC 科學節目：太空、天文和宇宙的大問題）", "level": "高級", "url": "itunes:1635088231"},
    {"id": "au-noonesaw", "group": "au", "name": "No One Saw It Coming（ABC 敘事節目：澳洲真實發生的意外事件，一季一個故事）", "level": "高級", "url": "itunes:1805005780"},
    {"id": "au-whv-wip", "group": "whv", "name": "Work in Progress（SBS：新移民在澳洲找工作、轉職、熱門行業）", "level": "打工度假", "url": "itunes:1843754931|Work in Progress Australia Explained|work in progress"},
    {"id": "au-whv-duc", "group": "whv", "name": "The DUC Migrating to Australia（移居澳洲：簽證、工作、生活）", "level": "打工度假", "url": "itunes:1749450998|Down Under Centre Migrating to Australia|migrating to australia"},
    {"id": "au-whv-expat", "group": "whv", "name": "The Expat Reality（打工度假、88 天農場、二簽）", "level": "打工度假", "url": "itunes:1642473786|Expat Reality Podcast|expat reality"},
    {"id": "au-whv-living", "group": "whv", "name": "Living in Australia（打工度假、找工作）", "level": "打工度假", "url": "itunes-search:Living in Australia podcast|living in australia"},
    {"id": "au-whv-brit", "group": "whv", "name": "BRITstralian（背包客、移居經驗）", "level": "打工度假", "url": "https://feeds.buzzsprout.com/1649290.rss"},
    {"id": "au-whv-johnston", "group": "whv", "name": "That Johnston Life（移居澳洲訪談）", "level": "打工度假", "url": "https://feeds.buzzsprout.com/2075123.rss"},
    {"id": "au-whv-oz", "group": "whv", "name": "Journey to Oz（移民故事）", "level": "打工度假", "url": "https://feeds.buzzsprout.com/1845612.rss"},
    {"id": "au-whv-tara", "group": "whv", "name": "How to Move and Travel to New Zealand or Australia（美國人移居紐澳：簽證、打工度假、找工作）", "level": "中級", "url": "itunes:1601573930"},
    {"id": "bbc-work", "group": "bbc", "name": "BBC Learning English for Work（職場英文）", "level": "中級", "url": "itunes-search:Learning English For Work BBC|for work"},
    {"id": "bbc-vocab", "group": "bbc", "name": "BBC Learning English Vocabulary（單字片語短課）", "level": "初中級", "url": "itunes-search:Learning English Vocabulary BBC|vocabulary"},
    {"id": "bbc-conv", "group": "bbc", "name": "BBC Learning English Conversations（日常會話）", "level": "中級", "url": "itunes-search:Learning English Conversations BBC|conversations"},
    {"id": "bbc-easy", "group": "bbc", "name": "BBC Learning Easy English（短、簡單）", "level": "初級", "url": "itunes-search:Learning Easy English BBC|easy english"},
    {"id": "night-emily", "group": "night", "name": "Sex With Emily（性學家 Emily Morse 回答聽眾的性與感情問題）", "level": "18+", "url": "itunes-search:Sex With Emily|sex with emily"},
    {"id": "night-lehmiller", "group": "night", "name": "Sex and Psychology Podcast（金賽研究所學者 Justin Lehmiller，用研究談性）", "level": "18+", "url": "itunes-search:Sex and Psychology Podcast Justin Lehmiller|sex and psychology"},
    {"id": "night-savage", "group": "night", "name": "Savage Lovecast（Dan Savage 的老牌性與感情 call-in 節目）", "level": "18+", "url": "itunes-search:Savage Lovecast Dan Savage|savage lovecast"},
    {"id": "night-perel", "group": "night", "name": "Where Should We Begin?（伴侶治療師 Esther Perel 的真實諮商錄音）", "level": "18+", "url": "itunes-search:Where Should We Begin Esther Perel|where should we begin"},
    {"id": "night-laidbare", "group": "night", "name": "Laid Bare（英國主持人 Oloni 聊性與感情，英式口語）", "level": "18+", "url": "itunes-search:Laid Bare Oloni|laid bare"},
    {"id": "night-multiamory", "group": "night", "name": "Multiamory（現代關係：約會、溝通、開放式關係，聽眾問答）", "level": "母語", "url": "itunes-search:Multiamory Rethinking Modern Relationships|multiamory"},
    {"id": "night-bravelove", "group": "night", "name": "Brave Love Great Sex（性治療師 Laurie Watson 談伴侶的性與感情，原 Foreplay Radio）", "level": "母語", "url": "itunes-search:Brave Love Great Sex Couples Therapy Podcast|brave love"},
    {"id": "night-sexology", "group": "night", "name": "Sexology Podcast（性學家 Dr. Nazanin Moali 訪談性與親密關係的研究和治療）", "level": "母語", "url": "itunes-search:Sexology Podcast Nazanin Moali|sexology"},
    {"id": "night-pillowtalks", "group": "night", "name": "Pillow Talks（性治療師 Vanessa Marin 和先生 Xander 聊夫妻的性與感情）", "level": "母語", "url": "itunes-search:Pillow Talks Vanessa Xander Marin|pillow talks"},
    {"id": "night-heathershannon", "group": "night", "name": "Sex For Couples（性治療師 Heather Shannon，原 Ask A Sex Therapist，每週一更新）", "level": "母語", "url": "itunes-search:Sex For Couples Heather Shannon|sex for couples"},
    {"id": "night-nonmono", "group": "night", "name": "Normalizing Non-Monogamy（多重伴侶、開放式關係的真實經驗分享）", "level": "母語", "url": "itunes-search:Normalizing Non-Monogamy|non-monogamy"},
    {"id": "night-sexdoctors", "group": "night", "name": "The Sex Doctors（臨床心理師暨性治療師 Marianne Brandon、泌尿科醫師 Abe Morgentaler 談性健康與關係）", "level": "母語", "url": "itunes:1761813985"},
    {"id": "night-drjeff", "group": "night", "name": "Dr. Jeff Talks about Sex and Intimacy（以研究為根據談性、親密與伴侶關係）", "level": "母語", "url": "itunes:1792632450"},
    {"id": "night-drjess", "group": "night", "name": "Sex With Dr. Jess（多倫多性學家 Jess O'Reilly 談性、伴侶溝通與感情）", "level": "母語", "url": "https://feeds.blubrry.com/feeds/sex_with_dr_jess.xml"},
    {"id": "night-gottman", "group": "night", "name": "Small Things Often（高特曼研究所：伴侶心理學家給的親密關係短建議）", "level": "中高級", "url": "itunes-search:Small Things Often Gottman|Gottman"},
    {"id": "night-lovehappiness", "group": "night", "name": "Love, Happiness & Success（婚姻家庭治療師 Lisa Marie Bobby 談感情、親密關係與自我成長）", "level": "中高級", "url": "itunes-search:Love Happiness Success Lisa Marie Bobby|Bobby"},
    {"id": "night-modernlove", "group": "night", "name": "Modern Love（紐約時報：真實的愛情與感情故事）", "level": "母語", "url": "itunes-search:Modern Love The New York Times|Modern Love"},
    {"id": "night-drprescott", "group": "night", "name": "Let's Talk About Sex（心理師 Dr Laura Prescott：從心理學談性、親密與關係）", "level": "中高級", "url": "https://feeds.castos.com/mw0m9"},
    {"id": "night-reimagine", "group": "night", "name": "Reimagining Love（西北大學臨床心理師 Dr. Alexandra Solomon 談感情、性與親密關係）", "level": "母語", "url": "itunes-search:Reimagining Love Alexandra Solomon|Reimagining Love"},
    {"id": "night-relalive", "group": "night", "name": "Relationship Alive（伴侶關係專家訪談治療師、性學家，談溝通和激情）", "level": "母語", "url": "itunes-search:Relationship Alive Neil Sattin|Relationship Alive"},
    {"id": "night-dearprudence", "group": "night", "name": "Dear Prudence（Slate 的感情與性生活諮詢專欄，聽眾來電討論）", "level": "母語", "url": "itunes-search:Dear Prudence Slate|Dear Prudence"},
    {"id": "night-berman", "group": "night", "name": "The Language of Love（性治療師 Dr. Laura Berman 談性、愛和伴侶關係）", "level": "母語", "url": "itunes-search:Language of Love Laura Berman|Language of Love"},
    {"id": "night-katemoyle", "group": "night", "name": "The Sexual Wellness Sessions（英國性心理治療師 Kate Moyle 訪談性與親密關係）", "level": "母語", "url": "itunes-search:Sexual Wellness Sessions Kate Moyle|Sexual Wellness Sessions"},
    {"id": "night-erectioniq", "group": "night", "name": "Erectile Dysfunction Radio（Erection IQ：認證性治療師 Mark Goldberg 談男性性健康與勃起問題）", "level": "母語", "url": "itunes:1529816999"},
    {"id": "night-sexpsyche", "group": "night", "name": "Sex and the Psyche（兩位臨床性治療師夫妻談性、感情與心理）", "level": "母語", "url": "itunes:1647217147"},
    {"id": "night-sexelephants", "group": "night", "name": "Sex, Love & Elephants（心理師暨性治療師 Dr. Cheryl Fraser 談性和伴侶關係）", "level": "母語", "url": "itunes:1565891768"},
    {"id": "night-evolve", "group": "night", "name": "Evolve Your Intimacy（認證性治療師暨臨床性學家 Dr. Stephanie Sigler 談親密關係與心理健康）", "level": "母語", "url": "itunes-search:Evolve Your Intimacy Dr. Stephanie|Evolve Your Intimacy"},
    {"id": "night-untangling", "group": "night", "name": "Untangling Intimacy（兩位認證性治療師 Skye Henry Smith、Martha Kauppi 談性問題的諮商方法）", "level": "母語", "url": "itunes-search:Untangling Intimacy Build Your Therapy Toolkit|Untangling Intimacy"},
    {"id": "night-trouble", "group": "night", "name": "The Trouble with Sex（性與伴侶治療師 Dr. Tammy Nelson 回答性、愛與關係問題）", "level": "母語", "url": "itunes:1453446059"},
    {"id": "night-ziskind", "group": "night", "name": "All Things Love and Intimacy（婚姻家族治療師 Katie Ziskind 談伴侶親密與性）", "level": "母語", "url": "itunes-search:All Things Love and Intimacy Katie Ziskind|Love and Intimacy"},
    {"id": "night-kort", "group": "night", "name": "Smart Sex, Smart Love（性治療師 Dr. Joe Kort 談性、伴侶關係和各種性傾向）", "level": "母語", "url": "itunes-search:Smart Sex Smart Love Joe Kort|Smart Sex"},
    {"id": "night-inbedscience", "group": "night", "name": "In Bed with Science（瑞典性治療師 Leigh Norén 用研究談性、慾望和伴侶關係）", "level": "母語", "url": "itunes:1813871844"},
    {"id": "night-mtr", "group": "night", "name": "Marriage Therapy Radio（高特曼認證伴侶治療師 Zach Brittle 談婚姻、溝通和親密）", "level": "母語", "url": "itunes:1295458667"},
    {"id": "night-rabbithole", "group": "night", "name": "Up the Rabbit Hole with a Sex Therapist（澳洲 Insight Psychological 的性治療師談性、慾望和伴侶關係）", "level": "母語", "url": "itunes:1545282861"},
    {"id": "night-pasciucco", "group": "night", "name": "Sex Therapy and Intimacy（婚姻家族治療師暨性治療師 Dr. Amanda Pasciucco 回答性與親密問題）", "level": "母語", "url": "itunes:6844400658"},
    {"id": "night-orgasmic", "group": "night", "name": "That's Orgasmic（澳洲性學家 Emily Duncan 談性、高潮、關係與溝通）", "level": "母語", "url": "https://api.riverside.com/hosting/Y22rYfnI.rss"},
    {"id": "night-penisproject", "group": "night", "name": "The Penis Project（性學家 Melissa Hurst 談男性性健康、勃起與親密關係）", "level": "母語", "url": "https://feed.podbean.com/thepenisproject/feed.xml"},
    {"id": "night-reconciling", "group": "night", "name": "Reconciling Marriages with Coach Jack（心理學家 Jack Ito 談婚姻危機、外遇後修復和夫妻溝通）", "level": "母語", "url": "https://rss.buzzsprout.com/1977429.rss"},
    {"id": "night-sexedwithdb", "group": "night", "name": "Sex Ed with DB（公共衛生碩士、性教育者 Danielle Bezalel：用研究談成年人的性、身體和關係）", "level": "母語", "url": "https://rss.libsyn.com/shows/106322/destinations/573618.xml"},
    {"id": "night-fulfillment", "group": "night", "name": "Fulfillment Therapy（婚姻家族治療師 Kendra Nielson：夫妻關係、親密感和自我成長）", "level": "母語", "url": "https://feed.podbean.com/fulfillmenttherapy/feed.xml"},
    {"id": "night-loveyourpeople", "group": "night", "name": "Love Your People Well（婚姻家族治療師 Jessica Hayes：婚姻溝通、衝突和家庭關係）", "level": "母語", "url": "https://feed.podbean.com/loveyourpeoplewell/feed.xml"},
    {"id": "night-finlayson", "group": "night", "name": "Conversations with Dr. Jennifer（心理師暨性治療師 Jennifer Finlayson-Fife 談婚姻、慾望和自我成長）", "level": "母語", "url": "itunes:1479472319"},
    {"id": "night-rise", "group": "night", "name": "The RISE to Intimacy Podcast（性治療師暨伴侶治療師 Valerie McDonnell 談性與親密關係）", "level": "母語", "url": "itunes:1870979289"},
    {"id": "night-betito", "group": "night", "name": "Passion with Dr. Laurie Betito（加拿大臨床心理師暨性學家 Laurie Betito 回答聽眾的性與親密關係問題）", "level": "母語", "url": "itunes:1565004078"},
    {"id": "night-kinsey", "group": "night", "name": "Just Married: Stories from the Heartland（美國金賽研究所製作：夫妻談婚姻、親密與性，已停更）", "level": "母語", "url": "itunes:1453643279"},
    {"id": "night-showup", "group": "night", "name": "The Way You Show Up（關係心理學博士 Kimberly Beam Holmes 談婚姻、溝通、外遇修復與親密）", "level": "母語", "url": "itunes:1510016468"},
    {"id": "night-intimatejud", "group": "night", "name": "Intimate Judaism（性治療師 Talli Rosenbaum 和拉比對談宗教、婚姻與性）", "level": "母語", "url": "itunes:1416582200"},
    {"id": "night-renamalik", "group": "night", "name": "Rena Malik, MD Podcast（泌尿科醫師 Rena Malik 談性健康、勃起、更年期與親密關係的醫學知識）", "level": "母語", "url": "itunes:1709412238"},
    {"id": "night-marriedther", "group": "night", "name": "The Married Therapists（一對當伴侶治療師的夫妻談婚姻、溝通與性）", "level": "母語", "url": "itunes:1806241694"},
    {"id": "night-relsmart", "group": "night", "name": "The Relationship-Smart Podcast（澳洲伴侶諮商師 Nicole Mathieson 談感情、溝通和親密關係）", "level": "母語", "url": "itunes:1164382713"},
    {"id": "night-healingrel", "group": "night", "name": "Healing Relationships（心理治療師 Claire Ratcliffe 談依附、伴侶關係和自我療癒）", "level": "母語", "url": "itunes:1839908625"},
    {"id": "night-sexaddiction", "group": "night", "name": "Sex, Love & Addiction 2.0（治療師 Dr. Rob Weiss 談性成癮、外遇後的修復與親密關係）", "level": "母語", "url": "itunes-search:Sex Love and Addiction 2.0 Rob Weiss|Addiction"},
    {"id": "night-eroticphil", "group": "night", "name": "The Erotic Philosopher（澳洲性治療師 Cyndi Darnell 談現代關係裡的性與愉悅）", "level": "母語", "url": "itunes-search:The Erotic Philosopher Cyndi Darnell|Erotic Philosopher"},
    {"id": "nat-upfirst", "group": "native", "name": "NPR Up First（美國每日新聞重點，約 15 分鐘）", "level": "母語", "url": "itunes-search:Up First NPR|up first"},
    {"id": "nat-globalnews", "group": "native", "name": "BBC Global News Podcast（國際新聞，約 30 分鐘）", "level": "母語", "url": "itunes-search:Global News Podcast BBC World Service|global news podcast"},
    {"id": "nat-planetmoney", "group": "native", "name": "NPR Planet Money（用故事講經濟）", "level": "母語", "url": "itunes-search:Planet Money NPR|planet money"},
    {"id": "nat-hiddenbrain", "group": "native", "name": "Hidden Brain（心理學、人的行為）", "level": "母語", "url": "itunes-search:Hidden Brain Shankar Vedantam|hidden brain"},
    {"id": "nat-shortwave", "group": "native", "name": "NPR Short Wave（科學新知，約 12 分鐘）", "level": "母語", "url": "itunes-search:Short Wave NPR|short wave"},
    {"id": "nat-lifekit", "group": "native", "name": "NPR Life Kit（生活實用技巧：理財、健康、人際）", "level": "母語", "url": "itunes-search:Life Kit NPR|life kit"},
    {"id": "nat-indicator", "group": "native", "name": "The Indicator from Planet Money（10 分鐘看懂一個經濟新聞）", "level": "母語", "url": "itunes-search:The Indicator from Planet Money|indicator"},
    {"id": "nat-99pi", "group": "native", "name": "99% Invisible（設計、建築背後的故事）", "level": "母語", "url": "itunes-search:99% Invisible Roman Mars|99% invisible"},
    {"id": "nat-sysk", "group": "native", "name": "Stuff You Should Know（各種冷知識深入聊）", "level": "母語", "url": "itunes:278981407"},
    {"id": "nat-witness", "group": "native", "name": "BBC Witness History（親歷者講歷史事件，約 10 分鐘）", "level": "中高級", "url": "https://podcasts.files.bbci.co.uk/p004t1hd.rss"},
    {"id": "nat-restishistory", "group": "native", "name": "The Rest Is History（英國史學家 Tom Holland、Dominic Sandbrook 聊歷史）", "level": "母語", "url": "itunes:1537788786"},
    {"id": "nat-thedaily", "group": "native", "name": "The Daily（紐約時報每日新聞深度報導，約 25 分鐘）", "level": "母語", "url": "itunes:1200361736"},
    {"id": "nat-ologies", "group": "native", "name": "Ologies（Alie Ward 訪問各種「某某學」的科學家）", "level": "母語", "url": "https://feeds.simplecast.com/FO6kxYGj"},
    {"id": "nat-throughline", "group": "native", "name": "Throughline（NPR：從歷史看今天的新聞）", "level": "母語", "url": "itunes-search:Throughline NPR|Throughline"},
    {"id": "nat-radiolab", "group": "native", "name": "Radiolab（WNYC：科學、哲學和人性的故事）", "level": "母語", "url": "itunes-search:Radiolab WNYC|radiolab"},
    {"id": "nat-freakonomics", "group": "native", "name": "Freakonomics Radio（經濟學看日常生活）", "level": "母語", "url": "itunes-search:Freakonomics Radio|freakonomics radio"},
    {"id": "nat-monkeycage", "group": "native", "name": "BBC The Infinite Monkey Cage（物理學家和喜劇演員聊科學）", "level": "母語", "url": "https://podcasts.files.bbci.co.uk/b00snr0w.rss"},
    {"id": "nat-moreorless", "group": "native", "name": "BBC More or Less（拆解新聞裡的數字和統計）", "level": "母語", "url": "itunes:267300884"},
    {"id": "nat-intelligence", "group": "native", "name": "The Intelligence（經濟學人每日新聞，約 25 分鐘）", "level": "母語", "url": "itunes:1449631195"},
    {"id": "nat-revisionist", "group": "native", "name": "Revisionist History（Malcolm Gladwell 重新檢視被誤解的歷史事件）", "level": "母語", "url": "itunes:1119389968"},
    {"id": "nat-psychcentral", "group": "native", "name": "Inside Mental Health（Psych Central：心理健康話題，約 30 分鐘）", "level": "母語", "url": "https://feeds.megaphone.fm/RED2429845607"},
    {"id": "nat-inourtime", "group": "native", "name": "In Our Time（BBC Radio 4：三位學者聊一個歷史、科學或哲學主題）", "level": "母語", "url": "https://podcasts.files.bbci.co.uk/b006qykl.rss"},
    {"id": "nat-bbchistory", "group": "native", "name": "The History Podcast（BBC Radio 4：歷史專題，約 30 分鐘）", "level": "母語", "url": "itunes:1745306259"},
    {"id": "nat-100objects", "group": "native", "name": "A History of the World in 100 Objects（BBC Radio 4 與大英博物館：用 100 件文物講世界史，每集 15 分鐘）", "level": "中級", "url": "itunes:351096296"},
    {"id": "nat-documentary", "group": "native", "name": "The Documentary（BBC World Service：世界各地的紀實報導，約 25 分鐘）", "level": "母語", "url": "https://podcasts.files.bbci.co.uk/p02nq0lx.rss"},
    {"id": "nat-desertisland", "group": "native", "name": "Desert Island Discs（BBC Radio 4：名人選八首歌、聊人生故事）", "level": "母語", "url": "itunes-search:Desert Island Discs BBC|Desert Island Discs"},
    {"id": "nat-shorthistory", "group": "native", "name": "A Short History Of（Noiser：每集講一個歷史事件或人物，像有聲紀錄片）", "level": "母語", "url": "itunes:1579040306"},
    {"id": "nat-deadtome", "group": "native", "name": "You're Dead to Me（BBC：歷史學家配喜劇演員，輕鬆講一段歷史）", "level": "母語", "url": "itunes-search:You're Dead to Me BBC Greg Jenner|Dead to Me"},
    {"id": "nat-allusionist", "group": "native", "name": "The Allusionist（Helen Zaltzman：英文單字和語言背後的故事，約 25 分鐘）", "level": "母語", "url": "itunes:957430475"},
    {"id": "nat-sciencevs", "group": "native", "name": "Science Vs（用研究證據檢驗流行說法：減肥、睡眠、手機、疫苗等，節奏輕快）", "level": "高級", "url": "itunes:1051557000"},
    {"id": "nat-apa", "group": "native", "name": "Speaking of Psychology（美國心理學會 APA 訪問心理學家：睡眠、焦慮、人際、育兒）", "level": "高級", "url": "itunes:705934263"},
    {"id": "ted-daily", "group": "native", "name": "TED Talks Daily（TED 演講，每個平日一則）", "level": "中高級", "url": "itunes:160904630|TED Talks Daily|ted talks daily"},
    {"id": "curious", "group": "general", "name": "English Learning for Curious Minds（有趣的世界知識）", "level": "中高級", "url": "itunes:1489301603|English Learning for Curious Minds|curious minds"},
    {"id": "send7", "group": "general", "name": "Simple English News Daily（7 分鐘簡易英文新聞）", "level": "中級", "url": "itunes:1505603790"},
    {"id": "allears", "group": "general", "name": "All Ears English（美式日常會話）", "level": "中高級", "url": "itunes-search:All Ears English Podcast|all ears english"},
    {"id": "thinking", "group": "general", "name": "Thinking in English（時事、文化討論）", "level": "中高級", "url": "itunes:1535401964"},
    {"id": "harry", "group": "general", "name": "Speak Better English with Harry（英式片語）", "level": "中高級", "url": "itunes-search:Speak Better English with Harry|speak better english"},
    {"id": "eslpod", "group": "general", "name": "ESL Podcast", "level": "初中級", "url": "https://www.eslpod.com/feed.xml"},
    {"id": "english-actually", "group": "general", "name": "English, Actually（道地用法、片語，約 15 分鐘）", "level": "中級", "url": "https://feeds.transistor.fm/english-actually"},
    {"id": "eng-likenative", "group": "general", "name": "English Like A Native（英國老師 Anna Tyrie：道地說法、片語和英國文化）", "level": "中高級", "url": "https://anchor.fm/s/112158700/podcast/rss"},
    {"id": "eng-snacks", "group": "general", "name": "English Snacks with Amber（每集幾分鐘：一個道地說法或片語）", "level": "中級", "url": "https://media.rss.com/english-snacks-episode-01-the-realm-of-possibility/feed.xml"},
    {"id": "real-eng-conv", "group": "general", "name": "Real English Conversations（職場、新移民英語）", "level": "中級", "url": "itunes:977345837|Real English Conversations|real english"},
    {"id": "plain-english", "group": "general", "name": "Plain English（慢速時事＋一個片語，每週一、四）", "level": "初中級", "url": "itunes:1327149893|Plain English|plain english"},
    {"id": "speak-now", "group": "general", "name": "Speak English Now（小故事＋問答練口說，約 15 分鐘）", "level": "初中級", "url": "itunes:1216879060|Speak English Now|speak english now"},
    {"id": "culips", "group": "general", "name": "Culips Everyday English（日常對話、慢速版 Simplified Speech，每週更新）", "level": "中級", "url": "https://feeds.feedburner.com/EslCulips"},
    {"id": "levelup", "group": "general", "name": "Level Up English（英式英文、片語動詞，每週更新）", "level": "中級", "url": "itunes:1459642847|Level Up English|level up english"},
    {"id": "easy-fm", "group": "general", "name": "Easy English（兩位主持人的日常英文對話，約 20 分鐘）", "level": "初中級", "url": "itunes-search:Easy English Learn English with everyday conversations|everyday conversations"},
    {"id": "easy-oliver", "group": "general", "name": "Easy English Podcast（Oliver 慢慢說、說清楚）", "level": "初中級", "url": "itunes-search:Easy English Podcast Learn English Through Listening|through listening"},
    {"id": "amepod", "group": "general", "name": "American English Podcast（美式說法、發音與文化）", "level": "中級", "url": "itunes:1456966267|American English Podcast|american english"},
    {"id": "espresso", "group": "general", "name": "Espresso English Podcast（文法、片語、生活用語短課）", "level": "初中級", "url": "itunes:957223102|Espresso English|espresso english"},
    {"id": "tiffani", "group": "general", "name": "Speak English with Tiffani（中高級口說技巧，週三有對話練習）", "level": "中級", "url": "https://feeds.buzzsprout.com/136050.rss"},
    {"id": "eng-beyond", "group": "general", "name": "English and Beyond（中級、英式發音、附文字稿）", "level": "中級", "url": "itunes:1797739162|English and Beyond|beyond"},
    {"id": "eng-please", "group": "general", "name": "English, please（中級、語速適中的各類主題）", "level": "中級", "url": "itunes:1717271007|English, please|please"},
    {"id": "adept", "group": "general", "name": "Adept English（Learn English Through Listening，附文字稿）", "level": "中級", "url": "itunes:1134891957|Learn English Through Listening|listening"},
    {"id": "coffee-break", "group": "general", "name": "Coffee Break English（每集約 15 分鐘的英文課）", "level": "初中級", "url": "itunes:1500388439|Coffee Break English|coffee break"},
    {"id": "miss-honey", "group": "general", "name": "Miss Honey: Slow English Podcast（慢速日常對話）", "level": "初中級", "url": "https://anchor.fm/s/118e9a750/podcast/rss"},
    {"id": "easy-stories", "group": "general", "name": "Easy English Stories（Oliver 慢慢唸故事、解釋單字）", "level": "初中級", "url": "itunes:1796817461|Easy English Stories|stories"},
    {"id": "listening-time", "group": "general", "name": "Listening Time: English Practice（各種主題的聽力練習）", "level": "中級", "url": "itunes-search:Listening Time English Practice Sonoro|listening time"},
    {"id": "tofluency", "group": "general", "name": "To Fluency Podcast: English with Jack", "level": "中級", "url": "itunes:1561068311|To Fluency|fluency"},
    {"id": "luke", "group": "general", "name": "Luke's English Podcast", "level": "中高級", "url": "https://feeds.acast.com/public/shows/teacherluke"},
    {"id": "grammar-girl", "group": "general", "name": "Grammar Girl（Mignon Fogarty：英文文法、用字和字源小知識，約 15 分鐘）", "level": "中級", "url": "itunes:173429229"},
    {"id": "kayla-vocab", "group": "general", "name": "English Vocabulary Help（English With Kayla：每集教幾個實用單字和用法）", "level": "中級", "url": "itunes:1516187037"},
    {"id": "luke-phrasal", "group": "general", "name": "A Phrasal Verb a Day（Luke Thompson 每集講一個片語動詞，已停更）", "level": "中級", "url": "itunes:895725104"},
]
GROUPS = {"general": "英語 Podcast", "native": "母語人士節目", "night": "深夜節目（18+）", "au": "澳洲 Podcast", "whv": "澳洲打工度假", "bbc": "BBC", "voa": "VOA"}


def resolve_url(http, spec):
    """「itunes:編號」「itunes-search:字|必須包含」→ 真正的 RSS 網址"""
    import json
    from urllib.parse import quote
    if spec.startswith("itunes:"):
        pid, _, rest = spec[7:].partition("|")
        url = ""
        try:
            r = http("https://itunes.apple.com/lookup?entity=podcast&id=" + pid, timeout=20)
            items = json.loads(r.text).get("results", []) if r.ok else []
            url = next((x.get("feedUrl") for x in items if x.get("feedUrl")), "")
        except Exception:
            pass
        if not url and rest:  # 編號查不到 → 改用節目名稱搜尋
            return resolve_url(http, "itunes-search:" + rest)
    elif spec.startswith("itunes-search:"):
        term, _, must = spec[14:].partition("|")
        r = http("https://itunes.apple.com/search?media=podcast&limit=10&term=" + quote(term), timeout=20)
        items = json.loads(r.text).get("results", []) if r.ok else []
        must = must.lower()
        pick = [x for x in items if x.get("feedUrl") and (not must or must in (x.get("collectionName", "") + " " + x.get("artistName", "")).lower())]
        url = pick[0]["feedUrl"] if pick else ""
    else:
        return spec
    if not url:
        raise RuntimeError("在 Apple Podcasts 找不到這個節目的 RSS")
    return url


def _text(el, tag):
    x = el.find(tag)
    return (x.text or "").strip() if x is not None and x.text else ""


def strip(s):
    s = re.sub(r"<[^>]+>", " ", unescape(s or ""))
    return re.sub(r"\s+", " ", s).strip()


SKIP_LINK = re.compile(r"(?i)followus|newsletter|/podcasts?\b|facebook|instagram|twitter|x\.com|youtube|tiktok|apple\.com|spotify|patreon|\.(mp3|m4a|jpg|png)$")


def page_links(raw):
    """說明文字裡可能放逐字稿的網址（BBC 會寫「Find a full transcript … at: 網址」）"""
    txt = unescape(raw or "")
    urls = []
    for u in re.findall(r"https?://[^\s\"'<>)\]]+", txt):
        u = u.rstrip(".,;:!?")
        if u not in urls and not SKIP_LINK.search(u):
            urls.append(u)
    # 看起來像單集頁面的排前面（有 ep-、transcript 或很長的路徑）
    urls.sort(key=lambda u: (0 if re.search(r"(?i)/ep-\d|transcript|/\d{6}\b", u) else 1, -len(u)))
    return urls[:6]


def guess_pages(feed_url, date):
    """BBC 節目：用播出日期推出 Learning English 的單集網址（ep-YYMMDD），前後一週都試"""
    from email.utils import parsedate_to_datetime
    from datetime import timedelta
    slug = {"p02pc9tn": "6-minute-english", "p02pc9zn": "the-english-we-speak", "p02pc9wq": "6-minute-grammar"}
    key = next((k for k in slug if k in (feed_url or "")), None)
    if not key or not date:
        return []
    try:
        d = parsedate_to_datetime(date)
    except Exception:
        return []
    out = []
    for off in (0, -7, -1, -2, 7, -3):
        x = d + timedelta(days=off)
        base = f"https://www.bbc.co.uk/learningenglish/english/features/{slug[key]}"
        out.append(f"{base}_{x.year}/ep-{x:%y%m%d}")
        if key != "p02pc9tn":
            out.append(f"{base}/ep-{x:%y%m%d}")
    return out


def parse_rss(xml):
    root = ET.fromstring(xml.encode("utf-8") if isinstance(xml, str) else xml)
    ch = root.find("channel")
    if ch is None:
        raise ValueError("不是 Podcast 的 RSS")
    items = []
    for it in ch.findall("item"):
        enc = it.find("enclosure")
        url = enc.get("url") if enc is not None else ""
        if not url:
            continue
        items.append({
            "title": strip(_text(it, "title")),
            "date": _text(it, "pubDate"),
            "audio": url,
            "duration": _text(it, ITUNES + "duration"),
            "link": _text(it, "link"),
            "desc": strip(_text(it, "description") or _text(it, ITUNES + "summary"))[:300],
            "pages": page_links(_text(it, "description") + " " + _text(it, ITUNES + "summary") + " " + _text(it, "{http://purl.org/rss/1.0/modules/content/}encoded")),
        })
        if len(items) >= 60:
            break
    img = ch.find("image/url")
    return {"title": strip(_text(ch, "title")), "desc": strip(_text(ch, "description"))[:300],
            "image": (img.text or "").strip() if img is not None and img.text else "", "episodes": items}
