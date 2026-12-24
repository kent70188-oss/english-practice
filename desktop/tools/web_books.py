"""閱讀 → 經典小說：版權已經過期（公共領域）的英文小說，從古騰堡計畫（Project Gutenberg）下載原文，
切成章節、句子，再慢慢翻成中文（每次自動更新翻一部分，翻好的章節就能看中文）。

只收公共領域的書（作者過世超過 70 年、美國也已經過期），哈利波特這類還有版權的書不能放。
輸出：data/books/index.json（書單、章節）、data/books/<書>/<章>.json（{"title","lines":[{"en","zh","para"}]}）
用法：python web_books.py data [翻譯分鐘數]"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import gzjson  # noqa: E402

# (代號, 古騰堡編號, 英文書名, 中文書名, 作者, 程度, 介紹)；簡單、短的放前面
BOOKS = [
    ("peter-rabbit", 14838, "The Tale of Peter Rabbit", "彼得兔的故事", "Beatrix Potter", "初級", "調皮的小兔子彼得偷跑進麥奎格先生的菜園。很短、很簡單，十分鐘就能讀完，適合當第一本。"),
    ("velveteen", 11757, "The Velveteen Rabbit", "絨毛兔", "Margery Williams", "初級", "一隻絨布玩具兔子想知道怎樣才能變成「真的」。短篇，句子簡單、很溫暖。"),
    ("aesop", 11339, "Aesop's Fables", "伊索寓言", "Aesop（V. S. Vernon Jones 英譯）", "初級", "狐狸與葡萄、龜兔賽跑……一則一兩分鐘就能讀完，每則最後有一句寓意。"),
    ("oz", 55, "The Wonderful Wizard of Oz", "綠野仙蹤", "L. Frank Baum", "初中級", "桃樂絲被龍捲風吹到奧茲國，跟稻草人、錫樵夫和膽小獅一起去找魔法師。句子短、用字簡單，最適合第一本。"),
    ("alice", 11, "Alice's Adventures in Wonderland", "愛麗絲夢遊仙境", "Lewis Carroll", "中級", "愛麗絲追著兔子掉進洞裡，遇到各種奇怪的角色。有很多文字遊戲，對話多。"),
    ("peter-pan", 16, "Peter Pan", "小飛俠彼得潘", "J. M. Barrie", "中級", "不會長大的男孩帶溫蒂和弟弟們飛到夢幻島，跟虎克船長對抗。"),
    ("secret-garden", 113, "The Secret Garden", "祕密花園", "Frances Hodgson Burnett", "中級", "孤單任性的瑪麗在英國鄉下大宅發現一座被鎖起來的花園。"),
    ("christmas-carol", 46, "A Christmas Carol", "小氣財神", "Charles Dickens", "中高級", "吝嗇的老闆史古基在聖誕夜被三個鬼魂帶去看過去、現在和未來。篇幅短。"),
    ("sherlock", 1661, "The Adventures of Sherlock Holmes", "福爾摩斯探案", "Arthur Conan Doyle", "中高級", "名偵探福爾摩斯和華生的 12 個短篇推理故事，一章就是一個案子。"),
    ("anne", 45, "Anne of Green Gables", "清秀佳人", "L. M. Montgomery", "中高級", "話很多、想像力豐富的孤兒安妮被加拿大愛德華王子島上的一對兄妹收養。"),
    ("black-beauty", 271, "Black Beauty", "黑神駒", "Anna Sewell", "中級", "一匹黑馬用自己的口吻說牠一生遇到的主人，有好有壞。句子平順，很適合練閱讀。"),
    ("jungle-book", 236, "The Jungle Book", "叢林奇譚", "Rudyard Kipling", "中級", "在叢林裡被狼養大的男孩毛克利，跟熊巴魯、黑豹巴希拉一起對抗老虎謝利汗。"),
    ("railway-children", 1874, "The Railway Children", "鐵路邊的孩子們", "E. Nesbit", "中級", "三個孩子搬到鄉下的鐵路旁邊，每天跟火車揮手，慢慢解開爸爸失蹤的祕密。"),
    ("little-women", 514, "Little Women", "小婦人", "Louisa May Alcott", "中高級", "馬區家四姊妹在美國南北戰爭時期一起長大的故事。篇幅比較長。"),
    ("dot-kangaroo", 3703, "Dot and the Kangaroo", "小桃與袋鼠", "Ethel C. Pedley", "初級", "五歲的小桃在澳洲叢林迷路，袋鼠給她吃了能聽懂動物說話的果子，帶她認識鴨嘴獸、笑翠鳥等澳洲動物。"),
    ("happy-prince", 902, "The Happy Prince and Other Tales", "快樂王子", "Oscar Wilde", "初中級", "王爾德的童話集：快樂王子雕像和小燕子、夜鶯與玫瑰、自私的巨人……一篇十幾分鐘。"),
    ("four-million", 2776, "The Four Million", "歐亨利短篇集（含〈聖誕禮物〉）", "O. Henry", "中級", "紐約小人物的短篇故事，篇篇很短、結局常有反轉，最有名的是〈聖誕禮物〉（The Gift of the Magi）。"),
    ("seven-aussies", 4731, "Seven Little Australians", "七個澳洲小孩", "Ethel Turner", "中級", "1894 年的澳洲經典：雪梨一個大家庭裡七個調皮小孩的故事，可以看到以前澳洲的生活。"),
    ("call-wild", 215, "The Call of the Wild", "野性的呼喚", "Jack London", "中級", "家犬巴克被賣到阿拉斯加拉雪橇，慢慢找回野性。一百多頁，節奏很快。"),
    ("lawson", 7144, "While the Billy Boils", "亨利・勞森短篇集", "Henry Lawson", "中高級", "澳洲最有名的短篇作家，寫內陸叢林、剪羊毛工人、牧場的生活。用字比較老，有不少澳洲方言。"),
    ("speeches-world", 0, "Speeches and Documents from Britain, Europe and Australia", "名言與名篇：英國、歐洲與澳洲", "伊莉莎白一世、約翰・鄧恩等", "中高級", "伊莉莎白一世面對西班牙無敵艦隊的演說、〈沒有人是一座孤島〉、法國人權宣言、澳洲憲法前言、古羅馬塞內卡談珍惜時間的信。"),
    ("speeches-asia", 0, "Speeches and Writings from Asia", "名言與名篇：亞洲", "辨喜、泰戈爾等", "中高級", "依「說話的人來自哪裡」分類：亞洲人物的演說和文章。印度思想家辨喜 1893 年到美國芝加哥參加世界宗教大會，第一次把印度思想介紹給西方，一句「美國的姊妹們、兄弟們」讓全場起立鼓掌；泰戈爾寫給印度的〈心無所懼的地方〉。"),
    ("speeches", 0, "Famous American Speeches and Documents", "名言與名篇：美國", "林肯、甘迺迪、小羅斯福、華盛頓等", "中高級", "蓋茲堡演說、美國獨立宣言、憲法前言、甘迺迪和小羅斯福的就職演說……英文裡最常被引用的句子大多出自這裡。短的一兩分鐘就能讀完。"),
    ("franklin", 148, "The Autobiography of Benjamin Franklin", "富蘭克林自傳", "Benjamin Franklin", "中級", "從印刷工學徒變成科學家、外交官和美國開國元勳，裡面有他有名的「13 項美德」自我修練法。"),
    ("up-from-slavery", 2376, "Up from Slavery", "從奴隸到教育家", "Booker T. Washington", "中級", "生下來就是奴隸的作者，一路半工半讀、最後創辦大學的親身經歷。句子平實，很勵志。"),
    ("douglass", 23, "Narrative of the Life of Frederick Douglass", "道格拉斯自述", "Frederick Douglass", "中高級", "一個奴隸偷偷學會讀寫、最後逃到自由的真實故事，篇幅短。"),
    ("meditations", 2680, "Meditations", "沉思錄", "Marcus Aurelius（George Long 英譯，1862）", "中高級", "羅馬皇帝寫給自己的筆記，一則一則很短，很多句子本身就是名言。"),
    ("apology", 1656, "Apology (Socrates' Defence)", "蘇格拉底的申辯", "Plato（Benjamin Jowett 英譯）", "中高級", "西元前 399 年，蘇格拉底在雅典法庭上替自己辯護，「未經檢視的人生不值得活」就出自這裡。前面是譯者的導讀，後面是申辯本文。"),
    ("tolstoy", 6157, "What Men Live By, and Other Tales", "托爾斯泰短篇集：人靠什麼活", "Leo Tolstoy（Louise 和 Aylmer Maude 英譯）", "中級", "俄國文豪托爾斯泰寫給一般人看的寓言式短篇，句子簡單、意思很深。"),
    ("chekhov", 13415, "The Lady with the Dog and Other Stories", "契訶夫短篇集：帶小狗的女士", "Anton Chekhov（Constance Garnett 英譯）", "中高級", "俄國短篇小說大師契訶夫的代表作，寫平凡人的心情，結尾常常留白。"),
    ("paterson", 213, "The Man from Snowy River and Other Verses", "雪河來的人：班卓・派特森詩集", "A. B. 'Banjo' Paterson", "中級", "澳洲最有名的詩人，寫叢林、牧場、騎馬的人。〈Waltzing Matilda〉也是他寫的（在另一本詩集）。押韻、節奏感強，很適合朗讀。"),
    ("analects", 3330, "The Analects of Confucius", "論語（英譯）", "Confucius（James Legge 英譯）", "中高級", "中英對照讀論語：看十九世紀的英國漢學家怎麼把「學而時習之」翻成英文，最能學到用英文講抽象概念。"),
    ("tao-te-ching", 216, "The Tao Teh King (Tao Te Ching)", "道德經（英譯）", "老子（James Legge 英譯，1891）", "中高級", "「道可道，非常道」的英文是什麼？八十一章都很短，適合一天讀一章，看英國漢學家怎麼翻譯中國最難懂的哲學。"),
    ("zhuangzi", 59709, "Chuang Tzu: Mystic, Moralist, and Social Reformer", "莊子（英譯）", "莊子（Herbert A. Giles 英譯，1889）", "中高級", "莊周夢蝶、庖丁解牛、井底之蛙的英文版。譯者 Giles 翻譯時是英國駐淡水領事。"),
    ("red-chamber", 9603, "Hung Lou Meng, or, the Dream of the Red Chamber (Book I)", "紅樓夢（英譯第一冊）", "曹雪芹（H. Bencraft Joly 英譯，1892）", "高級", "四大名著之一，最早的英文譯本之一（前五十六回分兩冊，這裡是第一冊）。人名、稱謂、詩詞的翻法很值得看。"),
    ("red-chamber-2", 9604, "Hung Lou Meng, or, the Dream of the Red Chamber (Book II)", "紅樓夢（英譯第二冊）", "曹雪芹（H. Bencraft Joly 英譯，1893）", "高級", "紅樓夢英譯的第二冊，接著第一冊往下讀。Joly 只翻到第五十六回就過世了。"),
    ("three-kingdoms", 77416, "San Kuo, or Romance of the Three Kingdoms (Volume 1)", "三國演義（英譯第一冊）", "羅貫中（C. H. Brewitt-Taylor 英譯，1925）", "高級", "桃園結義、三顧茅廬、赤壁之戰的英文版。第一冊是前半部，第一本完整的英文譯本。"),
    ("liaozhai", 43627, "Strange Stories from a Chinese Studio (Vol. 1)", "聊齋誌異（英譯第一冊）", "蒲松齡（Herbert A. Giles 英譯，1880）", "中高級", "狐仙、鬼魂、書生的短篇奇譚，每篇都不長，適合一次讀一兩篇。"),
    ("chinese-lit", 10056, "Chinese Literature: Analects, Mencius, Shi-King, Fa-Hien, Sorrows of Han", "中國文學選：孟子、詩經、法顯傳、漢宮秋", "Epiphanius Wilson 編（Legge、Jennings 等英譯，1900）", "高級", "一本收了孟子、詩經、法顯《佛國記》和元雜劇《漢宮秋》（昭君出塞）的英譯選集，論語也有另一個譯本可以跟 Legge 版對照。"),
    ("lute-jade", 390, "A Lute of Jade: Selections from the Classical Poets of China", "玉琵琶：中國古典詩選", "L. Cranmer-Byng 英譯（1909）", "中高級", "李白、杜甫、白居易等唐詩的英文詩體翻譯，句子短，很適合學英文怎麼寫詩、怎麼押韻。"),
    ("gita", 2388, "The Song Celestial (Bhagavad-Gita)", "薄伽梵歌", "Sir Edwin Arnold 英譯（1885）", "高級", "印度最重要的哲學經典，甘地每天都讀。Arnold 用英詩翻譯，是西方最流行的版本之一。"),
    ("liaozhai-2", 43628, "Strange Stories from a Chinese Studio (Vol. 2)", "聊齋誌異（英譯第二冊）", "蒲松齡（Herbert A. Giles 英譯，1880）", "中高級", "聊齋的第二冊，接著第一冊往下讀，兩冊合起來是 Giles 選譯的 164 篇。"),
    ("chinese-fairy", 29939, "The Chinese Fairy Book", "中國童話集", "Richard Wilhelm 編（Frederick H. Martens 英譯，1921）", "中級", "73 篇中國童話、鬼故事和傳說，牛郎織女（鵲橋）也在裡面。英文簡單，一篇幾分鐘就能讀完。"),
    ("chinese-folk", 26070, "Chinese Folk-Lore Tales", "中國民間故事", "John Macgowan（1910）", "中級", "在廈門傳教多年的 Macgowan 記下的民間故事，有清官斷案、水鬼、善有善報。"),
    ("chinese-wonder", 18674, "A Chinese Wonder Book", "中國奇譚", "Norman Hinsdale Pitman（1919）", "初中級", "十幾篇寫給孩子的中國民間故事，英文最淺，適合當中國故事的入門。"),
    ("shijing", 9394, "The Shih King, or Book of Poetry", "詩經（英譯）", "James Legge 英譯（1876 年韻文版）", "中高級", "「關關雎鳩，在河之洲」的英文版。中國最早的詩歌總集，三百多首，很多成語（窈窕淑女、投桃報李）都出自這裡。"),
    ("republic", 1497, "The Republic", "理想國", "柏拉圖（Benjamin Jowett 英譯，1871）", "高級", "西方哲學的起點之一：什麼是正義？有名的「洞穴寓言」就在第七卷。用蘇格拉底和朋友對話的方式寫，比想像中好讀。"),
    ("enchiridion", 45109, "The Enchiridion", "愛比克泰德手冊", "愛比克泰德（Thomas W. Higginson 英譯，1865）", "中高級", "斯多噶哲學的小冊子，只有 50 多條短短的建議：分清楚什麼在你能控制、什麼不能。跟《沉思錄》一起讀最好。"),
    ("consolation", 14328, "The Consolation of Philosophy", "哲學的慰藉", "波愛修斯（H. R. James 英譯，1897）", "高級", "羅馬政治家在獄中等待處死時寫的書，散文和詩交錯，談命運、幸福和失去一切之後還剩下什麼。"),
    ("prince", 1232, "The Prince", "君王論", "馬基維利（W. K. Marriott 英譯，1908）", "中高級", "「被人畏懼比被人愛戴更安全」就出自這裡。講權力怎麼取得、怎麼保住，英文裡的 Machiavellian（不擇手段）就是從他的名字來的。"),
    ("descartes", 59, "Discourse on the Method", "方法導論", "笛卡兒（John Veitch 英譯）", "高級", "「我思故我在」最早出現在這本書的第四部分。很短，笛卡兒用自傳的方式講他怎麼決定懷疑一切、重新思考。"),
    ("locke", 7370, "Second Treatise of Government", "政府論（下篇）", "約翰・洛克（原文就是英文，1689）", "高級", "生命、自由、財產是天賦人權，政府的權力來自人民同意——美國獨立宣言很多想法來自這本書。"),
    ("hume", 9662, "An Enquiry Concerning Human Understanding", "人類理解研究", "大衛・休謨（原文就是英文，1748）", "高級", "我們怎麼知道明天太陽還會升起？休謨對「因果」的懷疑，後來讓康德說自己從「獨斷的迷夢」中醒來。"),
    ("kant-morals", 5682, "Fundamental Principles of the Metaphysic of Morals", "道德形上學基礎", "康德（Thomas K. Abbott 英譯）", "高級", "康德最短、最常被讀的倫理學作品：「只照你同時願意它成為普遍法則的準則去行動」。句子很長，適合慢慢讀。"),
    ("hegel-hist-phil", 51635, "Lectures on the History of Philosophy (Vol. 1)", "黑格爾：哲學史講演錄（第一卷）", "黑格爾（E. S. Haldane 英譯，1892）", "高級", "黑格爾用自己的辯證法講整部哲學史，第一卷從東方哲學（包括孔子、老子）講到希臘早期哲學家。很難，但可以看一個大哲學家怎麼評價別人。"),
    ("schopenhauer", 10741, "The Wisdom of Life", "叔本華：人生的智慧", "叔本華（T. Bailey Saunders 英譯）", "中高級", "叔本華寫給一般人看的人生建議：幸福取決於你是什麼樣的人，而不是你擁有什麼、別人怎麼看你。比他的哲學大作好讀很多。"),
    ("on-liberty", 34901, "On Liberty", "論自由", "約翰・彌爾（原文就是英文，1859）", "高級", "政府和社會什麼時候可以限制個人？彌爾的「傷害原則」到今天還是討論言論自由時最常被引用的觀點。"),
    ("lamb-shakespeare", 573, "Tales from Shakespeare", "莎士比亞故事集", "Charles & Mary Lamb（1807）", "中級", "把 20 齣莎士比亞戲劇改寫成好讀的故事，還保留很多原劇的台詞。先讀這本，再讀原劇最輕鬆。"),
    ("hamlet", 1524, "Hamlet", "哈姆雷特", "莎士比亞（約 1600）", "高級", "「To be, or not to be」就出自這齣。丹麥王子為父報仇的悲劇，莎士比亞最有名的作品。"),
    ("macbeth", 1533, "Macbeth", "馬克白", "莎士比亞（1606）", "高級", "三個女巫的預言讓將軍馬克白一步步走向弒君和毀滅。莎士比亞最短的悲劇，節奏很快。"),
    ("romeo-juliet", 1513, "Romeo and Juliet", "羅密歐與茱麗葉", "莎士比亞（約 1595）", "高級", "兩個世仇家族的年輕人相愛的悲劇，「What's in a name?」就出自這裡。"),
    ("king-lear", 1532, "King Lear", "李爾王", "莎士比亞（約 1606）", "高級", "老國王把王國分給會說好聽話的女兒，趕走真心的小女兒。四大悲劇之一。"),
    ("midsummer", 1514, "A Midsummer Night's Dream", "仲夏夜之夢", "莎士比亞（約 1595）", "高級", "森林裡的仙王、仙后、迷路的戀人和一群業餘演員，莎士比亞最受歡迎的喜劇。"),
    ("merchant-venice", 1515, "The Merchant of Venice", "威尼斯商人", "莎士比亞（約 1597）", "高級", "「一磅肉」的借據和女主角波西亞的法庭辯論。"),
    ("julius-caesar", 1522, "Julius Caesar", "凱撒大帝", "莎士比亞（1599）", "高級", "「Et tu, Brute?」和安東尼「Friends, Romans, countrymen」的演說都在這齣，很適合學英文的演說技巧。"),
    ("sonnets", 1041, "Shakespeare's Sonnets", "莎士比亞十四行詩", "莎士比亞（1609）", "高級", "154 首十四行詩，「Shall I compare thee to a summer's day?」是第 18 首。每首只有 14 行，適合一天讀一首。"),
    ("dolls-house", 2542, "A Doll's House", "玩偶之家", "易卜生（R. Farquharson Sharp 英譯）", "中級", "娜拉最後甩門離開的那一聲，被說是「震動了整個歐洲」。現代戲劇的開山之作，對話很口語。"),
    ("tartuffe", 2027, "Tartuffe, or The Hypocrite", "偽君子", "莫里哀（Curtis Hidden Page 英譯）", "中高級", "法國喜劇大師莫里哀最有名的作品：一個假裝虔誠的騙子騙進一家人的家。"),
    ("earnest", 844, "The Importance of Being Earnest", "不可兒戲", "王爾德（原文就是英文，1895）", "中級", "王爾德最好笑的喜劇，滿滿的英式機智和雙關語，Earnest（認真）和人名 Ernest 同音就是全劇的笑點。"),
    ("pride-prejudice", 1342, "Pride and Prejudice", "傲慢與偏見", "珍・奧斯汀（1813）", "中高級", "「凡是有錢的單身漢，總想娶位太太，這是舉世公認的真理。」英國文學最有名的開頭之一。"),
    ("jane-eyre", 1260, "Jane Eyre", "簡愛", "夏綠蒂・勃朗特（1847）", "中高級", "孤女簡愛當家庭教師、愛上主人羅徹斯特的故事，用第一人稱寫，很好進入。"),
    ("two-cities", 98, "A Tale of Two Cities", "雙城記", "狄更斯（1859）", "高級", "「那是最好的時代，也是最壞的時代」——以法國大革命為背景，倫敦和巴黎兩座城的故事。"),
    ("great-expectations", 1400, "Great Expectations", "遠大前程", "狄更斯（1861）", "中高級", "孤兒皮普突然得到神秘人的資助要成為紳士，狄更斯最成熟的小說之一。"),
    ("frankenstein", 84, "Frankenstein", "科學怪人", "瑪麗・雪萊（1818）", "中高級", "十九歲的瑪麗・雪萊寫的第一部科幻小說。注意：Frankenstein 其實是科學家的名字，不是怪物。"),
    ("tom-sawyer", 74, "The Adventures of Tom Sawyer", "湯姆歷險記", "馬克・吐溫（1876）", "中級", "密西西比河邊調皮男孩湯姆的冒險，刷籬笆那段是有名的「讓別人搶著幫你工作」的故事。"),
    ("dorian-gray", 174, "The Picture of Dorian Gray", "格雷的畫像", "王爾德（1890）", "中高級", "人不會老、畫像替他變老變醜。王爾德唯一的長篇小說，句子充滿警句。"),
    ("crime-punishment", 2554, "Crime and Punishment", "罪與罰", "杜斯妥也夫斯基（Constance Garnett 英譯）", "高級", "窮學生拉斯柯尼科夫殺人之後的良心折磨。俄國文學代表作，很長但非常好看。"),
    ("les-mis", 135, "Les Misérables", "悲慘世界", "雨果（Isabel F. Hapgood 英譯，1887）", "高級", "冉阿讓從偷一條麵包坐牢十九年，到被主教感化重新做人。法國文學最偉大的小說之一，很長，可以慢慢讀。"),
    ("anna-karenina", 1399, "Anna Karenina", "安娜・卡列尼娜", "托爾斯泰（Constance Garnett 英譯）", "高級", "「幸福的家庭都是相似的，不幸的家庭各有各的不幸。」俄國上流社會的愛情悲劇。"),
    ("war-peace", 2600, "War and Peace", "戰爭與和平", "托爾斯泰（Louise & Aylmer Maude 英譯）", "高級", "拿破崙入侵俄國時代的五個貴族家庭，世界最有名的長篇小說之一。"),
    ("karamazov", 28054, "The Brothers Karamazov", "卡拉馬助夫兄弟", "杜斯妥也夫斯基（Constance Garnett 英譯）", "高級", "三兄弟和一樁弒父案，裡面的〈宗教大法官〉是哲學課常讀的一章。"),
    ("bovary", 2413, "Madame Bovary", "包法利夫人", "福樓拜（Eleanor Marx-Aveling 英譯）", "高級", "愛看浪漫小說的愛瑪嫁給平凡的鄉下醫生後的幻滅。寫實主義小說的代表作。"),
    ("quixote", 996, "Don Quixote", "唐吉訶德", "塞萬提斯（John Ormsby 英譯，1885）", "高級", "讀騎士小說讀到發瘋的老紳士，騎著瘦馬去冒險、把風車當巨人。被稱為第一部現代小說。"),
    ("monte-cristo", 1184, "The Count of Monte Cristo", "基度山恩仇記", "大仲馬（1846 年英譯本）", "中高級", "被陷害坐牢十四年的水手越獄、找到寶藏、一個一個復仇。情節緊湊，很好追。"),
    ("werther", 2527, "The Sorrows of Young Werther", "少年維特的煩惱", "歌德（R. D. Boylan 英譯）", "中高級", "用書信寫成的單戀故事，出版後在歐洲紅到年輕人都模仿維特穿藍外套黃背心。"),
    ("eighty-days", 103, "Around the World in Eighty Days", "環遊世界八十天", "凡爾納（George M. Towle 英譯，1873）", "中級", "英國紳士打賭八十天繞地球一圈，坐火車、輪船、大象，一路經過印度、香港、日本。"),
    ("noli", 6737, "The Social Cancer (Noli Me Tangere)", "社會毒瘤（不許犯我）", "黎剎（Charles Derbyshire 英譯，1912）", "高級", "菲律賓國父黎剎揭露西班牙殖民統治的小說，他因此被處決，這本書也點燃了菲律賓獨立運動。"),
    ("home-world", 7166, "The Home and the World", "家庭與世界", "泰戈爾（Surendranath Tagore 英譯）", "中高級", "印度反英運動時期，一個妻子在丈夫和熱血革命家之間的掙扎，三個人輪流用第一人稱說。"),
    ("divine-comedy", 8800, "The Divine Comedy", "神曲", "但丁（Henry W. Longfellow 英譯）", "高級", "但丁走過地獄、煉獄到天堂的旅程。「進來的人，放棄一切希望吧」就是地獄門上的字。"),
    ("persian-lit", 10315, "Persian Literature: Shah Nameh, Rubaiyat, Divan", "波斯文學選：列王紀、魯拜集、哈菲茲詩集", "Firdausi、Omar Khayyam、Hafiz（舊英譯，1909 年選集）", "高級", "波斯最重要的三部作品：史詩《列王紀》（英雄魯斯坦的故事）、奧瑪・開儼的《魯拜集》四行詩、哈菲茲的抒情詩。"),
    ("ramayana", 24869, "The Rámáyan of Válmíki", "羅摩衍那", "蟻垤（Ralph T. H. Griffith 英譯）", "高級", "印度兩大史詩之一：王子羅摩被放逐、妻子悉多被魔王搶走、猴神哈奴曼幫忙救回來（有人認為孫悟空的形象受牠影響）。"),
    ("shakuntala", 16659, "Shakuntala and Other Works", "沙恭達羅", "迦梨陀娑（Arthur W. Ryder 英譯）", "高級", "印度最有名的古典戲劇，國王和林中少女沙恭達羅的愛情，歌德讀了大為讚嘆。"),
    ("grimm", 2591, "Grimm's Fairy Tales", "格林童話", "格林兄弟（Edgar Taylor、Marian Edwardes 英譯）", "初中級", "白雪公主、灰姑娘、糖果屋、小紅帽……六十多篇德國童話，英文簡單。"),
    ("andersen", 1597, "Andersen's Fairy Tales", "安徒生童話", "安徒生（H. P. Paull 英譯）", "初中級", "醜小鴨、國王的新衣、賣火柴的小女孩、小美人魚，丹麥作家安徒生的童話。"),
    ("popol-vuh", 56550, "The Popol Vuh", "波波爾・烏：馬雅聖書", "Lewis Spence（1908）", "中高級", "中美洲馬雅基切族的創世神話：諸神用泥土、木頭、最後用玉米造人，還有英雄雙胞胎打敗冥界之神。"),
    ("wuthering-heights", 768, "Wuthering Heights", "咆哮山莊", "Emily Brontë（1847）", "高級", "約克郡荒原上兩個家族、兩代人的愛恨糾纏：被收養的孤兒希斯克里夫和凱瑟琳愛得瘋狂，最後變成一場復仇。"),
    ("dracula", 345, "Dracula", "德古拉", "Bram Stoker（1897）", "中高級", "用日記和書信寫成的吸血鬼小說：英國律師到川西凡尼亞的城堡出差，從此一群人要聯手對抗德古拉伯爵。"),
    ("heart-darkness", 219, "Heart of Darkness", "黑暗之心", "Joseph Conrad（1899）", "高級", "水手馬羅沿著剛果河深入非洲，去找一個神祕的象牙商人庫爾茲，看到殖民主義的黑暗。篇幅不長，但每一句都很有分量。"),
    ("gulliver", 829, "Gulliver's Travels", "格列佛遊記", "Jonathan Swift（1726）", "中高級", "船醫格列佛漂流到小人國、大人國、飛島國和慧駰國。表面是奇幻冒險，其實是在諷刺英國的政治和人性。"),
    ("robinson-crusoe", 521, "Robinson Crusoe", "魯賓遜漂流記", "Daniel Defoe（1719）", "中高級", "船難後一個人在荒島上生活二十八年：蓋房子、種田、養羊，後來救了一個叫星期五的人。被認為是最早的英文小說之一。"),
    ("emma", 158, "Emma", "艾瑪", "Jane Austen（1815）", "高級", "聰明又自信的艾瑪很愛幫別人牽紅線，結果越幫越亂，也慢慢看清自己的心。"),
    ("huck-finn", 76, "Adventures of Huckleberry Finn", "頑童歷險記", "Mark Twain（1884）", "中高級", "哈克和逃跑的黑奴吉姆乘著木筏沿密西西比河而下的冒險。書裡大量用美國南方口語，也有當時的種族用語，是了解美國歷史的重要作品。"),
    ("time-machine", 35, "The Time Machine", "時間機器", "H. G. Wells（1895）", "中級", "一位發明家搭著自己做的時光機到八十萬年後的未來，發現人類分成了兩種。篇幅短，很適合當第一本英文科幻小說。"),
    ("war-worlds", 36, "The War of the Worlds", "世界大戰", "H. G. Wells（1898）", "中高級", "火星人登陸英格蘭，用三腳戰鬥機器橫掃倫敦。外星人入侵故事的始祖。"),
    ("jekyll-hyde", 43, "The Strange Case of Dr. Jekyll and Mr. Hyde", "化身博士", "Robert Louis Stevenson（1886）", "中級", "善良的傑奇醫生喝了自己調的藥水，變成邪惡的海德先生。很短的中篇，Jekyll and Hyde 也變成英文裡「雙重人格」的代名詞。"),
    ("candide", 19942, "Candide", "憨第德", "Voltaire（1759）", "中高級", "天真的憨第德相信老師說的「這是所有可能的世界中最好的一個」，卻一路遇上戰爭、地震和各種災難。伏爾泰用幽默諷刺盲目樂觀。"),
    ("notes-underground", 600, "Notes from the Underground", "地下室手記", "Fyodor Dostoyevsky（Constance Garnett 譯）", "高級", "一個退休小公務員躲在地下室裡的獨白，憤怒、自嘲又矛盾，被認為是存在主義文學的先驅。"),
    ("dubliners", 2814, "Dubliners", "都柏林人", "James Joyce（1914）", "中高級", "喬伊斯寫都柏林普通人的十五個短篇，最後一篇〈死者〉是英文短篇小說的經典。"),
    ("great-gatsby", 64317, "The Great Gatsby", "大亨小傳", "F. Scott Fitzgerald（1925）", "中高級", "1920 年代紐約長島，神祕富豪蓋茨比每晚開派對，只為了等對岸的黛西。美國夢的光鮮和空虛。"),
    ("kwaidan", 1210, "Kwaidan: Stories and Studies of Strange Things", "怪談", "Lafcadio Hearn（1904）", "中級", "小泉八雲用英文改寫的日本鬼怪故事：無耳芳一、雪女、轆轤首。短短的一篇一篇，很適合睡前讀。"),
    ("equiano", 15399, "The Interesting Narrative of the Life of Olaudah Equiano", "奧勞達・艾奎亞諾自傳", "Olaudah Equiano（1789）", "高級", "一位從西非被擄走、賣為奴隸，後來買回自由的人親筆寫的自傳，是英國廢除奴隸貿易運動的重要作品。"),
    ("faust", 14591, "Faust", "浮士德", "Goethe（Bayard Taylor 譯）", "高級", "歌德的詩劇：學者浮士德對知識感到絕望，跟魔鬼梅菲斯特訂約，用靈魂換取人生的滿足。"),
    ("oedipus", 31, "The Oedipus Trilogy", "伊底帕斯三部曲", "Sophocles（F. Storr 譯）", "高級", "古希臘索福克勒斯的悲劇：伊底帕斯王一步步查出自己就是殺父娶母的人，以及他的女兒安蒂岡妮的故事。"),
    ("mencius", 0, "The Works of Mencius", "孟子", "James Legge 譯（1895）", "高級", "孟子和各國國君、弟子的對話：仁政、性善、「民為貴，社稷次之，君為輕」，以及「魚與熊掌」「五十步笑百步」等很多成語的出處。"),
    ("great-learning", 3100, "The Chinese Classics: Confucian Analects, The Great Learning, The Doctrine of the Mean", "大學・中庸（含論語）", "James Legge 譯（1861）", "高級", "理雅各譯的四書前三部：《大學》講「修身齊家治國平天下」，《中庸》講不偏不倚的道理，前面也附了《論語》。"),
    ("shinto", 55973, "Shinto: The Ancient Religion of Japan", "神道：日本古老的宗教", "W. G. Aston（1907）", "中高級", "日本學家阿斯頓介紹神道的神話、神社、祭祀和淨化儀式，是了解日本文化根源的入門書。"),
    ("anabasis", 1170, "Anabasis", "長征記", "Xenophon（H. G. Dakyns 譯）", "高級", "色諾芬親身參與的遠征：一萬名希臘傭兵深入波斯，主帥戰死後，他帶領大家一路殺回故鄉。看到大海時士兵大喊「Thalatta! Thalatta!（海！海！）」。"),
    ("livy", 10828, "Roman History, Books I-III", "羅馬史（第一至三卷）", "Livy（Church、Brodribb、Freese 譯）", "高級", "李維寫羅馬建城的傳說和早期歷史：羅慕路斯和雷穆斯、劫掠薩賓婦女、驅逐國王、建立共和。"),
    ("tacitus-tiberius", 7959, "The Reign of Tiberius, Out of the First Six Annals of Tacitus", "塔西佗編年史：提比略的統治", "Tacitus（Thomas Gordon 譯）", "高級", "羅馬史家塔西佗寫第二任皇帝提比略的統治，冷靜又尖銳，另外附了《日耳曼尼亞志》和《阿古利可拉傳》。"),
    ("paradise-lost", 26, "Paradise Lost", "失樂園", "John Milton（1667）", "高級", "彌爾頓的長篇史詩：撒旦反叛上帝被打入地獄，引誘亞當和夏娃吃下禁果。英文詩歌最重要的作品之一，很多英文說法從這裡來。"),
    ("beowulf", 16328, "Beowulf: An Anglo-Saxon Epic Poem", "貝武夫", "Francis B. Gummere 譯（1910）", "高級", "古英語最古老的史詩：英雄貝武夫打敗怪物格倫戴爾和牠的母親，年老時再和火龍決戰。"),
    ("decameron", 23700, "The Decameron", "十日談", "Giovanni Boccaccio（J. M. Rigg 譯）", "高級", "黑死病時十個年輕人躲到郊外別墅，十天裡每人每天講一個故事，共一百個，有愛情、機智也有諷刺。"),
    ("gilgamesh", 11000, "An Old Babylonian Version of the Gilgamesh Epic", "吉爾伽美什史詩（古巴比倫版）", "Morris Jastrow、Albert T. Clay 譯（1920）", "高級", "人類現存最古老的史詩之一：烏魯克國王吉爾伽美什和好友恩奇杜的冒險，以及他尋找長生不死的故事。"),
    ("wind-willows", 289, "The Wind in the Willows", "柳林風聲", "Kenneth Grahame（1908）", "中級", "河邊的鼴鼠、河鼠、獾和愛炫耀的蟾蜍先生的冒險，寫英國鄉間四季的經典兒童文學。"),
    ("kalevala", 5186, "Kalevala: the Epic Poem of Finland", "卡勒瓦拉：芬蘭民族史詩", "Elias Lönnrot 編（John Martin Crawford 譯，1888）", "中高級", "芬蘭的民族史詩：老歌者維那莫寧、鐵匠伊爾瑪利寧打造神奇的寶磨「三寶」，各路英雄為它爭奪。托爾金寫中土世界時受它影響很深。"),
    ("othello", 1531, "Othello, the Moor of Venice", "奧賽羅", "William Shakespeare", "高級", "莎士比亞四大悲劇之一：威尼斯將軍奧賽羅被部下伊阿古挑撥，懷疑妻子不貞，最後釀成悲劇。看嫉妒怎麼一步步毀掉一個人。"),
    ("tempest", 1540, "The Tempest", "暴風雨", "William Shakespeare", "高級", "莎士比亞晚期的傳奇劇：被篡位的公爵普洛斯彼羅在荒島上用魔法掀起暴風雨，把仇人帶到島上，最後選擇原諒。"),
    ("scarlet-letter", 33, "The Scarlet Letter", "紅字", "Nathaniel Hawthorne（1850）", "高級", "十七世紀清教徒的波士頓，海絲特因為通姦被迫在胸前戴上紅色的 A 字。寫罪、羞恥和偽善的美國經典小說。"),
    ("oliver-twist", 730, "Oliver Twist", "孤雛淚", "Charles Dickens（1838）", "中高級", "孤兒奧利佛逃出濟貧院，在倫敦落入扒手集團。狄更斯藉這個故事揭露維多利亞時代窮人和孩子的處境。"),
    ("heidi", 1448, "Heidi", "海蒂", "Johanna Spyri（1881）", "中級", "瑞士阿爾卑斯山上的小女孩海蒂和爺爺、牧羊少年彼得一起生活，後來被帶到法蘭克福陪伴生病的克拉拉。溫暖的兒童文學經典。"),
    ("uncle-tom", 203, "Uncle Tom's Cabin", "湯姆叔叔的小屋", "Harriet Beecher Stowe（1852）", "中高級", "美國南北戰爭前的奴隸湯姆被一再轉賣的故事，出版後大大影響了美國人對奴隸制度的看法。"),
    ("baskervilles", 2852, "The Hound of the Baskervilles", "巴斯克維爾的獵犬", "Arthur Conan Doyle（1902）", "中級", "福爾摩斯最有名的長篇：英國荒原上的古老家族傳說和一隻會發光的魔犬。"),
    ("dead-souls", 1081, "Dead Souls", "死魂靈", "Nikolai Gogol（D. J. Hogarth 英譯）", "中高級", "俄國騙子乞乞科夫到處收購已經死掉、但還登記在冊的農奴，諷刺 19 世紀俄國的官僚與地主。"),
    ("rubaiyat", 246, "The Rubaiyat of Omar Khayyam", "魯拜集", "Omar Khayyam（Edward FitzGerald 英譯）", "中高級", "十一世紀波斯詩人的四行詩，談人生短暫、及時把握；FitzGerald 的英譯本身也是英詩名作。"),
    ("common-sense", 147, "Common Sense", "常識", "Thomas Paine（1776）", "中高級", "1776 年的小冊子，用一般人讀得懂的話主張北美殖民地應該脫離英國獨立，當年賣出幾十萬本。"),
    ("social-contract", 46333, "The Social Contract & Discourses", "社會契約論（附論文）", "Jean-Jacques Rousseau（G. D. H. Cole 譯，1913）", "高級", "「人生而自由，卻無往不在枷鎖之中。」盧梭談政府的正當性從哪裡來、什麼是「公共意志」，影響了法國大革命和現代民主。"),
    ("keller", 2397, "The Story of My Life", "海倫・凱勒自傳：我的生平", "Helen Keller（1903）", "中級", "又盲又聾的海倫・凱勒寫自己的童年：蘇利文老師在她手心拼出 w-a-t-e-r，她第一次懂得「水」這個字，從此打開了整個世界。"),
    ("souls-black-folk", 408, "The Souls of Black Folk", "黑人的靈魂", "W. E. B. Du Bois（1903）", "高級", "杜波依斯的散文集，提出「雙重意識」的概念，寫美國黑人在種族隔離下的處境和希望，是民權運動的重要經典。"),
    ("sun-also-rises", 67138, "The Sun Also Rises", "太陽依舊升起", "Ernest Hemingway（1926）", "中級", "海明威的第一部長篇：一群一戰後的美英年輕人在巴黎喝酒，再到西班牙看鬥牛。句子短、用字簡單，很適合練英文。"),
    ("winnie-pooh", 67098, "Winnie-the-Pooh", "小熊維尼", "A. A. Milne（1926）", "初中級", "原著的小熊維尼：愛吃蜂蜜的維尼和克里斯多福・羅賓、小豬、驢子屹耳在百畝森林裡的故事，英文簡單又幽默。"),
    ("pooh-corner", 73011, "The House at Pooh Corner", "小熊維尼：維尼角的房子", "A. A. Milne（1928）", "初中級", "小熊維尼的續集，跳跳虎第一次登場，最後是很多人讀到會哭的告別。"),
    ("relativity", 30155, "Relativity: The Special and General Theory", "相對論淺說", "Albert Einstein（Robert W. Lawson 譯，1924 修訂版）", "高級", "愛因斯坦親自寫給一般讀者的相對論入門，用火車、閃電、電梯的例子說明時間和空間的關係，幾乎不用高深數學。"),
    ("russell-problems", 5827, "The Problems of Philosophy", "哲學問題", "Bertrand Russell（1912）", "高級", "羅素寫給一般讀者的哲學入門：桌子真的存在嗎？我們怎麼知道自己知道？最後一章談哲學的價值。"),
    ("prophet", 58585, "The Prophet", "先知", "Kahlil Gibran（1923）", "中級", "黎巴嫩詩人紀伯倫的散文詩：先知在離開前回答大家關於愛、婚姻、孩子、工作、自由和死亡的問題。"),
    ("life-johnson", 1564, "The Life of Samuel Johnson", "約翰生傳", "James Boswell（1791）", "高級", "鮑斯威爾跟著英文字典編纂者約翰生博士二十年，記下他的談話和妙語，被稱為英文最偉大的傳記。"),
    ("mill-autobio", 10378, "Autobiography", "彌爾自傳", "John Stuart Mill（1873）", "高級", "《論自由》作者的自傳：三歲學希臘文的嚴格教育、二十歲的精神崩潰，以及怎麼靠詩歌找回人生的意義。"),
    ("rousseau-confessions", 3913, "The Confessions of Jean-Jacques Rousseau", "盧梭懺悔錄", "Jean-Jacques Rousseau（1782，舊英譯）", "高級", "盧梭毫不遮掩地寫自己的一生，連丟臉的事也照寫，開創了現代自傳的寫法。"),
    ("twelve-caesars", 6400, "The Lives of the Twelve Caesars", "羅馬十二帝王傳", "Suetonius（Thomson、Forester 譯）", "高級", "從凱撒到圖密善，十二位羅馬統治者的生平，連私生活和八卦都寫進去，是了解羅馬帝國最生動的書之一。"),
    ("bronte-life", 1827, "The Life of Charlotte Brontë", "夏綠蒂・勃朗特傳", "Elizabeth Gaskell（1857）", "高級", "《簡愛》作者的好友、小說家蓋斯凱爾夫人寫的傳記，記下勃朗特三姊妹在荒原牧師家的生活。"),
    ("mississippi", 245, "Life on the Mississippi", "密西西比河上的生活", "Mark Twain（1883）", "中高級", "馬克・吐溫回憶年輕時在密西西比河上當蒸汽船領航員的日子，他的筆名 Mark Twain 就是從河上的水深用語來的。"),
    ("kjv-bible", 10, "The King James Version of the Bible", "聖經（欽定本）", "1611 年英譯", "高級", "基督教的聖經，1611 年英王詹姆士一世下令翻譯的版本。它的句子深深影響了英文，像 the salt of the earth、a labour of love 都出自這裡。這裡當作文學和文化經典來讀。"),
    ("imitation-christ", 1653, "The Imitation of Christ", "師主篇", "Thomas à Kempis（William Benham 譯）", "中高級", "十五世紀修士寫的靈修短文，談謙卑、內心平靜和簡樸生活，是基督教世界讀者最多的書之一。"),
    ("book-mormon", 17, "The Book of Mormon", "摩爾門經", "1830 年", "高級", "後期聖徒教會（摩門教）的經典，記述古代美洲民族的故事。這裡當作宗教文化文獻來讀。"),
    ("golden-bough", 3623, "The Golden Bough", "金枝", "James George Frazer（1922 節本）", "高級", "人類學經典：比較世界各地的巫術、禁忌、祭祀和神話，探討宗教是怎麼產生的。"),
    ("gibbon-1", 731, "The History of the Decline and Fall of the Roman Empire, Volume 1", "羅馬帝國衰亡史（第一冊）", "Edward Gibbon（1776）", "高級", "英文史學的經典，從羅馬帝國全盛期寫起，探討這個大帝國為什麼一步步衰落。文字典雅，句子很長，是練高級英文的好材料。"),
    ("federalist", 1404, "The Federalist Papers", "聯邦黨人文集", "Hamilton、Madison、Jay（1787–1788）", "高級", "美國開國元勳為了說服各州接受新憲法寫的 85 篇文章，解釋三權分立、聯邦制度的道理。"),
    ("democracy-america", 815, "Democracy in America, Volume 1", "民主在美國（上卷）", "Alexis de Tocqueville（Henry Reeve 譯）", "高級", "法國人托克維爾 1831 年考察美國後寫的分析：民主社會的優點、危險和「多數暴政」。"),
    ("wealth-nations", 3300, "An Inquiry into the Nature and Causes of the Wealth of Nations", "國富論", "Adam Smith（1776）", "高級", "經濟學的開山之作：分工、市場、「看不見的手」，解釋國家怎麼變得富有。"),
    ("descent-man", 2300, "The Descent of Man", "人類的由來", "Charles Darwin（1871）", "高級", "達爾文把演化論用到人類身上，討論人類的起源和性擇。"),
    ("walden", 205, "Walden, and On the Duty of Civil Disobedience", "湖濱散記（附〈公民不服從〉）", "Henry David Thoreau（1854）", "高級", "梭羅在華爾騰湖邊自己蓋小木屋、獨居兩年的生活紀錄：怎麼用最少的錢過日子、讀書、觀察季節變化。後面附的〈公民不服從〉影響了甘地和馬丁・路德・金恩。"),
    ("elia", 10343, "The Works of Charles and Mary Lamb: Elia and The Last Essays of Elia", "伊利亞隨筆", "Charles Lamb（1823、1833）", "高級", "英國散文家蘭姆用「伊利亞」的筆名寫的隨筆：童年、老房子、窮親戚、烤豬的由來，幽默又帶點感傷，被稱為最討人喜歡的英國散文。"),
    ("beagle", 944, "The Voyage of the Beagle", "小獵犬號航海記", "Charles Darwin（1839／1845）", "高級", "達爾文二十二歲搭小獵犬號環遊世界五年的旅行日記：南美洲的化石、火地島的原住民、加拉巴哥群島的雀鳥和巨龜，還有在澳洲雪梨、塔斯馬尼亞的見聞。後來《物種起源》的想法就是從這趟旅行開始的。"),
    ("symposium", 1600, "Symposium", "會飲篇", "Plato（Benjamin Jowett 譯）", "高級", "柏拉圖的對話錄：雅典人在晚宴上輪流發表「什麼是愛」的演說，有人說愛是兩半的人找回另一半，最後蘇格拉底說出愛如何引人追求美與智慧。"),
    ("herodotus", 2707, "The History of Herodotus, Volume 1", "希羅多德歷史（上）", "G. C. Macaulay 譯（1890）", "高級", "「歷史之父」希羅多德寫希臘和波斯的戰爭，一路講到埃及、巴比倫、斯基泰各民族的風俗和傳說，像一本古代世界的旅遊見聞錄。上冊是第一到四卷。"),
    ("herodotus-2", 2456, "The History of Herodotus, Volume 2", "希羅多德歷史（下）", "G. C. Macaulay 譯（1890）", "高級", "下冊是第五到九卷：馬拉松戰役、溫泉關三百壯士、薩拉米斯海戰，希臘城邦怎麼擋下波斯大軍。"),
    ("mabinogion", 5160, "The Mabinogion", "馬比諾吉昂：威爾斯傳說", "Lady Charlotte Guest 譯（1838–1849）", "中高級", "中世紀威爾斯的傳說故事集：亞瑟王的騎士、泉水夫人、魔法和變形，是凱爾特神話最重要的來源之一。"),
    ("moby-dick", 2701, "Moby-Dick; or, The Whale", "白鯨記", "Herman Melville（1851）", "高級", "水手以實瑪利跟著亞哈船長出海捕鯨，船長一心要向咬斷他腿的白鯨報仇。開頭那句 Call me Ishmael 是英文小說最有名的第一句之一。"),
    ("leaves-grass", 1322, "Leaves of Grass", "草葉集", "Walt Whitman（1855–1892）", "高級", "美國詩人惠特曼一生不斷增補的詩集，用自由詩歌頌普通人、身體、大自然和民主，包括〈自我之歌〉和悼念林肯的〈啊，船長！我的船長！〉。"),
    ("cellini", 4028, "The Autobiography of Benvenuto Cellini", "切利尼自傳", "J. A. Symonds 譯（1888）", "高級", "義大利文藝復興時代金匠、雕刻家切利尼口述的自傳：替教宗和國王做藝術品、打架、坐牢又越獄，是那個時代最生動的第一手紀錄。"),
    ("koran", 2800, "The Koran", "古蘭經", "J. M. Rodwell（1861）", "高級", "伊斯蘭教的聖典。Rodwell 的英譯是十九世紀的經典譯本，用古雅的英文，章節大致照寫成年代排列。"),
    ("bacon-essays", 575, "The Essays or Counsels, Civil and Moral", "培根論說文集", "Francis Bacon（1625）", "高級", "英國哲學家培根的短篇隨筆：論讀書、論友誼、論真理、論逆境，每篇都很短，句句是格言，像 Reading maketh a full man。"),
    ("russian-fairy", 22373, "Russian Fairy Tales", "俄羅斯民間故事", "W. R. S. Ralston（1873）", "中高級", "俄羅斯的民間故事：女巫芭芭雅嘎、不死的科謝伊、傻瓜伊凡，還有譯者對故事來源的解說。"),
    ("upanishads", 3283, "The Upanishads", "奧義書", "Swami Paramananda 英譯", "中高級", "印度哲學的源頭：「梵我合一」，宇宙的本源和自我其實是同一個。篇幅短，有譯者的說明。"),
    ("dhammapada", 2017, "The Dhammapada", "法句經", "F. Max Müller 英譯（1881）", "中級", "最早的佛教經典之一，423 句短偈，像「心是一切的根本」，很適合一天讀幾句。"),
    ("ptahhotep", 30508, "The Instruction of Ptah-Hotep", "普塔霍特普訓言：世界最古老的書", "古埃及（Battiscombe Gunn 英譯，1906）", "中級", "四千多年前埃及宰相寫給兒子的處世建議：要謙虛、說話要好、不要貪心。被稱為世界上最古老的書。"),
    ("ghazali", 58977, "The Confessions of Al Ghazzali", "安薩里自白", "安薩里（Claud Field 英譯，1909）", "中高級", "伊斯蘭最重要的思想家之一，寫自己怎麼懷疑一切、走過哲學和神學，最後在蘇菲神祕主義找到答案。很短。"),
    ("aristotle-politics", 6762, "Politics", "政治學", "亞里斯多德（Benjamin Jowett 英譯）", "高級", "「人天生是政治的動物」就出自這裡。比較各種政體的優缺點。"),
    ("spinoza-ethics", 3800, "Ethics", "倫理學", "斯賓諾莎（R. H. M. Elwes 英譯）", "高級", "用幾何證明的方式（定義、公理、命題）寫哲學，談神、自然、情感和自由。"),
    ("leviathan", 3207, "Leviathan", "利維坦", "霍布斯（原文就是英文，1651）", "高級", "沒有政府的自然狀態下，人生「孤獨、貧窮、骯髒、野蠻而短暫」，所以人們把權力交給國家。"),
    ("beyond-good-evil", 4363, "Beyond Good and Evil", "善惡的彼岸", "尼采（Helen Zimmern 英譯）", "高級", "尼采挑戰傳統道德的代表作，用很多短短的格言寫成。"),
    ("augustine", 3296, "The Confessions of St. Augustine", "懺悔錄", "奧古斯丁（E. B. Pusey 英譯）", "高級", "西方第一部自傳，寫自己年輕時偷梨子、追求享樂，到後來的信仰轉變；也有一段有名的「時間是什麼」。"),
    ("lucretius", 785, "Of the Nature of Things", "物性論", "盧克萊修（William Ellery Leonard 英譯）", "高級", "兩千年前用長詩寫的原子論：萬物都由微小的原子組成，死亡不用害怕。"),
    ("manifesto", 61, "The Communist Manifesto", "共產黨宣言", "馬克思、恩格斯（Samuel Moore 英譯，1888）", "中高級", "影響二十世紀歷史最大的小冊子之一，開頭是「一個幽靈，共產主義的幽靈，在歐洲遊蕩」。當作歷史文件來讀。"),
    ("montaigne", 3600, "Essays of Michel de Montaigne", "蒙田隨筆集", "蒙田（Charles Cotton 英譯）", "高級", "「隨筆」（essay）這個文體就是蒙田發明的，原意是「嘗試」。談友誼、死亡、教育、食人族……什麼都寫。"),
    ("tao-te-ching-new", 0, "Tao Te Ching: A New Translation", "道德經（App 新譯，附白話）", "老子；英文由本 App 依王弼注自譯", "中高級", "老子五千言。英文是本 App 根據王弼注、河上公注自己翻的（沒有參考有版權的現代譯本），每句附原文和白話解釋，歷代解讀不同的地方加了註。可以跟 Legge 舊譯本（道德經）對照讀。目前翻譯中，會陸續增加。"),
    ("journey-west", 0, "Journey to the West", "西遊記（中文原文＋App 自譯中）", "吳承恩（明代）；英文由本 App 自譯", "中高級", "孫悟空保唐僧到西天取經的神魔小說。先放 100 回中文原文，英文由本 App 一回一回從原文自己翻（不參考有版權的譯本），翻好的回會自動換成中英對照。"),
    ("water-margin", 0, "Water Margin", "水滸傳（中文原文＋App 自譯中）", "施耐庵（元末明初）；英文由本 App 自譯", "中高級", "一百零八條好漢被逼上梁山的故事，武松打虎、林沖夜奔都在這裡。先放中文原文，英文由本 App 從原文自己翻，翻好的回會自動換成中英對照。"),
    ("fengshen", 0, "Investiture of the Gods", "封神演義（中文原文＋App 自譯中）", "許仲琳（明代）；英文由本 App 自譯", "中高級", "商紂王無道、姜子牙輔佐周武王伐紂，哪吒、楊戩等神仙鬥法的神魔小說。先放中文原文，英文之後一回一回自譯。"),
    ("rulin", 0, "The Scholars", "儒林外史（中文原文＋App 自譯中）", "吳敬梓（清代）", "高級", "諷刺科舉讀書人的長篇小說，范進中舉就出自這本。先放中文原文，英文之後自譯。"),
    ("soushenji", 0, "In Search of the Supernatural", "搜神記（中文原文＋App 自譯中）", "干寶（東晉）", "中高級", "東晉的志怪短篇集，收錄神仙、鬼怪、奇聞，很多民間故事的源頭。先放文言原文，英文和白話之後自譯。"),
    ("fusheng", 0, "Six Records of a Floating Life", "浮生六記（中文原文＋App 自譯中）", "沈復（清代）", "中高級", "沈復回憶和妻子芸娘的生活、閒情和旅遊，林語堂稱芸娘是中國文學裡最可愛的女人。先放原文，英文之後自譯。"),
    ("shanhaijing", 0, "Classic of Mountains and Seas", "山海經（中文原文＋App 自譯中）", "作者不詳（先秦至漢）", "高級", "記載各地山川、怪獸、神話的古書，九尾狐、精衛填海、夸父逐日都在裡面。先放原文，英文和白話之後自譯。"),
    ("haoqiu", 0, "The Fortunate Union", "好逑傳（中文原文＋App 自譯中）", "名教中人（清代）", "中高級", "清代才子佳人小說，18 世紀就被譯成歐洲語言、歌德也讀過。先放原文，英文之後自譯。"),
    ("lady-chatterley", 73144, "Lady Chatterley's Lover", "查泰萊夫人的情人（18+）", "D. H. Lawrence（1928）", "中高級", "英國貴族夫人和獵場看守人的愛情，1928 年出版後因為露骨的性描寫在英美被禁了三十年；也寫階級和工業社會。成人讀物。"),
    ("kama-sutra", 27827, "The Kama Sutra of Vatsyayana", "愛經（18+）", "Vatsyayana（Richard Burton 等英譯，1883）", "高級", "古印度談愛情、婚姻、性與生活藝術的經典，19 世紀 Burton 的英譯讓它在西方出名。成人讀物。"),
    ("bijoux-indiscrets", 54672, "The Indiscreet Jewels", "八卦珠寶（18+）", "Denis Diderot（1748，18 世紀英譯）", "高級", "法國啟蒙思想家狄德羅的諷刺小說：蘇丹得到一枚能讓女人「說出祕密」的魔戒，藉此諷刺路易十五的宮廷。成人讀物。"),
    ('middlemarch', 145, 'Middlemarch', '米德鎮的春天', 'George Eliot（1871）', '高級', '英國小鎮裡幾段婚姻和理想的故事，常被選為最偉大的英文小說之一。'),
    ('room-view', 2641, 'A Room with a View', '窗外有藍天', 'E. M. Forster（1908）', '中級', '英國女孩到義大利旅行，在保守禮教和真心之間做選擇。'),
    ('tom-jones', 6593, 'The History of Tom Jones, a Foundling', '湯姆・瓊斯', 'Henry Fielding（1749）', '高級', '棄嬰湯姆在 18 世紀英國一路闖蕩的幽默長篇，英國小說的開山之作。'),
    ('ulysses', 4300, 'Ulysses', '尤利西斯', 'James Joyce（1922）', '高級', '都柏林一天裡的三個人，用意識流寫成的現代主義代表作，很難讀但很有名。'),
    ('blue-castle', 67979, 'The Blue Castle', '藍色城堡', 'L. M. Montgomery（1926）', '中級', '《清秀佳人》作者寫給大人的小說：29 歲被家人管得死死的女孩，決定活出自己。'),
    ('enchanted-april', 16389, 'The Enchanted April', '迷人的四月', 'Elizabeth von Arnim（1922）', '中級', '四個英國女人租下義大利海邊的城堡度假，一個月改變了她們。'),
    ('cranford', 394, 'Cranford', '克蘭弗德', 'Elizabeth Gaskell（1853）', '中級', '英國小鎮上一群單身女士的日常，溫馨又好笑。'),
    ('twenty-years', 1259, 'Twenty Years After', '二十年後', 'Alexandre Dumas（1845）', '中高級', '《三劍客》續集：二十年後四個火槍手再度聯手。'),
    ('yellow-wallpaper', 1952, 'The Yellow Wallpaper', '黃色壁紙', 'Charlotte Perkins Gilman（1892）', '中級', '被要求「休養」關在房間裡的女人，慢慢被壁紙逼瘋；女性主義經典短篇。'),
    ('humphry-clinker', 2160, 'The Expedition of Humphry Clinker', '漢弗萊・克林克', 'Tobias Smollett（1771）', '高級', '一家人遊英國的書信體小說，諷刺 18 世紀社會。'),
    ('modest-proposal', 1080, 'A Modest Proposal', '一個小小的建議', 'Jonathan Swift（1729）', '中高級', '用正經口吻「建議」窮人把小孩賣去當食物，史上最有名的諷刺文章。'),
    ('chekhov-stories', 57333, 'Short Stories by Chekhov', '契訶夫短篇集', 'Anton Chekhov（Constance Garnett 等英譯）', '中高級', '俄國短篇小說大師的作品合集，寫小人物的悲喜。'),
    ('zarathustra', 1998, 'Thus Spake Zarathustra', '查拉圖斯特拉如是說', 'Friedrich Nietzsche（Thomas Common 英譯）', '高級', '尼采用寓言和詩的形式談「超人」和價值重估。'),
    ('sense-sensibility', 161, 'Sense and Sensibility', '理性與感性', 'Jane Austen（1811）', '中高級', '理性的姊姊和感性的妹妹，各自面對愛情和現實。'),
    ('gift-magi', 7256, 'The Gift of the Magi', '聖誕禮物', 'O. Henry（1905）', '初中級', '窮夫妻各自賣掉最珍貴的東西，為對方買聖誕禮物；結局出人意料。'),
    ('persuasion', 105, 'Persuasion', '勸導', 'Jane Austen（1817）', '中高級', '八年前被勸退婚的安妮，再遇當年的戀人。奧斯汀最後一部完成的小說。'),
    ('king-yellow', 8492, 'The King in Yellow', '黃衣之王', 'Robert W. Chambers（1895）', '中高級', '圍繞一部讀了會發瘋的劇本的怪奇短篇集，影響了後來的恐怖小說。'),
    ('bleak-house', 1023, 'Bleak House', '荒涼山莊', 'Charles Dickens（1853）', '高級', '一樁拖了幾十年的遺產官司，牽動倫敦各階層的人；狄更斯諷刺司法的巨作。'),
    ('white-nights', 36034, 'White Nights and Other Stories', '白夜及其他故事', 'Fyodor Dostoyevsky（Constance Garnett 英譯）', '中高級', '聖彼得堡白夜裡，孤獨的夢想家遇見一個女孩；杜斯妥也夫斯基的短篇合集。'),
    ('study-scarlet', 244, 'A Study in Scarlet', '血字的研究', 'Arthur Conan Doyle（1887）', '中級', '福爾摩斯第一次登場、和華生相識的案子。'),
    ('copperfield', 766, 'David Copperfield', '塊肉餘生記', 'Charles Dickens（1850）', '中高級', '狄更斯最有自傳色彩的小說，孤兒大衛的成長故事。'),
    ('josephus-antiquities', 2848, 'Antiquities of the Jews', '猶太古史', 'Flavius Josephus（William Whiston 英譯）', '高級', '一世紀猶太史家寫的猶太民族歷史，從創世寫到羅馬時代。'),
    ('poe-works-2', 2148, 'The Works of Edgar Allan Poe, Volume 2', '愛倫・坡作品集（二）', 'Edgar Allan Poe', '中高級', '收錄〈黑貓〉〈厄舍府的崩塌〉等恐怖與推理短篇。'),
    ('hongloumeng-cn', 0, 'Dream of the Red Chamber (Chinese)', '紅樓夢（中文原文）', '曹雪芹、高鶚（清代）', '高級', '賈寶玉、林黛玉和賈府的興衰。英文前 56 回可讀 Joly 譯本，這裡是 120 回中文原文，57 回之後由 App 自譯。'),
    ('sanguo-cn', 0, 'Romance of the Three Kingdoms (Chinese)', '三國演義（中文原文）', '羅貫中（明代）', '中高級', '桃園結義到三國歸晉。前半部有 Brewitt-Taylor 英譯，這裡是 120 回中文原文。'),
    ('liaozhai-cn', 0, 'Strange Tales from a Chinese Studio (Chinese)', '聊齋志異（中文原文）', '蒲松齡（清代）', '高級', '狐仙、鬼魂、書生的文言短篇，倩女幽魂就出自這裡。'),
    ('shiji-cn', 0, 'Records of the Grand Historian', '史記（中文原文）', '司馬遷（漢代）', '高級', '中國第一部紀傳體通史，項羽本紀、刺客列傳都在這裡。'),
    ('jingshi', 0, 'Stories to Caution the World', '警世通言（中文原文）', '馮夢龍（明代）', '中高級', '明代白話短篇小說集，白蛇傳最早的版本就在這裡。'),
    ('zibuyu', 0, 'What the Master Would Not Discuss', '子不語（中文原文）', '袁枚（清代）', '中高級', '清代志怪筆記，書名取自「子不語怪力亂神」。'),
    ('jingu', 0, 'Wonders Old and New', '今古奇觀（中文原文）', '抱甕老人（明代）', '中高級', '從三言二拍精選的四十篇白話小說。'),
    ('shijing-cn', 0, 'Book of Songs (Chinese)', '詩經（中文原文）', '先秦', '高級', '中國最早的詩歌總集，關關雎鳩就是第一首。'),
    ('jinghuayuan', 0, 'Flowers in the Mirror', '鏡花緣（中文原文）', '李汝珍（清代）', '中高級', '遊歷君子國、女兒國等奇異國度的小說。'),
    ('laocan', 0, 'The Travels of Lao Can', '老殘遊記（中文原文）', '劉鶚（清末）', '中高級', '走方郎中老殘遊歷山東，寫清末官場和社會。'),
    ('xingshi', 0, 'Stories to Awaken the World', '醒世恆言（中文原文）', '馮夢龍（明代）', '中高級', '三言之一，明代白話短篇小說集。'),
    ('yushi', 0, 'Stories Old and New', '喻世明言（中文原文）', '馮夢龍（明代）', '中高級', '三言之一，明代白話短篇小說集。'),
    ('suitang', 0, 'Romance of Sui and Tang', '隋唐演義（中文原文）', '褚人穫（清代）', '中高級', '從隋朝到唐玄宗的英雄傳奇，秦瓊、程咬金都在這裡。'),
    ('yuewei', 0, 'Notes from the Thatched Hut', '閱微草堂筆記（中文原文）', '紀昀（清代）', '高級', '紀曉嵐寫的志怪筆記。'),
    ('dongzhou', 0, 'Chronicles of the Eastern Zhou Kingdoms', '東周列國志（中文原文）', '馮夢龍、蔡元放（明清）', '中高級', '春秋戰國五百年的歷史演義。'),
    ('xuxiake', 0, 'Travel Diaries of Xu Xiake', '徐霞客遊記（中文原文）', '徐霞客（明代）', '高級', '明代旅行家走遍中國的遊記。'),
    ('shishuo', 0, 'A New Account of Tales of the World', '世說新語（中文原文）', '劉義慶（南朝宋）', '高級', '魏晉名士的言行軼事，很多成語出自這裡。'),
    ('guwen', 0, 'Finest Ancient Prose', '古文觀止（中文原文）', '吳楚材、吳調侯編（清代）', '高級', '從先秦到明代的古文名篇選，出師表、桃花源記都在這裡。'),
    ('paian1', 0, 'Slapping the Table in Amazement', '初刻拍案驚奇（中文原文）', '凌濛初（明代）', '中高級', '二拍之一，明代白話短篇小說集。'),
    ('ershinian', 0, 'Strange Events Witnessed in Twenty Years', '二十年目睹之怪現狀（中文原文）', '吳趼人（清末）', '中高級', '清末四大譴責小說之一。'),
    ('sanxia', 0, 'The Three Heroes and Five Gallants', '三俠五義（中文原文）', '石玉崑（清代）', '中級', '包公和俠客們的故事，七俠五義的原型。'),
    ('ernv', 0, 'Tale of Heroic Sons and Daughters', '兒女英雄傳（中文原文）', '文康（清代）', '中級', '俠女十三妹的故事，用北京話寫成。'),
    ('tiangong', 0, 'The Exploitation of the Works of Nature', '天工開物（中文原文）', '宋應星（明代）', '高級', '明代的農業、手工業技術百科。'),
    ('caigentan', 0, 'Vegetable Roots Discourse', '菜根譚（中文原文）', '洪應明（明代）', '中高級', '談修身處世的格言集。'),
    ('mudanting', 0, 'The Peony Pavilion', '牡丹亭（中文原文）', '湯顯祖（明代）', '高級', '杜麗娘為情而死、又為情復生的崑曲名劇。'),
    ('xixiang', 0, 'Romance of the Western Chamber', '西廂記（中文原文）', '王實甫（元代）', '高級', '張生和崔鶯鶯的愛情，元雜劇代表作。'),
    ('libai', 0, 'Collected Works of Li Bai', '李太白集（中文原文）', '李白（唐代）', '高級', '詩仙李白的詩文集。'),
    ('renjian', 0, 'Poetic Remarks in the Human World', '人間詞話（中文原文）', '王國維（清末民初）', '高級', '談詞的境界，「人生三境界」就出自這裡。'),
    ('mengxi', 0, 'Dream Pool Essays', '夢溪筆談（中文原文）', '沈括（宋代）', '高級', '宋代科學家的筆記，記載活字印刷、指南針等。'),
    ('taoan', 0, "Dream Memories of Tao'an", '陶庵夢憶（中文原文）', '張岱（明末清初）', '高級', '明末文人回憶繁華往事的小品文。'),
    ('shuotang', 0, 'Tales of the Tang', '說唐（中文原文）', '鴛湖漁叟（清代）', '中級', '隋末瓦崗寨英雄和唐朝開國的故事。'),
    ('doupeng', 0, 'Idle Talk Under the Bean Arbor', '豆棚閒話（中文原文）', '艾衲居士（清代）', '中高級', '夏天在豆棚下輪流講故事的短篇集。'),
    ('yijing-cn', 0, 'Book of Changes (Chinese)', '易經（中文原文）', '先秦', '高級', '六十四卦的占卜和哲學經典。'),
    ('nahan', 0, 'Call to Arms', '吶喊（中文原文）', '魯迅（1923）', '中高級', '狂人日記、孔乙己、阿Q正傳都收在這本小說集。'),
    ('zhaohua', 0, 'Dawn Blossoms Plucked at Dusk', '朝花夕拾（中文原文）', '魯迅（1928）', '中高級', '魯迅回憶童年和青年的散文集。'),
    ('panghuang', 0, 'Wandering', '徬徨（中文原文）', '魯迅（1926）', '中高級', '魯迅第二本小說集，收祝福、孔乙己之後的作品。'),
    ('yecao', 0, 'Wild Grass', '野草（中文原文）', '魯迅（1927）', '高級', '魯迅的散文詩集。'),
    ('jinpingmei', 0, 'The Plum in the Golden Vase', '金瓶梅（中文原文，18+）', '蘭陵笑笑生（明代）', '高級', '從水滸傳西門慶、潘金蓮的故事延伸，寫明代市井和家族的腐敗；有大量露骨的性描寫。先放中文原文，英文排在自譯清單最後（露骨段落英文只概述）。'),
    ('roupu', 0, 'The Carnal Prayer Mat', '肉蒲團（中文原文，18+）', '李漁（清代）', '高級', '明清艷情小說的代表作，有大量露骨的性描寫，最後以勸戒作結。先放中文原文，英文排在自譯清單最後（露骨段落英文只概述）。'),
    ("venus-furs", 6852, "Venus in Furs", "穿裘皮的維納斯（18+）", "Leopold von Sacher-Masoch（1870；Fernanda Savage 英譯 1921）", "中高級", "男主角甘願成為女人的奴隸，「受虐狂」（masochism）一詞就是從作者的名字來的。成人讀物。"),
    ("white-snake", 0, "Lady White Is Sealed Forever Under Leifeng Pagoda", "白蛇傳：白娘子永鎮雷峰塔（App 自譯）", "馮夢龍《警世通言》卷二十八（明代）；英文由本 App 自譯", "中高級", "白蛇傳最早的完整版本。英文是本 App 自己從原文翻的（沒有參考有版權的現代譯本），中文欄就是馮夢龍的原文，可以中英對照讀。"),
    ('plutarch', 674, "Plutarch's Lives", '希臘羅馬名人傳', '普魯塔克（Dryden 譯本，A. H. Clough 修訂）', '高級', '把希臘和羅馬的名人兩兩配對比較：亞歷山大對凱撒、狄摩西尼對西塞羅。莎士比亞寫《凱撒大帝》就是參考這本。'),
    ('gallic-war', 10657, '"De Bello Gallico" and Other Commentaries (The Gallic Wars)', '高盧戰記', '凱撒（W. A. McDevitte、W. S. Bohn 英譯）', '高級', '凱撒自己寫的征戰紀錄，用第三人稱稱呼自己，開頭「全高盧分成三部分」是拉丁文課最有名的句子。'),
    ('thucydides', 7142, 'The History of the Peloponnesian War', '伯羅奔尼撒戰爭史', '修昔底德（Richard Crawley 英譯）', '高級', '雅典和斯巴達的大戰，伯里克利的〈國殤演說〉就在第二卷。被稱為第一部用證據寫的歷史。'),
    ('origin-species', 1228, 'On the Origin of Species', '物種起源', '達爾文（1859 年第一版，原文就是英文）', '高級', '提出「天擇」的書，寫給一般讀者看，例子從鴿子、狗到加拉巴哥群島的鳥。'),
    ('candle', 14474, 'The Chemical History of a Candle', '蠟燭的化學史', '法拉第（1861 年聖誕節給孩子的演講）', '中高級', '電磁學大師法拉第用一根蠟燭講火、空氣、水和呼吸，六場演講都是講給青少年聽的，很好讀。'),
    ("art-of-war", 132, "The Art of War", "孫子兵法（英譯）", "Sun Tzu（Lionel Giles 英譯，1910）", "中高級", "全世界商學院、軍校都在讀的兵書，英文版很多句子被拿來講商業和人生策略。"),
    ("bushido", 12096, "Bushido: The Soul of Japan", "武士道", "新渡戶稻造（原文就是英文，1900）", "中高級", "日本教育家新渡戶稻造用英文向西方人介紹武士道精神，他也是舊版五千日圓鈔票上的人。"),
    ("book-of-tea", 769, "The Book of Tea", "茶之書", "岡倉天心（原文就是英文，1906）", "中高級", "用英文寫給西方人看的東方美學經典，從一杯茶談到藝術和人生，篇幅短。"),
    ("gitanjali", 7164, "Gitanjali (Song Offerings)", "吉檀迦利：泰戈爾詩集", "Rabindranath Tagore（作者自己英譯）", "中級", "印度詩人泰戈爾靠這本詩集成為第一個拿到諾貝爾文學獎的亞洲人，一首一首短短的散文詩。"),
    ("pankhurst", 34856, "My Own Story", "潘克斯特自傳：我的故事", "Emmeline Pankhurst（1914）", "中高級", "英國女性參政權運動領袖寫自己怎麼帶領女性爭取投票權：請願、遊行、坐牢、絕食。"),
    # ---- 神話與傳說（各國）----
    ("heroes", 677, "The Heroes, or Greek Fairy Tales", "希臘英雄傳：柏修斯、傑森、忒修斯", "Charles Kingsley（1856）", "初中級", "🇬🇷 希臘神話三大英雄：砍下梅杜莎頭顱的柏修斯、坐阿爾戈號找金羊毛的傑森、走出迷宮殺死牛頭人的忒修斯。寫給孩子看的版本，很好讀。"),
    ("odyssey", 1727, "The Odyssey", "奧德賽", "荷馬（Samuel Butler 散文英譯，1900）", "中高級", "西方文學的源頭之一：奧德修斯打完特洛伊戰爭，花十年漂流回家。Butler 用散文翻，比詩體好讀很多。"),
    ("iliad", 2199, "The Iliad", "伊里亞德", "荷馬（Samuel Butler 散文英譯，1898）", "高級", "特洛伊戰爭的故事：阿基里斯的憤怒、木馬之前的十年攻城。很多英文成語（Achilles' heel、Trojan horse）都跟它有關。"),
    ("norse", 28497, "Myths of the Norsemen", "北歐神話", "H. A. Guerber（1908）", "中高級", "🇳🇴 奧丁、索爾、洛基、世界樹和諸神黃昏。漫威的雷神索爾就是從這裡來的。"),
    ("robin-hood", 10148, "The Merry Adventures of Robin Hood", "羅賓漢", "Howard Pyle（1883）", "中級", "🇬🇧 劫富濟貧的俠盜羅賓漢和他的夥伴，在雪伍德森林跟諾丁漢郡長鬥智。"),
    ("king-arthur", 60184, "The Story of King Arthur and His Knights", "亞瑟王與圓桌武士", "Howard Pyle（1903）", "中高級", "🇬🇧 拔出石中劍的少年亞瑟、魔法師梅林、湖中仙女和王者之劍，以及圓桌武士的故事。"),
    ("arabian", 128, "The Arabian Nights Entertainments", "一千零一夜（天方夜譚）", "Andrew Lang 編（1898）", "中級", "🇸🇦 雪赫拉莎德每晚說一個故事來保住性命：阿拉丁神燈、阿里巴巴與四十大盜、辛巴達航海記。"),
    ("india-tales", 7128, "Indian Fairy Tales", "印度童話", "Joseph Jacobs 編（1892）", "初中級", "🇮🇳 來自佛陀本生故事和古印度寓言的 29 個短篇，很多是世界上最古老的童話。"),
    ("china-myths", 15250, "Myths and Legends of China", "中國神話與傳說", "E. T. C. Werner（1922）", "中高級", "🇨🇳 盤古開天、八仙、龍王、雷公、孫悟空……英國外交官寫給西方人看的中國神話大全，可以學到怎麼用英文介紹自己的文化。"),
    ("japan-tales", 4018, "Japanese Fairy Tales", "日本民間故事", "Yei Theodora Ozaki（1908）", "初級", "🇯🇵 桃太郎、浦島太郎、輝夜姬、舌切雀……句子簡單，最適合先讀。"),
    ("au-legends", 3833, "Australian Legendary Tales", "澳洲原住民傳說", "K. Langloh Parker 收集（1896）", "初中級", "🇦🇺 新南威爾斯原住民講給孩子聽的動物故事：鴯鶓、笑翠鳥、袋鼠怎麼變成今天的樣子。由十九世紀的白人移民記錄，用字和觀點帶有當時的時代色彩。"),
    ("west-africa", 66923, "West African Folk-Tales", "西非民間故事", "W. H. Barker、Cecilia Sinclair（1917）", "初級", "🇬🇭 聰明又愛耍詐的蜘蛛阿南西的故事，來自今天的迦納一帶，簡單好讀。"),
    ("sioux", 338, "Old Indian Legends", "美洲原住民傳說", "Zitkala-Sa（1901）", "初級", "🇺🇸 蘇族原住民作家紀錄的傳說，主角多是愛搗蛋的蜘蛛精伊克托米，很短、很簡單。"),
    ("treasure-island", 120, "Treasure Island", "金銀島", "Robert Louis Stevenson", "中高級", "少年吉姆拿到藏寶圖，跟一群海盜出海找寶藏。"),
    ("hazlitt-table", 3020, "Table Talk: Essays on Men and Manners", "席間閒談：論人與世態", "William Hazlitt", "高級", "英國散文家哈茲里特 1821 年的隨筆集，談獨處的樂趣、天才與常識、怎麼看畫，觀察犀利又帶點脾氣。"),
    ("virginibus", 386, "Virginibus Puerisque, and Other Papers", "給少男少女：史蒂文生隨筆", "Robert Louis Stevenson", "中高級", "《金銀島》作者史蒂文生的隨筆，談婚姻、青春、閒散的好處、走路旅行，文字輕快幽默。"),
    ("tremendous-trifles", 8092, "Tremendous Trifles", "了不起的小事", "G. K. Chesterton", "中高級", "切斯特頓從日常小事寫出大道理：一支粉筆、一趟火車、一頂被風吹走的帽子，每篇只有幾頁。"),
    ("mitford-japan", 13015, "Tales of Old Japan", "古日本物語", "A. B. Mitford", "中高級", "英國外交官米特福 1871 年整理的日本故事：四十七浪人、武士切腹、狐狸妖怪和民間傳說，是西方認識日本的早期經典。"),
    ("hindu-lit", 13268, "Hindu Literature: The Book of Good Counsels, Nala and Damayanti, and more", "印度文學選：嘉言集、那羅與達摩衍蒂等", "Edwin Arnold 等英譯", "中高級", "收錄印度寓言集《嘉言集》（Hitopadesa）的動物故事、《摩訶婆羅多》裡那羅與達摩衍蒂的愛情故事，以及《羅摩衍那》選段。"),
    ("huygens-light", 14725, "Treatise on Light", "光論", "Christiaan Huygens（Silvanus P. Thompson 英譯）", "高級", "荷蘭科學家惠更斯 1690 年的經典：用「光是波」解釋反射和折射，現代光學的起點之一。"),
    ("gospel-buddha", 35895, "The Gospel of Buddha", "佛陀的福音", "Paul Carus（編）", "中級", "1894 年保羅・卡魯斯從多部佛經整理改寫的佛陀生平和教法，用平易的英文寫成，是很多西方人認識佛教的入門書。"),
    ("kant-pure-reason", 4280, "The Critique of Pure Reason", "純粹理性批判", "Immanuel Kant（J. M. D. Meiklejohn 英譯）", "高級", "康德最重要的著作：人能知道什麼？知識有多少來自經驗、多少來自心靈本身的結構？西方哲學的分水嶺。"),
    ("tractatus", 0, "Tractatus Logico-Philosophicus", "邏輯哲學論", "Ludwig Wittgenstein（C. K. Ogden、F. P. Ramsey 英譯；wittgensteinproject.org）", "高級", "維根斯坦用一條一條編號的短句談語言、邏輯和世界的界限，最後一句「凡不可說的，就應該保持沉默」很有名。"),
    ("aston-shinto", 46038, "Shinto (The Way of the Gods)", "神道：諸神之道", "W. G. Aston", "中高級", "英國日本學家阿斯頓 1905 年介紹日本神道的神話、神祇、祭祀和淨化儀式，引用大量古事記、日本書紀的內容。"),
    ("just-so", 2781, "Just So Stories", "原來如此的故事", "Rudyard Kipling", "初中級", "吉卜林寫給女兒的床邊故事：大象的鼻子為什麼這麼長、豹的斑點從哪裡來、駱駝的駝峰怎麼來的。句子有節奏，很適合唸出聲。"),
    ("five-children", 778, "Five Children and It", "五個孩子和沙精", "E. Nesbit", "中級", "五個兄弟姊妹在沙坑挖到一隻脾氣古怪的沙精，每天可以許一個願望，但願望總是出包。英國兒童奇幻小說的經典。"),
    ("saki-beasts", 269, "Beasts and Super-Beasts", "薩基短篇集：野獸與超級野獸", "Saki（H. H. Munro）", "中高級", "英國短篇高手薩基的故事集，愛用動物和上流社會開玩笑，結局常常出人意料，篇篇很短。"),
    ("fathers-sons", 47935, "Fathers and Sons", "父與子", "Ivan Turgenev（C. J. Hogarth 英譯）", "中高級", "俄國作家屠格涅夫寫兩代人的衝突：年輕的「虛無主義者」巴扎羅夫什麼都不相信，跟老一輩處處對立。"),
    ("marco-polo", 10636, "The Travels of Marco Polo, Volume 1", "馬可波羅遊記（第一冊）", "Marco Polo（Henry Yule 英譯，Henri Cordier 修訂）", "中高級", "十三世紀威尼斯商人口述的東方見聞：絲路、元朝的大都、忽必烈的宮廷。譯者加了很多註解，可以只讀正文。"),
    ("northanger", 121, "Northanger Abbey", "諾桑覺寺", "Jane Austen（1817）", "中高級", "愛看哥德式恐怖小說的少女凱瑟琳到巴斯社交，又被請到古老的諾桑覺寺作客，滿腦子幻想鬧出不少笑話。奧斯汀拿當時流行小說開玩笑的輕快作品。"),
    ("mansfield", 141, "Mansfield Park", "曼斯菲爾德莊園", "Jane Austen（1814）", "高級", "寄人籬下的芬妮在富有的姨父家長大，安靜卻有原則，看著表兄姊和新來的克勞福德兄妹談戀愛、演戲、犯錯。"),
    ("sign-four", 2097, "The Sign of the Four", "四簽名", "Arthur Conan Doyle（1890）", "中級", "福爾摩斯第二部長篇：一位小姐每年收到一顆珍珠，牽出印度寶藏、獨腳人和泰晤士河上的追逐，華生也在這本遇到未來的妻子。"),
    ("moonstone", 155, "The Moonstone", "月光石", "Wilkie Collins（1868）", "中高級", "從印度廟裡被搶來的大鑽石在生日宴後失竊，幾個人輪流說出自己看到的經過。常被稱為英文第一部長篇偵探小說。"),
    ("three-men-boat", 308, "Three Men in a Boat (To Say Nothing of the Dog)", "三人同舟（狗不算在內）", "Jerome K. Jerome（1889）", "中級", "三個自以為生病的倫敦青年帶著一隻狗划船遊泰晤士河，一路搭帳篷、煮飯、迷路都出狀況。英國幽默文學的經典。"),
    ("white-fang", 910, "White Fang", "白牙", "Jack London（1906）", "中級", "《野性的呼喚》的反方向：一隻帶狼血的小狗在北國荒野長大，經歷飢餓、鬥狗和虐待，最後被善良的主人慢慢馴服。"),
    ("little-princess", 146, "A Little Princess", "小公主", "Frances Hodgson Burnett（1905）", "初中級", "富家女莎拉在倫敦寄宿學校被當成公主，父親過世後一夕變成閣樓上的女僕，卻始終用想像力和善良撐下去。"),
    ("ivanhoe", 82, "Ivanhoe", "撒克遜英雄傳（艾凡赫）", "Walter Scott（1819）", "高級", "十二世紀英格蘭，撒克遜騎士艾凡赫從十字軍回來，捲入比武大會、圍城和獅心王理查的歸來，羅賓漢也登場。"),
    ("woman-white", 583, "The Woman in White", "白衣女人", "Wilkie Collins（1860）", "高級", "繪畫老師深夜在路上遇到一個穿白衣、剛從瘋人院逃出的女子，從此捲進一樁換身分、奪家產的陰謀。維多利亞時代懸疑小說的代表作。"),
    ("pollyanna", 1450, "Pollyanna", "少女波麗安娜", "Eleanor H. Porter（1913）", "初中級", "孤女波麗安娜搬去和嚴厲的姨媽住，用父親教她的「開心遊戲」在每件事裡找值得高興的地方，慢慢改變了整個小鎮。"),
    ("kidnapped", 421, "Kidnapped", "綁架（誘拐）", "Robert Louis Stevenson（1886）", "中高級", "十七歲的大衛被貪心的叔叔賣上船，逃到蘇格蘭高地，跟流亡的艾倫一起躲避追捕。《金銀島》作者的冒險小說。"),
    ("zenda", 95, "The Prisoner of Zenda", "古堡藏龍（曾達的囚徒）", "Anthony Hope（1894）", "中級", "英國紳士長得跟小國國王一模一樣，國王被綁架後，他只好假扮國王上場加冕，還愛上了公主。"),
    ("silas-marner", 550, "Silas Marner", "織工馬南傳", "George Eliot（1861）", "中高級", "被誣陷、孤獨守著金幣的織工，金子被偷後，一個小女孩走進他家，讓他重新回到人群。篇幅不長的經典。"),
    ("north-south", 4276, "North and South", "北與南", "Elizabeth Gaskell（1855）", "高級", "南英格蘭牧師的女兒搬到北方工業城，跟工廠老闆桑頓從互看不順眼到相知，也寫出工人罷工和貧富對立。"),
    ("scarlet-pimpernel", 60, "The Scarlet Pimpernel", "紅花俠", "Baroness Orczy（1905）", "中級", "法國大革命恐怖時期，神秘的「紅花俠」一次次把貴族救出斷頭台，他平常卻是倫敦社交圈裡看起來最無用的紈褲子弟。"),
    ("last-mohicans", 940, "The Last of the Mohicans", "最後的摩希根人", "James Fenimore Cooper（1826）", "高級", "英法在北美打仗的年代，獵人鷹眼和摩希根父子護送兩姊妹穿越森林，一路遭遇伏擊和追殺。"),
    ("hard-times", 786, "Hard Times", "艱難時世", "Charles Dickens（1854）", "中高級", "工業城裡只講「事實」的校長和工廠主，把孩子教成只會計算的人。狄更斯篇幅最短的長篇，批評功利主義。"),
    ("vanity-fair", 599, "Vanity Fair", "浮華世界", "William Makepeace Thackeray（1848）", "高級", "聰明又不擇手段的貝琪和善良的艾蜜莉亞，在拿破崙戰爭時代的英國上流社會一路往上爬、往下掉。副題是「沒有英雄的小說」。"),
    ("anne-avonlea", 47, "Anne of Avonlea", "艾凡里的安妮", "L. M. Montgomery（1909）", "初中級", "《清秀佳人》續集：十六歲的安妮在村裡當老師，照顧一對雙胞胎，還辦了「村莊改進會」。"),
    ("ivan-ilych", 0, "The Death of Ivan Ilych", "伊凡・伊里奇之死", "Leo Tolstoy（Louise、Aylmer Maude 英譯；英文維基文庫）", "中高級", "一個循規蹈矩、事業順利的法官得了怪病，在臨終前才開始問自己這一生到底活得對不對。托爾斯泰的中篇名作。"),
    ("pilgrims-progress", 131, "The Pilgrim's Progress", "天路歷程", "John Bunyan（1678）", "中高級", "基督徒背著重擔離開「毀滅城」，經過灰心沼、浮華市、疑惑堡走向天城。英文影響最大的寓言之一，很多片語從這本來。"),
    ("utopia", 2130, "Utopia", "烏托邦", "Thomas More（Gilbert Burnet 英譯）", "高級", "1516 年摩爾虛構一座沒有私有財產的島國，藉此批評當時的英國社會。「烏托邦」這個字就是從這本書來的。"),
    ("emerson-essays", 2944, "Essays: First Series", "愛默生散文集（第一輯）", "Ralph Waldo Emerson（1841）", "高級", "收錄〈自立〉〈補償〉〈友誼〉〈愛〉等名篇，美國超驗主義的代表作，很多常被引用的英文名言出自這裡。"),
    ("darwin-emotions", 1227, "The Expression of the Emotions in Man and Animals", "人類和動物的表情", "Charles Darwin（1872）", "高級", "達爾文比較人、猴子、狗、貓怎麼表現害怕、生氣、高興和害羞，是研究表情與情緒的先驅著作。"),
    ("hedda-gabler", 4093, "Hedda Gabler", "海達・蓋柏樂", "Henrik Ibsen（Edmund Gosse、William Archer 英譯）", "中高級", "將軍的女兒海達嫁給平庸的學者，度完蜜月回家就覺得人生無聊透頂，開始操弄身邊每一個人。易卜生最有名的劇本之一。"),
    ("ideal-husband", 885, "An Ideal Husband", "理想丈夫", "Oscar Wilde（1895）", "中級", "前途光明的政治家被人拿年輕時出賣內線消息的信勒索，王爾德用一貫的機智對白寫婚姻、名聲和原諒。"),
    ("ancient-mariner", 151, "The Rime of the Ancient Mariner", "古舟子詠", "Samuel Taylor Coleridge（1798）", "中高級", "老水手射死一隻信天翁，整船的人因此遭殃。英國浪漫主義長詩，albatross around one's neck（甩不掉的負擔）就是從這首詩來的。"),
    ("eminent-victorians", 2447, "Eminent Victorians", "維多利亞時代名人傳", "Lytton Strachey（1918）", "高級", "用辛辣幽默的筆法寫南丁格爾、紅衣主教曼寧、教育家阿諾德和戈登將軍四個人，開創了現代傳記的寫法。"),
    ("ovid-art-love", 47677, "Ars Amatoria; or, The Art of Love", "愛的藝術（18+）", "Ovid（Henry T. Riley 英譯，1885）", "高級", "古羅馬詩人奧維德寫給成年男女的戀愛指南：去哪裡認識人、怎麼追求、怎麼維持感情，語氣輕佻幽默，當年還讓他被皇帝流放。"),
    ("ovid-amores", 47676, "The Amores, or Amours", "戀歌（18+）", "Ovid（Henry T. Riley 英譯，1885）", "高級", "奧維德年輕時的情詩集，寫詩人和已婚女子柯琳娜之間的戀情、吃醋和分手，是古羅馬情詩的代表。"),
    ("golden-ass", 1666, "The Golden Asse", "金驢記（18+）", "Apuleius（William Adlington 英譯，1566）", "高級", "羅馬帝國時代的小說：好奇的盧基烏斯想學魔法，卻變成一頭驢，一路被轉賣、目睹各種偷情和荒唐事，書中也收了〈丘比特與賽姬〉。都鐸時代的英譯，莎士比亞讀過。"),
    ("ovid-remedy", 47678, "Remedia Amoris; or, The Remedy of Love", "情傷良方（18+）", "Ovid（Henry T. Riley 英譯，1885）", "高級", "《愛的藝術》的續篇：失戀了怎麼辦？奧維德教成年人怎麼忘掉不該愛的人，半認真半開玩笑。"),
    ("women-in-love", 4240, "Women in Love", "戀愛中的女人（18+）", "D. H. Lawrence（1920）", "高級", "布朗溫姊妹和兩個男人的感情糾葛，大膽寫出性、愛和男性之間的情誼，出版時在美國曾被告上法院要求禁書。《查泰萊夫人的情人》作者的代表作。"),
    ("aeneid", 228, "The Aeneid", "埃涅阿斯紀", "Virgil（John Dryden 英譯）", "高級", "特洛伊城破後，英雄埃涅阿斯帶著族人漂流到義大利，成為羅馬人的祖先。古羅馬最重要的史詩，德萊頓的英雄雙行體譯本。"),
    ("canterbury", 2383, "The Canterbury Tales, and Other Poems", "坎特伯里故事集", "Geoffrey Chaucer", "高級", "一群朝聖者在前往坎特伯里的路上輪流講故事：騎士、磨坊主、巴斯婦人……英國文學之父的代表作（中古英文）。"),
    ("nicomachean", 8438, "The Nicomachean Ethics", "尼各馬可倫理學", "Aristotle（F. H. Peters 英譯）", "高級", "亞里斯多德談什麼是幸福、什麼是美德、為什麼「中庸」最好，以及友誼的種類。西方倫理學最重要的經典之一。"),
    ("hooke-micro", 15491, "Micrographia", "顯微圖譜", "Robert Hooke（1665）", "高級", "虎克用自製顯微鏡觀察跳蚤、蒼蠅眼睛、軟木塞，第一次用「cell（細胞）」這個字。科學革命時代的經典。"),
    ("newton-opticks", 33504, "Opticks", "光學", "Isaac Newton（1704）", "高級", "牛頓用三稜鏡做實驗，說明白光由各種顏色組成，也討論彩虹和光的本質。"),
    ("sojourner", 1674, "Narrative of Sojourner Truth", "索傑納・特魯斯自述", "Sojourner Truth、Olive Gilbert（1850）", "中級", "出生為奴隸的黑人女性逃出主人家，後來成為廢奴和女權運動的演說家。她口述、朋友記錄的一生。"),
    ("grant-memoirs", 4367, "Personal Memoirs of U. S. Grant", "格蘭特回憶錄", "Ulysses S. Grant（1885）", "高級", "美國南北戰爭北軍總司令、後來的總統，臨終前寫下的戰爭回憶，文字簡潔，被認為是最好的軍人回憶錄之一。"),
    ("areopagitica", 608, "Areopagitica", "論出版自由", "John Milton（1644）", "高級", "《失樂園》作者寫給國會的演說，反對出版前審查，是言論與出版自由最早的經典辯護。"),
    ("princess-goblin", 708, "The Princess and the Goblin", "公主與妖精", "George MacDonald（1872）", "初中級", "住在山中城堡的小公主艾琳和礦工男孩柯帝，一起對抗住在地底、想要入侵城堡的妖精。影響了托爾金和 C. S. 路易斯的童話。"),
    ("fauntleroy", 479, "Little Lord Fauntleroy", "小公子", "Frances Hodgson Burnett（1886）", "初中級", "紐約的窮男孩西德里克突然得知自己是英國伯爵的繼承人，搬去英國後，用善良慢慢改變了冷酷的祖父。"),
    ("dolittle", 501, "The Story of Doctor Dolittle", "杜立德醫生的故事", "Hugh Lofting（1920）", "初級", "會說動物語言的杜立德醫生，帶著鸚鵡、小狗、猴子一路坐船到非洲，替生病的猴子治病。"),
    ("blake-songs", 1934, "Songs of Innocence and of Experience", "天真與經驗之歌", "William Blake（1789、1794）", "中級", "布雷克的短詩集，用兒歌般的句子寫天真和人生的黑暗面，〈老虎〉〈羔羊〉都在這裡。"),
    ("prester-john", 611, "Prester John", "祭司王約翰", "John Buchan（1910）", "中級", "蘇格蘭青年到南非當店員，捲入一場以傳說中「祭司王約翰」為號召的起義。《三十九級台階》作者的冒險小說。"),
    ("chekhov-plays", 7986, "Plays by Anton Chekhov, Second Series", "契訶夫劇作集（第二輯）", "Anton Chekhov（Julius West 英譯）", "中高級", "收錄《櫻桃園》《三姊妹》等劇本，寫俄國沒落地主和小城知識分子的失落與等待。"),
    ("book-dead", 0, "The Egyptian Book of the Dead", "埃及亡靈書", "E. A. Wallis Budge 英譯（1895；sacred-texts.com）", "高級", "古埃及放在墓裡、幫助死者通過冥界審判的咒語和讚歌，取自阿尼紙草卷，附布奇的長篇導論：奧西里斯神話、埃及人的神和來世觀。"),
    ("kojiki", 0, "The Kojiki: Records of Ancient Matters", "古事記", "Basil Hall Chamberlain 英譯（1882；sacred-texts.com）", "高級", "日本最古老的史書（712 年）：伊邪那岐、伊邪那美創造日本，天照大神、須佐之男、八岐大蛇，一直寫到歷代天皇。"),
    ("engels-utopian", 0, "Socialism: Utopian and Scientific", "社會主義從空想到科學的發展", "Friedrich Engels（Edward Aveling 英譯，1892；marxists.org）", "高級", "恩格斯簡要介紹聖西門、傅立葉、歐文的空想社會主義，再說明他和馬克思的唯物史觀，是最常被拿來入門的社會主義經典。"),
    ("madding", 107, "Far from the Madding Crowd", "遠離塵囂", "Thomas Hardy（1874）", "中高級", "獨立的女農場主人芭絲希芭，在忠厚的牧羊人、沉穩的鄰居和輕浮的軍官三個追求者之間做選擇。哈代筆下的英國鄉村。"),
    ("casterbridge", 143, "The Mayor of Casterbridge", "卡斯特橋市長", "Thomas Hardy（1886）", "高級", "年輕的打草工喝醉酒把妻女賣給陌生水手，二十年後他成了小城市長，過去卻一件件找上門。"),
    ("turn-screw", 209, "The Turn of the Screw", "碧廬冤孽（螺絲在擰緊）", "Henry James（1898）", "高級", "年輕女家庭教師到鄉間大宅照顧兩個孩子，開始看見死去的前任僕人出現。到底是鬼，還是她的幻想？英文最有名的鬼故事之一。"),
    ("portrait-lady", 2833, "The Portrait of a Lady", "仕女圖", "Henry James（1881）", "高級", "美國女孩伊莎貝兒繼承一大筆遺產到歐洲，想自由選擇自己的人生，卻走進一場精心安排的婚姻。"),
    ("ethan-frome", 4517, "Ethan Frome", "伊坦・弗洛美", "Edith Wharton（1911）", "中級", "新英格蘭冰天雪地的小鎮，貧窮的農夫被病弱的妻子綁住，愛上了來幫忙的表妹。篇幅很短的悲劇。"),
    ("my-antonia", 242, "My Ántonia", "我的安東妮亞", "Willa Cather（1918）", "中級", "從波希米亞移民到美國大草原的女孩安東妮亞，跟敘事者一起長大、吃苦、成家。寫拓荒時代的移民生活。"),
    ("jungle", 140, "The Jungle", "屠場", "Upton Sinclair（1906）", "中高級", "立陶宛移民一家到芝加哥肉品工廠打工，遇到剝削、工傷和貧窮。出版後震驚美國，促成食品安全法。"),
    ("red-badge", 73, "The Red Badge of Courage", "紅色英勇勳章", "Stephen Crane（1895）", "中級", "南北戰爭中第一次上戰場的年輕士兵，害怕到臨陣脫逃，後來想證明自己的勇氣。寫戰場心理的經典。"),
    ("hiawatha", 19, "The Song of Hiawatha", "海華沙之歌", "Henry Wadsworth Longfellow（1855）", "中級", "朗費羅根據北美原住民傳說寫成的長詩，講英雄海華沙的成長、愛情和族人的命運，節奏很好唸。"),
    ("subjection-women", 27083, "The Subjection of Women", "婦女的屈從地位", "John Stuart Mill（1869）", "高級", "彌爾主張男女在法律上應該完全平等，女性應該有投票權、受教育和工作的權利。早期女權思想的經典。"),
    ("civil-disobedience", 71, "On the Duty of Civil Disobedience", "公民不服從", "Henry David Thoreau（1849）", "中高級", "梭羅因為拒繳支持奴隸制和戰爭的稅而坐牢，寫下這篇文章主張良心高於法律，影響了甘地和金恩。"),
    ("varieties", 621, "The Varieties of Religious Experience", "宗教經驗之種種", "William James（1902）", "高級", "心理學家威廉・詹姆斯用大量真實的自述，分析人們的皈依、神祕經驗和聖徒性格，從心理學角度看宗教。"),
    ("kim", 2226, "Kim", "基姆", "Rudyard Kipling（1901）", "中高級", "在拉合爾街頭長大的孤兒基姆，跟著西藏喇嘛一路尋找聖河，同時被捲進英俄在中亞的諜報戰。吉卜林寫印度的代表作。"),
    ("king-solomon", 2166, "King Solomon's Mines", "所羅門王的寶藏", "H. Rider Haggard（1885）", "中級", "獵人夸特曼帶著兩個英國人深入非洲內陸，尋找傳說中所羅門王的鑽石礦，捲入一場王位之爭。"),
    ("flowers-evil", 36098, "The Flowers of Evil", "惡之華（18+）", "Charles Baudelaire（Cyril Scott 英譯，1909）", "高級", "波特萊爾寫巴黎的頹廢、慾望、憂鬱和死亡的詩集，1857 年出版時因為「傷風敗俗」被法院判刪去幾首詩。"),
    ("hadji-murad", 0, "Hadji Murád", "哈吉・穆拉特", "Leo Tolstoy（Louise、Aylmer Maude 英譯；ccel.org）", "中高級", "托爾斯泰最後的小說：高加索山區的戰將哈吉・穆拉特背叛伊瑪目沙米爾投靠俄軍，卻在兩邊都不被信任。寫戰爭和帝國的殘酷。"),
    ("poetic-edda", 0, "The Poetic Edda", "詩體埃達", "Henry Adams Bellows 英譯（1923；sacred-texts.com）", "高級", "北歐神話最重要的古詩集：女先知預言世界的開始和諸神黃昏、奧丁的箴言〈高人的話〉、索爾找回神鎚，還有英雄齊格飛的故事。"),
    ("nihongi", 0, "Nihongi: Chronicles of Japan", "日本書紀", "W. G. Aston 英譯（1896；sacred-texts.com）", "高級", "720 年完成的日本第一部正史，從神代寫到持統天皇，跟《古事記》一起是日本神話和古代史的根據。"),
    ("alchemy-happiness", 0, "The Alchemy of Happiness", "幸福的煉金術", "Al-Ghazzali（Claud Field 英譯，1909；sacred-texts.com）", "高級", "十一世紀伊斯蘭思想家安薩里談怎麼認識自己、認識神、看待今生和來世，是蘇非派修行的入門經典。"),
    ("ghostly-japan", 0, "In Ghostly Japan", "靈的日本", "Lafcadio Hearn（小泉八雲，1899；sacred-texts.com）", "中級", "小泉八雲收集的日本怪談和隨筆：鬼魂、振袖、香、佛教的輪迴觀，跟《怪談》同一系列。"),
    ("tagore-crescent", 6520, "The Crescent Moon", "新月集", "Rabindranath Tagore（作者自己英譯，1913）", "初中級", "泰戈爾寫童年和母愛的散文詩：紙船、雲和浪、小孩眼中的世界，英文簡單又優美，很適合朗讀。"),
    ("tagore-gardener", 6686, "The Gardener", "園丁集", "Rabindranath Tagore（作者自己英譯，1915）", "中級", "泰戈爾的愛情和人生短詩集，開頭是僕人請求女王讓他當花園的園丁，寫思念、青春和美的短暫。"),
    ("age-innocence", 541, "The Age of Innocence", "純真年代", "Edith Wharton（1920）", "高級", "1870 年代紐約上流社會，年輕律師訂了婚，卻愛上從歐洲回來、正在鬧離婚的表姊。第一本拿到普立茲獎的女作家小說。"),
    ("connecticut", 86, "A Connecticut Yankee in King Arthur's Court", "亞瑟王宮廷裡的康州美國佬", "Mark Twain（1889）", "中級", "十九世紀的美國工程師頭被打了一下，醒來竟在亞瑟王的時代，用現代科技當上了「魔法師」。馬克・吐溫的時空穿越諷刺小說。"),
    ("two-years-mast", 2055, "Two Years Before the Mast", "桅杆前的兩年", "Richard Henry Dana Jr.（1840）", "中高級", "哈佛學生休學當普通水手，繞過合恩角到加州，記下水手的生活和受到的虐待。美國航海文學的經典。"),
    ("james-briefer", 55262, "Psychology: Briefer Course", "心理學簡明教程", "William James（1892）", "高級", "美國心理學之父威廉・詹姆斯把自己的大部頭教科書濃縮給學生讀：感覺、習慣、注意力、記憶、情緒和意志，是入門心理學的經典。"),
    ("james-principles-1", 57628, "The Principles of Psychology, Volume 1", "心理學原理（上冊）", "William James（1890）", "高級", "現代心理學的奠基之作上冊：意識流、習慣、自我、注意力、記憶，「意識流」這個說法就是從這本來的。"),
    ("james-principles-2", 57634, "The Principles of Psychology, Volume 2", "心理學原理（下冊）", "William James（1890）", "高級", "下冊談知覺、空間感、推理、本能、情緒（著名的詹姆斯－朗格情緒理論）和意志。"),
    ("james-teachers", 16287, "Talks to Teachers on Psychology", "給教師的心理學講話", "William James（1899）", "中高級", "詹姆斯對老師們演講：怎麼培養習慣、抓住學生的注意力、幫助記憶，後半是給大學生談人生理想。用心理學談學習的好書。"),
    ("freud-dream-psych", 15489, "Dream Psychology: Psychoanalysis for Beginners", "夢的心理學：精神分析入門", "Sigmund Freud（M. D. Eder 英譯，1920）", "高級", "佛洛伊德寫給一般讀者的短篇：夢為什麼常常是願望的偽裝、怎麼解析夢的內容。比《夢的解析》短很多，是認識精神分析的入門。"),
    ("jung-unconscious", 65903, "Psychology of the Unconscious", "無意識心理學", "C. G. Jung（Beatrice M. Hinkle 英譯，1916）", "高級", "榮格和佛洛伊德分道揚鑣的關鍵作品，從神話、宗教和象徵談人的心靈能量，後來發展成他的原型理論。"),
    ("le-bon-crowd", 445, "The Crowd: A Study of the Popular Mind", "烏合之眾：群眾心理研究", "Gustave Le Bon（1895，英譯 1896）", "高級", "勒龐分析人在群眾裡為什麼會變得衝動、容易被暗示、失去個人判斷，是社會心理學最早、影響最大的經典之一。"),
    ("pygmalion", 3825, "Pygmalion", "賣花女（窈窕淑女原著）", "George Bernard Shaw（1913）", "中級", "語音學教授打賭能把倫敦賣花女伊萊莎教成上流淑女，蕭伯納藉此諷刺英國的階級和口音偏見，台詞機智好讀。"),
    ("flatland", 201, "Flatland: A Romance of Many Dimensions", "平面國：多維空間的傳奇", "Edwin A. Abbott（1884）", "中級", "住在二維世界的正方形先生，遇見來自三維世界的球體，才知道空間不只他想像的那樣；同時諷刺維多利亞時代的階級。"),
    ("cossacks", 4761, "The Cossacks", "哥薩克", "Leo Tolstoy（Louise、Aylmer Maude 英譯）", "中高級", "厭倦莫斯科社交生活的年輕貴族到高加索從軍，愛上哥薩克姑娘，發現自己永遠無法真正融入那種自然又粗獷的生活。"),
    ("she", 3155, "She: A History of Adventure", "她：洞穴女王", "H. Rider Haggard（1887）", "中級", "劍橋學者和養子深入非洲，找到統治失落王國兩千年、長生不老的女王「她」。冒險小說的經典。"),
    ("quatermain", 711, "Allan Quatermain", "艾倫・夸特梅因", "H. Rider Haggard（1887）", "中級", "《所羅門王的寶藏》續集：獵人夸特梅因和老戰友深入非洲內陸，找到一個與世隔絕的白人王國，捲入兩位女王的戰爭。"),
    ("african-farm", 1441, "The Story of an African Farm", "非洲農莊的故事", "Olive Schreiner（1883）", "中高級", "南非卡魯荒原上一座農莊，三個孩子長大後各自追尋信仰、愛情和自由；書裡獨立的女主角琳達爾是早期女性主義的代表。"),
    ("princess-curdie", 709, "The Princess and Curdie", "公主與柯迪", "George MacDonald（1883）", "初中級", "《公主與妖精》續集：礦工男孩柯迪得到神祕老婆婆給的能力，能摸手分辨人心善惡，出發去救被奸臣包圍的國王。"),
    ("peer-gynt", 66239, "Peer Gynt (Collected Works of Henrik Ibsen, Vol. 4)", "皮爾・金", "Henrik Ibsen（William、Charles Archer 英譯）", "高級", "愛說大話的挪威農家子皮爾・金浪跡天涯，當過商人、先知，一輩子逃避做真正的自己；易卜生的詩劇，葛利格為它寫了配樂。"),
    ("gulistan", 13060, "The Gulistan (Rose Garden) of Sadi", "薔薇園", "Sadi（James Ross 英譯）", "中高級", "十三世紀波斯詩人薩迪的散文與詩合集，用一則則短故事談君王、修行者、愛情和處世之道，在伊斯蘭世界流傳極廣。"),
    ("sadhana", 6842, "Sadhana: The Realisation of Life", "人生的實現", "Rabindranath Tagore（1913）", "中級", "泰戈爾在哈佛的演講集，用印度《奧義書》的思想談個人與宇宙、愛、行動和美，文字清楚優美。"),
    ("pragmatism", 5116, "Pragmatism", "實用主義", "William James（1907）", "高級", "詹姆士的八場演講：一個想法是不是真的，要看它在生活裡帶來什麼實際差別。美國最有代表性的哲學。"),
    ("leisure-class", 833, "The Theory of the Leisure Class", "有閒階級論", "Thorstein Veblen（1899）", "高級", "凡勃倫提出「炫耀性消費」：有錢人買昂貴東西不是因為需要，而是為了讓別人看到。到今天還常被拿來談名牌和消費。"),
    ("huxley-man", 2931, "Evidence as to Man's Place in Nature", "人類在自然界的位置", "Thomas H. Huxley（1863）", "高級", "「達爾文的鬥牛犬」赫胥黎比較人和猿類的骨骼、大腦，用證據說明人類也是演化的一部分。"),
    ("freud-everyday", 67332, "Psychopathology of Everyday Life", "日常生活的心理病理學", "Sigmund Freud（A. A. Brill 英譯，1914）", "高級", "佛洛伊德分析忘記名字、說溜嘴、拿錯東西這些小失誤，認為背後常藏著潛意識裡的念頭。所謂「佛洛伊德式口誤」就出自這本。"),
    ("james-emotion", 0, "What Is an Emotion?", "情緒是什麼？", "William James（1884；psychclassics.yorku.ca）", "高級", "詹姆士提出驚人的說法：我們不是因為難過才哭，而是因為哭了才覺得難過——身體反應先於情緒，這就是「詹姆士－朗格理論」。"),
    ("watson-behaviorist", 0, "Psychology as the Behaviorist Views It", "行為主義者眼中的心理學", "John B. Watson（1913；psychclassics.yorku.ca）", "高級", "華生的「行為主義宣言」：心理學應該只研究看得到的行為，不再靠內省談意識，影響了之後半世紀的心理學。"),
    ("master-man", 0, "Master and Man", "主人與僕人", "Leo Tolstoy（Louise、Aylmer Maude 英譯；ccel.org）", "中級", "貪財的商人帶著僕人在暴風雪中趕路去談生意，迷了路，生死關頭他做了一件意想不到的事。托爾斯泰晚年的中篇名作。"),
    ("family-happiness", 0, "Family Happiness", "家庭幸福", "Leo Tolstoy（Louise、Aylmer Maude 英譯；ccel.org）", "中級", "十七歲少女嫁給年長的監護人，從熱戀到社交生活的誘惑，再到平淡卻深刻的感情；托爾斯泰年輕時寫婚姻的小說。"),
    ("mutual-aid", 0, "Mutual Aid: A Factor of Evolution", "互助論：演化的一個因素", "Peter Kropotkin（1902；marxists.org）", "高級", "克魯泡特金反駁「物競天擇只有競爭」：從動物、部落、中世紀城市到工會，合作互助同樣是生物和社會演化的力量。"),
    ("married-love", 47501, "Married Love", "婚姻之愛（18+）", "Marie Stopes（1918）", "中高級", "英國科學家斯托普斯寫給已婚夫妻的書，坦白談成年伴侶的性需求、女性的慾望週期和彼此體貼，出版時轟動社會，是性教育的里程碑。"),
    ("father-brown", 204, "The Innocence of Father Brown", "布朗神父的天真", "G. K. Chesterton（1911）", "中高級", "個子矮小、看起來很傻的布朗神父，靠著對人性的了解破解一樁樁怪案。和福爾摩斯齊名的推理短篇集。"),
    ("thirty-nine-steps", 558, "The Thirty-Nine Steps", "三十九級台階", "John Buchan（1915）", "中級", "倫敦紳士漢內發現樓上鄰居被殺，被警察和德國間諜同時追捕，逃到蘇格蘭荒原。現代間諜驚悚小說的始祖，希區考克拍成電影。"),
    ("moreau", 159, "The Island of Doctor Moreau", "莫洛博士島", "H. G. Wells（1896）", "中級", "船難倖存者漂到一座孤島，發現莫洛博士在島上把動物改造成半人半獸。談科學倫理和人性的科幻經典。"),
    ("princess-mars", 62, "A Princess of Mars", "火星公主", "Edgar Rice Burroughs（1912）", "中級", "美國南北戰爭老兵卡特莫名其妙被傳送到火星，捲入綠色火星人和紅色火星人的戰爭，愛上火星公主。太空冒險小說的鼻祖。"),
    ("howards-end", 2946, "Howards End", "此情可問天（霍華德莊園）", "E. M. Forster（1910）", "中高級", "重視藝術和人情的施萊格爾姊妹，和講求實際的富商威爾科克斯家族交錯，一棟鄉間老宅見證英國階級的衝突。名言「只要連結」出自這本。"),
    ("sister-carrie", 233, "Sister Carrie", "嘉莉妹妹", "Theodore Dreiser（1900）", "中高級", "鄉下女孩嘉莉到芝加哥找工作，靠著男人和自己的天分一路爬上紐約舞台，帶她出來的男人卻一步步落魄。美國自然主義小說代表作。"),
    ("dickinson", 12242, "Poems by Emily Dickinson, Three Series, Complete", "艾蜜莉・狄金生詩集", "Emily Dickinson（1890–1896）", "中級", "美國最重要的女詩人，一生幾乎足不出戶，寫了近兩千首短詩，談死亡、自然、愛和信仰，用破折號和意想不到的比喻。"),
    ("sonnets-portuguese", 2002, "Sonnets from the Portuguese", "葡萄牙人十四行詩", "Elizabeth Barrett Browning（1850）", "中級", "伊莉莎白寫給丈夫白朗寧的 44 首情詩，最有名的一句是「我怎麼愛你？讓我細數」。"),
    ("walking", 1022, "Walking", "散步", "Henry David Thoreau（1862）", "中級", "梭羅談每天在野地裡走上幾小時的意義：走向荒野，就是走向自由和自己。"),
    ("love-coming", 63081, "Love's Coming-of-Age", "愛情的成年（18+）", "Edward Carpenter（1896）", "高級", "英國社會改革家卡本特的文集，談成年男女的性與愛、婚姻制度、女性的自由，主張用坦白、平等的態度看待性。"),
    ("smoke", 40813, "Smoke", "煙", "Ivan Turgenev（Constance Garnett 英譯）", "中高級", "俄國青年李特維諾夫在德國溫泉小鎮準備和未婚妻會合，卻重遇多年前拋棄他的初戀伊琳娜，舊情復燃。屠格涅夫寫愛情和俄國知識分子的小說。"),
    ("sportsman", 8597, "A Sportsman's Sketches", "獵人筆記", "Ivan Turgenev（Constance Garnett 英譯）", "中級", "一位獵人在俄國鄉間打獵時遇到的農奴和地主，一篇一篇速寫。據說這本書讓沙皇決心廢除農奴制。"),
    ("mesnevi", 61724, "The Mesnevi", "瑪斯納維（精神的對句）", "Rumi（James W. Redhouse 英譯，1881）", "高級", "十三世紀波斯蘇非派詩人魯米的長詩，用寓言故事談愛、靈魂和追尋真主，在伊斯蘭世界被稱為「波斯文的古蘭經」。"),
    ("yoga-sutras", 2526, "The Yoga Sutras of Patanjali", "瑜伽經", "Patanjali（Charles Johnston 英譯，1912）", "高級", "瑜伽哲學最根本的經典，用簡短的條文講如何讓心靜下來、八支瑜伽的修練方法，譯者每條都加了解說。"),
    ("engels-condition", 17306, "The Condition of the Working-Class in England in 1844", "英國工人階級狀況", "Friedrich Engels（Florence Kelley Wischnewetzky 英譯）", "高級", "二十四歲的恩格斯在曼徹斯特親眼記錄工業革命下工人的居住、工時、健康和童工，是社會調查報導的經典。"),
    ("confession", 0, "A Confession", "懺悔錄（托爾斯泰）", "Leo Tolstoy（Aylmer Maude 英譯；ccel.org）", "中高級", "五十歲的托爾斯泰名利雙收，卻陷入「人生有什麼意義」的危機，甚至想自殺；他回顧自己如何從失去信仰到重新找到答案。"),
    ("father-sergius", 0, "Father Sergius", "謝爾蓋神父", "Leo Tolstoy（Louise、Aylmer Maude 英譯；ccel.org）", "中級", "前途大好的禁衛軍軍官發現未婚妻曾是沙皇的情婦，憤而出家當修士；他成了有名的聖人，卻始終抵擋不了驕傲和慾望。"),
    ("kreutzer-epilogue", 0, "Epilogue to the Kreutzer Sonata", "《克羅采奏鳴曲》後記", "Leo Tolstoy（Leo Wiener 英譯，1904；ccel.org）", "高級", "托爾斯泰為引起爭議的小說《克羅采奏鳴曲》寫的說明，談他對婚姻、性與節制的看法。"),
    ("watson-emotion", 0, "Conditioned Emotional Reactions", "制約情緒反應（小艾伯特實驗）", "John B. Watson、Rosalie Rayner（1920；psychclassics.yorku.ca）", "高級", "心理學最有名也最受爭議的實驗：讓嬰兒看到白老鼠就聽到巨響，結果他開始害怕所有毛茸茸的東西，證明恐懼可以靠制約學來。"),
    ("dewey-reflex", 0, "The Reflex Arc Concept in Psychology", "心理學中的反射弧概念", "John Dewey（1896；psychclassics.yorku.ca）", "高級", "杜威批評把行為拆成「刺激→反應」的看法，主張感覺和動作是連續的整體，是美國功能主義心理學的奠基論文。"),
    ("awakening", 160, "The Awakening", "覺醒", "Kate Chopin（1899）", "中級", "紐奧良上流社會的年輕妻子艾德娜，在海邊度假時漸漸意識到自己想要的生活和愛情，不再甘心當丈夫的附屬品。早期女性主義小說。"),
    ("three-musketeers", 1257, "The Three Musketeers", "三劍客", "Alexandre Dumas（1844）", "中級", "鄉下青年達太安到巴黎想當火槍手，和阿多斯、波爾多斯、阿拉密斯結為好友，捲入王后和紅衣主教的鬥爭。"),
    ("father-goriot", 1237, "Father Goriot", "高老頭", "Honoré de Balzac（Ellen Marriage 英譯）", "中高級", "把全部財產都給了兩個女兒的老麵商，晚年在破舊公寓裡被女兒遺棄；年輕的拉斯蒂涅在旁邊看清了巴黎上流社會的冷酷。"),
    ("hume-treatise", 4705, "A Treatise of Human Nature", "人性論", "David Hume（1739）", "高級", "休謨二十多歲寫的大作，討論人怎麼認識世界、因果是什麼、情感如何驅動理性，影響了康德和整個近代哲學。"),
    ("poetics", 1974, "The Poetics", "詩學", "Aristotle（S. H. Butcher 英譯）", "高級", "亞里斯多德談悲劇和史詩怎麼寫：情節、角色、淨化（catharsis），兩千多年來寫劇本和小說的人都讀過。"),
    ("sherlock-memoirs", 834, "The Memoirs of Sherlock Holmes", "福爾摩斯回憶錄", "Arthur Conan Doyle（1894）", "中級", "十一則福爾摩斯短篇，包括銀色馬事件，以及他和宿敵莫里亞蒂教授在瀑布邊決鬥的〈最後一案〉。"),
    ("sherlock-return", 108, "The Return of Sherlock Holmes", "福爾摩斯歸來記", "Arthur Conan Doyle（1905）", "中級", "眾人以為死在瀑布的福爾摩斯回來了！十三則短篇，包括〈空屋〉〈跳舞的人〉。"),
    ("man-thursday", 1695, "The Man Who Was Thursday", "名叫星期四的人", "G. K. Chesterton（1908）", "中高級", "詩人兼警探混進一個以星期幾為代號的無政府主義者組織，卻發現每個成員都不是表面上那樣。一部像惡夢的荒謬驚悚小說。"),
    ("invisible-man", 5230, "The Invisible Man", "隱形人", "H. G. Wells（1897）", "中級", "一個科學家發明了讓自己隱形的方法，卻再也變不回來，在鄉下小鎮引起恐慌，也漸漸變得瘋狂。"),
    ("first-men-moon", 1013, "The First Men in the Moon", "最早登上月球的人", "H. G. Wells（1901）", "中級", "落魄商人和怪科學家搭著用反重力材料做的球登上月球，在月球地底發現像螞蟻一樣分工的月球人社會。"),
    ("pickwick", 580, "The Pickwick Papers", "匹克威克外傳", "Charles Dickens（1837）", "中高級", "匹克威克先生和三個朋友在英國各地旅行，加上機靈的僕人山姆，一路出盡洋相。狄更斯成名的幽默小說。"),
    ("portrait-artist", 4217, "A Portrait of the Artist as a Young Man", "一個青年藝術家的畫像", "James Joyce（1916）", "高級", "都柏林男孩史蒂芬從小到大學，掙扎於宗教、家庭和愛爾蘭民族主義，最後決定離開，去當藝術家。"),
    ("voyage-out", 144, "The Voyage Out", "出航", "Virginia Woolf（1915）", "高級", "二十四歲的瑞秋搭船到南美洲，第一次接觸外面的世界和愛情。吳爾芙的第一部小說。"),
    ("secret-agent", 974, "The Secret Agent", "密探", "Joseph Conrad（1907）", "高級", "倫敦一家小店的老闆其實是外國派來的密探，被逼著策劃炸掉格林威治天文台，結果釀成悲劇。"),
    ("lord-jim", 5658, "Lord Jim", "吉姆爺", "Joseph Conrad（1900）", "高級", "年輕大副吉姆在船難時棄船逃生，一輩子背著懦夫的名聲，直到在東南亞的偏遠地方找到贖罪的機會。"),
    ("prince-pauper", 1837, "The Prince and the Pauper", "王子與乞丐", "Mark Twain（1881）", "初中級", "長得一模一樣的英國王子愛德華和貧民窟男孩湯姆互換衣服，各自過了一段對方的人生。"),
    ("innocents-abroad", 3176, "The Innocents Abroad", "傻子出國記", "Mark Twain（1869）", "中級", "馬克・吐溫搭郵輪遊歐洲和聖地，一路嘲笑導遊、古蹟和美國觀光客。當年最暢銷的旅遊書。"),
    ("martin-eden", 1056, "Martin Eden", "馬丁・伊登", "Jack London（1909）", "中級", "粗獷的水手愛上上流社會的女孩，靠自學想成為作家；成名之後他卻發現自己什麼都不想要了。"),
    ("iron-heel", 1164, "The Iron Heel", "鐵蹄", "Jack London（1908）", "中高級", "以未來回顧的方式，寫美國被少數財閥組成的「鐵蹄」寡頭統治，工人起義反抗。最早的反烏托邦小說之一。"),
    ("herland", 32, "Herland", "她鄉", "Charlotte Perkins Gilman（1915）", "中級", "三個美國男人闖進一個兩千年來只有女性的國度，發現那裡沒有戰爭、沒有貧窮，處處挑戰他們對女人的想像。"),
    ("rights-man", 3742, "Rights of Man", "人權論", "Thomas Paine（1791）", "高級", "潘恩反駁柏克對法國大革命的批評，主張每一代人都有權決定自己的政府，人權不是國王給的。"),
    ("therese-raquin", 6626, "Thérèse Raquin", "黛萊絲・拉岡（18+）", "Émile Zola（Edward Vizetelly 英譯）", "中級", "被迫嫁給病弱表哥的黛萊絲，和丈夫的朋友羅朗發生激烈的婚外情，兩人聯手殺了丈夫，之後被罪惡感折磨到崩潰。左拉的成名作，情慾和罪惡描寫大膽。"),
    ("oblomov", 54700, "Oblomov", "奧勃洛莫夫", "Ivan Goncharov（C. J. Hogarth 英譯，1915）", "中高級", "三十多歲的俄國地主奧勃洛莫夫整天躺在沙發上，連起床都懶，連愛情也喚不醒他。「奧勃洛莫夫」在俄文成了懶散的代名詞。"),
    ("chekhov-duel", 13505, "The Duel and Other Stories", "決鬥（契訶夫短篇集）", "Anton Chekhov（Constance Garnett 英譯）", "中級", "高加索海邊小鎮，厭倦同居女人的公務員和看不起他的動物學家終於決鬥。收錄〈決鬥〉等八篇。"),
    ("dolittle-voyages", 1154, "The Voyages of Doctor Dolittle", "杜立德醫生航海記", "Hugh Lofting（1922）", "初中級", "會說動物語言的杜立德醫生帶著小助手湯米出海，尋找失蹤的博物學家，來到一座會漂浮的島。"),
    ("rebecca-sunnybrook", 498, "Rebecca of Sunnybrook Farm", "陽光溪農場的蕾貝卡", "Kate Douglas Wiggin（1903）", "初中級", "活潑愛幻想的女孩蕾貝卡被送到兩位嚴肅的阿姨家住，慢慢用她的熱情改變了身邊的人。"),
    ("phoenix-carpet", 836, "The Phoenix and the Carpet", "鳳凰與魔毯", "E. Nesbit（1904）", "初中級", "五個孩子買到一張魔毯，裡面藏著一顆鳳凰蛋；鳳凰孵出來後，魔毯帶他們飛到世界各地。"),
    ("las-casas", 20321, "A Brief Account of the Destruction of the Indies", "西印度毀滅述略", "Bartolomé de las Casas（1552）", "高級", "西班牙修士拉斯・卡薩斯親眼見證西班牙人在美洲屠殺、奴役原住民，寫給國王的控訴。拉丁美洲史最重要的第一手記錄之一。"),
    ("stray-birds", 6524, "Stray Birds", "漂鳥集", "Rabindranath Tagore（1916）", "初中級", "泰戈爾自己英譯的三百多首小詩，每首只有一兩行，談自然、愛和人生，鄭振鐸譯的中文版在台灣很有名。"),
    ("chitra", 2502, "Chitra", "齊德拉", "Rabindranath Tagore（1913）", "初中級", "取材自《摩訶婆羅多》：公主齊德拉從小被當男孩養，愛上英雄阿周那，向愛神求來一年的美貌，最後卻希望他愛上真正的自己。"),
    ("orthodoxy", 0, "Orthodoxy", "正統（卻斯特頓）", "G. K. Chesterton（1908；ccel.org）", "高級", "卻斯特頓用一連串機智的比喻，說明他為什麼覺得傳統信仰比現代懷疑主義更合理、更有冒險精神。"),
    ("woolman-journal", 0, "The Journal of John Woolman", "伍爾曼日記", "John Woolman（1774；ccel.org）", "中高級", "十八世紀美國貴格會信徒伍爾曼的日記，記錄他如何一個人四處勸人放棄蓄奴，是美國廢奴運動最早的聲音之一。"),
    ("angell-functional", 0, "The Province of Functional Psychology", "功能心理學的範圍", "James Rowland Angell（1907；psychclassics.yorku.ca）", "高級", "芝加哥學派的安吉爾說明功能心理學：研究心智不是拆成元素，而是看它怎麼幫生物適應環境。"),
    ("titchener-structural", 0, "The Postulates of a Structural Psychology", "結構心理學的基本主張", "Edward B. Titchener（1898；psychclassics.yorku.ca）", "高級", "鐵欽納主張心理學要像化學一樣，把意識拆成最基本的感覺元素來研究，和功能心理學打了一場有名的論戰。"),
    ("cattell-tests", 0, "Mental Tests and Measurements", "心智測驗與測量", "James McKeen Cattell（1890；psychclassics.yorku.ca）", "高級", "「心智測驗」（mental test）這個詞就是出自這篇：卡特爾提出十種測量反應時間、感覺敏銳度的測驗，後面還附了高爾頓的評論。"),
    ("jung-types", 0, "General Description of the Types", "心理類型總論", "Carl G. Jung（H. Godwin Baynes 英譯，1923；psychclassics.yorku.ca）", "高級", "榮格《心理類型》裡最有名的一章：外向和內向，加上思考、情感、感覺、直覺四種功能；MBTI 就是從這裡來的。"),
    ("james-energies", 0, "The Energies of Men", "人的潛能", "William James（1907；psychclassics.yorku.ca）", "中高級", "詹姆士認為大多數人只用了自己一小部分的精力，討論什麼能讓人突破「疲勞的第一層」，發揮更多潛能。"),
    ("thorndike-education", 0, "The Contribution of Psychology to Education", "心理學對教育的貢獻", "Edward L. Thorndike（1910；psychclassics.yorku.ca）", "高級", "教育心理學之父桑代克說明心理學能怎麼幫老師：定目標、了解學生的個別差異、用實驗檢驗教學方法。"),
    ("james-consciousness", 0, "Does 'Consciousness' Exist?", "「意識」存在嗎？", "William James（1904；psychclassics.yorku.ca）", "高級", "詹姆士晚年提出驚人的主張：「意識」不是一種東西，只是經驗之間的一種關係；這篇開啟了他的「徹底經驗主義」。"),
    ("calkins-self", 0, "The Self in Scientific Psychology", "科學心理學中的自我", "Mary Whiton Calkins（1915；psychclassics.yorku.ca）", "高級", "美國心理學會第一位女會長卡爾金斯主張，心理學研究的應該是一個個有意識的「自我」，而不是零散的心理元素。"),
    ("iron-mask", 2759, "The Man in the Iron Mask", "鐵面人", "Alexandre Dumas（1850）", "中級", "《三劍客》系列的最後一部：老火槍手們捲入一個驚天陰謀——巴士底監獄裡戴鐵面具的囚犯，竟然是國王的雙胞胎兄弟。"),
    ("black-tulip", 965, "The Black Tulip", "黑色鬱金香", "Alexandre Dumas（1850）", "中級", "十七世紀荷蘭的鬱金香熱：一位園藝家被冤枉入獄，獄卒的女兒蘿莎幫他種出懸賞十萬荷蘭盾的黑色鬱金香。"),
    ("mysterious-island", 1268, "The Mysterious Island", "神秘島", "Jules Verne（W. H. G. Kingston 英譯）", "中級", "美國南北戰爭時五個人搭熱氣球逃出戰俘營，墜落在南太平洋的荒島上，靠科學知識從零開始建立生活，島上卻好像有人暗中幫忙。"),
    ("earth-moon", 83, "From the Earth to the Moon", "從地球到月球", "Jules Verne（1865）", "中級", "南北戰爭後閒得發慌的砲兵俱樂部，決定造一門巨砲把人射上月球。凡爾納對太空旅行的大膽想像。"),
    ("on-war", 1946, "On War", "戰爭論", "Carl von Clausewitz（J. J. Graham 英譯，1873）", "高級", "普魯士將軍克勞塞維茨的兵學經典，「戰爭是政治以另一種手段的延續」就出自這本，到今天還是軍校和商學院的必讀書。"),
    ("valley-fear", 3289, "The Valley of Fear", "恐怖谷", "Arthur Conan Doyle（1915）", "中級", "最後一部福爾摩斯長篇：一棟有護城河的莊園發生命案，背後牽扯到美國礦區的祕密組織，莫里亞蒂教授的影子再次出現。"),
    ("lady-susan", 946, "Lady Susan", "蘇珊夫人", "Jane Austen（1871）", "中級", "奧斯汀早期的書信體小說：美麗又工於心計的寡婦蘇珊夫人，一邊勾引年輕男人，一邊想把女兒嫁給她不愛的有錢人。"),
    ("gambler", 2197, "The Gambler", "賭徒", "Fyodor Dostoevsky（C. J. Hogarth 英譯）", "中級", "德國溫泉小鎮的輪盤賭桌旁，家庭教師阿列克謝為了愛和錢一步步陷進賭癮。杜斯妥也夫斯基為了還賭債，只花 26 天就口述完這本書。"),
    ("zadig", 18972, "Zadig; or, The Book of Fate", "查第格（命運之書）", "Voltaire（1747）", "中級", "巴比倫青年查第格聰明又善良，卻一再被命運捉弄；伏爾泰用東方故事的外衣諷刺當時的法國社會。"),
    ("betrothed", 35155, "The Betrothed", "約婚夫婦", "Alessandro Manzoni（1827）", "中高級", "十七世紀義大利北部，一對農村未婚夫妻被惡霸拆散，經歷饑荒、暴動和瘟疫。義大利最重要的小說，也統一了現代義大利文。"),
    ("ghosts", 8121, "Ghosts", "群鬼", "Henrik Ibsen（William Archer 英譯）", "中高級", "寡婦阿爾文太太一輩子替花心的丈夫維持好名聲，丈夫死後，他的罪卻在兒子身上重現。易卜生最具爭議的劇本。"),
    ("enemy-people", 2446, "An Enemy of the People", "國民公敵", "Henrik Ibsen（1882）", "中級", "小鎮醫生發現賴以為生的溫泉被汙染，說出真相後卻被全鎮的人當成公敵。談多數暴力和說真話的代價。"),
    ("hunger", 8387, "Hunger", "飢餓", "Knut Hamsun（George Egerton 英譯，1899）", "中高級", "一個窮作家在奧斯陸街頭挨餓，自尊讓他不肯求助，腦中的想像越來越狂亂。諾貝爾獎得主漢姆生的成名作，開啟現代心理小說。"),
    ("seven-gables", 77, "The House of the Seven Gables", "七角樓", "Nathaniel Hawthorne（1851）", "中高級", "新英格蘭一棟老宅被祖先的詛咒糾纏了兩百年，沒落的品雄家族最後一代想擺脫過去的罪。"),
    ("bartleby", 11231, "Bartleby, the Scrivener", "錄事巴托比", "Herman Melville（1853）", "中高級", "華爾街律師事務所的抄寫員巴托比，被交代任何工作都只回一句「我寧可不要」。梅爾維爾最有名的短篇。"),
    ("deerslayer", 3285, "The Deerslayer", "殺鹿人", "James Fenimore Cooper（1841）", "中高級", "《最後的摩希根人》前傳：年輕獵人「殺鹿人」在湖區和原住民朋友一起冒險，第一次面對殺人與生死。"),
    ("sketch-book", 2048, "The Sketch Book of Geoffrey Crayon", "見聞札記", "Washington Irving（1820）", "中級", "收錄〈李伯大夢〉〈睡谷傳說〉等名篇，以及作者旅居英國的隨筆。美國文學最早受到歐洲肯定的作品。"),
    ("house-mirth", 284, "The House of Mirth", "歡樂之家", "Edith Wharton（1905）", "中高級", "美麗的莉莉一心想在紐約上流社會嫁個好人家，卻始終不肯為錢出賣真心，一步步從社交圈墜落。"),
    ("o-pioneers", 24, "O Pioneers!", "啊，拓荒者！", "Willa Cather（1913）", "中級", "瑞典移民的女兒亞歷山德拉在內布拉斯加草原堅持經營農場，見證拓荒家庭的成功、愛情和悲劇。"),
    ("main-street", 543, "Main Street", "大街", "Sinclair Lewis（1920）", "中高級", "受過教育的卡蘿嫁到明尼蘇達小鎮，想改造保守的鄰居，卻處處碰壁。美國第一位諾貝爾文學獎得主的成名作。"),
    ("jude", 153, "Jude the Obscure", "無名的裘德", "Thomas Hardy（1895）", "中高級", "石匠裘德夢想進牛津讀書，卻被階級、婚姻和宗教一再擊垮。哈代最後一部小說，出版時引起軒然大波。"),
    ("mill-floss", 6688, "The Mill on the Floss", "弗洛斯河上的磨坊", "George Eliot（1860）", "中高級", "聰明又倔強的瑪姬和固執的哥哥湯姆在河邊磨坊長大，家道中落後，瑪姬在親情、愛情和責任之間掙扎。"),
    ("wives-daughters", 4274, "Wives and Daughters", "妻子與女兒", "Elizabeth Gaskell（1866）", "中級", "鄉下醫生的女兒莫莉多了一個虛榮的繼母和迷人的繼姊，在小鎮的人情世故裡慢慢長大。"),
    ("captains-courageous", 2186, "Captains Courageous", "怒海餘生", "Rudyard Kipling（1897）", "中級", "被寵壞的富家少爺從郵輪掉進海裡，被漁船救起，只好跟著漁夫在紐芬蘭外海捕魚一整季，學會勞動和做人。"),
    ("nostromo", 2021, "Nostromo", "諾斯楚摩", "Joseph Conrad（1904）", "高級", "虛構的南美國家科斯塔瓜納，銀礦帶來財富也帶來革命；眾人信任的碼頭工頭諾斯楚摩負責藏起一船白銀。康拉德寫拉丁美洲的巨作。"),
    ("night-day", 1245, "Night and Day", "夜與日", "Virginia Woolf（1919）", "高級", "倫敦兩對年輕男女在愛情、婚約和自我實現之間來回擺盪，問的是：婚姻是不是愛情唯一的結局？"),
    ("ballantrae", 864, "The Master of Ballantrae", "巴倫特雷少爺", "Robert Louis Stevenson（1889）", "中高級", "蘇格蘭貴族家的兩兄弟，一個投入叛亂、一個留守家園，兄弟之間的怨恨從蘇格蘭延燒到印度和美洲荒野。"),
    ("warden", 619, "The Warden", "養老院院長", "Anthony Trollope（1855）", "中級", "溫和的哈丁牧師管理一間慈善養老院，年輕改革者卻指控他領太多錢；一本關於良心和輿論的小說。"),
    ("love-marriage", 57592, "Love and Marriage", "愛情與婚姻（18+）", "Ellen Key（Arthur G. Chater 英譯，1911）", "高級", "瑞典思想家愛倫・凱主張「沒有愛的婚姻才不道德」，談性道德的演變、愛的自由、離婚和母職，是二十世紀初影響很大的愛情與性倫理著作。"),
    ("ellis-love-essays", 15687, "Little Essays of Love and Virtue", "愛與德行小品（18+）", "Havelock Ellis（1922）", "中高級", "英國性學家靄理士寫給一般讀者的短文集，談婚姻的目的、夫妻之間、女性的愛情權利、性在生活裡的意義。"),
    ("james-automata", 0, "Are We Automata?", "我們是自動機器嗎？", "William James（1879）；psychclassics.yorku.ca", "高級", "詹姆士反駁「意識只是大腦的副產品、沒有作用」的說法，主張意識會選擇、會影響行動。"),
    ("james-pure-experience", 0, "A World of Pure Experience", "純粹經驗的世界", "William James（1904）；psychclassics.yorku.ca", "高級", "詹姆士「徹底經驗主義」的代表作：世界由經驗和經驗之間的關係組成，不必另外假設看不見的心或物。"),
    ("galton-imagery", 0, "Statistics of Mental Imagery", "心像的統計", "Francis Galton（1880）；psychclassics.yorku.ca", "高級", "高爾頓請人描述早餐桌在腦中的畫面有多清楚，發現每個人「心中的影像」差很多；這是最早的心理問卷研究之一。"),
    ("hall-new-psych", 0, "The New Psychology", "新心理學", "G. Stanley Hall（1885）；psychclassics.yorku.ca", "高級", "美國心理學會創會會長霍爾介紹當時剛興起、用實驗研究心智的「新心理學」。"),
    ("watson-thinking", 0, "Is Thinking Merely the Action of Language Mechanisms?", "思考只是語言機制的動作嗎？", "John B. Watson（1920）；psychclassics.yorku.ca", "高級", "行為主義者華生主張：思考其實是小聲到聽不見的自言自語，是喉嚨和舌頭的動作。"),
    ("dewey-new-psych", 0, "The New Psychology", "新心理學（杜威）", "John Dewey（1884）；psychclassics.yorku.ca", "高級", "年輕的杜威說明新的實驗心理學和舊的哲學心理學有什麼不同，為什麼心理學要研究活生生的經驗。"),
    ("mead-social-self", 0, "The Social Self", "社會自我", "George Herbert Mead（1913）；psychclassics.yorku.ca", "高級", "米德主張「自我」是在跟別人互動中形成的：我們學會從別人的角度看自己，才有了「我」。社會心理學的奠基文章。"),
    ('this-side-paradise', 805, 'This Side of Paradise', '塵世樂園', 'F. Scott Fitzgerald（1920）', '中高級', '費茲傑羅的第一部小說：普林斯頓大學生艾默里的戀愛、野心和幻滅，寫出一戰後美國年輕人的迷惘，讓作者一夕成名。'),
    ('return-native', 122, 'The Return of the Native', '還鄉', 'Thomas Hardy（1878）', '中高級', '哈代筆下荒涼的埃格敦荒原：從巴黎回鄉的克林、渴望離開的游絲泰西雅，一段婚姻和幾個人的命運在荒原上糾纏。'),
    ('angels-fear', 2948, 'Where Angels Fear to Tread', '天使不敢涉足的地方', 'E. M. Forster（1905）', '中高級', '英國寡婦到義大利旅行，閃電嫁給當地年輕人，夫家派人去「救」她；佛斯特用喜劇筆調寫英國中產的偏見和兩種文化的碰撞。'),
    ('roderick-random', 4085, 'The Adventures of Roderick Random', '藍登傳', 'Tobias Smollett（1748）', '高級', '蘇格蘭青年藍登當過船醫助手、軍人、賭徒和騙子，在倫敦和海上闖蕩，十八世紀英國流浪漢小說代表作，對海軍生活寫得很真實。'),
    ('udolpho', 3268, 'The Mysteries of Udolpho', '奧多芙之謎', 'Ann Radcliffe（1794）', '高級', '孤女艾蜜莉被關進亞平寧山上的陰森古堡，夜裡的怪聲、黑紗後面的祕密：十八世紀最暢銷的哥德小說，珍・奧斯汀還拿它開過玩笑。'),
    ('otranto', 696, 'The Castle of Otranto', '奧特蘭托城堡', 'Horace Walpole（1764）', '中高級', '一頂巨大的頭盔從天而降砸死城堡繼承人，鬼魂、預言和逃亡接連出現；這是公認的第一部哥德小說。'),
    ('usher', 932, 'The Fall of the House of Usher', '厄舍府的沒落', 'Edgar Allan Poe（1839）', '中高級', '敘述者去探望病重的老友厄舍，陰暗的宅子、被提早埋葬的妹妹、暴風雨夜的崩塌：愛倫坡最有名的恐怖短篇。'),
    ('red-death', 1064, 'The Masque of the Red Death', '紅死病的假面舞會', 'Edgar Allan Poe（1842）', '中級', '瘟疫橫行，親王帶著貴族躲進修道院開舞會，七個不同顏色的房間裡出現一位不速之客。很短，適合一次讀完。'),
    ('cthulhu', 68283, 'The Call of Cthulhu', '克蘇魯的呼喚', 'H. P. Lovecraft（1928）', '高級', '一位教授留下的筆記、世界各地的怪夢和邪教、南太平洋浮出海面的石城：洛夫克拉夫特宇宙恐怖的起點。'),
    ('red-house', 1872, 'The Red House Mystery', '紅屋之謎', 'A. A. Milne（1922）', '中級', '《小熊維尼》作者寫的推理小說：鄉間宅邸裡響起槍聲，主人的哥哥死了、主人失蹤，業餘偵探吉林漢和朋友一步步推理。'),
    ('pensees', 18269, "Pascal's Pensées", '思想錄', 'Blaise Pascal（W. F. Trotter 英譯，1910）', '高級', '帕斯卡生前沒寫完的筆記：人是「會思想的蘆葦」、心有理性不懂的理由、著名的賭注論證，談人的偉大和渺小。'),
    ('idylls', 610, 'Idylls of the King', '國王敘事詩', 'Alfred, Lord Tennyson（1859–1885）', '高級', '丁尼生用十二首長詩重寫亞瑟王傳說：圓桌騎士、蘭斯洛特和桂妮薇兒、尋找聖杯，最後王國崩壞。'),
    ('faustus', 779, 'The Tragical History of Doctor Faustus', '浮士德博士的悲劇', 'Christopher Marlowe（1604）', '高級', '學者浮士德用靈魂跟魔鬼交換二十四年的知識和權力；莎士比亞同時代的馬羅寫成的伊莉莎白時期名劇。'),
    ('arms-man', 3618, 'Arms and the Man', '武器與人', 'George Bernard Shaw（1894）', '中高級', '塞爾維亞和保加利亞打仗時，一名敵軍逃兵躲進小姐的臥室，他口袋裡裝的不是子彈而是巧克力；蕭伯納諷刺浪漫的戰爭和愛情觀。'),
    ('analysis-mind', 2529, 'The Analysis of Mind', '心的分析', 'Bertrand Russell（1921）', '高級', '羅素結合行為主義和新實在論，討論本能、慾望、記憶、信念、意義和意識到底是什麼。'),
    ('mysticism-logic', 25447, 'Mysticism and Logic and Other Essays', '神祕主義與邏輯', 'Bertrand Russell（1917）', '高級', '羅素的論文集：〈自由人的崇拜〉、科學方法、數學和邏輯、因果概念，文字清楚好讀。'),
    ('vindication', 3420, 'A Vindication of the Rights of Woman', '女權辯護', 'Mary Wollstonecraft（1792）', '高級', '女性主義的開山之作：女人不是天生比較弱，而是被剝奪了教育；主張女孩和男孩應該受一樣的教育。'),
    ('hero-our-time', 913, 'A Hero of Our Time', '當代英雄', 'Mikhail Lermontov（1840）', '中高級', '高加索的軍官畢巧林聰明、冷漠又無聊，到處玩弄別人的感情；俄國第一部心理小說，用五個故事拼出一個人。'),
    ('playboy-western', 1240, 'The Playboy of the Western World', '西方世界的花花公子', 'J. M. Synge（1907）', '中高級', '一個年輕人跑到愛爾蘭小村，說自己殺了父親，村民反而把他當英雄；首演時在都柏林引起暴動的喜劇。'),
    ('the-professor', 1028, 'The Professor', '教師', 'Charlotte Brontë（1857）', '中高級', '夏綠蒂・勃朗特的第一部小說：英國青年威廉到布魯塞爾的學校教英文，愛上一位貧窮的女教師。'),
    ('villette', 9182, 'Villette', '維萊特', 'Charlotte Brontë（1853）', '高級', '孤單的露西隻身到比利時小城教書，壓抑的感情、修道院的幽靈傳說；很多人認為是夏綠蒂最成熟的作品。'),
    ('agnes-grey', 767, 'Agnes Grey', '艾格妮絲・格雷', 'Anne Brontë（1847）', '中級', '牧師的女兒當家庭教師，遇到難纏的雇主家庭；安妮・勃朗特根據自己的經驗寫成，文字平實好讀。'),
    ('wildfell', 969, 'The Tenant of Wildfell Hall', '荒野莊園的房客', 'Anne Brontë（1848）', '中高級', '神祕的寡婦帶著孩子住進荒廢的莊園，她的日記揭開一段酗酒丈夫的婚姻；最早描寫女性離開婚姻的英國小說之一。'),
    ('phantom-opera', 175, 'The Phantom of the Opera', '歌劇魅影', 'Gaston Leroux（1910）', '中級', '巴黎歌劇院地底住著戴面具的怪人，他愛上年輕女高音克莉絲汀；後來改編成著名的音樂劇。'),
    ('secret-adversary', 1155, 'The Secret Adversary', '隱身魔鬼', 'Agatha Christie（1922）', '中級', '戰後失業的兩個年輕人湯米和塔彭絲開了「冒險公司」，卻捲進追查一份失蹤密約的間諜案。'),
    ('styles', 863, 'The Mysterious Affair at Styles', '史岱爾莊謀殺案', 'Agatha Christie（1920）', '中級', '克莉絲蒂的第一部小說、白羅的首次登場：鄉間莊園的女主人被毒死，比利時偵探用「小小的灰色腦細胞」破案。'),
    ('land-oz', 54, 'The Marvelous Land of Oz', '綠野仙蹤續集：奧茲國奇遇', 'L. Frank Baum（1904）', '初中級', '男孩奇普帶著南瓜頭傑克逃出巫婆家，和稻草人、錫樵夫一起對抗女兵團，奧茲系列第二集。'),
    ('water-babies', 1018, 'The Water-Babies', '水孩子', 'Charles Kingsley（1863）', '中級', '掃煙囪的小男孩湯姆掉進河裡變成水孩子，在水底世界學會善良；維多利亞時代的童話，也諷刺當時社會。'),
    ('north-wind', 225, 'At the Back of the North Wind', '北風的背後', 'George MacDonald（1871）', '中級', '馬車夫的兒子小鑽石被北風帶著在夜裡飛行，看到倫敦的貧窮和溫暖；麥克唐納充滿詩意的童話。'),
    ('lysistrata', 7700, 'Lysistrata', '利西翠妲（18+）', 'Aristophanes（古希臘喜劇，舊英譯）', '中高級', '雅典婦女為了逼男人停止戰爭，集體宣布「不停戰就不同房」，還佔領衛城；兩千多年前的性喜劇，台詞相當大膽。'),
    ('dawson-love', 26837, 'Love—Marriage—Birth Control', '愛・婚姻・節育（18+）', 'Lord Dawson of Penn（1921）', '中高級', '英王御醫道森在教會大會上的演講：婚姻裡的性愛本身就有價值，夫妻應該可以節育；當年引起轟動。'),
    ('freud-origin', 0, 'The Origin and Development of Psychoanalysis', '精神分析的起源與發展', 'Sigmund Freud（Harry W. Chase 英譯，1910）；psychclassics.yorku.ca', '高級', '佛洛伊德 1909 年在美國克拉克大學的五場演講：歇斯底里、壓抑、夢的解析、童年經驗和移情，是精神分析最好的入門。'),
    ('pavlov-reflexes', 0, 'Conditioned Reflexes', '條件反射', 'Ivan Pavlov（G. V. Anrep 英譯，1927）；psychclassics.yorku.ca', '高級', '巴夫洛夫用狗的唾液實驗研究大腦皮質：條件反射怎麼形成、消退、抑制，還有睡眠和神經類型，共二十三講。'),
    ('wundt-outlines', 0, 'Outlines of Psychology', '心理學大綱', 'Wilhelm Wundt（C. H. Judd 英譯，1897）；psychclassics.yorku.ca', '高級', '實驗心理學之父馮德的教科書：感覺、情感、情緒、意志、注意、聯想、兒童和動物心理，一節一節寫得很有系統。'),
    ('thorndike-animal', 0, 'Animal Intelligence', '動物的智力', 'Edward L. Thorndike（1911）；psychclassics.yorku.ca', '高級', '桑代克把貓關進「迷籠」看牠怎麼學會開門，提出學習的「效果律」，是行為主義和學習心理學的基礎。'),
    ('baldwin-history', 0, 'History of Psychology: A Sketch and an Interpretation', '心理學史', 'James Mark Baldwin（1913）；psychclassics.yorku.ca', '高級', '從原始人的靈魂觀、古希臘哲學、中世紀、笛卡兒到十九世紀實驗心理學，鮑德溫一路寫下人類怎麼思考「心」。'),
    ('binet-methods', 0, 'New Methods for the Diagnosis of the Intellectual Level of Subnormals', '診斷智力水準的新方法', 'Alfred Binet & Théodore Simon（E. S. Kite 英譯，1916）；psychclassics.yorku.ca', '高級', '比奈和西蒙 1905 年發表的第一套智力測驗，從這裡開始有了「心智年齡」和後來的 IQ。'),
    ('terman-tests', 0, 'The Uses of Intelligence Tests', '智力測驗的用途', 'Lewis M. Terman（1916）；psychclassics.yorku.ca', '高級', '把比奈測驗改成史丹佛—比奈量表的推孟，說明智力測驗可以拿來做什麼；也能看到當年的觀念和爭議。'),
    ('hollingworth-variability', 0, 'Variability as Related to Sex Differences in Achievement', '成就的性別差異與變異性', 'Leta S. Hollingworth（1914）；psychclassics.yorku.ca', '高級', '霍林沃斯反駁「男人天生變異大、所以天才多」的說法，指出女性成就少是因為社會角色，而不是能力。'),
    ('hollingworth-bear', 0, 'Social Devices for Impelling Women to Bear and Rear Children', '社會如何催促女性生養孩子', 'Leta S. Hollingworth（1916）；psychclassics.yorku.ca', '高級', '從法律、輿論、教育、藝術到宗教，霍林沃斯分析社會用哪些方法讓女性覺得「生孩子是天職」。'),
    ('roughing-it', 3177, 'Roughing It', '苦行記', 'Mark Twain（1872）', '中高級', '馬克・吐溫年輕時坐驛馬車到美國西部，淘銀、當記者、去夏威夷，一路誇張又好笑的旅行回憶。'),
    ('puddnhead', 102, "Pudd'nhead Wilson", '傻瓜威爾遜', 'Mark Twain（1894）', '中高級', '密蘇里小鎮上，一個女奴把自己的孩子和主人的孩子調包，多年後律師威爾遜用指紋破案；也寫奴隸制度的荒謬。'),
    ('native-life-sa', 1452, 'Native Life in South Africa', '南非原住民的生活', 'Sol T. Plaatje（1916）', '高級', '南非作家普拉吉記錄 1913 年《原住民土地法》讓黑人一夕失去土地的經過，是南非最早的黑人政治著作之一。'),
    ('little-dorrit', 963, 'Little Dorrit', '小杜麗', 'Charles Dickens（1857）', '高級', '在債務人監獄長大的小杜麗，家裡突然繼承大筆財富；狄更斯諷刺官僚體系和上流社會的虛榮。'),
    ('nickleby', 967, 'Nicholas Nickleby', '尼古拉斯・尼克貝', 'Charles Dickens（1839）', '中高級', '父親死後，年輕的尼古拉斯被貪心的伯父送到殘酷的寄宿學校當助教，他帶著可憐的學生逃走，闖蕩英國。'),
    ('mutual-friend', 883, 'Our Mutual Friend', '我們共同的朋友', 'Charles Dickens（1865）', '高級', '泰晤士河上撈起一具屍體，牽出一筆垃圾堆起來的遺產和一連串身分之謎；狄更斯最後一部完成的長篇。'),
    ('ambassadors', 432, 'The Ambassadors', '奉使記', 'Henry James（1903）', '高級', '中年的史崔瑟被派去巴黎把朋友的兒子帶回美國，自己卻被巴黎的生活改變；亨利・詹姆斯晚期代表作。'),
    ('daisy-miller', 208, 'Daisy Miller', '黛西・米勒', 'Henry James（1878）', '中級', '天真率直的美國女孩在瑞士和羅馬旅行，不管歐洲上流社會的規矩，引來閒言閒語；篇幅短，適合入門亨利・詹姆斯。'),
    ('iliad-pope', 6130, "The Iliad (Pope's translation)", '伊利亞德（波普詩體譯本）', 'Homer（Alexander Pope 英譯，1720）', '高級', '十八世紀詩人波普用英雄雙行體翻譯的荷馬史詩，是英語文學史上最有名的譯本之一，可以和散文譯本對照。'),
    ('odyssey-pope', 3160, "The Odyssey (Pope's translation)", '奧德賽（波普詩體譯本）', 'Homer（Alexander Pope 英譯，1726）', '高級', '奧德修斯十年漂泊回家的史詩，波普的押韻詩體譯本，讀起來有十八世紀英詩的節奏。'),
    ('looking-glass', 12, 'Through the Looking-Glass', '愛麗絲鏡中奇遇', 'Lewis Carroll（1871）', '初中級', '愛麗絲穿過鏡子，走進一個像西洋棋盤的世界，遇到紅皇后、蛋頭先生和雙胞胎，還有著名的胡言詩〈炸脖龍〉。'),
    ('timaeus', 1572, 'Timaeus', '蒂邁歐篇', 'Plato（Benjamin Jowett 英譯，1871）', '高級', '柏拉圖談宇宙怎麼形成：造物者、四元素、靈魂和身體，還有亞特蘭提斯傳說的出處。'),
    ('phaedo', 1658, 'Phaedo', '斐多篇', 'Plato（Benjamin Jowett 英譯，1871）', '高級', '蘇格拉底喝下毒藥前的最後一天，和學生討論靈魂是否不朽，最後平靜地離世。'),
    ('meno', 1643, 'Meno', '美諾篇', 'Plato（Benjamin Jowett 英譯，1871）', '高級', '美德可以教嗎？蘇格拉底讓一個沒學過幾何的奴隸自己推出答案，說明「學習就是回憶」。'),
    ('gorgias', 1672, 'Gorgias', '高爾吉亞篇', 'Plato（Benjamin Jowett 英譯，1871）', '高級', '蘇格拉底和演說家辯論：說服人的技巧是好東西嗎？做不義的事和受不義的對待，哪個比較糟？'),
    ('crito', 1657, 'Crito', '克力同篇', 'Plato（Benjamin Jowett 英譯，1871）', '中高級', '朋友買通獄卒要救蘇格拉底逃走，他卻拒絕：該不該遵守不公正的判決？篇幅很短。'),
    ('cosmos', 14565, 'Cosmos, Vol. 1', '宇宙（第一卷）', 'Alexander von Humboldt（E. C. Otté 英譯，1849）', '高級', '德國博物學家洪堡想用一本書描述整個自然界：從星雲、地球到氣候和生物，是十九世紀最暢銷的科學著作。'),
    ('bourrienne-napoleon', 3567, 'Memoirs of Napoleon Bonaparte', '拿破崙回憶錄', 'Louis Antoine Fauvelet de Bourrienne（1829–1831）', '高級', '拿破崙的同學兼私人秘書布里昂回憶他從軍校到稱帝的經過，近距離看一個人的野心和性格。'),
    ('twelve-years-slave', 45631, 'Twelve Years a Slave', '為奴十二年', 'Solomon Northup（1853）', '中高級', '紐約的自由黑人諾瑟普被綁架賣到路易斯安那，當了十二年奴隸才重獲自由，親筆寫下的真實經歷。'),
    # ('euclid', 21076,  古騰堡只有 TeX／PDF 版，抓不到
    # ('euclid', 21076, 'The First Six Books of the Elements of Euclid', '幾何原本（前六卷）', 'Euclid（John Casey 編譯，1885）', '高級', '兩千多年來最有名的數學教科書：從定義、公設一步步證明平面幾何的定理。'),
    ('de-officiis', 47001, 'De Officiis (On Duties)', '論義務', 'Cicero（Walter Miller 英譯，1913）', '高級', '西塞羅寫給兒子的信：什麼是正直、什麼是有利，兩者衝突時該怎麼選，影響了後來兩千年的西方倫理學。'),
    ('treasure-seekers', 770, 'The Story of the Treasure Seekers', '尋寶的孩子', 'E. Nesbit（1899）', '初中級', '家道中落的六個孩子想盡辦法幫家裡「找寶藏」：挖地、當偵探、辦報紙，每一章都是一場好笑的冒險。'),
    ('enchanted-castle', 3536, 'The Enchanted Castle', '魔法城堡', 'E. Nesbit（1907）', '初中級', '放假的三兄妹在城堡花園裡遇到「公主」和一只能讓人隱形的戒指，願望一個個成真卻越弄越亂。'),
    ('swiss-family', 3836, 'The Swiss Family Robinson', '海角一樂園', 'Johann David Wyss（舊英譯）', '中級', '瑞士一家六口遇到船難，漂到無人島上，靠智慧和合作蓋樹屋、養動物，把荒島變成家。'),
    ('hans-brinker', 764, 'Hans Brinker; or, The Silver Skates', '銀冰鞋', 'Mary Mapes Dodge（1865）', '初中級', '荷蘭窮人家的兄妹想參加溜冰比賽贏得銀冰鞋，同時想辦法救治生病的父親；也介紹荷蘭的風土民情。'),
    ('black-arrow', 848, 'The Black Arrow', '黑箭', 'Robert Louis Stevenson（1888）', '中級', '英國玫瑰戰爭時期，少年迪克發現監護人殺了自己的父親，加入森林裡的「黑箭」綠林好漢復仇。'),
    ('rob-roy', 7025, 'Rob Roy', '羅布・羅伊', 'Sir Walter Scott（1817）', '高級', '英格蘭青年到蘇格蘭高地，遇上傳奇綠林人物羅布・羅伊，捲進家族陰謀和詹姆斯黨的叛亂。'),
    ('ben-hur', 2145, 'Ben-Hur: A Tale of the Christ', '賓漢', 'Lew Wallace（1880）', '中高級', '猶太貴族賓漢被好友陷害成為划槳奴隸，經過海戰和著名的戰車比賽向羅馬人復仇，故事和耶穌的一生交錯。'),
    ('captain-blood', 1965, 'Captain Blood', '鐵血船長', 'Rafael Sabatini（1922）', '中級', '英國醫生彼得・布拉德被冤枉判刑、賣到加勒比海當奴隸，逃出來後成為最有名的海盜船長。'),
    ('scaramouche', 1947, 'Scaramouche', '美人如玉劍如虹', 'Rafael Sabatini（1921）', '中級', '法國大革命前，年輕律師為好友報仇，躲進流浪劇團當丑角，又成了劍術高手和革命演說家。開頭第一句很有名。'),
    ('lorna-doone', 840, 'Lorna Doone', '洛娜・杜恩', 'R. D. Blackmore（1869）', '中高級', '十七世紀英格蘭西南部的荒原上，農家青年約翰愛上強盜家族杜恩家的養女洛娜；浪漫的歷史愛情小說。'),
    ('sanger-new-race', 8660, 'Woman and the New Race', '女性與新種族（18+）', 'Margaret Sanger（1920）', '高級', '美國節育運動推手桑格主張女性要能自己決定生不生、生幾個，書裡談性、婚姻和生育自由；她當年的優生學觀點今天爭議很大。'),
    ('sanger-case', 54599, 'The Case for Birth Control', '節育的理由（18+）', 'Margaret Sanger（1917）', '高級', '桑格為了打官司整理的資料集：醫師意見、各國數據和當時家庭的真實處境，說明為什麼應該讓夫妻合法取得節育資訊。'),
    ('xiaojing-legge', 0, 'The Hsiao King (Classic of Filial Piety)', '孝經（理雅各英譯）', 'James Legge 英譯（1879）；sacred-texts.com', '高級', '孔子和學生曾子談孝道：從天子到平民各該怎麼孝順，共十八章，是中國傳統教育的基本書。'),
    ('lawrence-practice', 0, 'The Practice of the Presence of God', '與神同在的操練', 'Brother Lawrence（舊英譯）；ccel.org', '中級', '十七世紀巴黎修道院的廚房修士勞倫斯，說他在洗碗做飯時也和在教堂祈禱一樣；四次談話加十五封信。'),
    ('hollingworth-periodicity', 0, 'Functional Periodicity', '女性的週期與能力', 'Leta S. Hollingworth（1914）；psychclassics.yorku.ca', '高級', '霍林沃斯的博士論文：用測驗證明月經期間女性的思考和動作能力並沒有變差，推翻當時「女人每個月有幾天不能工作」的偏見。'),
    ('thorndike-transfer', 0, 'The Influence of Improvement in One Mental Function upon the Efficiency of Other Functions', '學習遷移實驗', 'E. L. Thorndike & R. S. Woodworth（1901）；psychclassics.yorku.ca', '高級', '練好一種能力，會讓其他能力也變好嗎？桑代克和伍德沃斯的實驗發現遷移很有限，動搖了「學拉丁文能訓練頭腦」的觀念。'),
    ('yerkes-dodson', 0, 'The Relation of Strength of Stimulus to Rapidity of Habit-Formation', '刺激強度與學習速度', 'R. M. Yerkes & J. D. Dodson（1908）；psychclassics.yorku.ca', '高級', '用老鼠做的實驗：刺激太弱或太強學得都慢，中等最好，後來被稱為「葉杜二氏法則」，常用來解釋壓力和表現。'),
    ('yerkes-pavlov', 0, 'The Method of Pawlow in Animal Psychology', '巴夫洛夫的動物心理學方法', 'R. M. Yerkes & S. Morgulis（1909）；psychclassics.yorku.ca', '高級', '最早把巴夫洛夫條件反射實驗介紹給英語世界的文章，說明方法、儀器和可以研究的問題。'),
    ('baldwin-reaction', 0, 'Types of Reaction', '反應的類型', 'James Mark Baldwin（1895–1896）；psychclassics.yorku.ca', '高級', '鮑德溫認為人的反應時間有「感覺型」和「動作型」的差別，跟鐵欽納展開一場有名的論戰；收兩篇文章。'),
    ('baldwin-tests', 0, 'Physical and Mental Tests', '身體與心理測驗', 'J. M. Baldwin, J. McK. Cattell & J. Jastrow（1898）；psychclassics.yorku.ca', '高級', '美國心理學會的委員會建議大學該做哪些身體和心理測驗，可以看到智力測驗出現前心理學家怎麼量人。'),
    ('baldwin-lab', 0, 'The Psychological Laboratory in the University of Toronto', '多倫多大學的心理學實驗室', 'James Mark Baldwin（1893）；psychclassics.yorku.ca', '高級', '鮑德溫介紹他在多倫多建立的英語世界最早的心理學實驗室之一：設備、實驗和教學方式。'),
    ('freud-history', 0, 'The History of the Psychoanalytic Movement', '精神分析運動史', 'Sigmund Freud（A. A. Brill 英譯，1917）；psychclassics.yorku.ca', '高級', '佛洛伊德自己回顧精神分析怎麼誕生，以及他和阿德勒、榮格分道揚鑣的經過。'),
    ('red-black', 44747, 'The Red and the Black', '紅與黑', 'Stendhal（Horace B. Samuel 英譯，1916）', '高級', '木匠的兒子于連聰明又有野心，靠當家庭教師和神學院打進上流社會，在兩段感情裡一路往上爬；斯湯達爾的心理小說代表作。'),
    ('chekhov-darling', 13416, 'The Darling and Other Stories', '可愛的人（契訶夫短篇集一）', 'Anton Chekhov（Constance Garnett 英譯，1916）', '中高級', '契訶夫短篇集第一卷：〈可愛的人〉裡的女人總是把丈夫的想法當成自己的想法，還有〈六號病房〉等名篇。'),
    ('chekhov-wife', 1883, 'The Wife and Other Stories', '妻子（契訶夫短篇集五）', 'Anton Chekhov（Constance Garnett 英譯，1918）', '中高級', '契訶夫短篇集第五卷：〈妻子〉、〈跳來跳去的女人〉等，寫婚姻裡的隔閡和小人物的處境。'),
    ('woodlanders', 482, 'The Woodlanders', '林地居民', 'Thomas Hardy（1887）', '中高級', '林區小村裡，木匠吉爾斯默默愛著從城裡讀書回來的葛蕾絲，她卻嫁給了風流的醫生。'),
    ('greenwood-tree', 2662, 'Under the Greenwood Tree', '綠蔭下', 'Thomas Hardy（1872）', '中級', '鄉村教堂樂隊快被風琴取代，新來的女教師同時被三個男人追求；哈代最輕鬆溫馨的一本。'),
    ('barchester', 3409, 'Barchester Towers', '巴徹斯特大教堂', 'Anthony Trollope（1857）', '高級', '新主教上任，主教夫人和她的牧師心腹想掌控整個教區，老派教士奮起反擊；英國小鎮教會政治的諷刺喜劇。'),
    ('way-we-live', 5231, 'The Way We Live Now', '如今世道', 'Anthony Trollope（1875）', '高級', '神祕的金融家梅爾莫特在倫敦呼風喚雨，貴族和投機客都想沾他的光，直到泡沫破裂；寫的是一百五十年前的「金融詐騙」。'),
    ('daniel-deronda', 7469, 'Daniel Deronda', '丹尼爾・德隆達', 'George Eliot（1876）', '高級', '賭桌上相遇的兩個人：嫁錯人的美麗女子關德琳，和逐漸發現自己猶太身世的青年德隆達；喬治・艾略特最後一部小說。'),
    ('no-name', 1438, 'No Name', '無名氏', 'Wilkie Collins（1862）', '中高級', '父母死後，姊妹倆才知道自己是「私生女」，法律上沒有名字也沒有繼承權；妹妹瑪格達蓮決定用盡手段奪回財產。'),
    ('armadale', 1895, 'Armadale', '阿瑪代爾', 'Wilkie Collins（1866）', '高級', '兩個同名叫阿瑪代爾的年輕人、一個預言般的夢，和一位美麗又危險的紅髮女子；柯林斯最複雜的懸疑小說。'),
    ('catriona', 589, 'Catriona', '卡特麗娜', 'Robert Louis Stevenson（1893）', '中高級', '《綁架》的續集：大衛・貝爾福想為一宗冤案作證，捲進政治陰謀，也愛上了高地女孩卡特麗娜。'),
    ('light-failed', 2876, 'The Light that Failed', '消失的光', 'Rudyard Kipling（1891）', '中高級', '從蘇丹戰場回來成名的畫家迪克，愛著童年玩伴梅西，卻漸漸失明；吉卜林的第一部長篇小說。'),
    ('tono-bungay', 718, 'Tono-Bungay', '托諾－邦蓋', 'H. G. Wells（1909）', '高級', '藥劑師舅舅發明了一種沒什麼用的「神奇補藥」，靠廣告賺進大把鈔票；威爾斯諷刺廣告和投機的英國社會。'),
    ('food-gods', 11696, 'The Food of the Gods', '眾神的食物', 'H. G. Wells（1904）', '中高級', '兩個科學家發明讓生物不斷長大的食物，結果出現巨大的雞、老鼠，還有巨人小孩，舊世界和新巨人起了衝突。'),
    ('victory', 6378, 'Victory', '勝利', 'Joseph Conrad（1915）', '高級', '厭世的瑞典人海斯特住在南洋小島，帶走一個被欺負的樂團女孩，三個惡棍卻找上門來。'),
    ('typhoon', 1142, 'Typhoon', '颱風', 'Joseph Conrad（1902）', '中高級', '木訥的船長麥克沃不肯繞路，硬是把載滿中國苦力的蒸汽船開進颱風；康拉德寫海上風暴最精彩的中篇。'),
    ('shadow-line', 451, 'The Shadow-Line', '陰影線', 'Joseph Conrad（1917）', '中高級', '年輕人第一次當船長，船卻在暹羅灣無風停住，船員病倒、藥品失蹤；跨過「陰影線」從青年變成大人。'),
    ('custom-country', 11052, 'The Custom of the Country', '國家風俗', 'Edith Wharton（1913）', '高級', '中西部女孩安汀美麗又野心勃勃，在紐約和巴黎一次次結婚、離婚往上爬；華頓諷刺金錢和上流社會。'),
    ('washington-square', 2870, 'Washington Square', '華盛頓廣場', 'Henry James（1880）', '中級', '木訥的富家女凱瑟琳愛上英俊卻沒錢的莫里斯，精明的醫生父親認定他是為了錢；篇幅不長、很好入門。'),
    ('blithedale', 2081, 'The Blithedale Romance', '福谷傳奇', 'Nathaniel Hawthorne（1852）', '高級', '一群理想主義者到鄉下建立共同生活的農場，詩人敘述者看著改革家和兩個女人之間的感情糾葛走向悲劇。'),
    ('marble-faun', 2181, 'The Marble Faun', '大理石牧神', 'Nathaniel Hawthorne（1860）', '高級', '羅馬的四個年輕藝術家，一個像神話牧神般天真的義大利青年，為了心愛的女人犯下罪行。'),
    ('gilded-age', 3178, 'The Gilded Age', '鍍金時代', 'Mark Twain & Charles Dudley Warner（1873）', '高級', '一家人做著發財夢，捲進國會議員的賄賂和土地投機；美國歷史上的「鍍金時代」就是從這本書得名。'),
    ('tramp-abroad', 119, 'A Tramp Abroad', '浪跡海外', 'Mark Twain（1880）', '中高級', '馬克・吐溫到德國、瑞士、義大利「徒步旅行」（其實大多坐車），還有那篇有名的〈可怕的德語〉。'),
    ('following-equator', 2895, 'Following the Equator', '赤道環遊記', 'Mark Twain（1897）', '中高級', '馬克・吐溫晚年環球演講之旅，花很多篇幅寫澳洲、紐西蘭，也去了印度和南非。'),
    ('sea-wolf', 1074, 'The Sea-Wolf', '海狼', 'Jack London（1904）', '中高級', '文弱的評論家落海被捕海豹船救起，船長「狼」拉森強壯、殘酷又愛讀哲學，逼他在船上做苦工。'),
    ('mcteague', 165, 'McTeague', '麥克提格', 'Frank Norris（1899）', '高級', '舊金山的牙醫麥克提格娶了中了彩券的崔娜，金錢慢慢毀掉一切；美國自然主義小說代表作。'),
    ('five-peppers', 2770, 'Five Little Peppers and How They Grew', '五個小胡椒', 'Margaret Sidney（1881）', '初級', '寡婦和五個孩子住在小屋裡，日子很窮卻很快樂；簡單溫暖的美國兒童故事。'),
    ('daddy-long-legs', 157, 'Daddy-Long-Legs', '長腿叔叔', 'Jean Webster（1912）', '初中級', '孤兒院的茱蒂被一位神祕的贊助人送去上大學，條件是每個月寫信給他；全書幾乎都是她俏皮的信。'),
    ('nils', 10935, 'The Wonderful Adventures of Nils', '騎鵝歷險記', 'Selma Lagerlöf（Velma Swanston Howard 英譯，1907）', '中級', '調皮的男孩尼爾斯被變小，騎著鵝跟雁群飛遍瑞典；諾貝爾文學獎得主拉格洛夫寫給孩子的地理書。'),
    ('eugenie-grandet', 1715, 'Eugénie Grandet', '歐也妮・葛朗台', 'Honoré de Balzac（舊英譯）', '中高級', '吝嗇鬼老葛朗台把錢看得比什麼都重，女兒歐也妮愛上落難的堂弟，把積蓄全給了他；巴爾札克最有名的小說之一。'),
    ('stendhal-love', 53720, 'On Love', '論愛情（18+）', 'Stendhal（P. S. & C. N. S. Woolf 英譯，1915）', '高級', '斯湯達爾分析愛情怎麼產生：像樹枝放進鹽礦裡長滿結晶一樣，戀人會把對方想得越來越完美，這就是有名的「結晶作用」。'),
    ('balzac-marriage', 16205, 'The Physiology of Marriage', '婚姻生理學（18+）', 'Honoré de Balzac（舊英譯）', '高級', '巴爾札克年輕時寫的諷刺小書，用半科學、半玩笑的口吻教丈夫怎麼防止妻子外遇，談婚姻、慾望和兩性心理。'),
    ('polynesian-myth', 0, 'Polynesian Mythology', '玻里尼西亞神話', 'Sir George Grey（1854）；sacred-texts.com', '中高級', '紐西蘭總督格雷聽毛利族長講述後整理的傳說：天地父母被分開、英雄毛伊釣起北島、祖先划獨木舟來到紐西蘭。'),
    ('witmer-clinical', 0, 'Clinical Psychology', '臨床心理學', 'Lightner Witmer（1907）；psychclassics.yorku.ca', '高級', '創造「臨床心理學」這個詞的維特默，介紹他在賓州大學開的第一間心理診所，幫助學習有困難的孩子。'),
    ('munsterberg-witness', 0, 'On the Witness Stand', '證人席上的心理學', 'Hugo Münsterberg（1908）；psychclassics.yorku.ca', '高級', '證人的記憶可靠嗎？為什麼有人會認罪卻是假的？哈佛心理學家明斯特伯格把心理學帶進法庭的開山之作。'),
    ('munsterberg-industrial', 0, 'Psychology and Industrial Efficiency', '心理學與工業效率', 'Hugo Münsterberg（1913）；psychclassics.yorku.ca', '高級', '工業心理學的第一本書：怎麼用測驗挑選電車司機和電話接線員、單調工作和疲勞，以及廣告怎麼影響人。'),
    ('spearman-g', 0, "'General Intelligence,' Objectively Determined and Measured", '一般智力的測定', 'Charles Spearman（1904）；psychclassics.yorku.ca', '高級', '斯皮爾曼發現各種考試成績彼此相關，提出「g 因素」（一般智力），也是因素分析的起點。'),
    ('cattell-time', 0, 'The Time Taken Up by Cerebral Operations', '大腦運作需要多少時間', 'James McKeen Cattell（1886–1887）；psychclassics.yorku.ca', '高級', '卡特爾在萊比錫實驗室量測人認字、辨色、聯想要花多少毫秒，是反應時間研究的經典。'),
    ('galton-heredity', 0, 'Hereditary Talent and Character; History of Twins', '遺傳的才能與雙胞胎的故事', 'Francis Galton（1865、1875）；psychclassics.yorku.ca', '高級', '達爾文的表弟高爾頓研究才能是不是會遺傳，並最早用雙胞胎比較「先天和後天」；他的優生學主張今天爭議很大。'),
    ('jastrow-community', 0, 'Community of Ideas of Men and Women', '男女想法的共通性', 'Joseph Jastrow（1896）；psychclassics.yorku.ca', '高級', '賈斯特羅讓大學男女生各寫下一百個字，比較兩性的聯想有什麼不同，是早期研究性別差異的實驗。'),
    ('psych-autobiographies', 0, 'Autobiographies from A History of Psychology in Autobiography', '心理學家自傳選', 'R. S. Woodworth、M. F. Washburn、C. Lloyd Morgan（1930）；psychclassics.yorku.ca', '高級', '三位心理學家自己寫的生平：伍德沃斯、第一位獲心理學博士的美國女性沃什伯恩、提出「摩根準則」的摩根。'),
    ('ladd-franklin-women', 0, 'Endowed Professorships for Women; Fellowships for Women', '為女性設立教職與獎學金', 'Christine Ladd-Franklin（1904、1908）；psychclassics.yorku.ca', '高級', '邏輯學家兼心理學家拉德－富蘭克林呼籲大學為女性設立講座和獎學金，看見百年前女性做研究的困難。'),
    ('pair-blue-eyes', 224, 'A Pair of Blue Eyes', '一雙藍眼睛', 'Thomas Hardy（1873）', '中高級', '牧師的女兒艾爾芙麗德先後愛上年輕建築師和他的老師，在康瓦爾海崖上一段左右為難的愛情；還有文學史上最早的「懸崖吊人」場景。'),
    ('chekhov-love', 13414, 'Love and Other Stories', '愛情（契訶夫短篇集）', 'Anton Chekhov（Constance Garnett 英譯，1922）', '中高級', '契訶夫短篇集：〈關於愛情〉〈套中人〉〈醋栗〉三部曲等，平淡的日常裡藏著人生的遺憾。'),
    ('barry-lyndon', 4558, 'The Memoirs of Barry Lyndon, Esq.', '巴里・林登', 'William Makepeace Thackeray（1844）', '高級', '愛爾蘭青年巴里靠賭博、決鬥和騙婚往上爬，自吹自擂地講自己的「光榮事蹟」；薩克萊的諷刺小說，後來拍成名片。'),
    ('kenilworth', 1606, 'Kenilworth', '肯納爾沃思堡', 'Sir Walter Scott（1821）', '高級', '伊莉莎白女王的寵臣萊斯特伯爵祕密娶了艾美，為了前途不敢公開，悲劇在女王造訪城堡時爆發。'),
    ('dombey', 821, 'Dombey and Son', '董貝父子', 'Charles Dickens（1848）', '高級', '驕傲的商人董貝只在乎能繼承事業的兒子，冷落了女兒佛羅倫斯；直到家業崩塌，他才看見真正愛他的人。'),
    ('barnaby-rudge', 917, 'Barnaby Rudge', '巴納比・拉奇', 'Charles Dickens（1841）', '高級', '以 1780 年倫敦反天主教暴動為背景，單純的青年巴納比和他的烏鴉被捲進暴民之中；狄更斯的歷史小說。'),
    ('chuzzlewit', 968, 'Martin Chuzzlewit', '馬丁・朱述爾維特', 'Charles Dickens（1844）', '高級', '一個自私家族爭奪老人的遺產，年輕的馬丁跑到美國闖蕩吃足苦頭；還有英國文學最有名的偽君子裴克斯尼夫。'),
    ('henry-esmond', 2511, 'The History of Henry Esmond', '亨利・艾斯蒙德', 'William Makepeace Thackeray（1852）', '高級', '十七、八世紀之交的英國，孤兒艾斯蒙德在貴族家長大，經歷戰爭和詹姆斯黨陰謀；用十八世紀的文體寫成。'),
    ('joseph-andrews', 9609, 'Joseph Andrews', '約瑟夫・安德魯斯', 'Henry Fielding（1742）', '高級', '男僕約瑟夫拒絕女主人的誘惑被趕出門，和天真的牧師亞當斯一路走回鄉下找愛人；菲爾丁的喜劇小說。'),
    ('tristram-shandy', 1079, 'The Life and Opinions of Tristram Shandy, Gentleman', '項狄傳', 'Laurence Sterne（1759–1767）', '高級', '敘述者說要講自己的一生，結果寫了好幾卷都還沒出生；充滿離題、空白頁和怪符號，被稱為最早的「實驗小說」。'),
    ('sentimental-journey', 804, 'A Sentimental Journey Through France and Italy', '多情客遊記', 'Laurence Sterne（1768）', '高級', '牧師約里克遊法國，不寫名勝古蹟，只寫路上遇到的人和自己的感受；「感傷主義」一詞就從這裡流行起來。'),
    ('plague-year', 376, 'A Journal of the Plague Year', '大疫年紀事', 'Daniel Defoe（1722）', '高級', '笛福假託一個倫敦馬鞍商，記錄 1665 年倫敦大瘟疫：封鎖、死亡數字、逃難和謠言，讀起來像新聞紀實。'),
    ('taras-bulba', 1197, 'Taras Bulba', '塔拉斯・布爾巴', 'Nikolai Gogol（Isabel F. Hapgood 英譯，1886）', '中高級', '烏克蘭哥薩克老英雄塔拉斯帶兩個兒子上戰場打波蘭人，小兒子卻愛上了敵方的女子；果戈里的歷史中篇。'),
    ('william-tell', 6788, 'William Tell', '威廉・泰爾', 'Friedrich Schiller（Theodore Martin 英譯）', '中高級', '瑞士神射手泰爾被暴君逼著射兒子頭上的蘋果，引發瑞士各州起義；席勒的最後一部完成劇作。'),
    ('conquest-peru', 1209, 'History of the Conquest of Peru', '祕魯征服史', 'William H. Prescott（1847）', '高級', '普雷斯科特寫印加帝國的興盛，以及皮薩羅帶著不到兩百人征服帝國、俘虜皇帝阿塔瓦爾帕的經過。'),
    ('oregon-trail', 1015, 'The Oregon Trail', '奧勒岡小徑', 'Francis Parkman（1849）', '中高級', '哈佛畢業的帕克曼 1846 年跟著拓荒者和蘇族印第安人走過大平原，記錄野牛、草原和西部生活。'),
    ('french-revolution', 1301, 'The French Revolution: A History', '法國大革命', 'Thomas Carlyle（1837）', '高級', '卡萊爾用像史詩、像戲劇的筆法寫法國大革命，從攻陷巴士底到恐怖統治；文字激昂，是英文散文名著。'),
    ('locke-essay', 10615, 'An Essay Concerning Humane Understanding, Vol. 1', '人類理解論（第一卷）', 'John Locke（1690）', '高級', '洛克主張人心生來像一張白紙，所有知識都來自經驗，是英國經驗主義的奠基之作。'),
    ('utilitarianism', 11224, 'Utilitarianism', '效益主義', 'John Stuart Mill（1863）', '高級', '彌爾說明「最大多數人的最大幸福」：快樂有高低之分，正義和效益怎麼調和；篇幅不長、論證清楚。'),
    ('genealogy-morals', 52319, 'The Genealogy of Morals', '道德系譜學', 'Friedrich Nietzsche（Horace B. Samuel 英譯，1913）', '高級', '尼采追問「善惡」從哪裡來：主人道德和奴隸道德、罪疚感和禁慾理想，三篇論文。'),
    ('berkeley-dialogues', 4724, 'Three Dialogues between Hylas and Philonous', '海拉斯與費羅諾斯對話三篇', 'George Berkeley（1713）', '高級', '「存在就是被感知」：柏克萊用兩個人的對話論證物質不存在、只有心靈和觀念，寫得像辯論一樣好讀。'),
    ('monadology', 0, 'The Monadology', '單子論', 'G. W. Leibniz（Robert Latta 英譯，1898）', '高級', '萊布尼茲用九十條短短的論點說明宇宙由「單子」組成，以及「預定和諧」和「這是所有可能世界中最好的一個」。'),
    ('twenty-thousand', 164, 'Twenty Thousand Leagues under the Sea', '海底兩萬里', 'Jules Verne（舊英譯）', '中級', '生物學家阿羅納斯被尼莫船長的潛水艇鸚鵡螺號俘虜，跟著環遊海底世界：珊瑚森林、亞特蘭提斯、巨型章魚。'),
    ('romola', 24020, 'Romola', '羅慕拉', 'George Eliot（1863）', '高級', '十五世紀的佛羅倫斯，學者的女兒羅慕拉嫁給聰明又自私的希臘青年，薩佛納羅拉的宗教改革掀起風暴。'),
    ('felix-holt', 40882, 'Felix Holt, the Radical', '激進派費利克斯・霍爾特', 'George Eliot（1866）', '高級', '1832 年改革法案後的英國小鎮選舉，正直的工人費利克斯和繼承權之謎牽動兩個家庭。'),
    ('pompeii', 1565, 'The Last Days of Pompeii', '龐貝城的末日', 'Edward Bulwer-Lytton（1834）', '中高級', '維蘇威火山爆發前的龐貝城：希臘青年、盲眼賣花女、邪惡的埃及祭司，最後一起面對火山灰。'),
    ('westward-ho', 1860, 'Westward Ho!', '向西去！', 'Charles Kingsley（1855）', '高級', '伊莉莎白時代的德文郡青年跟著德瑞克等航海家出海，到南美洲和西班牙人作戰，最後迎戰無敵艦隊。'),
    ('tom-brown', 1480, "Tom Brown's School Days", '湯姆求學記', 'Thomas Hughes（1857）', '中級', '湯姆進了拉格比公學，學會打橄欖球、對抗霸凌的學長、交到一輩子的朋友；英國校園小說的始祖。'),
    ('coral-island', 646, 'The Coral Island', '珊瑚島', 'R. M. Ballantyne（1857）', '初中級', '三個少年船難後漂到南太平洋的珊瑚島，抓魚、爬椰子樹、遇上海盜；維多利亞時代的冒險經典。'),
    ('east-lynne', 3322, 'East Lynne', '東林怨', 'Ellen Wood（1861）', '中高級', '伊莎貝爾夫人誤會丈夫、跟人私奔，後來毀容後隱姓埋名回到自己家當孩子的家庭教師；十九世紀最暢銷的通俗劇。'),
    ('lady-audley', 8954, "Lady Audley's Secret", '奧德利夫人的祕密', 'Mary Elizabeth Braddon（1862）', '中級', '美麗的新任奧德利夫人過去是誰？姪子羅伯特追查朋友的失蹤，揭開她隱藏的身分；早期的懸疑小說。'),
    ('uncle-silas', 14851, 'Uncle Silas', '賽拉斯叔叔', 'J. Sheridan Le Fanu（1864）', '中高級', '繼承大筆財產的莫德被送去給名聲很壞的叔叔監護，陰森的古宅裡危機一步步逼近；哥德懸疑名作。'),
    ('melmoth', 53685, 'Melmoth the Wanderer, Vol. 1', '流浪者梅莫斯（第一卷）', 'Charles Maturin（1820）', '高級', '梅莫斯把靈魂賣給魔鬼換來長生，到處找人接手他的契約；故事套故事的哥德小說巔峰。'),
    ('wieland', 792, 'Wieland; or, The Transformation', '威蘭', 'Charles Brockden Brown（1798）', '高級', '賓州鄉間的一家人聽到神祕的聲音，哥哥威蘭相信是神的命令；美國最早的哥德小說之一。'),
    ('sons-lovers', 217, 'Sons and Lovers', '兒子與情人（18+）', 'D. H. Lawrence（1913）', '高級', '礦工的兒子保羅和強勢的母親關係緊密，他先後和米莉安、已婚的克萊拉相戀，卻無法完全投入；勞倫斯坦白寫愛與性的半自傳小說。'),
    ('camille', 1608, 'Camille (La Dame aux Camélias)', '茶花女（18+）', 'Alexandre Dumas fils（舊英譯）', '中級', '巴黎名交際花瑪格麗特愛上青年阿爾芒，為了他的家族名聲犧牲自己；後來改編成歌劇《茶花女》。'),
    ('legends-maui', 0, 'Legends of Maui', '毛伊的傳說', 'W. D. Westervelt（1910）；sacred-texts.com', '中級', '夏威夷和玻里尼西亞的半神英雄毛伊：釣起島嶼、撐高天空、套住太陽讓白天變長、偷火。'),
    ('hawaiian-folk', 0, 'Hawaiian Folk Tales', '夏威夷民間故事', 'Thomas G. Thrum 編（1907）；sacred-texts.com', '中級', '火山女神佩蕾、矮人梅內胡內、鯊魚人、魚神庫烏拉：二十多則夏威夷傳說和民間故事。'),
    ('volcano-legends', 0, 'Hawaiian Legends of Volcanoes', '夏威夷火山傳說', 'W. D. Westervelt（1916）；sacred-texts.com', '中級', '火山女神佩蕾一家的故事，後半部還有夏威夷火山的地質知識和基拉韋亞火山的變化。'),
    ('munsterberg-essays', 0, "The New Psychology and Harvard's Equipment; Psychology and History", '明斯特伯格論心理學兩篇', 'Hugo Münsterberg（1893、1899）；psychclassics.yorku.ca', '高級', '明斯特伯格介紹哈佛的新實驗心理學設備，並在美國心理學會演講談心理學和歷史學的界線。'),
    ('cattell-mental', 0, 'Mental Tests and Measurements', '心理測驗與測量', 'James McKeen Cattell（1890）；psychclassics.yorku.ca', '高級', '「心理測驗」（mental test）這個詞第一次出現的文章：握力、反應時間、記憶廣度等十項測驗。'),
    ('cattell-labs', 0, 'The Psychological Laboratory at Leipsic; The Psychological Laboratory; Early Psychological Laboratories', '卡特爾談早期心理學實驗室', 'James McKeen Cattell（1888、1898、1928）；psychclassics.yorku.ca', '高級', '卡特爾回憶在萊比錫跟馮德做實驗的日子，以及美國大學怎麼建立心理學實驗室。'),
    ('peirce-small', 0, 'On Small Differences of Sensation', '感覺的細微差別', 'C. S. Peirce & Joseph Jastrow（1884）；psychclassics.yorku.ca', '高級', '皮爾斯和賈斯特羅測試人能不能分辨極小的重量差異，也是最早使用隨機分派的心理學實驗。'),
    ('morgan-modification', 0, 'On Modification and Variation', '論變異與改變', 'C. Lloyd Morgan（1896）；psychclassics.yorku.ca', '高級', '摩根討論後天學到的行為能不能影響演化，和鮑德溫同時提出後來所說的「鮑德溫效應」。'),
    ('jastrow-mental', 0, 'A Study in Mental Statistics', '心理統計研究', 'Joseph Jastrow（1891）；psychclassics.yorku.ca', '高級', '賈斯特羅請學生寫下一百個字，統計人最常聯想到哪些東西，看出想法裡的「共同傾向」。'),
    ('washburn-introspection', 0, 'Introspection as an Objective Method', '內省是客觀的方法', 'Margaret Floy Washburn（1922）；psychclassics.yorku.ca', '高級', '第一位拿到心理學博士的美國女性沃什伯恩，在美國心理學會會長演說中為「內省法」辯護，回應行為主義。'),
    ('casebook-holmes', 69700, 'The Case-Book of Sherlock Holmes', '福爾摩斯檔案簿', 'Arthur Conan Doyle（1927）', '中級', '福爾摩斯最後十二個短篇：獅鬃毛、蘇塞克斯吸血鬼、三個同姓的人，有兩篇還是福爾摩斯自己當敘述者。'),
    ('his-last-bow', 2350, 'His Last Bow', '最後致意', 'Arthur Conan Doyle（1917）', '中級', '福爾摩斯退休前後的案件，最後一篇他在一戰前夕對抗德國間諜，華生也回來幫忙。'),
    ('murder-links', 58866, 'The Murder on the Links', '高爾夫球場命案', 'Agatha Christie（1923）', '中級', '白羅收到法國富翁的求救信，趕到時富翁已經死在高爾夫球場旁挖好的坑裡；海斯汀也在這本墜入情網。'),
    ('poirot-investigates', 61262, 'Poirot Investigates', '白羅出擊', 'Agatha Christie（1924）', '中級', '十一個白羅短篇：失竊的鑽石、埃及古墓的詛咒、失蹤的首相，每篇都能一次讀完。'),
    ('wisdom-father-brown', 223, 'The Wisdom of Father Brown', '布朗神父的智慧', 'G. K. Chesterton（1914）', '中高級', '矮小的天主教神父用對人性的了解破案，第二本布朗神父短篇集，充滿悖論和出人意料的結局。'),
    ('greenmantle', 559, 'Greenmantle', '綠斗篷', 'John Buchan（1916）', '中級', '《三十九級台階》的續集：漢內被派去土耳其，追查一個可能點燃整個中東的「先知」傳說，一戰間諜冒險。'),
    ('second-jungle', 1937, 'The Second Jungle Book', '叢林之書（續集）', 'Rudyard Kipling（1895）', '中級', '狼孩毛克利長大了：對抗紅狗群、帶領叢林、最後回到人類的村子；還有〈如何恐懼來到〉等故事。'),
    ('world-set-free', 1059, 'The World Set Free', '獲得解放的世界', 'H. G. Wells（1914）', '中高級', '威爾斯在 1914 年就想像「原子彈」毀滅世界各大城市，人類在廢墟中建立世界政府；「原子彈」一詞就出自這本書。'),
    ('sleeper-wakes', 775, 'When the Sleeper Wakes', '昏睡百年', 'H. G. Wells（1899）', '中高級', '一個人昏睡兩百年後醒來，發現自己的財產累積成全世界最大的財富，卻被當權者當成傀儡。'),
    ('war-in-air', 780, 'The War in the Air', '空中戰爭', 'H. G. Wells（1908）', '中高級', '騎腳踏車的小伙子意外搭上德國飛艇，目睹空軍轟炸紐約、世界大戰爆發；比一戰早六年的預言。'),
    ('gods-mars', 64, 'The Gods of Mars', '火星眾神', 'Edgar Rice Burroughs（1913）', '中級', '《火星公主》續集：約翰・卡特回到火星，發現火星人信仰的天堂其實是一個殘酷的陷阱。'),
    ('warlord-mars', 68, 'The Warlord of Mars', '火星大將軍', 'Edgar Rice Burroughs（1913–1914）', '中級', '火星三部曲完結篇：卡特追著被綁走的公主，從南極打到北極的冰原。'),
    ('tarzan', 78, 'Tarzan of the Apes', '人猿泰山', 'Edgar Rice Burroughs（1912）', '中級', '英國貴族夫婦死在非洲叢林，嬰兒被母猿養大，長成力大無窮的泰山，直到他第一次遇見白人女子珍。'),
    ('sawyer-abroad', 91, 'Tom Sawyer Abroad', '湯姆歷險記：熱氣球之旅', 'Mark Twain（1894）', '初中級', '湯姆、哈克和吉姆搭上瘋狂發明家的熱氣球，一路飛到撒哈拉沙漠和金字塔。'),
    ('sawyer-detective', 93, 'Tom Sawyer, Detective', '偵探湯姆', 'Mark Twain（1896）', '初中級', '湯姆和哈克到阿肯色州的姨丈家，卻碰上鑽石失竊和一樁謀殺，湯姆當起偵探替姨丈洗刷冤屈。'),
    ('anne-island', 51, 'Anne of the Island', '紅髮安妮：島上的安妮', 'L. M. Montgomery（1915）', '初中級', '安妮離開綠山牆去大學讀書，交新朋友、拒絕好幾個求婚者，最後才明白自己真正愛的是誰。'),
    ('rilla', 3796, 'Rilla of Ingleside', '英格塞的莉拉', 'L. M. Montgomery（1921）', '中級', '安妮的小女兒莉拉十五歲時一戰爆發，哥哥們上戰場，她在家鄉照顧戰爭孤兒，慢慢長大。'),
    ('story-girl', 5342, 'The Story Girl', '說故事的女孩', 'L. M. Montgomery（1911）', '初中級', '愛德華王子島上的一群表兄弟姊妹，聽很會說故事的莎拉講傳說和家族祕密，度過一個夏天。'),
    ('amulet', 837, 'The Story of the Amulet', '護身符的故事', 'E. Nesbit（1906）', '初中級', '四個孩子找到半個古埃及護身符，跟著它穿越時空到古埃及、巴比倫和亞特蘭提斯，尋找另一半。'),
    ('lyrical-ballads', 9622, 'Lyrical Ballads', '抒情歌謠集', 'William Wordsworth & Samuel Taylor Coleridge（1798）', '高級', '英國浪漫主義的開端：柯立芝的〈古舟子詠〉、華茲華斯的〈丁登寺〉，主張用日常語言寫詩。'),
    ('paradise-regained', 58, 'Paradise Regained', '復樂園', 'John Milton（1671）', '高級', '《失樂園》的續篇：耶穌在曠野四十天，撒但用財富、權力和知識誘惑他，全部被拒絕。'),
    ('north-boston', 3026, 'North of Boston', '波士頓以北', 'Robert Frost（1914）', '中高級', '佛洛斯特用新英格蘭農民的口語寫成的詩集：〈修牆〉（好籬笆造就好鄰居）、〈雇工之死〉。'),
    ('boys-will', 3021, "A Boy's Will", '少年的意志', 'Robert Frost（1913）', '中級', '佛洛斯特的第一本詩集，在英國出版：〈割草〉、〈牧場〉等寫鄉間和少年心事的短詩。'),
    ('duchess-malfi', 2232, 'The Duchess of Malfi', '馬爾菲公爵夫人', 'John Webster（1623）', '高級', '年輕寡婦公爵夫人祕密嫁給管家，兩個哥哥知道後展開殘酷報復；詹姆斯一世時代最有名的復仇悲劇。'),
    ('volpone', 4039, 'Volpone; or, The Fox', '狐狸', 'Ben Jonson（1606）', '高級', '威尼斯的富翁假裝快死了，讓一群想繼承遺產的人爭相送禮；本・瓊森諷刺貪婪的喜劇。'),
    ('school-scandal', 1929, 'The School for Scandal', '造謠學校', 'Richard Brinsley Sheridan（1777）', '中高級', '倫敦上流社會專門散播八卦的小圈子，兩兄弟一個偽善一個放蕩，叔叔回國偷偷試探誰才可靠。'),
    ('she-stoops', 383, 'She Stoops to Conquer', '委曲求全', 'Oliver Goldsmith（1773）', '中級', '年輕人把未婚妻家誤當成旅店，對她的父親沒大沒小，小姐乾脆假扮女僕贏得他的心；十八世紀喜劇經典。'),
    ('leonardo', 5000, 'The Notebooks of Leonardo Da Vinci', '達文西筆記', 'Leonardo da Vinci（J. P. Richter 編譯，1888）', '高級', '達文西寫給自己看的筆記：透視、光影、解剖、飛行、水流和寓言，看一個好奇心無限的頭腦怎麼思考。'),
    ('kant-practical', 5683, 'The Critique of Practical Reason', '實踐理性批判', 'Immanuel Kant（T. K. Abbott 英譯）', '高級', '康德的第二部批判：道德法則從哪裡來、什麼是自由意志，結尾「頭上的星空與心中的道德律」很有名。'),
    ('stopes-biography', 78278, 'The Authorized Life of Marie C. Stopes', '瑪麗・斯托普斯傳', 'Aylmer Maude（1924）', '高級', '托爾斯泰的英譯者莫德寫的傳記：古植物學家斯托普斯怎麼成為英國節育運動的領袖。'),
    ('radiant-motherhood', 45711, 'Radiant Motherhood', '光輝的母職（18+）', 'Marie Carmichael Stopes（1920）', '中高級', '《婚後之愛》的續篇，寫給準備生孩子的夫妻：懷孕期間的性與親密、身體變化和伴侶怎麼互相照顧。'),
    ('lost-girl', 23727, 'The Lost Girl', '迷途的女孩（18+）', 'D. H. Lawrence（1920）', '高級', '礦區小鎮的老小姐艾爾維娜不甘心過平凡日子，跟著巡迴劇團的義大利男人私奔到山村；勞倫斯坦白寫女性的慾望。'),
    ('trespasser', 9498, 'The Trespasser', '侵入者（18+）', 'D. H. Lawrence（1912）', '高級', '已婚的小提琴手和年輕的學生在懷特島度過五天激情假期，回家後一切都崩潰了；勞倫斯的第二部小說。'),
    ('inca-rites', 0, 'Narratives of the Rites and Laws of the Yncas', '印加的祭典與律法', 'Clements R. Markham 英譯（1873）；sacred-texts.com', '高級', '西班牙征服後的神父和印加後裔記錄的印加神話、太陽祭典和宗教習俗，是研究印加帝國的重要史料。'),
    ('nigeria-folk', 0, 'Folk Stories from Southern Nigeria', '奈及利亞南部民間故事', 'Elphinstone Dayrell（1910）；sacred-texts.com', '初中級', '四十則奈及利亞故事：為什麼蝙蝠晚上才飛、太陽和月亮為什麼住在天上，聰明的烏龜常常是主角。'),
    ('xhosa-folklore', 0, 'Kaffir (Xhosa) Folk-Lore', '科薩族民間故事', 'George McCall Theal（1886）；sacred-texts.com', '中級', '南非科薩族的故事和諺語：會產奶的鳥、五個頭的蛇、聰明的小騙子赫拉坎亞納。'),
    ('hausa-folklore', 0, 'Hausa Folklore', '豪薩族民間故事', 'Maalam Shaihu 口述、R. S. Rattray 英譯（1913）；sacred-texts.com', '中級', '西非豪薩族的二十一則故事：蜘蛛的由來、騎鬣狗去麥加的醫生、鹽小姐和胡椒小姐。'),
    ('bushman-folklore', 0, 'Specimens of Bushman Folklore', '布希曼人民間故事', 'W. H. I. Bleek & L. C. Lloyd（1911）；sacred-texts.com', '中高級', '南非布希曼（桑）人口述的故事和習俗：螳螂神、做出星星的女孩、死亡的起源，是世界上最古老的口傳文化之一。'),
    ('south-african-folk', 0, 'South African Folk-Tales', '南非民間故事', 'James A. Honey（1910）；sacred-texts.com', '初中級', '四十多則南非動物寓言：狡猾的胡狼騙獅子、猴子的小提琴、死亡是怎麼來的。'),
    ('fjort-folklore', 0, 'Notes on the Folklore of the Fjort', '剛果費約特人的民間故事', 'R. E. Dennett（1898）；sacred-texts.com', '中級', '剛果河口一帶的故事、歌謠和習俗：消失的妻子、雙胞胎兄弟、蜘蛛怎麼贏得天神的女兒。'),
    ('black-mans-mind', 0, "At the Back of the Black Man's Mind", '西非人的思想世界', 'R. E. Dennett（1906）；sacred-texts.com', '高級', '在剛果住了幾十年的英國商人記錄巴維利人和貝寧人的國王選舉、法律、聖樹聖地和宇宙觀。書裡有些看法帶著當時殖民者的偏見。'),
    ('religion-myth', 0, 'Religion and Myth', '宗教與神話', 'James Macdonald（1883）；sacred-texts.com', '高級', '在南部非洲傳教的麥唐納比較各地的祭祀、禁忌、巫術和豐收節慶，討論宗教怎麼產生。'),
    ('du-bois-negro', 0, 'The Negro', '黑人簡史', 'W. E. B. Du Bois（1915）；sacred-texts.com', '高級', '杜波依斯寫的非洲與非洲人後裔簡史：古埃及和衣索比亞、尼日河的伊斯蘭王國、大辛巴威、奴隸貿易到美國的黑人問題。'),
    ('lost-world', 139, 'The Lost World', '失落的世界', 'Arthur Conan Doyle（1912）', '中級', '脾氣火爆的查林傑教授帶隊深入南美高原，發現恐龍和猿人還活著；福爾摩斯作者寫的冒險科幻經典。'),
    ('white-company', 903, 'The White Company', '白衣兵團', 'Arthur Conan Doyle（1891）', '中高級', '百年戰爭時代，修道院長大的年輕人加入英格蘭弓箭手傭兵團，跟著騎士到法國和西班牙打仗。'),
    ('five-weeks-balloon', 3526, 'Five Weeks in a Balloon', '氣球上的五星期', 'Jules Verne（1863）', '中級', '凡爾納第一部冒險小說：三個英國人搭熱氣球橫越非洲，躲過暴風、沙漠和部落戰爭，去找尼羅河源頭。'),
    ('michael-strogoff', 1842, 'Michael Strogoff', '沙皇的信使', 'Jules Verne（1876）', '中級', '韃靼人叛亂切斷西伯利亞，沙皇派信使穿越幾千公里敵區送密信；一路有背叛、追殺和真正的勇氣。'),
    ('kingdom-god-within', 4602, 'The Kingdom of God Is Within You', '天國在你心中', 'Leo Tolstoy（1894）；Constance Garnett 英譯', '高級', '托爾斯泰主張用愛與不抵抗取代暴力和國家強制，這本書後來深深影響了甘地。'),
    ('inspector-general', 3735, 'The Inspector-General', '欽差大臣', 'Nikolai Gogol（1836）', '中級', '小鎮官員把一個欠錢的年輕人誤當成微服出巡的欽差，爭著巴結送錢；俄國最有名的諷刺喜劇。'),
    ('glimpses-japan', 8130, 'Glimpses of Unfamiliar Japan', '陌生日本的一瞥', 'Lafcadio Hearn（1894）', '中高級', '小泉八雲剛到日本時的見聞：松江的寺廟、節慶、學校和人情，是明治日本最生動的紀錄之一。'),
    ('post-office', 6523, 'The Post Office', '郵局', 'Rabindranath Tagore（1912）', '初中級', '泰戈爾的短劇：生病不能出門的男孩坐在窗邊，跟路過的人聊天，等著國王寄信給他。'),
    ('good-soldier', 2775, 'The Good Soldier', '好兵', 'Ford Madox Ford（1915）', '高級', '美國人回想兩對夫婦在德國溫泉小鎮九年的交情，才慢慢發現看似完美的友誼底下全是外遇和謊言。'),
    ('heretics', 470, 'Heretics', '異端', 'G. K. Chesterton（1905）', '高級', '卻斯特頓逐一反駁蕭伯納、威爾斯、吉卜林等同代作家的想法，機智又好辯。'),
    ('sesame-lilies', 1293, 'Sesame and Lilies', '芝麻與百合', 'John Ruskin（1865）', '高級', '拉斯金兩篇演講：怎麼讀書才算真的讀、女性的教育和角色（觀點屬於維多利亞時代）。'),
    ('culture-anarchy', 4212, 'Culture and Anarchy', '文化與無政府', 'Matthew Arnold（1869）', '高級', '阿諾德認為「文化」就是追求世上最好的思想與言論，用它來對抗社會的粗俗和分裂。'),
    ('sartor-resartus', 1051, 'Sartor Resartus', '衣裳哲學', 'Thomas Carlyle（1836）', '高級', '卡萊爾假託一位德國教授寫「衣服哲學」，其實在談信仰、社會制度和人生意義；風格怪誕。'),
    ('heroes-hero-worship', 1091, 'On Heroes, Hero-Worship, and the Heroic in History', '英雄與英雄崇拜', 'Thomas Carlyle（1841）', '高級', '六場演講談歷史上的英雄：從北歐神祇、穆罕默德、但丁、莎士比亞到路德、拿破崙。'),
    ('life-nelson', 947, 'The Life of Horatio, Lord Nelson', '納爾遜傳', 'Robert Southey（1813）', '中高級', '英國海軍名將納爾遜的傳記，從少年出海寫到特拉法加海戰陣亡。'),
    ('what-is-art', 64908, 'What Is Art?', '藝術論', 'Leo Tolstoy（1897）', '高級', '托爾斯泰認為真正的藝術是把感受傳給別人、讓人與人連結，並批評當時許多「高雅」藝術。'),
    ('best-russian-stories', 13437, 'Best Russian Short Stories', '俄國短篇小說選', 'Thomas Seltzer 編（1917）', '中高級', '普希金、果戈里、屠格涅夫、契訶夫、托爾斯泰、高爾基等名家的短篇選集。'),
    ('poison-belt', 126, 'The Poison Belt', '毒帶', 'Arthur Conan Doyle（1913）', '中級', '《失落的世界》續集：地球穿過一片毒氣帶，查林傑教授和夥伴關在房裡，看著全世界陷入沉睡。'),
    ('stalky', 3006, 'Stalky & Co.', '斯托基和他的夥伴', 'Rudyard Kipling（1899）', '中高級', '吉卜林寫寄宿學校三個鬼點子很多的男生，怎麼整老師、對付學長。'),
    ('three-men-bummel', 2183, 'Three Men on the Bummel', '三人騎車遊德國', 'Jerome K. Jerome（1900）', '中級', '《三人同舟》續集：三個好友騎腳踏車遊德國，笑料一個接一個。'),
    ('my-man-jeeves', 8164, 'My Man Jeeves', '萬能管家吉夫斯', 'P. G. Wodehouse（1919）', '中級', '糊塗少爺伍斯特每次闖禍，都靠聰明絕頂的管家吉夫斯收拾；英式幽默代表作。'),
    ('toys-of-peace', 1477, 'The Toys of Peace', '和平玩具', 'Saki（1919）', '中高級', '薩基的短篇小說集，冷面幽默又常常帶點殘酷的轉折。'),
    ('cabbages-kings', 2777, 'Cabbages and Kings', '白菜與國王', 'O. Henry（1904）', '中高級', '歐・亨利以中美洲小國為背景的連環故事：總統捲款潛逃、美國人在當地做生意，「香蕉共和國」一詞就出自這本。'),
    ('devils-dictionary', 972, "The Devil's Dictionary", '魔鬼辭典', 'Ambrose Bierce（1911）', '高級', '比爾斯用辭典格式寫的諷刺短句，每個詞都給一個尖酸又好笑的定義。'),
    ('can-such-things-be', 4366, 'Can Such Things Be?', '怪談集', 'Ambrose Bierce（1893）', '中高級', '比爾斯的鬼怪與超自然短篇小說集，氣氛陰森，結尾常出人意料。'),
    ('sisters-norris', 4947, 'Sisters', '姊妹', 'Kathleen Norris（1919）', '中級', '加州鄉下兩姊妹一個安分、一個嚮往城市生活，各自的婚姻和選擇走向不同的命運。'),
    ('literary-lapses', 6340, 'Literary Lapses', '文學失誤', 'Stephen Leacock（1910）', '中級', '加拿大幽默作家里柯克的短篇集：去銀行開戶、學數學應用題，都寫得讓人笑出來。'),
    ('little-men', 2788, 'Little Men', '小紳士', 'Louisa May Alcott（1871）', '初中級', '《小婦人》續集：喬和丈夫開辦學校，收留一群頑皮男孩，用愛和耐心教他們長大。'),
    ('edinburgh-notes', 382, 'Edinburgh: Picturesque Notes', '愛丁堡素描', 'Robert Louis Stevenson（1879）', '高級', '史蒂文生寫家鄉愛丁堡的老城、山丘、天氣和人物。'),
    ('indiscretions-archie', 3756, 'Indiscretions of Archie', '阿奇的冒失事', 'P. G. Wodehouse（1921）', '中級', '英國青年阿奇娶了紐約飯店老闆的女兒，岳父看他不順眼，他卻不斷闖出好笑的禍。'),
    ('house-of-life', 3692, 'The House of Life', '生命之屋', 'Dante Gabriel Rossetti（1881）', '高級', '羅塞蒂的十四行詩組，寫愛情、肉體的親密、失去和死亡；其中幾首當年被批評太露骨。'),
    ('three-weeks', 8899, 'Three Weeks', '三星期', 'Elinor Glyn（1907）', '中級', '英國青年在瑞士遇到神祕的異國女王，兩人三星期的熱戀在當年引起轟動，多地列為禁書。'),
    ('dangerous-age', 14187, 'The Dangerous Age', '危險的年紀', 'Karin Michaëlis（1910）', '中級', '四十二歲的丹麥女性離婚獨居，用日記和信寫中年女性的慾望與孤獨，當年在歐洲引起大論戰。'),
    ('cherokee-myths', 0, 'Myths of the Cherokee', '切羅基神話', 'James Mooney（1900）；sacred-texts.com', '高級', '美國民族學局的穆尼記錄切羅基族的歷史和神話：大地怎麼來、第一場火、兔子騙子的故事。'),
    ('zuni-folk', 0, 'Zuni Folk Tales', '祖尼民間故事', 'Frank Hamilton Cushing（1901）；sacred-texts.com', '中高級', '住在祖尼部落多年的庫辛記下的故事：火雞女孩、英雄雙子、動物會說話的世界。'),
    ('hopi-traditions', 0, 'The Traditions of the Hopi', '霍皮族傳統故事', 'H. R. Voth（1905）；sacred-texts.com', '中高級', '傳教士沃斯記錄的一百多則霍皮族故事：從地底世界上來、各氏族的遷徙、和納瓦霍人的戰爭。'),
    ('path-rainbow', 0, 'The Path on the Rainbow', '彩虹之路', 'George W. Cronyn 編（1918）；sacred-texts.com', '中高級', '北美原住民的歌謠和詩選：戰歌、搖籃曲、求雨祈禱和招魂舞之歌。'),
    ('soul-indian', 0, 'The Soul of the Indian', '印第安人的靈魂', 'Charles A. Eastman（1911）；sacred-texts.com', '中級', '蘇族醫生伊士曼寫族人原本的信仰：大神靈、沉默的祈禱、跟自然相處的方式。'),
    ('indian-why', 0, 'Indian Why Stories', '印第安「為什麼」故事', 'Frank B. Linderman（1915）；sacred-texts.com', '初中級', '黑腳族老人講給孩子聽的故事：為什麼松鼠尾巴上有條紋、為什麼麋鹿冬天要遷移。'),
    ('compton-fairy', 0, 'American Indian Fairy Tales', '美洲原住民童話', 'Margaret Compton（1907）；sacred-texts.com', '初中級', '改寫給孩子讀的原住民傳說：雪鳥與水虎、白雲拜訪太陽王子。'),
    ('mexico-peru-myths', 0, 'The Myths of Mexico and Peru', '墨西哥與祕魯神話', 'Lewis Spence（1913）；sacred-texts.com', '高級', '阿茲特克、馬雅和印加的文明與神話：羽蛇神、太陽神殿、創世故事。'),
    ('handsome-lake', 0, 'The Code of Handsome Lake', '美湖先知的教誨', 'Arthur C. Parker（1913）；sacred-texts.com', '高級', '塞內卡族先知「美湖」1799 年得到異象後傳的教義，以及易洛魁人的祭典和醫療會社。'),
    ('mountain-chant', 0, 'The Mountain Chant: A Navajo Ceremony', '納瓦霍山歌祭典', 'Washington Matthews（1887）；sacred-texts.com', '高級', '納瓦霍族九天治病儀式的神話來源、沙畫、歌曲和祭禮。'),
    ('navaho-myths', 0, 'Navaho Myths, Prayers, and Songs', '納瓦霍神話、祈禱與歌', 'Washington Matthews（1906）；sacred-texts.com', '高級', '納瓦霍族的英雄故事和夜祭的祈禱文。'),
    ('aino-folk', 29287, 'Aino Folk-Tales', '愛奴族民間故事', 'Basil Hall Chamberlain（1888）', '中級', '北海道原住民愛奴族的故事：動物為什麼長這樣、狐狸和熊的寓言，以及兩兄弟 Panaumbe 和 Penaumbe 的冒險。'),
    ('basque-legends', 34902, 'Basque Legends', '巴斯克傳說', 'Wentworth Webster（1879）', '中高級', '法西邊境巴斯克人口傳的故事：獨眼巨人 Tartaro、七頭蛇、森林野人和仙女 Laminak。'),
    ('tibetan-tales', 66870, 'Tibetan Tales, Derived from Indian Sources', '西藏故事集', 'Anton Schiefner 譯自藏文、W. R. S. Ralston 英譯（1882）', '高級', '從藏文大藏經《甘珠爾》選出的佛教故事：轉輪王、聰明的小偷、名醫耆婆。'),
    ('korean-folk', 51002, 'Korean Folk Tales: Imps, Ghosts and Fairies', '韓國民間故事：小鬼、幽靈與仙人', '任埅、李陸 原著；James S. Gale 英譯（1913）', '中級', '朝鮮時代文人記下的奇譚：鬼怪、風水、仙界，也有忠貞的愛情故事。'),
    ('iroquois-rites', 8567, 'The Iroquois Book of Rites', '易洛魁儀典書', 'Horatio Hale 編（1883）', '高級', '易洛魁聯盟的歷史、創始人海華沙的故事，以及哀悼議會的古老儀式文（原文附英譯）。'),
    ('curiosities-sky', 6630, 'Curiosities of the Sky', '天空的奇觀', 'Garrett P. Serviss（1909）', '中高級', '給一般讀者的天文書：星雲、彗星、新星、火星運河之謎，用生動的文字講宇宙。'),
    ('vampyre', 6087, 'The Vampyre', '吸血鬼', 'John William Polidori（1819）', '中高級', '英語文學第一篇吸血鬼小說：年輕紳士跟神祕的 Ruthven 勳爵同遊歐洲，才發現他的真面目。'),
    ('game-of-logic', 4763, 'The Game of Logic', '邏輯遊戲', 'Lewis Carroll（1886）', '中高級', '《愛麗絲》作者用棋盤和籌碼教三段論，例子都很好笑。'),
    ('morte-arthur-1', 1251, "Le Morte d'Arthur, Volume 1", '亞瑟王之死（第一冊）', 'Sir Thomas Malory（1485）', '高級', '亞瑟拔出石中劍、圓桌騎士冒險、蘭斯洛和崔斯坦的故事，英語世界亞瑟王傳說的源頭。'),
    ('public-opinion', 6456, 'Public Opinion', '輿論', 'Walter Lippmann（1922）', '高級', '李普曼分析人怎麼靠「腦中的圖像」理解世界，新聞和宣傳如何塑造輿論；傳播學經典。'),
    ('back-methuselah', 13084, 'Back to Methuselah', '回到瑪土撒拉', 'George Bernard Shaw（1921）', '高級', '蕭伯納的五部曲劇作：從伊甸園寫到西元三萬年，人類學會活三百歲以後會怎樣。'),
    ('eliot-poems', 1567, 'Poems (1920)', '艾略特詩集（1920）', 'T. S. Eliot（1920）', '高級', '艾略特早期詩集，收〈小老頭〉〈斯威尼〉等，現代主義詩歌的重要作品。'),
    ('chessmen-mars', 1153, 'The Chessmen of Mars', '火星棋人', 'Edgar Rice Burroughs（1922）', '中級', '卡特的女兒迷路到火星的怪異國度，那裡的人用活人下棋決勝負。'),
    ('ragged-dick', 5348, 'Ragged Dick', '擦鞋童狄克', 'Horatio Alger Jr.（1868）', '初中級', '紐約街頭的擦鞋男孩靠誠實和努力一步步翻身，「白手起家」美國夢的代表故事。'),
    ('never-never', 4699, 'We of the Never-Never', '我們在荒野的日子', 'Jeannie Gunn（1908）', '中級', '墨爾本女子嫁到北領地偏遠牧場，寫跟牧工、原住民和荒野一起生活的一年；澳洲經典。'),
    ('laughter', 4352, 'Laughter', '笑：論滑稽的意義', 'Henri Bergson（1900）；Brereton、Rothwell 英譯', '高級', '柏格森分析人為什麼會笑：當活生生的人變得像機器一樣僵硬，就顯得好笑。'),
    ('elements-style', 37134, 'The Elements of Style', '英文寫作風格要素', 'William Strunk Jr.（1918）', '中級', '經典英文寫作手冊的原版：省掉多餘的字、用主動語態、標點規則。'),
    ('english-lit-long', 10609, 'English Literature', '英國文學史', 'William J. Long（1909）', '中高級', '從《貝奧武夫》到維多利亞時代的英國文學史，附作家生平和作品導讀。'),
    ('white-horse', 1719, 'The Ballad of the White Horse', '白馬之歌', 'G. K. Chesterton（1911）', '高級', '卻斯特頓的長篇敘事詩：阿佛烈大王召集撒克遜人對抗丹麥入侵者。'),
    ('famous-men-ma', 3725, 'Famous Men of the Middle Ages', '中世紀名人傳', 'John H. Haaren、A. B. Poland（1904）', '初中級', '寫給孩子的中世紀人物故事：查理曼、阿佛烈大王、獅心王理查、聖女貞德。'),
    ('pushkin-tales', 55219, 'The Prose Tales of Alexander Pushkin', '普希金小說集', 'Alexander Pushkin；T. Keane 英譯（1894）', '中高級', '收《上尉的女兒》《黑桃皇后》《驛站長》等，普希金的散文小說。'),
    ('lusiad', 32528, 'The Lusiad', '葡國魂（盧濟塔尼亞人之歌）', 'Luís de Camões；W. J. Mickle 英譯（1776）', '高級', '葡萄牙國民史詩：達伽馬繞過好望角航向印度的大航海冒險。'),
    ('steel-flea', 61172, 'The Steel Flea', '鋼跳蚤', 'Nikolai Leskov；Isabel Hapgood 英譯（1916）', '中級', '俄國民間奇談：英國人送沙皇一隻會跳舞的鋼鐵跳蚤，圖拉的獨眼工匠竟替它釘上馬蹄鐵。'),
    ('deluge-1', 37198, 'The Deluge, Vol. 1', '洪流（第一冊）', 'Henryk Sienkiewicz；Jeremiah Curtin 英譯（1891）', '高級', '波蘭諾貝爾文學獎作家的歷史小說：瑞典入侵波蘭時，衝動的騎士克密奇茨從叛徒變成英雄。'),
    ('human-nature-conduct', 41386, 'Human Nature and Conduct', '人性與行為', 'John Dewey（1922）', '高級', '杜威的社會心理學：習慣、衝動和智慧怎麼一起決定人的行為。'),
    ('how-we-think', 37423, 'How We Think', '我們如何思考', 'John Dewey（1910）', '高級', '杜威談思考的步驟和怎麼在學校培養反思能力，教育心理學經典。'),
    ('will-to-believe', 26659, 'The Will to Believe', '信仰的意志', 'William James（1897）', '高級', '詹姆士的哲學散文：在證據不足時，人有沒有權利選擇相信；也談決定論與人生意義。'),
    ('mrs-ladybug', 20097, 'The Tale of Mrs. Ladybug', '瓢蟲太太的故事', 'Arthur Scott Bailey（1917）', '初級', '給小朋友的床邊故事：愛操心的瓢蟲太太和草地上的鄰居們。'),
    ('cleopatra-nights', 39397, "One of Cleopatra's Nights", '埃及豔后的一夜（18+）', 'Théophile Gautier；Lafcadio Hearn 英譯（1882）', '高級', '戈蒂耶的奇幻愛情小說集：年輕人用性命換豔后一夜、愛上吸血美女的神父、古城龐貝的幽魂之戀。'),
    ('lawrence-love-poems', 54058, 'Love Poems and Others', '勞倫斯情詩集（18+）', 'D. H. Lawrence（1913）', '高級', '勞倫斯第一本詩集，寫戀愛、慾望和身體的感受，風格直白熱烈。'),
    ('wage-labour-capital', 0, 'Wage-Labour and Capital', '僱傭勞動與資本', 'Karl Marx；Frederick Engels 編譯（1891）；marxists.org', '高級', '馬克思的演講稿：工資怎麼決定、資本是什麼、為什麼工人和資本家的利益互相衝突。'),
    ('value-price-profit', 0, 'Value, Price and Profit', '價值、價格和利潤', 'Karl Marx；Eleanor Marx Aveling 編（1898）；marxists.org', '高級', '馬克思 1865 年在國際工人協會的演講：用淺白方式講勞動價值和剩餘價值。'),
    ('ebbinghaus-memory', 0, 'Memory: A Contribution to Experimental Psychology', '記憶：實驗心理學研究', 'Hermann Ebbinghaus；Ruger、Bussenius 英譯（1913）；psychclassics.yorku.ca', '高級', '艾賓浩斯用無意義音節自己做實驗，畫出著名的「遺忘曲線」，是記憶研究的起點。'),
    ('masnavi', 0, 'The Masnavi', '瑪斯納維', 'Rumi；E. H. Whinfield 英譯節本（1898）；sacred-texts.com', '高級', '波斯詩人魯米的蘇菲派長詩，用一則則寓言故事談愛與神，被稱為「波斯文的古蘭經」。'),
    ('bird-parliament', 0, 'Bird Parliament', '百鳥朝鳳（鳥的會議）', 'Farid ud-Din Attar；Edward FitzGerald 英譯（1889）；sacred-texts.com', '高級', '三十隻鳥飛越七道山谷去找鳥王，最後發現要找的就是自己；《魯拜集》譯者的節譯本。'),
    ('gypsy-folk', 0, 'Gypsy Folk Tales', '吉普賽民間故事', 'Francis Hindes Groome（1899）；sacred-texts.com', '中高級', '七十多則羅姆人（吉普賽人）的故事，從土耳其、羅馬尼亞到威爾斯，附長篇導論。'),
    ('skinner-myths', 0, 'Myths and Legends of Our Own Land', '美國本土神話傳說', 'Charles M. Skinner（1896）；sacred-texts.com', '中級', '兩百多則美國各地的傳說：李伯大夢、鬼船、印第安傳說、淘金時代的怪談。'),
    ('seneca-myths', 0, 'Seneca Indian Myths', '塞內卡族神話', 'Jeremiah Curtin（1922）；sacred-texts.com', '中高級', '易洛魁塞內卡族老人口述的神話：人的創造、會說話的動物、巨人和巫師。'),
    ('navajo-gambler', 0, 'Noqoìlpi, the Gambler: A Navajo Myth', '賭徒：納瓦霍神話', 'Washington Matthews（1889）；sacred-texts.com', '中高級', '神話裡的大賭徒贏走所有人的財產和自由，最後被眾神派來的年輕人打敗。'),
    ('navajo-edwardy', 0, 'The Navajo Indians', '納瓦霍人', 'William M. Edwardy（1890）；sacred-texts.com', '中級', '十九世紀末記者對納瓦霍族生活、畜牧、編織和信仰的報導。'),
    ('satyricon', 5225, 'The Satyricon', '愛情神話（18+）', 'Petronius（1 世紀）；W. C. Firebaugh 英譯', '高級', '古羅馬諷刺小說：落魄青年和朋友在義大利各地流浪，最有名的是暴發戶特里馬喬的豪華晚宴。'),
    ('casanova', 2981, 'The Memoirs of Jacques Casanova de Seingalt', '卡薩諾瓦回憶錄（18+）', 'Giacomo Casanova（1798）；Arthur Machen 英譯', '高級', '十八世紀冒險家卡薩諾瓦的自傳：越獄、賭博、外交、周遊歐洲宮廷，以及無數段風流韻事。'),
    ('monk', 601, 'The Monk: A Romance', '修道士', 'Matthew Gregory Lewis（1796）', '高級', '馬德里受人敬仰的修道院院長被慾望和魔鬼引誘，一步步墮落；英國哥德小說的經典。'),
    ('germinal', 56528, 'Germinal', '萌芽', 'Émile Zola（1885）；Havelock Ellis 英譯', '高級', '法國北部煤礦的礦工生活和大罷工：飢餓、礦坑災難與階級衝突，左拉最有名的小說。'),
    ('maupassant-complete', 3090, 'Complete Original Short Stories of Guy de Maupassant', '莫泊桑短篇小說全集', 'Guy de Maupassant；A. E. Henderson 等英譯', '高級', '法國短篇小說大師的全部短篇：〈項鍊〉〈羊脂球〉〈脂肪球〉之外，還有鄉村、戰爭、鬼怪和巴黎生活的幾百篇故事。'),
    ('heptameron-1', 17701, 'The Tales of the Heptameron, Vol. 1', '七日談（一）（18+）', 'Marguerite de Navarre（1558）；George Saintsbury 英譯', '高級', '法國納瓦拉王后仿《十日談》的故事集：一群貴族被洪水困在修道院，輪流講愛情、偷情和教士的故事。'),
    ('heptameron-2', 17702, 'The Tales of the Heptameron, Vol. 2', '七日談（二）（18+）', 'Marguerite de Navarre（1558）；George Saintsbury 英譯', '高級', '法國納瓦拉王后仿《十日談》的故事集：一群貴族被洪水困在修道院，輪流講愛情、偷情和教士的故事。'),
    ('heptameron-3', 17703, 'The Tales of the Heptameron, Vol. 3', '七日談（三）（18+）', 'Marguerite de Navarre（1558）；George Saintsbury 英譯', '高級', '法國納瓦拉王后仿《十日談》的故事集：一群貴族被洪水困在修道院，輪流講愛情、偷情和教士的故事。'),
    ('heptameron-4', 17704, 'The Tales of the Heptameron, Vol. 4', '七日談（四）（18+）', 'Marguerite de Navarre（1558）；George Saintsbury 英譯', '高級', '法國納瓦拉王后仿《十日談》的故事集：一群貴族被洪水困在修道院，輪流講愛情、偷情和教士的故事。'),
    ('heptameron-5', 17705, 'The Tales of the Heptameron, Vol. 5', '七日談（五）（18+）', 'Marguerite de Navarre（1558）；George Saintsbury 英譯', '高級', '法國納瓦拉王后仿《十日談》的故事集：一群貴族被洪水困在修道院，輪流講愛情、偷情和教士的故事。'),
    ('lafontaine-tales', 5300, 'Tales and Novels of J. de La Fontaine', '拉封丹故事詩集（18+）', 'Jean de La Fontaine（1665–1685）', '高級', '《寓言》作者的另一面：改寫薄伽丘等人的風流故事成韻文，偷情、騙婚、修士和村姑的諧趣詩。'),
    ('cent-nouvelles', 18575, 'One Hundred Merrie and Delightsome Stories', '百篇新故事（18+）', '勃艮第宮廷（1460 年左右）；Robert B. Douglas 英譯', '高級', '十五世紀勃艮第公爵宮廷流傳的一百則葷笑話，模仿《十日談》，寫丈夫、妻子、教士之間的趣事。'),
    ('secret-history', 12916, 'The Secret History of the Court of Justinian', '祕史', 'Procopius（550 年左右）', '高級', '拜占庭史家普羅科匹厄斯偷偷寫下的宮廷黑幕：查士丁尼皇帝、皇后狄奧多拉和名將貝利撒留的醜聞與暴政。'),
    ('brantome-1', 67025, 'Lives of Fair and Gallant Ladies, Vol. 1', '風流貴婦傳（一）（18+）', 'Brantôme（16 世紀）；A. R. Allinson 英譯', '高級', '法國宮廷侍臣布朗托姆蒐集的宮廷情史軼事：偷情、戴綠帽的丈夫和貴婦們的風流韻事。'),
    ('brantome-2', 67026, 'Lives of Fair and Gallant Ladies, Vol. 2', '風流貴婦傳（二）（18+）', 'Brantôme（16 世紀）；A. R. Allinson 英譯', '高級', '續集：寡婦、少女和已婚婦人誰最懂愛情，以及宮廷女性的美貌與手段。'),
    ('ellis-4', 13613, 'Studies in the Psychology of Sex, Volume 4: Sexual Selection in Man', '性心理學研究（四）：人類的性選擇（18+）', 'Havelock Ellis（1905）', '高級', '英國性學先驅靄理士談觸覺、嗅覺、聽覺、視覺怎樣影響人的性吸引力，附許多病例自述。'),
    ('ellis-6', 13615, 'Studies in the Psychology of Sex, Volume 6: Sex in Relation to Society', '性心理學研究（六）：性與社會（18+）', 'Havelock Ellis（1910）', '高級', '性教育、貞潔、賣淫、婚姻和性道德等社會問題；整套書最長的一冊。'),
    ('maupin-1', 48893, 'Mademoiselle de Maupin, Volume 1', '莫班小姐（上）（18+）', 'Théophile Gautier（1835）；I. G. Burnham 英譯', '高級', '追求完美美感的年輕詩人愛上一位俊美的「騎士」，卻不知道對方是女扮男裝；序言是「為藝術而藝術」的宣言。'),
    ('maupin-2', 48894, 'Mademoiselle de Maupin, Volume 2', '莫班小姐（下）（18+）', 'Théophile Gautier（1835）；I. G. Burnham 英譯', '高級', '莫班小姐親筆寫她為什麼女扮男裝去認識男人，以及她和詩人、他的情婦之間的三角關係。'),
    ('woman-puppet', 51107, 'Woman and Puppet, Etc.', '女人與玩偶（18+）', 'Pierre Louÿs（1898）；G. F. Monkshood 英譯', '高級', '塞維亞的男人被一個佛朗明哥舞女玩弄於股掌之間；另收幾篇路易斯的古希臘風情短篇。'),
    ('bloch-sexual-life', 60968, 'The Sexual Life of Our Time in Its Relations to Modern Civilization', '我們時代的性生活（18+）', 'Iwan Bloch（1907）；Eden Paul 英譯', '高級', '德國性學家布洛赫的百科式著作：愛情、婚姻、賣淫、性病、性變態和性改革，被視為「性學」一詞的源頭之一。'),
    ('historia-calamitatum', 14268, 'Historia Calamitatum', '我的苦難史', 'Peter Abelard（1132 年左右）；Henry Adams Bellows 英譯（1922）', '中級', '中世紀哲學家阿伯拉寫自己的一生：學術上的爭鬥、和學生哀綠綺思的戀情、被閹割後進修道院。'),
    ('droll-stories', 13260, 'Droll Stories', '都蘭趣話（18+）', 'Honoré de Balzac（1832–1837）', '高級', '巴爾札克模仿拉伯雷的古法文寫的情色諧趣故事集：僧侶、騎士、國王和貴婦的風流事。'),
    ('josephus-wars', 2850, 'The Wars of the Jews', '猶太戰記', 'Flavius Josephus（75 年左右）；William Whiston 英譯', '高級', '親身參戰的猶太將領約瑟夫斯，寫羅馬鎮壓猶太起義、圍城並焚毀耶路撒冷聖殿的經過。'),
    ('macaulay-england-1', 1468, 'The History of England, Volume 1', '英國史（一）', 'Thomas Babington Macaulay（1848）', '高級', '麥考萊用小說般的文筆寫十七世紀英國，從斯圖亞特王朝到光榮革命；第一冊包括著名的〈1685 年的英國〉。'),
    ('prescott-mexico-1', 59755, 'History of the Conquest of Mexico, Vol. 1', '征服墨西哥史（一）', 'William H. Prescott（1843）', '高級', '美國史家寫阿茲特克文明，以及科爾特斯帶著幾百人遠征墨西哥的經過；第一冊從阿茲特克社會寫起。'),
    ('vasari-1', 25326, 'Lives of the Most Eminent Painters, Sculptors and Architects, Vol. 1', '藝苑名人傳（一）', 'Giorgio Vasari（1550）；Gaston du C. de Vere 英譯', '高級', '文藝復興藝術史的源頭：瓦薩里為契馬布耶、喬托等義大利藝術家立傳，充滿軼事。'),
    ('harvey-heart', 67065, 'On the Motion of the Heart and Blood in Animals', '心血運動論', 'William Harvey（1628）；Robert Willis 英譯', '高級', '哈維用解剖和實驗證明血液在體內循環、由心臟推動，推翻一千多年的舊說。'),
    ('epictetus', 10661, 'A Selection from the Discourses of Epictetus with the Encheiridion', '愛比克泰德語錄選與手冊', 'Epictetus（2 世紀）；George Long 英譯', '中級', '曾是奴隸的斯多噶哲學家：分清楚什麼操之在己、什麼不是，就能心安。'),
    ('seneca-dialogues', 64576, 'Minor Dialogues, Together With the Dialogue on Clemency', '塞內卡對話錄', 'Lucius Annaeus Seneca（1 世紀）；Aubrey Stewart 英譯', '高級', '論憤怒、論生命短暫、論心靈平靜、論幸福生活等十多篇斯多噶短論。'),
    ('cicero-friendship', 2808, 'Treatises on Friendship and Old Age', '論友誼・論老年', 'Marcus Tullius Cicero（前 44 年）；E. S. Shuckburgh 英譯', '中級', '西塞羅晚年的兩篇對話：真正的友誼建立在德行上；老年也有它的樂趣和尊嚴。'),
    ('plato-laws', 1750, 'Laws', '法律篇', 'Plato（前 4 世紀）；Benjamin Jowett 英譯', '高級', '柏拉圖最後、也最長的對話：三位老人一邊走向宙斯神廟，一邊替一座新城邦設計法律和教育。'),
    ('phaedra', 1977, 'Phaedra', '費德爾', 'Jean Racine（1677）；Robert Bruce Boswell 英譯', '中級', '法國古典悲劇：王后費德爾愛上繼子希波呂托斯，一句謊言毀了所有人。'),
    ('le-cid', 14954, 'The Cid', '熙德', 'Pierre Corneille（1637）；Roscoe Mongan 英譯', '中級', '西班牙騎士羅德里克為父報仇殺了未婚妻的父親，愛情和榮譽只能選一個。'),
    ('life-dream', 6363, 'Life Is a Dream', '人生如夢', 'Pedro Calderón de la Barca（1635）；Denis Florence MacCarthy 英譯', '中級', '被父王關在塔裡的王子突然被帶進宮中當一天國王，醒來分不清哪個是夢；西班牙黃金時代名劇。'),
    ('cyrano', 1254, 'Cyrano de Bergerac', '大鼻子情聖', 'Edmond Rostand（1897）；Gladys Thomas、Mary F. Guillemard 英譯', '中級', '鼻子奇大的劍客詩人西哈諾，替英俊的朋友寫情書追求自己暗戀的表妹。'),
    ('strindberg-plays', 8499, 'Plays: The Father; Countess Julie; The Outlaw; The Stronger', '史特林堡劇作選', 'August Strindberg（1887–1889）；Edwin Björkman 英譯', '高級', '瑞典劇作家的四部劇：《父親》《茱莉小姐》等，寫男女之間和階級之間的權力鬥爭。'),
    ('mahabharata-1', 15474, 'The Mahabharata, Volume 1', '摩訶婆羅多（一）', 'Vyasa；Kisari Mohan Ganguli 英譯（1883–1896）', '高級', '世界最長的史詩之一：般度族和俱盧族兩支堂兄弟爭奪王位；第一冊〈初篇〉講家族的起源。'),
    ('sappho', 57390, 'Sappho: Memoir, Text, Selected Renderings and a Literal Translation', '莎芙詩集', 'Sappho（前 7 世紀）；Henry Thornton Wharton 編譯（1885）', '高級', '古希臘女詩人莎芙留下的殘篇，附生平、希臘原文、歷代英國詩人的譯詩和逐字直譯。'),
    ('cyropaedia', 2085, 'Cyropaedia: The Education of Cyrus', '居魯士的教育', 'Xenophon（前 4 世紀）；Henry Graham Dakyns 英譯', '高級', '色諾芬借波斯開國君主居魯士的一生，談怎樣教育出一位好領袖。'),
    ('polybius-1', 44125, 'The Histories of Polybius, Vol. 1', '波利比烏斯歷史（一）', 'Polybius（前 2 世紀）；Evelyn S. Shuckburgh 英譯', '高級', '希臘史家寫羅馬怎樣在五十多年間成為地中海霸主，包括布匿戰爭和漢尼拔。'),
    ('bede', 38326, "Bede's Ecclesiastical History of England", '英吉利教會史', 'Bede（731）；A. M. Sellar 英譯', '高級', '「英國史學之父」比德寫基督教怎樣傳入英格蘭，也是早期英國歷史最重要的來源。'),
    ('bernal-diaz-1', 32474, 'The Memoirs of the Conquistador Bernal Diaz del Castillo, Vol. 1', '征服新西班牙信史（一）', 'Bernal Díaz del Castillo（1568）；John Ingram Lockhart 英譯', '高級', '跟著科爾特斯征服墨西哥的老兵，晚年寫下親眼看見的阿茲特克帝國和戰爭。'),
    ('dutch-republic', 4836, 'The Rise of the Dutch Republic (1555–1584)', '荷蘭共和國的興起', 'John Lothrop Motley（1856）', '高級', '尼德蘭人反抗西班牙統治、沉默者威廉領導獨立戰爭的歷史。'),
    ('renaissance-italy', 2074, 'The Civilisation of the Renaissance in Italy', '義大利文藝復興時期的文化', 'Jacob Burckhardt（1860）；S. G. C. Middlemore 英譯', '高級', '布克哈特的經典：義大利城邦的政治、「個人的發現」、古典的復興和當時的社會風俗。'),
    ('malay-archipelago-1', 2530, 'The Malay Archipelago, Volume 1', '馬來群島自然考察記（一）', 'Alfred Russel Wallace（1869）', '高級', '跟達爾文同時想到天擇的華萊士，在東南亞群島八年採集紅毛猩猩、天堂鳥的見聞。'),
    ('waley-chinese-poems', 42290, 'A Hundred and Seventy Chinese Poems', '中國詩一百七十首', 'Arthur Waley 英譯（1918）', '中級', '英國漢學家韋利的經典譯本，收屈原、陶淵明、白居易等人的詩，白居易最多。'),
    ('hafiz-bell', 74883, 'Poems from the Divan of Hafiz', '哈菲茲詩選', 'Hafiz（14 世紀）；Gertrude Lowthian Bell 英譯（1897）', '高級', '波斯詩人哈菲茲的抒情詩，寫酒、愛和神；譯者是後來參與建立伊拉克的貝爾。'),
    ('persian-mystics-rumi', 45159, "The Persian Mystics: Jalálu'd-dín Rúmí", '波斯神秘詩人：魯米', 'F. Hadland Davis 編譯（1907）', '中級', '蘇菲派詩人魯米的生平和詩選，談人對神的渴慕。'),
    ('kashf-mahjub', 64786, 'The Kashf al-Mahjúb', '揭開隱藏之幕', 'Al-Hujwiri（11 世紀）；Reynold A. Nicholson 英譯（1911）', '高級', '現存最早的波斯文蘇菲派論著，介紹歷代蘇菲聖人和修行的道理。'),
    ('the-sheik', 7031, 'The Sheik', '酋長（18+）', 'E. M. Hull（1919）', '中級', '高傲的英國貴族小姐獨自穿越撒哈拉，被阿拉伯酋長擄走；當年轟動一時、後來拍成電影的情慾小說。'),
    ('tacitus-germania', 7524, 'The Germany and the Agricola of Tacitus', '日耳曼尼亞誌・阿古利可拉傳', 'Tacitus（98 年）；Alfred J. Church、William J. Brodribb 英譯', '高級', '塔西佗寫萊茵河外日耳曼各部族的風俗，以及岳父阿古利可拉征服不列顛的傳記。'),
    ('human-marriage', 59386, 'The History of Human Marriage', '人類婚姻史', 'Edvard Westermarck（1891）', '高級', '芬蘭人類學家整理世界各地的婚姻習俗，討論婚姻和家庭的起源。'),
    ('einhard', 0, 'Life of Charlemagne', '查理曼傳', 'Einhard（830 年左右）；Samuel Epes Turner 英譯（1880）；Fordham 中世紀史料', '中級', '查理曼宮廷學者艾因哈德寫的皇帝傳：他的戰爭、相貌、習慣和家人。'),
    ('jung-association', 0, 'The Association Method', '聯想法（克拉克大學演講）', 'C. G. Jung（1910）；A. A. Brill 英譯；psychclassics.yorku.ca', '高級', '榮格在美國克拉克大學的三場演講：用字詞聯想測驗找出人心裡的「情結」，以及家庭對孩子命運的影響。'),
    ('sanford-course', 0, 'A Course in Experimental Psychology', '實驗心理學課程', 'Edmund C. Sanford（1891–1893）；psychclassics.yorku.ca', '高級', '美國早期心理學實驗室的教材：觸覺、視覺、聽覺等感官的實驗做法。'),
    ('calkins-association', 0, 'Association: An Essay Analytic and Experimental', '聯想：分析與實驗', 'Mary Whiton Calkins（1896）；psychclassics.yorku.ca', '高級', '美國第一位女性心理學會會長卡爾金斯的聯想研究，她在這裡首創「配對聯想」記憶實驗。'),
    ('psych-papers-1879', 0, 'Papers from the First Psychology Laboratories (1879–1921)', '早期心理學實驗室論文選（1879–1921）', 'Hall、Calkins、Krohn、Dewey、Triplett、Titchener、Abbott、Royce、Watson 等；psychclassics.yorku.ca', '高級', '心理學剛獨立成一門科學時的論文：德國的心理學、美國實驗室的樣子、競賽的助長作用、行為主義看精神疾病等。'),
    ('wundt-physio', 0, 'Principles of Physiological Psychology', '生理心理學原理', 'Wilhelm Wundt（1874/1902）；E. B. Titchener 英譯（1904）；psychclassics.yorku.ca', '高級', '心理學之父馮特的奠基之作：心理學要用實驗方法研究意識，以及神經系統和心理的關係（導論和前六章）。'),
    ('chauncey-wright', 0, 'Darwinian Essays', '達爾文主義論文兩篇', 'Chauncey Wright（1870、1873）；psychclassics.yorku.ca', '高級', '美國哲學家萊特為天擇說辯護，並討論自我意識怎樣從演化中出現；達爾文本人很欣賞。'),
    ('lafargue-lazy', 0, 'The Right to Be Lazy', '懶惰的權利', 'Paul Lafargue（1883）；Charles H. Kerr 英譯；marxists.org', '中級', '馬克思的女婿拉法格嘲諷「工作至上」的道德，主張機器時代每天工作三小時就夠了。'),
    ('bebel-woman', 0, 'Woman and Socialism', '婦女與社會主義', 'August Bebel（1879/1910）；Meta L. Stern 英譯；marxists.org', '高級', '德國社會民主黨領袖倍倍爾寫婦女從古到今的處境：婚姻、賣淫、教育和工作，主張男女完全平等。'),
    ('kautsky-class-struggle', 0, 'The Class Struggle (Erfurt Program)', '階級鬥爭（愛爾福特綱領解說）', 'Karl Kautsky（1892）；William E. Bohn 英譯（1910）；marxists.org', '高級', '考茨基替德國社會民主黨的愛爾福特綱領寫的通俗解說：小生產者的沒落、無產階級和未來社會。'),
    ('don-juan', 21700, 'Don Juan', '唐璜', 'Lord Byron（1819–1824）', '高級', '拜倫未完成的長篇敘事詩：西班牙少年唐璜一路被捲入私情、船難、戰爭和宮廷，詩人邊說故事邊嘲諷英國社會。'),
    ('tess', 110, "Tess of the d'Urbervilles", '黛絲姑娘', 'Thomas Hardy（1891）', '高級', '貧窮農家女黛絲被富家子侵犯，之後愛上牧師之子安吉爾，卻因過去被拋棄；哈代對維多利亞道德的控訴。'),
    ('cousin-betty', 1749, 'Cousin Betty', '貝姨', 'Honoré de Balzac（1846）；James Waring 英譯', '高級', '窮親戚貝姨暗中報復富有的親戚，好色的男爵為了情婦敗光家產；巴爾札克《人間喜劇》晚期代表作。'),
    ('notre-dame', 2610, 'Notre-Dame de Paris', '鐘樓怪人', 'Victor Hugo（1831）；Isabel F. Hapgood 英譯', '高級', '十五世紀巴黎：吉普賽舞女愛絲梅拉達、駝背敲鐘人加西莫多和副主教弗侯洛之間的悲劇，也是雨果寫給聖母院的情書。'),
    ('pamela', 6124, 'Pamela, or Virtue Rewarded', '帕美拉', 'Samuel Richardson（1740）', '高級', '書信體小說：女僕帕美拉一再拒絕主人的追求與脅迫，最後主人被感動而娶她；英國早期小說的代表。'),
    ('thais', 2078, 'Thais', '黛依絲', 'Anatole France（1890）；Robert B. Douglas 英譯', '高級', '埃及沙漠的苦修士決心感化亞歷山大城的名妓黛依絲，她皈依了，他卻陷入慾望；法朗士諷刺信仰與禁慾。'),
    ('rainbow', 28948, 'The Rainbow', '虹（18+）', 'D. H. Lawrence（1915）', '高級', '勞倫斯寫英國諾丁漢郡布朗溫家族三代人的婚姻和慾望，最後一代的厄蘇拉追求自由和自我；出版後因內容大膽被查禁。'),
    ('japanese-lit-genji', 19264, 'Japanese Literature: Genji Monogatari and Classical Poetry and Drama', '日本文學選：源氏物語與古典詩劇', '紫式部等；末松謙澄等英譯（1900）', '高級', '收末松謙澄英譯的《源氏物語》前十七帖，以及日本古典和歌、能劇和俳句選譯。'),
    ('liaisons', 45512, 'Dangerous Connections', '危險關係（18+）', 'Choderlos de Laclos（1782）', '高級', '書信體小說：兩個貴族用情慾當遊戲，一個設計勾引修道院剛出來的少女，一個誘惑虔誠的已婚夫人，最後兩敗俱傷。'),
    ('charlotte-temple', 171, 'Charlotte Temple', '夏洛特・坦普爾', 'Susanna Rowson（1791）', '中級', '英國寄宿學校的女孩被軍官說服私奔到美國，被拋棄後孤苦死去；美國第一本暢銷小說。'),
    ('exemplary-novels', 14420, 'The Exemplary Novels of Cervantes', '塞萬提斯模範小說集', 'Miguel de Cervantes（1613）；Walter K. Kelly 英譯', '高級', '《唐吉訶德》作者的短篇小說集：吉普賽姑娘、玻璃學士、狗的對話等十二篇西班牙社會百態。'),
    ('chambermaid', 44303, "A Chambermaid's Diary", '女僕日記（18+）', 'Octave Mirbeau（1900）；Benjamin R. Tucker 英譯', '高級', '巴黎女僕到諾曼第鄉下人家工作，在日記裡揭露主人們的虛偽、慾望和殘忍；法國社會諷刺小說。'),
    ('ananga-ranga', 0, 'The Ananga Ranga', '愛之舞台（18+）', 'Kalyana Malla；Richard Burton、F. F. Arbuthnot 英譯（1885）；sacred-texts.com', '高級', '十五、十六世紀印度的性愛手冊，寫給已婚夫妻：女性的類型、各種愛撫和姿勢，作者希望讓夫妻感情長久。'),
    ('psychopathia', 64931, 'Psychopathia Sexualis', '性心理病態（18+）', 'Richard von Krafft-Ebing（1886）；Charles Gilbert Chaddock 英譯（1892）', '高級', '十九世紀奧地利精神科醫師的性學病例集，第一次有系統地記錄各種性偏好和性犯罪，是性學和司法精神醫學的開山之作（觀念屬於當時）。'),
    ('idiot', 2638, 'The Idiot', '白痴', 'Fyodor Dostoevsky（1869）；Eva Martin 英譯', '高級', '善良到被人當成傻子的梅什金公爵回到彼得堡，捲進兩個女人和一群貪婪的人之間；杜斯妥也夫斯基想寫一個「完全美好的人」。'),
    ('sentimental-education-1', 34828, 'Sentimental Education, Vol. 1', '情感教育（上）', 'Gustave Flaubert（1869）', '高級', '外省青年腓德烈到巴黎讀書，暗戀已婚的阿爾努夫人十幾年，背景是 1848 年革命前後的法國。'),
    ('sentimental-education-2', 27537, 'Sentimental Education, Vol. 2', '情感教育（下）', 'Gustave Flaubert（1869）', '高級', '《情感教育》下冊：革命爆發、理想破滅，腓德烈在幾段感情之間搖擺，最後一事無成。'),
    ('lazarillo', 53489, 'The Life of Lazarillo de Tormes', '小癩子', 'Anonymous（1554）；Clements R. Markham 英譯（1908）', '中高級', '西班牙第一部流浪漢小說：窮孩子小癩子先後跟著瞎子、吝嗇的神父、落魄的紳士討生活，用機智諷刺整個社會。'),
    ('moll-flanders', 370, 'Moll Flanders', '摩爾・弗蘭德斯（18+）', 'Daniel Defoe（1722）', '高級', '在監獄出生的摩爾一生結了五次婚、當過小偷和情婦，最後被流放到美洲；英國早期寫實小說。'),
    ('adam-bede', 507, 'Adam Bede', '亞當・比德', 'George Eliot（1859）', '高級', '英國鄉村木匠亞當愛上漂亮的海蒂，海蒂卻被地主少爺誘惑，釀成悲劇。'),
    ('une-vie', 7114, 'Une Vie, A Piece of String and Other Stories', '一生（附短篇）', 'Guy de Maupassant', '中高級', '莫泊桑的長篇《一生》：貴族少女珍妮對婚姻充滿憧憬，卻一路被丈夫、兒子辜負；後面附〈繩子〉等短篇。'),
    ('manon-lescaut', 468, 'Manon Lescaut', '曼儂・雷斯考（18+）', 'Abbé Prévost（1731）', '中高級', '貴族青年為了美麗任性的曼儂拋下一切，跟著她墮落、欠債、坐牢，最後追到美洲。'),
    ('venus-adonis', 1045, 'Venus and Adonis', '維納斯與阿多尼斯（18+）', 'William Shakespeare（1593）', '高級', '莎士比亞的敘事長詩：愛神維納斯追求只想打獵的美少年阿多尼斯，求愛不成，他最後死在野豬的獠牙下。'),
    ('aphrodite', 36378, 'Aphrodite: Ancient Manners', '阿芙蘿黛蒂（18+）', 'Pierre Louÿs（1896）', '高級', '古埃及亞歷山卓的名妓克莉西絲和雕刻家之間的危險交易，充滿古代風俗和情慾描寫。'),
    ('freud-three', 14969, 'Three Contributions to the Theory of Sex', '性學三論（18+）', 'Sigmund Freud（1905）；A. A. Brill 英譯', '高級', '佛洛伊德的性學經典：性變態、幼兒性欲和青春期的轉變，影響了整個二十世紀的心理學。'),
    ('forel-question', 29903, 'The Sexual Question', '性問題（18+）', 'Auguste Forel（1905）；C. F. Marshall 英譯', '高級', '瑞士精神科醫師從生物學、心理學、法律和社會角度全面討論性，在當時是最完整的性學著作之一。'),
    ('perfumed-garden', 0, 'The Perfumed Garden', '香園（18+）', 'Nefzawi；Richard Burton 英譯（1886）；sacred-texts.com', '高級', '十五世紀北非的阿拉伯性愛手冊：怎麼樣的男女值得稱讚、各種姿勢和情愛故事，常跟《愛經》並稱。'),
    ('motherhood-sexes', 57575, 'Motherhood and the Relationships of the Sexes', '母職與兩性關係（18+）', 'C. Gasquoine Hartley（1914）', '高級', '二十世紀初英國作家從生物學和歷史談母職、婚姻和兩性關係，討論女性的地位和性的觀念（觀點屬於當時）。'),
    ('lawrence-amores', 22531, 'Amores', '勞倫斯詩集《愛》（18+）', 'D. H. Lawrence（1916）', '高級', '勞倫斯的第二本詩集：初戀、慾望、母親過世的悲傷，語言直白又熱烈。'),
    ('salammbo', 1290, 'Salammbo', '薩朗波', 'Gustave Flaubert（1862）', '高級', '福樓拜筆下的古迦太基：傭兵叛變，叛軍首領愛上迦太基將軍的女兒、月神的女祭司薩朗波；場面華麗又殘酷。'),
    ('madame-chrysantheme', 3995, 'Madame Chrysanthème', '菊子夫人', 'Pierre Loti（1887）', '中高級', '法國海軍軍官在長崎跟日本女子「臨時結婚」的日記，帶著當時西方人對日本的獵奇眼光，影響了《蝴蝶夫人》。'),
    ('jurgen', 8771, 'Jurgen: A Comedy of Justice', '尤根（18+）', 'James Branch Cabell（1919）', '高級', '中年當鋪老闆得到一年青春，遊歷神話國度、地獄和天堂，一路跟女神和王后調情；出版後被控猥褻、上了法庭。'),
    ('laws-manu', 0, 'The Laws of Manu', '摩奴法典', 'Georg Bühler 英譯（1886）；sacred-texts.com', '高級', '古印度最有名的法典：種姓、婚姻、繼承、國王的職責和贖罪的規定，是了解傳統印度社會的重要文獻（內容反映古代觀念）。'),
    ('resurrection', 1938, 'Resurrection', '復活', 'Leo Tolstoy（1899）；Louise Maude 英譯', '高級', '貴族聶赫留朵夫在法庭上認出被判刑的女犯，竟是當年被他拋棄的女僕卡秋莎，他決定跟著她去西伯利亞贖罪。'),
    ('old-curiosity', 700, 'The Old Curiosity Shop', '老古玩店', 'Charles Dickens（1841）', '中高級', '小耐兒和賭輸家產的祖父被惡毒的債主奎爾普逼得逃離倫敦，一路流浪；當年讀者排隊等連載結局。'),
    ('mary-barton', 2153, 'Mary Barton', '瑪麗・巴頓', 'Elizabeth Gaskell（1848）', '中高級', '曼徹斯特紡織工人的女兒瑪麗，夾在工廠老闆的兒子和青梅竹馬之間，一樁謀殺案讓勞資衝突浮上檯面。'),
    ('edwin-drood', 564, 'The Mystery of Edwin Drood', '艾德溫・德魯德之謎', 'Charles Dickens（1870）', '中高級', '狄更斯最後一部小說，寫到一半作者就過世：年輕人艾德溫在聖誕夜失蹤，他的舅舅形跡可疑。'),
    ('vicar-wakefield', 2667, 'The Vicar of Wakefield', '威克菲德的牧師', 'Oliver Goldsmith（1766）', '中級', '善良的鄉村牧師一家接連遇到破產、女兒受騙、失火和入獄，仍然靠信念撐下去。'),
    ('roxana', 30344, 'Roxana: The Fortunate Mistress', '羅克珊娜（18+）', 'Daniel Defoe（1724）', '高級', '被丈夫拋棄的女人靠當貴族的情婦致富，一路往上爬，晚年卻被過去的秘密追上。'),
    ('bel-ami', 3733, 'Bel-Ami', '漂亮朋友', 'Guy de Maupassant（1885）', '中高級', '外表迷人卻沒什麼本事的杜洛瓦，靠一個接一個的貴婦往上爬，成了巴黎報界的大人物；諷刺第三共和的名利場。'),
    ('green-mansions', 942, 'Green Mansions', '綠廈', 'W. H. Hudson（1904）', '中高級', '逃亡到南美雨林的青年，愛上住在森林裡、會跟鳥說話的神秘少女莉瑪。'),
    ('quo-vadis', 2853, 'Quo Vadis', '你往何處去', 'Henryk Sienkiewicz；Jeremiah Curtin 英譯（1896）', '高級', '尼祿時代的羅馬：貴族軍官愛上信仰基督教的人質少女，羅馬大火和迫害基督徒的場面驚心動魄；作者後來得到諾貝爾獎。'),
    ('pan-tadeusz', 28240, 'Pan Tadeusz', '塔德伍施先生', 'Adam Mickiewicz；George Rapall Noyes 英譯（1917）', '高級', '波蘭國民史詩：1811 年立陶宛鄉間兩個貴族家族的世仇和愛情，背景是拿破崙即將進軍俄國。'),
    ('poor-folk', 2302, 'Poor Folk', '窮人', 'Fyodor Dostoevsky（1846）；C. J. Hogarth 英譯', '中高級', '杜斯妥也夫斯基的第一部小說：貧窮的老抄寫員和遠房孤女用書信互相扶持。'),
    ('possessed', 8117, 'The Possessed', '群魔', 'Fyodor Dostoevsky（1872）；Constance Garnett 英譯', '高級', '俄國小城裡一群激進青年密謀革命，最後走向謀殺與毀滅；杜斯妥也夫斯基對虛無主義的預言。'),
    ('eskimo-tales', 0, 'Tales and Traditions of the Eskimo', '愛斯基摩故事與傳說', 'Henry Rink（1875）；sacred-texts.com', '中高級', '丹麥學者林克在格陵蘭收集的一百五十則因紐特人故事：獵人、巨人、海裡的精靈和冰原上的冒險。'),
    ('kwakiutl-tales', 0, 'Kwakiutl Tales', '瓜求圖族故事', 'Franz Boas（1910）；sacred-texts.com', '高級', '人類學家鮑亞士記錄的加拿大西北岸原住民故事：渡鴉、水貂等動物英雄和祖先的傳說。'),
    ('bragelonne', 2609, 'The Vicomte de Bragelonne', '布拉熱洛納子爵', 'Alexandre Dumas（1847）', '中高級', '《三劍客》系列最後一部：年老的達太安和夥伴們捲入年輕路易十四的宮廷鬥爭，著名的「鐵面人」故事就在這裡。'),
    ('jacobs-room', 5670, "Jacob's Room", '雅各的房間', 'Virginia Woolf（1922）', '高級', '吳爾芙第一部實驗小說：透過身邊的人一個個片段，拼出年輕人雅各短暫的一生，最後他死於一次大戰。'),
    ('garden-survival', 4046, 'The Garden of Survival', '倖存的花園', 'Algernon Blackwood（1918）', '中高級', '妻子過世後，丈夫在花園和大自然裡一再感覺到她的存在；靈異作家寫的溫柔鬼故事。'),
    ('econ-consequences', 15776, 'The Economic Consequences of the Peace', '和約的經濟後果', 'John Maynard Keynes（1919）', '高級', '凱因斯參加巴黎和會後寫的批評：對德國的賠款要求太苛刻，會讓歐洲再次陷入危機。'),
    ('mary-louise', 5660, 'Mary Louise', '瑪麗・露易絲', 'L. Frank Baum（1916）', '初中級', '《綠野仙蹤》作者寫的少女推理小說：瑪麗・露易絲的祖父突然失蹤，她和朋友努力查出真相。'),
    ('philippines-century', 35899, 'The Philippines a Century Hence', '百年後的菲律賓', 'José Rizal；Charles Derbyshire 英譯（1912）', '高級', '菲律賓國父黎剎的政論文章：分析西班牙殖民統治，預測菲律賓人民終將爭取自己的未來。'),
    ('reign-of-greed', 10676, 'The Reign of Greed', '貪婪的統治（起義者）', 'José Rizal；Charles Derbyshire 英譯（1912）', '高級', '《不許犯我》的續集：主角化身富商回到馬尼拉，策劃推翻殖民政府；菲律賓獨立運動的經典小說。'),
    ('castaways', 2083, 'In Search of the Castaways', '格蘭特船長的兒女', 'Jules Verne（1868）', '中級', '一封瓶中信讓一群人環繞南半球，經過南美、澳洲和紐西蘭，尋找失蹤的格蘭特船長。'),
    ('ten-days', 3076, 'Ten Days That Shook the World', '震撼世界的十天', 'John Reed（1919）', '高級', '美國記者親眼目睹 1917 年俄國十月革命的報導，從街頭到冬宮的一手紀錄。'),
    ('antiquary-ghosts', 8486, 'Ghost Stories of an Antiquary', '古董家的鬼故事', 'M. R. James（1904）', '中高級', '劍橋學者寫的英式鬼故事經典：古老的教堂、詛咒的書和不該挖出來的東西。'),
    ('knew-too-much', 1720, 'The Man Who Knew Too Much', '知道太多的人', 'G. K. Chesterton（1922）', '中高級', '什麼都看透的 Horne Fisher 總能解開謎案，卻因為牽涉權貴，真相常常不能說出來。'),
    ('tennyson-early', 8601, 'The Early Poems of Alfred Lord Tennyson', '丁尼生早期詩選', 'Alfred Tennyson', '高級', '維多利亞時代桂冠詩人的早期作品，包括〈夏洛特夫人〉〈尤利西斯〉等名詩。'),
    ('eureka', 32037, 'Eureka: A Prose Poem', '我發現了（散文詩）', 'Edgar Allan Poe（1848）', '高級', '愛倫坡晚年對宇宙起源的想像：宇宙從一個點擴散，最後又會收回去；有人說它預言了大爆炸。'),
    ('dunwich-horror', 50133, 'The Dunwich Horror', '敦威治恐怖事件', 'H. P. Lovecraft（1929）', '中高級', '麻州偏僻小村裡，一個長得異常快的男孩和他家鎖起來的閣樓，藏著來自另一個世界的東西。'),
    ('gambara', 1873, 'Gambara', '甘巴拉', 'Honoré de Balzac（1837）', '高級', '巴爾札克的短篇：住在巴黎的義大利音樂家發明新樂器，追求完美的音樂卻沒人聽得懂。'),
    ('house-borderland', 10002, 'The House on the Borderland', '邊境之屋', 'William Hope Hodgson（1908）', '中高級', '兩個釣客在愛爾蘭廢墟找到一本手記，記錄屋主怎麼被拖進時間盡頭和怪物的世界。'),
    ('erewhon', 1906, 'Erewhon', '烏有之鄉', 'Samuel Butler（1872）', '高級', '書名倒過來就是 nowhere：旅人誤闖一個國家，那裡生病要坐牢、犯罪卻被同情，機器全被禁止。'),
    ('mother-goose', 17208, 'The Tales of Mother Goose', '鵝媽媽故事集', 'Charles Perrault；Charles Welsh 英譯（1901）', '初級', '佩羅的童話：灰姑娘、睡美人、穿長靴的貓、小紅帽，很多迪士尼故事的源頭。'),
    ('public-speaking', 16317, 'The Art of Public Speaking', '公眾演說的藝術', 'J. Berg Esenwein、Dale Carnegie（1915）', '中級', '卡內基早期和人合寫的演講書：怎麼克服緊張、用聲音和停頓、讓聽眾記住你。'),
    ('sleepy-hollow', 41, 'The Legend of Sleepy Hollow', '睡谷傳說', 'Washington Irving（1820）', '中級', '膽小的鄉村老師在萬聖節夜晚遇上無頭騎士；美國最有名的鬼故事之一。'),
    ('ruth-fielding', 4985, 'Ruth Fielding of the Red Mill', '紅磨坊的露絲', 'Alice B. Emerson（1913）', '初級', '孤兒露絲搬到磨坊投靠吝嗇的舅舅，靠勇氣和善良慢慢贏得大家的心；美國少女系列小說。'),
    ('sakoontala', 12169, 'Sakoontala, or The Lost Ring', '沙恭達羅', 'Kalidasa；Monier Monier-Williams 英譯（1872）', '高級', '印度古典梵文戲劇：國王愛上林中少女沙恭達羅，卻因詛咒忘了她，直到找回那枚戒指。'),
    ('madman', 5616, 'The Madman', '瘋人', 'Kahlil Gibran（1918）', '中級', '紀伯倫第一本英文書：一個「瘋子」用短短的寓言和詩，看穿人戴的面具。'),
    ('forerunner', 54580, 'The Forerunner', '先驅者', 'Kahlil Gibran（1920）', '中級', '紀伯倫的寓言詩集，延續《瘋人》的風格，寫人怎麼一步步成為更好的自己。'),
    ('volsungs', 1152, 'The Story of the Volsungs', '沃爾松格薩迦', 'Eiríkr Magnússon、William Morris 英譯（1888）', '高級', '北歐英雄西格德屠龍、得到受詛咒的黃金，以及女武神布倫希爾德的悲劇；華格納歌劇的來源之一。'),
    ('nibelungenlied', 7321, 'The Nibelungenlied', '尼伯龍根之歌', 'George Henry Needler 英譯（1904）', '高級', '中世紀德國史詩：屠龍英雄齊格飛被害，妻子克琳希德展開長年的復仇。'),
    ('song-of-roland', 391, 'The Song of Roland', '羅蘭之歌', 'C. K. Scott Moncrieff 英譯（1919）', '高級', '法國最古老的史詩：查理曼的騎士羅蘭在庇里牛斯山斷後，寧死也不吹號角求救。'),
    ('kotto', 55473, 'Kotto', '骨董', 'Lafcadio Hearn（1902）', '中高級', '小泉八雲蒐集的日本怪談和隨筆：幽靈、昆蟲、佛教故事，〈茶碗之中〉就在這本。'),
    ('fiammetta', 10006, 'La Fiammetta', '菲婭美塔的哀歌（18+）', 'Giovanni Boccaccio；James C. Brogan 英譯（1907）', '高級', '《十日談》作者的心理小說：已婚貴婦愛上年輕人，被拋棄後用第一人稱傾訴慾望、嫉妒和痛苦。'),
    ('his-hour', 9470, 'His Hour', '他的時刻（18+）', 'Elinor Glyn（1910）', '中級', '《三星期》作者的作品：英國寡婦在埃及和俄國遇上霸道的俄國王子，兩人之間充滿危險的吸引力。'),
    ('jaina-sutras-1', 0, 'Jaina Sutras, Part I', '耆那教經典（上）', 'Hermann Jacobi 英譯（1884）；sacred-texts.com', '高級', '耆那教兩部重要經典：教導僧人不傷害任何生命的《阿迦蘭迦經》，和記錄教主大雄生平的《劫波經》。'),
    ('jaina-sutras-2', 0, 'Jaina Sutras, Part II', '耆那教經典（下）', 'Hermann Jacobi 英譯（1895）；sacred-texts.com', '高級', '《最後的教誨》和《經集》：耆那教對紀律、苦行和解脫的教導。'),
    ('buddhist-suttas', 0, 'Buddhist Suttas', '佛教經典選（大般涅槃經等）', 'T. W. Rhys Davids 英譯（1881）；sacred-texts.com', '高級', '收《大般涅槃經》（佛陀最後的旅程）、《轉法輪經》（第一次說法）等七部巴利文經典。'),
    ('milinda', 0, 'The Questions of King Milinda', '彌蘭王問經', 'T. W. Rhys Davids 英譯（1890、1894）；sacred-texts.com', '高級', '希臘裔國王彌蘭陀和比丘那先的對話：如果沒有「我」，那是誰在輪迴？佛教哲學的經典問答。'),
    ('shu-king', 0, 'The Shû King and the Religious Portions of the Shih King', '書經（附詩經中的宗教詩）', 'James Legge 英譯（1879）；sacred-texts.com', '高級', '理雅各翻譯的《尚書》：堯舜禹到周朝的典誥誓命，是中國最古老的史書；後半附《詩經》裡和祭祀有關的詩。'),
    ('li-ki', 0, 'The Lî Kî (Book of Rites), Part I', '禮記（上）', 'James Legge 英譯（1885）；sacred-texts.com', '高級', '儒家五經之一《禮記》的前十篇：曲禮、檀弓、王制、月令、禮運等，記錄古代中國的禮儀和制度。'),
    ('vendidad', 0, 'The Zend-Avesta, Part I: The Vendîdâd', '阿維斯陀經（一）：驅魔書', 'James Darmesteter 英譯（1880）；sacred-texts.com', '高級', '祆教（瑣羅亞斯德教）聖典：善神阿胡拉・馬茲達創造世界、對抗惡靈的律法和潔淨規定。'),
    ('yasts', 0, 'The Zend-Avesta, Part II: The Sîrôzahs, Yasts and Nyâyis', '阿維斯陀經（二）：頌歌', 'James Darmesteter 英譯（1882）；sacred-texts.com', '高級', '祆教向太陽、月亮、水和各位神祇唱的頌歌，有古代伊朗英雄傳說的片段。'),
    ('yasna', 0, 'The Zend-Avesta, Part III: The Yasna', '阿維斯陀經（三）：亞斯納', 'L. H. Mills 英譯（1887）；sacred-texts.com', '高級', '祆教的禮拜經文，包括據說是瑣羅亞斯德本人作的《伽薩》詩歌。'),
    ('bundahis', 0, 'Pahlavi Texts, Part I: The Bundahis', '班達希申（祆教創世書）', 'E. W. West 英譯（1880）；sacred-texts.com', '高級', '中古波斯文的祆教創世故事：善惡兩神的鬥爭、世界的形成、第一個人類，以及末日的預言。'),
    ('kebra-nagast', 0, 'The Kebra Nagast (The Glory of Kings)', '列王的榮耀', 'E. A. Wallis Budge 英譯（1922）；sacred-texts.com', '高級', '衣索比亞的國族史詩：示巴女王拜訪所羅門王，生下兒子曼涅里克，他把約櫃帶回衣索比亞，建立所羅門王朝。'),
    ("darwin-infant", 0, "A Biographical Sketch of an Infant", "一個嬰兒的成長紀錄", "Charles Darwin（1877）；psychclassics.yorku.ca", "高級", "達爾文根據多年前觀察自己長子的筆記，記錄嬰兒怎麼開始笑、生氣、害怕、學說話，是兒童心理學最早的觀察報告之一。"),
    ("koffka-perception", 0, "Perception: An Introduction to the Gestalt-Theorie", "知覺：完形理論導論", "Kurt Koffka（1922）；psychclassics.yorku.ca", "高級", "完形心理學三巨頭之一的考夫卡，第一次用英文向美國介紹「整體大於部分的總和」的完形理論。"),
    ("tolman-formula", 0, "A New Formula for Behaviorism", "行為主義的新公式", "Edward C. Tolman（1922）；psychclassics.yorku.ca", "高級", "托爾曼提出「有目的的行為主義」：研究行為也要考慮目標和期待，後來發展成他有名的「認知地圖」研究。"),
]

HEAD_RE = re.compile(r"^(chapter|stave|adventure|book|part)\b[\s.:—-]*([0-9]+|[ivxlc]+|one|two|three|four|five|six|seven|eight|nine|ten|first|second|third|fourth|fifth)\b.*$|^[IVXLC]+\.\s+[A-Z].{0,60}$|^[0-9]{1,2}\.?$", re.I)
ABBR = r"(?<!\bMr\.)(?<!\bMrs\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bMs\.)(?<!\bMt\.)(?<!\bNo\.)"
# 分類：沒寫的都是「經典小說」
KIND = {**{k: "東方經典與思想" for k in ('analects', 'tao-te-ching', 'zhuangzi', 'art-of-war', 'gita', 'chinese-lit', 'bushido', 'book-of-tea')}, **{k: "西方哲學" for k in ('meditations', 'apology', 'republic', 'enchiridion', 'consolation', 'prince', 'descartes', 'locke', 'hume', 'kant-morals', 'hegel-hist-phil', 'schopenhauer', 'on-liberty')}, "franklin": "傳記與自傳", "up-from-slavery": "傳記與自傳", "douglass": "傳記與自傳", "shijing": "經典詩歌", "liaozhai-2": "神話與傳說", "chinese-fairy": "神話與傳說", "chinese-folk": "神話與傳說", "chinese-wonder": "神話與傳說", "lute-jade": "經典詩歌", "odyssey": "神話與傳說", "iliad": "神話與傳說", "liaozhai": "神話與傳說", "gitanjali": "經典詩歌", **{k: "神話與傳說" for k in ("heroes", "norse", "robin-hood", "king-arthur", "arabian", "india-tales", "china-myths", "japan-tales", "au-legends", "west-africa", "sioux")}, "pankhurst": "傳記與自傳",

        "speeches": "名言與名篇", "speeches-world": "名言與名篇", "speeches-asia": "名言與名篇", "paterson": "經典詩歌"}
# 小分類覆寫（2026-12-16 重新分類）
KIND.update({k: v for v, ks in {'兒童文學與童話': 'peter-rabbit velveteen oz alice peter-pan secret-garden black-beauty jungle-book railway-children dot-kangaroo happy-prince seven-aussies', '短篇小說': 'four-million lawson tolstoy chekhov sherlock', '民間故事與奇譚': 'aesop arabian india-tales japan-tales au-legends west-africa sioux chinese-fairy chinese-folk chinese-wonder liaozhai liaozhai-2 robin-hood', '神話與史詩': 'heroes odyssey iliad norse king-arthur china-myths'}.items() for k in ks.split()})
KIND = {k: ("神話與史詩" if v == "神話與傳說" else v) for k, v in KIND.items()}
# 地區（書單的「地區」篩選）
REGION = {k: v for v, ks in {'中國': 'analects tao-te-ching zhuangzi red-chamber red-chamber-2 three-kingdoms liaozhai liaozhai-2 chinese-lit lute-jade chinese-fairy chinese-folk chinese-wonder shijing art-of-war china-myths', '日本・印度・亞洲': 'gita bushido book-of-tea gitanjali india-tales japan-tales speeches-asia', '歐洲': 'aesop alice peter-pan secret-garden christmas-carol sherlock black-beauty jungle-book railway-children happy-prince tolstoy chekhov meditations apology republic enchiridion consolation prince descartes locke hume kant-morals hegel-hist-phil schopenhauer on-liberty pankhurst heroes odyssey iliad norse robin-hood king-arthur treasure-island peter-rabbit velveteen speeches-world', '美洲': 'oz anne little-women four-million call-wild speeches franklin up-from-slavery douglass sioux', '澳洲': 'dot-kangaroo seven-aussies lawson paterson au-legends', '非洲與中東': 'arabian west-africa'}.items() for k in ks.split()}
KIND.update({k: "戲劇" for k in "lamb-shakespeare hamlet macbeth romeo-juliet king-lear midsummer merchant-venice julius-caesar dolls-house tartuffe earnest".split()})
KIND["sonnets"] = "經典詩歌"
REGION.update({k: "歐洲" for k in "lamb-shakespeare hamlet macbeth romeo-juliet king-lear midsummer merchant-venice julius-caesar sonnets dolls-house tartuffe earnest pride-prejudice jane-eyre two-cities great-expectations frankenstein dorian-gray crime-punishment".split()})
REGION["tom-sawyer"] = "美洲"
KIND['plutarch'] = '歷史經典'
REGION['plutarch'] = '歐洲'
KIND['gallic-war'] = '歷史經典'
REGION['gallic-war'] = '歐洲'
KIND['thucydides'] = '歷史經典'
REGION['thucydides'] = '歐洲'
KIND['origin-species'] = '科學經典'
REGION['origin-species'] = '歐洲'
KIND['candle'] = '科學經典'
REGION['candle'] = '歐洲'
KIND["white-snake"] = "民間故事與奇譚"
KIND["journey-west"] = KIND["water-margin"] = KIND["fengshen"] = KIND["rulin"] = KIND["haoqiu"] = "經典小說"
KIND["soushenji"] = "民間故事與奇譚"
KIND.update({'middlemarch': '經典小說', 'room-view': '經典小說', 'tom-jones': '經典小說', 'ulysses': '經典小說', 'blue-castle': '經典小說', 'enchanted-april': '經典小說', 'cranford': '經典小說', 'twenty-years': '經典小說', 'yellow-wallpaper': '短篇小說', 'humphry-clinker': '經典小說', 'modest-proposal': '散文與隨筆', 'chekhov-stories': '短篇小說', 'zarathustra': '西方哲學', 'sense-sensibility': '經典小說', 'gift-magi': '短篇小說', 'persuasion': '經典小說', 'king-yellow': '短篇小說', 'bleak-house': '經典小說', 'white-nights': '短篇小說', 'study-scarlet': '經典小說', 'copperfield': '經典小說', 'josephus-antiquities': '歷史經典', 'poe-works-2': '短篇小說', 'hongloumeng-cn': '經典小說', 'sanguo-cn': '經典小說', 'liaozhai-cn': '民間故事與奇譚', 'shiji-cn': '歷史經典', 'jingshi': '短篇小說', 'zibuyu': '民間故事與奇譚', 'jingu': '短篇小說', 'shijing-cn': '經典詩歌', 'jinghuayuan': '經典小說', 'laocan': '經典小說', 'xingshi': '短篇小說', 'yushi': '短篇小說', 'suitang': '經典小說', 'yuewei': '民間故事與奇譚', 'dongzhou': '經典小說', 'xuxiake': '散文與隨筆', 'shishuo': '散文與隨筆', 'guwen': '散文與隨筆', 'paian1': '短篇小說', 'ershinian': '經典小說', 'sanxia': '經典小說', 'ernv': '經典小說', 'tiangong': '科學經典', 'caigentan': '東方經典與思想', 'mudanting': '戲劇', 'xixiang': '戲劇', 'libai': '經典詩歌', 'renjian': '經典詩歌', 'mengxi': '科學經典', 'taoan': '散文與隨筆', 'shuotang': '經典小說', 'doupeng': '短篇小說', 'yijing-cn': '東方經典與思想', 'nahan': '短篇小說', 'zhaohua': '散文與隨筆', 'panghuang': '短篇小說', 'yecao': '經典詩歌', 'jinpingmei': '成人文學（18+）', 'roupu': '成人文學（18+）'})
REGION.update({'middlemarch': '歐洲', 'room-view': '歐洲', 'tom-jones': '歐洲', 'ulysses': '歐洲', 'blue-castle': '美洲', 'enchanted-april': '歐洲', 'cranford': '歐洲', 'twenty-years': '歐洲', 'yellow-wallpaper': '美洲', 'humphry-clinker': '歐洲', 'modest-proposal': '歐洲', 'chekhov-stories': '歐洲', 'zarathustra': '歐洲', 'sense-sensibility': '歐洲', 'gift-magi': '美洲', 'persuasion': '歐洲', 'king-yellow': '美洲', 'bleak-house': '歐洲', 'white-nights': '歐洲', 'study-scarlet': '歐洲', 'copperfield': '歐洲', 'josephus-antiquities': '非洲與中東', 'poe-works-2': '美洲', 'hongloumeng-cn': '中國', 'sanguo-cn': '中國', 'liaozhai-cn': '中國', 'shiji-cn': '中國', 'jingshi': '中國', 'zibuyu': '中國', 'jingu': '中國', 'shijing-cn': '中國', 'jinghuayuan': '中國', 'laocan': '中國', 'xingshi': '中國', 'yushi': '中國', 'suitang': '中國', 'yuewei': '中國', 'dongzhou': '中國', 'xuxiake': '中國', 'shishuo': '中國', 'guwen': '中國', 'paian1': '中國', 'ershinian': '中國', 'sanxia': '中國', 'ernv': '中國', 'tiangong': '中國', 'caigentan': '中國', 'mudanting': '中國', 'xixiang': '中國', 'libai': '中國', 'renjian': '中國', 'mengxi': '中國', 'taoan': '中國', 'shuotang': '中國', 'doupeng': '中國', 'yijing-cn': '中國', 'nahan': '中國', 'zhaohua': '中國', 'panghuang': '中國', 'yecao': '中國', 'jinpingmei': '中國', 'roupu': '中國'})
KIND["venus-furs"] = "成人文學（18+）"
REGION["venus-furs"] = "歐洲"
KIND.update({"lady-chatterley": "成人文學（18+）", "kama-sutra": "成人文學（18+）", "bijoux-indiscrets": "成人文學（18+）"})
REGION.update({"lady-chatterley": "歐洲", "kama-sutra": "日本・印度・亞洲", "bijoux-indiscrets": "歐洲"})
KIND["shanhaijing"] = "神話與史詩"
KIND["fusheng"] = "散文與隨筆"
KIND["tao-te-ching-new"] = "東方經典與思想"
REGION["tao-te-ching-new"] = "中國"
REGION["white-snake"] = "中國"
for _b in ("journey-west", "water-margin", "fengshen", "rulin", "soushenji", "fusheng", "shanhaijing", "haoqiu"):
    REGION[_b] = "中國"
KIND.update({"kalevala": "神話與史詩", "othello": "戲劇", "tempest": "戲劇", "scarlet-letter": "經典小說", "oliver-twist": "經典小說", "heidi": "兒童文學與童話", "paradise-lost": "經典詩歌", "beowulf": "神話與史詩", "decameron": "短篇小說", "gilgamesh": "神話與史詩", "wind-willows": "兒童文學與童話", "social-contract": "政治、經濟與社會", "keller": "傳記與自傳", "souls-black-folk": "政治、經濟與社會", "sun-also-rises": "經典小說", "winnie-pooh": "兒童文學與童話", "pooh-corner": "兒童文學與童話", "relativity": "科學經典", "russell-problems": "西方哲學", "prophet": "經典詩歌", "mencius": "東方經典與思想", "great-learning": "東方經典與思想", "shinto": "宗教經典", "anabasis": "歷史經典", "livy": "歷史經典", "tacitus-tiberius": "歷史經典", "life-johnson": "傳記與自傳", "mill-autobio": "傳記與自傳", "rousseau-confessions": "傳記與自傳", "twelve-caesars": "傳記與自傳", "bronte-life": "傳記與自傳", "mississippi": "傳記與自傳", "kjv-bible": "宗教經典", "imitation-christ": "宗教經典", "book-mormon": "宗教經典", "golden-bough": "政治、經濟與社會", "gibbon-1": "歷史經典", "federalist": "政治、經濟與社會", "democracy-america": "政治、經濟與社會", "wealth-nations": "政治、經濟與社會", "descent-man": "科學經典", "wuthering-heights": "經典小說", "dracula": "經典小說", "heart-darkness": "經典小說", "gulliver": "經典小說", "robinson-crusoe": "經典小說", "emma": "經典小說", "huck-finn": "經典小說", "time-machine": "經典小說", "war-worlds": "經典小說", "jekyll-hyde": "經典小說", "candide": "經典小說", "notes-underground": "經典小說", "dubliners": "短篇小說", "great-gatsby": "經典小說", "kwaidan": "民間故事與奇譚", "equiano": "傳記與自傳", "faust": "戲劇", "oedipus": "戲劇", "walden": "散文與隨筆", "elia": "散文與隨筆", "beagle": "科學經典", "symposium": "西方哲學", "herodotus": "歷史經典", "herodotus-2": "歷史經典", "mabinogion": "神話與史詩", "moby-dick": "經典小說", "leaves-grass": "經典詩歌", "cellini": "傳記與自傳", "koran": "宗教經典", "bacon-essays": "散文與隨筆", "russian-fairy": "民間故事與奇譚"})
REGION.update({"kalevala": "歐洲", "othello": "歐洲", "tempest": "歐洲", "scarlet-letter": "美洲", "oliver-twist": "歐洲", "heidi": "歐洲", "paradise-lost": "歐洲", "beowulf": "歐洲", "decameron": "歐洲", "gilgamesh": "非洲與中東", "wind-willows": "歐洲", "social-contract": "歐洲", "keller": "美洲", "souls-black-folk": "美洲", "sun-also-rises": "美洲", "winnie-pooh": "歐洲", "pooh-corner": "歐洲", "relativity": "歐洲", "russell-problems": "歐洲", "prophet": "非洲與中東", "mencius": "中國", "great-learning": "中國", "shinto": "日本・印度・亞洲", "anabasis": "歐洲", "livy": "歐洲", "tacitus-tiberius": "歐洲", "life-johnson": "歐洲", "mill-autobio": "歐洲", "rousseau-confessions": "歐洲", "twelve-caesars": "歐洲", "bronte-life": "歐洲", "mississippi": "美洲", "kjv-bible": "非洲與中東", "imitation-christ": "歐洲", "book-mormon": "美洲", "golden-bough": "歐洲", "gibbon-1": "歐洲", "federalist": "美洲", "democracy-america": "歐洲", "wealth-nations": "歐洲", "descent-man": "歐洲", "wuthering-heights": "歐洲", "dracula": "歐洲", "heart-darkness": "歐洲", "gulliver": "歐洲", "robinson-crusoe": "歐洲", "emma": "歐洲", "huck-finn": "美洲", "time-machine": "歐洲", "war-worlds": "歐洲", "jekyll-hyde": "歐洲", "candide": "歐洲", "notes-underground": "歐洲", "dubliners": "歐洲", "great-gatsby": "美洲", "kwaidan": "日本・印度・亞洲", "equiano": "非洲與中東", "faust": "歐洲", "oedipus": "歐洲", "walden": "美洲", "elia": "歐洲", "beagle": "歐洲", "symposium": "歐洲", "herodotus": "歐洲", "herodotus-2": "歐洲", "mabinogion": "歐洲", "moby-dick": "美洲", "leaves-grass": "美洲", "cellini": "歐洲", "koran": "非洲與中東", "bacon-essays": "歐洲", "russian-fairy": "歐洲"})
KIND.update({'uncle-tom': '經典小說', 'baskervilles': '經典小說', 'dead-souls': '經典小說', 'rubaiyat': '經典詩歌', 'common-sense': '政治、經濟與社會'})
REGION.update({'uncle-tom': '美洲', 'baskervilles': '歐洲', 'dead-souls': '歐洲', 'rubaiyat': '非洲與中東', 'common-sense': '美洲'})
KIND.update({'hazlitt-table': '散文與隨筆', 'virginibus': '散文與隨筆', 'tremendous-trifles': '散文與隨筆', 'mitford-japan': '民間故事與奇譚', 'hindu-lit': '民間故事與奇譚'})
REGION.update({'hazlitt-table': '歐洲', 'virginibus': '歐洲', 'tremendous-trifles': '歐洲', 'mitford-japan': '日本・印度・亞洲', 'hindu-lit': '日本・印度・亞洲'})
KIND.update({'huygens-light': '科學經典', 'gospel-buddha': '宗教經典', 'kant-pure-reason': '西方哲學', 'tractatus': '西方哲學', 'aston-shinto': '宗教經典'})
REGION.update({'huygens-light': '歐洲', 'gospel-buddha': '日本・印度・亞洲', 'kant-pure-reason': '歐洲', 'tractatus': '歐洲', 'aston-shinto': '日本・印度・亞洲'})
KIND.update({'just-so': '兒童文學與童話', 'five-children': '兒童文學與童話', 'saki-beasts': '短篇小說', 'fathers-sons': '經典小說', 'marco-polo': '歷史經典'})
KIND.update({'kidnapped': '經典小說', 'zenda': '經典小說', 'silas-marner': '經典小說', 'north-south': '經典小說', 'scarlet-pimpernel': '經典小說', 'last-mohicans': '經典小說', 'hard-times': '經典小說', 'vanity-fair': '經典小說', 'anne-avonlea': '兒童文學與童話', 'ivan-ilych': '短篇小說', 'pilgrims-progress': '宗教經典', 'utopia': '政治、經濟與社會', 'emerson-essays': '散文與隨筆', 'darwin-emotions': '科學經典', 'hedda-gabler': '戲劇', 'ideal-husband': '戲劇', 'ancient-mariner': '經典詩歌', 'eminent-victorians': '傳記與自傳', 'ovid-art-love': '成人文學（18+）', 'ovid-amores': '成人文學（18+）'})
REGION.update({'kidnapped': '歐洲', 'zenda': '歐洲', 'silas-marner': '歐洲', 'north-south': '歐洲', 'scarlet-pimpernel': '歐洲', 'last-mohicans': '美洲', 'hard-times': '歐洲', 'vanity-fair': '歐洲', 'anne-avonlea': '美洲', 'ivan-ilych': '歐洲', 'pilgrims-progress': '歐洲', 'utopia': '歐洲', 'emerson-essays': '美洲', 'darwin-emotions': '歐洲', 'hedda-gabler': '歐洲', 'ideal-husband': '歐洲', 'ancient-mariner': '歐洲', 'eminent-victorians': '歐洲', 'ovid-art-love': '歐洲', 'ovid-amores': '歐洲'})
KIND.update({'tagore-crescent': '經典詩歌', 'tagore-gardener': '經典詩歌', 'age-innocence': '經典小說', 'connecticut': '經典小說', 'two-years-mast': '傳記與自傳'})
REGION.update({'tagore-crescent': '日本・印度・亞洲', 'tagore-gardener': '日本・印度・亞洲', 'age-innocence': '美洲', 'connecticut': '美洲', 'two-years-mast': '美洲'})
KIND.update({'madding': '經典小說', 'casterbridge': '經典小說', 'turn-screw': '短篇小說', 'portrait-lady': '經典小說', 'ethan-frome': '經典小說', 'my-antonia': '經典小說', 'jungle': '經典小說', 'red-badge': '經典小說', 'hiawatha': '經典詩歌', 'subjection-women': '政治、經濟與社會', 'civil-disobedience': '政治、經濟與社會', 'varieties': '宗教經典', 'kim': '經典小說', 'king-solomon': '經典小說', 'flowers-evil': '成人文學（18+）', 'hadji-murad': '經典小說', 'poetic-edda': '神話與史詩', 'nihongi': '歷史經典', 'alchemy-happiness': '宗教經典', 'ghostly-japan': '民間故事與奇譚'})
REGION.update({'madding': '歐洲', 'casterbridge': '歐洲', 'turn-screw': '歐洲', 'portrait-lady': '歐洲', 'ethan-frome': '美洲', 'my-antonia': '美洲', 'jungle': '美洲', 'red-badge': '美洲', 'hiawatha': '美洲', 'subjection-women': '歐洲', 'civil-disobedience': '美洲', 'varieties': '美洲', 'kim': '日本・印度・亞洲', 'king-solomon': '非洲與中東', 'flowers-evil': '歐洲', 'hadji-murad': '歐洲', 'poetic-edda': '歐洲', 'nihongi': '日本・印度・亞洲', 'alchemy-happiness': '非洲與中東', 'ghostly-japan': '日本・印度・亞洲'})
KIND.update({'aeneid': '神話與史詩', 'canterbury': '經典詩歌', 'nicomachean': '西方哲學', 'hooke-micro': '科學經典', 'newton-opticks': '科學經典', 'sojourner': '傳記與自傳', 'grant-memoirs': '傳記與自傳', 'areopagitica': '政治、經濟與社會', 'princess-goblin': '兒童文學與童話', 'fauntleroy': '兒童文學與童話', 'dolittle': '兒童文學與童話', 'blake-songs': '經典詩歌', 'prester-john': '經典小說', 'chekhov-plays': '戲劇', 'roxana': '成人文學（18+）', 'book-dead': '宗教經典', 'kojiki': '神話與史詩', 'engels-utopian': '政治、經濟與社會'})
REGION.update({'aeneid': '歐洲', 'canterbury': '歐洲', 'nicomachean': '歐洲', 'hooke-micro': '歐洲', 'newton-opticks': '歐洲', 'sojourner': '美洲', 'grant-memoirs': '美洲', 'areopagitica': '歐洲', 'princess-goblin': '歐洲', 'fauntleroy': '歐洲', 'dolittle': '歐洲', 'blake-songs': '歐洲', 'prester-john': '非洲與中東', 'chekhov-plays': '歐洲', 'roxana': '歐洲', 'book-dead': '非洲與中東', 'kojiki': '日本・印度・亞洲', 'engels-utopian': '歐洲'})
# 12/23 20:07 使用者問「心理學的書有找嗎？」→ 新增「心理學」小分類（哲學與思想底下）
KIND.update({'james-briefer': '心理學', 'james-principles-1': '心理學', 'james-principles-2': '心理學', 'james-teachers': '心理學', 'freud-dream-psych': '心理學', 'jung-unconscious': '心理學', 'le-bon-crowd': '心理學', 'varieties': '心理學'})
REGION.update({'james-briefer': '美洲', 'james-principles-1': '美洲', 'james-principles-2': '美洲', 'james-teachers': '美洲', 'freud-dream-psych': '歐洲', 'jung-unconscious': '歐洲', 'le-bon-crowd': '歐洲', 'varieties': '美洲'})
KIND.update({'golden-ass': '成人文學（18+）', 'ovid-remedy': '成人文學（18+）', 'women-in-love': '成人文學（18+）'})
REGION.update({'golden-ass': '非洲與中東', 'ovid-remedy': '歐洲', 'women-in-love': '歐洲'})
KIND.update({'northanger': '經典小說', 'mansfield': '經典小說', 'sign-four': '經典小說', 'moonstone': '經典小說', 'three-men-boat': '經典小說', 'white-fang': '經典小說', 'little-princess': '兒童文學與童話', 'ivanhoe': '經典小說', 'woman-white': '經典小說', 'pollyanna': '兒童文學與童話'})
REGION.update({'northanger': '歐洲', 'mansfield': '歐洲', 'sign-four': '歐洲', 'moonstone': '歐洲', 'three-men-boat': '歐洲', 'white-fang': '美洲', 'little-princess': '歐洲', 'ivanhoe': '歐洲', 'woman-white': '歐洲', 'pollyanna': '美洲'})
REGION.update({'just-so': '歐洲', 'five-children': '歐洲', 'saki-beasts': '歐洲', 'fathers-sons': '歐洲', 'marco-polo': '日本・印度・亞洲'})
KIND['divine-comedy'] = '經典詩歌'
REGION['divine-comedy'] = '歐洲'
KIND['persian-lit'] = '經典詩歌'
REGION['persian-lit'] = '非洲與中東'
KIND['ramayana'] = '神話與史詩'
REGION['ramayana'] = '日本・印度・亞洲'
KIND['shakuntala'] = '戲劇'
REGION['shakuntala'] = '日本・印度・亞洲'
KIND['grimm'] = '兒童文學與童話'
REGION['grimm'] = '歐洲'
KIND['andersen'] = '兒童文學與童話'
REGION['andersen'] = '歐洲'
KIND['popol-vuh'] = '神話與史詩'
REGION['popol-vuh'] = '美洲'
KIND['upanishads'] = '東方經典與思想'
REGION['upanishads'] = '日本・印度・亞洲'
KIND['dhammapada'] = '東方經典與思想'
REGION['dhammapada'] = '日本・印度・亞洲'
KIND['ptahhotep'] = '東方經典與思想'
REGION['ptahhotep'] = '非洲與中東'
KIND['ghazali'] = '東方經典與思想'
REGION['ghazali'] = '非洲與中東'
KIND['aristotle-politics'] = '西方哲學'
REGION['aristotle-politics'] = '歐洲'
KIND['spinoza-ethics'] = '西方哲學'
REGION['spinoza-ethics'] = '歐洲'
KIND['leviathan'] = '西方哲學'
REGION['leviathan'] = '歐洲'
KIND['beyond-good-evil'] = '西方哲學'
REGION['beyond-good-evil'] = '歐洲'
KIND['augustine'] = '西方哲學'
REGION['augustine'] = '非洲與中東'
KIND['lucretius'] = '西方哲學'
REGION['lucretius'] = '歐洲'
KIND['manifesto'] = '西方哲學'
REGION['manifesto'] = '歐洲'
KIND['montaigne'] = '散文與隨筆'
REGION['montaigne'] = '歐洲'
REGION['les-mis'] = '歐洲'
REGION['anna-karenina'] = '歐洲'
REGION['war-peace'] = '歐洲'
REGION['karamazov'] = '歐洲'
REGION['bovary'] = '歐洲'
REGION['quixote'] = '歐洲'
REGION['monte-cristo'] = '歐洲'
REGION['werther'] = '歐洲'
REGION['eighty-days'] = '歐洲'
REGION['noli'] = '日本・印度・亞洲'
REGION['home-world'] = '日本・印度・亞洲'

# 名言與名篇：一篇一章。來源 pg:<古騰堡編號>、ws:<英文維基文庫標題>、text:<原文>（短的直接寫在這裡）
GETTYSBURG = """Four score and seven years ago our fathers brought forth on this continent, a new nation, conceived in Liberty, and dedicated to the proposition that all men are created equal.

Now we are engaged in a great civil war, testing whether that nation, or any nation so conceived and so dedicated, can long endure. We are met on a great battle-field of that war. We have come to dedicate a portion of that field, as a final resting place for those who here gave their lives that that nation might live. It is altogether fitting and proper that we should do this.

But, in a larger sense, we can not dedicate—we can not consecrate—we can not hallow—this ground. The brave men, living and dead, who struggled here, have consecrated it, far above our poor power to add or detract. The world will little note, nor long remember what we say here, but it can never forget what they did here. It is for us the living, rather, to be dedicated here to the unfinished work which they who fought here have thus far so nobly advanced. It is rather for us to be here dedicated to the great task remaining before us—that from these honored dead we take increased devotion to that cause for which they gave the last full measure of devotion—that we here highly resolve that these dead shall not have died in vain—that this nation, under God, shall have a new birth of freedom—and that government of the people, by the people, for the people, shall not perish from the earth."""
PREAMBLE = """We the People of the United States, in Order to form a more perfect Union, establish Justice, insure domestic Tranquility, provide for the common defence, promote the general Welfare, and secure the Blessings of Liberty to ourselves and our Posterity, do ordain and establish this Constitution for the United States of America."""
DONNE = """No man is an island, entire of itself; every man is a piece of the continent, a part of the main. If a clod be washed away by the sea, Europe is the less, as well as if a promontory were, as well as if a manor of thy friend's or of thine own were. Any man's death diminishes me, because I am involved in mankind; and therefore never send to know for whom the bell tolls; it tolls for thee."""
AU_PREAMBLE = """Whereas the people of New South Wales, Victoria, South Australia, Queensland, and Tasmania, humbly relying on the blessing of Almighty God, have agreed to unite in one indissoluble Federal Commonwealth under the Crown of the United Kingdom of Great Britain and Ireland, and under the Constitution hereby established."""
TAGORE35 = """Where the mind is without fear and the head is held high; Where knowledge is free; Where the world has not been broken up into fragments by narrow domestic walls; Where words come out from the depth of truth; Where tireless striving stretches its arms towards perfection; Where the clear stream of reason has not lost its way into the dreary desert sand of dead habit; Where the mind is led forward by thee into ever-widening thought and action— Into that heaven of freedom, my Father, let my country awake."""
COLLECTIONS = {
    "tractatus": [  # 古騰堡 5740 只有 PDF／TeX，沒有 HTML，改用 Wittgenstein Project 的英文版（公共領域，根據古騰堡本）
        ("Tractatus Logico-Philosophicus", "邏輯哲學論", "url:https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_(English)"),
    ],
    "james-automata": [  # psychclassics.yorku.ca
        ("Are We Automata?", "我們是自動機器嗎？", "url:https://psychclassics.yorku.ca/James/automata.htm"),
    ],
    "james-pure-experience": [  # psychclassics.yorku.ca
        ("A World of Pure Experience", "純粹經驗的世界", "url:https://psychclassics.yorku.ca/James/experience.htm"),
    ],
    "galton-imagery": [  # psychclassics.yorku.ca
        ("Statistics of Mental Imagery", "心像的統計", "url:https://psychclassics.yorku.ca/Galton/imagery.htm"),
    ],
    "hall-new-psych": [  # psychclassics.yorku.ca
        ("The New Psychology", "新心理學", "url:https://psychclassics.yorku.ca/Hall/newpsych.htm"),
    ],
    "watson-thinking": [  # psychclassics.yorku.ca
        ("Is Thinking Merely the Action of Language Mechanisms?", "思考只是語言機制的動作嗎？", "url:https://psychclassics.yorku.ca/Watson/thinking.htm"),
    ],
    "dewey-new-psych": [  # psychclassics.yorku.ca
        ("The New Psychology", "新心理學（杜威）", "url:https://psychclassics.yorku.ca/Dewey/newpsych.htm"),
    ],
    "mead-social-self": [  # psychclassics.yorku.ca
        ("The Social Self", "社會自我", "url:https://psychclassics.yorku.ca/Mead/socialself.htm"),
    ],
    "darwin-infant": [  # psychclassics.yorku.ca
        ("A Biographical Sketch of an Infant", "一個嬰兒的成長紀錄", "url:https://psychclassics.yorku.ca/Darwin/infant.htm"),
    ],
    "koffka-perception": [  # psychclassics.yorku.ca
        ("Perception: An Introduction to the Gestalt-Theorie", "知覺：完形理論導論", "url:https://psychclassics.yorku.ca/Koffka/Perception/perception.htm"),
    ],
    "tolman-formula": [  # psychclassics.yorku.ca
        ("A New Formula for Behaviorism", "行為主義的新公式", "url:https://psychclassics.yorku.ca/Tolman/formula.htm"),
    ],
    'freud-origin': [('Lecture I', '第 1 講', 'url:https://psychclassics.yorku.ca/Freud/Origin/origin1.htm'), ('Lecture II', '第 2 講', 'url:https://psychclassics.yorku.ca/Freud/Origin/origin2.htm'), ('Lecture III', '第 3 講', 'url:https://psychclassics.yorku.ca/Freud/Origin/origin3.htm'), ('Lecture IV', '第 4 講', 'url:https://psychclassics.yorku.ca/Freud/Origin/origin4.htm'), ('Lecture V', '第 5 講', 'url:https://psychclassics.yorku.ca/Freud/Origin/origin5.htm')],
    'pavlov-reflexes': [('Lecture 1', '第 1 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture1.htm'), ('Lecture 2', '第 2 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture2.htm'), ('Lecture 3', '第 3 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture3.htm'), ('Lecture 4', '第 4 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture4.htm'), ('Lecture 5', '第 5 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture5.htm'), ('Lecture 6', '第 6 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture6.htm'), ('Lecture 7', '第 7 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture7.htm'), ('Lecture 8', '第 8 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture8.htm'), ('Lecture 9', '第 9 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture9.htm'), ('Lecture 10', '第 10 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture10.htm'), ('Lecture 11', '第 11 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture11.htm'), ('Lecture 12', '第 12 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture12.htm'), ('Lecture 13', '第 13 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture13.htm'), ('Lecture 14', '第 14 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture14.htm'), ('Lecture 15', '第 15 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture15.htm'), ('Lecture 16', '第 16 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture16.htm'), ('Lecture 17', '第 17 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture17.htm'), ('Lecture 18', '第 18 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture18.htm'), ('Lecture 19', '第 19 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture19.htm'), ('Lecture 20', '第 20 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture20.htm'), ('Lecture 21', '第 21 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture21.htm'), ('Lecture 22', '第 22 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture22.htm'), ('Lecture 23', '第 23 講', 'url:https://psychclassics.yorku.ca/Pavlov/lecture23.htm')],
    'wundt-outlines': [('Section 1', '第 1 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec1.htm'), ('Section 2', '第 2 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec2.htm'), ('Section 3', '第 3 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec3.htm'), ('Section 4', '第 4 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec4.htm'), ('Section 5', '第 5 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec5.htm'), ('Section 6', '第 6 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec6.htm'), ('Section 7', '第 7 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec7.htm'), ('Section 8', '第 8 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec8.htm'), ('Section 9', '第 9 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec9.htm'), ('Section 10', '第 10 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec10.htm'), ('Section 11', '第 11 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec11.htm'), ('Section 12', '第 12 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec12.htm'), ('Section 13', '第 13 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec13.htm'), ('Section 14', '第 14 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec14.htm'), ('Section 15', '第 15 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec15.htm'), ('Section 16', '第 16 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec16.htm'), ('Section 17', '第 17 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec17.htm'), ('Section 18', '第 18 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec18.htm'), ('Section 19', '第 19 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec19.htm'), ('Section 20', '第 20 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec20.htm'), ('Section 21', '第 21 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec21.htm'), ('Section 22', '第 22 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec22.htm'), ('Section 23', '第 23 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec23.htm'), ('Section 24', '第 24 節', 'url:https://psychclassics.yorku.ca/Wundt/Outlines/sec24.htm')],
    'thorndike-animal': [('Chapter 1', '第 1 章', 'url:https://psychclassics.yorku.ca/Thorndike/Animal/chap1.htm'), ('Chapter 2', '第 2 章', 'url:https://psychclassics.yorku.ca/Thorndike/Animal/chap2.htm'), ('Chapter 3', '第 3 章', 'url:https://psychclassics.yorku.ca/Thorndike/Animal/chap3.htm'), ('Chapter 4', '第 4 章', 'url:https://psychclassics.yorku.ca/Thorndike/Animal/chap4.htm'), ('Chapter 5', '第 5 章', 'url:https://psychclassics.yorku.ca/Thorndike/Animal/chap5.htm'), ('Chapter 6', '第 6 章', 'url:https://psychclassics.yorku.ca/Thorndike/Animal/chap6.htm')],
    'baldwin-history': [('Volume 1, Chapter 1', '第 1 卷第 1 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap1-1.htm'), ('Volume 1, Chapter 2', '第 1 卷第 2 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap1-2.htm'), ('Volume 1, Chapter 3', '第 1 卷第 3 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap1-3.htm'), ('Volume 1, Chapter 4', '第 1 卷第 4 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap1-4.htm'), ('Volume 1, Chapter 5', '第 1 卷第 5 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap1-5.htm'), ('Volume 1, Chapter 6', '第 1 卷第 6 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap1-6.htm'), ('Volume 1, Chapter 7', '第 1 卷第 7 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap1-7.htm'), ('Volume 1, Chapter 8', '第 1 卷第 8 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap1-8.htm'), ('Volume 2, Chapter 1', '第 2 卷第 1 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap2-1.htm'), ('Volume 2, Chapter 2', '第 2 卷第 2 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap2-2.htm'), ('Volume 2, Chapter 3', '第 2 卷第 3 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap2-3.htm'), ('Volume 2, Chapter 4', '第 2 卷第 4 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap2-4.htm'), ('Volume 2, Chapter 5', '第 2 卷第 5 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap2-5.htm'), ('Volume 2, Chapter 6', '第 2 卷第 6 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap2-6.htm'), ('Volume 2, Chapter 7', '第 2 卷第 7 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap2-7.htm'), ('Volume 2, Chapter 8', '第 2 卷第 8 章', 'url:https://psychclassics.yorku.ca/Baldwin/History/chap2-8.htm')],
    'binet-methods': [('New Methods for the Diagnosis of the Intellectual Level of Subnormals', '診斷智力水準的新方法', 'url:https://psychclassics.yorku.ca/Binet/binet1.htm')],
    'terman-tests': [('The Uses of Intelligence Tests', '智力測驗的用途', 'url:https://psychclassics.yorku.ca/Terman/terman1.htm')],
    'hollingworth-variability': [('Variability as Related to Sex Differences in Achievement', '成就的性別差異與變異性', 'url:https://psychclassics.yorku.ca/Hollingworth/sexdiffs.htm')],
    'hollingworth-bear': [('Social Devices for Impelling Women to Bear and Rear Children', '社會如何催促女性生養孩子', 'url:https://psychclassics.yorku.ca/Hollingworth/children.htm')],
    'kebra-nagast': [('Chapter 1', '第 1 章', 'url:https://archive.sacred-texts.com/chr/kn/kn001.htm'), ('Chapter 2', '第 2 章', 'url:https://archive.sacred-texts.com/chr/kn/kn002.htm'), ('Chapter 3', '第 3 章', 'url:https://archive.sacred-texts.com/chr/kn/kn003.htm'), ('Chapter 4', '第 4 章', 'url:https://archive.sacred-texts.com/chr/kn/kn004.htm'), ('Chapter 5', '第 5 章', 'url:https://archive.sacred-texts.com/chr/kn/kn005.htm'), ('Chapter 6', '第 6 章', 'url:https://archive.sacred-texts.com/chr/kn/kn006.htm'), ('Chapter 7', '第 7 章', 'url:https://archive.sacred-texts.com/chr/kn/kn007.htm'), ('Chapter 8', '第 8 章', 'url:https://archive.sacred-texts.com/chr/kn/kn008.htm'), ('Chapter 9', '第 9 章', 'url:https://archive.sacred-texts.com/chr/kn/kn009.htm'), ('Chapter 10', '第 10 章', 'url:https://archive.sacred-texts.com/chr/kn/kn010.htm'), ('Chapter 11', '第 11 章', 'url:https://archive.sacred-texts.com/chr/kn/kn011.htm'), ('Chapter 12', '第 12 章', 'url:https://archive.sacred-texts.com/chr/kn/kn012.htm'), ('Chapter 13', '第 13 章', 'url:https://archive.sacred-texts.com/chr/kn/kn013.htm'), ('Chapter 14', '第 14 章', 'url:https://archive.sacred-texts.com/chr/kn/kn014.htm'), ('Chapter 15', '第 15 章', 'url:https://archive.sacred-texts.com/chr/kn/kn015.htm'), ('Chapter 16', '第 16 章', 'url:https://archive.sacred-texts.com/chr/kn/kn016.htm'), ('Chapter 17', '第 17 章', 'url:https://archive.sacred-texts.com/chr/kn/kn017.htm'), ('Chapter 18', '第 18 章', 'url:https://archive.sacred-texts.com/chr/kn/kn018.htm'), ('Chapter 19', '第 19 章', 'url:https://archive.sacred-texts.com/chr/kn/kn019.htm'), ('Chapter 20', '第 20 章', 'url:https://archive.sacred-texts.com/chr/kn/kn020.htm'), ('Chapter 21', '第 21 章', 'url:https://archive.sacred-texts.com/chr/kn/kn021.htm'), ('Chapter 22', '第 22 章', 'url:https://archive.sacred-texts.com/chr/kn/kn022.htm'), ('Chapter 23', '第 23 章', 'url:https://archive.sacred-texts.com/chr/kn/kn023.htm'), ('Chapter 24', '第 24 章', 'url:https://archive.sacred-texts.com/chr/kn/kn024.htm'), ('Chapter 25', '第 25 章', 'url:https://archive.sacred-texts.com/chr/kn/kn025.htm'), ('Chapter 26', '第 26 章', 'url:https://archive.sacred-texts.com/chr/kn/kn026.htm'), ('Chapter 27', '第 27 章', 'url:https://archive.sacred-texts.com/chr/kn/kn027.htm'), ('Chapter 28', '第 28 章', 'url:https://archive.sacred-texts.com/chr/kn/kn028.htm'), ('Chapter 29', '第 29 章', 'url:https://archive.sacred-texts.com/chr/kn/kn029.htm'), ('Chapter 30', '第 30 章', 'url:https://archive.sacred-texts.com/chr/kn/kn030.htm'), ('Chapter 31', '第 31 章', 'url:https://archive.sacred-texts.com/chr/kn/kn031.htm'), ('Chapter 32', '第 32 章', 'url:https://archive.sacred-texts.com/chr/kn/kn032.htm'), ('Chapter 33', '第 33 章', 'url:https://archive.sacred-texts.com/chr/kn/kn033.htm'), ('Chapter 34', '第 34 章', 'url:https://archive.sacred-texts.com/chr/kn/kn034.htm'), ('Chapter 35', '第 35 章', 'url:https://archive.sacred-texts.com/chr/kn/kn035.htm'), ('Chapter 36', '第 36 章', 'url:https://archive.sacred-texts.com/chr/kn/kn036.htm'), ('Chapter 37', '第 37 章', 'url:https://archive.sacred-texts.com/chr/kn/kn037.htm'), ('Chapter 38', '第 38 章', 'url:https://archive.sacred-texts.com/chr/kn/kn038.htm'), ('Chapter 39', '第 39 章', 'url:https://archive.sacred-texts.com/chr/kn/kn039.htm'), ('Chapter 40', '第 40 章', 'url:https://archive.sacred-texts.com/chr/kn/kn040.htm'), ('Chapter 41', '第 41 章', 'url:https://archive.sacred-texts.com/chr/kn/kn041.htm'), ('Chapter 42', '第 42 章', 'url:https://archive.sacred-texts.com/chr/kn/kn042.htm'), ('Chapter 43', '第 43 章', 'url:https://archive.sacred-texts.com/chr/kn/kn043.htm'), ('Chapter 44', '第 44 章', 'url:https://archive.sacred-texts.com/chr/kn/kn044.htm'), ('Chapter 45', '第 45 章', 'url:https://archive.sacred-texts.com/chr/kn/kn045.htm'), ('Chapter 46', '第 46 章', 'url:https://archive.sacred-texts.com/chr/kn/kn046.htm'), ('Chapter 47', '第 47 章', 'url:https://archive.sacred-texts.com/chr/kn/kn047.htm'), ('Chapter 48', '第 48 章', 'url:https://archive.sacred-texts.com/chr/kn/kn048.htm'), ('Chapter 49', '第 49 章', 'url:https://archive.sacred-texts.com/chr/kn/kn049.htm'), ('Chapter 50', '第 50 章', 'url:https://archive.sacred-texts.com/chr/kn/kn050.htm'), ('Chapter 51', '第 51 章', 'url:https://archive.sacred-texts.com/chr/kn/kn051.htm'), ('Chapter 52', '第 52 章', 'url:https://archive.sacred-texts.com/chr/kn/kn052.htm'), ('Chapter 53', '第 53 章', 'url:https://archive.sacred-texts.com/chr/kn/kn053.htm'), ('Chapter 54', '第 54 章', 'url:https://archive.sacred-texts.com/chr/kn/kn054.htm'), ('Chapter 55', '第 55 章', 'url:https://archive.sacred-texts.com/chr/kn/kn055.htm'), ('Chapter 56', '第 56 章', 'url:https://archive.sacred-texts.com/chr/kn/kn056.htm'), ('Chapter 57', '第 57 章', 'url:https://archive.sacred-texts.com/chr/kn/kn057.htm'), ('Chapter 58', '第 58 章', 'url:https://archive.sacred-texts.com/chr/kn/kn058.htm'), ('Chapter 59', '第 59 章', 'url:https://archive.sacred-texts.com/chr/kn/kn059.htm'), ('Chapter 60', '第 60 章', 'url:https://archive.sacred-texts.com/chr/kn/kn060.htm'), ('Chapter 61', '第 61 章', 'url:https://archive.sacred-texts.com/chr/kn/kn061.htm'), ('Chapter 62', '第 62 章', 'url:https://archive.sacred-texts.com/chr/kn/kn062.htm'), ('Chapter 63', '第 63 章', 'url:https://archive.sacred-texts.com/chr/kn/kn063.htm'), ('Chapter 64', '第 64 章', 'url:https://archive.sacred-texts.com/chr/kn/kn064.htm'), ('Chapter 65', '第 65 章', 'url:https://archive.sacred-texts.com/chr/kn/kn065.htm'), ('Chapter 66', '第 66 章', 'url:https://archive.sacred-texts.com/chr/kn/kn066.htm'), ('Chapter 67', '第 67 章', 'url:https://archive.sacred-texts.com/chr/kn/kn067.htm'), ('Chapter 68', '第 68 章', 'url:https://archive.sacred-texts.com/chr/kn/kn068.htm'), ('Chapter 69', '第 69 章', 'url:https://archive.sacred-texts.com/chr/kn/kn069.htm'), ('Chapter 70', '第 70 章', 'url:https://archive.sacred-texts.com/chr/kn/kn070.htm'), ('Chapter 71', '第 71 章', 'url:https://archive.sacred-texts.com/chr/kn/kn071.htm'), ('Chapter 72', '第 72 章', 'url:https://archive.sacred-texts.com/chr/kn/kn072.htm'), ('Chapter 73', '第 73 章', 'url:https://archive.sacred-texts.com/chr/kn/kn073.htm'), ('Chapter 74', '第 74 章', 'url:https://archive.sacred-texts.com/chr/kn/kn074.htm'), ('Chapter 75', '第 75 章', 'url:https://archive.sacred-texts.com/chr/kn/kn075.htm'), ('Chapter 76', '第 76 章', 'url:https://archive.sacred-texts.com/chr/kn/kn076.htm'), ('Chapter 77', '第 77 章', 'url:https://archive.sacred-texts.com/chr/kn/kn077.htm'), ('Chapter 78', '第 78 章', 'url:https://archive.sacred-texts.com/chr/kn/kn078.htm'), ('Chapter 79', '第 79 章', 'url:https://archive.sacred-texts.com/chr/kn/kn079.htm'), ('Chapter 80', '第 80 章', 'url:https://archive.sacred-texts.com/chr/kn/kn080.htm'), ('Chapter 81', '第 81 章', 'url:https://archive.sacred-texts.com/chr/kn/kn081.htm'), ('Chapter 82', '第 82 章', 'url:https://archive.sacred-texts.com/chr/kn/kn082.htm'), ('Chapter 83', '第 83 章', 'url:https://archive.sacred-texts.com/chr/kn/kn083.htm'), ('Chapter 84', '第 84 章', 'url:https://archive.sacred-texts.com/chr/kn/kn084.htm'), ('Chapter 85', '第 85 章', 'url:https://archive.sacred-texts.com/chr/kn/kn085.htm'), ('Chapter 86', '第 86 章', 'url:https://archive.sacred-texts.com/chr/kn/kn086.htm'), ('Chapter 87', '第 87 章', 'url:https://archive.sacred-texts.com/chr/kn/kn087.htm'), ('Chapter 88', '第 88 章', 'url:https://archive.sacred-texts.com/chr/kn/kn088.htm'), ('Chapter 89', '第 89 章', 'url:https://archive.sacred-texts.com/chr/kn/kn089.htm'), ('Chapter 90', '第 90 章', 'url:https://archive.sacred-texts.com/chr/kn/kn090.htm'), ('Chapter 91', '第 91 章', 'url:https://archive.sacred-texts.com/chr/kn/kn091.htm'), ('Chapter 92', '第 92 章', 'url:https://archive.sacred-texts.com/chr/kn/kn092.htm'), ('Chapter 93', '第 93 章', 'url:https://archive.sacred-texts.com/chr/kn/kn093.htm'), ('Chapter 94', '第 94 章', 'url:https://archive.sacred-texts.com/chr/kn/kn094.htm'), ('Chapter 95', '第 95 章', 'url:https://archive.sacred-texts.com/chr/kn/kn095.htm'), ('Chapter 96', '第 96 章', 'url:https://archive.sacred-texts.com/chr/kn/kn096.htm'), ('Chapter 97', '第 97 章', 'url:https://archive.sacred-texts.com/chr/kn/kn097.htm'), ('Chapter 98', '第 98 章', 'url:https://archive.sacred-texts.com/chr/kn/kn098.htm'), ('Chapter 99', '第 99 章', 'url:https://archive.sacred-texts.com/chr/kn/kn099.htm'), ('Chapter 100', '第 100 章', 'url:https://archive.sacred-texts.com/chr/kn/kn100.htm'), ('Chapter 101', '第 101 章', 'url:https://archive.sacred-texts.com/chr/kn/kn101.htm'), ('Chapter 102', '第 102 章', 'url:https://archive.sacred-texts.com/chr/kn/kn102.htm'), ('Chapter 103', '第 103 章', 'url:https://archive.sacred-texts.com/chr/kn/kn103.htm'), ('Chapter 104', '第 104 章', 'url:https://archive.sacred-texts.com/chr/kn/kn104.htm'), ('Chapter 105', '第 105 章', 'url:https://archive.sacred-texts.com/chr/kn/kn105.htm'), ('Chapter 106', '第 106 章', 'url:https://archive.sacred-texts.com/chr/kn/kn106.htm'), ('Chapter 107', '第 107 章', 'url:https://archive.sacred-texts.com/chr/kn/kn107.htm'), ('Chapter 108', '第 108 章', 'url:https://archive.sacred-texts.com/chr/kn/kn108.htm'), ('Chapter 109', '第 109 章', 'url:https://archive.sacred-texts.com/chr/kn/kn109.htm'), ('Chapter 110', '第 110 章', 'url:https://archive.sacred-texts.com/chr/kn/kn110.htm'), ('Chapter 111', '第 111 章', 'url:https://archive.sacred-texts.com/chr/kn/kn111.htm'), ('Chapter 112', '第 112 章', 'url:https://archive.sacred-texts.com/chr/kn/kn112.htm'), ('Chapter 113', '第 113 章', 'url:https://archive.sacred-texts.com/chr/kn/kn113.htm'), ('Chapter 114', '第 114 章', 'url:https://archive.sacred-texts.com/chr/kn/kn114.htm'), ('Chapter 115', '第 115 章', 'url:https://archive.sacred-texts.com/chr/kn/kn115.htm'), ('Chapter 116', '第 116 章', 'url:https://archive.sacred-texts.com/chr/kn/kn116.htm'), ('Chapter 117', '第 117 章', 'url:https://archive.sacred-texts.com/chr/kn/kn117.htm')],
    'xiaojing-legge': [('Chapter I', '第 1 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03181.htm'), ('Chapter II', '第 2 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03182.htm'), ('Chapter III', '第 3 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03183.htm'), ('Chapter IV', '第 4 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03184.htm'), ('Chapter V', '第 5 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03185.htm'), ('Chapter VI', '第 6 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03186.htm'), ('Chapter VII', '第 7 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03187.htm'), ('Chapter VIII', '第 8 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03188.htm'), ('Chapter IX', '第 9 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03189.htm'), ('Chapter X', '第 10 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03190.htm'), ('Chapter XI', '第 11 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03191.htm'), ('Chapter XII', '第 12 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03192.htm'), ('Chapter XIII', '第 13 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03193.htm'), ('Chapter XIV', '第 14 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03194.htm'), ('Chapter XV', '第 15 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03195.htm'), ('Chapter XVI', '第 16 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03196.htm'), ('Chapter XVII', '第 17 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03197.htm'), ('Chapter XVIII', '第 18 章', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03198.htm')],
    'lawrence-practice': [('Conversation 1', '第 1 次談話', 'url:https://ccel.org/ccel/lawrence/practice.iii.i.html'), ('Conversation 2', '第 2 次談話', 'url:https://ccel.org/ccel/lawrence/practice.iii.ii.html'), ('Conversation 3', '第 3 次談話', 'url:https://ccel.org/ccel/lawrence/practice.iii.iii.html'), ('Conversation 4', '第 4 次談話', 'url:https://ccel.org/ccel/lawrence/practice.iii.iv.html'), ('Letter 1', '第 1 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.i.html'), ('Letter 2', '第 2 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.ii.html'), ('Letter 3', '第 3 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.iii.html'), ('Letter 4', '第 4 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.iv.html'), ('Letter 5', '第 5 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.v.html'), ('Letter 6', '第 6 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.vi.html'), ('Letter 7', '第 7 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.vii.html'), ('Letter 8', '第 8 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.viii.html'), ('Letter 9', '第 9 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.ix.html'), ('Letter 10', '第 10 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.x.html'), ('Letter 11', '第 11 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.xi.html'), ('Letter 12', '第 12 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.xii.html'), ('Letter 13', '第 13 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.xiii.html'), ('Letter 14', '第 14 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.xiv.html'), ('Letter 15', '第 15 封信', 'url:https://ccel.org/ccel/lawrence/practice.iv.xv.html')],
    'hollingworth-periodicity': [('Introduction', '導論', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/intro.htm'), ('Chapter 1', '第 1 章', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/chap1.htm'), ('Chapter 2', '第 2 章', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/chap2.htm'), ('Chapter 3', '第 3 章', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/chap3.htm'), ('Chapter 4', '第 4 章', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/chap4.htm'), ('Chapter 5', '第 5 章', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/chap5.htm'), ('Chapter 6', '第 6 章', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/chap6.htm'), ('Chapter 7', '第 7 章', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/chap7.htm'), ('Chapter 8', '第 8 章', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/chap8.htm'), ('Chapter 9', '第 9 章', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/chap9.htm'), ('Chapter 10', '第 10 章', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/chap10.htm'), ('Chapter 11', '第 11 章', 'url:https://psychclassics.yorku.ca/Hollingworth/Periodicity/chap11.htm')],
    'thorndike-transfer': [('Part I', '第 1 部分', 'url:https://psychclassics.yorku.ca/Thorndike/Transfer/transfer1.htm'), ('Part II', '第 2 部分', 'url:https://psychclassics.yorku.ca/Thorndike/Transfer/transfer2.htm'), ('Part III', '第 3 部分', 'url:https://psychclassics.yorku.ca/Thorndike/Transfer/transfer3.htm')],
    'yerkes-dodson': [('The Relation of Strength of Stimulus to Rapidity of Habit-Formation', '刺激強度與學習速度', 'url:https://psychclassics.yorku.ca/Yerkes/Law/index.htm')],
    'yerkes-pavlov': [('The Method of Pawlow in Animal Psychology', '巴夫洛夫的動物心理學方法', 'url:https://psychclassics.yorku.ca/Yerkes/pavlov.htm')],
    'baldwin-reaction': [('Types of Reaction', '反應的類型', 'url:https://psychclassics.yorku.ca/Baldwin/reaction.htm'), ("The 'Type-Theory' of Reaction", '反應的「類型理論」', 'url:https://psychclassics.yorku.ca/Baldwin/type.htm')],
    'baldwin-tests': [('Physical and Mental Tests', '身體與心理測驗', 'url:https://psychclassics.yorku.ca/Baldwin/physical.htm')],
    'baldwin-lab': [('The Psychological Laboratory in the University of Toronto', '多倫多大學的心理學實驗室', 'url:https://psychclassics.yorku.ca/Baldwin/lab.htm')],
    'freud-history': [('The History of the Psychoanalytic Movement', '精神分析運動史', 'url:https://psychclassics.yorku.ca/Freud/History/index.htm')],
    'polynesian-myth': [('Chapter 1', '第 1 章', 'url:https://archive.sacred-texts.com/pac/grey/grey03.htm'), ('Chapter 2', '第 2 章', 'url:https://archive.sacred-texts.com/pac/grey/grey04.htm'), ('Chapter 3', '第 3 章', 'url:https://archive.sacred-texts.com/pac/grey/grey05.htm'), ('Chapter 4', '第 4 章', 'url:https://archive.sacred-texts.com/pac/grey/grey06.htm'), ('Chapter 5', '第 5 章', 'url:https://archive.sacred-texts.com/pac/grey/grey07.htm'), ('Chapter 6', '第 6 章', 'url:https://archive.sacred-texts.com/pac/grey/grey08.htm'), ('Chapter 7', '第 7 章', 'url:https://archive.sacred-texts.com/pac/grey/grey09.htm'), ('Chapter 8', '第 8 章', 'url:https://archive.sacred-texts.com/pac/grey/grey10.htm'), ('Chapter 9', '第 9 章', 'url:https://archive.sacred-texts.com/pac/grey/grey11.htm'), ('Chapter 10', '第 10 章', 'url:https://archive.sacred-texts.com/pac/grey/grey12.htm'), ('Chapter 11', '第 11 章', 'url:https://archive.sacred-texts.com/pac/grey/grey13.htm'), ('Chapter 12', '第 12 章', 'url:https://archive.sacred-texts.com/pac/grey/grey14.htm'), ('Chapter 13', '第 13 章', 'url:https://archive.sacred-texts.com/pac/grey/grey15.htm'), ('Chapter 14', '第 14 章', 'url:https://archive.sacred-texts.com/pac/grey/grey16.htm'), ('Chapter 15', '第 15 章', 'url:https://archive.sacred-texts.com/pac/grey/grey17.htm'), ('Chapter 16', '第 16 章', 'url:https://archive.sacred-texts.com/pac/grey/grey18.htm'), ('Chapter 17', '第 17 章', 'url:https://archive.sacred-texts.com/pac/grey/grey19.htm'), ('Chapter 18', '第 18 章', 'url:https://archive.sacred-texts.com/pac/grey/grey20.htm'), ('Chapter 19', '第 19 章', 'url:https://archive.sacred-texts.com/pac/grey/grey21.htm'), ('Chapter 20', '第 20 章', 'url:https://archive.sacred-texts.com/pac/grey/grey22.htm'), ('Chapter 21', '第 21 章', 'url:https://archive.sacred-texts.com/pac/grey/grey23.htm'), ('Chapter 22', '第 22 章', 'url:https://archive.sacred-texts.com/pac/grey/grey24.htm'), ('Chapter 23', '第 23 章', 'url:https://archive.sacred-texts.com/pac/grey/grey25.htm'), ('Chapter 24', '第 24 章', 'url:https://archive.sacred-texts.com/pac/grey/grey26.htm')],
    'witmer-clinical': [('Clinical Psychology', '臨床心理學', 'url:https://psychclassics.yorku.ca/Witmer/clinical.htm')],
    'munsterberg-witness': [('Introduction', '導論', 'url:https://psychclassics.yorku.ca/Munster/Witness/introduction.htm'), ('Illusions', '錯覺', 'url:https://psychclassics.yorku.ca/Munster/Witness/illusions.htm'), ('The Memory of the Witness', '證人的記憶', 'url:https://psychclassics.yorku.ca/Munster/Witness/memory.htm'), ('The Detection of Crime', '偵查犯罪', 'url:https://psychclassics.yorku.ca/Munster/Witness/detection.htm'), ('The Traces of Emotion', '情緒的痕跡', 'url:https://psychclassics.yorku.ca/Munster/Witness/emotions.htm'), ('Untrue Confessions', '不實的自白', 'url:https://psychclassics.yorku.ca/Munster/Witness/confessions.htm'), ('Suggestion in Court', '法庭上的暗示', 'url:https://psychclassics.yorku.ca/Munster/Witness/suggestions.htm'), ('Hypnotism and Crime', '催眠與犯罪', 'url:https://psychclassics.yorku.ca/Munster/Witness/hypnotism.htm'), ('The Prevention of Crime', '預防犯罪', 'url:https://psychclassics.yorku.ca/Munster/Witness/prevention.htm')],
    'munsterberg-industrial': [('Chapter 1', '第 1 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap1.htm'), ('Chapter 2', '第 2 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap2.htm'), ('Chapter 3', '第 3 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap3.htm'), ('Chapter 4', '第 4 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap4.htm'), ('Chapter 5', '第 5 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap5.htm'), ('Chapter 6', '第 6 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap6.htm'), ('Chapter 7', '第 7 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap7.htm'), ('Chapter 8', '第 8 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap8.htm'), ('Chapter 9', '第 9 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap9.htm'), ('Chapter 10', '第 10 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap10.htm'), ('Chapter 11', '第 11 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap11.htm'), ('Chapter 12', '第 12 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap12.htm'), ('Chapter 13', '第 13 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap13.htm'), ('Chapter 14', '第 14 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap14.htm'), ('Chapter 15', '第 15 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap15.htm'), ('Chapter 16', '第 16 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap16.htm'), ('Chapter 17', '第 17 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap17.htm'), ('Chapter 18', '第 18 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap18.htm'), ('Chapter 19', '第 19 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap19.htm'), ('Chapter 20', '第 20 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap20.htm'), ('Chapter 21', '第 21 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap21.htm'), ('Chapter 22', '第 22 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap22.htm'), ('Chapter 23', '第 23 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap23.htm'), ('Chapter 24', '第 24 章', 'url:https://psychclassics.yorku.ca/Munster/Industrial/chap24.htm')],
    'spearman-g': [('Chapters I–IV', '第一至四章', 'url:https://psychclassics.yorku.ca/Spearman/chap1-4.htm'), ('Chapter V', '第五章', 'url:https://psychclassics.yorku.ca/Spearman/chap5.htm')],
    'cattell-time': [('Parts 1 and 2', '第一、二部分', 'url:https://psychclassics.yorku.ca/Cattell/Time/part1-2.htm'), ('Part 3', '第三部分', 'url:https://psychclassics.yorku.ca/Cattell/Time/part3.htm'), ('Part 4', '第四部分', 'url:https://psychclassics.yorku.ca/Cattell/Time/part4.htm')],
    'galton-heredity': [('Hereditary Talent and Character', '遺傳的才能與性格', 'url:https://psychclassics.yorku.ca/Galton/talent.htm'), ('The History of Twins', '雙胞胎的故事', 'url:https://psychclassics.yorku.ca/Galton/twins.htm')],
    'jastrow-community': [('Community of Ideas of Men and Women', '男女想法的共通性', 'url:https://psychclassics.yorku.ca/Jastrow/community.htm')],
    'psych-autobiographies': [('Robert S. Woodworth', '伍德沃斯', 'url:https://psychclassics.yorku.ca/Woodworth/murchison.htm'), ('Margaret Floy Washburn', '沃什伯恩', 'url:https://psychclassics.yorku.ca/Washburn/murchison.htm'), ('C. Lloyd Morgan', '摩根', 'url:https://psychclassics.yorku.ca/Morgan/murchison.htm')],
    'ladd-franklin-women': [('Endowed Professorships for Women', '為女性設立講座', 'url:https://psychclassics.yorku.ca/Ladd-Franklin/professorships.htm'), ('Report on the Endowment of Fellowships', '女性獎學金報告', 'url:https://psychclassics.yorku.ca/Ladd-Franklin/fellowships.htm')],
    'legends-maui': [('Chapter I', '第 1 章', 'url:https://archive.sacred-texts.com/pac/maui/maui04.htm'), ('Chapter II', '第 2 章', 'url:https://archive.sacred-texts.com/pac/maui/maui05.htm'), ('Chapter III', '第 3 章', 'url:https://archive.sacred-texts.com/pac/maui/maui06.htm'), ('Chapter IV', '第 4 章', 'url:https://archive.sacred-texts.com/pac/maui/maui07.htm'), ('Chapter V', '第 5 章', 'url:https://archive.sacred-texts.com/pac/maui/maui08.htm'), ('Chapter VI', '第 6 章', 'url:https://archive.sacred-texts.com/pac/maui/maui09.htm'), ('Chapter VII', '第 7 章', 'url:https://archive.sacred-texts.com/pac/maui/maui10.htm'), ('Chapter VIII', '第 8 章', 'url:https://archive.sacred-texts.com/pac/maui/maui11.htm'), ('Chapter IX', '第 9 章', 'url:https://archive.sacred-texts.com/pac/maui/maui12.htm'), ('Chapter X', '第 10 章', 'url:https://archive.sacred-texts.com/pac/maui/maui13.htm'), ('Chapter XI', '第 11 章', 'url:https://archive.sacred-texts.com/pac/maui/maui14.htm'), ('Chapter XII', '第 12 章', 'url:https://archive.sacred-texts.com/pac/maui/maui15.htm'), ('Chapter XIII', '第 13 章', 'url:https://archive.sacred-texts.com/pac/maui/maui16.htm'), ('Chapter XIV', '第 14 章', 'url:https://archive.sacred-texts.com/pac/maui/maui17.htm'), ('Chapter XV', '第 15 章', 'url:https://archive.sacred-texts.com/pac/maui/maui18.htm')],
    'hawaiian-folk': [('Story 1', '第 1 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft04.htm'), ('Story 2', '第 2 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft05.htm'), ('Story 3', '第 3 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft06.htm'), ('Story 4', '第 4 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft07.htm'), ('Story 5', '第 5 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft08.htm'), ('Story 6', '第 6 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft09.htm'), ('Story 7', '第 7 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft10.htm'), ('Story 8', '第 8 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft11.htm'), ('Story 9', '第 9 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft12.htm'), ('Story 10', '第 10 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft13.htm'), ('Story 11', '第 11 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft14.htm'), ('Story 12', '第 12 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft15.htm'), ('Story 13', '第 13 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft16.htm'), ('Story 14', '第 14 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft17.htm'), ('Story 15', '第 15 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft18.htm'), ('Story 16', '第 16 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft19.htm'), ('Story 17', '第 17 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft20.htm'), ('Story 18', '第 18 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft21.htm'), ('Story 19', '第 19 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft22.htm'), ('Story 20', '第 20 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft23.htm'), ('Story 21', '第 21 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft24.htm'), ('Story 22', '第 22 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft25.htm'), ('Story 23', '第 23 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft26.htm'), ('Story 24', '第 24 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft27.htm'), ('Story 25', '第 25 篇', 'url:https://archive.sacred-texts.com/pac/hft/hft28.htm')],
    'volcano-legends': [('Legend I', '傳說第 1 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov06.htm'), ('Legend II', '傳說第 2 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov07.htm'), ('Legend III', '傳說第 3 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov08.htm'), ('Legend IV', '傳說第 4 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov09.htm'), ('Legend V', '傳說第 5 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov10.htm'), ('Legend VI', '傳說第 6 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov11.htm'), ('Legend VII', '傳說第 7 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov12.htm'), ('Legend VIII', '傳說第 8 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov13.htm'), ('Legend IX', '傳說第 9 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov14.htm'), ('Legend X', '傳說第 10 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov15.htm'), ('Legend XI', '傳說第 11 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov16.htm'), ('Legend XII', '傳說第 12 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov17.htm'), ('Legend XIII', '傳說第 13 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov18.htm'), ('Legend XIV', '傳說第 14 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov19.htm'), ('Legend XV', '傳說第 15 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov20.htm'), ('Legend XVI', '傳說第 16 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov21.htm'), ('Legend XVII', '傳說第 17 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov22.htm'), ('Legend XVIII', '傳說第 18 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov23.htm'), ('Legend XIX', '傳說第 19 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov24.htm'), ('Legend XX', '傳說第 20 篇', 'url:https://archive.sacred-texts.com/pac/hlov/hlov25.htm'), ('Geological Facts I', '地質篇第 1 章', 'url:https://archive.sacred-texts.com/pac/hlov/hlov27.htm'), ('Geological Facts II', '地質篇第 2 章', 'url:https://archive.sacred-texts.com/pac/hlov/hlov28.htm'), ('Geological Facts III', '地質篇第 3 章', 'url:https://archive.sacred-texts.com/pac/hlov/hlov29.htm'), ('Geological Facts IV', '地質篇第 4 章', 'url:https://archive.sacred-texts.com/pac/hlov/hlov30.htm'), ('Geological Facts V', '地質篇第 5 章', 'url:https://archive.sacred-texts.com/pac/hlov/hlov31.htm')],
    'munsterberg-essays': [("The New Psychology and Harvard's Equipment for Teaching It", '新心理學與哈佛的教學設備', 'url:https://psychclassics.yorku.ca/Munster/newpsych.htm'), ('Psychology and History', '心理學與歷史', 'url:https://psychclassics.yorku.ca/Munster/history.htm')],
    'cattell-mental': [('Mental Tests and Measurements', '心理測驗與測量', 'url:https://psychclassics.yorku.ca/Cattell/mental.htm')],
    'cattell-labs': [('The Psychological Laboratory at Leipsic', '萊比錫的心理學實驗室', 'url:https://psychclassics.yorku.ca/Cattell/leipsic.htm'), ('The Psychological Laboratory', '心理學實驗室', 'url:https://psychclassics.yorku.ca/Cattell/lab.htm'), ('Early Psychological Laboratories', '早期的心理學實驗室', 'url:https://psychclassics.yorku.ca/Cattell/earlylabs.htm')],
    'peirce-small': [('On Small Differences of Sensation', '感覺的細微差別', 'url:https://psychclassics.yorku.ca/Peirce/small-diffs.htm')],
    'morgan-modification': [('On Modification and Variation', '論變異與改變', 'url:https://psychclassics.yorku.ca/Morgan/modification.htm')],
    'jastrow-mental': [('A Study in Mental Statistics', '心理統計研究', 'url:https://psychclassics.yorku.ca/Jastrow/Mental/index.htm')],
    'washburn-introspection': [('Introspection as an Objective Method', '內省是客觀的方法', 'url:https://psychclassics.yorku.ca/Washburn/index.htm')],
    'monadology': [('The Monadology', '單子論', 'ws:Monadology (Leibniz, tr. Latta)')],
    'einhard': [('Part 1', '第 1 部分', 'url:https://sourcebooks.web.fordham.edu/basis/einhard.asp|The Merovingian Family|H added to the glory of'), ('Part 2', '第 2 部分', 'url:https://sourcebooks.web.fordham.edu/basis/einhard.asp|17. Public Works|The Internet Medieval Sourcebook is part')],
    'jung-association': [('Lecture 1', '第 1 講', 'url:https://psychclassics.yorku.ca/Jung/Association/lecture1.htm'), ('Lecture 2', '第 2 講', 'url:https://psychclassics.yorku.ca/Jung/Association/lecture2.htm'), ('Lecture 3', '第 3 講', 'url:https://psychclassics.yorku.ca/Jung/Association/lecture3.htm')],
    'sanford-course': [('Part 1', '第 1 部分', 'url:https://psychclassics.yorku.ca/Sanford/course1.htm'), ('Part 2', '第 2 部分', 'url:https://psychclassics.yorku.ca/Sanford/course2.htm'), ('Part 3', '第 3 部分', 'url:https://psychclassics.yorku.ca/Sanford/course3.htm'), ('Part 4', '第 4 部分', 'url:https://psychclassics.yorku.ca/Sanford/course4.htm')],
    'calkins-association': [('Preface', '序', 'url:https://psychclassics.yorku.ca/Calkins/Assoc/preface.htm'), ('Part 1', '第一部', 'url:https://psychclassics.yorku.ca/Calkins/Assoc/part1.htm'), ('Part 2', '第二部', 'url:https://psychclassics.yorku.ca/Calkins/Assoc/part2.htm')],
    'psych-papers-1879': [('Hall: Philosophy in the United States (1879)', '霍爾：美國的哲學', 'url:https://psychclassics.yorku.ca/Hall/philosophy.htm'), ('Calkins: Experimental Psychology at Wellesley College (1892)', '卡爾金斯：衛斯理學院的實驗心理學', 'url:https://psychclassics.yorku.ca/Calkins/lab.htm'), ('Krohn: Facilities in Experimental Psychology (1894)', '克羅恩：各大學的心理學實驗設備', 'url:https://psychclassics.yorku.ca/Krohn/report.htm'), ('Hill & Watanabe: "Sensorial" and "Muscular" Reactions (1894)', '希爾與渡邊：感覺型與肌肉型反應', 'url:https://psychclassics.yorku.ca/Hill/reaction.htm'), ('Dewey: The Ego as Cause (1894)', '杜威：作為原因的自我', 'url:https://psychclassics.yorku.ca/Dewey/ego.htm'), ('Triplett: Dynamogenic Factors in Pacemaking and Competition (1898)', '特里普利特：競賽時的助長作用', 'url:https://psychclassics.yorku.ca/Triplett/'), ('Titchener: A Psychological Laboratory (1898)', '鐵欽納：心理學實驗室', 'url:https://psychclassics.yorku.ca/Titchener/lab.htm'), ('Abbott: Experimental Psychology and the Laboratory in Toronto (1900)', '艾伯特：多倫多的實驗心理學', 'url:https://psychclassics.yorku.ca/Abbott/'), ('Royce: Recent Logical Inquiries and Their Psychological Bearings (1902)', '羅伊斯：近來的邏輯研究與心理學', 'url:https://psychclassics.yorku.ca/Royce/'), ('Watson: Behavior and the Concept of Mental Disease (1916)', '華生：行為與精神疾病的概念', 'url:https://psychclassics.yorku.ca/Watson/mental.htm'), ('Watson: Studying the Mind of Animals (1907)', '華生：研究動物的心智', 'url:https://psychclassics.yorku.ca/Watson/Animals/'), ('Titchener: Brentano and Wundt (1921)', '鐵欽納：布倫塔諾與馮特', 'url:https://psychclassics.yorku.ca/Titchener/brentano-wundt.htm'), ('Fullerton: Why Do We Remember (1921)', '富勒頓：我們為什麼會記得', 'url:https://psychclassics.yorku.ca/Fullerton/'), ('Griffith: Some Neglected Aspects of a History of Psychology (1921)', '格里菲斯：心理學史被忽略的面向', 'url:https://psychclassics.yorku.ca/Griffith/neglected.htm')],
    'wundt-physio': [('Part 1', '第 1 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/intro.htm|An internet resource developed by Christopher|But there is another and a'), ('Part 2', '第 2 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/intro.htm|The attitude of physiological psychology to|[38] Cf. with this the essay'), ('Part 3', '第 3 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap1.htm|An internet resource developed by Christopher|[14] HIS, Archiv für Anatomie u.'), ('Part 4', '第 4 部分', "url:https://psychclassics.yorku.ca/Wundt/Physio/chap2.htm|An internet resource developed by Christopher|[34] MIESCHER, in HOPPE-SEYLER'S Physiologisch-chemische Untersuchungen,"), ('Part 5', '第 5 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap3.htm|An internet resource developed by Christopher|Where it is not, as in'), ('Part 6', '第 6 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap3.htm|We must not omit to mention|The first thing that we observe,'), ('Part 7', '第 7 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap3.htm|This presupposed, we may proceed to|[44] I take this very useful'), ('Part 8', '第 8 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap4.htm|An internet resource developed by Christopher|The cerebellum undergoes its final stage'), ('Part 9', '第 9 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap4.htm|�5. The Mesencephalon|An increase by convolution of the'), ('Part 10', '第 10 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap4.htm|All these folds, longitudinal and transverse|[2] This Figure [Fig. 65] would,'), ('Part 11', '第 11 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap5.htm|An internet resource developed by Christopher|The conclusions which we have reached'), ('Part 12', '第 12 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap5.htm|We have spoken so far only|In man and the higher vertebrates,'), ('Part 13', '第 13 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap5.htm|This list shows us how extraordinarily|More serious are the differences of'), ('Part 14', '第 14 部分', "url:https://psychclassics.yorku.ca/Wundt/Physio/chap5.htm|MUNK'S statements, and more especially those|We notice, first of all, that"), ('Part 15', '第 15 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap5.htm|These differences in the representation of|We are, then, justified in positing'), ('Part 16', '第 16 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap5.htm|There are many other instances of|[1] It should be said, with'), ('Part 17', '第 17 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap6.htm|An internet resource developed by Christopher|The automatic excitations that proceed from'), ('Part 18', '第 18 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap6.htm|We may suppose that the same|Experiments on completely decerebrised animals, especially'), ('Part 19', '第 19 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap6.htm|(b) -- Functions of the Mesencephalon|The disturbances observed in man as'), ('Part 20', '第 20 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap6.htm|All these observations, which refer to|The fact remains that in one'), ('Part 21', '第 21 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap6.htm|Their acceptance in scientific circles was,|If we take our stand upon'), ('Part 22', '第 22 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap6.htm|Finally, there are two further phenomena,|The effect of practice need not'), ('Part 23', '第 23 部分', 'url:https://psychclassics.yorku.ca/Wundt/Physio/chap6.htm|(d) -- The Principle of Vicarious|[126] For the limitations to be')],
    'chauncey-wright': [('Part 1', '第 1 部分', 'url:https://psychclassics.yorku.ca/Wright/selection.htm|An internet resource developed by Christopher|But as we do not know,'), ('Part 2', '第 2 部分', 'url:https://psychclassics.yorku.ca/Wright/selection.htm|But Mr. Wallace follows, in his|[2] It is remarkable that our'), ('Part 3', '第 3 部分', 'url:https://psychclassics.yorku.ca/Wright/selection.htm|It is a fair objection, however,|The application of the principle to'), ('Part 4', '第 4 部分', 'url:https://psychclassics.yorku.ca/Wright/evolution.htm|An internet resource developed by Christopher|If, as more frequently happens, the'), ('Part 5', '第 5 部分', 'url:https://psychclassics.yorku.ca/Wright/evolution.htm|In pure imaginations, not arising by|The inferior and savage races of'), ('Part 6', '第 6 部分', 'url:https://psychclassics.yorku.ca/Wright/evolution.htm|By still further observation, comparison, and|According to Professor Masson, Sir W.'), ('Part 7', '第 7 部分', "url:https://psychclassics.yorku.ca/Wright/evolution.htm|Another point in Sir W. Hamilton's|The outward physical aids of reflective"), ('Part 8', '第 8 部分', 'url:https://psychclassics.yorku.ca/Wright/evolution.htm|The language of gestures may, however,|[11] See article on Schleicher and')],
    'lafargue-lazy': [('Preface', '序', 'url:https://www.marxists.org/archive/lafargue/1883/lazy/preface.htm'), ('Chapter 1', '第 1 章', 'url:https://www.marxists.org/archive/lafargue/1883/lazy/ch01.htm'), ('Chapter 2', '第 2 章', 'url:https://www.marxists.org/archive/lafargue/1883/lazy/ch02.htm'), ('Chapter 3', '第 3 章', 'url:https://www.marxists.org/archive/lafargue/1883/lazy/ch03.htm'), ('Chapter 4', '第 4 章', 'url:https://www.marxists.org/archive/lafargue/1883/lazy/ch04.htm'), ('Appendix', '附錄', 'url:https://www.marxists.org/archive/lafargue/1883/lazy/appendix.htm')],
    'bebel-woman': [('Introduction', '導論', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/introduction.htm'), ('Chapter 1', '第 1 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch01.htm'), ('Chapter 2', '第 2 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch02.htm'), ('Chapter 3', '第 3 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch03.htm'), ('Chapter 4', '第 4 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch04.htm'), ('Chapter 5', '第 5 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch05.htm'), ('Chapter 6', '第 6 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch06.htm'), ('Chapter 7', '第 7 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch07.htm'), ('Chapter 8', '第 8 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch08.htm'), ('Chapter 9', '第 9 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch09.htm'), ('Chapter 10', '第 10 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch10.htm'), ('Chapter 11', '第 11 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch11.htm'), ('Chapter 12', '第 12 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch12.htm'), ('Chapter 13', '第 13 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch13.htm'), ('Chapter 14', '第 14 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch14.htm'), ('Chapter 15', '第 15 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch15.htm'), ('Chapter 16', '第 16 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch16.htm'), ('Chapter 17', '第 17 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch17.htm'), ('Chapter 18', '第 18 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch18.htm'), ('Chapter 19', '第 19 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch19.htm'), ('Chapter 20', '第 20 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch20.htm'), ('Chapter 21', '第 21 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch21.htm'), ('Chapter 22', '第 22 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch22.htm'), ('Chapter 23', '第 23 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch23.htm'), ('Chapter 24', '第 24 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch24.htm'), ('Chapter 25', '第 25 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch25.htm'), ('Chapter 26', '第 26 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch26.htm'), ('Chapter 27', '第 27 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch27.htm'), ('Chapter 28', '第 28 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch28.htm'), ('Chapter 29', '第 29 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch29.htm'), ('Chapter 30', '第 30 章', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/ch30.htm'), ('Conclusion', '結論', 'url:https://www.marxists.org/archive/bebel/1879/woman-socialism/conclusion.htm')],
    'kautsky-class-struggle': [('Chapter 1', '第 1 章', 'url:https://www.marxists.org/archive/kautsky/1892/erfurt/ch01.htm'), ('Chapter 2', '第 2 章', 'url:https://www.marxists.org/archive/kautsky/1892/erfurt/ch02.htm'), ('Chapter 3', '第 3 章', 'url:https://www.marxists.org/archive/kautsky/1892/erfurt/ch03.htm'), ('Chapter 4', '第 4 章', 'url:https://www.marxists.org/archive/kautsky/1892/erfurt/ch04.htm'), ('Chapter 5', '第 5 章', 'url:https://www.marxists.org/archive/kautsky/1892/erfurt/ch05.htm')],
    'ananga-ranga': [('Part 1', '第 1 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar02.htm'), ('Part 2', '第 2 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar03.htm'), ('Part 3', '第 3 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar04.htm'), ('Part 4', '第 4 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar05.htm'), ('Part 5', '第 5 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar06.htm'), ('Part 6', '第 6 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar07.htm'), ('Part 7', '第 7 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar08.htm'), ('Part 8', '第 8 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar09.htm'), ('Part 9', '第 9 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar10.htm'), ('Part 10', '第 10 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar11.htm'), ('Part 11', '第 11 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar12.htm'), ('Part 12', '第 12 部分', 'url:https://archive.sacred-texts.com/sex/ar/ar13.htm')],
    'perfumed-garden': [("Translator's Note", '譯者說明', 'url:https://archive.sacred-texts.com/sex/garden/note.htm'), ('Introduction', '導論', 'url:https://archive.sacred-texts.com/sex/garden/intro.htm'), ('Chapter 1', '第 1 章', 'url:https://archive.sacred-texts.com/sex/garden/chap01.htm'), ('Chapter 2', '第 2 章', 'url:https://archive.sacred-texts.com/sex/garden/chap02.htm'), ('Chapter 3', '第 3 章', 'url:https://archive.sacred-texts.com/sex/garden/chap03.htm'), ('Chapter 4', '第 4 章', 'url:https://archive.sacred-texts.com/sex/garden/chap04.htm'), ('Chapter 5', '第 5 章', 'url:https://archive.sacred-texts.com/sex/garden/chap05.htm'), ('Chapter 6', '第 6 章', 'url:https://archive.sacred-texts.com/sex/garden/chap06.htm'), ('Chapter 7', '第 7 章', 'url:https://archive.sacred-texts.com/sex/garden/chap07.htm'), ('Chapter 8', '第 8 章', 'url:https://archive.sacred-texts.com/sex/garden/chap08.htm'), ('Chapter 9', '第 9 章', 'url:https://archive.sacred-texts.com/sex/garden/chap09.htm'), ('Chapter 10', '第 10 章', 'url:https://archive.sacred-texts.com/sex/garden/chap10.htm'), ('Chapter 11', '第 11 章', 'url:https://archive.sacred-texts.com/sex/garden/chap11.htm'), ('Chapter 12', '第 12 章', 'url:https://archive.sacred-texts.com/sex/garden/chap12.htm'), ('Chapter 13', '第 13 章', 'url:https://archive.sacred-texts.com/sex/garden/chap13.htm'), ('Chapter 14', '第 14 章', 'url:https://archive.sacred-texts.com/sex/garden/chap14.htm'), ('Chapter 15', '第 15 章', 'url:https://archive.sacred-texts.com/sex/garden/chap15.htm'), ('Chapter 16', '第 16 章', 'url:https://archive.sacred-texts.com/sex/garden/chap16.htm'), ('Chapter 17', '第 17 章', 'url:https://archive.sacred-texts.com/sex/garden/chap17.htm'), ('Chapter 18', '第 18 章', 'url:https://archive.sacred-texts.com/sex/garden/chap18.htm'), ('Chapter 19', '第 19 章', 'url:https://archive.sacred-texts.com/sex/garden/chap19.htm'), ('Chapter 20', '第 20 章', 'url:https://archive.sacred-texts.com/sex/garden/chap20.htm'), ('Appendix', '附錄', 'url:https://archive.sacred-texts.com/sex/garden/appendix.htm')],
    'laws-manu': [('Chapter 1', '第 1 章', 'url:https://archive.sacred-texts.com/hin/manu/manu01.htm'), ('Chapter 2', '第 2 章', 'url:https://archive.sacred-texts.com/hin/manu/manu02.htm'), ('Chapter 3', '第 3 章', 'url:https://archive.sacred-texts.com/hin/manu/manu03.htm'), ('Chapter 4', '第 4 章', 'url:https://archive.sacred-texts.com/hin/manu/manu04.htm'), ('Chapter 5', '第 5 章', 'url:https://archive.sacred-texts.com/hin/manu/manu05.htm'), ('Chapter 6', '第 6 章', 'url:https://archive.sacred-texts.com/hin/manu/manu06.htm'), ('Chapter 7', '第 7 章', 'url:https://archive.sacred-texts.com/hin/manu/manu07.htm'), ('Chapter 8', '第 8 章', 'url:https://archive.sacred-texts.com/hin/manu/manu08.htm'), ('Chapter 9', '第 9 章', 'url:https://archive.sacred-texts.com/hin/manu/manu09.htm'), ('Chapter 10', '第 10 章', 'url:https://archive.sacred-texts.com/hin/manu/manu10.htm'), ('Chapter 11', '第 11 章', 'url:https://archive.sacred-texts.com/hin/manu/manu11.htm'), ('Chapter 12', '第 12 章', 'url:https://archive.sacred-texts.com/hin/manu/manu12.htm')],
    'eskimo-tales': [('Introduction', '導論', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-000.htm'), ('Tale 1', '第 1 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-001.htm'), ('Tale 2', '第 2 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-002.htm'), ('Tale 3', '第 3 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-003.htm'), ('Tale 4', '第 4 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-004.htm'), ('Tale 5', '第 5 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-005.htm'), ('Tale 6', '第 6 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-006.htm'), ('Tale 7', '第 7 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-007.htm'), ('Tale 8', '第 8 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-008.htm'), ('Tale 9', '第 9 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-009.htm'), ('Tale 10', '第 10 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-010.htm'), ('Tale 11', '第 11 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-011.htm'), ('Tale 12', '第 12 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-012.htm'), ('Tale 13', '第 13 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-013.htm'), ('Tale 14', '第 14 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-014.htm'), ('Tale 15', '第 15 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-015.htm'), ('Tale 16', '第 16 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-016.htm'), ('Tale 17', '第 17 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-017.htm'), ('Tale 18', '第 18 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-018.htm'), ('Tale 19', '第 19 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-019.htm'), ('Tale 20', '第 20 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-020.htm'), ('Tale 21', '第 21 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-021.htm'), ('Tale 22', '第 22 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-022.htm'), ('Tale 23', '第 23 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-023.htm'), ('Tale 24', '第 24 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-024.htm'), ('Tale 25', '第 25 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-025.htm'), ('Tale 26', '第 26 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-026.htm'), ('Tale 27', '第 27 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-027.htm'), ('Tale 28', '第 28 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-028.htm'), ('Tale 29', '第 29 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-029.htm'), ('Tale 30', '第 30 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-030.htm'), ('Tale 31', '第 31 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-031.htm'), ('Tale 32', '第 32 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-032.htm'), ('Tale 33', '第 33 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-033.htm'), ('Tale 34', '第 34 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-034.htm'), ('Tale 35', '第 35 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-035.htm'), ('Tale 36', '第 36 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-036.htm'), ('Tale 37', '第 37 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-037.htm'), ('Tale 38', '第 38 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-038.htm'), ('Tale 39', '第 39 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-039.htm'), ('Tale 40', '第 40 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-040.htm'), ('Tale 41', '第 41 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-041.htm'), ('Tale 42', '第 42 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-042.htm'), ('Tale 43', '第 43 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-043.htm'), ('Tale 44', '第 44 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-044.htm'), ('Tale 45', '第 45 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-045.htm'), ('Tale 46', '第 46 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-046.htm'), ('Tale 47', '第 47 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-047.htm'), ('Tale 48', '第 48 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-048.htm'), ('Tale 49', '第 49 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-049.htm'), ('Tale 50', '第 50 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-050.htm'), ('Tale 51', '第 51 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-051.htm'), ('Tale 52', '第 52 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-052.htm'), ('Tale 53', '第 53 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-053.htm'), ('Tale 54', '第 54 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-054.htm'), ('Tale 55', '第 55 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-055.htm'), ('Tale 56', '第 56 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-056.htm'), ('Tale 57', '第 57 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-057.htm'), ('Tale 58', '第 58 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-058.htm'), ('Tale 59', '第 59 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-059.htm'), ('Tale 60', '第 60 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-060.htm'), ('Tale 61', '第 61 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-061.htm'), ('Tale 62', '第 62 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-062.htm'), ('Tale 63', '第 63 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-063.htm'), ('Tale 64', '第 64 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-064.htm'), ('Tale 65', '第 65 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-065.htm'), ('Tale 66', '第 66 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-066.htm'), ('Tale 67', '第 67 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-067.htm'), ('Tale 68', '第 68 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-068.htm'), ('Tale 69', '第 69 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-069.htm'), ('Tale 70', '第 70 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-070.htm'), ('Tale 71', '第 71 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-071.htm'), ('Tale 72', '第 72 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-072.htm'), ('Tale 73', '第 73 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-073.htm'), ('Tale 74', '第 74 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-074.htm'), ('Tale 75', '第 75 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-075.htm'), ('Tale 76', '第 76 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-076.htm'), ('Tale 77', '第 77 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-077.htm'), ('Tale 78', '第 78 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-078.htm'), ('Tale 79', '第 79 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-079.htm'), ('Tale 80', '第 80 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-080.htm'), ('Tale 81', '第 81 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-081.htm'), ('Tale 82', '第 82 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-082.htm'), ('Tale 83', '第 83 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-083.htm'), ('Tale 84', '第 84 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-084.htm'), ('Tale 85', '第 85 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-085.htm'), ('Tale 86', '第 86 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-086.htm'), ('Tale 87', '第 87 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-087.htm'), ('Tale 88', '第 88 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-088.htm'), ('Tale 89', '第 89 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-089.htm'), ('Tale 90', '第 90 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-090.htm'), ('Tale 91', '第 91 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-091.htm'), ('Tale 92', '第 92 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-092.htm'), ('Tale 93', '第 93 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-093.htm'), ('Tale 94', '第 94 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-094.htm'), ('Tale 95', '第 95 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-095.htm'), ('Tale 96', '第 96 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-096.htm'), ('Tale 97', '第 97 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-097.htm'), ('Tale 98', '第 98 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-098.htm'), ('Tale 99', '第 99 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-099.htm'), ('Tale 100', '第 100 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-100.htm'), ('Tale 101', '第 101 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-101.htm'), ('Tale 102', '第 102 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-102.htm'), ('Tale 103', '第 103 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-103.htm'), ('Tale 104', '第 104 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-104.htm'), ('Tale 105', '第 105 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-105.htm'), ('Tale 106', '第 106 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-106.htm'), ('Tale 107', '第 107 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-107.htm'), ('Tale 108', '第 108 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-108.htm'), ('Tale 109', '第 109 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-109.htm'), ('Tale 110', '第 110 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-110.htm'), ('Tale 111', '第 111 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-111.htm'), ('Tale 112', '第 112 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-112.htm'), ('Tale 113', '第 113 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-113.htm'), ('Tale 114', '第 114 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-114.htm'), ('Tale 115', '第 115 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-115.htm'), ('Tale 116', '第 116 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-116.htm'), ('Tale 117', '第 117 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-117.htm'), ('Tale 118', '第 118 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-118.htm'), ('Tale 119', '第 119 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-119.htm'), ('Tale 120', '第 120 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-120.htm'), ('Tale 121', '第 121 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-121.htm'), ('Tale 122', '第 122 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-122.htm'), ('Tale 123', '第 123 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-123.htm'), ('Tale 124', '第 124 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-124.htm'), ('Tale 125', '第 125 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-125.htm'), ('Tale 126', '第 126 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-126.htm'), ('Tale 127', '第 127 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-127.htm'), ('Tale 128', '第 128 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-128.htm'), ('Tale 129', '第 129 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-129.htm'), ('Tale 130', '第 130 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-130.htm'), ('Tale 131', '第 131 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-131.htm'), ('Tale 132', '第 132 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-132.htm'), ('Tale 133', '第 133 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-133.htm'), ('Tale 134', '第 134 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-134.htm'), ('Tale 135', '第 135 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-135.htm'), ('Tale 136', '第 136 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-136.htm'), ('Tale 137', '第 137 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-137.htm'), ('Tale 138', '第 138 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-138.htm'), ('Tale 139', '第 139 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-139.htm'), ('Tale 140', '第 140 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-140.htm'), ('Tale 141', '第 141 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-141.htm'), ('Tale 142', '第 142 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-142.htm'), ('Tale 143', '第 143 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-143.htm'), ('Tale 144', '第 144 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-144.htm'), ('Tale 145', '第 145 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-145.htm'), ('Tale 146', '第 146 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-146.htm'), ('Tale 147', '第 147 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-147.htm'), ('Tale 148', '第 148 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-148.htm'), ('Tale 149', '第 149 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-149.htm'), ('Tale 150', '第 150 則', 'url:https://archive.sacred-texts.com/nam/inu/tte/tte2-150.htm')],
    'kwakiutl-tales': [('Tale 1', '第 1 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt02.htm'), ('Tale 2', '第 2 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt03.htm'), ('Tale 3', '第 3 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt04.htm'), ('Tale 4', '第 4 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt05.htm'), ('Tale 5', '第 5 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt06.htm'), ('Tale 6', '第 6 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt07.htm'), ('Tale 7', '第 7 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt08.htm'), ('Tale 8', '第 8 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt09.htm'), ('Tale 9', '第 9 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt10.htm'), ('Tale 10', '第 10 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt11.htm'), ('Tale 11', '第 11 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt12.htm'), ('Tale 12', '第 12 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt13.htm'), ('Tale 13', '第 13 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt14.htm'), ('Tale 14', '第 14 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt15.htm'), ('Tale 15', '第 15 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt16.htm'), ('Tale 16', '第 16 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt17.htm'), ('Tale 17', '第 17 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt18.htm'), ('Tale 18', '第 18 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt19.htm'), ('Tale 19', '第 19 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt20.htm'), ('Tale 20', '第 20 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt21.htm'), ('Tale 21', '第 21 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt22.htm'), ('Tale 22', '第 22 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt23.htm'), ('Tale 23', '第 23 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt24.htm'), ('Tale 24', '第 24 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt25.htm'), ('Tale 25', '第 25 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt26.htm'), ('Tale 26', '第 26 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt27.htm'), ('Tale 27', '第 27 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt28.htm'), ('Tale 28', '第 28 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt29.htm'), ('Tale 29', '第 29 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt30.htm'), ('Tale 30', '第 30 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt31.htm'), ('Tale 31', '第 31 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt32.htm'), ('Tale 32', '第 32 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt33.htm'), ('Tale 33', '第 33 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt34.htm'), ('Tale 34', '第 34 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt35.htm'), ('Tale 35', '第 35 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt36.htm'), ('Tale 36', '第 36 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt37.htm'), ('Tale 37', '第 37 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt38.htm'), ('Tale 38', '第 38 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt39.htm'), ('Tale 39', '第 39 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt40.htm'), ('Tale 40', '第 40 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt41.htm'), ('Tale 41', '第 41 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt42.htm'), ('Tale 42', '第 42 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt43.htm'), ('Tale 43', '第 43 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt44.htm'), ('Tale 44', '第 44 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt45.htm'), ('Tale 45', '第 45 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt46.htm'), ('Tale 46', '第 46 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt47.htm'), ('Tale 47', '第 47 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt48.htm'), ('Tale 48', '第 48 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt49.htm'), ('Tale 49', '第 49 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt50.htm'), ('Tale 50', '第 50 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt51.htm'), ('Tale 51', '第 51 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt52.htm'), ('Tale 52', '第 52 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt53.htm'), ('Tale 53', '第 53 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt54.htm'), ('Tale 54', '第 54 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt55.htm'), ('Tale 55', '第 55 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt56.htm'), ('Tale 56', '第 56 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt57.htm'), ('Tale 57', '第 57 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt58.htm'), ('Tale 58', '第 58 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt59.htm'), ('Tale 59', '第 59 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt60.htm'), ('Tale 60', '第 60 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt61.htm'), ('Tale 61', '第 61 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt62.htm'), ('Tale 62', '第 62 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt63.htm'), ('Tale 63', '第 63 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt64.htm'), ('Tale 64', '第 64 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt65.htm'), ('Tale 65', '第 65 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt66.htm'), ('Tale 66', '第 66 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt67.htm'), ('Tale 67', '第 67 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt68.htm'), ('Tale 68', '第 68 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt69.htm'), ('Tale 69', '第 69 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt70.htm'), ('Tale 70', '第 70 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt71.htm'), ('Tale 71', '第 71 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt72.htm'), ('Tale 72', '第 72 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt73.htm'), ('Tale 73', '第 73 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt74.htm'), ('Tale 74', '第 74 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt75.htm'), ('Tale 75', '第 75 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt76.htm'), ('Tale 76', '第 76 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt77.htm'), ('Tale 77', '第 77 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt78.htm'), ('Tale 78', '第 78 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt79.htm'), ('Tale 79', '第 79 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt80.htm'), ('Tale 80', '第 80 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt81.htm'), ('Tale 81', '第 81 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt82.htm'), ('Tale 82', '第 82 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt83.htm'), ('Tale 83', '第 83 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt84.htm'), ('Tale 84', '第 84 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt85.htm'), ('Tale 85', '第 85 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt86.htm'), ('Tale 86', '第 86 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt87.htm'), ('Tale 87', '第 87 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt88.htm'), ('Tale 88', '第 88 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt89.htm'), ('Tale 89', '第 89 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt90.htm'), ('Tale 90', '第 90 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt91.htm'), ('Tale 91', '第 91 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt92.htm'), ('Tale 92', '第 92 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt93.htm'), ('Tale 93', '第 93 則', 'url:https://archive.sacred-texts.com/nam/nw/kt/kt94.htm')],
    'jaina-sutras-1': [('Section 1', '第 1 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2202.htm'), ('Section 2', '第 2 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2203.htm'), ('Section 3', '第 3 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2204.htm'), ('Section 4', '第 4 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2205.htm'), ('Section 5', '第 5 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2206.htm'), ('Section 6', '第 6 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2207.htm'), ('Section 7', '第 7 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2208.htm'), ('Section 8', '第 8 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2209.htm'), ('Section 9', '第 9 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2210.htm'), ('Section 10', '第 10 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2211.htm'), ('Section 11', '第 11 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2212.htm'), ('Section 12', '第 12 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2213.htm'), ('Section 13', '第 13 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2214.htm'), ('Section 14', '第 14 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2215.htm'), ('Section 15', '第 15 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2216.htm'), ('Section 16', '第 16 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2217.htm'), ('Section 17', '第 17 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2218.htm'), ('Section 18', '第 18 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2219.htm'), ('Section 19', '第 19 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2220.htm'), ('Section 20', '第 20 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2221.htm'), ('Section 21', '第 21 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2222.htm'), ('Section 22', '第 22 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2223.htm'), ('Section 23', '第 23 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2224.htm'), ('Section 24', '第 24 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2225.htm'), ('Section 25', '第 25 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2226.htm'), ('Section 26', '第 26 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2227.htm'), ('Section 27', '第 27 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2228.htm'), ('Section 28', '第 28 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2229.htm'), ('Section 29', '第 29 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2230.htm'), ('Section 30', '第 30 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2231.htm'), ('Section 31', '第 31 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2232.htm'), ('Section 32', '第 32 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2233.htm'), ('Section 33', '第 33 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2234.htm'), ('Section 34', '第 34 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2235.htm'), ('Section 35', '第 35 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2236.htm'), ('Section 36', '第 36 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2237.htm'), ('Section 37', '第 37 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2238.htm'), ('Section 38', '第 38 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2239.htm'), ('Section 39', '第 39 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2240.htm'), ('Section 40', '第 40 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2241.htm'), ('Section 41', '第 41 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2242.htm'), ('Section 42', '第 42 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2243.htm'), ('Section 43', '第 43 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2244.htm'), ('Section 44', '第 44 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2245.htm'), ('Section 45', '第 45 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2246.htm'), ('Section 46', '第 46 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2247.htm'), ('Section 47', '第 47 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2248.htm'), ('Section 48', '第 48 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2249.htm'), ('Section 49', '第 49 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2250.htm'), ('Section 50', '第 50 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2251.htm'), ('Section 51', '第 51 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2252.htm'), ('Section 52', '第 52 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2253.htm'), ('Section 53', '第 53 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2254.htm'), ('Section 54', '第 54 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2255.htm'), ('Section 55', '第 55 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2256.htm'), ('Section 56', '第 56 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2257.htm'), ('Section 57', '第 57 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2258.htm'), ('Section 58', '第 58 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2259.htm'), ('Section 59', '第 59 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2260.htm'), ('Section 60', '第 60 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2261.htm'), ('Section 61', '第 61 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2262.htm'), ('Section 62', '第 62 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2263.htm'), ('Section 63', '第 63 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2264.htm'), ('Section 64', '第 64 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2265.htm'), ('Section 65', '第 65 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2266.htm'), ('Section 66', '第 66 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2267.htm'), ('Section 67', '第 67 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2268.htm'), ('Section 68', '第 68 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2269.htm'), ('Section 69', '第 69 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2270.htm'), ('Section 70', '第 70 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2271.htm'), ('Section 71', '第 71 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2272.htm'), ('Section 72', '第 72 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2273.htm'), ('Section 73', '第 73 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2274.htm'), ('Section 74', '第 74 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2275.htm'), ('Section 75', '第 75 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2276.htm'), ('Section 76', '第 76 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2277.htm'), ('Section 77', '第 77 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2278.htm'), ('Section 78', '第 78 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2279.htm'), ('Section 79', '第 79 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2280.htm'), ('Section 80', '第 80 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2281.htm'), ('Section 81', '第 81 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2282.htm'), ('Section 82', '第 82 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2283.htm'), ('Section 83', '第 83 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2284.htm'), ('Section 84', '第 84 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2285.htm'), ('Section 85', '第 85 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2286.htm'), ('Section 86', '第 86 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2287.htm'), ('Section 87', '第 87 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2288.htm'), ('Section 88', '第 88 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2289.htm'), ('Section 89', '第 89 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2290.htm'), ('Section 90', '第 90 節', 'url:https://archive.sacred-texts.com/jai/sbe22/sbe2291.htm')],
    'jaina-sutras-2': [('Section 1', '第 1 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4502.htm'), ('Section 2', '第 2 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4503.htm'), ('Section 3', '第 3 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4504.htm'), ('Section 4', '第 4 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4505.htm'), ('Section 5', '第 5 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4506.htm'), ('Section 6', '第 6 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4507.htm'), ('Section 7', '第 7 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4508.htm'), ('Section 8', '第 8 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4509.htm'), ('Section 9', '第 9 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4510.htm'), ('Section 10', '第 10 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4511.htm'), ('Section 11', '第 11 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4512.htm'), ('Section 12', '第 12 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4513.htm'), ('Section 13', '第 13 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4514.htm'), ('Section 14', '第 14 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4515.htm'), ('Section 15', '第 15 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4516.htm'), ('Section 16', '第 16 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4517.htm'), ('Section 17', '第 17 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4518.htm'), ('Section 18', '第 18 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4519.htm'), ('Section 19', '第 19 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4520.htm'), ('Section 20', '第 20 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4521.htm'), ('Section 21', '第 21 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4522.htm'), ('Section 22', '第 22 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4523.htm'), ('Section 23', '第 23 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4524.htm'), ('Section 24', '第 24 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4525.htm'), ('Section 25', '第 25 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4526.htm'), ('Section 26', '第 26 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4527.htm'), ('Section 27', '第 27 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4528.htm'), ('Section 28', '第 28 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4529.htm'), ('Section 29', '第 29 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4530.htm'), ('Section 30', '第 30 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4531.htm'), ('Section 31', '第 31 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4532.htm'), ('Section 32', '第 32 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4533.htm'), ('Section 33', '第 33 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4534.htm'), ('Section 34', '第 34 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4535.htm'), ('Section 35', '第 35 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4536.htm'), ('Section 36', '第 36 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4537.htm'), ('Section 37', '第 37 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4538.htm'), ('Section 38', '第 38 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4539.htm'), ('Section 39', '第 39 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4540.htm'), ('Section 40', '第 40 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4541.htm'), ('Section 41', '第 41 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4542.htm'), ('Section 42', '第 42 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4543.htm'), ('Section 43', '第 43 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4544.htm'), ('Section 44', '第 44 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4545.htm'), ('Section 45', '第 45 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4546.htm'), ('Section 46', '第 46 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4547.htm'), ('Section 47', '第 47 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4548.htm'), ('Section 48', '第 48 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4549.htm'), ('Section 49', '第 49 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4550.htm'), ('Section 50', '第 50 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4551.htm'), ('Section 51', '第 51 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4552.htm'), ('Section 52', '第 52 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4553.htm'), ('Section 53', '第 53 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4554.htm'), ('Section 54', '第 54 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4555.htm'), ('Section 55', '第 55 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4556.htm'), ('Section 56', '第 56 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4557.htm'), ('Section 57', '第 57 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4558.htm'), ('Section 58', '第 58 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4559.htm'), ('Section 59', '第 59 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4560.htm'), ('Section 60', '第 60 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4561.htm'), ('Section 61', '第 61 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4562.htm'), ('Section 62', '第 62 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4563.htm'), ('Section 63', '第 63 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4564.htm'), ('Section 64', '第 64 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4565.htm'), ('Section 65', '第 65 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4566.htm'), ('Section 66', '第 66 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4567.htm'), ('Section 67', '第 67 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4568.htm'), ('Section 68', '第 68 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4569.htm'), ('Section 69', '第 69 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4570.htm'), ('Section 70', '第 70 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4571.htm'), ('Section 71', '第 71 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4572.htm'), ('Section 72', '第 72 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4573.htm'), ('Section 73', '第 73 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4574.htm'), ('Section 74', '第 74 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4575.htm'), ('Section 75', '第 75 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4576.htm'), ('Section 76', '第 76 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4577.htm'), ('Section 77', '第 77 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4578.htm'), ('Section 78', '第 78 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4579.htm'), ('Section 79', '第 79 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4580.htm'), ('Section 80', '第 80 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4581.htm'), ('Section 81', '第 81 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4582.htm'), ('Section 82', '第 82 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4583.htm'), ('Section 83', '第 83 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4584.htm'), ('Section 84', '第 84 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4585.htm'), ('Section 85', '第 85 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4586.htm'), ('Section 86', '第 86 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4587.htm'), ('Section 87', '第 87 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4588.htm'), ('Section 88', '第 88 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4589.htm'), ('Section 89', '第 89 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4590.htm'), ('Section 90', '第 90 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4591.htm'), ('Section 91', '第 91 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4592.htm'), ('Section 92', '第 92 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4593.htm'), ('Section 93', '第 93 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4594.htm'), ('Section 94', '第 94 節', 'url:https://archive.sacred-texts.com/jai/sbe45/sbe4595.htm')],
    'buddhist-suttas': [('Section 1', '第 1 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1102.htm'), ('Section 2', '第 2 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1103.htm'), ('Section 3', '第 3 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1104.htm'), ('Section 4', '第 4 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1105.htm'), ('Section 5', '第 5 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1106.htm'), ('Section 6', '第 6 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1107.htm'), ('Section 7', '第 7 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1108.htm'), ('Section 8', '第 8 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1109.htm'), ('Section 9', '第 9 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1110.htm'), ('Section 10', '第 10 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1111.htm'), ('Section 11', '第 11 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1112.htm'), ('Section 12', '第 12 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1113.htm'), ('Section 13', '第 13 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1114.htm'), ('Section 14', '第 14 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1115.htm'), ('Section 15', '第 15 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1116.htm'), ('Section 16', '第 16 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1117.htm'), ('Section 17', '第 17 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1118.htm'), ('Section 18', '第 18 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1119.htm'), ('Section 19', '第 19 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1120.htm'), ('Section 20', '第 20 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1121.htm'), ('Section 21', '第 21 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1122.htm'), ('Section 22', '第 22 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1123.htm'), ('Section 23', '第 23 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1124.htm'), ('Section 24', '第 24 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1125.htm'), ('Section 25', '第 25 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1126.htm'), ('Section 26', '第 26 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1127.htm'), ('Section 27', '第 27 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1128.htm'), ('Section 28', '第 28 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1129.htm'), ('Section 29', '第 29 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1130.htm'), ('Section 30', '第 30 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1131.htm'), ('Section 31', '第 31 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1132.htm'), ('Section 32', '第 32 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1133.htm'), ('Section 33', '第 33 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1134.htm'), ('Section 34', '第 34 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1135.htm'), ('Section 35', '第 35 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1136.htm'), ('Section 36', '第 36 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1137.htm'), ('Section 37', '第 37 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1138.htm'), ('Section 38', '第 38 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1139.htm'), ('Section 39', '第 39 節', 'url:https://archive.sacred-texts.com/bud/sbe11/sbe1140.htm')],
    'milinda': [('Part I-1', '上冊第 1 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3503.htm'), ('Part I-2', '上冊第 2 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3504.htm'), ('Part I-3', '上冊第 3 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3505.htm'), ('Part I-4', '上冊第 4 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3506.htm'), ('Part I-5', '上冊第 5 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3507.htm'), ('Part I-6', '上冊第 6 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3508.htm'), ('Part I-7', '上冊第 7 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3509.htm'), ('Part I-8', '上冊第 8 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3510.htm'), ('Part I-9', '上冊第 9 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3511.htm'), ('Part I-10', '上冊第 10 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3512.htm'), ('Part I-11', '上冊第 11 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3513.htm'), ('Part I-12', '上冊第 12 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3514.htm'), ('Part I-13', '上冊第 13 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3515.htm'), ('Part I-14', '上冊第 14 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3516.htm'), ('Part I-15', '上冊第 15 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3517.htm'), ('Part I-16', '上冊第 16 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3518.htm'), ('Part I-17', '上冊第 17 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3519.htm'), ('Part I-18', '上冊第 18 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3520.htm'), ('Part I-19', '上冊第 19 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3521.htm'), ('Part I-20', '上冊第 20 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3522.htm'), ('Part I-21', '上冊第 21 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3523.htm'), ('Part I-22', '上冊第 22 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3524.htm'), ('Part I-23', '上冊第 23 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3525.htm'), ('Part I-24', '上冊第 24 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3526.htm'), ('Part I-25', '上冊第 25 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3527.htm'), ('Part I-26', '上冊第 26 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3528.htm'), ('Part I-27', '上冊第 27 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3529.htm'), ('Part I-28', '上冊第 28 節', 'url:https://archive.sacred-texts.com/bud/sbe35/sbe3530.htm'), ('Part II-1', '下冊第 1 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3601.htm'), ('Part II-2', '下冊第 2 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3602.htm'), ('Part II-3', '下冊第 3 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3603.htm'), ('Part II-4', '下冊第 4 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3604.htm'), ('Part II-5', '下冊第 5 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3605.htm'), ('Part II-6', '下冊第 6 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3606.htm'), ('Part II-7', '下冊第 7 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3607.htm'), ('Part II-8', '下冊第 8 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3608.htm'), ('Part II-9', '下冊第 9 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3609.htm'), ('Part II-10', '下冊第 10 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3610.htm'), ('Part II-11', '下冊第 11 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3611.htm'), ('Part II-12', '下冊第 12 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3612.htm'), ('Part II-13', '下冊第 13 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3613.htm'), ('Part II-14', '下冊第 14 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3614.htm'), ('Part II-15', '下冊第 15 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3615.htm'), ('Part II-16', '下冊第 16 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3616.htm'), ('Part II-17', '下冊第 17 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3617.htm'), ('Part II-18', '下冊第 18 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3618.htm'), ('Part II-19', '下冊第 19 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3619.htm'), ('Part II-20', '下冊第 20 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3620.htm'), ('Part II-21', '下冊第 21 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3621.htm'), ('Part II-22', '下冊第 22 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3622.htm'), ('Part II-23', '下冊第 23 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3623.htm'), ('Part II-24', '下冊第 24 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3624.htm'), ('Part II-25', '下冊第 25 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3625.htm'), ('Part II-26', '下冊第 26 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3626.htm'), ('Part II-27', '下冊第 27 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3627.htm'), ('Part II-28', '下冊第 28 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3628.htm'), ('Part II-29', '下冊第 29 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3629.htm'), ('Part II-30', '下冊第 30 節', 'url:https://archive.sacred-texts.com/bud/sbe36/sbe3630.htm')],
    'shu-king': [('Section 1', '第 1 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03004.htm'), ('Section 2', '第 2 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03005.htm'), ('Section 3', '第 3 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03006.htm'), ('Section 4', '第 4 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03007.htm'), ('Section 5', '第 5 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03008.htm'), ('Section 6', '第 6 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03009.htm'), ('Section 7', '第 7 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03010.htm'), ('Section 8', '第 8 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03011.htm'), ('Section 9', '第 9 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03012.htm'), ('Section 10', '第 10 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03013.htm'), ('Section 11', '第 11 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03014.htm'), ('Section 12', '第 12 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03015.htm'), ('Section 13', '第 13 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03016.htm'), ('Section 14', '第 14 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03017.htm'), ('Section 15', '第 15 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03018.htm'), ('Section 16', '第 16 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03019.htm'), ('Section 17', '第 17 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03020.htm'), ('Section 18', '第 18 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03021.htm'), ('Section 19', '第 19 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03022.htm'), ('Section 20', '第 20 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03023.htm'), ('Section 21', '第 21 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03024.htm'), ('Section 22', '第 22 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03025.htm'), ('Section 23', '第 23 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03026.htm'), ('Section 24', '第 24 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03027.htm'), ('Section 25', '第 25 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03028.htm'), ('Section 26', '第 26 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03029.htm'), ('Section 27', '第 27 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03030.htm'), ('Section 28', '第 28 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03031.htm'), ('Section 29', '第 29 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03032.htm'), ('Section 30', '第 30 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03033.htm'), ('Section 31', '第 31 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03034.htm'), ('Section 32', '第 32 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03035.htm'), ('Section 33', '第 33 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03036.htm'), ('Section 34', '第 34 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03037.htm'), ('Section 35', '第 35 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03038.htm'), ('Section 36', '第 36 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03039.htm'), ('Section 37', '第 37 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03040.htm'), ('Section 38', '第 38 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03041.htm'), ('Section 39', '第 39 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03042.htm'), ('Section 40', '第 40 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03043.htm'), ('Section 41', '第 41 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03044.htm'), ('Section 42', '第 42 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03045.htm'), ('Section 43', '第 43 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03046.htm'), ('Section 44', '第 44 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03047.htm'), ('Section 45', '第 45 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03048.htm'), ('Section 46', '第 46 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03049.htm'), ('Section 47', '第 47 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03050.htm'), ('Section 48', '第 48 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03051.htm'), ('Section 49', '第 49 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03052.htm'), ('Section 50', '第 50 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03053.htm'), ('Section 51', '第 51 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03054.htm'), ('Section 52', '第 52 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03055.htm'), ('Section 53', '第 53 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03056.htm'), ('Section 54', '第 54 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03057.htm'), ('Section 55', '第 55 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03058.htm'), ('Section 56', '第 56 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03059.htm'), ('Section 57', '第 57 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03060.htm'), ('Section 58', '第 58 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03061.htm'), ('Section 59', '第 59 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03062.htm'), ('Section 60', '第 60 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03063.htm'), ('Section 61', '第 61 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03064.htm'), ('Section 62', '第 62 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03065.htm'), ('Section 63', '第 63 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03066.htm'), ('Section 64', '第 64 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03067.htm'), ('Section 65', '第 65 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03068.htm'), ('Section 66', '第 66 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03069.htm'), ('Section 67', '第 67 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03070.htm'), ('Section 68', '第 68 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03071.htm'), ('Section 69', '第 69 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03072.htm'), ('Section 70', '第 70 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03073.htm'), ('Section 71', '第 71 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03074.htm'), ('Section 72', '第 72 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03075.htm'), ('Section 73', '第 73 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03076.htm'), ('Section 74', '第 74 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03077.htm'), ('Section 75', '第 75 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03078.htm'), ('Section 76', '第 76 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03079.htm'), ('Section 77', '第 77 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03080.htm'), ('Section 78', '第 78 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03081.htm'), ('Section 79', '第 79 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03082.htm'), ('Section 80', '第 80 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03083.htm'), ('Section 81', '第 81 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03084.htm'), ('Section 82', '第 82 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03085.htm'), ('Section 83', '第 83 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03086.htm'), ('Section 84', '第 84 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03087.htm'), ('Section 85', '第 85 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03088.htm'), ('Section 86', '第 86 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03089.htm'), ('Section 87', '第 87 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03090.htm'), ('Section 88', '第 88 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03091.htm'), ('Section 89', '第 89 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03092.htm'), ('Section 90', '第 90 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03093.htm'), ('Section 91', '第 91 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03094.htm'), ('Section 92', '第 92 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03095.htm'), ('Section 93', '第 93 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03096.htm'), ('Section 94', '第 94 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03097.htm'), ('Section 95', '第 95 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03098.htm'), ('Section 96', '第 96 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03099.htm'), ('Section 97', '第 97 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03100.htm'), ('Section 98', '第 98 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03101.htm'), ('Section 99', '第 99 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03102.htm'), ('Section 100', '第 100 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03103.htm'), ('Section 101', '第 101 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03104.htm'), ('Section 102', '第 102 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03105.htm'), ('Section 103', '第 103 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03106.htm'), ('Section 104', '第 104 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03107.htm'), ('Section 105', '第 105 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03108.htm'), ('Section 106', '第 106 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03109.htm'), ('Section 107', '第 107 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03110.htm'), ('Section 108', '第 108 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03111.htm'), ('Section 109', '第 109 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03112.htm'), ('Section 110', '第 110 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03113.htm'), ('Section 111', '第 111 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03114.htm'), ('Section 112', '第 112 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03115.htm'), ('Section 113', '第 113 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03116.htm'), ('Section 114', '第 114 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03117.htm'), ('Section 115', '第 115 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03118.htm'), ('Section 116', '第 116 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03119.htm'), ('Section 117', '第 117 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03120.htm'), ('Section 118', '第 118 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03121.htm'), ('Section 119', '第 119 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03122.htm'), ('Section 120', '第 120 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03123.htm'), ('Section 121', '第 121 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03124.htm'), ('Section 122', '第 122 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03125.htm'), ('Section 123', '第 123 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03126.htm'), ('Section 124', '第 124 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03127.htm'), ('Section 125', '第 125 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03128.htm'), ('Section 126', '第 126 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03129.htm'), ('Section 127', '第 127 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03130.htm'), ('Section 128', '第 128 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03131.htm'), ('Section 129', '第 129 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03132.htm'), ('Section 130', '第 130 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03133.htm'), ('Section 131', '第 131 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03134.htm'), ('Section 132', '第 132 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03135.htm'), ('Section 133', '第 133 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03136.htm'), ('Section 134', '第 134 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03137.htm'), ('Section 135', '第 135 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03138.htm'), ('Section 136', '第 136 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03139.htm'), ('Section 137', '第 137 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03140.htm'), ('Section 138', '第 138 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03141.htm'), ('Section 139', '第 139 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03142.htm'), ('Section 140', '第 140 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03143.htm'), ('Section 141', '第 141 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03144.htm'), ('Section 142', '第 142 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03145.htm'), ('Section 143', '第 143 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03146.htm'), ('Section 144', '第 144 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03147.htm'), ('Section 145', '第 145 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03148.htm'), ('Section 146', '第 146 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03149.htm'), ('Section 147', '第 147 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03150.htm'), ('Section 148', '第 148 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03151.htm'), ('Section 149', '第 149 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03152.htm'), ('Section 150', '第 150 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03153.htm'), ('Section 151', '第 151 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03154.htm'), ('Section 152', '第 152 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03155.htm'), ('Section 153', '第 153 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03156.htm'), ('Section 154', '第 154 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03157.htm'), ('Section 155', '第 155 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03158.htm'), ('Section 156', '第 156 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03159.htm'), ('Section 157', '第 157 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03160.htm'), ('Section 158', '第 158 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03161.htm'), ('Section 159', '第 159 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03162.htm'), ('Section 160', '第 160 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03163.htm'), ('Section 161', '第 161 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03164.htm'), ('Section 162', '第 162 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03165.htm'), ('Section 163', '第 163 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03166.htm'), ('Section 164', '第 164 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03167.htm'), ('Section 165', '第 165 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03168.htm'), ('Section 166', '第 166 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03169.htm'), ('Section 167', '第 167 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03170.htm'), ('Section 168', '第 168 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03171.htm'), ('Section 169', '第 169 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03172.htm'), ('Section 170', '第 170 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03173.htm'), ('Section 171', '第 171 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03174.htm'), ('Section 172', '第 172 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03175.htm'), ('Section 173', '第 173 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03176.htm'), ('Section 174', '第 174 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03177.htm'), ('Section 175', '第 175 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03178.htm'), ('Section 176', '第 176 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03179.htm'), ('Section 177', '第 177 節', 'url:https://archive.sacred-texts.com/cfu/sbe03/sbe03180.htm')],
    'li-ki': [('Section 1', '第 1 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki01.htm'), ('Section 2', '第 2 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki02.htm'), ('Section 3', '第 3 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki03.htm'), ('Section 4', '第 4 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki04.htm'), ('Section 5', '第 5 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki05.htm'), ('Section 6', '第 6 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki06.htm'), ('Section 7', '第 7 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki07.htm'), ('Section 8', '第 8 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki08.htm'), ('Section 9', '第 9 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki09.htm'), ('Section 10', '第 10 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki10.htm'), ('Section 11', '第 11 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki11.htm'), ('Section 12', '第 12 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki12.htm'), ('Section 13', '第 13 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki13.htm'), ('Section 14', '第 14 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki14.htm'), ('Section 15', '第 15 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki15.htm'), ('Section 16', '第 16 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki16.htm'), ('Section 17', '第 17 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki17.htm'), ('Section 18', '第 18 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki18.htm'), ('Section 19', '第 19 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki19.htm'), ('Section 20', '第 20 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki20.htm'), ('Section 21', '第 21 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki21.htm'), ('Section 22', '第 22 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki22.htm'), ('Section 23', '第 23 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki23.htm'), ('Section 24', '第 24 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki24.htm'), ('Section 25', '第 25 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki25.htm'), ('Section 26', '第 26 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki26.htm'), ('Section 27', '第 27 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki27.htm'), ('Section 28', '第 28 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki28.htm'), ('Section 29', '第 29 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki29.htm'), ('Section 30', '第 30 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki30.htm'), ('Section 31', '第 31 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki31.htm'), ('Section 32', '第 32 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki32.htm'), ('Section 33', '第 33 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki33.htm'), ('Section 34', '第 34 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki34.htm'), ('Section 35', '第 35 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki35.htm'), ('Section 36', '第 36 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki36.htm'), ('Section 37', '第 37 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki37.htm'), ('Section 38', '第 38 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki38.htm'), ('Section 39', '第 39 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki39.htm'), ('Section 40', '第 40 節', 'url:https://archive.sacred-texts.com/cfu/liki/liki40.htm')],
    'vendidad': [('Section 1', '第 1 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0402.htm'), ('Section 2', '第 2 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0403.htm'), ('Section 3', '第 3 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0404.htm'), ('Section 4', '第 4 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0405.htm'), ('Section 5', '第 5 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0406.htm'), ('Section 6', '第 6 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0407.htm'), ('Section 7', '第 7 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0408.htm'), ('Section 8', '第 8 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0409.htm'), ('Section 9', '第 9 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0410.htm'), ('Section 10', '第 10 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0411.htm'), ('Section 11', '第 11 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0412.htm'), ('Section 12', '第 12 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0413.htm'), ('Section 13', '第 13 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0414.htm'), ('Section 14', '第 14 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0415.htm'), ('Section 15', '第 15 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0416.htm'), ('Section 16', '第 16 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0417.htm'), ('Section 17', '第 17 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0418.htm'), ('Section 18', '第 18 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0419.htm'), ('Section 19', '第 19 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0420.htm'), ('Section 20', '第 20 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0421.htm'), ('Section 21', '第 21 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0422.htm'), ('Section 22', '第 22 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0423.htm'), ('Section 23', '第 23 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0424.htm'), ('Section 24', '第 24 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0425.htm'), ('Section 25', '第 25 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0426.htm'), ('Section 26', '第 26 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0427.htm'), ('Section 27', '第 27 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0428.htm'), ('Section 28', '第 28 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0429.htm'), ('Section 29', '第 29 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0430.htm'), ('Section 30', '第 30 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0431.htm'), ('Section 31', '第 31 節', 'url:https://archive.sacred-texts.com/zor/sbe04/sbe0432.htm')],
    'yasts': [('Section 1', '第 1 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2301.htm'), ('Section 2', '第 2 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2302.htm'), ('Section 3', '第 3 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2303.htm'), ('Section 4', '第 4 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2304.htm'), ('Section 5', '第 5 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2305.htm'), ('Section 6', '第 6 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2306.htm'), ('Section 7', '第 7 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2307.htm'), ('Section 8', '第 8 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2308.htm'), ('Section 9', '第 9 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2309.htm'), ('Section 10', '第 10 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2310.htm'), ('Section 11', '第 11 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2311.htm'), ('Section 12', '第 12 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2312.htm'), ('Section 13', '第 13 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2313.htm'), ('Section 14', '第 14 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2314.htm'), ('Section 15', '第 15 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2315.htm'), ('Section 16', '第 16 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2316.htm'), ('Section 17', '第 17 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2317.htm'), ('Section 18', '第 18 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2318.htm'), ('Section 19', '第 19 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2319.htm'), ('Section 20', '第 20 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2320.htm'), ('Section 21', '第 21 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2321.htm'), ('Section 22', '第 22 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2322.htm'), ('Section 23', '第 23 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2323.htm'), ('Section 24', '第 24 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2324.htm'), ('Section 25', '第 25 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2325.htm'), ('Section 26', '第 26 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2326.htm'), ('Section 27', '第 27 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2327.htm'), ('Section 28', '第 28 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2328.htm'), ('Section 29', '第 29 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2329.htm'), ('Section 30', '第 30 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2330.htm'), ('Section 31', '第 31 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2331.htm'), ('Section 32', '第 32 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2332.htm'), ('Section 33', '第 33 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2333.htm'), ('Section 34', '第 34 節', 'url:https://archive.sacred-texts.com/zor/sbe23/sbe2334.htm')],
    'yasna': [('Part 1', '第 1 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31002.htm'), ('Part 2', '第 2 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31003.htm'), ('Part 3', '第 3 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31004.htm'), ('Part 4', '第 4 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31005.htm'), ('Part 5', '第 5 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31006.htm'), ('Part 6', '第 6 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31007.htm'), ('Part 7', '第 7 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31008.htm'), ('Part 8', '第 8 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31009.htm'), ('Part 9', '第 9 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31010.htm'), ('Part 10', '第 10 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31011.htm'), ('Part 11', '第 11 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31012.htm'), ('Part 12', '第 12 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31013.htm'), ('Part 13', '第 13 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31014.htm'), ('Part 14', '第 14 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31015.htm'), ('Part 15', '第 15 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31016.htm'), ('Part 16', '第 16 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31017.htm'), ('Part 17', '第 17 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31018.htm'), ('Part 18', '第 18 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31019.htm'), ('Part 19', '第 19 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31020.htm'), ('Part 20', '第 20 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31021.htm'), ('Part 21', '第 21 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31022.htm'), ('Part 22', '第 22 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31023.htm'), ('Part 23', '第 23 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31024.htm'), ('Part 24', '第 24 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31025.htm'), ('Part 25', '第 25 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31026.htm'), ('Part 26', '第 26 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31027.htm'), ('Part 27', '第 27 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31028.htm'), ('Part 28', '第 28 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31029.htm'), ('Part 29', '第 29 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31030.htm'), ('Part 30', '第 30 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31031.htm'), ('Part 31', '第 31 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31032.htm'), ('Part 32', '第 32 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31033.htm'), ('Part 33', '第 33 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31034.htm'), ('Part 34', '第 34 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31035.htm'), ('Part 35', '第 35 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31036.htm'), ('Part 36', '第 36 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31037.htm'), ('Part 37', '第 37 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31038.htm'), ('Part 38', '第 38 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31039.htm'), ('Part 39', '第 39 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31040.htm'), ('Part 40', '第 40 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31041.htm'), ('Part 41', '第 41 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31042.htm'), ('Part 42', '第 42 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31043.htm'), ('Part 43', '第 43 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31044.htm'), ('Part 44', '第 44 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31045.htm'), ('Part 45', '第 45 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31046.htm'), ('Part 46', '第 46 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31047.htm'), ('Part 47', '第 47 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31048.htm'), ('Part 48', '第 48 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31049.htm'), ('Part 49', '第 49 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31050.htm'), ('Part 50', '第 50 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31051.htm'), ('Part 51', '第 51 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31052.htm'), ('Part 52', '第 52 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31053.htm'), ('Part 53', '第 53 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31054.htm'), ('Part 54', '第 54 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31055.htm'), ('Part 55', '第 55 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31056.htm'), ('Part 56', '第 56 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31057.htm'), ('Part 57', '第 57 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31058.htm'), ('Part 58', '第 58 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31059.htm'), ('Part 59', '第 59 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31060.htm'), ('Part 60', '第 60 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31061.htm'), ('Part 61', '第 61 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31062.htm'), ('Part 62', '第 62 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31063.htm'), ('Part 63', '第 63 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31064.htm'), ('Part 64', '第 64 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31065.htm'), ('Part 65', '第 65 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31066.htm'), ('Part 66', '第 66 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31067.htm'), ('Part 67', '第 67 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31068.htm'), ('Part 68', '第 68 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31069.htm'), ('Part 69', '第 69 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31070.htm'), ('Part 70', '第 70 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31071.htm'), ('Part 71', '第 71 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31072.htm'), ('Part 72', '第 72 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31073.htm'), ('Part 73', '第 73 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31074.htm'), ('Part 74', '第 74 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31075.htm'), ('Part 75', '第 75 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31076.htm'), ('Part 76', '第 76 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31077.htm'), ('Part 77', '第 77 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31078.htm'), ('Part 78', '第 78 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31079.htm'), ('Part 79', '第 79 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31080.htm'), ('Part 80', '第 80 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31081.htm'), ('Part 81', '第 81 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31082.htm'), ('Part 82', '第 82 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31083.htm'), ('Part 83', '第 83 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31084.htm'), ('Part 84', '第 84 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31085.htm'), ('Part 85', '第 85 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31086.htm'), ('Part 86', '第 86 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31087.htm'), ('Part 87', '第 87 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31088.htm'), ('Part 88', '第 88 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31089.htm'), ('Part 89', '第 89 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31090.htm'), ('Part 90', '第 90 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31091.htm'), ('Part 91', '第 91 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31092.htm'), ('Part 92', '第 92 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31093.htm'), ('Part 93', '第 93 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31094.htm'), ('Part 94', '第 94 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31095.htm'), ('Part 95', '第 95 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31096.htm'), ('Part 96', '第 96 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31097.htm'), ('Part 97', '第 97 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31098.htm'), ('Part 98', '第 98 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31099.htm'), ('Part 99', '第 99 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31100.htm'), ('Part 100', '第 100 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31101.htm'), ('Part 101', '第 101 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31102.htm'), ('Part 102', '第 102 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31103.htm'), ('Part 103', '第 103 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31104.htm'), ('Part 104', '第 104 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31105.htm'), ('Part 105', '第 105 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31106.htm'), ('Part 106', '第 106 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31107.htm'), ('Part 107', '第 107 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31108.htm'), ('Part 108', '第 108 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31109.htm'), ('Part 109', '第 109 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31110.htm'), ('Part 110', '第 110 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31111.htm'), ('Part 111', '第 111 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31112.htm'), ('Part 112', '第 112 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31113.htm'), ('Part 113', '第 113 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31114.htm'), ('Part 114', '第 114 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31115.htm'), ('Part 115', '第 115 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31116.htm'), ('Part 116', '第 116 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31117.htm'), ('Part 117', '第 117 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31118.htm'), ('Part 118', '第 118 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31119.htm'), ('Part 119', '第 119 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31120.htm'), ('Part 120', '第 120 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31121.htm'), ('Part 121', '第 121 部分', 'url:https://archive.sacred-texts.com/zor/sbe31/sbe31122.htm')],
    'bundahis': [('Section 1', '第 1 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0502.htm'), ('Section 2', '第 2 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0503.htm'), ('Section 3', '第 3 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0504.htm'), ('Section 4', '第 4 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0505.htm'), ('Section 5', '第 5 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0506.htm'), ('Section 6', '第 6 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0507.htm'), ('Section 7', '第 7 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0508.htm'), ('Section 8', '第 8 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0509.htm'), ('Section 9', '第 9 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0510.htm'), ('Section 10', '第 10 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0511.htm'), ('Section 11', '第 11 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0512.htm'), ('Section 12', '第 12 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0513.htm'), ('Section 13', '第 13 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0514.htm'), ('Section 14', '第 14 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0515.htm'), ('Section 15', '第 15 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0516.htm'), ('Section 16', '第 16 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0517.htm'), ('Section 17', '第 17 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0518.htm'), ('Section 18', '第 18 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0519.htm'), ('Section 19', '第 19 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0520.htm'), ('Section 20', '第 20 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0521.htm'), ('Section 21', '第 21 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0522.htm'), ('Section 22', '第 22 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0523.htm'), ('Section 23', '第 23 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0524.htm'), ('Section 24', '第 24 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0525.htm'), ('Section 25', '第 25 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0526.htm'), ('Section 26', '第 26 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0527.htm'), ('Section 27', '第 27 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0528.htm'), ('Section 28', '第 28 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0529.htm'), ('Section 29', '第 29 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0530.htm'), ('Section 30', '第 30 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0531.htm'), ('Section 31', '第 31 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0532.htm'), ('Section 32', '第 32 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0533.htm'), ('Section 33', '第 33 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0534.htm'), ('Section 34', '第 34 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0535.htm'), ('Section 35', '第 35 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0536.htm'), ('Section 36', '第 36 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0537.htm'), ('Section 37', '第 37 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0538.htm'), ('Section 38', '第 38 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0539.htm'), ('Section 39', '第 39 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0540.htm'), ('Section 40', '第 40 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0541.htm'), ('Section 41', '第 41 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0542.htm'), ('Section 42', '第 42 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0543.htm'), ('Section 43', '第 43 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0544.htm'), ('Section 44', '第 44 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0545.htm'), ('Section 45', '第 45 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0546.htm'), ('Section 46', '第 46 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0547.htm'), ('Section 47', '第 47 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0548.htm'), ('Section 48', '第 48 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0549.htm'), ('Section 49', '第 49 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0550.htm'), ('Section 50', '第 50 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0551.htm'), ('Section 51', '第 51 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0552.htm'), ('Section 52', '第 52 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0553.htm'), ('Section 53', '第 53 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0554.htm'), ('Section 54', '第 54 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0555.htm'), ('Section 55', '第 55 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0556.htm'), ('Section 56', '第 56 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0557.htm'), ('Section 57', '第 57 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0558.htm'), ('Section 58', '第 58 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0559.htm'), ('Section 59', '第 59 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0560.htm'), ('Section 60', '第 60 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0561.htm'), ('Section 61', '第 61 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0562.htm'), ('Section 62', '第 62 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0563.htm'), ('Section 63', '第 63 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0564.htm'), ('Section 64', '第 64 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0565.htm'), ('Section 65', '第 65 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0566.htm'), ('Section 66', '第 66 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0567.htm'), ('Section 67', '第 67 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0568.htm'), ('Section 68', '第 68 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0569.htm'), ('Section 69', '第 69 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0570.htm'), ('Section 70', '第 70 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0571.htm'), ('Section 71', '第 71 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0572.htm'), ('Section 72', '第 72 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0573.htm'), ('Section 73', '第 73 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0574.htm'), ('Section 74', '第 74 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0575.htm'), ('Section 75', '第 75 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0576.htm'), ('Section 76', '第 76 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0577.htm'), ('Section 77', '第 77 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0578.htm'), ('Section 78', '第 78 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0579.htm'), ('Section 79', '第 79 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0580.htm'), ('Section 80', '第 80 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0581.htm'), ('Section 81', '第 81 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0582.htm'), ('Section 82', '第 82 節', 'url:https://archive.sacred-texts.com/zor/sbe05/sbe0583.htm')],
    'wage-labour-capital': [('Introduction', '恩格斯導言', 'url:https://www.marxists.org/archive/marx/works/1847/wage-labour/intro.htm'), ('Chapter 1', '第 1 章', 'url:https://www.marxists.org/archive/marx/works/1847/wage-labour/ch01.htm'), ('Chapter 2', '第 2 章', 'url:https://www.marxists.org/archive/marx/works/1847/wage-labour/ch02.htm'), ('Chapter 3', '第 3 章', 'url:https://www.marxists.org/archive/marx/works/1847/wage-labour/ch03.htm'), ('Chapter 4', '第 4 章', 'url:https://www.marxists.org/archive/marx/works/1847/wage-labour/ch04.htm'), ('Chapter 5', '第 5 章', 'url:https://www.marxists.org/archive/marx/works/1847/wage-labour/ch05.htm'), ('Chapter 6', '第 6 章', 'url:https://www.marxists.org/archive/marx/works/1847/wage-labour/ch06.htm'), ('Chapter 7', '第 7 章', 'url:https://www.marxists.org/archive/marx/works/1847/wage-labour/ch07.htm'), ('Chapter 8', '第 8 章', 'url:https://www.marxists.org/archive/marx/works/1847/wage-labour/ch08.htm'), ('Chapter 9', '第 9 章', 'url:https://www.marxists.org/archive/marx/works/1847/wage-labour/ch09.htm')],
    'value-price-profit': [('Part 1', '第 1 部分', 'url:https://www.marxists.org/archive/marx/works/1865/value-price-profit/ch01.htm'), ('Part 2', '第 2 部分', 'url:https://www.marxists.org/archive/marx/works/1865/value-price-profit/ch02.htm'), ('Part 3', '第 3 部分', 'url:https://www.marxists.org/archive/marx/works/1865/value-price-profit/ch03.htm')],
    'ebbinghaus-memory': [('Preface', '序', 'url:https://psychclassics.yorku.ca/Ebbinghaus/memorypref.htm'), ('Chapter 1', '第 1 章', 'url:https://psychclassics.yorku.ca/Ebbinghaus/memory1.htm'), ('Chapter 2', '第 2 章', 'url:https://psychclassics.yorku.ca/Ebbinghaus/memory2.htm'), ('Chapter 3', '第 3 章', 'url:https://psychclassics.yorku.ca/Ebbinghaus/memory3.htm'), ('Chapter 4', '第 4 章', 'url:https://psychclassics.yorku.ca/Ebbinghaus/memory4.htm'), ('Chapter 5', '第 5 章', 'url:https://psychclassics.yorku.ca/Ebbinghaus/memory5.htm'), ('Chapter 6', '第 6 章', 'url:https://psychclassics.yorku.ca/Ebbinghaus/memory6.htm'), ('Chapter 7', '第 7 章', 'url:https://psychclassics.yorku.ca/Ebbinghaus/memory7.htm'), ('Chapter 8', '第 8 章', 'url:https://psychclassics.yorku.ca/Ebbinghaus/memory8.htm'), ('Chapter 9', '第 9 章', 'url:https://psychclassics.yorku.ca/Ebbinghaus/memory9.htm')],
    'masnavi': [('Book 1', '第 1 卷', 'url:https://archive.sacred-texts.com/isl/masnavi/msn01.htm'), ('Book 2', '第 2 卷', 'url:https://archive.sacred-texts.com/isl/masnavi/msn02.htm'), ('Book 3', '第 3 卷', 'url:https://archive.sacred-texts.com/isl/masnavi/msn03.htm'), ('Book 4', '第 4 卷', 'url:https://archive.sacred-texts.com/isl/masnavi/msn04.htm'), ('Book 5', '第 5 卷', 'url:https://archive.sacred-texts.com/isl/masnavi/msn05.htm'), ('Book 6', '第 6 卷', 'url:https://archive.sacred-texts.com/isl/masnavi/msn06.htm')],
    'bird-parliament': [('Bird Parliament', '百鳥朝鳳', 'url:https://archive.sacred-texts.com/isl/bp/bp01.htm')],
    'gypsy-folk': [('Section 1', '第 1 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft002.htm'), ('Section 2', '第 2 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft003.htm'), ('Section 3', '第 3 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft004.htm'), ('Section 4', '第 4 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft005.htm'), ('Section 5', '第 5 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft006.htm'), ('Section 6', '第 6 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft007.htm'), ('Section 7', '第 7 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft008.htm'), ('Section 8', '第 8 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft009.htm'), ('Section 9', '第 9 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft010.htm'), ('Section 10', '第 10 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft011.htm'), ('Section 11', '第 11 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft012.htm'), ('Section 12', '第 12 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft013.htm'), ('Section 13', '第 13 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft014.htm'), ('Section 14', '第 14 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft015.htm'), ('Section 15', '第 15 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft016.htm'), ('Section 16', '第 16 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft017.htm'), ('Section 17', '第 17 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft018.htm'), ('Section 18', '第 18 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft019.htm'), ('Section 19', '第 19 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft020.htm'), ('Section 20', '第 20 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft021.htm'), ('Section 21', '第 21 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft022.htm'), ('Section 22', '第 22 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft023.htm'), ('Section 23', '第 23 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft024.htm'), ('Section 24', '第 24 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft025.htm'), ('Section 25', '第 25 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft026.htm'), ('Section 26', '第 26 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft027.htm'), ('Section 27', '第 27 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft028.htm'), ('Section 28', '第 28 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft029.htm'), ('Section 29', '第 29 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft030.htm'), ('Section 30', '第 30 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft031.htm'), ('Section 31', '第 31 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft032.htm'), ('Section 32', '第 32 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft033.htm'), ('Section 33', '第 33 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft034.htm'), ('Section 34', '第 34 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft035.htm'), ('Section 35', '第 35 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft036.htm'), ('Section 36', '第 36 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft037.htm'), ('Section 37', '第 37 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft038.htm'), ('Section 38', '第 38 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft039.htm'), ('Section 39', '第 39 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft040.htm'), ('Section 40', '第 40 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft041.htm'), ('Section 41', '第 41 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft042.htm'), ('Section 42', '第 42 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft043.htm'), ('Section 43', '第 43 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft044.htm'), ('Section 44', '第 44 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft045.htm'), ('Section 45', '第 45 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft046.htm'), ('Section 46', '第 46 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft047.htm'), ('Section 47', '第 47 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft048.htm'), ('Section 48', '第 48 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft049.htm'), ('Section 49', '第 49 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft050.htm'), ('Section 50', '第 50 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft051.htm'), ('Section 51', '第 51 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft052.htm'), ('Section 52', '第 52 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft053.htm'), ('Section 53', '第 53 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft054.htm'), ('Section 54', '第 54 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft055.htm'), ('Section 55', '第 55 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft056.htm'), ('Section 56', '第 56 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft057.htm'), ('Section 57', '第 57 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft058.htm'), ('Section 58', '第 58 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft059.htm'), ('Section 59', '第 59 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft060.htm'), ('Section 60', '第 60 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft061.htm'), ('Section 61', '第 61 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft062.htm'), ('Section 62', '第 62 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft063.htm'), ('Section 63', '第 63 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft064.htm'), ('Section 64', '第 64 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft065.htm'), ('Section 65', '第 65 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft066.htm'), ('Section 66', '第 66 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft067.htm'), ('Section 67', '第 67 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft068.htm'), ('Section 68', '第 68 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft069.htm'), ('Section 69', '第 69 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft070.htm'), ('Section 70', '第 70 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft071.htm'), ('Section 71', '第 71 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft072.htm'), ('Section 72', '第 72 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft073.htm'), ('Section 73', '第 73 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft074.htm'), ('Section 74', '第 74 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft075.htm'), ('Section 75', '第 75 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft076.htm'), ('Section 76', '第 76 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft077.htm'), ('Section 77', '第 77 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft078.htm'), ('Section 78', '第 78 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft079.htm'), ('Section 79', '第 79 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft080.htm'), ('Section 80', '第 80 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft081.htm'), ('Section 81', '第 81 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft082.htm'), ('Section 82', '第 82 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft083.htm'), ('Section 83', '第 83 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft084.htm'), ('Section 84', '第 84 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft085.htm'), ('Section 85', '第 85 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft086.htm'), ('Section 86', '第 86 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft087.htm'), ('Section 87', '第 87 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft088.htm'), ('Section 88', '第 88 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft089.htm'), ('Section 89', '第 89 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft090.htm'), ('Section 90', '第 90 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft091.htm'), ('Section 91', '第 91 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft092.htm'), ('Section 92', '第 92 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft093.htm'), ('Section 93', '第 93 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft094.htm'), ('Section 94', '第 94 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft095.htm'), ('Section 95', '第 95 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft096.htm'), ('Section 96', '第 96 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft097.htm'), ('Section 97', '第 97 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft098.htm'), ('Section 98', '第 98 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft099.htm'), ('Section 99', '第 99 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft100.htm'), ('Section 100', '第 100 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft101.htm'), ('Section 101', '第 101 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft102.htm'), ('Section 102', '第 102 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft103.htm'), ('Section 103', '第 103 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft104.htm'), ('Section 104', '第 104 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft105.htm'), ('Section 105', '第 105 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft106.htm'), ('Section 106', '第 106 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft107.htm'), ('Section 107', '第 107 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft108.htm'), ('Section 108', '第 108 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft109.htm'), ('Section 109', '第 109 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft110.htm'), ('Section 110', '第 110 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft111.htm'), ('Section 111', '第 111 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft112.htm'), ('Section 112', '第 112 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft113.htm'), ('Section 113', '第 113 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft114.htm'), ('Section 114', '第 114 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft115.htm'), ('Section 115', '第 115 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft116.htm'), ('Section 116', '第 116 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft117.htm'), ('Section 117', '第 117 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft118.htm'), ('Section 118', '第 118 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft119.htm'), ('Section 119', '第 119 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft120.htm'), ('Section 120', '第 120 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft121.htm'), ('Section 121', '第 121 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft122.htm'), ('Section 122', '第 122 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft123.htm'), ('Section 123', '第 123 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft124.htm'), ('Section 124', '第 124 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft125.htm'), ('Section 125', '第 125 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft126.htm'), ('Section 126', '第 126 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft127.htm'), ('Section 127', '第 127 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft128.htm'), ('Section 128', '第 128 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft129.htm'), ('Section 129', '第 129 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft130.htm'), ('Section 130', '第 130 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft131.htm'), ('Section 131', '第 131 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft132.htm'), ('Section 132', '第 132 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft133.htm'), ('Section 133', '第 133 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft134.htm'), ('Section 134', '第 134 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft135.htm'), ('Section 135', '第 135 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft136.htm'), ('Section 136', '第 136 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft137.htm'), ('Section 137', '第 137 節', 'url:https://archive.sacred-texts.com/neu/roma/gft/gft138.htm')],
    'skinner-myths': [('Legend 1', '第 1 則', 'url:https://archive.sacred-texts.com/ame/lol/lol002.htm'), ('Legend 2', '第 2 則', 'url:https://archive.sacred-texts.com/ame/lol/lol003.htm'), ('Legend 3', '第 3 則', 'url:https://archive.sacred-texts.com/ame/lol/lol004.htm'), ('Legend 4', '第 4 則', 'url:https://archive.sacred-texts.com/ame/lol/lol005.htm'), ('Legend 5', '第 5 則', 'url:https://archive.sacred-texts.com/ame/lol/lol006.htm'), ('Legend 6', '第 6 則', 'url:https://archive.sacred-texts.com/ame/lol/lol007.htm'), ('Legend 7', '第 7 則', 'url:https://archive.sacred-texts.com/ame/lol/lol008.htm'), ('Legend 8', '第 8 則', 'url:https://archive.sacred-texts.com/ame/lol/lol009.htm'), ('Legend 9', '第 9 則', 'url:https://archive.sacred-texts.com/ame/lol/lol010.htm'), ('Legend 10', '第 10 則', 'url:https://archive.sacred-texts.com/ame/lol/lol011.htm'), ('Legend 11', '第 11 則', 'url:https://archive.sacred-texts.com/ame/lol/lol012.htm'), ('Legend 12', '第 12 則', 'url:https://archive.sacred-texts.com/ame/lol/lol013.htm'), ('Legend 13', '第 13 則', 'url:https://archive.sacred-texts.com/ame/lol/lol014.htm'), ('Legend 14', '第 14 則', 'url:https://archive.sacred-texts.com/ame/lol/lol015.htm'), ('Legend 15', '第 15 則', 'url:https://archive.sacred-texts.com/ame/lol/lol016.htm'), ('Legend 16', '第 16 則', 'url:https://archive.sacred-texts.com/ame/lol/lol017.htm'), ('Legend 17', '第 17 則', 'url:https://archive.sacred-texts.com/ame/lol/lol018.htm'), ('Legend 18', '第 18 則', 'url:https://archive.sacred-texts.com/ame/lol/lol019.htm'), ('Legend 19', '第 19 則', 'url:https://archive.sacred-texts.com/ame/lol/lol020.htm'), ('Legend 20', '第 20 則', 'url:https://archive.sacred-texts.com/ame/lol/lol021.htm'), ('Legend 21', '第 21 則', 'url:https://archive.sacred-texts.com/ame/lol/lol022.htm'), ('Legend 22', '第 22 則', 'url:https://archive.sacred-texts.com/ame/lol/lol023.htm'), ('Legend 23', '第 23 則', 'url:https://archive.sacred-texts.com/ame/lol/lol024.htm'), ('Legend 24', '第 24 則', 'url:https://archive.sacred-texts.com/ame/lol/lol025.htm'), ('Legend 25', '第 25 則', 'url:https://archive.sacred-texts.com/ame/lol/lol026.htm'), ('Legend 26', '第 26 則', 'url:https://archive.sacred-texts.com/ame/lol/lol027.htm'), ('Legend 27', '第 27 則', 'url:https://archive.sacred-texts.com/ame/lol/lol028.htm'), ('Legend 28', '第 28 則', 'url:https://archive.sacred-texts.com/ame/lol/lol029.htm'), ('Legend 29', '第 29 則', 'url:https://archive.sacred-texts.com/ame/lol/lol030.htm'), ('Legend 30', '第 30 則', 'url:https://archive.sacred-texts.com/ame/lol/lol031.htm'), ('Legend 31', '第 31 則', 'url:https://archive.sacred-texts.com/ame/lol/lol032.htm'), ('Legend 32', '第 32 則', 'url:https://archive.sacred-texts.com/ame/lol/lol033.htm'), ('Legend 33', '第 33 則', 'url:https://archive.sacred-texts.com/ame/lol/lol034.htm'), ('Legend 34', '第 34 則', 'url:https://archive.sacred-texts.com/ame/lol/lol035.htm'), ('Legend 35', '第 35 則', 'url:https://archive.sacred-texts.com/ame/lol/lol036.htm'), ('Legend 36', '第 36 則', 'url:https://archive.sacred-texts.com/ame/lol/lol037.htm'), ('Legend 37', '第 37 則', 'url:https://archive.sacred-texts.com/ame/lol/lol038.htm'), ('Legend 38', '第 38 則', 'url:https://archive.sacred-texts.com/ame/lol/lol039.htm'), ('Legend 39', '第 39 則', 'url:https://archive.sacred-texts.com/ame/lol/lol040.htm'), ('Legend 40', '第 40 則', 'url:https://archive.sacred-texts.com/ame/lol/lol041.htm'), ('Legend 41', '第 41 則', 'url:https://archive.sacred-texts.com/ame/lol/lol042.htm'), ('Legend 42', '第 42 則', 'url:https://archive.sacred-texts.com/ame/lol/lol043.htm'), ('Legend 43', '第 43 則', 'url:https://archive.sacred-texts.com/ame/lol/lol044.htm'), ('Legend 44', '第 44 則', 'url:https://archive.sacred-texts.com/ame/lol/lol045.htm'), ('Legend 45', '第 45 則', 'url:https://archive.sacred-texts.com/ame/lol/lol046.htm'), ('Legend 46', '第 46 則', 'url:https://archive.sacred-texts.com/ame/lol/lol047.htm'), ('Legend 47', '第 47 則', 'url:https://archive.sacred-texts.com/ame/lol/lol048.htm'), ('Legend 48', '第 48 則', 'url:https://archive.sacred-texts.com/ame/lol/lol049.htm'), ('Legend 49', '第 49 則', 'url:https://archive.sacred-texts.com/ame/lol/lol050.htm'), ('Legend 50', '第 50 則', 'url:https://archive.sacred-texts.com/ame/lol/lol051.htm'), ('Legend 51', '第 51 則', 'url:https://archive.sacred-texts.com/ame/lol/lol052.htm'), ('Legend 52', '第 52 則', 'url:https://archive.sacred-texts.com/ame/lol/lol053.htm'), ('Legend 53', '第 53 則', 'url:https://archive.sacred-texts.com/ame/lol/lol054.htm'), ('Legend 54', '第 54 則', 'url:https://archive.sacred-texts.com/ame/lol/lol055.htm'), ('Legend 55', '第 55 則', 'url:https://archive.sacred-texts.com/ame/lol/lol056.htm'), ('Legend 56', '第 56 則', 'url:https://archive.sacred-texts.com/ame/lol/lol057.htm'), ('Legend 57', '第 57 則', 'url:https://archive.sacred-texts.com/ame/lol/lol058.htm'), ('Legend 58', '第 58 則', 'url:https://archive.sacred-texts.com/ame/lol/lol059.htm'), ('Legend 59', '第 59 則', 'url:https://archive.sacred-texts.com/ame/lol/lol060.htm'), ('Legend 60', '第 60 則', 'url:https://archive.sacred-texts.com/ame/lol/lol061.htm'), ('Legend 61', '第 61 則', 'url:https://archive.sacred-texts.com/ame/lol/lol062.htm'), ('Legend 62', '第 62 則', 'url:https://archive.sacred-texts.com/ame/lol/lol063.htm'), ('Legend 63', '第 63 則', 'url:https://archive.sacred-texts.com/ame/lol/lol064.htm'), ('Legend 64', '第 64 則', 'url:https://archive.sacred-texts.com/ame/lol/lol065.htm'), ('Legend 65', '第 65 則', 'url:https://archive.sacred-texts.com/ame/lol/lol066.htm'), ('Legend 66', '第 66 則', 'url:https://archive.sacred-texts.com/ame/lol/lol067.htm'), ('Legend 67', '第 67 則', 'url:https://archive.sacred-texts.com/ame/lol/lol068.htm'), ('Legend 68', '第 68 則', 'url:https://archive.sacred-texts.com/ame/lol/lol069.htm'), ('Legend 69', '第 69 則', 'url:https://archive.sacred-texts.com/ame/lol/lol070.htm'), ('Legend 70', '第 70 則', 'url:https://archive.sacred-texts.com/ame/lol/lol071.htm'), ('Legend 71', '第 71 則', 'url:https://archive.sacred-texts.com/ame/lol/lol072.htm'), ('Legend 72', '第 72 則', 'url:https://archive.sacred-texts.com/ame/lol/lol073.htm'), ('Legend 73', '第 73 則', 'url:https://archive.sacred-texts.com/ame/lol/lol074.htm'), ('Legend 74', '第 74 則', 'url:https://archive.sacred-texts.com/ame/lol/lol075.htm'), ('Legend 75', '第 75 則', 'url:https://archive.sacred-texts.com/ame/lol/lol076.htm'), ('Legend 76', '第 76 則', 'url:https://archive.sacred-texts.com/ame/lol/lol077.htm'), ('Legend 77', '第 77 則', 'url:https://archive.sacred-texts.com/ame/lol/lol078.htm'), ('Legend 78', '第 78 則', 'url:https://archive.sacred-texts.com/ame/lol/lol079.htm'), ('Legend 79', '第 79 則', 'url:https://archive.sacred-texts.com/ame/lol/lol080.htm'), ('Legend 80', '第 80 則', 'url:https://archive.sacred-texts.com/ame/lol/lol081.htm'), ('Legend 81', '第 81 則', 'url:https://archive.sacred-texts.com/ame/lol/lol082.htm'), ('Legend 82', '第 82 則', 'url:https://archive.sacred-texts.com/ame/lol/lol083.htm'), ('Legend 83', '第 83 則', 'url:https://archive.sacred-texts.com/ame/lol/lol084.htm'), ('Legend 84', '第 84 則', 'url:https://archive.sacred-texts.com/ame/lol/lol085.htm'), ('Legend 85', '第 85 則', 'url:https://archive.sacred-texts.com/ame/lol/lol086.htm'), ('Legend 86', '第 86 則', 'url:https://archive.sacred-texts.com/ame/lol/lol087.htm'), ('Legend 87', '第 87 則', 'url:https://archive.sacred-texts.com/ame/lol/lol088.htm'), ('Legend 88', '第 88 則', 'url:https://archive.sacred-texts.com/ame/lol/lol089.htm'), ('Legend 89', '第 89 則', 'url:https://archive.sacred-texts.com/ame/lol/lol090.htm'), ('Legend 90', '第 90 則', 'url:https://archive.sacred-texts.com/ame/lol/lol091.htm'), ('Legend 91', '第 91 則', 'url:https://archive.sacred-texts.com/ame/lol/lol092.htm'), ('Legend 92', '第 92 則', 'url:https://archive.sacred-texts.com/ame/lol/lol093.htm'), ('Legend 93', '第 93 則', 'url:https://archive.sacred-texts.com/ame/lol/lol094.htm'), ('Legend 94', '第 94 則', 'url:https://archive.sacred-texts.com/ame/lol/lol095.htm'), ('Legend 95', '第 95 則', 'url:https://archive.sacred-texts.com/ame/lol/lol096.htm'), ('Legend 96', '第 96 則', 'url:https://archive.sacred-texts.com/ame/lol/lol097.htm'), ('Legend 97', '第 97 則', 'url:https://archive.sacred-texts.com/ame/lol/lol098.htm'), ('Legend 98', '第 98 則', 'url:https://archive.sacred-texts.com/ame/lol/lol099.htm'), ('Legend 99', '第 99 則', 'url:https://archive.sacred-texts.com/ame/lol/lol100.htm'), ('Legend 100', '第 100 則', 'url:https://archive.sacred-texts.com/ame/lol/lol101.htm'), ('Legend 101', '第 101 則', 'url:https://archive.sacred-texts.com/ame/lol/lol102.htm'), ('Legend 102', '第 102 則', 'url:https://archive.sacred-texts.com/ame/lol/lol103.htm'), ('Legend 103', '第 103 則', 'url:https://archive.sacred-texts.com/ame/lol/lol104.htm'), ('Legend 104', '第 104 則', 'url:https://archive.sacred-texts.com/ame/lol/lol105.htm'), ('Legend 105', '第 105 則', 'url:https://archive.sacred-texts.com/ame/lol/lol106.htm'), ('Legend 106', '第 106 則', 'url:https://archive.sacred-texts.com/ame/lol/lol107.htm'), ('Legend 107', '第 107 則', 'url:https://archive.sacred-texts.com/ame/lol/lol108.htm'), ('Legend 108', '第 108 則', 'url:https://archive.sacred-texts.com/ame/lol/lol109.htm'), ('Legend 109', '第 109 則', 'url:https://archive.sacred-texts.com/ame/lol/lol110.htm'), ('Legend 110', '第 110 則', 'url:https://archive.sacred-texts.com/ame/lol/lol111.htm'), ('Legend 111', '第 111 則', 'url:https://archive.sacred-texts.com/ame/lol/lol112.htm'), ('Legend 112', '第 112 則', 'url:https://archive.sacred-texts.com/ame/lol/lol113.htm'), ('Legend 113', '第 113 則', 'url:https://archive.sacred-texts.com/ame/lol/lol114.htm'), ('Legend 114', '第 114 則', 'url:https://archive.sacred-texts.com/ame/lol/lol115.htm'), ('Legend 115', '第 115 則', 'url:https://archive.sacred-texts.com/ame/lol/lol116.htm'), ('Legend 116', '第 116 則', 'url:https://archive.sacred-texts.com/ame/lol/lol117.htm'), ('Legend 117', '第 117 則', 'url:https://archive.sacred-texts.com/ame/lol/lol118.htm'), ('Legend 118', '第 118 則', 'url:https://archive.sacred-texts.com/ame/lol/lol119.htm'), ('Legend 119', '第 119 則', 'url:https://archive.sacred-texts.com/ame/lol/lol120.htm'), ('Legend 120', '第 120 則', 'url:https://archive.sacred-texts.com/ame/lol/lol121.htm'), ('Legend 121', '第 121 則', 'url:https://archive.sacred-texts.com/ame/lol/lol122.htm'), ('Legend 122', '第 122 則', 'url:https://archive.sacred-texts.com/ame/lol/lol123.htm'), ('Legend 123', '第 123 則', 'url:https://archive.sacred-texts.com/ame/lol/lol124.htm'), ('Legend 124', '第 124 則', 'url:https://archive.sacred-texts.com/ame/lol/lol125.htm'), ('Legend 125', '第 125 則', 'url:https://archive.sacred-texts.com/ame/lol/lol126.htm'), ('Legend 126', '第 126 則', 'url:https://archive.sacred-texts.com/ame/lol/lol127.htm'), ('Legend 127', '第 127 則', 'url:https://archive.sacred-texts.com/ame/lol/lol128.htm'), ('Legend 128', '第 128 則', 'url:https://archive.sacred-texts.com/ame/lol/lol129.htm'), ('Legend 129', '第 129 則', 'url:https://archive.sacred-texts.com/ame/lol/lol130.htm'), ('Legend 130', '第 130 則', 'url:https://archive.sacred-texts.com/ame/lol/lol131.htm'), ('Legend 131', '第 131 則', 'url:https://archive.sacred-texts.com/ame/lol/lol132.htm'), ('Legend 132', '第 132 則', 'url:https://archive.sacred-texts.com/ame/lol/lol133.htm'), ('Legend 133', '第 133 則', 'url:https://archive.sacred-texts.com/ame/lol/lol134.htm'), ('Legend 134', '第 134 則', 'url:https://archive.sacred-texts.com/ame/lol/lol135.htm'), ('Legend 135', '第 135 則', 'url:https://archive.sacred-texts.com/ame/lol/lol136.htm'), ('Legend 136', '第 136 則', 'url:https://archive.sacred-texts.com/ame/lol/lol137.htm'), ('Legend 137', '第 137 則', 'url:https://archive.sacred-texts.com/ame/lol/lol138.htm'), ('Legend 138', '第 138 則', 'url:https://archive.sacred-texts.com/ame/lol/lol139.htm'), ('Legend 139', '第 139 則', 'url:https://archive.sacred-texts.com/ame/lol/lol140.htm'), ('Legend 140', '第 140 則', 'url:https://archive.sacred-texts.com/ame/lol/lol141.htm'), ('Legend 141', '第 141 則', 'url:https://archive.sacred-texts.com/ame/lol/lol142.htm'), ('Legend 142', '第 142 則', 'url:https://archive.sacred-texts.com/ame/lol/lol143.htm'), ('Legend 143', '第 143 則', 'url:https://archive.sacred-texts.com/ame/lol/lol144.htm'), ('Legend 144', '第 144 則', 'url:https://archive.sacred-texts.com/ame/lol/lol145.htm'), ('Legend 145', '第 145 則', 'url:https://archive.sacred-texts.com/ame/lol/lol146.htm'), ('Legend 146', '第 146 則', 'url:https://archive.sacred-texts.com/ame/lol/lol147.htm'), ('Legend 147', '第 147 則', 'url:https://archive.sacred-texts.com/ame/lol/lol148.htm'), ('Legend 148', '第 148 則', 'url:https://archive.sacred-texts.com/ame/lol/lol149.htm'), ('Legend 149', '第 149 則', 'url:https://archive.sacred-texts.com/ame/lol/lol150.htm'), ('Legend 150', '第 150 則', 'url:https://archive.sacred-texts.com/ame/lol/lol151.htm'), ('Legend 151', '第 151 則', 'url:https://archive.sacred-texts.com/ame/lol/lol152.htm'), ('Legend 152', '第 152 則', 'url:https://archive.sacred-texts.com/ame/lol/lol153.htm'), ('Legend 153', '第 153 則', 'url:https://archive.sacred-texts.com/ame/lol/lol154.htm'), ('Legend 154', '第 154 則', 'url:https://archive.sacred-texts.com/ame/lol/lol155.htm'), ('Legend 155', '第 155 則', 'url:https://archive.sacred-texts.com/ame/lol/lol156.htm'), ('Legend 156', '第 156 則', 'url:https://archive.sacred-texts.com/ame/lol/lol157.htm'), ('Legend 157', '第 157 則', 'url:https://archive.sacred-texts.com/ame/lol/lol158.htm'), ('Legend 158', '第 158 則', 'url:https://archive.sacred-texts.com/ame/lol/lol159.htm'), ('Legend 159', '第 159 則', 'url:https://archive.sacred-texts.com/ame/lol/lol160.htm'), ('Legend 160', '第 160 則', 'url:https://archive.sacred-texts.com/ame/lol/lol161.htm'), ('Legend 161', '第 161 則', 'url:https://archive.sacred-texts.com/ame/lol/lol162.htm'), ('Legend 162', '第 162 則', 'url:https://archive.sacred-texts.com/ame/lol/lol163.htm'), ('Legend 163', '第 163 則', 'url:https://archive.sacred-texts.com/ame/lol/lol164.htm'), ('Legend 164', '第 164 則', 'url:https://archive.sacred-texts.com/ame/lol/lol165.htm'), ('Legend 165', '第 165 則', 'url:https://archive.sacred-texts.com/ame/lol/lol166.htm'), ('Legend 166', '第 166 則', 'url:https://archive.sacred-texts.com/ame/lol/lol167.htm'), ('Legend 167', '第 167 則', 'url:https://archive.sacred-texts.com/ame/lol/lol168.htm'), ('Legend 168', '第 168 則', 'url:https://archive.sacred-texts.com/ame/lol/lol169.htm'), ('Legend 169', '第 169 則', 'url:https://archive.sacred-texts.com/ame/lol/lol170.htm'), ('Legend 170', '第 170 則', 'url:https://archive.sacred-texts.com/ame/lol/lol171.htm'), ('Legend 171', '第 171 則', 'url:https://archive.sacred-texts.com/ame/lol/lol172.htm'), ('Legend 172', '第 172 則', 'url:https://archive.sacred-texts.com/ame/lol/lol173.htm'), ('Legend 173', '第 173 則', 'url:https://archive.sacred-texts.com/ame/lol/lol174.htm'), ('Legend 174', '第 174 則', 'url:https://archive.sacred-texts.com/ame/lol/lol175.htm'), ('Legend 175', '第 175 則', 'url:https://archive.sacred-texts.com/ame/lol/lol176.htm'), ('Legend 176', '第 176 則', 'url:https://archive.sacred-texts.com/ame/lol/lol177.htm'), ('Legend 177', '第 177 則', 'url:https://archive.sacred-texts.com/ame/lol/lol178.htm'), ('Legend 178', '第 178 則', 'url:https://archive.sacred-texts.com/ame/lol/lol179.htm'), ('Legend 179', '第 179 則', 'url:https://archive.sacred-texts.com/ame/lol/lol180.htm'), ('Legend 180', '第 180 則', 'url:https://archive.sacred-texts.com/ame/lol/lol181.htm'), ('Legend 181', '第 181 則', 'url:https://archive.sacred-texts.com/ame/lol/lol182.htm'), ('Legend 182', '第 182 則', 'url:https://archive.sacred-texts.com/ame/lol/lol183.htm'), ('Legend 183', '第 183 則', 'url:https://archive.sacred-texts.com/ame/lol/lol184.htm'), ('Legend 184', '第 184 則', 'url:https://archive.sacred-texts.com/ame/lol/lol185.htm'), ('Legend 185', '第 185 則', 'url:https://archive.sacred-texts.com/ame/lol/lol186.htm'), ('Legend 186', '第 186 則', 'url:https://archive.sacred-texts.com/ame/lol/lol187.htm'), ('Legend 187', '第 187 則', 'url:https://archive.sacred-texts.com/ame/lol/lol188.htm'), ('Legend 188', '第 188 則', 'url:https://archive.sacred-texts.com/ame/lol/lol189.htm'), ('Legend 189', '第 189 則', 'url:https://archive.sacred-texts.com/ame/lol/lol190.htm'), ('Legend 190', '第 190 則', 'url:https://archive.sacred-texts.com/ame/lol/lol191.htm'), ('Legend 191', '第 191 則', 'url:https://archive.sacred-texts.com/ame/lol/lol192.htm'), ('Legend 192', '第 192 則', 'url:https://archive.sacred-texts.com/ame/lol/lol193.htm'), ('Legend 193', '第 193 則', 'url:https://archive.sacred-texts.com/ame/lol/lol194.htm'), ('Legend 194', '第 194 則', 'url:https://archive.sacred-texts.com/ame/lol/lol195.htm'), ('Legend 195', '第 195 則', 'url:https://archive.sacred-texts.com/ame/lol/lol196.htm'), ('Legend 196', '第 196 則', 'url:https://archive.sacred-texts.com/ame/lol/lol197.htm'), ('Legend 197', '第 197 則', 'url:https://archive.sacred-texts.com/ame/lol/lol198.htm'), ('Legend 198', '第 198 則', 'url:https://archive.sacred-texts.com/ame/lol/lol199.htm'), ('Legend 199', '第 199 則', 'url:https://archive.sacred-texts.com/ame/lol/lol200.htm'), ('Legend 200', '第 200 則', 'url:https://archive.sacred-texts.com/ame/lol/lol201.htm'), ('Legend 201', '第 201 則', 'url:https://archive.sacred-texts.com/ame/lol/lol202.htm'), ('Legend 202', '第 202 則', 'url:https://archive.sacred-texts.com/ame/lol/lol203.htm'), ('Legend 203', '第 203 則', 'url:https://archive.sacred-texts.com/ame/lol/lol204.htm'), ('Legend 204', '第 204 則', 'url:https://archive.sacred-texts.com/ame/lol/lol205.htm'), ('Legend 205', '第 205 則', 'url:https://archive.sacred-texts.com/ame/lol/lol206.htm'), ('Legend 206', '第 206 則', 'url:https://archive.sacred-texts.com/ame/lol/lol207.htm'), ('Legend 207', '第 207 則', 'url:https://archive.sacred-texts.com/ame/lol/lol208.htm'), ('Legend 208', '第 208 則', 'url:https://archive.sacred-texts.com/ame/lol/lol209.htm'), ('Legend 209', '第 209 則', 'url:https://archive.sacred-texts.com/ame/lol/lol210.htm'), ('Legend 210', '第 210 則', 'url:https://archive.sacred-texts.com/ame/lol/lol211.htm'), ('Legend 211', '第 211 則', 'url:https://archive.sacred-texts.com/ame/lol/lol212.htm'), ('Legend 212', '第 212 則', 'url:https://archive.sacred-texts.com/ame/lol/lol213.htm'), ('Legend 213', '第 213 則', 'url:https://archive.sacred-texts.com/ame/lol/lol214.htm'), ('Legend 214', '第 214 則', 'url:https://archive.sacred-texts.com/ame/lol/lol215.htm'), ('Legend 215', '第 215 則', 'url:https://archive.sacred-texts.com/ame/lol/lol216.htm'), ('Legend 216', '第 216 則', 'url:https://archive.sacred-texts.com/ame/lol/lol217.htm'), ('Legend 217', '第 217 則', 'url:https://archive.sacred-texts.com/ame/lol/lol218.htm'), ('Legend 218', '第 218 則', 'url:https://archive.sacred-texts.com/ame/lol/lol219.htm'), ('Legend 219', '第 219 則', 'url:https://archive.sacred-texts.com/ame/lol/lol220.htm'), ('Legend 220', '第 220 則', 'url:https://archive.sacred-texts.com/ame/lol/lol221.htm'), ('Legend 221', '第 221 則', 'url:https://archive.sacred-texts.com/ame/lol/lol222.htm'), ('Legend 222', '第 222 則', 'url:https://archive.sacred-texts.com/ame/lol/lol223.htm'), ('Legend 223', '第 223 則', 'url:https://archive.sacred-texts.com/ame/lol/lol224.htm'), ('Legend 224', '第 224 則', 'url:https://archive.sacred-texts.com/ame/lol/lol225.htm'), ('Legend 225', '第 225 則', 'url:https://archive.sacred-texts.com/ame/lol/lol226.htm'), ('Legend 226', '第 226 則', 'url:https://archive.sacred-texts.com/ame/lol/lol227.htm'), ('Legend 227', '第 227 則', 'url:https://archive.sacred-texts.com/ame/lol/lol228.htm'), ('Legend 228', '第 228 則', 'url:https://archive.sacred-texts.com/ame/lol/lol229.htm'), ('Legend 229', '第 229 則', 'url:https://archive.sacred-texts.com/ame/lol/lol230.htm'), ('Legend 230', '第 230 則', 'url:https://archive.sacred-texts.com/ame/lol/lol231.htm'), ('Legend 231', '第 231 則', 'url:https://archive.sacred-texts.com/ame/lol/lol232.htm'), ('Legend 232', '第 232 則', 'url:https://archive.sacred-texts.com/ame/lol/lol233.htm'), ('Legend 233', '第 233 則', 'url:https://archive.sacred-texts.com/ame/lol/lol234.htm'), ('Legend 234', '第 234 則', 'url:https://archive.sacred-texts.com/ame/lol/lol235.htm'), ('Legend 235', '第 235 則', 'url:https://archive.sacred-texts.com/ame/lol/lol236.htm'), ('Legend 236', '第 236 則', 'url:https://archive.sacred-texts.com/ame/lol/lol237.htm'), ('Legend 237', '第 237 則', 'url:https://archive.sacred-texts.com/ame/lol/lol238.htm'), ('Legend 238', '第 238 則', 'url:https://archive.sacred-texts.com/ame/lol/lol239.htm'), ('Legend 239', '第 239 則', 'url:https://archive.sacred-texts.com/ame/lol/lol240.htm'), ('Legend 240', '第 240 則', 'url:https://archive.sacred-texts.com/ame/lol/lol241.htm'), ('Legend 241', '第 241 則', 'url:https://archive.sacred-texts.com/ame/lol/lol242.htm'), ('Legend 242', '第 242 則', 'url:https://archive.sacred-texts.com/ame/lol/lol243.htm'), ('Legend 243', '第 243 則', 'url:https://archive.sacred-texts.com/ame/lol/lol244.htm'), ('Legend 244', '第 244 則', 'url:https://archive.sacred-texts.com/ame/lol/lol245.htm'), ('Legend 245', '第 245 則', 'url:https://archive.sacred-texts.com/ame/lol/lol246.htm'), ('Legend 246', '第 246 則', 'url:https://archive.sacred-texts.com/ame/lol/lol247.htm'), ('Legend 247', '第 247 則', 'url:https://archive.sacred-texts.com/ame/lol/lol248.htm'), ('Legend 248', '第 248 則', 'url:https://archive.sacred-texts.com/ame/lol/lol249.htm'), ('Legend 249', '第 249 則', 'url:https://archive.sacred-texts.com/ame/lol/lol250.htm'), ('Legend 250', '第 250 則', 'url:https://archive.sacred-texts.com/ame/lol/lol251.htm'), ('Legend 251', '第 251 則', 'url:https://archive.sacred-texts.com/ame/lol/lol252.htm'), ('Legend 252', '第 252 則', 'url:https://archive.sacred-texts.com/ame/lol/lol253.htm'), ('Legend 253', '第 253 則', 'url:https://archive.sacred-texts.com/ame/lol/lol254.htm'), ('Legend 254', '第 254 則', 'url:https://archive.sacred-texts.com/ame/lol/lol255.htm'), ('Legend 255', '第 255 則', 'url:https://archive.sacred-texts.com/ame/lol/lol256.htm'), ('Legend 256', '第 256 則', 'url:https://archive.sacred-texts.com/ame/lol/lol257.htm'), ('Legend 257', '第 257 則', 'url:https://archive.sacred-texts.com/ame/lol/lol258.htm'), ('Legend 258', '第 258 則', 'url:https://archive.sacred-texts.com/ame/lol/lol259.htm'), ('Legend 259', '第 259 則', 'url:https://archive.sacred-texts.com/ame/lol/lol260.htm'), ('Legend 260', '第 260 則', 'url:https://archive.sacred-texts.com/ame/lol/lol261.htm'), ('Legend 261', '第 261 則', 'url:https://archive.sacred-texts.com/ame/lol/lol262.htm'), ('Legend 262', '第 262 則', 'url:https://archive.sacred-texts.com/ame/lol/lol263.htm'), ('Legend 263', '第 263 則', 'url:https://archive.sacred-texts.com/ame/lol/lol264.htm'), ('Legend 264', '第 264 則', 'url:https://archive.sacred-texts.com/ame/lol/lol265.htm'), ('Legend 265', '第 265 則', 'url:https://archive.sacred-texts.com/ame/lol/lol266.htm')],
    'seneca-myths': [('Myth 1', '第 1 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim02.htm'), ('Myth 2', '第 2 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim03.htm'), ('Myth 3', '第 3 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim04.htm'), ('Myth 4', '第 4 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim05.htm'), ('Myth 5', '第 5 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim06.htm'), ('Myth 6', '第 6 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim07.htm'), ('Myth 7', '第 7 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim08.htm'), ('Myth 8', '第 8 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim09.htm'), ('Myth 9', '第 9 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim10.htm'), ('Myth 10', '第 10 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim11.htm'), ('Myth 11', '第 11 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim12.htm'), ('Myth 12', '第 12 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim13.htm'), ('Myth 13', '第 13 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim14.htm'), ('Myth 14', '第 14 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim15.htm'), ('Myth 15', '第 15 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim16.htm'), ('Myth 16', '第 16 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim17.htm'), ('Myth 17', '第 17 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim18.htm'), ('Myth 18', '第 18 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim19.htm'), ('Myth 19', '第 19 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim20.htm'), ('Myth 20', '第 20 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim21.htm'), ('Myth 21', '第 21 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim22.htm'), ('Myth 22', '第 22 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim23.htm'), ('Myth 23', '第 23 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim24.htm'), ('Myth 24', '第 24 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim25.htm'), ('Myth 25', '第 25 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim26.htm'), ('Myth 26', '第 26 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim27.htm'), ('Myth 27', '第 27 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim28.htm'), ('Myth 28', '第 28 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim29.htm'), ('Myth 29', '第 29 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim30.htm'), ('Myth 30', '第 30 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim31.htm'), ('Myth 31', '第 31 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim32.htm'), ('Myth 32', '第 32 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim33.htm'), ('Myth 33', '第 33 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim34.htm'), ('Myth 34', '第 34 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim35.htm'), ('Myth 35', '第 35 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim36.htm'), ('Myth 36', '第 36 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim37.htm'), ('Myth 37', '第 37 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim38.htm'), ('Myth 38', '第 38 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim39.htm'), ('Myth 39', '第 39 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim40.htm'), ('Myth 40', '第 40 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim41.htm'), ('Myth 41', '第 41 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim42.htm'), ('Myth 42', '第 42 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim43.htm'), ('Myth 43', '第 43 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim44.htm'), ('Myth 44', '第 44 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim45.htm'), ('Myth 45', '第 45 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim46.htm'), ('Myth 46', '第 46 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim47.htm'), ('Myth 47', '第 47 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim48.htm'), ('Myth 48', '第 48 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim49.htm'), ('Myth 49', '第 49 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim50.htm'), ('Myth 50', '第 50 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim51.htm'), ('Myth 51', '第 51 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim52.htm'), ('Myth 52', '第 52 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim53.htm'), ('Myth 53', '第 53 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim54.htm'), ('Myth 54', '第 54 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim55.htm'), ('Myth 55', '第 55 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim56.htm'), ('Myth 56', '第 56 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim57.htm'), ('Myth 57', '第 57 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim58.htm'), ('Myth 58', '第 58 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim59.htm'), ('Myth 59', '第 59 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim60.htm'), ('Myth 60', '第 60 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim61.htm'), ('Myth 61', '第 61 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim62.htm'), ('Myth 62', '第 62 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim63.htm'), ('Myth 63', '第 63 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim64.htm'), ('Myth 64', '第 64 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim65.htm'), ('Myth 65', '第 65 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim66.htm'), ('Myth 66', '第 66 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim67.htm'), ('Myth 67', '第 67 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim68.htm'), ('Myth 68', '第 68 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim69.htm'), ('Myth 69', '第 69 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim70.htm'), ('Myth 70', '第 70 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim71.htm'), ('Myth 71', '第 71 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim72.htm'), ('Myth 72', '第 72 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim73.htm'), ('Myth 73', '第 73 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim74.htm'), ('Myth 74', '第 74 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim75.htm'), ('Myth 75', '第 75 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim76.htm'), ('Myth 76', '第 76 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim77.htm'), ('Myth 77', '第 77 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim78.htm'), ('Myth 78', '第 78 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim79.htm'), ('Myth 79', '第 79 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim80.htm'), ('Myth 80', '第 80 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim81.htm'), ('Myth 81', '第 81 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim82.htm'), ('Myth 82', '第 82 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim83.htm'), ('Myth 83', '第 83 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim84.htm'), ('Myth 84', '第 84 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim85.htm'), ('Myth 85', '第 85 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim86.htm'), ('Myth 86', '第 86 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim87.htm'), ('Myth 87', '第 87 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim88.htm'), ('Myth 88', '第 88 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim89.htm'), ('Myth 89', '第 89 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim90.htm'), ('Myth 90', '第 90 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim91.htm'), ('Myth 91', '第 91 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim92.htm'), ('Myth 92', '第 92 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim93.htm'), ('Myth 93', '第 93 則', 'url:https://archive.sacred-texts.com/nam/iro/sim/sim94.htm')],
    'navajo-gambler': [('The Gambler', '賭徒', 'url:https://archive.sacred-texts.com/nam/nav/gambler.htm')],
    'navajo-edwardy': [('The Navajo Indians', '納瓦霍人', 'url:https://archive.sacred-texts.com/nam/nav/edwardly.htm')],
    'cherokee-myths': [('Section 1', '第 1 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc001.htm'), ('Section 2', '第 2 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc002.htm'), ('Section 3', '第 3 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc003.htm'), ('Section 4', '第 4 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc004.htm'), ('Section 5', '第 5 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc005.htm'), ('Section 6', '第 6 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc006.htm'), ('Section 7', '第 7 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc007.htm'), ('Section 8', '第 8 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc008.htm'), ('Section 9', '第 9 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc009.htm'), ('Section 10', '第 10 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc010.htm'), ('Section 11', '第 11 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc011.htm'), ('Section 12', '第 12 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc012.htm'), ('Section 13', '第 13 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc013.htm'), ('Section 14', '第 14 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc014.htm'), ('Section 15', '第 15 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc015.htm'), ('Section 16', '第 16 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc016.htm'), ('Section 17', '第 17 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc017.htm'), ('Section 18', '第 18 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc018.htm'), ('Section 19', '第 19 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc019.htm'), ('Section 20', '第 20 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc020.htm'), ('Section 21', '第 21 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc021.htm'), ('Section 22', '第 22 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc022.htm'), ('Section 23', '第 23 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc023.htm'), ('Section 24', '第 24 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc024.htm'), ('Section 25', '第 25 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc025.htm'), ('Section 26', '第 26 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc026.htm'), ('Section 27', '第 27 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc027.htm'), ('Section 28', '第 28 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc028.htm'), ('Section 29', '第 29 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc029.htm'), ('Section 30', '第 30 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc030.htm'), ('Section 31', '第 31 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc031.htm'), ('Section 32', '第 32 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc032.htm'), ('Section 33', '第 33 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc033.htm'), ('Section 34', '第 34 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc034.htm'), ('Section 35', '第 35 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc035.htm'), ('Section 36', '第 36 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc036.htm'), ('Section 37', '第 37 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc037.htm'), ('Section 38', '第 38 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc038.htm'), ('Section 39', '第 39 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc039.htm'), ('Section 40', '第 40 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc040.htm'), ('Section 41', '第 41 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc041.htm'), ('Section 42', '第 42 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc042.htm'), ('Section 43', '第 43 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc043.htm'), ('Section 44', '第 44 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc044.htm'), ('Section 45', '第 45 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc045.htm'), ('Section 46', '第 46 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc046.htm'), ('Section 47', '第 47 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc047.htm'), ('Section 48', '第 48 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc048.htm'), ('Section 49', '第 49 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc049.htm'), ('Section 50', '第 50 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc050.htm'), ('Section 51', '第 51 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc051.htm'), ('Section 52', '第 52 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc052.htm'), ('Section 53', '第 53 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc053.htm'), ('Section 54', '第 54 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc054.htm'), ('Section 55', '第 55 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc055.htm'), ('Section 56', '第 56 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc056.htm'), ('Section 57', '第 57 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc057.htm'), ('Section 58', '第 58 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc058.htm'), ('Section 59', '第 59 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc059.htm'), ('Section 60', '第 60 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc060.htm'), ('Section 61', '第 61 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc061.htm'), ('Section 62', '第 62 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc062.htm'), ('Section 63', '第 63 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc063.htm'), ('Section 64', '第 64 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc064.htm'), ('Section 65', '第 65 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc065.htm'), ('Section 66', '第 66 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc066.htm'), ('Section 67', '第 67 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc067.htm'), ('Section 68', '第 68 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc068.htm'), ('Section 69', '第 69 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc069.htm'), ('Section 70', '第 70 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc070.htm'), ('Section 71', '第 71 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc071.htm'), ('Section 72', '第 72 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc072.htm'), ('Section 73', '第 73 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc073.htm'), ('Section 74', '第 74 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc074.htm'), ('Section 75', '第 75 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc075.htm'), ('Section 76', '第 76 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc076.htm'), ('Section 77', '第 77 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc077.htm'), ('Section 78', '第 78 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc078.htm'), ('Section 79', '第 79 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc079.htm'), ('Section 80', '第 80 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc080.htm'), ('Section 81', '第 81 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc081.htm'), ('Section 82', '第 82 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc082.htm'), ('Section 83', '第 83 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc083.htm'), ('Section 84', '第 84 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc084.htm'), ('Section 85', '第 85 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc085.htm'), ('Section 86', '第 86 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc086.htm'), ('Section 87', '第 87 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc087.htm'), ('Section 88', '第 88 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc088.htm'), ('Section 89', '第 89 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc089.htm'), ('Section 90', '第 90 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc090.htm'), ('Section 91', '第 91 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc091.htm'), ('Section 92', '第 92 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc092.htm'), ('Section 93', '第 93 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc093.htm'), ('Section 94', '第 94 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc094.htm'), ('Section 95', '第 95 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc095.htm'), ('Section 96', '第 96 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc096.htm'), ('Section 97', '第 97 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc097.htm'), ('Section 98', '第 98 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc098.htm'), ('Section 99', '第 99 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc099.htm'), ('Section 100', '第 100 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc100.htm'), ('Section 101', '第 101 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc101.htm'), ('Section 102', '第 102 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc102.htm'), ('Section 103', '第 103 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc103.htm'), ('Section 104', '第 104 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc104.htm'), ('Section 105', '第 105 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc105.htm'), ('Section 106', '第 106 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc106.htm'), ('Section 107', '第 107 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc107.htm'), ('Section 108', '第 108 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc108.htm'), ('Section 109', '第 109 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc109.htm'), ('Section 110', '第 110 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc110.htm'), ('Section 111', '第 111 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc111.htm'), ('Section 112', '第 112 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc112.htm'), ('Section 113', '第 113 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc113.htm'), ('Section 114', '第 114 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc114.htm'), ('Section 115', '第 115 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc115.htm'), ('Section 116', '第 116 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc116.htm'), ('Section 117', '第 117 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc117.htm'), ('Section 118', '第 118 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc118.htm'), ('Section 119', '第 119 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc119.htm'), ('Section 120', '第 120 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc120.htm'), ('Section 121', '第 121 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc121.htm'), ('Section 122', '第 122 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc122.htm'), ('Section 123', '第 123 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc123.htm'), ('Section 124', '第 124 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc124.htm'), ('Section 125', '第 125 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc125.htm'), ('Section 126', '第 126 節', 'url:https://archive.sacred-texts.com/nam/cher/motc/motc126.htm')],
    'zuni-folk': [('Tale 1', '第 1 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft03.htm'), ('Tale 2', '第 2 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft04.htm'), ('Tale 3', '第 3 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft05.htm'), ('Tale 4', '第 4 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft06.htm'), ('Tale 5', '第 5 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft07.htm'), ('Tale 6', '第 6 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft08.htm'), ('Tale 7', '第 7 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft09.htm'), ('Tale 8', '第 8 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft10.htm'), ('Tale 9', '第 9 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft11.htm'), ('Tale 10', '第 10 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft12.htm'), ('Tale 11', '第 11 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft13.htm'), ('Tale 12', '第 12 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft14.htm'), ('Tale 13', '第 13 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft15.htm'), ('Tale 14', '第 14 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft16.htm'), ('Tale 15', '第 15 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft17.htm'), ('Tale 16', '第 16 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft18.htm'), ('Tale 17', '第 17 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft19.htm'), ('Tale 18', '第 18 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft20.htm'), ('Tale 19', '第 19 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft21.htm'), ('Tale 20', '第 20 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft22.htm'), ('Tale 21', '第 21 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft23.htm'), ('Tale 22', '第 22 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft24.htm'), ('Tale 23', '第 23 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft25.htm'), ('Tale 24', '第 24 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft26.htm'), ('Tale 25', '第 25 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft27.htm'), ('Tale 26', '第 26 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft28.htm'), ('Tale 27', '第 27 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft29.htm'), ('Tale 28', '第 28 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft30.htm'), ('Tale 29', '第 29 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft31.htm'), ('Tale 30', '第 30 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft32.htm'), ('Tale 31', '第 31 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft33.htm'), ('Tale 32', '第 32 篇', 'url:https://archive.sacred-texts.com/nam/zuni/zft/zft34.htm')],
    'hopi-traditions': [('Tale 1', '第 1 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth002.htm'), ('Tale 2', '第 2 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth003.htm'), ('Tale 3', '第 3 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth004.htm'), ('Tale 4', '第 4 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth005.htm'), ('Tale 5', '第 5 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth006.htm'), ('Tale 6', '第 6 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth007.htm'), ('Tale 7', '第 7 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth008.htm'), ('Tale 8', '第 8 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth009.htm'), ('Tale 9', '第 9 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth010.htm'), ('Tale 10', '第 10 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth011.htm'), ('Tale 11', '第 11 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth012.htm'), ('Tale 12', '第 12 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth013.htm'), ('Tale 13', '第 13 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth014.htm'), ('Tale 14', '第 14 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth015.htm'), ('Tale 15', '第 15 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth016.htm'), ('Tale 16', '第 16 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth017.htm'), ('Tale 17', '第 17 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth018.htm'), ('Tale 18', '第 18 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth019.htm'), ('Tale 19', '第 19 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth020.htm'), ('Tale 20', '第 20 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth021.htm'), ('Tale 21', '第 21 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth022.htm'), ('Tale 22', '第 22 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth023.htm'), ('Tale 23', '第 23 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth024.htm'), ('Tale 24', '第 24 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth025.htm'), ('Tale 25', '第 25 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth026.htm'), ('Tale 26', '第 26 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth027.htm'), ('Tale 27', '第 27 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth028.htm'), ('Tale 28', '第 28 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth029.htm'), ('Tale 29', '第 29 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth030.htm'), ('Tale 30', '第 30 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth031.htm'), ('Tale 31', '第 31 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth032.htm'), ('Tale 32', '第 32 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth033.htm'), ('Tale 33', '第 33 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth034.htm'), ('Tale 34', '第 34 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth035.htm'), ('Tale 35', '第 35 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth036.htm'), ('Tale 36', '第 36 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth037.htm'), ('Tale 37', '第 37 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth038.htm'), ('Tale 38', '第 38 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth039.htm'), ('Tale 39', '第 39 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth040.htm'), ('Tale 40', '第 40 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth041.htm'), ('Tale 41', '第 41 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth042.htm'), ('Tale 42', '第 42 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth043.htm'), ('Tale 43', '第 43 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth044.htm'), ('Tale 44', '第 44 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth045.htm'), ('Tale 45', '第 45 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth046.htm'), ('Tale 46', '第 46 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth047.htm'), ('Tale 47', '第 47 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth048.htm'), ('Tale 48', '第 48 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth049.htm'), ('Tale 49', '第 49 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth050.htm'), ('Tale 50', '第 50 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth051.htm'), ('Tale 51', '第 51 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth052.htm'), ('Tale 52', '第 52 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth053.htm'), ('Tale 53', '第 53 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth054.htm'), ('Tale 54', '第 54 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth055.htm'), ('Tale 55', '第 55 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth056.htm'), ('Tale 56', '第 56 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth057.htm'), ('Tale 57', '第 57 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth058.htm'), ('Tale 58', '第 58 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth059.htm'), ('Tale 59', '第 59 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth060.htm'), ('Tale 60', '第 60 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth061.htm'), ('Tale 61', '第 61 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth062.htm'), ('Tale 62', '第 62 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth063.htm'), ('Tale 63', '第 63 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth064.htm'), ('Tale 64', '第 64 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth065.htm'), ('Tale 65', '第 65 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth066.htm'), ('Tale 66', '第 66 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth067.htm'), ('Tale 67', '第 67 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth068.htm'), ('Tale 68', '第 68 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth069.htm'), ('Tale 69', '第 69 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth070.htm'), ('Tale 70', '第 70 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth071.htm'), ('Tale 71', '第 71 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth072.htm'), ('Tale 72', '第 72 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth073.htm'), ('Tale 73', '第 73 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth074.htm'), ('Tale 74', '第 74 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth075.htm'), ('Tale 75', '第 75 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth076.htm'), ('Tale 76', '第 76 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth077.htm'), ('Tale 77', '第 77 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth078.htm'), ('Tale 78', '第 78 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth079.htm'), ('Tale 79', '第 79 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth080.htm'), ('Tale 80', '第 80 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth081.htm'), ('Tale 81', '第 81 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth082.htm'), ('Tale 82', '第 82 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth083.htm'), ('Tale 83', '第 83 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth084.htm'), ('Tale 84', '第 84 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth085.htm'), ('Tale 85', '第 85 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth086.htm'), ('Tale 86', '第 86 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth087.htm'), ('Tale 87', '第 87 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth088.htm'), ('Tale 88', '第 88 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth089.htm'), ('Tale 89', '第 89 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth090.htm'), ('Tale 90', '第 90 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth091.htm'), ('Tale 91', '第 91 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth092.htm'), ('Tale 92', '第 92 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth093.htm'), ('Tale 93', '第 93 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth094.htm'), ('Tale 94', '第 94 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth095.htm'), ('Tale 95', '第 95 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth096.htm'), ('Tale 96', '第 96 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth097.htm'), ('Tale 97', '第 97 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth098.htm'), ('Tale 98', '第 98 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth099.htm'), ('Tale 99', '第 99 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth100.htm'), ('Tale 100', '第 100 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth101.htm'), ('Tale 101', '第 101 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth102.htm'), ('Tale 102', '第 102 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth103.htm'), ('Tale 103', '第 103 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth104.htm'), ('Tale 104', '第 104 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth105.htm'), ('Tale 105', '第 105 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth106.htm'), ('Tale 106', '第 106 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth107.htm'), ('Tale 107', '第 107 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth108.htm'), ('Tale 108', '第 108 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth109.htm'), ('Tale 109', '第 109 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth110.htm'), ('Tale 110', '第 110 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth111.htm'), ('Tale 111', '第 111 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth112.htm'), ('Tale 112', '第 112 篇', 'url:https://archive.sacred-texts.com/nam/hopi/toth/toth113.htm')],
    'path-rainbow': [('Song 1', '第 1 首', 'url:https://archive.sacred-texts.com/nam/por/por03.htm'), ('Song 2', '第 2 首', 'url:https://archive.sacred-texts.com/nam/por/por04.htm'), ('Song 3', '第 3 首', 'url:https://archive.sacred-texts.com/nam/por/por05.htm'), ('Song 4', '第 4 首', 'url:https://archive.sacred-texts.com/nam/por/por06.htm'), ('Song 5', '第 5 首', 'url:https://archive.sacred-texts.com/nam/por/por07.htm'), ('Song 6', '第 6 首', 'url:https://archive.sacred-texts.com/nam/por/por08.htm'), ('Song 7', '第 7 首', 'url:https://archive.sacred-texts.com/nam/por/por09.htm'), ('Song 8', '第 8 首', 'url:https://archive.sacred-texts.com/nam/por/por10.htm'), ('Song 9', '第 9 首', 'url:https://archive.sacred-texts.com/nam/por/por11.htm'), ('Song 10', '第 10 首', 'url:https://archive.sacred-texts.com/nam/por/por12.htm'), ('Song 11', '第 11 首', 'url:https://archive.sacred-texts.com/nam/por/por13.htm'), ('Song 12', '第 12 首', 'url:https://archive.sacred-texts.com/nam/por/por14.htm'), ('Song 13', '第 13 首', 'url:https://archive.sacred-texts.com/nam/por/por15.htm'), ('Song 14', '第 14 首', 'url:https://archive.sacred-texts.com/nam/por/por16.htm'), ('Song 15', '第 15 首', 'url:https://archive.sacred-texts.com/nam/por/por17.htm'), ('Song 16', '第 16 首', 'url:https://archive.sacred-texts.com/nam/por/por18.htm'), ('Song 17', '第 17 首', 'url:https://archive.sacred-texts.com/nam/por/por19.htm'), ('Song 18', '第 18 首', 'url:https://archive.sacred-texts.com/nam/por/por20.htm'), ('Song 19', '第 19 首', 'url:https://archive.sacred-texts.com/nam/por/por21.htm'), ('Song 20', '第 20 首', 'url:https://archive.sacred-texts.com/nam/por/por22.htm'), ('Song 21', '第 21 首', 'url:https://archive.sacred-texts.com/nam/por/por23.htm'), ('Song 22', '第 22 首', 'url:https://archive.sacred-texts.com/nam/por/por24.htm'), ('Song 23', '第 23 首', 'url:https://archive.sacred-texts.com/nam/por/por25.htm'), ('Song 24', '第 24 首', 'url:https://archive.sacred-texts.com/nam/por/por26.htm'), ('Song 25', '第 25 首', 'url:https://archive.sacred-texts.com/nam/por/por27.htm'), ('Song 26', '第 26 首', 'url:https://archive.sacred-texts.com/nam/por/por28.htm'), ('Song 27', '第 27 首', 'url:https://archive.sacred-texts.com/nam/por/por29.htm'), ('Song 28', '第 28 首', 'url:https://archive.sacred-texts.com/nam/por/por30.htm'), ('Song 29', '第 29 首', 'url:https://archive.sacred-texts.com/nam/por/por31.htm'), ('Song 30', '第 30 首', 'url:https://archive.sacred-texts.com/nam/por/por32.htm'), ('Song 31', '第 31 首', 'url:https://archive.sacred-texts.com/nam/por/por33.htm'), ('Song 32', '第 32 首', 'url:https://archive.sacred-texts.com/nam/por/por34.htm'), ('Song 33', '第 33 首', 'url:https://archive.sacred-texts.com/nam/por/por35.htm'), ('Song 34', '第 34 首', 'url:https://archive.sacred-texts.com/nam/por/por36.htm'), ('Song 35', '第 35 首', 'url:https://archive.sacred-texts.com/nam/por/por37.htm'), ('Song 36', '第 36 首', 'url:https://archive.sacred-texts.com/nam/por/por38.htm'), ('Song 37', '第 37 首', 'url:https://archive.sacred-texts.com/nam/por/por39.htm'), ('Song 38', '第 38 首', 'url:https://archive.sacred-texts.com/nam/por/por40.htm'), ('Song 39', '第 39 首', 'url:https://archive.sacred-texts.com/nam/por/por41.htm'), ('Song 40', '第 40 首', 'url:https://archive.sacred-texts.com/nam/por/por42.htm'), ('Song 41', '第 41 首', 'url:https://archive.sacred-texts.com/nam/por/por43.htm'), ('Song 42', '第 42 首', 'url:https://archive.sacred-texts.com/nam/por/por44.htm'), ('Song 43', '第 43 首', 'url:https://archive.sacred-texts.com/nam/por/por45.htm'), ('Song 44', '第 44 首', 'url:https://archive.sacred-texts.com/nam/por/por46.htm'), ('Song 45', '第 45 首', 'url:https://archive.sacred-texts.com/nam/por/por47.htm'), ('Song 46', '第 46 首', 'url:https://archive.sacred-texts.com/nam/por/por48.htm'), ('Song 47', '第 47 首', 'url:https://archive.sacred-texts.com/nam/por/por49.htm'), ('Song 48', '第 48 首', 'url:https://archive.sacred-texts.com/nam/por/por50.htm'), ('Song 49', '第 49 首', 'url:https://archive.sacred-texts.com/nam/por/por51.htm'), ('Song 50', '第 50 首', 'url:https://archive.sacred-texts.com/nam/por/por52.htm'), ('Song 51', '第 51 首', 'url:https://archive.sacred-texts.com/nam/por/por53.htm'), ('Song 52', '第 52 首', 'url:https://archive.sacred-texts.com/nam/por/por54.htm'), ('Song 53', '第 53 首', 'url:https://archive.sacred-texts.com/nam/por/por55.htm'), ('Song 54', '第 54 首', 'url:https://archive.sacred-texts.com/nam/por/por56.htm'), ('Song 55', '第 55 首', 'url:https://archive.sacred-texts.com/nam/por/por57.htm'), ('Song 56', '第 56 首', 'url:https://archive.sacred-texts.com/nam/por/por58.htm'), ('Song 57', '第 57 首', 'url:https://archive.sacred-texts.com/nam/por/por59.htm'), ('Song 58', '第 58 首', 'url:https://archive.sacred-texts.com/nam/por/por60.htm'), ('Song 59', '第 59 首', 'url:https://archive.sacred-texts.com/nam/por/por61.htm'), ('Song 60', '第 60 首', 'url:https://archive.sacred-texts.com/nam/por/por62.htm'), ('Song 61', '第 61 首', 'url:https://archive.sacred-texts.com/nam/por/por63.htm'), ('Song 62', '第 62 首', 'url:https://archive.sacred-texts.com/nam/por/por64.htm'), ('Song 63', '第 63 首', 'url:https://archive.sacred-texts.com/nam/por/por65.htm'), ('Song 64', '第 64 首', 'url:https://archive.sacred-texts.com/nam/por/por66.htm'), ('Song 65', '第 65 首', 'url:https://archive.sacred-texts.com/nam/por/por67.htm'), ('Song 66', '第 66 首', 'url:https://archive.sacred-texts.com/nam/por/por68.htm'), ('Song 67', '第 67 首', 'url:https://archive.sacred-texts.com/nam/por/por69.htm'), ('Song 68', '第 68 首', 'url:https://archive.sacred-texts.com/nam/por/por70.htm'), ('Song 69', '第 69 首', 'url:https://archive.sacred-texts.com/nam/por/por71.htm'), ('Song 70', '第 70 首', 'url:https://archive.sacred-texts.com/nam/por/por72.htm'), ('Song 71', '第 71 首', 'url:https://archive.sacred-texts.com/nam/por/por73.htm'), ('Song 72', '第 72 首', 'url:https://archive.sacred-texts.com/nam/por/por74.htm'), ('Song 73', '第 73 首', 'url:https://archive.sacred-texts.com/nam/por/por75.htm'), ('Song 74', '第 74 首', 'url:https://archive.sacred-texts.com/nam/por/por76.htm'), ('Song 75', '第 75 首', 'url:https://archive.sacred-texts.com/nam/por/por77.htm'), ('Song 76', '第 76 首', 'url:https://archive.sacred-texts.com/nam/por/por78.htm'), ('Song 77', '第 77 首', 'url:https://archive.sacred-texts.com/nam/por/por79.htm'), ('Song 78', '第 78 首', 'url:https://archive.sacred-texts.com/nam/por/por80.htm'), ('Song 79', '第 79 首', 'url:https://archive.sacred-texts.com/nam/por/por81.htm'), ('Song 80', '第 80 首', 'url:https://archive.sacred-texts.com/nam/por/por82.htm')],
    'soul-indian': [('The Soul of the Indian', '印第安人的靈魂', 'url:https://archive.sacred-texts.com/nam/eassoul.htm')],
    'indian-why': [('Indian Why Stories', '印第安「為什麼」故事', 'url:https://archive.sacred-texts.com/nam/iwhys.htm')],
    'compton-fairy': [('Tale 1', '第 1 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait04.htm'), ('Tale 2', '第 2 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait05.htm'), ('Tale 3', '第 3 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait06.htm'), ('Tale 4', '第 4 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait07.htm'), ('Tale 5', '第 5 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait08.htm'), ('Tale 6', '第 6 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait09.htm'), ('Tale 7', '第 7 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait10.htm'), ('Tale 8', '第 8 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait11.htm'), ('Tale 9', '第 9 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait12.htm'), ('Tale 10', '第 10 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait13.htm'), ('Tale 11', '第 11 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait14.htm'), ('Tale 12', '第 12 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait15.htm'), ('Tale 13', '第 13 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait16.htm'), ('Tale 14', '第 14 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait17.htm'), ('Tale 15', '第 15 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait18.htm'), ('Tale 16', '第 16 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait19.htm'), ('Tale 17', '第 17 篇', 'url:https://archive.sacred-texts.com/nam/ait/ait20.htm')],
    'mexico-peru-myths': [('Chapter 1', '第 1 章', 'url:https://archive.sacred-texts.com/nam/mmp/mmp04.htm'), ('Chapter 2', '第 2 章', 'url:https://archive.sacred-texts.com/nam/mmp/mmp05.htm'), ('Chapter 3', '第 3 章', 'url:https://archive.sacred-texts.com/nam/mmp/mmp06.htm'), ('Chapter 4', '第 4 章', 'url:https://archive.sacred-texts.com/nam/mmp/mmp07.htm'), ('Chapter 5', '第 5 章', 'url:https://archive.sacred-texts.com/nam/mmp/mmp08.htm'), ('Chapter 6', '第 6 章', 'url:https://archive.sacred-texts.com/nam/mmp/mmp09.htm'), ('Chapter 7', '第 7 章', 'url:https://archive.sacred-texts.com/nam/mmp/mmp10.htm')],
    'handsome-lake': [('Section 1', '第 1 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl002.htm'), ('Section 2', '第 2 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl003.htm'), ('Section 3', '第 3 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl004.htm'), ('Section 4', '第 4 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl005.htm'), ('Section 5', '第 5 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl006.htm'), ('Section 6', '第 6 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl007.htm'), ('Section 7', '第 7 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl008.htm'), ('Section 8', '第 8 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl009.htm'), ('Section 9', '第 9 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl010.htm'), ('Section 10', '第 10 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl011.htm'), ('Section 11', '第 11 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl012.htm'), ('Section 12', '第 12 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl013.htm'), ('Section 13', '第 13 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl014.htm'), ('Section 14', '第 14 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl015.htm'), ('Section 15', '第 15 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl016.htm'), ('Section 16', '第 16 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl017.htm'), ('Section 17', '第 17 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl018.htm'), ('Section 18', '第 18 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl019.htm'), ('Section 19', '第 19 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl020.htm'), ('Section 20', '第 20 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl021.htm'), ('Section 21', '第 21 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl022.htm'), ('Section 22', '第 22 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl023.htm'), ('Section 23', '第 23 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl024.htm'), ('Section 24', '第 24 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl025.htm'), ('Section 25', '第 25 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl026.htm'), ('Section 26', '第 26 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl027.htm'), ('Section 27', '第 27 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl028.htm'), ('Section 28', '第 28 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl029.htm'), ('Section 29', '第 29 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl030.htm'), ('Section 30', '第 30 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl031.htm'), ('Section 31', '第 31 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl032.htm'), ('Section 32', '第 32 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl033.htm'), ('Section 33', '第 33 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl034.htm'), ('Section 34', '第 34 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl035.htm'), ('Section 35', '第 35 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl036.htm'), ('Section 36', '第 36 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl037.htm'), ('Section 37', '第 37 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl038.htm'), ('Section 38', '第 38 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl039.htm'), ('Section 39', '第 39 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl040.htm'), ('Section 40', '第 40 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl041.htm'), ('Section 41', '第 41 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl042.htm'), ('Section 42', '第 42 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl043.htm'), ('Section 43', '第 43 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl044.htm'), ('Section 44', '第 44 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl045.htm'), ('Section 45', '第 45 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl046.htm'), ('Section 46', '第 46 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl047.htm'), ('Section 47', '第 47 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl048.htm'), ('Section 48', '第 48 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl049.htm'), ('Section 49', '第 49 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl050.htm'), ('Section 50', '第 50 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl051.htm'), ('Section 51', '第 51 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl052.htm'), ('Section 52', '第 52 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl053.htm'), ('Section 53', '第 53 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl054.htm'), ('Section 54', '第 54 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl055.htm'), ('Section 55', '第 55 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl056.htm'), ('Section 56', '第 56 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl057.htm'), ('Section 57', '第 57 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl058.htm'), ('Section 58', '第 58 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl059.htm'), ('Section 59', '第 59 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl060.htm'), ('Section 60', '第 60 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl061.htm'), ('Section 61', '第 61 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl062.htm'), ('Section 62', '第 62 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl063.htm'), ('Section 63', '第 63 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl064.htm'), ('Section 64', '第 64 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl065.htm'), ('Section 65', '第 65 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl066.htm'), ('Section 66', '第 66 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl067.htm'), ('Section 67', '第 67 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl068.htm'), ('Section 68', '第 68 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl069.htm'), ('Section 69', '第 69 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl070.htm'), ('Section 70', '第 70 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl071.htm'), ('Section 71', '第 71 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl072.htm'), ('Section 72', '第 72 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl073.htm'), ('Section 73', '第 73 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl074.htm'), ('Section 74', '第 74 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl075.htm'), ('Section 75', '第 75 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl076.htm'), ('Section 76', '第 76 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl077.htm'), ('Section 77', '第 77 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl078.htm'), ('Section 78', '第 78 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl079.htm'), ('Section 79', '第 79 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl080.htm'), ('Section 80', '第 80 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl081.htm'), ('Section 81', '第 81 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl082.htm'), ('Section 82', '第 82 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl083.htm'), ('Section 83', '第 83 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl084.htm'), ('Section 84', '第 84 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl085.htm'), ('Section 85', '第 85 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl086.htm'), ('Section 86', '第 86 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl087.htm'), ('Section 87', '第 87 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl088.htm'), ('Section 88', '第 88 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl089.htm'), ('Section 89', '第 89 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl090.htm'), ('Section 90', '第 90 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl091.htm'), ('Section 91', '第 91 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl092.htm'), ('Section 92', '第 92 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl093.htm'), ('Section 93', '第 93 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl094.htm'), ('Section 94', '第 94 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl095.htm'), ('Section 95', '第 95 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl096.htm'), ('Section 96', '第 96 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl097.htm'), ('Section 97', '第 97 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl098.htm'), ('Section 98', '第 98 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl099.htm'), ('Section 99', '第 99 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl100.htm'), ('Section 100', '第 100 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl101.htm'), ('Section 101', '第 101 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl102.htm'), ('Section 102', '第 102 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl103.htm'), ('Section 103', '第 103 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl104.htm'), ('Section 104', '第 104 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl105.htm'), ('Section 105', '第 105 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl106.htm'), ('Section 106', '第 106 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl107.htm'), ('Section 107', '第 107 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl108.htm'), ('Section 108', '第 108 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl109.htm'), ('Section 109', '第 109 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl110.htm'), ('Section 110', '第 110 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl111.htm'), ('Section 111', '第 111 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl112.htm'), ('Section 112', '第 112 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl113.htm'), ('Section 113', '第 113 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl114.htm'), ('Section 114', '第 114 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl115.htm'), ('Section 115', '第 115 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl116.htm'), ('Section 116', '第 116 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl117.htm'), ('Section 117', '第 117 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl118.htm'), ('Section 118', '第 118 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl119.htm'), ('Section 119', '第 119 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl120.htm'), ('Section 120', '第 120 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl121.htm'), ('Section 121', '第 121 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl122.htm'), ('Section 122', '第 122 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl123.htm'), ('Section 123', '第 123 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl124.htm'), ('Section 124', '第 124 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl125.htm'), ('Section 125', '第 125 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl126.htm'), ('Section 126', '第 126 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl127.htm'), ('Section 127', '第 127 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl128.htm'), ('Section 128', '第 128 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl129.htm'), ('Section 129', '第 129 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl130.htm'), ('Section 130', '第 130 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl131.htm'), ('Section 131', '第 131 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl132.htm'), ('Section 132', '第 132 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl133.htm'), ('Section 133', '第 133 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl134.htm'), ('Section 134', '第 134 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl135.htm'), ('Section 135', '第 135 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl136.htm'), ('Section 136', '第 136 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl137.htm'), ('Section 137', '第 137 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl138.htm'), ('Section 138', '第 138 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl139.htm'), ('Section 139', '第 139 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl140.htm'), ('Section 140', '第 140 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl141.htm'), ('Section 141', '第 141 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl142.htm'), ('Section 142', '第 142 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl143.htm'), ('Section 143', '第 143 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl144.htm'), ('Section 144', '第 144 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl145.htm'), ('Section 145', '第 145 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl146.htm'), ('Section 146', '第 146 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl147.htm'), ('Section 147', '第 147 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl148.htm'), ('Section 148', '第 148 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl149.htm'), ('Section 149', '第 149 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl150.htm'), ('Section 150', '第 150 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl151.htm'), ('Section 151', '第 151 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl152.htm'), ('Section 152', '第 152 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl153.htm'), ('Section 153', '第 153 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl154.htm'), ('Section 154', '第 154 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl155.htm'), ('Section 155', '第 155 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl156.htm'), ('Section 156', '第 156 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl157.htm'), ('Section 157', '第 157 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl158.htm'), ('Section 158', '第 158 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl159.htm'), ('Section 159', '第 159 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl160.htm'), ('Section 160', '第 160 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl161.htm'), ('Section 161', '第 161 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl162.htm'), ('Section 162', '第 162 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl163.htm'), ('Section 163', '第 163 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl164.htm'), ('Section 164', '第 164 節', 'url:https://archive.sacred-texts.com/nam/iro/parker/cohl165.htm')],
    'mountain-chant': [('Part 1', '第 1 部分', 'url:https://archive.sacred-texts.com/nam/nav/tmc/tmc01.htm'), ('Part 2', '第 2 部分', 'url:https://archive.sacred-texts.com/nam/nav/tmc/tmc02.htm'), ('Part 3', '第 3 部分', 'url:https://archive.sacred-texts.com/nam/nav/tmc/tmc03.htm'), ('Part 4', '第 4 部分', 'url:https://archive.sacred-texts.com/nam/nav/tmc/tmc04.htm'), ('Part 5', '第 5 部分', 'url:https://archive.sacred-texts.com/nam/nav/tmc/tmc05.htm'), ('Part 6', '第 6 部分', 'url:https://archive.sacred-texts.com/nam/nav/tmc/tmc06.htm'), ('Part 7', '第 7 部分', 'url:https://archive.sacred-texts.com/nam/nav/tmc/tmc07.htm')],
    'navaho-myths': [('Part 1', '第 1 部分', 'url:https://archive.sacred-texts.com/nam/nav/nmps/nmps03.htm'), ('Part 2', '第 2 部分', 'url:https://archive.sacred-texts.com/nam/nav/nmps/nmps04.htm'), ('Part 3', '第 3 部分', 'url:https://archive.sacred-texts.com/nam/nav/nmps/nmps05.htm'), ('Part 4', '第 4 部分', 'url:https://archive.sacred-texts.com/nam/nav/nmps/nmps06.htm'), ('Part 5', '第 5 部分', 'url:https://archive.sacred-texts.com/nam/nav/nmps/nmps07.htm'), ('Part 6', '第 6 部分', 'url:https://archive.sacred-texts.com/nam/nav/nmps/nmps08.htm')],
    'inca-rites': [('Introduction', '導論', 'url:https://archive.sacred-texts.com/nam/inca/rly/rly02.htm'), ('The Fables and Rites of the Yncas', '印加的神話與祭典', 'url:https://archive.sacred-texts.com/nam/inca/rly/rly1.htm'), ('An Account of the Antiquities of Peru', '祕魯古代紀事', 'url:https://archive.sacred-texts.com/nam/inca/rly/rly2.htm'), ('A Narrative of the Errors, False Gods, and Other Superstitions', '迷信與假神記', 'url:https://archive.sacred-texts.com/nam/inca/rly/rly3.htm'), ('Report by Polo de Ondegardo', '翁德加多的報告', 'url:https://archive.sacred-texts.com/nam/inca/rly/rly4.htm')],
    'nigeria-folk': [('Story I', '第 1 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn03.htm'), ('Story II', '第 2 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn04.htm'), ('Story III', '第 3 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn05.htm'), ('Story IV', '第 4 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn06.htm'), ('Story V', '第 5 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn07.htm'), ('Story VI', '第 6 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn08.htm'), ('Story VII', '第 7 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn09.htm'), ('Story VIII', '第 8 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn10.htm'), ('Story IX', '第 9 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn11.htm'), ('Story X', '第 10 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn12.htm'), ('Story XI', '第 11 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn13.htm'), ('Story XII', '第 12 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn14.htm'), ('Story XIII', '第 13 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn15.htm'), ('Story XIV', '第 14 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn16.htm'), ('Story XV', '第 15 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn17.htm'), ('Story XVI', '第 16 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn18.htm'), ('Story XVII', '第 17 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn19.htm'), ('Story XVIII', '第 18 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn20.htm'), ('Story XIX', '第 19 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn21.htm'), ('Story XX', '第 20 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn22.htm'), ('Story XXI', '第 21 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn23.htm'), ('Story XXII', '第 22 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn24.htm'), ('Story XXIII', '第 23 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn25.htm'), ('Story XXIV', '第 24 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn26.htm'), ('Story XXV', '第 25 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn27.htm'), ('Story XXVI', '第 26 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn28.htm'), ('Story XXVII', '第 27 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn29.htm'), ('Story XXVIII', '第 28 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn30.htm'), ('Story XXIX', '第 29 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn31.htm'), ('Story XXX', '第 30 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn32.htm'), ('Story XXXI', '第 31 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn33.htm'), ('Story XXXII', '第 32 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn34.htm'), ('Story XXXIII', '第 33 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn35.htm'), ('Story XXXIV', '第 34 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn36.htm'), ('Story XXXV', '第 35 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn37.htm'), ('Story XXXVI', '第 36 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn38.htm'), ('Story XXXVII', '第 37 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn39.htm'), ('Story XXXVIII', '第 38 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn40.htm'), ('Story XXXIX', '第 39 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn41.htm'), ('Story XL', '第 40 篇', 'url:https://archive.sacred-texts.com/afr/fssn/fsn42.htm')],
    'xhosa-folklore': [('Introductory Chapter', '導論', 'url:https://archive.sacred-texts.com/afr/xft/xft03.htm'), ('Story 1', '第 1 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft04.htm'), ('Story 2', '第 2 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft05.htm'), ('Story 3', '第 3 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft06.htm'), ('Story 4', '第 4 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft07.htm'), ('Story 5', '第 5 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft08.htm'), ('Story 6', '第 6 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft09.htm'), ('Story 7', '第 7 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft10.htm'), ('Story 8', '第 8 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft11.htm'), ('Story 9', '第 9 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft12.htm'), ('Story 10', '第 10 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft13.htm'), ('Story 11', '第 11 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft14.htm'), ('Story 12', '第 12 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft15.htm'), ('Story 13', '第 13 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft16.htm'), ('Story 14', '第 14 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft17.htm'), ('Story 15', '第 15 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft18.htm'), ('Story 16', '第 16 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft19.htm'), ('Story 17', '第 17 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft20.htm'), ('Story 18', '第 18 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft21.htm'), ('Story 19', '第 19 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft22.htm'), ('Story 20', '第 20 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft23.htm'), ('Story 21', '第 21 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft24.htm'), ('Story 22', '第 22 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft25.htm'), ('Story 23', '第 23 篇', 'url:https://archive.sacred-texts.com/afr/xft/xft26.htm')],
    'hausa-folklore': [('Story 1', '第 1 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau05.htm'), ('Story 2', '第 2 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau06.htm'), ('Story 3', '第 3 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau07.htm'), ('Story 4', '第 4 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau08.htm'), ('Story 5', '第 5 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau09.htm'), ('Story 6', '第 6 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau10.htm'), ('Story 7', '第 7 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau11.htm'), ('Story 8', '第 8 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau12.htm'), ('Story 9', '第 9 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau13.htm'), ('Story 10', '第 10 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau14.htm'), ('Story 11', '第 11 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau15.htm'), ('Story 12', '第 12 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau16.htm'), ('Story 13', '第 13 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau17.htm'), ('Story 14', '第 14 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau18.htm'), ('Story 15', '第 15 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau19.htm'), ('Story 16', '第 16 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau20.htm'), ('Story 17', '第 17 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau21.htm'), ('Story 18', '第 18 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau22.htm'), ('Story 19', '第 19 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau23.htm'), ('Story 20', '第 20 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau24.htm'), ('Story 21', '第 21 篇', 'url:https://archive.sacred-texts.com/afr/hausa/hau25.htm')],
    'bushman-folklore': [('Introduction', '導論', 'url:https://archive.sacred-texts.com/afr/sbf/sbf02.htm'), ('Text 1', '第 1 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf03.htm'), ('Text 2', '第 2 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf04.htm'), ('Text 3', '第 3 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf05.htm'), ('Text 4', '第 4 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf06.htm'), ('Text 5', '第 5 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf07.htm'), ('Text 6', '第 6 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf08.htm'), ('Text 7', '第 7 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf09.htm'), ('Text 8', '第 8 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf10.htm'), ('Text 9', '第 9 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf11.htm'), ('Text 10', '第 10 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf12.htm'), ('Text 11', '第 11 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf13.htm'), ('Text 12', '第 12 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf14.htm'), ('Text 13', '第 13 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf15.htm'), ('Text 14', '第 14 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf16.htm'), ('Text 15', '第 15 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf17.htm'), ('Text 16', '第 16 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf18.htm'), ('Text 17', '第 17 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf19.htm'), ('Text 18', '第 18 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf20.htm'), ('Text 19', '第 19 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf21.htm'), ('Text 20', '第 20 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf22.htm'), ('Text 21', '第 21 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf23.htm'), ('Text 22', '第 22 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf24.htm'), ('Text 23', '第 23 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf25.htm'), ('Text 24', '第 24 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf26.htm'), ('Text 25', '第 25 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf27.htm'), ('Text 26', '第 26 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf28.htm'), ('Text 27', '第 27 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf29.htm'), ('Text 28', '第 28 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf30.htm'), ('Text 29', '第 29 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf31.htm'), ('Text 30', '第 30 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf32.htm'), ('Text 31', '第 31 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf33.htm'), ('Text 32', '第 32 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf34.htm'), ('Text 33', '第 33 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf35.htm'), ('Text 34', '第 34 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf36.htm'), ('Text 35', '第 35 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf37.htm'), ('Text 36', '第 36 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf38.htm'), ('Text 37', '第 37 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf39.htm'), ('Text 38', '第 38 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf40.htm'), ('Text 39', '第 39 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf41.htm'), ('Text 40', '第 40 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf42.htm'), ('Text 41', '第 41 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf43.htm'), ('Text 42', '第 42 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf44.htm'), ('Text 43', '第 43 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf45.htm'), ('Text 44', '第 44 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf46.htm'), ('Text 45', '第 45 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf47.htm'), ('Text 46', '第 46 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf48.htm'), ('Text 47', '第 47 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf49.htm'), ('Text 48', '第 48 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf50.htm'), ('Text 49', '第 49 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf51.htm'), ('Text 50', '第 50 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf52.htm'), ('Text 51', '第 51 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf53.htm'), ('Text 52', '第 52 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf54.htm'), ('Text 53', '第 53 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf55.htm'), ('Text 54', '第 54 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf56.htm'), ('Text 55', '第 55 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf57.htm'), ('Text 56', '第 56 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf58.htm'), ('Text 57', '第 57 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf59.htm'), ('Text 58', '第 58 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf60.htm'), ('Text 59', '第 59 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf61.htm'), ('Text 60', '第 60 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf62.htm'), ('Text 61', '第 61 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf63.htm'), ('Text 62', '第 62 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf64.htm'), ('Text 63', '第 63 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf65.htm'), ('Text 64', '第 64 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf66.htm'), ('Text 65', '第 65 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf67.htm'), ('Text 66', '第 66 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf68.htm'), ('Text 67', '第 67 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf69.htm'), ('Text 68', '第 68 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf70.htm'), ('Text 69', '第 69 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf71.htm'), ('Text 70', '第 70 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf72.htm'), ('Text 71', '第 71 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf73.htm'), ('Text 72', '第 72 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf74.htm'), ('Text 73', '第 73 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf75.htm'), ('Text 74', '第 74 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf76.htm'), ('Text 75', '第 75 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf77.htm'), ('Text 76', '第 76 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf78.htm'), ('Text 77', '第 77 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf79.htm'), ('Text 78', '第 78 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf80.htm'), ('Text 79', '第 79 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf81.htm'), ('Text 80', '第 80 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf82.htm'), ('Text 81', '第 81 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf83.htm'), ('Text 82', '第 82 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf84.htm'), ('Text 83', '第 83 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf85.htm'), ('Text 84', '第 84 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf86.htm'), ('Text 85', '第 85 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf87.htm'), ('Text 86', '第 86 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf88.htm'), ('Text 87', '第 87 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf89.htm'), ('Text 88', '第 88 篇', 'url:https://archive.sacred-texts.com/afr/sbf/sbf90.htm')],
    'south-african-folk': [('Introduction', '導論', 'url:https://archive.sacred-texts.com/afr/saft/sft02.htm'), ('Tale 1', '第 1 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft03.htm'), ('Tale 2', '第 2 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft04.htm'), ('Tale 3', '第 3 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft05.htm'), ('Tale 4', '第 4 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft06.htm'), ('Tale 5', '第 5 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft07.htm'), ('Tale 6', '第 6 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft08.htm'), ('Tale 7', '第 7 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft09.htm'), ('Tale 8', '第 8 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft10.htm'), ('Tale 9', '第 9 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft11.htm'), ('Tale 10', '第 10 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft12.htm'), ('Tale 11', '第 11 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft13.htm'), ('Tale 12', '第 12 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft14.htm'), ('Tale 13', '第 13 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft15.htm'), ('Tale 14', '第 14 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft16.htm'), ('Tale 15', '第 15 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft17.htm'), ('Tale 16', '第 16 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft18.htm'), ('Tale 17', '第 17 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft19.htm'), ('Tale 18', '第 18 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft20.htm'), ('Tale 19', '第 19 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft21.htm'), ('Tale 20', '第 20 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft22.htm'), ('Tale 21', '第 21 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft23.htm'), ('Tale 22', '第 22 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft24.htm'), ('Tale 23', '第 23 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft25.htm'), ('Tale 24', '第 24 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft26.htm'), ('Tale 25', '第 25 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft27.htm'), ('Tale 26', '第 26 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft28.htm'), ('Tale 27', '第 27 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft29.htm'), ('Tale 28', '第 28 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft30.htm'), ('Tale 29', '第 29 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft31.htm'), ('Tale 30', '第 30 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft32.htm'), ('Tale 31', '第 31 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft33.htm'), ('Tale 32', '第 32 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft34.htm'), ('Tale 33', '第 33 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft35.htm'), ('Tale 34', '第 34 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft36.htm'), ('Tale 35', '第 35 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft37.htm'), ('Tale 36', '第 36 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft38.htm'), ('Tale 37', '第 37 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft39.htm'), ('Tale 38', '第 38 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft40.htm'), ('Tale 39', '第 39 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft41.htm'), ('Tale 40', '第 40 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft42.htm'), ('Tale 41', '第 41 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft43.htm'), ('Tale 42', '第 42 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft44.htm'), ('Tale 43', '第 43 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft45.htm'), ('Tale 44', '第 44 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft46.htm'), ('Tale 45', '第 45 篇', 'url:https://archive.sacred-texts.com/afr/saft/sft47.htm')],
    'fjort-folklore': [('Introduction', '導論', 'url:https://archive.sacred-texts.com/afr/fjort/fjo03.htm'), ('Chapter I', '第 1 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo04.htm'), ('Chapter II', '第 2 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo05.htm'), ('Chapter III', '第 3 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo06.htm'), ('Chapter IV', '第 4 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo07.htm'), ('Chapter V', '第 5 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo08.htm'), ('Chapter VI', '第 6 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo09.htm'), ('Chapter VII', '第 7 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo10.htm'), ('Chapter VIII', '第 8 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo11.htm'), ('Chapter IX', '第 9 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo12.htm'), ('Chapter X', '第 10 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo13.htm'), ('Chapter XI', '第 11 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo14.htm'), ('Chapter XII', '第 12 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo15.htm'), ('Chapter XIII', '第 13 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo16.htm'), ('Chapter XIV', '第 14 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo17.htm'), ('Chapter XV', '第 15 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo18.htm'), ('Chapter XVI', '第 16 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo19.htm'), ('Chapter XVII', '第 17 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo20.htm'), ('Chapter XVIII', '第 18 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo21.htm'), ('Chapter XIX', '第 19 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo22.htm'), ('Chapter XX', '第 20 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo23.htm'), ('Chapter XXI', '第 21 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo24.htm'), ('Chapter XXII', '第 22 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo25.htm'), ('Chapter XXIII', '第 23 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo26.htm'), ('Chapter XXIV', '第 24 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo27.htm'), ('Chapter XXV', '第 25 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo28.htm'), ('Chapter XXVI', '第 26 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo29.htm'), ('Chapter XXVII', '第 27 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo30.htm'), ('Chapter XXVIII', '第 28 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo31.htm'), ('Chapter XXIX', '第 29 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo32.htm'), ('Chapter XXX', '第 30 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo33.htm'), ('Chapter XXXI', '第 31 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo34.htm'), ('Chapter XXXII', '第 32 章', 'url:https://archive.sacred-texts.com/afr/fjort/fjo35.htm')],
    'black-mans-mind': [('Preface', '序', 'url:https://archive.sacred-texts.com/afr/mind/mind00.htm'), ('Chapter I', '第 1 章', 'url:https://archive.sacred-texts.com/afr/mind/mind01.htm'), ('Chapter II', '第 2 章', 'url:https://archive.sacred-texts.com/afr/mind/mind02.htm'), ('Chapter III', '第 3 章', 'url:https://archive.sacred-texts.com/afr/mind/mind03.htm'), ('Chapter IV', '第 4 章', 'url:https://archive.sacred-texts.com/afr/mind/mind04.htm'), ('Chapter V', '第 5 章', 'url:https://archive.sacred-texts.com/afr/mind/mind05.htm'), ('Chapter VI', '第 6 章', 'url:https://archive.sacred-texts.com/afr/mind/mind06.htm'), ('Chapter VII', '第 7 章', 'url:https://archive.sacred-texts.com/afr/mind/mind07.htm'), ('Chapter VIII', '第 8 章', 'url:https://archive.sacred-texts.com/afr/mind/mind08.htm'), ('Chapter IX', '第 9 章', 'url:https://archive.sacred-texts.com/afr/mind/mind09.htm'), ('Chapter X', '第 10 章', 'url:https://archive.sacred-texts.com/afr/mind/mind10.htm'), ('Chapter XI', '第 11 章', 'url:https://archive.sacred-texts.com/afr/mind/mind11.htm'), ('Chapter XII', '第 12 章', 'url:https://archive.sacred-texts.com/afr/mind/mind12.htm'), ('Chapter XIII', '第 13 章', 'url:https://archive.sacred-texts.com/afr/mind/mind13.htm'), ('Chapter XIV', '第 14 章', 'url:https://archive.sacred-texts.com/afr/mind/mind14.htm'), ('Chapter XV', '第 15 章', 'url:https://archive.sacred-texts.com/afr/mind/mind15.htm'), ('Chapter XVI', '第 16 章', 'url:https://archive.sacred-texts.com/afr/mind/mind16.htm'), ('Chapter XVII', '第 17 章', 'url:https://archive.sacred-texts.com/afr/mind/mind17.htm'), ('Chapter XVIII', '第 18 章', 'url:https://archive.sacred-texts.com/afr/mind/mind18.htm'), ('Chapter XIX', '第 19 章', 'url:https://archive.sacred-texts.com/afr/mind/mind19.htm'), ('Chapter XX', '第 20 章', 'url:https://archive.sacred-texts.com/afr/mind/mind20.htm'), ('Chapter XXI', '第 21 章', 'url:https://archive.sacred-texts.com/afr/mind/mind21.htm'), ('Chapter XXII', '第 22 章', 'url:https://archive.sacred-texts.com/afr/mind/mind22.htm'), ('Chapter XXIII', '第 23 章', 'url:https://archive.sacred-texts.com/afr/mind/mind23.htm')],
    'religion-myth': [('Chapter I', '第 1 章', 'url:https://archive.sacred-texts.com/afr/ram/ram03.htm'), ('Chapter II', '第 2 章', 'url:https://archive.sacred-texts.com/afr/ram/ram04.htm'), ('Chapter III', '第 3 章', 'url:https://archive.sacred-texts.com/afr/ram/ram05.htm'), ('Chapter IV', '第 4 章', 'url:https://archive.sacred-texts.com/afr/ram/ram06.htm'), ('Chapter V', '第 5 章', 'url:https://archive.sacred-texts.com/afr/ram/ram07.htm'), ('Chapter VI', '第 6 章', 'url:https://archive.sacred-texts.com/afr/ram/ram08.htm'), ('Chapter VII', '第 7 章', 'url:https://archive.sacred-texts.com/afr/ram/ram09.htm'), ('Chapter VIII', '第 8 章', 'url:https://archive.sacred-texts.com/afr/ram/ram10.htm'), ('Chapter IX', '第 9 章', 'url:https://archive.sacred-texts.com/afr/ram/ram11.htm'), ('Chapter X', '第 10 章', 'url:https://archive.sacred-texts.com/afr/ram/ram12.htm'), ('Chapter XI', '第 11 章', 'url:https://archive.sacred-texts.com/afr/ram/ram13.htm'), ('Chapter XII', '第 12 章', 'url:https://archive.sacred-texts.com/afr/ram/ram14.htm'), ('Chapter XIII', '第 13 章', 'url:https://archive.sacred-texts.com/afr/ram/ram15.htm'), ('Chapter XIV', '第 14 章', 'url:https://archive.sacred-texts.com/afr/ram/ram16.htm')],
    'du-bois-negro': [('Preface', '序', 'url:https://archive.sacred-texts.com/afr/dbn/dbn02.htm'), ('Chapter I', '第 1 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn03.htm'), ('Chapter II', '第 2 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn04.htm'), ('Chapter III', '第 3 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn05.htm'), ('Chapter IV', '第 4 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn06.htm'), ('Chapter V', '第 5 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn07.htm'), ('Chapter VI', '第 6 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn08.htm'), ('Chapter VII', '第 7 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn09.htm'), ('Chapter VIII', '第 8 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn10.htm'), ('Chapter IX', '第 9 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn11.htm'), ('Chapter X', '第 10 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn12.htm'), ('Chapter XI', '第 11 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn13.htm'), ('Chapter XII', '第 12 章', 'url:https://archive.sacred-texts.com/afr/dbn/dbn14.htm')],
    "orthodoxy": [  # ccel.org
        ("I. Introduction in Defence of Everything Else", "一、為其他一切辯護的引言", "url:https://ccel.org/ccel/chesterton/orthodoxy.iv.html"),
        ("II. The Maniac", "二、瘋子", "url:https://ccel.org/ccel/chesterton/orthodoxy.v.html"),
        ("III. The Suicide of Thought", "三、思想的自殺", "url:https://ccel.org/ccel/chesterton/orthodoxy.vi.html"),
        ("IV. The Ethics of Elfland", "四、精靈國的倫理", "url:https://ccel.org/ccel/chesterton/orthodoxy.vii.html"),
        ("V. The Flag of the World", "五、世界的旗幟", "url:https://ccel.org/ccel/chesterton/orthodoxy.viii.html"),
        ("VI. The Paradoxes of Christianity", "六、基督教的弔詭", "url:https://ccel.org/ccel/chesterton/orthodoxy.ix.html"),
        ("VII. The Eternal Revolution", "七、永恆的革命", "url:https://ccel.org/ccel/chesterton/orthodoxy.x.html"),
        ("VIII. The Romance of Orthodoxy", "八、正統的浪漫", "url:https://ccel.org/ccel/chesterton/orthodoxy.xi.html"),
        ("IX. Authority and the Adventurer", "九、權威與冒險家", "url:https://ccel.org/ccel/chesterton/orthodoxy.xii.html"),
    ],
    "woolman-journal": [  # ccel.org（1871 年 Whittier 版）
        ("The Journal of John Woolman, Chapter I", "伍爾曼日記・第 1 章", "url:https://ccel.org/ccel/woolman/journal.i.ii.html"),
        ("The Journal of John Woolman, Chapter II", "伍爾曼日記・第 2 章", "url:https://ccel.org/ccel/woolman/journal.i.iii.html"),
        ("The Journal of John Woolman, Chapter III", "伍爾曼日記・第 3 章", "url:https://ccel.org/ccel/woolman/journal.i.iv.html"),
        ("The Journal of John Woolman, Chapter IV", "伍爾曼日記・第 4 章", "url:https://ccel.org/ccel/woolman/journal.i.v.html"),
        ("The Journal of John Woolman, Chapter V", "伍爾曼日記・第 5 章", "url:https://ccel.org/ccel/woolman/journal.i.vi.html"),
        ("The Journal of John Woolman, Chapter VI", "伍爾曼日記・第 6 章", "url:https://ccel.org/ccel/woolman/journal.i.vii.html"),
        ("The Journal of John Woolman, Chapter VII", "伍爾曼日記・第 7 章", "url:https://ccel.org/ccel/woolman/journal.i.viii.html"),
        ("The Journal of John Woolman, Chapter VIII", "伍爾曼日記・第 8 章", "url:https://ccel.org/ccel/woolman/journal.i.ix.html"),
        ("The Journal of John Woolman, Chapter IX", "伍爾曼日記・第 9 章", "url:https://ccel.org/ccel/woolman/journal.i.x.html"),
        ("The Journal of John Woolman, Chapter X", "伍爾曼日記・第 10 章", "url:https://ccel.org/ccel/woolman/journal.i.xi.html"),
        ("The Journal of John Woolman, Chapter XI", "伍爾曼日記・第 11 章", "url:https://ccel.org/ccel/woolman/journal.i.xii.html"),
        ("The Journal of John Woolman, Chapter XII", "伍爾曼日記・第 12 章", "url:https://ccel.org/ccel/woolman/journal.i.xiii.html"),
    ],
    "james-consciousness": [  # psychclassics.yorku.ca
        ("Does 'Consciousness' Exist?", "「意識」存在嗎？", "url:https://psychclassics.yorku.ca/James/consciousness.htm"),
    ],
    "angell-functional": [  # psychclassics.yorku.ca
        ("The Province of Functional Psychology", "功能心理學的範圍", "url:https://psychclassics.yorku.ca/Angell/functional.htm"),
    ],
    "titchener-structural": [  # psychclassics.yorku.ca
        ("The Postulates of a Structural Psychology", "結構心理學的基本主張", "url:https://psychclassics.yorku.ca/Titchener/structuralism.htm"),
    ],
    "cattell-tests": [  # psychclassics.yorku.ca
        ("Mental Tests and Measurements", "心智測驗與測量", "url:https://psychclassics.yorku.ca/Cattell/mental.htm"),
    ],
    "jung-types": [  # psychclassics.yorku.ca
        ("General Description of the Types", "心理類型總論", "url:https://psychclassics.yorku.ca/Jung/types.htm"),
    ],
    "james-energies": [  # psychclassics.yorku.ca
        ("The Energies of Men", "人的潛能", "url:https://psychclassics.yorku.ca/James/energies.htm"),
    ],
    "thorndike-education": [  # psychclassics.yorku.ca
        ("The Contribution of Psychology to Education", "心理學對教育的貢獻", "url:https://psychclassics.yorku.ca/Thorndike/education.htm"),
    ],
    "calkins-self": [  # psychclassics.yorku.ca
        ("The Self in Scientific Psychology", "科學心理學中的自我", "url:https://psychclassics.yorku.ca/Calkins/self.htm"),
    ],
    "confession": [  # ccel.org（Aylmer Maude 譯，註腳署名 A.M.）
        ("A Confession, I", "懺悔錄・第 1 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.i.html"),
        ("A Confession, II", "懺悔錄・第 2 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.ii.html"),
        ("A Confession, III", "懺悔錄・第 3 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.iii.html"),
        ("A Confession, IV", "懺悔錄・第 4 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.iv.html"),
        ("A Confession, V", "懺悔錄・第 5 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.v.html"),
        ("A Confession, VI", "懺悔錄・第 6 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.vi.html"),
        ("A Confession, VII", "懺悔錄・第 7 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.vii.html"),
        ("A Confession, VIII", "懺悔錄・第 8 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.viii.html"),
        ("A Confession, IX", "懺悔錄・第 9 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.ix.html"),
        ("A Confession, X", "懺悔錄・第 10 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.x.html"),
        ("A Confession, XI", "懺悔錄・第 11 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.xi.html"),
        ("A Confession, XII", "懺悔錄・第 12 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.xii.html"),
        ("A Confession, XIII", "懺悔錄・第 13 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.xiii.html"),
        ("A Confession, XIV", "懺悔錄・第 14 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.xiv.html"),
        ("A Confession, XV", "懺悔錄・第 15 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.xv.html"),
        ("A Confession, XVI", "懺悔錄・第 16 章", "url:https://ccel.org/ccel/tolstoy/confession.ii.xvi.html"),
    ],
    "father-sergius": [  # ccel.org（Maude 譯）
        ("Father Sergius, Chapter I", "謝爾蓋神父・第 1 章", "url:https://ccel.org/ccel/tolstoy/sergius.ii.html"),
        ("Father Sergius, Chapter II", "謝爾蓋神父・第 2 章", "url:https://ccel.org/ccel/tolstoy/sergius.iii.html"),
        ("Father Sergius, Chapter III", "謝爾蓋神父・第 3 章", "url:https://ccel.org/ccel/tolstoy/sergius.iv.html"),
        ("Father Sergius, Chapter IV", "謝爾蓋神父・第 4 章", "url:https://ccel.org/ccel/tolstoy/sergius.v.html"),
        ("Father Sergius, Chapter V", "謝爾蓋神父・第 5 章", "url:https://ccel.org/ccel/tolstoy/sergius.vi.html"),
        ("Father Sergius, Chapter VI", "謝爾蓋神父・第 6 章", "url:https://ccel.org/ccel/tolstoy/sergius.vii.html"),
        ("Father Sergius, Chapter VII", "謝爾蓋神父・第 7 章", "url:https://ccel.org/ccel/tolstoy/sergius.viii.html"),
    ],
    "kreutzer-epilogue": [  # ccel.org（Leo Wiener 譯，1904）
        ("Epilogue to the Kreutzer Sonata", "《克羅采奏鳴曲》後記", "url:https://ccel.org/ccel/tolstoy/kreutzer.ii.html"),
    ],
    "watson-emotion": [  # psychclassics.yorku.ca
        ("Conditioned Emotional Reactions", "制約情緒反應", "url:https://psychclassics.yorku.ca/Watson/emotion.htm"),
    ],
    "dewey-reflex": [  # psychclassics.yorku.ca
        ("The Reflex Arc Concept in Psychology", "心理學中的反射弧概念", "url:https://psychclassics.yorku.ca/Dewey/reflex.htm"),
    ],
    "james-emotion": [  # psychclassics.yorku.ca（York University 的心理學經典文本）
        ("What Is an Emotion?", "情緒是什麼？", "url:https://psychclassics.yorku.ca/James/emotion.htm"),
    ],
    "watson-behaviorist": [  # psychclassics.yorku.ca
        ("Psychology as the Behaviorist Views It", "行為主義者眼中的心理學", "url:https://psychclassics.yorku.ca/Watson/views.htm"),
    ],
    "master-man": [  # ccel.org（Maude 譯）
        ("Master and Man, Chapter I", "主人與僕人・第 1 章", "url:https://ccel.org/ccel/tolstoy/master.ii.html"),
        ("Master and Man, Chapter II", "主人與僕人・第 2 章", "url:https://ccel.org/ccel/tolstoy/master.iii.html"),
        ("Master and Man, Chapter III", "主人與僕人・第 3 章", "url:https://ccel.org/ccel/tolstoy/master.iv.html"),
        ("Master and Man, Chapter IV", "主人與僕人・第 4 章", "url:https://ccel.org/ccel/tolstoy/master.v.html"),
        ("Master and Man, Chapter V", "主人與僕人・第 5 章", "url:https://ccel.org/ccel/tolstoy/master.vi.html"),
        ("Master and Man, Chapter VI", "主人與僕人・第 6 章", "url:https://ccel.org/ccel/tolstoy/master.vii.html"),
        ("Master and Man, Chapter VII", "主人與僕人・第 7 章", "url:https://ccel.org/ccel/tolstoy/master.viii.html"),
        ("Master and Man, Chapter VIII", "主人與僕人・第 8 章", "url:https://ccel.org/ccel/tolstoy/master.ix.html"),
        ("Master and Man, Chapter IX", "主人與僕人・第 9 章", "url:https://ccel.org/ccel/tolstoy/master.x.html"),
        ("Master and Man, Chapter X", "主人與僕人・第 10 章", "url:https://ccel.org/ccel/tolstoy/master.xi.html"),
    ],
    "family-happiness": [  # ccel.org（Maude 譯）
        ("Family Happiness, Part One, Chapter 1", "家庭幸福・第 一 部第 1 章", "url:https://ccel.org/ccel/tolstoy/family.ii.i.html"),
        ("Family Happiness, Part One, Chapter 2", "家庭幸福・第 一 部第 2 章", "url:https://ccel.org/ccel/tolstoy/family.ii.ii.html"),
        ("Family Happiness, Part One, Chapter 3", "家庭幸福・第 一 部第 3 章", "url:https://ccel.org/ccel/tolstoy/family.ii.iii.html"),
        ("Family Happiness, Part One, Chapter 4", "家庭幸福・第 一 部第 4 章", "url:https://ccel.org/ccel/tolstoy/family.ii.iv.html"),
        ("Family Happiness, Part One, Chapter 5", "家庭幸福・第 一 部第 5 章", "url:https://ccel.org/ccel/tolstoy/family.ii.v.html"),
        ("Family Happiness, Part Two, Chapter 1", "家庭幸福・第 二 部第 1 章", "url:https://ccel.org/ccel/tolstoy/family.iii.i.html"),
        ("Family Happiness, Part Two, Chapter 2", "家庭幸福・第 二 部第 2 章", "url:https://ccel.org/ccel/tolstoy/family.iii.ii.html"),
        ("Family Happiness, Part Two, Chapter 3", "家庭幸福・第 二 部第 3 章", "url:https://ccel.org/ccel/tolstoy/family.iii.iii.html"),
        ("Family Happiness, Part Two, Chapter 4", "家庭幸福・第 二 部第 4 章", "url:https://ccel.org/ccel/tolstoy/family.iii.iv.html"),
    ],
    "mutual-aid": [  # marxists.org（Kropotkin 原以英文寫作）
        ("Introduction", "導論", "url:https://www.marxists.org/reference/archive/kropotkin-peter/1902/mutual-aid/introduction.htm"),
        ("Mutual Aid Among Animals", "動物之間的互助", "url:https://www.marxists.org/reference/archive/kropotkin-peter/1902/mutual-aid/ch01.htm"),
        ("Mutual Aid Among Animals (continued)", "動物之間的互助（續）", "url:https://www.marxists.org/reference/archive/kropotkin-peter/1902/mutual-aid/ch02.htm"),
        ("Mutual Aid Among Savages", "原始部落的互助", "url:https://www.marxists.org/reference/archive/kropotkin-peter/1902/mutual-aid/ch03.htm"),
        ("Mutual Aid Among the Barbarians", "蠻族的互助", "url:https://www.marxists.org/reference/archive/kropotkin-peter/1902/mutual-aid/ch04.htm"),
        ("Mutual Aid in the Mediaeval City", "中世紀城市的互助", "url:https://www.marxists.org/reference/archive/kropotkin-peter/1902/mutual-aid/ch05.htm"),
        ("Mutual Aid in the Mediaeval City (continued)", "中世紀城市的互助（續）", "url:https://www.marxists.org/reference/archive/kropotkin-peter/1902/mutual-aid/ch06.htm"),
        ("Mutual Aid Amongst Ourselves", "我們之間的互助", "url:https://www.marxists.org/reference/archive/kropotkin-peter/1902/mutual-aid/ch07.htm"),
        ("Mutual Aid Amongst Ourselves (continued)", "我們之間的互助（續）", "url:https://www.marxists.org/reference/archive/kropotkin-peter/1902/mutual-aid/ch08.htm"),
        ("Conclusion", "結論", "url:https://www.marxists.org/reference/archive/kropotkin-peter/1902/mutual-aid/conclusion.htm"),
    ],
    "hadji-murad": [  # ccel.org（Maude 譯）
        ("Hadji Murád, Chapter I", "哈吉・穆拉特・第 1 章", "url:https://ccel.org/ccel/tolstoy/hadij.ii.html"),
        ("Hadji Murád, Chapter II", "哈吉・穆拉特・第 2 章", "url:https://ccel.org/ccel/tolstoy/hadij.iii.html"),
        ("Hadji Murád, Chapter III", "哈吉・穆拉特・第 3 章", "url:https://ccel.org/ccel/tolstoy/hadij.iv.html"),
        ("Hadji Murád, Chapter IV", "哈吉・穆拉特・第 4 章", "url:https://ccel.org/ccel/tolstoy/hadij.v.html"),
        ("Hadji Murád, Chapter V", "哈吉・穆拉特・第 5 章", "url:https://ccel.org/ccel/tolstoy/hadij.vi.html"),
        ("Hadji Murád, Chapter VI", "哈吉・穆拉特・第 6 章", "url:https://ccel.org/ccel/tolstoy/hadij.vii.html"),
        ("Hadji Murád, Chapter VII", "哈吉・穆拉特・第 7 章", "url:https://ccel.org/ccel/tolstoy/hadij.viii.html"),
        ("Hadji Murád, Chapter VIII", "哈吉・穆拉特・第 8 章", "url:https://ccel.org/ccel/tolstoy/hadij.ix.html"),
        ("Hadji Murád, Chapter IX", "哈吉・穆拉特・第 9 章", "url:https://ccel.org/ccel/tolstoy/hadij.x.html"),
        ("Hadji Murád, Chapter X", "哈吉・穆拉特・第 10 章", "url:https://ccel.org/ccel/tolstoy/hadij.xi.html"),
        ("Hadji Murád, Chapter XI", "哈吉・穆拉特・第 11 章", "url:https://ccel.org/ccel/tolstoy/hadij.xii.html"),
        ("Hadji Murád, Chapter XII", "哈吉・穆拉特・第 12 章", "url:https://ccel.org/ccel/tolstoy/hadij.xiii.html"),
        ("Hadji Murád, Chapter XIII", "哈吉・穆拉特・第 13 章", "url:https://ccel.org/ccel/tolstoy/hadij.xiv.html"),
        ("Hadji Murád, Chapter XIV", "哈吉・穆拉特・第 14 章", "url:https://ccel.org/ccel/tolstoy/hadij.xv.html"),
        ("Hadji Murád, Chapter XV", "哈吉・穆拉特・第 15 章", "url:https://ccel.org/ccel/tolstoy/hadij.xvi.html"),
        ("Hadji Murád, Chapter XVI", "哈吉・穆拉特・第 16 章", "url:https://ccel.org/ccel/tolstoy/hadij.xvii.html"),
        ("Hadji Murád, Chapter XVII", "哈吉・穆拉特・第 17 章", "url:https://ccel.org/ccel/tolstoy/hadij.xviii.html"),
        ("Hadji Murád, Chapter XVIII", "哈吉・穆拉特・第 18 章", "url:https://ccel.org/ccel/tolstoy/hadij.xix.html"),
        ("Hadji Murád, Chapter XIX", "哈吉・穆拉特・第 19 章", "url:https://ccel.org/ccel/tolstoy/hadij.xx.html"),
        ("Hadji Murád, Chapter XX", "哈吉・穆拉特・第 20 章", "url:https://ccel.org/ccel/tolstoy/hadij.xxi.html"),
        ("Hadji Murád, Chapter XXI", "哈吉・穆拉特・第 21 章", "url:https://ccel.org/ccel/tolstoy/hadij.xxii.html"),
        ("Hadji Murád, Chapter XXII", "哈吉・穆拉特・第 22 章", "url:https://ccel.org/ccel/tolstoy/hadij.xxiii.html"),
        ("Hadji Murád, Chapter XXIII", "哈吉・穆拉特・第 23 章", "url:https://ccel.org/ccel/tolstoy/hadij.xxiv.html"),
        ("Hadji Murád, Chapter XXIV", "哈吉・穆拉特・第 24 章", "url:https://ccel.org/ccel/tolstoy/hadij.xxv.html"),
        ("Hadji Murád, Chapter XXV", "哈吉・穆拉特・第 25 章", "url:https://ccel.org/ccel/tolstoy/hadij.xxvi.html"),
    ],
    "poetic-edda": [  # sacred-texts.com（Bellows）；不存在的篇自動略過
        ("The Poetic Edda, Part 1", "詩體埃達・第 1 篇", "url:https://archive.sacred-texts.com/neu/poe/poe03.htm"),
        ("The Poetic Edda, Part 2", "詩體埃達・第 2 篇", "url:https://archive.sacred-texts.com/neu/poe/poe04.htm"),
        ("The Poetic Edda, Part 3", "詩體埃達・第 3 篇", "url:https://archive.sacred-texts.com/neu/poe/poe05.htm"),
        ("The Poetic Edda, Part 4", "詩體埃達・第 4 篇", "url:https://archive.sacred-texts.com/neu/poe/poe06.htm"),
        ("The Poetic Edda, Part 5", "詩體埃達・第 5 篇", "url:https://archive.sacred-texts.com/neu/poe/poe07.htm"),
        ("The Poetic Edda, Part 6", "詩體埃達・第 6 篇", "url:https://archive.sacred-texts.com/neu/poe/poe08.htm"),
        ("The Poetic Edda, Part 7", "詩體埃達・第 7 篇", "url:https://archive.sacred-texts.com/neu/poe/poe09.htm"),
        ("The Poetic Edda, Part 8", "詩體埃達・第 8 篇", "url:https://archive.sacred-texts.com/neu/poe/poe10.htm"),
        ("The Poetic Edda, Part 9", "詩體埃達・第 9 篇", "url:https://archive.sacred-texts.com/neu/poe/poe11.htm"),
        ("The Poetic Edda, Part 10", "詩體埃達・第 10 篇", "url:https://archive.sacred-texts.com/neu/poe/poe12.htm"),
        ("The Poetic Edda, Part 11", "詩體埃達・第 11 篇", "url:https://archive.sacred-texts.com/neu/poe/poe13.htm"),
        ("The Poetic Edda, Part 12", "詩體埃達・第 12 篇", "url:https://archive.sacred-texts.com/neu/poe/poe14.htm"),
        ("The Poetic Edda, Part 13", "詩體埃達・第 13 篇", "url:https://archive.sacred-texts.com/neu/poe/poe15.htm"),
        ("The Poetic Edda, Part 14", "詩體埃達・第 14 篇", "url:https://archive.sacred-texts.com/neu/poe/poe16.htm"),
        ("The Poetic Edda, Part 15", "詩體埃達・第 15 篇", "url:https://archive.sacred-texts.com/neu/poe/poe17.htm"),
        ("The Poetic Edda, Part 16", "詩體埃達・第 16 篇", "url:https://archive.sacred-texts.com/neu/poe/poe18.htm"),
        ("The Poetic Edda, Part 17", "詩體埃達・第 17 篇", "url:https://archive.sacred-texts.com/neu/poe/poe19.htm"),
        ("The Poetic Edda, Part 18", "詩體埃達・第 18 篇", "url:https://archive.sacred-texts.com/neu/poe/poe20.htm"),
        ("The Poetic Edda, Part 19", "詩體埃達・第 19 篇", "url:https://archive.sacred-texts.com/neu/poe/poe21.htm"),
        ("The Poetic Edda, Part 20", "詩體埃達・第 20 篇", "url:https://archive.sacred-texts.com/neu/poe/poe22.htm"),
        ("The Poetic Edda, Part 21", "詩體埃達・第 21 篇", "url:https://archive.sacred-texts.com/neu/poe/poe23.htm"),
        ("The Poetic Edda, Part 22", "詩體埃達・第 22 篇", "url:https://archive.sacred-texts.com/neu/poe/poe24.htm"),
        ("The Poetic Edda, Part 23", "詩體埃達・第 23 篇", "url:https://archive.sacred-texts.com/neu/poe/poe25.htm"),
        ("The Poetic Edda, Part 24", "詩體埃達・第 24 篇", "url:https://archive.sacred-texts.com/neu/poe/poe26.htm"),
        ("The Poetic Edda, Part 25", "詩體埃達・第 25 篇", "url:https://archive.sacred-texts.com/neu/poe/poe27.htm"),
        ("The Poetic Edda, Part 26", "詩體埃達・第 26 篇", "url:https://archive.sacred-texts.com/neu/poe/poe28.htm"),
        ("The Poetic Edda, Part 27", "詩體埃達・第 27 篇", "url:https://archive.sacred-texts.com/neu/poe/poe29.htm"),
        ("The Poetic Edda, Part 28", "詩體埃達・第 28 篇", "url:https://archive.sacred-texts.com/neu/poe/poe30.htm"),
        ("The Poetic Edda, Part 29", "詩體埃達・第 29 篇", "url:https://archive.sacred-texts.com/neu/poe/poe31.htm"),
        ("The Poetic Edda, Part 30", "詩體埃達・第 30 篇", "url:https://archive.sacred-texts.com/neu/poe/poe32.htm"),
        ("The Poetic Edda, Part 31", "詩體埃達・第 31 篇", "url:https://archive.sacred-texts.com/neu/poe/poe33.htm"),
        ("The Poetic Edda, Part 32", "詩體埃達・第 32 篇", "url:https://archive.sacred-texts.com/neu/poe/poe34.htm"),
        ("The Poetic Edda, Part 33", "詩體埃達・第 33 篇", "url:https://archive.sacred-texts.com/neu/poe/poe35.htm"),
        ("The Poetic Edda, Part 34", "詩體埃達・第 34 篇", "url:https://archive.sacred-texts.com/neu/poe/poe36.htm"),
        ("The Poetic Edda, Part 35", "詩體埃達・第 35 篇", "url:https://archive.sacred-texts.com/neu/poe/poe37.htm"),
        ("The Poetic Edda, Part 36", "詩體埃達・第 36 篇", "url:https://archive.sacred-texts.com/neu/poe/poe38.htm"),
        ("The Poetic Edda, Part 37", "詩體埃達・第 37 篇", "url:https://archive.sacred-texts.com/neu/poe/poe39.htm"),
        ("The Poetic Edda, Part 38", "詩體埃達・第 38 篇", "url:https://archive.sacred-texts.com/neu/poe/poe40.htm"),
    ],
    "nihongi": [  # sacred-texts.com（Aston 1896）
        ("Nihongi, Part 1", "日本書紀・第 1 部分", "url:https://archive.sacred-texts.com/shi/nihon0.htm"),
        ("Nihongi, Part 2", "日本書紀・第 2 部分", "url:https://archive.sacred-texts.com/shi/nihon1.htm"),
        ("Nihongi, Part 3", "日本書紀・第 3 部分", "url:https://archive.sacred-texts.com/shi/nihon2.htm"),
        ("Nihongi, Part 4", "日本書紀・第 4 部分", "url:https://archive.sacred-texts.com/shi/nihon3.htm"),
    ],
    "alchemy-happiness": [  # sacred-texts.com（Field 1909）
        ("The Alchemy of Happiness, Part 1", "幸福的煉金術・第 1 部分", "url:https://archive.sacred-texts.com/isl/tah/tah03.htm"),
        ("The Alchemy of Happiness, Part 2", "幸福的煉金術・第 2 部分", "url:https://archive.sacred-texts.com/isl/tah/tah04.htm"),
        ("The Alchemy of Happiness, Part 3", "幸福的煉金術・第 3 部分", "url:https://archive.sacred-texts.com/isl/tah/tah05.htm"),
        ("The Alchemy of Happiness, Part 4", "幸福的煉金術・第 4 部分", "url:https://archive.sacred-texts.com/isl/tah/tah06.htm"),
        ("The Alchemy of Happiness, Part 5", "幸福的煉金術・第 5 部分", "url:https://archive.sacred-texts.com/isl/tah/tah07.htm"),
        ("The Alchemy of Happiness, Part 6", "幸福的煉金術・第 6 部分", "url:https://archive.sacred-texts.com/isl/tah/tah08.htm"),
        ("The Alchemy of Happiness, Part 7", "幸福的煉金術・第 7 部分", "url:https://archive.sacred-texts.com/isl/tah/tah09.htm"),
        ("The Alchemy of Happiness, Part 8", "幸福的煉金術・第 8 部分", "url:https://archive.sacred-texts.com/isl/tah/tah10.htm"),
        ("The Alchemy of Happiness, Part 9", "幸福的煉金術・第 9 部分", "url:https://archive.sacred-texts.com/isl/tah/tah11.htm"),
        ("The Alchemy of Happiness, Part 10", "幸福的煉金術・第 10 部分", "url:https://archive.sacred-texts.com/isl/tah/tah12.htm"),
    ],
    "ghostly-japan": [  # sacred-texts.com（Hearn 1899）
        ("In Ghostly Japan, Part 1", "靈的日本・第 1 篇", "url:https://archive.sacred-texts.com/shi/igj/igj03.htm"),
        ("In Ghostly Japan, Part 2", "靈的日本・第 2 篇", "url:https://archive.sacred-texts.com/shi/igj/igj04.htm"),
        ("In Ghostly Japan, Part 3", "靈的日本・第 3 篇", "url:https://archive.sacred-texts.com/shi/igj/igj05.htm"),
        ("In Ghostly Japan, Part 4", "靈的日本・第 4 篇", "url:https://archive.sacred-texts.com/shi/igj/igj06.htm"),
        ("In Ghostly Japan, Part 5", "靈的日本・第 5 篇", "url:https://archive.sacred-texts.com/shi/igj/igj07.htm"),
        ("In Ghostly Japan, Part 6", "靈的日本・第 6 篇", "url:https://archive.sacred-texts.com/shi/igj/igj08.htm"),
        ("In Ghostly Japan, Part 7", "靈的日本・第 7 篇", "url:https://archive.sacred-texts.com/shi/igj/igj09.htm"),
        ("In Ghostly Japan, Part 8", "靈的日本・第 8 篇", "url:https://archive.sacred-texts.com/shi/igj/igj10.htm"),
        ("In Ghostly Japan, Part 9", "靈的日本・第 9 篇", "url:https://archive.sacred-texts.com/shi/igj/igj11.htm"),
        ("In Ghostly Japan, Part 10", "靈的日本・第 10 篇", "url:https://archive.sacred-texts.com/shi/igj/igj12.htm"),
        ("In Ghostly Japan, Part 11", "靈的日本・第 11 篇", "url:https://archive.sacred-texts.com/shi/igj/igj13.htm"),
        ("In Ghostly Japan, Part 12", "靈的日本・第 12 篇", "url:https://archive.sacred-texts.com/shi/igj/igj14.htm"),
        ("In Ghostly Japan, Part 13", "靈的日本・第 13 篇", "url:https://archive.sacred-texts.com/shi/igj/igj15.htm"),
        ("In Ghostly Japan, Part 14", "靈的日本・第 14 篇", "url:https://archive.sacred-texts.com/shi/igj/igj16.htm"),
        ("In Ghostly Japan, Part 15", "靈的日本・第 15 篇", "url:https://archive.sacred-texts.com/shi/igj/igj17.htm"),
        ("In Ghostly Japan, Part 16", "靈的日本・第 16 篇", "url:https://archive.sacred-texts.com/shi/igj/igj18.htm"),
        ("In Ghostly Japan, Part 17", "靈的日本・第 17 篇", "url:https://archive.sacred-texts.com/shi/igj/igj19.htm"),
        ("In Ghostly Japan, Part 18", "靈的日本・第 18 篇", "url:https://archive.sacred-texts.com/shi/igj/igj20.htm"),
    ],
    "ivan-ilych": [  # 英文維基文庫（Maude 譯）
        ("The Death of Ivan Ilych, Chapter I", "伊凡・伊里奇之死・第 1 章", "ws:The Death of Ivan Ilych/I"),
        ("The Death of Ivan Ilych, Chapter II", "伊凡・伊里奇之死・第 2 章", "ws:The Death of Ivan Ilych/II"),
        ("The Death of Ivan Ilych, Chapter III", "伊凡・伊里奇之死・第 3 章", "ws:The Death of Ivan Ilych/III"),
        ("The Death of Ivan Ilych, Chapter IV", "伊凡・伊里奇之死・第 4 章", "ws:The Death of Ivan Ilych/IV"),
        ("The Death of Ivan Ilych, Chapter V", "伊凡・伊里奇之死・第 5 章", "ws:The Death of Ivan Ilych/V"),
        ("The Death of Ivan Ilych, Chapter VI", "伊凡・伊里奇之死・第 6 章", "ws:The Death of Ivan Ilych/VI"),
        ("The Death of Ivan Ilych, Chapter VII", "伊凡・伊里奇之死・第 7 章", "ws:The Death of Ivan Ilych/VII"),
        ("The Death of Ivan Ilych, Chapter VIII", "伊凡・伊里奇之死・第 8 章", "ws:The Death of Ivan Ilych/VIII"),
        ("The Death of Ivan Ilych, Chapter IX", "伊凡・伊里奇之死・第 9 章", "ws:The Death of Ivan Ilych/IX"),
        ("The Death of Ivan Ilych, Chapter X", "伊凡・伊里奇之死・第 10 章", "ws:The Death of Ivan Ilych/X"),
        ("The Death of Ivan Ilych, Chapter XI", "伊凡・伊里奇之死・第 11 章", "ws:The Death of Ivan Ilych/XI"),
        ("The Death of Ivan Ilych, Chapter XII", "伊凡・伊里奇之死・第 12 章", "ws:The Death of Ivan Ilych/XII"),
    ],
    "book-dead": [  # sacred-texts.com（Budge 1895）
        ("The Versions of the Book of the Dead", "亡靈書的各種版本", "url:https://archive.sacred-texts.com/egy/ebod/ebod03.htm"),
        ("The Legend of Osiris", "奧西里斯的傳說", "url:https://archive.sacred-texts.com/egy/ebod/ebod04.htm"),
        ("The Doctrine of Eternal Life", "永生的教義", "url:https://archive.sacred-texts.com/egy/ebod/ebod05.htm"),
        ("The Egyptians' Ideas of God", "埃及人對神的看法", "url:https://archive.sacred-texts.com/egy/ebod/ebod06.htm"),
        ("The Legend of Ra and Isis", "拉與伊西絲的傳說", "url:https://archive.sacred-texts.com/egy/ebod/ebod07.htm"),
        ("The Abode of the Blessed", "福地", "url:https://archive.sacred-texts.com/egy/ebod/ebod08.htm"),
        ("The Gods of the Book of the Dead", "亡靈書裡的神", "url:https://archive.sacred-texts.com/egy/ebod/ebod09.htm"),
        ("Geographical and Mythological Places", "地理與神話中的地方", "url:https://archive.sacred-texts.com/egy/ebod/ebod10.htm"),
        ("Funeral Ceremonies", "喪葬儀式", "url:https://archive.sacred-texts.com/egy/ebod/ebod11.htm"),
        ("The Papyrus of Ani", "阿尼紙草卷", "url:https://archive.sacred-texts.com/egy/ebod/ebod12.htm"),
        ("The Papyrus of Ani, Part 1", "阿尼紙草卷・第 1 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod13.htm"),
        ("The Papyrus of Ani, Part 2", "阿尼紙草卷・第 2 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod14.htm"),
        ("The Papyrus of Ani, Part 3", "阿尼紙草卷・第 3 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod15.htm"),
        ("The Papyrus of Ani, Part 4", "阿尼紙草卷・第 4 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod16.htm"),
        ("The Papyrus of Ani, Part 5", "阿尼紙草卷・第 5 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod17.htm"),
        ("The Papyrus of Ani, Part 6", "阿尼紙草卷・第 6 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod18.htm"),
        ("The Papyrus of Ani, Part 7", "阿尼紙草卷・第 7 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod19.htm"),
        ("The Papyrus of Ani, Part 8", "阿尼紙草卷・第 8 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod20.htm"),
        ("The Papyrus of Ani, Part 9", "阿尼紙草卷・第 9 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod21.htm"),
        ("The Papyrus of Ani, Part 10", "阿尼紙草卷・第 10 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod22.htm"),
        ("The Papyrus of Ani, Part 11", "阿尼紙草卷・第 11 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod23.htm"),
        ("The Papyrus of Ani, Part 12", "阿尼紙草卷・第 12 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod24.htm"),
        ("The Papyrus of Ani, Part 13", "阿尼紙草卷・第 13 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod25.htm"),
        ("The Papyrus of Ani, Part 14", "阿尼紙草卷・第 14 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod26.htm"),
        ("The Papyrus of Ani, Part 15", "阿尼紙草卷・第 15 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod27.htm"),
        ("The Papyrus of Ani, Part 16", "阿尼紙草卷・第 16 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod28.htm"),
        ("The Papyrus of Ani, Part 17", "阿尼紙草卷・第 17 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod29.htm"),
        ("The Papyrus of Ani, Part 18", "阿尼紙草卷・第 18 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod30.htm"),
        ("The Papyrus of Ani, Part 19", "阿尼紙草卷・第 19 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod31.htm"),
        ("The Papyrus of Ani, Part 20", "阿尼紙草卷・第 20 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod32.htm"),
        ("The Papyrus of Ani, Part 21", "阿尼紙草卷・第 21 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod33.htm"),
        ("The Papyrus of Ani, Part 22", "阿尼紙草卷・第 22 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod34.htm"),
        ("The Papyrus of Ani, Part 23", "阿尼紙草卷・第 23 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod35.htm"),
        ("The Papyrus of Ani, Part 24", "阿尼紙草卷・第 24 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod36.htm"),
        ("The Papyrus of Ani, Part 25", "阿尼紙草卷・第 25 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod37.htm"),
        ("The Papyrus of Ani, Part 26", "阿尼紙草卷・第 26 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod38.htm"),
        ("The Papyrus of Ani, Part 27", "阿尼紙草卷・第 27 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod39.htm"),
        ("The Papyrus of Ani, Part 28", "阿尼紙草卷・第 28 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod40.htm"),
        ("The Papyrus of Ani, Part 29", "阿尼紙草卷・第 29 段", "url:https://archive.sacred-texts.com/egy/ebod/ebod41.htm"),
    ],
    "kojiki": [  # sacred-texts.com（Chamberlain 1882）；不存在的段會自動略過
        ("Kojiki, Section 1", "古事記・第 1 段", "url:https://archive.sacred-texts.com/shi/kj/kj001.htm"),
        ("Kojiki, Section 2", "古事記・第 2 段", "url:https://archive.sacred-texts.com/shi/kj/kj002.htm"),
        ("Kojiki, Section 3", "古事記・第 3 段", "url:https://archive.sacred-texts.com/shi/kj/kj003.htm"),
        ("Kojiki, Section 4", "古事記・第 4 段", "url:https://archive.sacred-texts.com/shi/kj/kj004.htm"),
        ("Kojiki, Section 5", "古事記・第 5 段", "url:https://archive.sacred-texts.com/shi/kj/kj005.htm"),
        ("Kojiki, Section 6", "古事記・第 6 段", "url:https://archive.sacred-texts.com/shi/kj/kj006.htm"),
        ("Kojiki, Section 7", "古事記・第 7 段", "url:https://archive.sacred-texts.com/shi/kj/kj007.htm"),
        ("Kojiki, Section 8", "古事記・第 8 段", "url:https://archive.sacred-texts.com/shi/kj/kj008.htm"),
        ("Kojiki, Section 9", "古事記・第 9 段", "url:https://archive.sacred-texts.com/shi/kj/kj009.htm"),
        ("Kojiki, Section 10", "古事記・第 10 段", "url:https://archive.sacred-texts.com/shi/kj/kj010.htm"),
        ("Kojiki, Section 11", "古事記・第 11 段", "url:https://archive.sacred-texts.com/shi/kj/kj011.htm"),
        ("Kojiki, Section 12", "古事記・第 12 段", "url:https://archive.sacred-texts.com/shi/kj/kj012.htm"),
        ("Kojiki, Section 13", "古事記・第 13 段", "url:https://archive.sacred-texts.com/shi/kj/kj013.htm"),
        ("Kojiki, Section 14", "古事記・第 14 段", "url:https://archive.sacred-texts.com/shi/kj/kj014.htm"),
        ("Kojiki, Section 15", "古事記・第 15 段", "url:https://archive.sacred-texts.com/shi/kj/kj015.htm"),
        ("Kojiki, Section 16", "古事記・第 16 段", "url:https://archive.sacred-texts.com/shi/kj/kj016.htm"),
        ("Kojiki, Section 17", "古事記・第 17 段", "url:https://archive.sacred-texts.com/shi/kj/kj017.htm"),
        ("Kojiki, Section 18", "古事記・第 18 段", "url:https://archive.sacred-texts.com/shi/kj/kj018.htm"),
        ("Kojiki, Section 19", "古事記・第 19 段", "url:https://archive.sacred-texts.com/shi/kj/kj019.htm"),
        ("Kojiki, Section 20", "古事記・第 20 段", "url:https://archive.sacred-texts.com/shi/kj/kj020.htm"),
        ("Kojiki, Section 21", "古事記・第 21 段", "url:https://archive.sacred-texts.com/shi/kj/kj021.htm"),
        ("Kojiki, Section 22", "古事記・第 22 段", "url:https://archive.sacred-texts.com/shi/kj/kj022.htm"),
        ("Kojiki, Section 23", "古事記・第 23 段", "url:https://archive.sacred-texts.com/shi/kj/kj023.htm"),
        ("Kojiki, Section 24", "古事記・第 24 段", "url:https://archive.sacred-texts.com/shi/kj/kj024.htm"),
        ("Kojiki, Section 25", "古事記・第 25 段", "url:https://archive.sacred-texts.com/shi/kj/kj025.htm"),
        ("Kojiki, Section 26", "古事記・第 26 段", "url:https://archive.sacred-texts.com/shi/kj/kj026.htm"),
        ("Kojiki, Section 27", "古事記・第 27 段", "url:https://archive.sacred-texts.com/shi/kj/kj027.htm"),
        ("Kojiki, Section 28", "古事記・第 28 段", "url:https://archive.sacred-texts.com/shi/kj/kj028.htm"),
        ("Kojiki, Section 29", "古事記・第 29 段", "url:https://archive.sacred-texts.com/shi/kj/kj029.htm"),
        ("Kojiki, Section 30", "古事記・第 30 段", "url:https://archive.sacred-texts.com/shi/kj/kj030.htm"),
        ("Kojiki, Section 31", "古事記・第 31 段", "url:https://archive.sacred-texts.com/shi/kj/kj031.htm"),
        ("Kojiki, Section 32", "古事記・第 32 段", "url:https://archive.sacred-texts.com/shi/kj/kj032.htm"),
        ("Kojiki, Section 33", "古事記・第 33 段", "url:https://archive.sacred-texts.com/shi/kj/kj033.htm"),
        ("Kojiki, Section 34", "古事記・第 34 段", "url:https://archive.sacred-texts.com/shi/kj/kj034.htm"),
        ("Kojiki, Section 35", "古事記・第 35 段", "url:https://archive.sacred-texts.com/shi/kj/kj035.htm"),
        ("Kojiki, Section 36", "古事記・第 36 段", "url:https://archive.sacred-texts.com/shi/kj/kj036.htm"),
        ("Kojiki, Section 37", "古事記・第 37 段", "url:https://archive.sacred-texts.com/shi/kj/kj037.htm"),
        ("Kojiki, Section 38", "古事記・第 38 段", "url:https://archive.sacred-texts.com/shi/kj/kj038.htm"),
        ("Kojiki, Section 39", "古事記・第 39 段", "url:https://archive.sacred-texts.com/shi/kj/kj039.htm"),
        ("Kojiki, Section 40", "古事記・第 40 段", "url:https://archive.sacred-texts.com/shi/kj/kj040.htm"),
        ("Kojiki, Section 41", "古事記・第 41 段", "url:https://archive.sacred-texts.com/shi/kj/kj041.htm"),
        ("Kojiki, Section 42", "古事記・第 42 段", "url:https://archive.sacred-texts.com/shi/kj/kj042.htm"),
        ("Kojiki, Section 43", "古事記・第 43 段", "url:https://archive.sacred-texts.com/shi/kj/kj043.htm"),
        ("Kojiki, Section 44", "古事記・第 44 段", "url:https://archive.sacred-texts.com/shi/kj/kj044.htm"),
        ("Kojiki, Section 45", "古事記・第 45 段", "url:https://archive.sacred-texts.com/shi/kj/kj045.htm"),
        ("Kojiki, Section 46", "古事記・第 46 段", "url:https://archive.sacred-texts.com/shi/kj/kj046.htm"),
        ("Kojiki, Section 47", "古事記・第 47 段", "url:https://archive.sacred-texts.com/shi/kj/kj047.htm"),
        ("Kojiki, Section 48", "古事記・第 48 段", "url:https://archive.sacred-texts.com/shi/kj/kj048.htm"),
        ("Kojiki, Section 49", "古事記・第 49 段", "url:https://archive.sacred-texts.com/shi/kj/kj049.htm"),
        ("Kojiki, Section 50", "古事記・第 50 段", "url:https://archive.sacred-texts.com/shi/kj/kj050.htm"),
        ("Kojiki, Section 51", "古事記・第 51 段", "url:https://archive.sacred-texts.com/shi/kj/kj051.htm"),
        ("Kojiki, Section 52", "古事記・第 52 段", "url:https://archive.sacred-texts.com/shi/kj/kj052.htm"),
        ("Kojiki, Section 53", "古事記・第 53 段", "url:https://archive.sacred-texts.com/shi/kj/kj053.htm"),
        ("Kojiki, Section 54", "古事記・第 54 段", "url:https://archive.sacred-texts.com/shi/kj/kj054.htm"),
        ("Kojiki, Section 55", "古事記・第 55 段", "url:https://archive.sacred-texts.com/shi/kj/kj055.htm"),
        ("Kojiki, Section 56", "古事記・第 56 段", "url:https://archive.sacred-texts.com/shi/kj/kj056.htm"),
        ("Kojiki, Section 57", "古事記・第 57 段", "url:https://archive.sacred-texts.com/shi/kj/kj057.htm"),
        ("Kojiki, Section 58", "古事記・第 58 段", "url:https://archive.sacred-texts.com/shi/kj/kj058.htm"),
        ("Kojiki, Section 59", "古事記・第 59 段", "url:https://archive.sacred-texts.com/shi/kj/kj059.htm"),
        ("Kojiki, Section 60", "古事記・第 60 段", "url:https://archive.sacred-texts.com/shi/kj/kj060.htm"),
        ("Kojiki, Section 61", "古事記・第 61 段", "url:https://archive.sacred-texts.com/shi/kj/kj061.htm"),
        ("Kojiki, Section 62", "古事記・第 62 段", "url:https://archive.sacred-texts.com/shi/kj/kj062.htm"),
        ("Kojiki, Section 63", "古事記・第 63 段", "url:https://archive.sacred-texts.com/shi/kj/kj063.htm"),
        ("Kojiki, Section 64", "古事記・第 64 段", "url:https://archive.sacred-texts.com/shi/kj/kj064.htm"),
        ("Kojiki, Section 65", "古事記・第 65 段", "url:https://archive.sacred-texts.com/shi/kj/kj065.htm"),
        ("Kojiki, Section 66", "古事記・第 66 段", "url:https://archive.sacred-texts.com/shi/kj/kj066.htm"),
        ("Kojiki, Section 67", "古事記・第 67 段", "url:https://archive.sacred-texts.com/shi/kj/kj067.htm"),
        ("Kojiki, Section 68", "古事記・第 68 段", "url:https://archive.sacred-texts.com/shi/kj/kj068.htm"),
        ("Kojiki, Section 69", "古事記・第 69 段", "url:https://archive.sacred-texts.com/shi/kj/kj069.htm"),
        ("Kojiki, Section 70", "古事記・第 70 段", "url:https://archive.sacred-texts.com/shi/kj/kj070.htm"),
        ("Kojiki, Section 71", "古事記・第 71 段", "url:https://archive.sacred-texts.com/shi/kj/kj071.htm"),
        ("Kojiki, Section 72", "古事記・第 72 段", "url:https://archive.sacred-texts.com/shi/kj/kj072.htm"),
        ("Kojiki, Section 73", "古事記・第 73 段", "url:https://archive.sacred-texts.com/shi/kj/kj073.htm"),
        ("Kojiki, Section 74", "古事記・第 74 段", "url:https://archive.sacred-texts.com/shi/kj/kj074.htm"),
        ("Kojiki, Section 75", "古事記・第 75 段", "url:https://archive.sacred-texts.com/shi/kj/kj075.htm"),
        ("Kojiki, Section 76", "古事記・第 76 段", "url:https://archive.sacred-texts.com/shi/kj/kj076.htm"),
        ("Kojiki, Section 77", "古事記・第 77 段", "url:https://archive.sacred-texts.com/shi/kj/kj077.htm"),
        ("Kojiki, Section 78", "古事記・第 78 段", "url:https://archive.sacred-texts.com/shi/kj/kj078.htm"),
        ("Kojiki, Section 79", "古事記・第 79 段", "url:https://archive.sacred-texts.com/shi/kj/kj079.htm"),
        ("Kojiki, Section 80", "古事記・第 80 段", "url:https://archive.sacred-texts.com/shi/kj/kj080.htm"),
        ("Kojiki, Section 81", "古事記・第 81 段", "url:https://archive.sacred-texts.com/shi/kj/kj081.htm"),
        ("Kojiki, Section 82", "古事記・第 82 段", "url:https://archive.sacred-texts.com/shi/kj/kj082.htm"),
        ("Kojiki, Section 83", "古事記・第 83 段", "url:https://archive.sacred-texts.com/shi/kj/kj083.htm"),
        ("Kojiki, Section 84", "古事記・第 84 段", "url:https://archive.sacred-texts.com/shi/kj/kj084.htm"),
        ("Kojiki, Section 85", "古事記・第 85 段", "url:https://archive.sacred-texts.com/shi/kj/kj085.htm"),
        ("Kojiki, Section 86", "古事記・第 86 段", "url:https://archive.sacred-texts.com/shi/kj/kj086.htm"),
        ("Kojiki, Section 87", "古事記・第 87 段", "url:https://archive.sacred-texts.com/shi/kj/kj087.htm"),
        ("Kojiki, Section 88", "古事記・第 88 段", "url:https://archive.sacred-texts.com/shi/kj/kj088.htm"),
        ("Kojiki, Section 89", "古事記・第 89 段", "url:https://archive.sacred-texts.com/shi/kj/kj089.htm"),
        ("Kojiki, Section 90", "古事記・第 90 段", "url:https://archive.sacred-texts.com/shi/kj/kj090.htm"),
        ("Kojiki, Section 91", "古事記・第 91 段", "url:https://archive.sacred-texts.com/shi/kj/kj091.htm"),
        ("Kojiki, Section 92", "古事記・第 92 段", "url:https://archive.sacred-texts.com/shi/kj/kj092.htm"),
        ("Kojiki, Section 93", "古事記・第 93 段", "url:https://archive.sacred-texts.com/shi/kj/kj093.htm"),
        ("Kojiki, Section 94", "古事記・第 94 段", "url:https://archive.sacred-texts.com/shi/kj/kj094.htm"),
        ("Kojiki, Section 95", "古事記・第 95 段", "url:https://archive.sacred-texts.com/shi/kj/kj095.htm"),
        ("Kojiki, Section 96", "古事記・第 96 段", "url:https://archive.sacred-texts.com/shi/kj/kj096.htm"),
        ("Kojiki, Section 97", "古事記・第 97 段", "url:https://archive.sacred-texts.com/shi/kj/kj097.htm"),
        ("Kojiki, Section 98", "古事記・第 98 段", "url:https://archive.sacred-texts.com/shi/kj/kj098.htm"),
        ("Kojiki, Section 99", "古事記・第 99 段", "url:https://archive.sacred-texts.com/shi/kj/kj099.htm"),
        ("Kojiki, Section 100", "古事記・第 100 段", "url:https://archive.sacred-texts.com/shi/kj/kj100.htm"),
        ("Kojiki, Section 101", "古事記・第 101 段", "url:https://archive.sacred-texts.com/shi/kj/kj101.htm"),
        ("Kojiki, Section 102", "古事記・第 102 段", "url:https://archive.sacred-texts.com/shi/kj/kj102.htm"),
        ("Kojiki, Section 103", "古事記・第 103 段", "url:https://archive.sacred-texts.com/shi/kj/kj103.htm"),
        ("Kojiki, Section 104", "古事記・第 104 段", "url:https://archive.sacred-texts.com/shi/kj/kj104.htm"),
        ("Kojiki, Section 105", "古事記・第 105 段", "url:https://archive.sacred-texts.com/shi/kj/kj105.htm"),
        ("Kojiki, Section 106", "古事記・第 106 段", "url:https://archive.sacred-texts.com/shi/kj/kj106.htm"),
        ("Kojiki, Section 107", "古事記・第 107 段", "url:https://archive.sacred-texts.com/shi/kj/kj107.htm"),
        ("Kojiki, Section 108", "古事記・第 108 段", "url:https://archive.sacred-texts.com/shi/kj/kj108.htm"),
        ("Kojiki, Section 109", "古事記・第 109 段", "url:https://archive.sacred-texts.com/shi/kj/kj109.htm"),
        ("Kojiki, Section 110", "古事記・第 110 段", "url:https://archive.sacred-texts.com/shi/kj/kj110.htm"),
        ("Kojiki, Section 111", "古事記・第 111 段", "url:https://archive.sacred-texts.com/shi/kj/kj111.htm"),
        ("Kojiki, Section 112", "古事記・第 112 段", "url:https://archive.sacred-texts.com/shi/kj/kj112.htm"),
        ("Kojiki, Section 113", "古事記・第 113 段", "url:https://archive.sacred-texts.com/shi/kj/kj113.htm"),
        ("Kojiki, Section 114", "古事記・第 114 段", "url:https://archive.sacred-texts.com/shi/kj/kj114.htm"),
        ("Kojiki, Section 115", "古事記・第 115 段", "url:https://archive.sacred-texts.com/shi/kj/kj115.htm"),
        ("Kojiki, Section 116", "古事記・第 116 段", "url:https://archive.sacred-texts.com/shi/kj/kj116.htm"),
        ("Kojiki, Section 117", "古事記・第 117 段", "url:https://archive.sacred-texts.com/shi/kj/kj117.htm"),
        ("Kojiki, Section 118", "古事記・第 118 段", "url:https://archive.sacred-texts.com/shi/kj/kj118.htm"),
        ("Kojiki, Section 119", "古事記・第 119 段", "url:https://archive.sacred-texts.com/shi/kj/kj119.htm"),
        ("Kojiki, Section 120", "古事記・第 120 段", "url:https://archive.sacred-texts.com/shi/kj/kj120.htm"),
        ("Kojiki, Section 121", "古事記・第 121 段", "url:https://archive.sacred-texts.com/shi/kj/kj121.htm"),
        ("Kojiki, Section 122", "古事記・第 122 段", "url:https://archive.sacred-texts.com/shi/kj/kj122.htm"),
        ("Kojiki, Section 123", "古事記・第 123 段", "url:https://archive.sacred-texts.com/shi/kj/kj123.htm"),
        ("Kojiki, Section 124", "古事記・第 124 段", "url:https://archive.sacred-texts.com/shi/kj/kj124.htm"),
        ("Kojiki, Section 125", "古事記・第 125 段", "url:https://archive.sacred-texts.com/shi/kj/kj125.htm"),
        ("Kojiki, Section 126", "古事記・第 126 段", "url:https://archive.sacred-texts.com/shi/kj/kj126.htm"),
        ("Kojiki, Section 127", "古事記・第 127 段", "url:https://archive.sacred-texts.com/shi/kj/kj127.htm"),
        ("Kojiki, Section 128", "古事記・第 128 段", "url:https://archive.sacred-texts.com/shi/kj/kj128.htm"),
        ("Kojiki, Section 129", "古事記・第 129 段", "url:https://archive.sacred-texts.com/shi/kj/kj129.htm"),
        ("Kojiki, Section 130", "古事記・第 130 段", "url:https://archive.sacred-texts.com/shi/kj/kj130.htm"),
        ("Kojiki, Section 131", "古事記・第 131 段", "url:https://archive.sacred-texts.com/shi/kj/kj131.htm"),
        ("Kojiki, Section 132", "古事記・第 132 段", "url:https://archive.sacred-texts.com/shi/kj/kj132.htm"),
        ("Kojiki, Section 133", "古事記・第 133 段", "url:https://archive.sacred-texts.com/shi/kj/kj133.htm"),
        ("Kojiki, Section 134", "古事記・第 134 段", "url:https://archive.sacred-texts.com/shi/kj/kj134.htm"),
        ("Kojiki, Section 135", "古事記・第 135 段", "url:https://archive.sacred-texts.com/shi/kj/kj135.htm"),
        ("Kojiki, Section 136", "古事記・第 136 段", "url:https://archive.sacred-texts.com/shi/kj/kj136.htm"),
        ("Kojiki, Section 137", "古事記・第 137 段", "url:https://archive.sacred-texts.com/shi/kj/kj137.htm"),
        ("Kojiki, Section 138", "古事記・第 138 段", "url:https://archive.sacred-texts.com/shi/kj/kj138.htm"),
        ("Kojiki, Section 139", "古事記・第 139 段", "url:https://archive.sacred-texts.com/shi/kj/kj139.htm"),
        ("Kojiki, Section 140", "古事記・第 140 段", "url:https://archive.sacred-texts.com/shi/kj/kj140.htm"),
        ("Kojiki, Section 141", "古事記・第 141 段", "url:https://archive.sacred-texts.com/shi/kj/kj141.htm"),
        ("Kojiki, Section 142", "古事記・第 142 段", "url:https://archive.sacred-texts.com/shi/kj/kj142.htm"),
        ("Kojiki, Section 143", "古事記・第 143 段", "url:https://archive.sacred-texts.com/shi/kj/kj143.htm"),
        ("Kojiki, Section 144", "古事記・第 144 段", "url:https://archive.sacred-texts.com/shi/kj/kj144.htm"),
        ("Kojiki, Section 145", "古事記・第 145 段", "url:https://archive.sacred-texts.com/shi/kj/kj145.htm"),
        ("Kojiki, Section 146", "古事記・第 146 段", "url:https://archive.sacred-texts.com/shi/kj/kj146.htm"),
        ("Kojiki, Section 147", "古事記・第 147 段", "url:https://archive.sacred-texts.com/shi/kj/kj147.htm"),
        ("Kojiki, Section 148", "古事記・第 148 段", "url:https://archive.sacred-texts.com/shi/kj/kj148.htm"),
        ("Kojiki, Section 149", "古事記・第 149 段", "url:https://archive.sacred-texts.com/shi/kj/kj149.htm"),
        ("Kojiki, Section 150", "古事記・第 150 段", "url:https://archive.sacred-texts.com/shi/kj/kj150.htm"),
        ("Kojiki, Section 151", "古事記・第 151 段", "url:https://archive.sacred-texts.com/shi/kj/kj151.htm"),
        ("Kojiki, Section 152", "古事記・第 152 段", "url:https://archive.sacred-texts.com/shi/kj/kj152.htm"),
        ("Kojiki, Section 153", "古事記・第 153 段", "url:https://archive.sacred-texts.com/shi/kj/kj153.htm"),
        ("Kojiki, Section 154", "古事記・第 154 段", "url:https://archive.sacred-texts.com/shi/kj/kj154.htm"),
        ("Kojiki, Section 155", "古事記・第 155 段", "url:https://archive.sacred-texts.com/shi/kj/kj155.htm"),
        ("Kojiki, Section 156", "古事記・第 156 段", "url:https://archive.sacred-texts.com/shi/kj/kj156.htm"),
        ("Kojiki, Section 157", "古事記・第 157 段", "url:https://archive.sacred-texts.com/shi/kj/kj157.htm"),
        ("Kojiki, Section 158", "古事記・第 158 段", "url:https://archive.sacred-texts.com/shi/kj/kj158.htm"),
        ("Kojiki, Section 159", "古事記・第 159 段", "url:https://archive.sacred-texts.com/shi/kj/kj159.htm"),
        ("Kojiki, Section 160", "古事記・第 160 段", "url:https://archive.sacred-texts.com/shi/kj/kj160.htm"),
        ("Kojiki, Section 161", "古事記・第 161 段", "url:https://archive.sacred-texts.com/shi/kj/kj161.htm"),
        ("Kojiki, Section 162", "古事記・第 162 段", "url:https://archive.sacred-texts.com/shi/kj/kj162.htm"),
        ("Kojiki, Section 163", "古事記・第 163 段", "url:https://archive.sacred-texts.com/shi/kj/kj163.htm"),
        ("Kojiki, Section 164", "古事記・第 164 段", "url:https://archive.sacred-texts.com/shi/kj/kj164.htm"),
        ("Kojiki, Section 165", "古事記・第 165 段", "url:https://archive.sacred-texts.com/shi/kj/kj165.htm"),
        ("Kojiki, Section 166", "古事記・第 166 段", "url:https://archive.sacred-texts.com/shi/kj/kj166.htm"),
        ("Kojiki, Section 167", "古事記・第 167 段", "url:https://archive.sacred-texts.com/shi/kj/kj167.htm"),
        ("Kojiki, Section 168", "古事記・第 168 段", "url:https://archive.sacred-texts.com/shi/kj/kj168.htm"),
        ("Kojiki, Section 169", "古事記・第 169 段", "url:https://archive.sacred-texts.com/shi/kj/kj169.htm"),
        ("Kojiki, Section 170", "古事記・第 170 段", "url:https://archive.sacred-texts.com/shi/kj/kj170.htm"),
        ("Kojiki, Section 171", "古事記・第 171 段", "url:https://archive.sacred-texts.com/shi/kj/kj171.htm"),
        ("Kojiki, Section 172", "古事記・第 172 段", "url:https://archive.sacred-texts.com/shi/kj/kj172.htm"),
        ("Kojiki, Section 173", "古事記・第 173 段", "url:https://archive.sacred-texts.com/shi/kj/kj173.htm"),
        ("Kojiki, Section 174", "古事記・第 174 段", "url:https://archive.sacred-texts.com/shi/kj/kj174.htm"),
        ("Kojiki, Section 175", "古事記・第 175 段", "url:https://archive.sacred-texts.com/shi/kj/kj175.htm"),
        ("Kojiki, Section 176", "古事記・第 176 段", "url:https://archive.sacred-texts.com/shi/kj/kj176.htm"),
        ("Kojiki, Section 177", "古事記・第 177 段", "url:https://archive.sacred-texts.com/shi/kj/kj177.htm"),
        ("Kojiki, Section 178", "古事記・第 178 段", "url:https://archive.sacred-texts.com/shi/kj/kj178.htm"),
        ("Kojiki, Section 179", "古事記・第 179 段", "url:https://archive.sacred-texts.com/shi/kj/kj179.htm"),
        ("Kojiki, Section 180", "古事記・第 180 段", "url:https://archive.sacred-texts.com/shi/kj/kj180.htm"),
        ("Kojiki, Section 181", "古事記・第 181 段", "url:https://archive.sacred-texts.com/shi/kj/kj181.htm"),
        ("Kojiki, Section 182", "古事記・第 182 段", "url:https://archive.sacred-texts.com/shi/kj/kj182.htm"),
        ("Kojiki, Section 183", "古事記・第 183 段", "url:https://archive.sacred-texts.com/shi/kj/kj183.htm"),
        ("Kojiki, Section 184", "古事記・第 184 段", "url:https://archive.sacred-texts.com/shi/kj/kj184.htm"),
        ("Kojiki, Section 185", "古事記・第 185 段", "url:https://archive.sacred-texts.com/shi/kj/kj185.htm"),
    ],
    "engels-utopian": [  # marxists.org（Aveling 譯 1892）
        ("Socialism: Utopian and Scientific, Part I", "社會主義從空想到科學的發展・第 1 部分", "url:https://www.marxists.org/archive/marx/works/1880/soc-utop/ch01.htm"),
        ("Socialism: Utopian and Scientific, Part II", "社會主義從空想到科學的發展・第 2 部分", "url:https://www.marxists.org/archive/marx/works/1880/soc-utop/ch02.htm"),
        ("Socialism: Utopian and Scientific, Part III", "社會主義從空想到科學的發展・第 3 部分", "url:https://www.marxists.org/archive/marx/works/1880/soc-utop/ch03.htm"),
    ],
    "mencius": [  # 每章一個維基文庫來源（Legge 譯，1895）
        ("Mencius, Book 1: Liang Hui Wang I", "孟子・梁惠王上", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter1"),
        ("Mencius, Book 2: Liang Hui Wang II", "孟子・梁惠王下", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter2"),
        ("Mencius, Book 3: Gong Sun Chou I", "孟子・公孫丑上", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter3"),
        ("Mencius, Book 4: Gong Sun Chou II", "孟子・公孫丑下", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter4"),
        ("Mencius, Book 5: Teng Wen Gong I", "孟子・滕文公上", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter5"),
        ("Mencius, Book 6: Teng Wen Gong II", "孟子・滕文公下", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter6"),
        ("Mencius, Book 7: Li Lou I", "孟子・離婁上", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter7"),
        ("Mencius, Book 8: Li Lou II", "孟子・離婁下", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter8"),
        ("Mencius, Book 9: Wan Zhang I", "孟子・萬章上", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter9"),
        ("Mencius, Book 10: Wan Zhang II", "孟子・萬章下", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter10"),
        ("Mencius, Book 11: Gaozi I", "孟子・告子上", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter11"),
        ("Mencius, Book 12: Gaozi II", "孟子・告子下", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter12"),
        ("Mencius, Book 13: Jin Xin I", "孟子・盡心上", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter13"),
        ("Mencius, Book 14: Jin Xin II", "孟子・盡心下", "ws:The Chinese Classics/Volume 2/The Works of Mencius/chapter14"),
    ],
    "speeches-asia": [
        ("Response to Welcome, World's Parliament of Religions (1893) — Swami Vivekananda", "🇮🇳 辨喜：芝加哥世界宗教大會致詞（1893）", "ws:The Complete Works of Swami Vivekananda/Volume 1/Addresses at The Parliament of Religions/Response to Welcome"),
        ("Where the Mind Is Without Fear (1912) — Rabindranath Tagore", "🇮🇳 泰戈爾：心無所懼的地方（1912）", "text:" + TAGORE35),
    ],
    "speeches-world": [
        ("Speech to the Troops at Tilbury (1588) — Elizabeth I", "🇬🇧 伊莉莎白一世：提爾伯里演說（1588）", "ws:Speech to the Troops at Tilbury"),
        ("No Man Is an Island (1624) — John Donne", "🇬🇧 約翰・鄧恩：沒有人是一座孤島（1624）", "text:" + DONNE),
        ("Declaration of the Rights of Man and of Citizens (1789, tr. Thomas Paine)", "🇫🇷 法國人權宣言（1789，潘恩英譯）", "pg:3742|Representatives of the people of France formed into a National Assembly|just indemnity"),
        ("Preamble to the Australian Constitution (1900)", "🇦🇺 澳洲憲法前言（1900）", "text:" + AU_PREAMBLE),
        ("Freedom or Death (1913) — Emmeline Pankhurst", "🇬🇧 潘克斯特：不自由，毋寧死（1913，女性投票權運動；Fordham 現代史資料庫）", "url:https://sourcebooks.web.fordham.edu/mod/1913pankhurst.asp"),
        ("On Saving Time (c. 65) — Seneca, Letter 1 to Lucilius", "🏛️ 塞內卡：給盧基里烏斯的第一封信〈論珍惜時間〉（約 65 年）", "ws:Moral letters to Lucilius/Letter 1"),
    ],
    "speeches": [
        ("The Gettysburg Address (1863) — Abraham Lincoln", "林肯：蓋茲堡演說（1863）", "text:" + GETTYSBURG),
        ("Preamble to the Constitution (1787)", "美國憲法前言（1787）", "text:" + PREAMBLE),
        ("The Declaration of Independence (1776)", "美國獨立宣言（1776）", "pg:1|When in the Course of human events|our sacred Honor"),
        ("Inaugural Address (1961) — John F. Kennedy", "甘迺迪就職演說（1961）", "pg:3"),
        ("First Inaugural Address (1933) — Franklin D. Roosevelt", "小羅斯福第一次就職演說（1933）", "ws:Franklin Roosevelt's First Inaugural Address"),
        ("Second Inaugural Address (1865) — Abraham Lincoln", "林肯第二次就職演說（1865）", "ws:Abraham Lincoln's Second Inaugural Address"),
        ("House Divided Speech (1858) — Abraham Lincoln", "林肯：分裂之家演說（1858）", "ws:Life and Works of Abraham Lincoln/Volume 4/A House Divided Against Itself Cannot Stand"),
        ("The Emancipation Proclamation (1863)", "解放奴隸宣言（1863）", "pg:22082|day of September, A.D. 1862|Secretary of State"),
        ("The Fourteen Points (1918) — Woodrow Wilson", "威爾遜：十四點和平原則（1918）", "ws:Fourteen Points Speech"),
        ("Give Me Liberty, or Give Me Death! (1775) — Patrick Henry", "派翠克・亨利：不自由，毋寧死（1775）", "pg:6"),
        ("Farewell Address (1796) — George Washington", "華盛頓告別演說（1796）", "ws:Washington's Farewell Address"),
    ],
}


def wiki_clean(t):
    """維基文庫的原始碼 → 純文字"""
    for _ in range(5):
        t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    t = re.sub(r"<br\s*/?>", "\n", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"\[\[(File|Image|Category):[^\]]*\]\]", "", t)
    t = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"\[\[([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", t)
    t = t.replace("'''", "").replace("''", "")
    t = re.sub(r"^\s*[=:;*#].*$", "", t, flags=re.M)
    t = re.sub(r"__[A-Z]+__", "", t)
    t = re.sub(r"\{\||\|\}|^\|.*$", "", t, flags=re.M)
    return t


# ---------- 用 HTML 版切章節（古騰堡的 HTML 有 h2／h3 標題，比純文字可靠）----------
from html.parser import HTMLParser

BLOCK = {"p", "h1", "h2", "h3", "h4", "h5", "dd", "li", "blockquote"}
SKIP = {"table", "pre", "script", "style", "head", "title", "nav"}


class Blocks(HTMLParser):
    """HTML → [(種類, 文字)]；種類是 h1～h5 或 p。表格（多半是目錄）、pre、頁首頁尾、維基文庫的導覽框都跳過"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.buf, self.kind, self.skip, self.stack = [], [], None, 0, []

    def flush(self):
        t = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        if t and self.kind:
            self.out.append((self.kind, t))
        self.buf, self.kind = [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get("class") or "") + " " + (a.get("id") or "")
        bad = tag in SKIP or re.search(r"pg-header|pg-footer|pgheader|toc|wst-header|ws-header|headertemplate|ws-noexport|mw-editsection|reference|noprint|footnote|pagenum|catlinks", cls)
        if tag in ("br", "img", "hr", "meta", "link", "input"):
            if tag == "br":
                self.buf.append(" ")
            return
        self.stack.append(bool(bad))
        if bad:
            self.skip += 1
            return
        if self.skip:
            return
        if tag in BLOCK or (tag == "div" and "stanza" in cls):
            self.flush()
            self.kind = tag if tag.startswith("h") else "p"

    def handle_endtag(self, tag):
        if tag in ("br", "img", "hr", "meta", "link", "input"):
            return
        if not self.stack:
            return
        bad = self.stack.pop()
        if bad:
            self.skip -= 1
            return
        if not self.skip and (tag in BLOCK or tag == "div"):
            self.flush()

    def handle_data(self, d):
        if not self.skip and self.kind:
            self.buf.append(d)


def html_blocks(html):
    a = re.search(r"\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG[^*]*\*\*\*", html, re.I)
    b = re.search(r"\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG", html, re.I)
    if a:
        html = html[a.end():b.start() if b else len(html)]
    p = Blocks()
    p.feed(html)
    p.flush()
    return [(k, t) for k, t in p.out if not re.fullmatch(r"[\W\d_]*", t) and not re.match(r"^\[?(illustration|picture|footnote)", t, re.I)]


JUNK = re.compile(r"^(table of )?contents\b|^list of illustrations|^illustrations\b|^index\b|^glossary|^notes$|^footnotes|^transcriber|^index to|^errata", re.I)
NUMERAL = re.compile(r"^(chapter |part |book |section )?([ivxlc]+|\d+)\.?$", re.I)


def split_big(chaps, limit=12000, size=5000):
    """一章超過 limit 字就照段落切成約 size 字的幾個部分（標題加 Part 2、Part 3…）"""
    out = []
    for c in chaps:
        if c["words"] <= limit:
            out.append(c)
            continue
        parts, cur, w = [], [], 0
        for p in c["paras"]:
            cur.append(p)
            w += len(p.split())
            if w >= size:
                parts.append((cur, w))
                cur, w = [], 0
        if cur:
            if parts and w < size // 3:
                parts[-1] = (parts[-1][0] + cur, parts[-1][1] + w)
            else:
                parts.append((cur, w))
        for k, (ps, w) in enumerate(parts, 1):
            out.append({"title": c["title"] if k == 1 else f"{c['title']} (Part {k})", "paras": ps, "words": w})
    return out


def clean_title(t):
    """拿掉章名裡的註腳編號：「SURA1 XCVI.-THICK BLOOD」「The Fiend.[18]」"""
    t = re.sub(r"\s*\[\d+\]", "", t)
    t = re.sub(r"(?<=[A-Z])\d{1,2}(?=[\s.,:;\-]|$)", "", t)
    t = re.sub(r"(?<=\.)\d{1,2}(?=-)", "", t)
    t = re.sub(r"\.-(?=\S)", ". — ", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def html_chapters(blocks):
    """選一層標題（h1～h4）當章節"""
    levels = []
    LABEL = re.compile(r"^chapter\s+([ivxlc]+|\d+|[a-z]+)\.?$", re.I)
    FRONT = re.compile(r"^(preface|introduction|introductory|contents|translator|editor|foreword|prefatory|note)", re.I)
    for lv in ("h1", "h2", "h3", "h4"):
        chaps, cur, named, label, parent = [], None, "", "", ""
        seen = {}
        for k, t in blocks:
            if k == lv:
                seen[t.strip()] = seen.get(t.strip(), 0) + 1
        for i, (k, t) in enumerate(blocks):
            t = t.strip()
            if k.startswith("h") and k != lv and LABEL.match(t) and k[1] > lv[1] and (i + 1 < len(blocks) and blocks[i + 1][0] == lv):
                label = t  # 「Chapter I」標籤在章名的前一行、層級比章名低（中國神話這種排法）
                continue
            if k == lv:
                if NUMERAL.match(t) and named and not FRONT.match(named):
                    title = f"{named} — {t}"  # 只有編號的標題（I、II）前面加上它所屬的故事名
                elif re.match(r"^scene\b", t, re.I) and re.match(r"^act\b", parent, re.I):
                    title = f"{parent.rstrip('.')} — {t}"  # 劇本：「ACT I — SCENE II. …」
                else:
                    title = f"{label} — {t}" if label else t
                    if not NUMERAL.match(t):
                        named = t
                label = ""
                cur = {"title": title, "paras": [], "words": 0}
                chaps.append(cur)
            elif k.startswith("h") and k < lv:
                cur = None  # PART 標題、書名之類的上層標題，不算內文
                named = parent = t
            elif cur is None:
                continue
            elif k.startswith("h") and k > lv and not cur["paras"] and len(t) < 90 and " — " not in cur["title"] and (not NUMERAL.match(t) or seen.get(cur["title"], 0) >= 3):
                # 下一行的章名；每章標題都一樣（都是書名）就直接用下一行當章名
                cur["title"] = t if seen.get(cur["title"], 0) >= 3 else cur["title"] + " — " + t
            elif not cur["paras"] and seen.get(cur["title"], 0) >= 3 and len(t) < 120 and re.match(r"^(chapter|book|part)\b", t, re.I):
                cur["title"] = t  # 每章標題都是書名（紅樓夢），章號寫在第一段，就用它當章名
            else:
                cur["paras"].append(t)
                cur["words"] += len(t.split())
        for c in chaps:
            c["title"] = clean_title(c["title"])
        chaps = [c for c in chaps if not JUNK.search(c["title"].split(" — ")[-1].strip())]  # 目錄、插圖列表、索引、名詞解釋不算一章
        merged = []
        for c in chaps:
            # 太短的段落（寓言、小節）併進前一章，但前一章已經很長就另開一章，避免整本書變成一大章
            if c["words"] < 300 and merged and merged[-1]["words"] < 2500:
                merged[-1]["paras"] += [c["title"]] + c["paras"]
                merged[-1]["words"] += c["words"]
                continue
            merged.append(c)
        levels.append([c for c in merged if c["words"] >= 300])  # 併完還是很短的（目錄、前言標題）不算一章
    # 選最上層、切得出 8 章以上的那層（真正的「章」），太長的章再切成幾個部分；
    # 以前選「章數最多」那層，會把神話集每章裡的小標題當成章，切成一百多章
    for merged in levels:
        if len(merged) >= 8:
            return split_big(merged)
    return split_big(max(levels, key=len)) if levels else []


def fetch_html(url):
    req = urllib.request.Request(url, headers={"User-Agent": "english-practice-app (learning; contact via GitHub)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def gutenberg_html_chapters(n):
    for url in (f"https://www.gutenberg.org/cache/epub/{n}/pg{n}-images.html", f"https://www.gutenberg.org/files/{n}/{n}-h/{n}-h.htm"):
        try:
            ch = html_chapters(html_blocks(fetch_html(url)))
            if ch:
                return ch
        except Exception:  # noqa: BLE001
            continue
    return []


def _slice(ps, start, end, src):
    """只留 start 那段到 end 那段（找不到就報錯，不要把整頁雜項當成內文）"""
    ps = [re.sub(r"\s+", " ", t).strip() for t in ps]
    key = lambda t: " ".join(re.sub(r"[^a-z0-9]+", " ", t.lower()).split())  # 只比字，不管大小寫和標點
    if start:
        i = next((i for i, t in enumerate(ps) if key(start) in key(t)), None)
        if i is None:
            raise ValueError(f"找不到開頭「{start}」：{src}")
        ps = ps[i:]
    if end:
        j = next((i for i, t in enumerate(ps) if key(end) in key(t)), None)
        if j is None:
            raise ValueError(f"找不到結尾「{end}」：{src}")
        ps = ps[:j + 1]
    return ps


def fetch_part(src):
    """來源：text:原文、pg:編號、ws:維基文庫頁名、url:網址；pg／ws／url 後面可以加 |開頭那句|結尾那句"""
    kind, _, v = src.partition(":")
    if kind == "text":
        return v
    v, _, rest = v.partition("|")
    start, _, end = rest.partition("|")
    if kind == "pg":
        ps = [p.strip() for p in re.split(r"\n\s*\n", strip_gutenberg(fetch_text(int(v)))) if p.strip()]
    elif kind == "ws":
        url = "https://en.wikisource.org/w/index.php?" + urllib.parse.urlencode({"title": v, "action": "render"})
        ps = [t for k, t in html_blocks(fetch_html(url)) if k == "p"]
    elif kind == "url":
        ps = [t for k, t in html_blocks(fetch_html(v)) if k == "p"]
        # 網站的導覽字（psychclassics 的「(Return to Menu)」、「Classics in the History of Psychology」）不算內文
        ps = [t for t in ps if not re.match(r"^\W*(return to|back to)\b", t.strip(), re.I) and "Classics in the History of Psychology" not in t]
    else:
        raise ValueError(src)
    return "\n\n".join(_slice(ps, start, end, src))


def build_collection(root, bid):
    d = root / bid
    d.mkdir(parents=True, exist_ok=True)
    # 重抓時保留已經翻好的句子（同一句英文 → 原本的中文）
    old = {}
    for f in chapter_files(d):
        for l in (load(f, {}) or {}).get("lines", []):
            if l.get("zh"):
                old[l["en"]] = l["zh"]
    out = []
    for title, zh, src in COLLECTIONS[bid]:
        if src.startswith("url:"):
            time.sleep(0.4)  # 別的網站一頁一頁抓，慢一點比較禮貌
        try:
            try:
                paras = paragraphs(fetch_part(src))
            except Exception:  # noqa: BLE001
                # 維基文庫子頁名稱有的補 0（chapter01），有的不補（chapter10）：補 0 再試一次
                m = re.match(r"(ws:.*?)(\d)(\|.*)?$", src)
                if not m:
                    raise
                paras = paragraphs(fetch_part(m.group(1) + "0" + m.group(2) + (m.group(3) or "")))
        except Exception as e:  # noqa: BLE001
            print(f"  {zh}：抓不到（{e}）", flush=True)
            continue
        # 古騰堡的篇名、作者行（全大寫或很短的開頭行）拿掉
        while paras and (len(paras[0].split()) <= 12 and not re.search(r"[.!?]$", paras[0])):
            paras = paras[1:]
        if not paras:
            continue
        k = len(out) + 1
        lines = []
        for p in paras:
            ss = sentences(p)
            for q, x in enumerate(ss):
                lines.append({"en": x, "zh": old.get(x, ""), **({"para": True} if q == len(ss) - 1 else {})})
        save(d / f"{k}.json", {"title": title, "zh_title": zh, "lines": lines})
        out.append({"n": k, "title": title, "zh_title": zh, "words": sum(len(p.split()) for p in paras), "lines": len(lines)})
    return out


# 有些書的章節標題格式比較特別：(額外的標題規則, 版本)；改了規則就把版本加 1，那本書會重新下載切章節
CAPS = r"^[A-Z][A-Z'’\"“” ,.!?&-]{3,60}$"  # 全大寫的篇名（短篇集：THE HAPPY PRINCE、MOWGLI'S BROTHERS）
SPECIAL = {"watson-behaviorist": (None, 2), "sawyer-detective": (None, 2), "watson-emotion": (None, 2), "james-emotion": (None, 2), "dewey-reflex": (None, 2), "tao-te-ching": ("PARA:numseq", 3), "zhuangzi": (None, 2), "gita": (None, 2), "red-chamber": (None, 5), "red-chamber-2": (None, 5), "koran": (None, 2), "russian-fairy": (None, 2), "mencius": (None, 2), "great-learning": (None, 2), "golden-bough": (None, 2), "leaves-grass": (None, 3), "cellini": (None, 4), "hamlet": (None, 2), "macbeth": (None, 2), "romeo-juliet": (None, 2), "king-lear": (None, 2), "midsummer": (None, 2), "merchant-venice": (None, 2), "julius-caesar": (None, 2),
           "treasure-island": (r"^[IVXLC]+$", 2), "lawson": (CAPS, 1), "four-million": (CAPS, 1), "apology": (CAPS, 1),
           # 第一次用純文字切錯的，改用 HTML 版重抓（版本 2）
           "happy-prince": (None, 2), "jungle-book": (None, 2),
           "bushido": (None, 2), "analects": (None, 2), "paterson": (None, 2),
           "douglass": (None, 2), "dot-kangaroo": (None, 2), "gitanjali": ("PARTS", 2),
           "speeches": (None, 5), "speeches-world": (None, 5),
           # 2026-12-15：改了選章節那層的規則（神話集切太細、富蘭克林／黑神駒／伊索切太粗），重抓（翻好的句子會保留）
           "norse": (None, 3), "black-beauty": (None, 2), "aesop": (None, 3), "franklin": ("PARTS", 3),
           # 2026-12-15 晚上：去掉目錄／索引章、只有編號的章名加故事名、太長的章切開、名篇來源修正
           "little-women": (None, 2), "tolstoy": (None, 4), "chekhov": (None, 4), "meditations": (None, 3),
           # 2026-12-16：中國神話章名在 h1、托爾斯泰小節前面加故事名、契訶夫小節不當副標題
           "china-myths": (None, 4)}

SENT_RE = re.compile(ABBR + r"(?:(?<=[.!?])|(?<=[.!?][\"'”’)]))\s+(?=[\"'“‘(]*[A-Z])")


def fetch_text(n):
    for url in (f"https://www.gutenberg.org/cache/epub/{n}/pg{n}.txt", f"https://www.gutenberg.org/files/{n}/{n}-0.txt", f"https://www.gutenberg.org/files/{n}/{n}.txt"):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "english-practice-app (learning; contact via GitHub)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8-sig", errors="replace")
        except Exception as e:  # noqa: BLE001
            err = e
    raise RuntimeError(f"下載不到古騰堡 {n}：{err}")


def strip_gutenberg(t):
    t = t.replace("\r\n", "\n")
    a = re.search(r"\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG.*?\*\*\*", t, re.I)
    b = re.search(r"\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG", t, re.I)
    t = t[a.end() if a else 0:b.start() if b else len(t)]
    # 舊版古騰堡的「小字說明」結尾（*END*THE SMALL PRINT!…*Ver.10/04/01*END*，可能斷成兩行）：切到最後一個 *END* 之後
    ms = [m for m in re.finditer(r"^.*\*END\*.*$", t[:60000], re.M) if re.search(r"small print|Ver\.\d+/\d+/\d+\*END\*", t[:m.end()], re.I)]
    if ms:
        t = t[ms[-1].end():]
    return t


def paragraphs(block):
    out = []
    for p in re.split(r"\n\s*\n", block):
        p = re.sub(r"\s+", " ", p.replace("_", "")).strip()
        if not p or re.fullmatch(r"[*\s.]+", p) or re.match(r"^\[?(illustration|footnote)", p, re.I):
            continue
        out.append(p)
    return out


def is_subtitle(t):
    """章節標題下一行的章名：短、像標題（全大寫或結尾不是句號逗號）"""
    t = t.strip()
    return 0 < len(t) < 70 and (t.isupper() or not re.search(r"[.,;:]\s*$", t))


def split_chapters(text, extra=None):
    """找章節標題（Chapter I、STAVE ONE、I. A SCANDAL IN BOHEMIA…）；目錄裡的標題後面沒什麼內容，會被丟掉"""
    lines = text.split("\n")
    if extra == "PARTS":  # 不找標題，直接每段約 2500 字切開（詩集、沒有章節的書）
        extra, lines = None, []
    xre = re.compile(extra) if extra else None
    heads = [] if not lines else [i for i, l in enumerate(lines) if len(l.strip()) < 80 and (HEAD_RE.match(l.strip()) or (xre and xre.match(l.strip()))) and (i == 0 or not lines[i - 1].strip())]
    chaps = []
    for k, i in enumerate(heads):
        j = heads[k + 1] if k + 1 < len(heads) else len(lines)
        # 標題下一行常常是章名（Chapter I / Down the Rabbit-Hole）
        title = lines[i].strip()
        body_start = i + 1
        nxt = [x for x in range(i + 1, min(j, i + 4)) if lines[x].strip()]
        if nxt and is_subtitle(lines[nxt[0]]) and (nxt[0] + 1 >= j or not lines[nxt[0] + 1].strip()):
            title += " — " + lines[nxt[0]].strip()
            body_start = nxt[0] + 1
        paras = paragraphs("\n".join(lines[body_start:j]))
        words = sum(len(p.split()) for p in paras)
        if words < 300:
            # 第一章之前的（目錄、插圖清單）丟掉；之後的短段落（詩、小標題）併到前一章，內容不會不見
            if chaps:
                chaps[-1]["paras"] += [re.sub(r"\s+", " ", title)] + paras
                chaps[-1]["words"] += words
            continue
        chaps.append({"title": re.sub(r"\s+", " ", title), "paras": paras, "words": words})
    if not chaps:  # 找不到章節：整本切成每段約 2500 字
        paras, cur, n = paragraphs(text), [], 0
        for p in paras:
            cur.append(p)
            n += len(p.split())
            if n > 2500:
                chaps.append({"title": f"Part {len(chaps) + 1}", "paras": cur, "words": n})
                cur, n = [], 0
        if cur:
            chaps.append({"title": f"Part {len(chaps) + 1}", "paras": cur, "words": n})
    return chaps


def sentences(p):
    ss = [s.strip() for s in SENT_RE.split(p) if s and s.strip()]
    out = []
    for s in ss:  # 太長的句子在分號、冒號斷開
        while len(s) > 400 and re.search(r"[;:] ", s[150:]):
            m = re.search(r"[;:] ", s[150:])
            out.append(s[:150 + m.start() + 1])
            s = s[150 + m.end():]
        out.append(s)
    return out


_STOP = {"the", "and", "of", "a", "an", "or", "in", "on", "to", "from", "with", "vol", "volume", "book", "part", "being", "other"}


def title_ok(want, header):
    """古騰堡編號有沒有對錯書：書單上的英文書名和古騰堡檔頭的 Title 至少要有一個重要的字一樣"""
    m = re.search(r"^Title:\s*(.+(?:\n[ \t]+.+)*)", header, re.M)
    if not m:
        return True
    got = {w for w in re.findall(r"[a-z]+", m.group(1).lower()) if len(w) > 2 and w not in _STOP}
    need = {w for w in re.findall(r"[a-z]+", want.lower()) if len(w) > 2 and w not in _STOP}
    return not need or bool(got & need)


def para_chapters(text, rx, per=9):
    """章節編號寫在段落開頭（道德經「2. 1. All in the world…」）：照編號切，每頁放 per 章，標題寫「Chapters a–b」"""
    chaps, cur, last, sub = [], None, 0, 0
    numseq = rx == "numseq"
    xre = None if numseq else re.compile(rx)
    for ptxt in paragraphs(text):
        start = False
        if numseq:
            # 道德經：章號和小節號都寫在段落開頭，格式不一：「10. 1. …」「11. …」「12.」單獨一行、「Ch. 1.」
            m = re.match(r"^(?:Ch\.\s*)?(\d+)\.(\s+1\.(?:\s|$)|\s*$|\s+)", ptxt)
            if m:
                n, rest = int(m.group(1)), m.group(2)
                explicit = ptxt.startswith("Ch.") or rest.strip() == "1." or bool(re.fullmatch(r"\d+\.", ptxt.strip()))
                if n == last + 1 and (explicit or n != sub + 1):
                    start = True
                    sub = 1 if rest.strip() == "1." else 0
                elif n == sub + 1:
                    sub = n
        else:
            m = xre.match(ptxt)
            start = bool(m) and int(m.group(1)) == last + 1
        if start:
            last = int(m.group(1))
            cur = {"n": last, "paras": [], "words": 0}
            chaps.append(cur)
        if cur is None:
            continue  # 第 1 章之前的導讀、目錄不要
        if re.fullmatch(r"PART [0-9IVX]+\.?", ptxt.strip()):
            continue
        cur["paras"].append(ptxt)
        cur["words"] += len(ptxt.split())
    out = []
    for i in range(0, len(chaps), per):
        g = chaps[i:i + per]
        out.append({"title": f"Chapters {g[0]['n']}–{g[-1]['n']}" if len(g) > 1 else f"Chapter {g[0]['n']}", "paras": [p for c in g for p in c["paras"]], "words": sum(c["words"] for c in g)})
    return out


LOCAL_DIR = Path(__file__).resolve().parent / "books_src"
# 自己翻的書（中文原文是公共領域，英文是 App 自譯）：books_src/<書>/<回>.txt，每行「英文 || 中文原文 || 白話解釋（文言文才要）」，「註: …」接在上一句的中文後面
LOCAL = {"white-snake", "tao-te-ching-new"}
# 先放中文原文、一回一回自譯的長篇（使用者 2026-12-22 要求「先放中文原文，自譯提前」）：
# 原文來自古騰堡中文版（公共領域）；books_src/<書>/<回>.txt 翻好的回自動換成中英對照，沒翻的回只放中文原文
QC_SHARE = float(os.environ.get("QC_SHARE", "0.15"))  # 每次翻譯時間留 15% 檢查已翻好的章
CN_ORIG = {"journey-west": 23962, "water-margin": 23863, "fengshen": 23910, "rulin": 24032,
           "soushenji": 25362, "fusheng": 25192, "shanhaijing": 25288, "haoqiu": 27414,
           "hongloumeng-cn": 24264, "sanguo-cn": 23950, "liaozhai-cn": 51828, "shiji-cn": 24226, "jingshi": 24141, "zibuyu": 25245, "jingu": 24230, "shijing-cn": 23873, "jinghuayuan": 23818, "laocan": 23850, "xingshi": 24239, "yushi": 27582, "suitang": 23835, "yuewei": 23817, "dongzhou": 25349, "xuxiake": 23876, "shishuo": 24047, "guwen": 25225, "paian1": 57248, "ershinian": 24099, "sanxia": 25376, "ernv": 25327, "tiangong": 25273, "caigentan": 24050, "mudanting": 23849, "xixiang": 23906, "libai": 24169, "renjian": 24112, "mengxi": 27292, "taoan": 25401, "shuotang": 23824, "doupeng": 25328, "yijing-cn": 25501, "nahan": 27166, "zhaohua": 25271, "panghuang": 24042, "yecao": 25242, "jinpingmei": 52200, "roupu": 52205}
# 簡體字太多就不放（App 規定繁體）：常見簡體字
SIMP = set("这们说为国会时来对个过还发样东车见门间长马鸟鱼书语话请让认识应该现经头脸觉听问题关")
CN_NUM = "〇零一二三四五六七八九十百"


def cn_int(t):
    d = {c: i for i, c in enumerate("零一二三四五六七八九")}
    d["〇"] = 0
    if "十" not in t and "百" not in t:  # 古騰堡常寫成「第一〇回」「第二一回」這種逐位數字
        return int("".join(str(d[c]) for c in t if c in d) or 0)
    n, cur = 0, 0
    for c in t:
        if c in d:
            cur = d[c]
        elif c == "十":
            n += (cur or 1) * 10
            cur = 0
        elif c == "百":
            n += (cur or 1) * 100
            cur = 0
    return n + cur


def cn_chapters(bid):
    """把中文原文切成回、每回切成句子"""
    f = LOCAL_DIR / bid / "original.txt"
    raw = f.read_text("utf-8") if f.exists() else fetch_text(CN_ORIG[bid])
    t = strip_gutenberg(raw)
    if sum(t.count(c) for c in SIMP) > len(t) / 400:
        # 古騰堡有幾本只有簡體版（紅樓夢、隋唐演義）：用 OpenCC 轉成繁體再放（12/23 使用者要求上網找來源）
        try:
            import opencc
            t = opencc.OpenCC("s2t").convert(t)
        except ImportError:
            raise RuntimeError("原文是簡體字，沒有 opencc 可以轉繁體，先不放")
        if sum(t.count(c) for c in SIMP) > len(t) / 400:
            raise RuntimeError("原文是簡體字，轉繁體後還是太多簡體字，先不放")
    # 有些版本的回目黏在上一回最後一句後面（「……且聽下回分解。第三回　姬昌解圍進妲己」），先斷行
    t = t.replace("\u00a0", " ")  # 不換行空白當一般空白
    t = re.sub(rf"([。」』！？])[ \t　]*(第[{CN_NUM}]+回[ \t　]+\S)", r"\1\n\2", t)
    heads = list(re.finditer(rf"^[ \t　]*第([{CN_NUM}]+)回[ \t　]*(.*?)[ \t　]*$", t, re.M))
    unit = "回"
    if len(heads) < 3:  # 不是章回小說：用「卷一」「卷之一」「第一卷」或「〇〇記」「〇〇經」切
        heads = list(re.finditer(rf"^[ \t　]*(?:卷之?([{CN_NUM}]+)|第([{CN_NUM}]+)卷)[ \t　]*(.*?)[ \t　]*$", t, re.M))
        unit = "卷"
    if len(heads) < 2:  # 還是切不出來：整本當一段，後面再每 150 句切一回
        heads = []
    out = []
    spans = [(m.end(), heads[i + 1].start() if i + 1 < len(heads) else len(t), m) for i, m in enumerate(heads)] or [(0, len(t), None)]
    for i, (a, b, m) in enumerate(spans):
        body = t[a:b]
        paras, cur = [], ""
        for row in body.split("\n"):
            if not row.strip():
                if cur:
                    paras.append(cur)
                    cur = ""
                continue
            if row.startswith("　　") and cur:
                paras.append(cur)
                cur = ""
            cur += row.strip()
        if cur:
            paras.append(cur)
        lines = []
        for para in paras:
            for sen in re.findall(r"[^。！？]*[。！？]+[」』”]*|[^。！？]+$", para):
                if sen.strip():
                    lines.append({"en": "", "zh": sen.strip()})
            if lines:
                lines[-1]["para"] = True
        if not lines:
            continue
        if m is None:
            for k in range(0, len(lines), 150):
                out.append({"n": len(out) + 1, "zh_title": f"第{len(out) + 1}段", "lines": lines[k:k + 150]})
            continue
        g = [x for x in m.groups() if x is not None]
        num = cn_int(g[0]) if g else len(out) + 1
        title = re.sub(r"[ \t　]+", "　", (g[-1] if len(g) > 1 else "").strip())
        out.append({"n": num if num and num not in {c["n"] for c in out} else len(out) + 1, "zh_title": f"第{num}{unit}" + (f"　{title}" if title else ""), "lines": lines})
    return out


def build_cn(root, bid):
    d = root / bid
    d.mkdir(parents=True, exist_ok=True)
    for f in chapter_files(d):
        f.unlink()
    done = {}
    for f in (LOCAL_DIR / bid).glob("[0-9]*.txt"):
        k = int(re.match(r"\d+", f.name).group())
        done[k] = f
    tr = {}
    if done:
        for k, c in zip(sorted(done), local_chapters(bid)):
            tr[k] = c
    out = []
    for c in cn_chapters(bid):
        k = c["n"]
        if k in tr:
            t = tr[k]
            body = {"title": t["title"], "zh_title": t["zh_title"] or c["zh_title"], "lines": t["lines"], **({"cast": t["cast"]} if t.get("cast") else {})}
            meta = {"title": t["title"], "zh_title": body["zh_title"], "words": sum(len(l["en"].split()) for l in t["lines"]), "lines": len(t["lines"]), "done": 1.0}
        else:
            body = {"title": f"Chapter {k}", "zh_title": c["zh_title"], "lines": c["lines"], "orig": True}
            meta = {"title": f"Chapter {k}", "zh_title": c["zh_title"], "words": 0, "lines": len(c["lines"]), "done": 1.0, "orig": True}
        n = len(out) + 1
        save(d / f"{n}.json", body)
        out.append({"n": n, **meta})
    return out


def local_hash(bid):
    import hashlib
    h = hashlib.sha1()
    for f in sorted((LOCAL_DIR / bid).glob("[0-9]*.txt")):
        h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()[:12]


def local_chapters(bid):
    out = []
    for f in sorted((LOCAL_DIR / bid).glob("[0-9]*.txt"), key=lambda x: int(re.match(r"\d+", x.name).group())):
        rows = [r.rstrip() for r in f.read_text("utf-8").split("\n")]
        head = rows[0].lstrip("# ").strip() if rows and rows[0].startswith("#") else f"Part {len(out) + 1}"
        title, _, zh_title = head.partition("||")
        title, zh_title = title.strip(), zh_title.strip()
        lines, cast = [], []
        for r in rows[1:] if rows and rows[0].startswith("#") else rows:
            if r.startswith("人物:") or r.startswith("人物："):  # 本段人物表：「人物: Xu Xuan || 許宣 || 說明」
                p = [x.strip() for x in r[3:].split("||")]
                cast.append({"en": p[0], "zh": p[1] if len(p) > 1 else "", "note": p[2] if len(p) > 2 else ""})
                continue
            if not r.strip():
                if lines:
                    lines[-1]["para"] = True
                continue
            if r.startswith("註:") or r.startswith("註："):
                if lines:
                    lines[-1]["zh"] += "\n（註：" + r[2:].strip() + "）"
                continue
            parts = [x.strip() for x in r.split("||")]
            row = {"en": parts[0], "zh": parts[1] if len(parts) > 1 else ""}
            if len(parts) > 2 and parts[2]:
                row["bh"] = parts[2]  # 文言文的白話解釋（第三欄）
            lines.append(row)
        if lines:
            lines[-1]["para"] = True
            out.append({"title": title, "zh_title": zh_title, "lines": lines, **({"cast": cast} if cast else {})})
    return out


def build_local(root, bid):
    d = root / bid
    d.mkdir(parents=True, exist_ok=True)
    for f in chapter_files(d):
        f.unlink()
    out = []
    for k, c in enumerate(local_chapters(bid), 1):
        save(d / f"{k}.json", {"title": c["title"], "zh_title": c["zh_title"], "lines": c["lines"], **({"cast": c["cast"]} if c.get("cast") else {})})
        out.append({"n": k, "title": c["title"], "zh_title": c["zh_title"], "words": sum(len(l["en"].split()) for l in c["lines"]), "lines": len(c["lines"]), "done": 1.0})
    return out


# 使用者說「想先看這本」的書：每次自動更新先把這幾本整本翻完，再輪到其他書（照順序，翻完的可以留著，不影響）
PRIORITY = []

MERGE_NUM = {"leaves-grass"}  # 只用數字當小標的（詩的第 6 節、第 12 節）併回前一章


def tidy_chapters(bid, chaps, title=""):
    """切好章節後的整理：每章前面都掛著書名（THE DREAM OF THE RED CHAMBER. — CHAPTER I.）就拿掉；指定的書把只有數字的小節併回前一章"""
    pre = [c["title"].partition(" — ")[0] for c in chaps if " — " in c["title"]]
    if title and len(pre) >= 3 and len(set(pre)) == 1 and title_ok(title, pre[0]) and not re.match(r"(act|book|part|volume)\b", pre[0], re.I):
        for c in chaps:
            if c["title"].startswith(pre[0] + " — "):
                c["title"] = c["title"][len(pre[0]) + 3:]
    if bid in MERGE_NUM:
        out = []
        for c in chaps:
            if out and re.fullmatch(r"\d+\.?( — .*)?", c["title"].strip()):
                out[-1]["paras"] += c["paras"]
                out[-1]["words"] += c["words"]
            else:
                out.append(c)
        chaps = out
    # 目錄被當成一章（「CONTENTS — Preface」）就拿掉；太大的章一律切小（古騰堡 HTML 沒有章節標題時整本會變一章）
    chaps = [c for c in chaps if not re.match(r"(table of )?contents\b", c["title"], re.I)] or chaps
    return split_big(chaps)


def build_book(root, bid, n, title=""):
    rx = SPECIAL.get(bid, (None, 1))[0]
    if isinstance(rx, str) and rx.startswith("PARA:"):
        chaps = para_chapters(strip_gutenberg(fetch_text(n)), rx[5:])
        rx = "__done__"
    if title and not (root / bid).exists():  # 新書第一次抓：先確認編號是對的書
        head = fetch_text(n)[:4000]
        if not title_ok(title, head):
            raise RuntimeError(f"古騰堡 {n} 的書名跟書單上的「{title}」對不起來，可能編號錯了，先不加")
    if rx != "__done__":
        chaps = [] if rx else gutenberg_html_chapters(n)
    if rx != "__done__" and len(chaps) < 2:  # HTML 版切不出來，或這本書有指定純文字的標題規則
        chaps = split_chapters(strip_gutenberg(fetch_text(n)), rx) or chaps
    chaps = tidy_chapters(bid, chaps, title)
    # 重切章節時保留已經翻好的句子（同一句英文 → 原本的中文）
    old = {}
    if (root / bid).exists():
        for f in chapter_files((root / bid)):
            for l in (load(f, {}) or {}).get("lines", []):
                if l.get("zh"):
                    old[l["en"]] = l["zh"]
            f.unlink()
    d = root / bid
    d.mkdir(parents=True, exist_ok=True)
    out = []
    for k, c in enumerate(chaps, 1):
        lines = []
        for p in c["paras"]:
            ss = sentences(p)
            for q, s in enumerate(ss):
                lines.append({"en": s, "zh": old.get(s, ""), **({"para": True} if q == len(ss) - 1 else {})})
        save(d / f"{k}.json", {"title": c["title"], "lines": lines})
        out.append({"n": k, "title": c["title"], "words": c["words"], "lines": len(lines)})
    return out


def fix_titles(root, b):
    """舊版切章節時，章名在下一行而且結尾是 ! 或 ? 的（COME AWAY, COME AWAY!、Who Stole the Tarts?）沒有接到標題：補上，並從內文拿掉"""
    for c in b["chapters"]:
        if " — " in c["title"] or not re.fullmatch(r"(chapter|stave)\s+[0-9ivxlc]+\.?", c["title"].strip(), re.I):
            continue
        f = root / b["id"] / f"{c['n']}.json"
        ch = load(f, None)
        if not ch or not ch["lines"]:
            continue
        first = ch["lines"][0]
        if first.get("para") and is_subtitle(first["en"]) and len(first["en"].split()) <= 10:
            ch["title"] = c["title"] = f"{c['title']} — {first['en']}"
            ch["lines"] = ch["lines"][1:]
            if first.get("zh"):
                ch["zh_title"] = c["zh_title"] = ch.get("zh_title") or first["zh"]
            c["lines"] = len(ch["lines"])
            save(f, ch)


_S2T = {}


def to_trad(t, data_dir):
    """翻譯服務偶爾會回簡體：用網站的 data/s2t.json（簡轉繁對照表）轉成繁體；看起來已經是繁體就不動"""
    if not _S2T:
        try:
            d = json.loads((data_dir / "s2t.json").read_text("utf-8"))
            _S2T.update(m=d["m"], p=d["p"], n=max(len(k) for k in d["p"]))
        except Exception:  # noqa: BLE001
            _S2T.update(m={}, p={}, n=1)
    m, ph, n = _S2T["m"], _S2T["p"], _S2T["n"]
    from core.s2t import AMBIGUOUS
    if not any(c in m and m[c] != c and c not in AMBIGUOUS for c in t):
        return t
    out, i = [], 0
    while i < len(t):
        for L in range(min(n, len(t) - i), 1, -1):
            if t[i:i + L] in ph:
                out.append(ph[t[i:i + L]])
                i += L
                break
        else:
            out.append(m.get(t[i], t[i]))
            i += 1
    return "".join(out)


_ZH_NUM = "零一二三四五六七八九"


def zh_num(n):
    n = int(n)
    if n < 10:
        return _ZH_NUM[n]
    if n < 20:
        return "十" + (_ZH_NUM[n % 10] if n % 10 else "")
    if n < 100:
        return _ZH_NUM[n // 10] + "十" + (_ZH_NUM[n % 10] if n % 10 else "")
    return str(n)


def roman(t):
    v = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}
    t = t.lower()
    if not t or any(ch not in v for ch in t):
        return None
    total = 0
    for a, b in zip(t, t[1:] + " "):
        total += -v[a] if b in v and v[b] > v[a] else v[a]
    return total


# 機器翻錯的章名：直接指定（書代號 → {章號或英文章名: 中文}）
ZH_TITLE_FIX = {
    "analects": dict(enumerate("卷一　學而 卷二　為政 卷三　八佾 卷四　里仁 卷五　公冶長 卷六　雍也 卷七　述而 卷八　泰伯 卷九　子罕 卷十　鄉黨 卷十一　先進 卷十二　顏淵 卷十三　子路 卷十四　憲問 卷十五　衛靈公 卷十六　季氏 卷十七　陽貨 卷十八　微子 卷十九　子張 卷二十　堯曰".replace("　", "　").split(" "), 1)),
    "art-of-war": {i: f"第{zh_num(i)}篇\u3000{x}" for i, x in enumerate("始計 作戰 謀攻 軍形 兵勢 虛實 軍爭 九變 行軍 地形 九地 火攻 用間".split(" "), 1)},
    "west-africa": {2: "一、「蜘蛛故事」這個名字的由來"},
    "book-of-tea": dict(enumerate("一、人情之碗 二、茶的流派 三、道家與禪 四、茶室 五、藝術鑑賞 六、花 七、茶道宗師".split(" "), 1)),
    "apology": {"INTRODUCTION.": "導讀", "APOLOGY": "蘇格拉底的申辯"},
    "aesop": {"THE HORSE AND THE GROOM": "馬和馬夫", "MERCURY AND THE WOODMAN": "墨丘利（眾神的信使）和樵夫"},
    "peter-pan": {"Chapter I. — PETER BREAKS THROUGH": "第一章　彼得闖了進來", "Chapter III. — COME AWAY, COME AWAY!": "第三章　快跟我走，快跟我走！"},
    "secret-garden": {"CHAPTER II. — MISTRESS MARY QUITE CONTRARY": "第二章　瑪麗小姐真彆扭"},
    "black-beauty": {"03 My Breaking In": "03 我被馴服"},
    "call-wild": {"Chapter II. The Law of Club and Fang": "第二章　棍棒與獠牙的法則", "Chapter III. The Dominant Primordial Beast": "第三章　原始的獸性"},
    "sherlock": {"III. A CASE OF IDENTITY": "三、身分之謎"},
    "japan-tales": {"MY LORD BAG OF RICE": "俵藤太（米袋大人）", "THE TONGUE-CUT SPARROW": "剪舌麻雀"},
    "tolstoy": {"WHAT MEN LIVE BY": "人靠什麼活著"},
}
def tidy_title(en, zh, n):
    """整理機器翻的章名：羅馬數字別翻成「我」、Part 1 一律「第 1 部分」、章號後面的標點統一"""
    en = en.strip()
    mr = re.fullmatch(r"Chapters (\d+)–(\d+)", en)
    if mr:
        return f"第 {mr.group(1)}～{mr.group(2)} 章"
    m = re.match(r"^(chapter|part|book|stave|section)?\s*([ivxlc]+|\d+)\.?(\s*[—:.-]\s*|\s+|$)(.*)$", en, re.I)
    if m and m.group(2).isdigit() and not m.group(1):
        m = None  # 「01 My Early Home」這種只是編號，中文照原本的
    if m and (m.group(2).isdigit() or roman(m.group(2))):
        num = int(m.group(2)) if m.group(2).isdigit() else roman(m.group(2))
        kind = (m.group(1) or "").lower()
        head = {"chapter": f"第{zh_num(num)}章", "part": f"第 {num} 部分", "book": f"第{zh_num(num)}卷", "stave": f"第 {num} 節", "section": f"第{zh_num(num)}節"}.get(kind, f"{zh_num(num)}、")
        rest = m.group(4).strip()
        # 中文那邊拿掉原本的編號（第X章、二.、我——、II —）只留章名
        body = re.sub(r"^\s*(第\s*[0-9一二三四五六七八九十百零]+\s*[章節卷部層篇]\s*(分)?|[0-9一二三四五六七八九十]+\s*[、.．。]|我(?=[—\-－\s　]|$)|[IVXLC]+\b\.?)\s*[。.．:：]?\s*[—\-－–]*\s*", "", zh or "") if rest else ""
        body = body.strip(" 　。.")
        if kind == "stave":
            return f"{head}：{body}" if body else head
        if head.endswith("、"):
            return f"{head}{body}" if body else head.rstrip("、")
        return f"{head}　{body}" if body else head
    z = (zh or "").strip()
    mt = re.search(r"\s[—-]\s*([IVXLC]+)$", en)
    if mt and roman(mt.group(1)):
        z = re.sub(r"\s*[—\-－–]+\s*(我|[IVXLC]+|[一二三四五六七八九十]+)$", "", z) + f"（{zh_num(roman(mt.group(1)))}）"
    if z in ("介紹", "介紹。", "簡介"):
        return "導言"
    if re.fullmatch(r"THE (FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH|NINTH|TENTH|ELEVENTH|TWELFTH) BOOK", en, re.I):
        k = ["FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH", "SIXTH", "SEVENTH", "EIGHTH", "NINTH", "TENTH", "ELEVENTH", "TWELFTH"].index(en.split()[1].upper()) + 1
        return f"第{zh_num(k)}卷"
    return z.rstrip("。") if z.endswith("。") and len(z) < 30 else z


def tidy_zh(root, b):
    """翻譯換成繁體、台灣用語；Stave（小氣財神的「節」）不是五線譜"""
    from core import s2t
    for c in b["chapters"]:
        f = root / b["id"] / f"{c['n']}.json"
        ch = load(f, None)
        if not ch:
            continue
        before = json.dumps(ch, ensure_ascii=False)
        for l in ch["lines"]:
            if l.get("zh"):
                l["zh"] = s2t.tw_terms(to_trad(l["zh"], root.parent))
        z = ch.get("zh_title") or ""
        if z:
            z = tidy_title(ch["title"], s2t.tw_terms(to_trad(z, root.parent)), c["n"])
        fix = ZH_TITLE_FIX.get(b["id"], {})
        z = fix.get(c["n"]) or fix.get(ch["title"]) or z
        if z:
            ch["zh_title"] = c["zh_title"] = z
        if b["id"] == "analects" and c["n"] == 1 and ch["title"].startswith("CHAPTER I. 1."):
            ch["title"] = c["title"] = "BOOK I. HSIO R."  # 第一卷的卷名被切到下一層，補回來
        if json.dumps(ch, ensure_ascii=False) != before:
            save(f, ch)


def load(p, d):
    return gzjson.read(p, d)  # 翻好的章存成 .json.gz


def chapter_files(d):
    """一本書的每一章：壓縮的（3.json.gz）和還沒壓的（3.json）都算"""
    return [*d.glob("*.json"), *d.glob("*.json.gz")]


def save(p, obj):
    """存一章（先存沒壓縮的，全部跑完再由 pack 壓）。好幾台一起翻時，已經壓好的章不動，留給最後合併的那台改"""
    gz = gzjson.gz_path(p)
    if gz.exists() and os.environ.get("SHARD"):
        return
    p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), "utf-8")
    gz.unlink(missing_ok=True)


def settled(b, c):
    return c.get("done", 0) >= 1 and bool(c.get("qc") or c.get("orig") or b.get("src"))  # src：自己譯的書、中文原文


def pack(root, books):
    """省網站空間：翻好而且檢查過的章壓成 .json.gz（目錄記 gz:1，App 看到就讀壓縮檔）；還在翻的不壓，免得一直變動"""
    n = 0
    for b in books:
        for c in b["chapters"]:
            f = root / b["id"] / f"{c['n']}.json"
            if settled(b, c) and f.exists():
                obj = json.loads(f.read_text("utf-8"))
                gzjson.write(f, obj)
                n += 1
            if gzjson.gz_path(f).exists() and not f.exists():
                c["gz"] = 1
            else:
                c.pop("gz", None)
    if n:
        print(f"壓縮翻好的章：{n} 章", flush=True)


def main():
    data = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
    minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 10
    root = data / "books"
    root.mkdir(parents=True, exist_ok=True)
    idx = load(root / "index.json", {"books": []})
    have = {b["id"]: b for b in idx.get("books", [])}
    books = []
    t_fetch = time.time()
    budget = float(os.environ.get("FETCH_MIN", "14")) * 60  # 一次加很多新書時，抓書最多花這麼久，剩下的下次再抓（目錄才存得到）
    for bid, n, title, zh, author, level, desc in BOOKS:
        b = have.get(bid)
        ver = SPECIAL.get(bid, (None, 1))[1]
        if b and b.get("chapters"):
            fix_titles(root, b)
        over = time.time() - t_fetch > budget
        if over and (not b or not b.get("chapters")):
            continue  # 新書下次再抓
        if over:
            pass
        elif bid in CN_ORIG:
            hsh = "cn2-" + local_hash(bid)  # cn2：12/22 修正黏在上一行的回目（封神演義、儒林外史）
            if not b or b.get("src") != hsh:
                try:
                    b = {"chapters": build_cn(root, bid), "ver": ver, "src": hsh}
                    print(f"{zh}（中文原文＋自譯）：{len(b['chapters'])} 回，已英譯 {sum(1 for c in b['chapters'] if not c.get('orig'))} 回", flush=True)
                except Exception as e:  # noqa: BLE001
                    print(f"{zh}：{e}", flush=True)
                    b = b or {"chapters": []}
        elif bid in LOCAL:
            hsh = local_hash(bid)
            if not b or b.get("src") != hsh:
                b = {"chapters": build_local(root, bid), "ver": ver, "src": hsh}
                print(f"{zh}（自譯）：{len(b['chapters'])} 回", flush=True)
        elif not b or not b.get("chapters") or b.get("ver", 1) < ver:
            try:
                ch = build_collection(root, bid) if bid in COLLECTIONS else build_book(root, bid, n, title)
                print(f"{zh}：{len(ch)} 章", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"{zh}：{e}", flush=True)
                ch = []
            b = {"chapters": ch, "ver": ver}
        b.update({"id": bid, "gutenberg": n, "title": title, "zh": zh, "author": author, "level": level, "desc": desc, "kind": KIND.get(bid, "經典小說"), "region": REGION.get(bid, "")})
        if b["chapters"]:
            books.append(b)
    # 抓完書先存一次目錄：一次加很多本時抓書很久，萬一後面翻譯階段被 timeout 中斷，新書也不會白抓
    (root / "index.json").write_text(json.dumps({"books": books}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    # 翻譯：每本書從第 1 章開始，大家輪流翻（每本都能先看前面幾章）
    from core import translate
    from core.backend import Backend
    from core.net import Http
    from core.storage import Store

    b0 = Backend(Http(), Store(data.parent / (data.name + "-cache")), lambda m: None)
    start, got, blocked = time.time(), 0, False
    # 使用者指定要優先翻的書（PRIORITY，照順序）先整本翻完，剩下的時間其他書再輪流翻
    first = [bk for pid in PRIORITY for bk in books if bk["id"] == pid]
    rest = [bk for bk in books if bk["id"] not in PRIORITY]
    todo = [(bk, c) for bk in first for c in bk["chapters"]]
    todo += [(bk, c) for k in range(max((len(bk["chapters"]) for bk in rest), default=0)) for bk in rest if k < len(bk["chapters"]) for c in [bk["chapters"][k]]]
    # 加速：GitHub 上同時開好幾台機器（SHARD=第幾台/共幾台），每台翻不同的章，互不重複
    sh = os.environ.get("SHARD", "")
    if re.fullmatch(r"\d+/\d+", sh):
        k, n = map(int, sh.split("/"))
        todo = [t for t in todo if not (t[1].get("done", 0) >= 1 and t[1].get("zh_title"))]
        todo = [t for i, t in enumerate(todo) if i % n == k]
        print(f"第 {k + 1}／{n} 台：要翻 {len(todo)} 章", flush=True)
    for bk, c in todo:
        if blocked or time.time() - start > minutes * 60 * (1 - QC_SHARE):
            break
        f = root / bk["id"] / f"{c['n']}.json"
        ch = load(f, None)
        if not ch:
            continue
        miss = [l for l in ch["lines"] if not l.get("zh")]
        if not miss and ch.get("zh_title"):
            c.update(done=1, zh_title=ch["zh_title"])
            continue
        try:
            if not ch.get("zh_title"):
                ch["zh_title"] = (translate.translate_lines(b0.http, [ch["title"]], raise_error=True) or [""])[0]
            for i in range(0, len(miss), 20):
                if time.time() - start > minutes * 60 * (1 - QC_SHARE):
                    break
                part = miss[i:i + 20]
                # 整段一起翻（看得到上下文），再對回每一句；對不上或可疑的句子會再單獨翻
                res = translate.translate_context(b0.http, [l["en"] for l in part], [bool(l.get("para")) for l in part], raise_error=True)
                for l, z in zip(part, res):
                    if z and re.search(r"[一-鿿]", z):
                        l["zh"] = z.strip()
                        got += 1
                time.sleep(0.8)
        except Exception as e:  # noqa: BLE001
            # 被擋先休息 90 秒再試一次，還是不行才停
            if not getattr(main, "_waited", False) and time.time() - start < minutes * 60 - 120:
                main._waited = True
                print(f"  翻譯被擋，休息 90 秒再試：{e}", flush=True)
                time.sleep(90)
            else:
                print(f"  小說翻譯被擋，下次再接著翻：{e}", flush=True)
                blocked = True
        save(f, ch)
        c["zh_title"] = ch.get("zh_title", "")
        c["done"] = round(sum(1 for l in ch["lines"] if l.get("zh")) / max(1, len(ch["lines"])), 2)
    # 檢查已經翻好的章：自動找可疑的句子（沒翻、留英文、長度差太多）重翻；每章查過一次就記 qc
    if not blocked and minutes > 0:
        qc_todo = [(bk, c) for bk in books for c in bk["chapters"] if c.get("done", 0) >= 1 and not c.get("orig") and not c.get("qc")]
        if re.fullmatch(r"\d+/\d+", sh):
            k, n = map(int, sh.split("/"))
            qc_todo = [t for i, t in enumerate(qc_todo) if i % n == k]
        fixed = checked = 0
        for bk, c in qc_todo:
            if time.time() - start > minutes * 60:
                break
            f = root / bk["id"] / f"{c['n']}.json"
            ch = load(f, None)
            if not ch:
                continue
            if ch.get("qc"):
                c["qc"] = 1
                continue
            bad = [l for l in ch["lines"] if l.get("en") and not l.get("fixed") and translate.suspicious(l["en"], l.get("zh"))]
            try:
                for i in range(0, len(bad), 20):
                    part = bad[i:i + 20]
                    res = translate.translate_lines(b0.http, [l["en"] for l in part], raise_error=True)
                    for l, z in zip(part, res):
                        if z and not translate.suspicious(l["en"], z):
                            l["zh"] = z.strip()
                            fixed += 1
                    time.sleep(0.8)
            except Exception as e:  # noqa: BLE001
                print(f"  檢查翻譯時被擋：{e}", flush=True)
                break
            ch["qc"] = 1
            c["qc"] = 1
            checked += 1
            save(f, ch)
        if checked:
            print(f"檢查翻譯：查了 {checked} 章，重翻 {fixed} 句可疑的翻譯", flush=True)
    recount = bool(os.environ.get("RECOUNT"))  # 合併好幾台機器翻好的章之後，重算每章翻了多少
    for bk in books:
        tidy_zh(root, bk)
        for c in bk["chapters"]:
            if "done" not in c or recount:
                ch = load(root / bk["id"] / f"{c['n']}.json", {"lines": []})
                c["done"] = round(sum(1 for l in ch["lines"] if l.get("zh")) / max(1, len(ch["lines"])), 2)
                c["zh_title"] = ch.get("zh_title", "")
                if ch.get("qc"):
                    c["qc"] = 1
    if not sh:
        pack(root, books)
    (root / "index.json").write_text(json.dumps({"books": books}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"小說：{len(books)} 本；這次翻了 {got} 句", flush=True)



KIND.update({'pygmalion': '戲劇', 'flatland': '科幻、奇幻與諷刺', 'cossacks': '冒險與歷史小說', 'she': '冒險與歷史小說', 'quatermain': '冒險與歷史小說', 'african-farm': '社會寫實與成長小說', 'princess-curdie': '兒童文學與童話', 'peer-gynt': '戲劇', 'gulistan': '散文與隨筆', 'sadhana': '東方經典與思想', 'pragmatism': '近代西方哲學', 'leisure-class': '政治、經濟與社會', 'huxley-man': '科學經典', 'freud-everyday': '心理學', 'james-emotion': '心理學', 'watson-behaviorist': '心理學', 'master-man': '短篇小說', 'family-happiness': '愛情與婚姻小說', 'mutual-aid': '科學經典', 'married-love': '成人文學（18+）'})
REGION.update({'pygmalion': '歐洲', 'flatland': '歐洲', 'cossacks': '歐洲', 'she': '非洲與中東', 'quatermain': '非洲與中東', 'african-farm': '非洲與中東', 'princess-curdie': '歐洲', 'peer-gynt': '歐洲', 'gulistan': '非洲與中東', 'sadhana': '日本・印度・亞洲', 'pragmatism': '美洲', 'leisure-class': '美洲', 'huxley-man': '歐洲', 'freud-everyday': '歐洲', 'james-emotion': '美洲', 'watson-behaviorist': '美洲', 'master-man': '歐洲', 'family-happiness': '歐洲', 'mutual-aid': '歐洲', 'married-love': '歐洲'})

KIND.update({'father-brown': '推理、懸疑與恐怖', 'thirty-nine-steps': '推理、懸疑與恐怖', 'moreau': '科幻、奇幻與諷刺', 'princess-mars': '科幻、奇幻與諷刺', 'howards-end': '社會寫實與成長小說', 'sister-carrie': '社會寫實與成長小說', 'dickinson': '經典詩歌', 'sonnets-portuguese': '經典詩歌', 'walking': '散文與隨筆', 'love-coming': '成人文學（18+）', 'smoke': '愛情與婚姻小說', 'sportsman': '短篇小說', 'mesnevi': '東方經典與思想', 'yoga-sutras': '東方經典與思想', 'engels-condition': '政治、經濟與社會', 'confession': '傳記與自傳', 'father-sergius': '短篇小說', 'kreutzer-epilogue': '散文與隨筆', 'watson-emotion': '心理學', 'dewey-reflex': '心理學'})
REGION.update({'father-brown': '歐洲', 'thirty-nine-steps': '歐洲', 'moreau': '歐洲', 'princess-mars': '美洲', 'howards-end': '歐洲', 'sister-carrie': '美洲', 'dickinson': '美洲', 'sonnets-portuguese': '歐洲', 'walking': '美洲', 'love-coming': '歐洲', 'smoke': '歐洲', 'sportsman': '歐洲', 'mesnevi': '非洲與中東', 'yoga-sutras': '日本・印度・亞洲', 'engels-condition': '歐洲', 'confession': '歐洲', 'father-sergius': '歐洲', 'kreutzer-epilogue': '歐洲', 'watson-emotion': '美洲', 'dewey-reflex': '美洲'})

KIND.update({'awakening': '愛情與婚姻小說', 'three-musketeers': '冒險與歷史小說', 'father-goriot': '社會寫實與成長小說', 'hume-treatise': '近代西方哲學', 'poetics': '古希臘羅馬哲學', 'sherlock-memoirs': '推理、懸疑與恐怖', 'sherlock-return': '推理、懸疑與恐怖', 'man-thursday': '推理、懸疑與恐怖', 'invisible-man': '科幻、奇幻與諷刺', 'first-men-moon': '科幻、奇幻與諷刺', 'pickwick': '社會寫實與成長小說', 'portrait-artist': '社會寫實與成長小說', 'voyage-out': '愛情與婚姻小說', 'secret-agent': '推理、懸疑與恐怖', 'lord-jim': '冒險與歷史小說', 'prince-pauper': '兒童文學與童話', 'innocents-abroad': '散文與隨筆', 'martin-eden': '社會寫實與成長小說', 'iron-heel': '科幻、奇幻與諷刺', 'herland': '科幻、奇幻與諷刺', 'rights-man': '政治、經濟與社會', 'therese-raquin': '成人文學（18+）', 'oblomov': '社會寫實與成長小說', 'chekhov-duel': '短篇小說', 'dolittle-voyages': '兒童文學與童話', 'rebecca-sunnybrook': '兒童文學與童話', 'phoenix-carpet': '兒童文學與童話', 'las-casas': '歷史經典', 'stray-birds': '經典詩歌', 'chitra': '戲劇', 'orthodoxy': '宗教經典', 'woolman-journal': '傳記與自傳', 'james-consciousness': '近代西方哲學', 'angell-functional': '心理學', 'titchener-structural': '心理學', 'cattell-tests': '心理學', 'jung-types': '心理學', 'james-energies': '心理學', 'thorndike-education': '心理學', 'calkins-self': '心理學'})
REGION.update({'awakening': '美洲', 'three-musketeers': '歐洲', 'father-goriot': '歐洲', 'hume-treatise': '歐洲', 'poetics': '歐洲', 'sherlock-memoirs': '歐洲', 'sherlock-return': '歐洲', 'man-thursday': '歐洲', 'invisible-man': '歐洲', 'first-men-moon': '歐洲', 'pickwick': '歐洲', 'portrait-artist': '歐洲', 'voyage-out': '歐洲', 'secret-agent': '歐洲', 'lord-jim': '歐洲', 'prince-pauper': '歐洲', 'innocents-abroad': '美洲', 'martin-eden': '美洲', 'iron-heel': '美洲', 'herland': '美洲', 'rights-man': '歐洲', 'therese-raquin': '歐洲', 'oblomov': '歐洲', 'chekhov-duel': '歐洲', 'dolittle-voyages': '歐洲', 'rebecca-sunnybrook': '美洲', 'phoenix-carpet': '歐洲', 'las-casas': '美洲', 'stray-birds': '日本・印度・亞洲', 'chitra': '日本・印度・亞洲', 'orthodoxy': '歐洲', 'woolman-journal': '美洲', 'james-consciousness': '美洲', 'angell-functional': '美洲', 'titchener-structural': '美洲', 'cattell-tests': '美洲', 'jung-types': '歐洲', 'james-energies': '美洲', 'thorndike-education': '美洲', 'calkins-self': '美洲'})

KIND.update({'iron-mask': '冒險與歷史小說', 'black-tulip': '冒險與歷史小說', 'mysterious-island': '科幻、奇幻與諷刺', 'earth-moon': '科幻、奇幻與諷刺', 'on-war': '政治、經濟與社會', 'valley-fear': '推理、懸疑與恐怖', 'lady-susan': '愛情與婚姻小說', 'gambler': '社會寫實與成長小說', 'zadig': '科幻、奇幻與諷刺', 'betrothed': '冒險與歷史小說', 'ghosts': '戲劇', 'enemy-people': '戲劇', 'hunger': '社會寫實與成長小說', 'seven-gables': '社會寫實與成長小說', 'bartleby': '短篇小說', 'deerslayer': '冒險與歷史小說', 'sketch-book': '短篇小說', 'house-mirth': '愛情與婚姻小說', 'o-pioneers': '社會寫實與成長小說', 'main-street': '社會寫實與成長小說', 'jude': '社會寫實與成長小說', 'mill-floss': '社會寫實與成長小說', 'wives-daughters': '愛情與婚姻小說', 'captains-courageous': '冒險與歷史小說', 'nostromo': '冒險與歷史小說', 'night-day': '愛情與婚姻小說', 'ballantrae': '冒險與歷史小說', 'warden': '社會寫實與成長小說', 'love-marriage': '成人文學（18+）', 'ellis-love-essays': '成人文學（18+）', 'james-automata': '心理學', 'james-pure-experience': '近代西方哲學', 'galton-imagery': '心理學', 'hall-new-psych': '心理學', 'watson-thinking': '心理學', 'dewey-new-psych': '心理學', 'mead-social-self': '心理學', 'darwin-infant': '心理學', 'koffka-perception': '心理學', 'tolman-formula': '心理學'})
REGION.update({'iron-mask': '歐洲', 'black-tulip': '歐洲', 'mysterious-island': '歐洲', 'earth-moon': '歐洲', 'on-war': '歐洲', 'valley-fear': '歐洲', 'lady-susan': '歐洲', 'gambler': '歐洲', 'zadig': '非洲與中東', 'betrothed': '歐洲', 'ghosts': '歐洲', 'enemy-people': '歐洲', 'hunger': '歐洲', 'seven-gables': '美洲', 'bartleby': '美洲', 'deerslayer': '美洲', 'sketch-book': '美洲', 'house-mirth': '美洲', 'o-pioneers': '美洲', 'main-street': '美洲', 'jude': '歐洲', 'mill-floss': '歐洲', 'wives-daughters': '歐洲', 'captains-courageous': '美洲', 'nostromo': '美洲', 'night-day': '歐洲', 'ballantrae': '歐洲', 'warden': '歐洲', 'love-marriage': '歐洲', 'ellis-love-essays': '歐洲', 'james-automata': '美洲', 'james-pure-experience': '美洲', 'galton-imagery': '歐洲', 'hall-new-psych': '美洲', 'watson-thinking': '美洲', 'dewey-new-psych': '美洲', 'mead-social-self': '美洲', 'darwin-infant': '歐洲', 'koffka-perception': '歐洲', 'tolman-formula': '美洲'})

# 12/24 05:37 衝刺新書
KIND.update({'this-side-paradise': '社會寫實與成長小說', 'return-native': '愛情與婚姻小說', 'angels-fear': '愛情與婚姻小說', 'roderick-random': '冒險與歷史小說', 'udolpho': '推理、懸疑與恐怖', 'otranto': '推理、懸疑與恐怖', 'usher': '短篇小說', 'red-death': '短篇小說', 'cthulhu': '推理、懸疑與恐怖', 'red-house': '推理、懸疑與恐怖', 'principia': '科學經典', 'pensees': '近代西方哲學', 'idylls': '經典詩歌', 'faustus': '戲劇', 'arms-man': '戲劇', 'analysis-mind': '心理學', 'mysticism-logic': '近代西方哲學', 'relativity': '科學經典', 'vindication': '政治、經濟與社會', 'fathers-sons': '社會寫實與成長小說', 'hero-our-time': '社會寫實與成長小說', 'playboy-western': '戲劇', 'the-professor': '愛情與婚姻小說', 'villette': '愛情與婚姻小說', 'agnes-grey': '愛情與婚姻小說', 'wildfell': '愛情與婚姻小說', 'phantom-opera': '推理、懸疑與恐怖', 'secret-adversary': '推理、懸疑與恐怖', 'styles': '推理、懸疑與恐怖', 'land-oz': '兒童與散文', 'water-babies': '兒童與散文', 'north-wind': '兒童與散文', 'lysistrata': '成人文學（18+）', 'dawson-love': '成人文學（18+）', 'freud-origin': '心理學', 'pavlov-reflexes': '心理學', 'wundt-outlines': '心理學', 'thorndike-animal': '心理學', 'baldwin-history': '心理學', 'binet-methods': '心理學', 'terman-tests': '心理學', 'hollingworth-variability': '心理學', 'hollingworth-bear': '心理學', 'kebra-nagast': '宗教經典'})
REGION.update({'this-side-paradise': '美洲', 'return-native': '歐洲', 'angels-fear': '歐洲', 'roderick-random': '歐洲', 'udolpho': '歐洲', 'otranto': '歐洲', 'usher': '美洲', 'red-death': '美洲', 'cthulhu': '美洲', 'red-house': '歐洲', 'principia': '歐洲', 'pensees': '歐洲', 'idylls': '歐洲', 'faustus': '歐洲', 'arms-man': '歐洲', 'analysis-mind': '歐洲', 'mysticism-logic': '歐洲', 'relativity': '歐洲', 'vindication': '歐洲', 'fathers-sons': '歐洲', 'hero-our-time': '歐洲', 'playboy-western': '歐洲', 'the-professor': '歐洲', 'villette': '歐洲', 'agnes-grey': '歐洲', 'wildfell': '歐洲', 'phantom-opera': '歐洲', 'secret-adversary': '歐洲', 'styles': '歐洲', 'land-oz': '美洲', 'water-babies': '歐洲', 'north-wind': '歐洲', 'lysistrata': '歐洲', 'dawson-love': '歐洲', 'freud-origin': '歐洲', 'pavlov-reflexes': '歐洲', 'wundt-outlines': '歐洲', 'thorndike-animal': '美洲', 'baldwin-history': '美洲', 'binet-methods': '歐洲', 'terman-tests': '美洲', 'hollingworth-variability': '美洲', 'hollingworth-bear': '美洲', 'kebra-nagast': '非洲與中東'})

# 12/24 07:38 衝刺新書
KIND.update({'roughing-it': '歷史與人物', 'puddnhead': '推理、懸疑與恐怖', 'native-life-sa': '歷史與人物', 'little-dorrit': '社會寫實與成長小說', 'nickleby': '社會寫實與成長小說', 'mutual-friend': '社會寫實與成長小說', 'ambassadors': '社會寫實與成長小說', 'daisy-miller': '愛情與婚姻小說', 'iliad-pope': '經典詩歌', 'odyssey-pope': '經典詩歌', 'looking-glass': '兒童與散文', 'timaeus': '古希臘羅馬哲學', 'phaedo': '古希臘羅馬哲學', 'meno': '古希臘羅馬哲學', 'gorgias': '古希臘羅馬哲學', 'crito': '古希臘羅馬哲學', 'cosmos': '科學經典', 'bourrienne-napoleon': '歷史與人物', 'twelve-years-slave': '歷史與人物', 'euclid': '科學經典', 'de-officiis': '古希臘羅馬哲學', 'treasure-seekers': '兒童與散文', 'enchanted-castle': '兒童與散文', 'swiss-family': '兒童與散文', 'hans-brinker': '兒童與散文', 'black-arrow': '冒險與歷史小說', 'rob-roy': '冒險與歷史小說', 'ben-hur': '冒險與歷史小說', 'captain-blood': '冒險與歷史小說', 'scaramouche': '冒險與歷史小說', 'lorna-doone': '愛情與婚姻小說', 'sanger-new-race': '成人文學（18+）', 'sanger-case': '成人文學（18+）', 'xiaojing-legge': '東方經典與思想', 'lawrence-practice': '宗教經典', 'hollingworth-periodicity': '心理學', 'thorndike-transfer': '心理學', 'yerkes-dodson': '心理學', 'yerkes-pavlov': '心理學', 'baldwin-reaction': '心理學', 'baldwin-tests': '心理學', 'baldwin-lab': '心理學', 'freud-history': '心理學'})
REGION.update({'roughing-it': '美洲', 'puddnhead': '美洲', 'native-life-sa': '非洲與中東', 'little-dorrit': '歐洲', 'nickleby': '歐洲', 'mutual-friend': '歐洲', 'ambassadors': '美洲', 'daisy-miller': '美洲', 'iliad-pope': '歐洲', 'odyssey-pope': '歐洲', 'looking-glass': '歐洲', 'timaeus': '歐洲', 'phaedo': '歐洲', 'meno': '歐洲', 'gorgias': '歐洲', 'crito': '歐洲', 'cosmos': '歐洲', 'bourrienne-napoleon': '歐洲', 'twelve-years-slave': '美洲', 'euclid': '歐洲', 'de-officiis': '歐洲', 'treasure-seekers': '歐洲', 'enchanted-castle': '歐洲', 'swiss-family': '歐洲', 'hans-brinker': '歐洲', 'black-arrow': '歐洲', 'rob-roy': '歐洲', 'ben-hur': '非洲與中東', 'captain-blood': '美洲', 'scaramouche': '歐洲', 'lorna-doone': '歐洲', 'sanger-new-race': '美洲', 'sanger-case': '美洲', 'xiaojing-legge': '中國', 'lawrence-practice': '歐洲', 'hollingworth-periodicity': '美洲', 'thorndike-transfer': '美洲', 'yerkes-dodson': '美洲', 'yerkes-pavlov': '美洲', 'baldwin-reaction': '美洲', 'baldwin-tests': '美洲', 'baldwin-lab': '美洲', 'freud-history': '歐洲'})

# 12/24 09:44 衝刺新書
KIND.update({'red-black': '愛情與婚姻小說', 'chekhov-darling': '短篇小說', 'chekhov-wife': '短篇小說', 'woodlanders': '愛情與婚姻小說', 'greenwood-tree': '愛情與婚姻小說', 'barchester': '社會寫實與成長小說', 'way-we-live': '社會寫實與成長小說', 'daniel-deronda': '社會寫實與成長小說', 'no-name': '推理、懸疑與恐怖', 'armadale': '推理、懸疑與恐怖', 'catriona': '冒險與歷史小說', 'light-failed': '社會寫實與成長小說', 'tono-bungay': '社會寫實與成長小說', 'food-gods': '科幻、奇幻與諷刺', 'victory': '冒險與歷史小說', 'typhoon': '冒險與歷史小說', 'shadow-line': '冒險與歷史小說', 'custom-country': '社會寫實與成長小說', 'washington-square': '愛情與婚姻小說', 'blithedale': '社會寫實與成長小說', 'marble-faun': '推理、懸疑與恐怖', 'gilded-age': '科幻、奇幻與諷刺', 'tramp-abroad': '散文與隨筆', 'following-equator': '散文與隨筆', 'sea-wolf': '冒險與歷史小說', 'mcteague': '社會寫實與成長小說', 'five-peppers': '兒童與散文', 'daddy-long-legs': '兒童與散文', 'nils': '兒童與散文', 'eugenie-grandet': '社會寫實與成長小說', 'stendhal-love': '成人文學（18+）', 'balzac-marriage': '成人文學（18+）', 'polynesian-myth': '神話與史詩', 'witmer-clinical': '心理學', 'munsterberg-witness': '心理學', 'munsterberg-industrial': '心理學', 'spearman-g': '心理學', 'cattell-time': '心理學', 'galton-heredity': '心理學', 'jastrow-community': '心理學', 'psych-autobiographies': '心理學', 'ladd-franklin-women': '心理學'})
REGION.update({'red-black': '歐洲', 'chekhov-darling': '歐洲', 'chekhov-wife': '歐洲', 'woodlanders': '歐洲', 'greenwood-tree': '歐洲', 'barchester': '歐洲', 'way-we-live': '歐洲', 'daniel-deronda': '歐洲', 'no-name': '歐洲', 'armadale': '歐洲', 'catriona': '歐洲', 'light-failed': '歐洲', 'tono-bungay': '歐洲', 'food-gods': '歐洲', 'victory': '歐洲', 'typhoon': '歐洲', 'shadow-line': '歐洲', 'custom-country': '美洲', 'washington-square': '美洲', 'blithedale': '美洲', 'marble-faun': '美洲', 'gilded-age': '美洲', 'tramp-abroad': '美洲', 'following-equator': '澳洲', 'sea-wolf': '美洲', 'mcteague': '美洲', 'five-peppers': '美洲', 'daddy-long-legs': '美洲', 'nils': '歐洲', 'eugenie-grandet': '歐洲', 'stendhal-love': '歐洲', 'balzac-marriage': '歐洲', 'polynesian-myth': '澳洲', 'witmer-clinical': '美洲', 'munsterberg-witness': '美洲', 'munsterberg-industrial': '美洲', 'spearman-g': '歐洲', 'cattell-time': '美洲', 'galton-heredity': '歐洲', 'jastrow-community': '美洲', 'psych-autobiographies': '美洲', 'ladd-franklin-women': '美洲'})

# 12/24 11:46 衝刺新書
KIND.update({'pair-blue-eyes': '愛情與婚姻小說', 'chekhov-love': '短篇小說', 'barry-lyndon': '冒險與歷史小說', 'kenilworth': '冒險與歷史小說', 'dombey': '社會寫實與成長小說', 'barnaby-rudge': '冒險與歷史小說', 'chuzzlewit': '社會寫實與成長小說', 'henry-esmond': '冒險與歷史小說', 'joseph-andrews': '科幻、奇幻與諷刺', 'tristram-shandy': '科幻、奇幻與諷刺', 'sentimental-journey': '散文與隨筆', 'plague-year': '冒險與歷史小說', 'taras-bulba': '冒險與歷史小說', 'william-tell': '戲劇', 'conquest-peru': '歷史與人物', 'oregon-trail': '歷史與人物', 'french-revolution': '歷史與人物', 'locke-essay': '近代西方哲學', 'utilitarianism': '近代西方哲學', 'genealogy-morals': '近代西方哲學', 'berkeley-dialogues': '近代西方哲學', 'monadology': '近代西方哲學', 'twenty-thousand': '科幻、奇幻與諷刺', 'romola': '冒險與歷史小說', 'felix-holt': '社會寫實與成長小說', 'pompeii': '冒險與歷史小說', 'westward-ho': '冒險與歷史小說', 'tom-brown': '兒童與散文', 'coral-island': '兒童與散文', 'east-lynne': '愛情與婚姻小說', 'lady-audley': '推理、懸疑與恐怖', 'uncle-silas': '推理、懸疑與恐怖', 'melmoth': '推理、懸疑與恐怖', 'wieland': '推理、懸疑與恐怖', 'sons-lovers': '成人文學（18+）', 'camille': '成人文學（18+）', 'legends-maui': '神話與史詩', 'hawaiian-folk': '民間故事與奇譚', 'volcano-legends': '神話與史詩', 'munsterberg-essays': '心理學', 'cattell-mental': '心理學', 'cattell-labs': '心理學', 'peirce-small': '心理學', 'morgan-modification': '心理學', 'jastrow-mental': '心理學', 'washburn-introspection': '心理學'})
REGION.update({'pair-blue-eyes': '歐洲', 'chekhov-love': '歐洲', 'barry-lyndon': '歐洲', 'kenilworth': '歐洲', 'dombey': '歐洲', 'barnaby-rudge': '歐洲', 'chuzzlewit': '歐洲', 'henry-esmond': '歐洲', 'joseph-andrews': '歐洲', 'tristram-shandy': '歐洲', 'sentimental-journey': '歐洲', 'plague-year': '歐洲', 'taras-bulba': '歐洲', 'william-tell': '歐洲', 'conquest-peru': '美洲', 'oregon-trail': '美洲', 'french-revolution': '歐洲', 'locke-essay': '歐洲', 'utilitarianism': '歐洲', 'genealogy-morals': '歐洲', 'berkeley-dialogues': '歐洲', 'monadology': '歐洲', 'twenty-thousand': '歐洲', 'romola': '歐洲', 'felix-holt': '歐洲', 'pompeii': '歐洲', 'westward-ho': '歐洲', 'tom-brown': '歐洲', 'coral-island': '歐洲', 'east-lynne': '歐洲', 'lady-audley': '歐洲', 'uncle-silas': '歐洲', 'melmoth': '歐洲', 'wieland': '美洲', 'sons-lovers': '歐洲', 'camille': '歐洲', 'legends-maui': '澳洲', 'hawaiian-folk': '澳洲', 'volcano-legends': '澳洲', 'munsterberg-essays': '美洲', 'cattell-mental': '美洲', 'cattell-labs': '美洲', 'peirce-small': '美洲', 'morgan-modification': '歐洲', 'jastrow-mental': '美洲', 'washburn-introspection': '美洲'})

# 12/24 13:47 衝刺新書
KIND.update({'casebook-holmes': '推理、懸疑與恐怖', 'his-last-bow': '推理、懸疑與恐怖', 'murder-links': '推理、懸疑與恐怖', 'poirot-investigates': '推理、懸疑與恐怖', 'wisdom-father-brown': '推理、懸疑與恐怖', 'greenmantle': '冒險與歷史小說', 'second-jungle': '兒童與散文', 'world-set-free': '科幻、奇幻與諷刺', 'sleeper-wakes': '科幻、奇幻與諷刺', 'war-in-air': '科幻、奇幻與諷刺', 'gods-mars': '科幻、奇幻與諷刺', 'warlord-mars': '科幻、奇幻與諷刺', 'tarzan': '冒險與歷史小說', 'sawyer-abroad': '兒童與散文', 'sawyer-detective': '兒童與散文', 'anne-island': '兒童與散文', 'rilla': '兒童與散文', 'story-girl': '兒童與散文', 'amulet': '兒童與散文', 'lyrical-ballads': '經典詩歌', 'paradise-regained': '經典詩歌', 'north-boston': '經典詩歌', 'boys-will': '經典詩歌', 'duchess-malfi': '戲劇', 'volpone': '戲劇', 'school-scandal': '戲劇', 'she-stoops': '戲劇', 'leonardo': '科學經典', 'kant-practical': '近代西方哲學', 'stopes-biography': '歷史與人物', 'radiant-motherhood': '成人文學（18+）', 'lost-girl': '成人文學（18+）', 'trespasser': '成人文學（18+）', 'inca-rites': '宗教經典', 'nigeria-folk': '民間故事與奇譚', 'xhosa-folklore': '民間故事與奇譚', 'hausa-folklore': '民間故事與奇譚', 'bushman-folklore': '民間故事與奇譚', 'south-african-folk': '民間故事與奇譚', 'fjort-folklore': '民間故事與奇譚', 'black-mans-mind': '宗教經典', 'religion-myth': '宗教經典', 'du-bois-negro': '歷史與人物'})
REGION.update({'casebook-holmes': '歐洲', 'his-last-bow': '歐洲', 'murder-links': '歐洲', 'poirot-investigates': '歐洲', 'wisdom-father-brown': '歐洲', 'greenmantle': '歐洲', 'second-jungle': '日本・印度・亞洲', 'world-set-free': '歐洲', 'sleeper-wakes': '歐洲', 'war-in-air': '歐洲', 'gods-mars': '美洲', 'warlord-mars': '美洲', 'tarzan': '非洲與中東', 'sawyer-abroad': '美洲', 'sawyer-detective': '美洲', 'anne-island': '美洲', 'rilla': '美洲', 'story-girl': '美洲', 'amulet': '歐洲', 'lyrical-ballads': '歐洲', 'paradise-regained': '歐洲', 'north-boston': '美洲', 'boys-will': '美洲', 'duchess-malfi': '歐洲', 'volpone': '歐洲', 'school-scandal': '歐洲', 'she-stoops': '歐洲', 'leonardo': '歐洲', 'kant-practical': '歐洲', 'stopes-biography': '歐洲', 'radiant-motherhood': '歐洲', 'lost-girl': '歐洲', 'trespasser': '歐洲', 'inca-rites': '美洲', 'nigeria-folk': '非洲與中東', 'xhosa-folklore': '非洲與中東', 'hausa-folklore': '非洲與中東', 'bushman-folklore': '非洲與中東', 'south-african-folk': '非洲與中東', 'fjort-folklore': '非洲與中東', 'black-mans-mind': '非洲與中東', 'religion-myth': '非洲與中東', 'du-bois-negro': '非洲與中東'})

KIND.update({'lost-world': '科幻、奇幻與諷刺', 'white-company': '冒險與歷史小說', 'five-weeks-balloon': '冒險與歷史小說', 'michael-strogoff': '冒險與歷史小說', 'kingdom-god-within': '政治、經濟與社會', 'inspector-general': '戲劇', 'glimpses-japan': '散文與隨筆', 'post-office': '戲劇', 'good-soldier': '愛情與婚姻小說', 'heretics': '散文與隨筆', 'sesame-lilies': '散文與隨筆', 'culture-anarchy': '政治、經濟與社會', 'sartor-resartus': '散文與隨筆', 'heroes-hero-worship': '歷史與人物', 'life-nelson': '歷史與人物', 'what-is-art': '散文與隨筆', 'best-russian-stories': '短篇小說', 'poison-belt': '科幻、奇幻與諷刺', 'stalky': '社會寫實與成長小說', 'three-men-bummel': '散文與隨筆', 'my-man-jeeves': '短篇小說', 'toys-of-peace': '短篇小說', 'cabbages-kings': '短篇小說', 'devils-dictionary': '科幻、奇幻與諷刺', 'can-such-things-be': '推理、懸疑與恐怖', 'sisters-norris': '愛情與婚姻小說', 'literary-lapses': '散文與隨筆', 'little-men': '兒童與散文', 'edinburgh-notes': '散文與隨筆', 'indiscretions-archie': '短篇小說', 'house-of-life': '成人文學（18+）', 'three-weeks': '成人文學（18+）', 'dangerous-age': '成人文學（18+）', 'cherokee-myths': '神話與史詩', 'zuni-folk': '民間故事與奇譚', 'hopi-traditions': '神話與史詩', 'path-rainbow': '經典詩歌', 'soul-indian': '宗教經典', 'indian-why': '民間故事與奇譚', 'compton-fairy': '民間故事與奇譚', 'mexico-peru-myths': '神話與史詩', 'handsome-lake': '宗教經典', 'mountain-chant': '宗教經典', 'navaho-myths': '神話與史詩'})
REGION.update({'lost-world': '歐洲', 'white-company': '歐洲', 'five-weeks-balloon': '歐洲', 'michael-strogoff': '歐洲', 'kingdom-god-within': '歐洲', 'inspector-general': '歐洲', 'glimpses-japan': '日本・印度・亞洲', 'post-office': '日本・印度・亞洲', 'good-soldier': '歐洲', 'heretics': '歐洲', 'sesame-lilies': '歐洲', 'culture-anarchy': '歐洲', 'sartor-resartus': '歐洲', 'heroes-hero-worship': '歐洲', 'life-nelson': '歐洲', 'what-is-art': '歐洲', 'best-russian-stories': '歐洲', 'poison-belt': '歐洲', 'stalky': '歐洲', 'three-men-bummel': '歐洲', 'my-man-jeeves': '歐洲', 'toys-of-peace': '歐洲', 'cabbages-kings': '美洲', 'devils-dictionary': '美洲', 'can-such-things-be': '美洲', 'sisters-norris': '美洲', 'literary-lapses': '美洲', 'little-men': '美洲', 'edinburgh-notes': '歐洲', 'indiscretions-archie': '美洲', 'house-of-life': '歐洲', 'three-weeks': '歐洲', 'dangerous-age': '歐洲', 'cherokee-myths': '美洲', 'zuni-folk': '美洲', 'hopi-traditions': '美洲', 'path-rainbow': '美洲', 'soul-indian': '美洲', 'indian-why': '美洲', 'compton-fairy': '美洲', 'mexico-peru-myths': '美洲', 'handsome-lake': '美洲', 'mountain-chant': '美洲', 'navaho-myths': '美洲'})

KIND.update({'aino-folk': '民間故事與奇譚', 'basque-legends': '民間故事與奇譚', 'tibetan-tales': '東方經典與思想', 'korean-folk': '民間故事與奇譚', 'iroquois-rites': '宗教經典', 'curiosities-sky': '科學經典', 'vampyre': '推理、懸疑與恐怖', 'game-of-logic': '科學經典', 'morte-arthur-1': '神話與史詩', 'public-opinion': '政治、經濟與社會', 'back-methuselah': '戲劇', 'eliot-poems': '經典詩歌', 'chessmen-mars': '科幻、奇幻與諷刺', 'ragged-dick': '兒童與散文', 'never-never': '散文與隨筆', 'laughter': '近代西方哲學', 'elements-style': '散文與隨筆', 'english-lit-long': '歷史與人物', 'white-horse': '經典詩歌', 'famous-men-ma': '歷史與人物', 'pushkin-tales': '短篇小說', 'lusiad': '神話與史詩', 'steel-flea': '短篇小說', 'deluge-1': '冒險與歷史小說', 'human-nature-conduct': '心理學', 'how-we-think': '心理學', 'will-to-believe': '近代西方哲學', 'mrs-ladybug': '兒童與散文', 'cleopatra-nights': '成人文學（18+）', 'lawrence-love-poems': '成人文學（18+）', 'wage-labour-capital': '政治、經濟與社會', 'value-price-profit': '政治、經濟與社會', 'ebbinghaus-memory': '心理學', 'masnavi': '宗教經典', 'bird-parliament': '經典詩歌', 'gypsy-folk': '民間故事與奇譚', 'skinner-myths': '民間故事與奇譚', 'seneca-myths': '神話與史詩', 'navajo-gambler': '神話與史詩', 'navajo-edwardy': '歷史與人物'})
REGION.update({'aino-folk': '日本・印度・亞洲', 'basque-legends': '歐洲', 'tibetan-tales': '日本・印度・亞洲', 'korean-folk': '日本・印度・亞洲', 'iroquois-rites': '美洲', 'curiosities-sky': '美洲', 'vampyre': '歐洲', 'game-of-logic': '歐洲', 'morte-arthur-1': '歐洲', 'public-opinion': '美洲', 'back-methuselah': '歐洲', 'eliot-poems': '歐洲', 'chessmen-mars': '美洲', 'ragged-dick': '美洲', 'never-never': '澳洲', 'laughter': '歐洲', 'elements-style': '美洲', 'english-lit-long': '美洲', 'white-horse': '歐洲', 'famous-men-ma': '歐洲', 'pushkin-tales': '歐洲', 'lusiad': '歐洲', 'steel-flea': '歐洲', 'deluge-1': '歐洲', 'human-nature-conduct': '美洲', 'how-we-think': '美洲', 'will-to-believe': '美洲', 'mrs-ladybug': '美洲', 'cleopatra-nights': '歐洲', 'lawrence-love-poems': '歐洲', 'wage-labour-capital': '歐洲', 'value-price-profit': '歐洲', 'ebbinghaus-memory': '歐洲', 'masnavi': '非洲與中東', 'bird-parliament': '非洲與中東', 'gypsy-folk': '歐洲', 'skinner-myths': '美洲', 'seneca-myths': '美洲', 'navajo-gambler': '美洲', 'navajo-edwardy': '美洲'})

KIND.update({'bragelonne': '冒險與歷史小說', 'jacobs-room': '社會寫實與成長小說', 'garden-survival': '推理、懸疑與恐怖', 'econ-consequences': '政治、經濟與社會', 'mary-louise': '兒童與散文', 'philippines-century': '政治、經濟與社會', 'reign-of-greed': '社會寫實與成長小說', 'castaways': '冒險與歷史小說', 'ten-days': '歷史與人物', 'antiquary-ghosts': '推理、懸疑與恐怖', 'knew-too-much': '推理、懸疑與恐怖', 'tennyson-early': '經典詩歌', 'eureka': '散文與隨筆', 'dunwich-horror': '推理、懸疑與恐怖', 'gambara': '短篇小說', 'house-borderland': '推理、懸疑與恐怖', 'erewhon': '科幻、奇幻與諷刺', 'mother-goose': '兒童與散文', 'public-speaking': '散文與隨筆', 'sleepy-hollow': '短篇小說', 'ruth-fielding': '兒童與散文', 'sakoontala': '戲劇', 'madman': '經典詩歌', 'forerunner': '經典詩歌', 'volsungs': '神話與史詩', 'nibelungenlied': '神話與史詩', 'song-of-roland': '神話與史詩', 'kotto': '民間故事與奇譚', 'fiammetta': '成人文學（18+）', 'his-hour': '成人文學（18+）', 'jaina-sutras-1': '宗教經典', 'jaina-sutras-2': '宗教經典', 'buddhist-suttas': '宗教經典', 'milinda': '宗教經典', 'shu-king': '東方經典與思想', 'li-ki': '東方經典與思想', 'vendidad': '宗教經典', 'yasts': '宗教經典', 'yasna': '宗教經典', 'bundahis': '宗教經典'})
REGION.update({'bragelonne': '歐洲', 'jacobs-room': '歐洲', 'garden-survival': '歐洲', 'econ-consequences': '歐洲', 'mary-louise': '美洲', 'philippines-century': '日本・印度・亞洲', 'reign-of-greed': '日本・印度・亞洲', 'castaways': '歐洲', 'ten-days': '歐洲', 'antiquary-ghosts': '歐洲', 'knew-too-much': '歐洲', 'tennyson-early': '歐洲', 'eureka': '美洲', 'dunwich-horror': '美洲', 'gambara': '歐洲', 'house-borderland': '歐洲', 'erewhon': '歐洲', 'mother-goose': '歐洲', 'public-speaking': '美洲', 'sleepy-hollow': '美洲', 'ruth-fielding': '美洲', 'sakoontala': '日本・印度・亞洲', 'madman': '非洲與中東', 'forerunner': '非洲與中東', 'volsungs': '歐洲', 'nibelungenlied': '歐洲', 'song-of-roland': '歐洲', 'kotto': '日本・印度・亞洲', 'fiammetta': '歐洲', 'his-hour': '歐洲', 'jaina-sutras-1': '日本・印度・亞洲', 'jaina-sutras-2': '日本・印度・亞洲', 'buddhist-suttas': '日本・印度・亞洲', 'milinda': '日本・印度・亞洲', 'shu-king': '中國', 'li-ki': '中國', 'vendidad': '非洲與中東', 'yasts': '非洲與中東', 'yasna': '非洲與中東', 'bundahis': '非洲與中東'})

KIND.update({'resurrection': '社會寫實與成長小說', 'old-curiosity': '社會寫實與成長小說', 'mary-barton': '社會寫實與成長小說', 'edwin-drood': '推理、懸疑與恐怖', 'vicar-wakefield': '社會寫實與成長小說', 'roxana': '成人文學（18+）', 'bel-ami': '社會寫實與成長小說', 'green-mansions': '愛情與婚姻小說', 'quo-vadis': '冒險與歷史小說', 'pan-tadeusz': '經典詩歌', 'poor-folk': '社會寫實與成長小說', 'possessed': '社會寫實與成長小說', 'eskimo-tales': '民間故事與奇譚', 'kwakiutl-tales': '民間故事與奇譚'})
REGION.update({'resurrection': '歐洲', 'old-curiosity': '歐洲', 'mary-barton': '歐洲', 'edwin-drood': '歐洲', 'vicar-wakefield': '歐洲', 'roxana': '歐洲', 'bel-ami': '歐洲', 'green-mansions': '美洲', 'quo-vadis': '歐洲', 'pan-tadeusz': '歐洲', 'poor-folk': '歐洲', 'possessed': '歐洲', 'eskimo-tales': '美洲', 'kwakiutl-tales': '美洲'})

KIND.update({'motherhood-sexes': '成人文學（18+）', 'lawrence-amores': '成人文學（18+）', 'salammbo': '冒險與歷史小說', 'madame-chrysantheme': '愛情與婚姻小說', 'jurgen': '成人文學（18+）', 'laws-manu': '宗教經典'})
REGION.update({'motherhood-sexes': '歐洲', 'lawrence-amores': '歐洲', 'salammbo': '非洲與中東', 'madame-chrysantheme': '日本・印度・亞洲', 'jurgen': '美洲', 'laws-manu': '日本・印度・亞洲'})

KIND.update({'idiot': '社會寫實與成長小說', 'sentimental-education-1': '愛情與婚姻小說', 'sentimental-education-2': '愛情與婚姻小說', 'lazarillo': '社會寫實與成長小說', 'moll-flanders': '成人文學（18+）', 'adam-bede': '社會寫實與成長小說', 'une-vie': '成人文學（18+）', 'manon-lescaut': '成人文學（18+）', 'venus-adonis': '成人文學（18+）', 'aphrodite': '成人文學（18+）', 'freud-three': '心理學', 'forel-question': '成人文學（18+）', 'perfumed-garden': '成人文學（18+）'})
REGION.update({'idiot': '歐洲', 'sentimental-education-1': '歐洲', 'sentimental-education-2': '歐洲', 'lazarillo': '歐洲', 'moll-flanders': '歐洲', 'adam-bede': '歐洲', 'une-vie': '歐洲', 'manon-lescaut': '歐洲', 'venus-adonis': '歐洲', 'aphrodite': '歐洲', 'freud-three': '歐洲', 'forel-question': '歐洲', 'perfumed-garden': '非洲與中東'})

KIND.update({'psychopathia': '成人文學（18+）'})
REGION.update({'psychopathia': '歐洲'})

KIND.update({'japanese-lit-genji': '東方經典與思想', 'liaisons': '成人文學（18+）', 'charlotte-temple': '愛情與婚姻小說', 'exemplary-novels': '短篇小說', 'chambermaid': '成人文學（18+）', 'ananga-ranga': '成人文學（18+）'})
REGION.update({'japanese-lit-genji': '日本・印度・亞洲', 'liaisons': '歐洲', 'charlotte-temple': '美洲', 'exemplary-novels': '歐洲', 'chambermaid': '歐洲', 'ananga-ranga': '日本・印度・亞洲'})

KIND.update({'rainbow': '成人文學（18+）'})
REGION.update({'rainbow': '歐洲'})

KIND.update({'don-juan': '經典詩歌', 'tess': '愛情與婚姻小說', 'cousin-betty': '社會寫實與成長小說', 'notre-dame': '冒險與歷史小說', 'pamela': '愛情與婚姻小說', 'thais': '科幻、奇幻與諷刺'})
REGION.update({'don-juan': '歐洲', 'tess': '歐洲', 'cousin-betty': '歐洲', 'notre-dame': '歐洲', 'pamela': '歐洲', 'thais': '歐洲'})

KIND.update({'josephus-wars': '歷史經典', 'macaulay-england-1': '歷史經典', 'prescott-mexico-1': '歷史經典', 'vasari-1': '傳記與自傳', 'harvey-heart': '科學經典', 'epictetus': '古希臘羅馬哲學', 'seneca-dialogues': '古希臘羅馬哲學', 'cicero-friendship': '古希臘羅馬哲學', 'plato-laws': '古希臘羅馬哲學', 'phaedra': '戲劇', 'le-cid': '戲劇', 'life-dream': '戲劇', 'cyrano': '戲劇', 'strindberg-plays': '戲劇', 'mahabharata-1': '神話與史詩', 'sappho': '經典詩歌', 'cyropaedia': '歷史經典', 'polybius-1': '歷史經典', 'bede': '歷史經典', 'bernal-diaz-1': '歷史經典', 'dutch-republic': '歷史經典', 'renaissance-italy': '歷史經典', 'malay-archipelago-1': '科學經典', 'waley-chinese-poems': '經典詩歌', 'hafiz-bell': '經典詩歌', 'persian-mystics-rumi': '東方經典與思想', 'kashf-mahjub': '宗教經典', 'the-sheik': '成人文學（18+）', 'tacitus-germania': '歷史經典', 'human-marriage': '政治、經濟與社會', 'einhard': '傳記與自傳', 'jung-association': '心理學', 'sanford-course': '心理學', 'calkins-association': '心理學', 'psych-papers-1879': '心理學', 'wundt-physio': '心理學', 'chauncey-wright': '科學經典', 'lafargue-lazy': '政治、經濟與社會', 'bebel-woman': '政治、經濟與社會', 'kautsky-class-struggle': '政治、經濟與社會'})
REGION.update({'josephus-wars': '非洲與中東', 'macaulay-england-1': '歐洲', 'prescott-mexico-1': '美洲', 'vasari-1': '歐洲', 'harvey-heart': '歐洲', 'epictetus': '歐洲', 'seneca-dialogues': '歐洲', 'cicero-friendship': '歐洲', 'plato-laws': '歐洲', 'phaedra': '歐洲', 'le-cid': '歐洲', 'life-dream': '歐洲', 'cyrano': '歐洲', 'strindberg-plays': '歐洲', 'mahabharata-1': '日本・印度・亞洲', 'sappho': '歐洲', 'cyropaedia': '非洲與中東', 'polybius-1': '歐洲', 'bede': '歐洲', 'bernal-diaz-1': '美洲', 'dutch-republic': '歐洲', 'renaissance-italy': '歐洲', 'malay-archipelago-1': '日本・印度・亞洲', 'waley-chinese-poems': '中國', 'hafiz-bell': '非洲與中東', 'persian-mystics-rumi': '非洲與中東', 'kashf-mahjub': '非洲與中東', 'the-sheik': '非洲與中東', 'tacitus-germania': '歐洲', 'human-marriage': '歐洲', 'einhard': '歐洲', 'jung-association': '歐洲', 'sanford-course': '美洲', 'calkins-association': '美洲', 'psych-papers-1879': '美洲', 'wundt-physio': '歐洲', 'chauncey-wright': '美洲', 'lafargue-lazy': '歐洲', 'bebel-woman': '歐洲', 'kautsky-class-struggle': '歐洲'})

KIND.update({'brantome-1': '成人文學（18+）', 'brantome-2': '成人文學（18+）', 'ellis-4': '成人文學（18+）', 'ellis-6': '成人文學（18+）', 'maupin-1': '成人文學（18+）', 'maupin-2': '成人文學（18+）', 'woman-puppet': '成人文學（18+）', 'bloch-sexual-life': '成人文學（18+）', 'historia-calamitatum': '傳記與自傳', 'droll-stories': '成人文學（18+）'})
REGION.update({'brantome-1': '歐洲', 'brantome-2': '歐洲', 'ellis-4': '歐洲', 'ellis-6': '歐洲', 'maupin-1': '歐洲', 'maupin-2': '歐洲', 'woman-puppet': '歐洲', 'bloch-sexual-life': '歐洲', 'historia-calamitatum': '歐洲', 'droll-stories': '歐洲'})

KIND.update({'lafontaine-tales': '成人文學（18+）', 'cent-nouvelles': '成人文學（18+）', 'secret-history': '歷史經典'})
REGION.update({'lafontaine-tales': '歐洲', 'cent-nouvelles': '歐洲', 'secret-history': '歐洲'})

KIND.update({'satyricon': '成人文學（18+）', 'casanova': '成人文學（18+）', 'monk': '推理、懸疑與恐怖', 'germinal': '社會寫實與成長小說', 'maupassant-complete': '短篇小說', 'heptameron-1': '成人文學（18+）', 'heptameron-2': '成人文學（18+）', 'heptameron-3': '成人文學（18+）', 'heptameron-4': '成人文學（18+）', 'heptameron-5': '成人文學（18+）'})
REGION.update({'satyricon': '歐洲', 'casanova': '歐洲', 'monk': '歐洲', 'germinal': '歐洲', 'maupassant-complete': '歐洲', 'heptameron-1': '歐洲', 'heptameron-2': '歐洲', 'heptameron-3': '歐洲', 'heptameron-4': '歐洲', 'heptameron-5': '歐洲'})

# 12/23 使用者要「更詳細的分類」：把「經典小說」拆成六類（新書沒指定分類時仍歸「經典小說」）
NOVEL_SUB = {
    '中國古典小說': 'journey-west water-margin fengshen rulin haoqiu hongloumeng-cn sanguo-cn jinghuayuan laocan suitang dongzhou ershinian sanxia ernv shuotang red-chamber red-chamber-2 three-kingdoms',
    '愛情與婚姻小說': 'pride-prejudice sense-sensibility persuasion emma northanger mansfield jane-eyre wuthering-heights middlemarch room-view enchanted-april blue-castle north-south age-innocence portrait-lady ethan-frome anna-karenina bovary werther madding scarlet-letter',
    '社會寫實與成長小說': 'oliver-twist copperfield great-expectations bleak-house hard-times christmas-carol vanity-fair cranford silas-marner casterbridge tom-jones humphry-clinker little-women anne tom-sawyer huck-finn uncle-tom jungle my-antonia great-gatsby sun-also-rises crime-punishment karamazov notes-underground dead-souls fathers-sons les-mis noli home-world ulysses three-men-boat',
    '冒險與歷史小說': 'treasure-island kidnapped robinson-crusoe monte-cristo twenty-years ivanhoe last-mohicans scarlet-pimpernel zenda king-solomon prester-john kim call-wild white-fang moby-dick heart-darkness eighty-days two-cities war-peace hadji-murad red-badge quixote',
    '推理、懸疑與恐怖': 'study-scarlet sign-four baskervilles moonstone woman-white dracula jekyll-hyde dorian-gray frankenstein',
    '科幻、奇幻與諷刺': 'time-machine war-worlds gulliver candide connecticut',
}
for _k, _ids in NOVEL_SUB.items():
    for _b in _ids.split():
        if KIND.get(_b, '經典小說') == '經典小說':
            KIND[_b] = _k


# 哲學、詩歌、戲劇也再細分
for _k, _ids in {
    '古希臘羅馬哲學': 'meditations apology republic enchiridion consolation symposium nicomachean aristotle-politics lucretius augustine',
    '莎士比亞': 'lamb-shakespeare hamlet macbeth romeo-juliet king-lear midsummer merchant-venice julius-caesar othello tempest sonnets',
    '中文詩詞與戲曲': 'shijing-cn libai renjian mudanting xixiang',
}.items():
    for _b in _ids.split():
        KIND[_b] = _k
KIND.update({k: '近代西方哲學' for k, v in KIND.items() if v == '西方哲學'})


if __name__ == "__main__":
    main()
