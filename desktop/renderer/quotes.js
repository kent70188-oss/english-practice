import { storyOf } from './quotes_story.js';
// 首頁「今日名言」：每天一句有出處的英文名言（作者都過世很久、出處查得到；網路上常見但出處不明的不放）
// q 原文、who 作者、src 出處、zh 中文、bg 背景（自己寫的）、w 重點字 [英文, 中文]
export const QUOTES = [
  { q: 'We hold these truths to be self-evident, that all men are created equal.', who: 'Thomas Jefferson 等', src: '美國獨立宣言，1776', zh: '我們認為這些真理不證自明：人人生而平等。', bg: '獨立宣言第二段的開頭，是英文裡最常被引用的一句話。self-evident 是「不用證明就很明顯的」；後來美國廢奴運動、民權運動都拿這句話來要求真正的平等。', w: [['self-evident', '不證自明的'], ['truth', '真理'], ['be created equal', '生而平等']] },
  { q: 'Government of the people, by the people, for the people, shall not perish from the earth.', who: 'Abraham Lincoln', src: '蓋茲堡演說，1863', zh: '民有、民治、民享的政府，必不會從地球上消失。', bg: '林肯在南北戰爭最慘烈的戰役之後，在陣亡將士墓園的演說只講了兩分鐘，最後這句成了民主的定義。孫中山的「民有、民治、民享」就是從這裡翻譯來的。', w: [['perish', '滅亡、消失'], ['of / by / for the people', '屬於／由／為了人民']] },
  { q: 'Ask not what your country can do for you—ask what you can do for your country.', who: 'John F. Kennedy', src: '就職演說，1961', zh: '不要問國家能為你做什麼，要問你能為國家做什麼。', bg: '甘迺迪 43 歲就任總統時說的話。Ask not 是比較正式、古典的說法（一般說 Don\'t ask）。前後兩句把同樣的字倒過來排，這種修辭叫「交錯配列」，讓句子好記又有力。', w: [['ask not', '不要問（正式說法）'], ['do for', '為……做']] },
  { q: 'The only thing we have to fear is fear itself.', who: 'Franklin D. Roosevelt', src: '第一次就職演說，1933', zh: '我們唯一需要恐懼的，就是恐懼本身。', bg: '小羅斯福在經濟大蕭條最嚴重的時候就任，銀行一家家倒閉。他想告訴大家：真正讓局面更糟的是恐慌。', w: [['fear', '恐懼；害怕'], ['itself', '本身']] },
  { q: 'A house divided against itself cannot stand.', who: 'Abraham Lincoln', src: '演說，1858', zh: '一個自相紛爭的家是站不住的。', bg: '林肯借用聖經的句子，說美國不能一半蓄奴、一半自由，遲早要統一成一種。現在常用來形容團隊或家庭內鬨。', w: [['divided', '分裂的'], ['stand', '站得住、維持下去']] },
  { q: 'With malice toward none, with charity for all.', who: 'Abraham Lincoln', src: '第二次就職演說，1865', zh: '不對任何人懷著惡意，對所有人抱持寬厚。', bg: '南北戰爭快結束時，林肯沒有要報復南方，而是呼籲療傷、和解。一個多月後他就遇刺了。', w: [['malice', '惡意'], ['charity', '寬厚、仁愛（不只是慈善）']] },
  { q: 'Early to bed and early to rise, makes a man healthy, wealthy, and wise.', who: 'Benjamin Franklin', src: '窮理查年鑑，1735', zh: '早睡早起，使人健康、富有又聰明。', bg: '富蘭克林每年出版的年鑑裡放了很多押韻的小格言，這句 rise／wise 押韻，healthy／wealthy 也押韻，所以三百年來大家都記得。', w: [['rise', '起床'], ['wealthy', '富有的'], ['wise', '有智慧的']] },
  { q: 'Well done is better than well said.', who: 'Benjamin Franklin', src: '窮理查年鑑，1737', zh: '做得好，勝過說得好。', bg: '只用六個字就把「行動比口號重要」說完。well done 也是稱讚別人「做得好！」的常用語。', w: [['well done', '做得好'], ['well said', '說得好']] },
  { q: 'Lost time is never found again.', who: 'Benjamin Franklin', src: '窮理查年鑑，1748', zh: '失去的時間永遠找不回來。', bg: 'lost 和 found 是一對反義字（失物招領就叫 lost and found），用在時間上特別有感覺。', w: [['lost', '失去的'], ['found', 'find（找到）的過去分詞']] },
  { q: 'Little strokes fell great oaks.', who: 'Benjamin Franklin', src: '窮理查年鑑，1750', zh: '小斧頭一下一下，也能砍倒大橡樹。', bg: '這裡的 fell 不是 fall 的過去式，而是另一個動詞「砍倒（樹）」。意思跟「滴水穿石」一樣：每天一點點，累積起來很可怕。', w: [['stroke', '（斧頭）一擊'], ['fell', '砍倒（動詞）'], ['oak', '橡樹']] },
  { q: 'It is better to offer no excuse than a bad one.', who: 'George Washington', src: '寫給姪女的信，1791', zh: '寧可不找藉口，也不要找個爛藉口。', bg: '美國第一任總統寫給家人的信。offer an excuse 是「提出藉口」，one 代替前面的 excuse。', w: [['offer', '提出'], ['excuse', '藉口']] },
  { q: 'Books are the quietest and most constant of friends; they are the most accessible and wisest of counsellors, and the most patient of teachers.', who: 'Charles W. Eliot', src: '哈佛大學校長，《The Happy Life》，1896', zh: '書是最安靜、最忠實的朋友；是最容易找到、最有智慧的顧問，也是最有耐心的老師。', bg: 'Eliot 當了 40 年哈佛校長（1869–1909），把哈佛從小學院變成現代大學。這是真的出自哈佛校長的話，不是網路上流傳的「哈佛圖書館訓言」（那些是編的）。', w: [['constant', '始終如一的'], ['accessible', '容易取得的'], ['counsellor', '顧問']] },
  { q: 'Genius is one per cent inspiration, ninety-nine per cent perspiration.', who: 'Thomas Edison', src: '約 1903 年的談話（後來在雜誌上被引用）', zh: '天才是百分之一的靈感，加上百分之九十九的汗水。', bg: 'inspiration（靈感）和 perspiration（流汗）只差幾個字母，讀起來有押韻的效果。', w: [['genius', '天才'], ['inspiration', '靈感'], ['perspiration', '汗水']] },
  { q: 'Nothing great was ever achieved without enthusiasm.', who: 'Ralph Waldo Emerson', src: '散文〈Circles〉，1841', zh: '沒有熱情，就不曾成就任何偉大的事。', bg: '愛默生是美國最重要的思想家之一。Nothing … ever … without 是用雙重否定來強調。', w: [['achieve', '達成'], ['enthusiasm', '熱情']] },
  { q: 'If one advances confidently in the direction of his dreams, he will meet with a success unexpected in common hours.', who: 'Henry David Thoreau', src: '《湖濱散記》（Walden），1854', zh: '只要朝著夢想的方向自信前進，就會遇到平常想不到的成功。', bg: '梭羅在湖邊小木屋獨居兩年後寫的書。網路上常見的「Go confidently in the direction of your dreams」是改寫過的版本，這句才是原文（中間省略了一段）。', w: [['advance', '前進'], ['confidently', '有自信地'], ['meet with', '遇到']] },
  { q: 'Courage is resistance to fear, mastery of fear—not absence of fear.', who: 'Mark Twain', src: '《傻瓜威爾遜》，1894', zh: '勇氣是抵抗恐懼、駕馭恐懼，而不是沒有恐懼。', bg: '馬克・吐溫的小說每章開頭都有一句他編的「格言」，這是其中一句。網路上很多「馬克吐溫名言」其實不是他說的，這句有出處。', w: [['resistance', '抵抗'], ['mastery', '掌控、精通'], ['absence', '沒有、不在']] },
  { q: 'Always do right. This will gratify some people and astonish the rest.', who: 'Mark Twain', src: '寫給青年團體的短箋，1901', zh: '永遠做對的事。這會讓一些人高興，也讓其他人大吃一驚。', bg: '典型的馬克・吐溫式幽默：前半句很正經，後半句偷偷酸了一下「做對的事的人很少」。', w: [['gratify', '使滿意'], ['astonish', '使驚訝'], ['the rest', '其餘的人']] },
  { q: 'We are all in the gutter, but some of us are looking at the stars.', who: 'Oscar Wilde', src: '劇本《溫夫人的扇子》，1892', zh: '我們都在陰溝裡，但有些人仰望著星星。', bg: '王爾德最有名的一句台詞。網路上的「Be yourself; everyone else is already taken.」找不到他寫過的出處，這句才是他的。', w: [['gutter', '水溝、陰溝']] },
  { q: 'Experience is the name everyone gives to their mistakes.', who: 'Oscar Wilde', src: '劇本《溫夫人的扇子》，1892', zh: '經驗，是每個人替自己的錯誤取的名字。', bg: '王爾德很會用一句話把事情翻過來看：我們嘴上說「累積經驗」，其實就是犯過的錯。', w: [['experience', '經驗'], ['mistake', '錯誤']] },
  { q: 'This above all: to thine own self be true.', who: 'William Shakespeare', src: '《哈姆雷特》，約 1600', zh: '最重要的是：要忠於你自己。', bg: '父親送兒子出遠門前的叮嚀。thine 是古英文的 your，be true to 是「忠於」，這句把順序倒過來放，聽起來更莊重。', w: [['thine', '你的（古英文）'], ['be true to', '忠於']] },
  { q: "All the world's a stage, and all the men and women merely players.", who: 'William Shakespeare', src: '《皆大歡喜》，約 1599', zh: '整個世界是一座舞台，所有男男女女都只是演員。', bg: '接下來的台詞把人的一生分成七個階段，從嬰兒演到老年。英文裡很多說法都來自莎士比亞。', w: [['stage', '舞台'], ['merely', '只是'], ['player', '演員（古義）']] },
  { q: 'The fault, dear Brutus, is not in our stars, but in ourselves.', who: 'William Shakespeare', src: '《凱撒大帝》，1599', zh: '親愛的布魯特斯，錯不在我們的命運，而在我們自己。', bg: 'stars 在這裡指「星象、命運」。意思是：別怪運氣，要看自己怎麼做。', w: [['fault', '過錯'], ['stars', '命運（古義）']] },
  { q: 'Learning without thought is labour lost; thought without learning is perilous.', who: '孔子', src: '《論語》，James Legge 英譯，1861', zh: '學而不思則罔，思而不學則殆。', bg: '這是十九世紀英國漢學家理雅各（James Legge）的譯法。對照中文原文看英文，可以學到怎麼用英文表達抽象的想法。', w: [['labour lost', '白費力氣'], ['perilous', '危險的']] },
  { q: 'Such as are thy habitual thoughts, such also will be the character of thy mind; for the soul is dyed by the thoughts.', who: 'Marcus Aurelius', src: '《沉思錄》第五卷，George Long 英譯，1862', zh: '你平常怎麼想，你的心就會變成什麼樣子；因為靈魂是被思想染色的。', bg: '羅馬皇帝寫給自己看的筆記。dyed 是「染色」，把思想比喻成染料，天天想的事會慢慢染進你這個人。', w: [['habitual', '習慣性的'], ['character', '性格'], ['dye', '染色']] },
  { q: 'No longer talk at all about the kind of man that a good man ought to be, but be such.', who: 'Marcus Aurelius', src: '《沉思錄》第十卷，George Long 英譯，1862', zh: '別再談論一個好人應該是什麼樣子了，直接成為那樣的人。', bg: '網路上流行的「Waste no more time arguing what a good man should be. Be one.」是現代的譯本（還有版權）；這是 1862 年的舊譯本，意思一樣。', w: [['ought to', '應該'], ['such', '那樣的（人）']] },
  { q: 'Success is to be measured not so much by the position that one has reached in life as by the obstacles which he has overcome.', who: 'Booker T. Washington', src: '《從奴隸到教育家》（Up from Slavery），1901', zh: '衡量成功，與其看一個人爬到多高的位置，不如看他克服了多少障礙。', bg: '作者生下來就是奴隸，後來自學、創辦黑人大學。not so much A as B 是「與其說 A，不如說 B」，很好用的句型。', w: [['measure', '衡量'], ['obstacle', '障礙'], ['overcome', '克服']] },
  { q: 'From that moment, I understood the pathway from slavery to freedom.', who: 'Frederick Douglass', src: '《道格拉斯自述》，1845', zh: '從那一刻起，我明白了從奴役通往自由的路。', bg: '道格拉斯小時候聽到主人說「不能讓奴隸學認字，學了就管不住了」，他就明白：讀書識字就是通往自由的路。', w: [['pathway', '道路'], ['slavery', '奴隸制度'], ['freedom', '自由']] },
  { q: 'We the People of the United States, in Order to form a more perfect Union, establish Justice, insure domestic Tranquility, provide for the common defence, promote the general Welfare, and secure the Blessings of Liberty to ourselves and our Posterity, do ordain and establish this Constitution for the United States of America.', who: '美國制憲會議', src: '美國憲法前言，1787', zh: '我們美國人民，為了建立更完善的聯邦、樹立正義、確保國內安寧、提供共同防衛、增進全民福利，並使我們自己和後代得享自由的恩賜，特制定並確立這部美利堅合眾國憲法。', bg: '整段只有一個句子，主詞是 We the People，動詞是最後的 do ordain and establish，中間用 in order to 帶出六個目的。很多美國學生會背這段。', w: [['tranquility', '安寧'], ['posterity', '後代子孫'], ['ordain', '制定']] },
  // ---- 英國、歐洲、俄國、澳洲 ----
  { q: 'I know I have the body of a weak and feeble woman; but I have the heart and stomach of a king, and of a king of England too.', who: 'Elizabeth I', src: '提爾伯里演說，1588', zh: '我知道我有一副柔弱女子的身軀，但我有一顆國王的心和膽量，而且是英格蘭國王的。', bg: '西班牙無敵艦隊要攻打英國時，女王騎馬到軍營對士兵說的話。stomach 在古英文裡也指「勇氣、膽量」。', w: [['feeble', '虛弱的'], ['stomach', '膽量（古義）']] },
  { q: 'No man is an island, entire of itself; every man is a piece of the continent, a part of the main.', who: 'John Donne', src: '《Devotions upon Emergent Occasions》第 17 篇，1624', zh: '沒有人是一座孤島，可以自成一體；每個人都是大陸的一片，是整體的一部分。', bg: '英國詩人鄧恩生重病時寫的沉思。後面還有一句「不要問喪鐘為誰而敲，它為你而敲」，海明威的小說《戰地鐘聲》書名就是從這裡來的。', w: [['entire', '完整的'], ['continent', '大陸'], ['the main', '大陸、整體（古義）']] },
  { q: 'The life which is unexamined is not worth living.', who: 'Socrates', src: '柏拉圖《申辯篇》，Benjamin Jowett 英譯', zh: '未經檢視的人生不值得活。', bg: '蘇格拉底在法庭上寧可被判死刑，也不願意停止追問、思考。「經典好書 → 傳記與自傳」裡有整篇《蘇格拉底的申辯》。', w: [['unexamined', '沒有經過檢視的'], ['worth', '值得']] },
  { q: 'If I have seen further it is by standing on the shoulders of Giants.', who: 'Isaac Newton', src: '寫給虎克的信，1676', zh: '如果說我看得比別人遠，那是因為我站在巨人的肩膀上。', bg: '牛頓用這句話表示自己的發現是建立在前人的研究上。現在 Google 學術搜尋首頁還放著「站在巨人的肩膀上」。', w: [['further', '更遠'], ['shoulder', '肩膀'], ['giant', '巨人']] },
  { q: 'It is a truth universally acknowledged, that a single man in possession of a good fortune, must be in want of a wife.', who: 'Jane Austen', src: '《傲慢與偏見》開頭，1813', zh: '有錢的單身漢一定想娶個太太，這是舉世公認的真理。', bg: '英國文學最有名的開頭之一，其實是在反諷：真正「想要」的是那些想把女兒嫁給有錢人的家庭。', w: [['universally', '普遍地'], ['acknowledge', '承認'], ['in want of', '需要']] },
  { q: 'It was the best of times, it was the worst of times.', who: 'Charles Dickens', src: '《雙城記》開頭，1859', zh: '那是最好的時代，也是最壞的時代。', bg: '寫法國大革命時代的倫敦和巴黎。後面一連串「it was the age of…」都用對比，是學英文排比句最好的例子。', w: [['the best of times', '最好的時代']] },
  { q: 'Happy families are all alike; every unhappy family is unhappy in its own way.', who: 'Leo Tolstoy', src: '《安娜・卡列尼娜》開頭，Constance Garnett 英譯，1901', zh: '幸福的家庭都很相似；不幸的家庭各有各的不幸。', bg: '俄國文豪托爾斯泰的名句，常被引用在各種領域：成功需要很多條件同時成立，失敗只要少一個就夠了。', w: [['alike', '相像的'], ['in its own way', '用它自己的方式']] },
  { q: 'Brevity is the sister of talent.', who: 'Anton Chekhov', src: '寫給哥哥的信，1889', zh: '簡潔是才華的姊妹。', bg: '契訶夫是短篇小說大師，他認為好的文章要能用最少的字說最多的事。寫英文作文也一樣。', w: [['brevity', '簡潔'], ['talent', '才華']] },
  { q: 'I think, hence I am.', who: 'René Descartes', src: '《談談方法》，1637（John Veitch 英譯，1850）', zh: '我思故我在。', bg: '法國哲學家笛卡兒想找一件絕對不能懷疑的事：就算一切都可以懷疑，「正在懷疑的我」一定存在。一般更常見的英文是 I think, therefore I am。', w: [['hence', '因此'], ['therefore', '因此']] },
  { q: 'Deeds, not words.', who: 'Emmeline Pankhurst 與婦女社會政治聯盟', src: '英國女性參政權運動口號，1903 起', zh: '要行動，不要空話。', bg: '英國女性爭取投票權時的口號。她們覺得光靠請願沒用，要用行動逼政府面對。英國女性在 1918 年開始有投票權。', w: [['deed', '行動、作為']] },
  { q: 'The crimson thread of kinship runs through us all.', who: 'Henry Parkes', src: '澳洲聯邦會議，墨爾本，1890', zh: '那條血緣的紅線，貫穿我們每一個人。', bg: '被稱為「澳洲聯邦之父」的帕克斯，用這句話說服各個殖民地合併成一個國家；澳洲在 1901 年成立聯邦。', w: [['crimson', '深紅色的'], ['kinship', '親屬關係、血緣']] },
  // ---- 學校的校訓與教育家 ----
  { q: 'Truth.', who: '哈佛大學校訓', src: '拉丁文 Veritas，1643 年起使用', zh: '真理。', bg: '哈佛的校徽上就寫著 VE-RI-TAS 三個字。很多英文字都來自拉丁文，veritas 就是 verify（查證）、verdict（判決）的字根。', w: [['veritas', '真理（拉丁文）'], ['verify', '查證']] },
  { q: 'Light and truth.', who: '耶魯大學校訓', src: '拉丁文 Lux et veritas', zh: '光明與真理。', bg: 'lux（光）是 lucid（清楚的）、illuminate（照亮）的字根。', w: [['lux', '光（拉丁文）'], ['illuminate', '照亮']] },
  { q: 'Mind and hand.', who: '麻省理工學院（MIT）校訓', src: '拉丁文 Mens et Manus，1861', zh: '頭腦與雙手。', bg: '意思是理論和動手實作一樣重要。manus（手）是 manual（手動的）、manufacture（製造）的字根。', w: [['manual', '手動的'], ['manufacture', '製造']] },
  { q: 'The stars change, but the mind remains the same.', who: '雪梨大學校訓', src: '拉丁文 Sidere mens eadem mutato', zh: '星辰改變，心志不變。', bg: '澳洲第一所大學（1850 年創立）。意思是：從英國來到南半球，看到的星空不一樣了，但追求知識的心還是一樣。', w: [['remain', '保持'], ['the same', '一樣的']] },
  { q: 'I shall grow in the esteem of future generations.', who: '墨爾本大學校訓', src: '拉丁文 Postera crescam laude', zh: '我將在後代的讚譽中成長。', bg: '墨爾本大學 1853 年創立，校訓出自羅馬詩人賀拉斯。esteem 是「尊敬、好評」。', w: [['esteem', '尊敬、好評'], ['generation', '世代']] },
  { q: 'Not for oneself.', who: '美國菲利普斯中學（Phillips Academy、Phillips Exeter Academy）校訓', src: '拉丁文 Non Sibi，1778 起', zh: '不為自己。', bg: '美國歷史最悠久的兩所寄宿高中共用的校訓，意思是學到的東西要拿來幫助別人。', w: [['oneself', '自己']] },
  { q: 'The end depends upon the beginning.', who: '菲利普斯中學（Phillips Academy Andover）校訓', src: '拉丁文 Finis Origine Pendet', zh: '結果取決於開始。', bg: '高中時打下的基礎，決定以後能走多遠。depend upon 跟 depend on 一樣，upon 比較正式。', w: [['depend upon', '取決於'], ['origin', '起源']] },
  { q: 'Be ashamed to die until you have won some victory for humanity.', who: 'Horace Mann', src: '安提阿學院畢業典禮致詞，1859', zh: '在你為人類贏得某種勝利之前，死去是可恥的。', bg: '賀拉斯・曼是「美國公立教育之父」，推動讓每個孩子都能免費上學。這是他過世前幾個星期對畢業生說的話。', w: [['ashamed', '羞愧的'], ['victory', '勝利'], ['humanity', '人類']] },
  // ---- 亞洲、中東 ----
  { q: 'Where the mind is without fear and the head is held high; where knowledge is free.', who: 'Rabindranath Tagore', src: '《吉檀迦利》第 35 首，1912（作者自己英譯）', zh: '在那心中無所畏懼、頭抬得高高的地方；在那知識自由的地方。', bg: '泰戈爾是第一位得到諾貝爾文學獎的亞洲人。這首詩是他對印度未來的祈願，常在印度學校朗讀。', w: [['held high', '高高抬起'], ['knowledge', '知識']] },
  { q: 'Arise, awake, and stop not till the goal is reached.', who: 'Swami Vivekananda', src: '印度巡迴演講，1897（取自古印度經典《羯陀奧義書》）', zh: '起來，醒來，不達目標絕不停止。', bg: '辨喜把古老經典裡的一句話變成鼓勵年輕人的口號。stop not 是古典的否定說法，現在說 don\'t stop。', w: [['arise', '起來'], ['awake', '醒來'], ['goal', '目標']] },
  { q: 'If you know the enemy and know yourself, you need not fear the result of a hundred battles.', who: '孫子', src: '《孫子兵法・謀攻篇》，Lionel Giles 英譯，1910', zh: '知己知彼，百戰不殆。', bg: '兩千五百年前的兵法，現在常被用在商業、運動和考試準備上：先了解對手，也了解自己。need not＝不必。', w: [['enemy', '敵人'], ['need not', '不必'], ['battle', '戰役']] },
  { q: 'Teaism is a cult founded on the adoration of the beautiful among the sordid facts of everyday existence.', who: '岡倉天心', src: '《茶之書》第一章，1906（原文就是英文）', zh: '茶道是一種信仰，建立在對平凡瑣碎日常裡「美」的崇敬之上。', bg: '日本美術家岡倉天心在美國波士頓用英文寫下這本書，向西方介紹東方的美學。cult 在這裡是「崇拜、信仰」，不是邪教。', w: [['adoration', '崇敬'], ['sordid', '骯髒的、不堪的'], ['existence', '存在、生活']] },
  { q: 'Your children are not your children. They are the sons and daughters of Life\'s longing for itself.', who: 'Kahlil Gibran', src: '《先知》〈論孩子〉，1923', zh: '你的孩子不是你的孩子，他們是「生命」對自身渴望所生的兒女。', bg: '黎巴嫩出生、在美國生活的紀伯倫用英文寫成《先知》，是二十世紀最暢銷的詩集之一。', w: [['longing', '渴望'], ['itself', '它自己']] },
  { q: 'While we are postponing, life speeds by. Nothing, Lucilius, is ours, except time.', who: 'Seneca', src: '《給盧基里烏斯的道德書信》第 1 封〈論珍惜時間〉，約西元 65 年（Gummere 1917 年英譯）', zh: '我們一再拖延的時候，人生就飛快地過去了。盧基里烏斯，除了時間，沒有什麼是真正屬於我們的。', bg: '古羅馬哲學家塞內卡晚年寫給朋友的信，第一封就談時間：錢可以賺回來，時間用掉就沒了。', w: [['postpone', '延後、拖延'], ['speed by', '飛快過去'], ['except', '除了']] },
  { q: "For the secret of man's being is not only to live but to have something to live for.", who: 'Fyodor Dostoevsky', src: '《卡拉馬助夫兄弟們》第五卷第五章〈宗教大法官〉，1880（Constance Garnett 1912 年英譯）', zh: '因為人存在的祕密，不只是活著，而是要有值得為它而活的東西。', bg: '俄國作家杜斯妥也夫斯基最後一部長篇小說裡，伊凡講的「宗教大法官」故事中的一句話，常被引用來談人生意義。', w: [['secret', '祕密、奧祕'], ['being', '存在'], ['live for', '為……而活']] },
  { q: 'Among individuals, as among nations, respect for the rights of others is peace.', who: 'Benito Juárez', src: '〈告全國人民書〉，墨西哥城，1867 年 7 月 15 日（原文西班牙文）', zh: '人與人之間，就像國與國之間一樣，尊重別人的權利，就是和平。', bg: '墨西哥第一位原住民總統胡亞雷斯擊退法國扶植的帝國、回到首都時發表的宣言；原文 Entre los individuos, como entre las naciones, el respeto al derecho ajeno es la paz。', w: [['individual', '個人'], ['nation', '國家'], ['respect', '尊重'], ['rights', '權利']] },
  { q: 'Spes Bona — Good Hope.', who: '南非開普敦大學校訓', src: '開普敦大學校徽（拉丁文校訓）', zh: '美好的希望。', bg: '開普敦大學是南非最古老的大學，前身是 1829 年創立的南非學院。校訓來自開普敦附近的好望角（Cape of Good Hope）。', w: [['hope', '希望'], ['cape', '岬角']] },
  { q: 'Veritas lux mea — The truth is my light.', who: '韓國首爾大學校訓', src: '首爾大學校徽（拉丁文校訓），1946 年創校', zh: '真理是我的光。', bg: '首爾大學 1946 年成立，是韓國最有名的國立大學。校徽打開的書頁上寫著這句拉丁文，韓文是「진리는 나의 빛」。', w: [['truth', '真理'], ['light', '光']] },
  { q: 'The Moving Finger writes; and, having writ, Moves on: nor all thy Piety nor Wit Shall lure it back to cancel half a Line.', who: 'Omar Khayyám', src: '《魯拜集》第 51 首（Edward FitzGerald 1859 年英譯初版）', zh: '那根移動的手指寫著，寫完了就繼續往前；你再虔誠、再聰明，也不能叫它回頭塗掉半行字。', bg: '11 世紀波斯（今伊朗）的數學家、天文學家兼詩人奧瑪・開儼寫的四行詩，意思是發生過的事無法改變，要珍惜當下。', w: [['writ', 'write 的古老過去分詞'], ['piety', '虔誠'], ['wit', '聰明才智'], ['cancel', '取消、刪掉']] },
  { q: 'Heaven does not create one person above another, nor one person below another, it is said.', who: '福澤諭吉', src: '《勸學篇》（学問のすゝめ）初編開頭，1872（原文日文：天は人の上に人を造らず人の下に人を造らずと云へり）', zh: '天不在人之上造人，也不在人之下造人。——據說是這樣的。', bg: '明治時代的思想家福澤諭吉寫給年輕人的書，開頭這句講人生來平等；接著他說，人和人之間的差別來自有沒有學習。', w: [['heaven', '上天'], ['create', '創造'], ['above', '在……之上'], ['below', '在……之下']] },
  { q: 'Ser culto es el único modo de ser libre. — To be educated is the only way to be free.', who: 'José Martí', src: '〈巡迴教師〉（Maestros ambulantes），《La América》雜誌，紐約，1884 年 5 月（原文西班牙文）', zh: '有學問、有教養，是得到自由唯一的方法。', bg: '古巴詩人、獨立運動領袖馬蒂在紐約寫的教育文章，主張派老師到鄉下去教農民，因為人民有知識才能真正自由。', w: [['educated', '受過教育的'], ['the only way', '唯一的方法'], ['free', '自由的']] },
  { q: 'He aha te mea nui o te ao? He tangata, he tangata, he tangata. — What is the most important thing in the world? It is people, it is people, it is people.', who: '毛利諺語（Meri Ngāroto）', src: '紐西蘭毛利族的諺語（whakataukī），一般認為出自 Te Aupōuri 族的女酋長 Meri Ngāroto', zh: '世界上最重要的是什麼？是人，是人，是人。', bg: '這句在紐西蘭非常有名，演講、典禮上常會聽到；完整版本前面還有一段用亞麻和鈴鳥做的比喻。', w: [['important', '重要的'], ['the world', '世界'], ['people', '人們']] },
  { q: 'Integri procedamus — Let us proceed with integrity.', who: '迦納大學校訓', src: '迦納大學校徽（拉丁文校訓），1948 年創校', zh: '讓我們正直地向前走。', bg: '迦納大學是迦納最古老的公立大學，1948 年以「黃金海岸大學學院」成立，1961 年改成現在的名字。', w: [['integrity', '正直、誠信'], ['proceed', '前進、繼續進行']] },
  { q: 'Just as iron rusts unless it is used, and water putrifies or, in cold, turns to ice, so our intellect spoils unless it is kept in use.', who: 'Leonardo da Vinci', src: '達文西手稿（Jean Paul Richter 1888 年英譯《達文西筆記》第 1177 則）', zh: '就像鐵不用就會生鏽，水不流動就會發臭、天冷就結冰，我們的頭腦不常用也會變壞。', bg: '義大利文藝復興時代的達文西留下幾千頁手稿，裡面除了發明和畫畫，也有很多他寫給自己的人生道理。', w: [['rust', '生鏽'], ['putrify（現在多拼 putrefy）', '腐爛、發臭'], ['intellect', '智力、頭腦'], ['spoil', '變壞']] },
  { q: 'Un pueblo ignorante es un instrumento ciego de su propia destrucción. — An ignorant people is a blind instrument of its own destruction.', who: 'Simón Bolívar', src: '〈安戈斯圖拉演說〉，委內瑞拉安戈斯圖拉國會開幕，1819 年 2 月 15 日（原文西班牙文）', zh: '無知的人民，就是一件看不見的工具，會親手毀了自己。', bg: '南美洲的「解放者」玻利瓦爾帶領多國脫離西班牙統治，他在國會開幕時強調：國家要自由，人民一定要受教育。', w: [['ignorant', '無知的'], ['blind', '瞎的、盲目的'], ['instrument', '工具'], ['destruction', '毀滅']] },
  { q: '自強不息，厚德載物 — Strive constantly to improve yourself, and carry all things with great virtue.', who: '清華大學校訓', src: '梁啟超在清華學校的演講〈君子〉，1914 年 11 月；原句出自《周易》乾、坤兩卦的象辭', zh: '像天一樣不停地奮發向上，像大地一樣用寬厚的品德包容萬物。', bg: '北京清華大學和新竹的國立清華大學用的是同一句校訓，都來自梁啟超 1914 年的一場演講。', w: [['strive', '努力奮鬥'], ['constantly', '不停地'], ['virtue', '美德']] },
  { q: 'Omnia sponte fluant, absit violentia rebus. — Let everything flow of its own accord; let there be no force in things.', who: 'Comenius（Jan Amos Komenský）', src: '《教學論全集》（Opera didactica omnia，阿姆斯特丹，1657）扉頁的拉丁文格言', zh: '讓一切自然地流動，不要用強迫的方式。', bg: '捷克教育家康米紐斯被稱為「現代教育之父」，他反對打罵學生，主張學習要像水流一樣自然。', w: [['flow', '流動'], ['of its own accord', '自然而然地、自發地'], ['force', '強迫、暴力']] },
  { q: 'The horses, the night and the desert know me, and the sword and the spear, the paper and the pen.', who: 'al-Mutanabbi（穆太奈比）', src: '穆太奈比的阿拉伯文詩句，10 世紀（原文：الخيل والليل والبيداء تعرفني، والسيف والرمح والقرطاس والقلم）', zh: '駿馬、黑夜和沙漠都認得我，刀劍和長矛、紙和筆也都認得我。', bg: '10 世紀生在伊拉克庫法的阿拉伯大詩人，這句是阿拉伯世界幾乎人人會背的名句，說自己既是戰士也是文人。', w: [['desert', '沙漠'], ['sword', '劍'], ['spear', '長矛'], ['pen', '筆']] },
  { q: 'Se wo were fi na wosankofa a yenkyi. — It is not wrong to go back for that which you have forgotten.', who: '阿坎族諺語（Sankofa）', src: '西非迦納阿坎族（Akan）的諺語，跟 Sankofa 阿丁克拉符號有關', zh: '回頭去拿你忘記的東西，並沒有錯。', bg: 'Sankofa 在迦納的契維語是「回去拿」，符號是一隻頭朝後、往前飛的鳥，意思是從過去學習，才能走向未來。', w: [['forget', '忘記'], ['go back for', '回去拿'], ['wrong', '錯的']] },
  { q: 'Uống nước nhớ nguồn. — When you drink water, remember its source.', who: '越南諺語', src: '越南最常被引用的諺語之一，跟中文的「飲水思源」同源', zh: '喝水的時候，要記得水從哪裡來。（飲水思源）', bg: '越南人從小就聽這句話，提醒大家感謝父母、老師和祖先；跟中文的「飲水思源」、台灣俗語「食果子拜樹頭」意思一樣。', w: [['source', '源頭'], ['remember', '記得'], ['gratitude', '感恩']] },
  { q: 'For hatred does not cease by hatred at any time: hatred ceases by love—this is an old rule.', who: '佛陀（《法句經》）', src: '《法句經》第 5 偈，F. Max Müller 英譯（1881）', zh: '以恨止恨，恨永遠不會停止；只有愛才能止息仇恨，這是自古以來的道理。', bg: '《法句經》是最早的佛教經典之一，收集佛陀說過的短偈。中文古譯是「以怨止怨，終不得息；唯有忍能止怨，此是古聖常法」；Müller 把「不怨」翻成 love。', w: [['hatred', '仇恨'], ['cease', '停止'], ['rule', '法則、道理']] },
  { q: 'Que sais-je? — What do I know?', who: 'Michel de Montaigne', src: '蒙田的座右銘，見《隨筆集》第二卷第十二篇〈為雷蒙・塞朋辯護〉（1580）', zh: '我知道什麼？', bg: '法國作家蒙田把這句話當成座右銘，還刻在一枚紀念章上。他用這句提醒自己：人知道的很有限，所以要一直問、一直試，「隨筆」（essai）本來的意思就是「嘗試」。', w: [['know', '知道'], ['essay', '隨筆（原意：嘗試）'], ['doubt', '懷疑']] },
  { q: 'Tat tvam asi. — Thou art That.', who: '《奧義書》', src: '《歌者奧義書》（Chandogya Upanishad）第六章，約西元前 8～6 世紀', zh: '你就是那個（你就是宇宙的本源）。', bg: '父親烏達拉卡教兒子什維塔凱圖時一再重複的一句話，是印度哲學「梵我合一」最有名的說法：每個人的自我（ātman），跟宇宙的本源（brahman）其實是同一個。', w: [['thou art', '你是（古英文）'], ['self', '自我'], ['universe', '宇宙']] },
  { q: 'Veni, vidi, vici. — I came, I saw, I conquered.', who: 'Julius Caesar', src: '西元前 47 年澤拉戰役後寫回羅馬的捷報；普魯塔克《希臘羅馬名人傳・凱撒傳》和蘇埃托尼烏斯都有記載', zh: '我來，我見，我征服。', bg: '凱撒在小亞細亞只花了大約五天就打敗本都國王，寫信回羅馬只用了三個拉丁字，三個字都是 v 開頭、押韻又簡短，成了「迅速成功」的代名詞。', w: [['conquer', '征服'], ['victory', '勝利'], ['brief', '簡短的']] },
  { q: 'For heroes have the whole earth for their tomb.', who: 'Pericles', src: '伯里克利〈國殤演說〉，西元前 431 年，見修昔底德《伯羅奔尼撒戰爭史》第二卷（Richard Crawley 英譯）', zh: '因為英雄以整個大地作為他們的墳墓。', bg: '雅典領袖伯里克利在戰爭第一年為陣亡將士致悼詞，意思是英雄的名聲不只刻在家鄉的墓碑上，而是活在全世界的人心裡。', w: [['hero', '英雄'], ['tomb', '墳墓'], ['earth', '大地']] },
  { q: 'There is grandeur in this view of life.', who: 'Charles Darwin', src: '《物種起源》最後一段，1859 年', zh: '這樣看待生命，自有一種壯麗。', bg: '達爾文在全書最後說：從簡單的開始，演化出無數最美麗、最奇妙的生命形式，這種看法一點也不冷冰冰，反而很壯麗。', w: [['grandeur', '壯麗、宏偉'], ['view', '看法'], ['evolve', '演化']] },
  { q: 'All things excellent are as difficult as they are rare.', who: 'Baruch Spinoza', src: '史賓諾莎《倫理學》第五部最後一句，1677 年（R. H. M. Elwes 英譯）', zh: '一切美好的事物，既難得又難求。', bg: '史賓諾莎在全書最後說，真正的自由與心靈的平靜很難達到，所以很少人做得到；但正因為難，才顯得珍貴。', w: [['excellent', '卓越的、美好的'], ['rare', '稀少的'], ['difficult', '困難的']] },
  { q: 'Reason is, and ought only to be the slave of the passions.', who: 'David Hume', src: '休謨《人性論》第二卷第三部第三節，1739 年', zh: '理性是、而且只應該是情感的奴隸。', bg: '休謨認為，光靠理性不能讓人想做任何事；是情感和欲望決定我們要什麼，理性只負責找出達成的方法。這句話挑戰了「理性應該管住情感」的傳統看法。', w: [['reason', '理性'], ['passion', '強烈的情感'], ['slave', '奴隸']] },
  { q: 'The worth of a State, in the long run, is the worth of the individuals composing it.', who: 'John Stuart Mill', src: '彌爾《論自由》最後一段，1859 年', zh: '一個國家的價值，長遠來看，就是組成它的每個人的價值。', bg: '彌爾在書的結尾提醒：國家如果為了好管理而把人民變得渺小、聽話，最後什麼大事也做不成，因為國家的力量來自每個能自由思考的個人。', w: [['worth', '價值'], ['individual', '個人'], ['in the long run', '長遠來看']] },
  { q: 'Reading maketh a full man; conference a ready man; and writing an exact man.', who: 'Francis Bacon', src: '培根〈論讀書〉（Of Studies），《論說文集》1625 年版', zh: '讀書使人充實，討論使人機敏，寫作使人精確。', bg: '培根在〈論讀書〉裡說明讀、說、寫各有用處：讀書讓腦子裝滿知識，跟人討論讓你反應快，動筆寫則逼你把想法弄清楚。maketh 是古英文的 makes。', w: [['conference', '（古）討論、交談'], ['ready', '機敏的、反應快的'], ['exact', '精確的']] },
  { q: 'Life is short, and Art long.', who: 'Hippocrates', src: '希波克拉底《箴言》第一條，西元前約 400 年（Francis Adams 1849 年英譯）', zh: '人生短暫，醫術長遠。', bg: '「醫學之父」希波克拉底的 Art 指的是醫術：要學的東西太多，一輩子都學不完。後來拉丁文 Ars longa, vita brevis 流傳開來，大家也拿它來說藝術和學問。', w: [['art', '技藝；藝術'], ['short', '短的'], ['aphorism', '格言、箴言']] },
  { q: 'All human wisdom is contained in these two words: "Wait and hope."', who: 'Alexandre Dumas', src: '大仲馬《基度山恩仇記》最後一句，1844–1846 年（1846 年英譯本）', zh: '人類所有的智慧，都包含在這兩個詞裡：「等待」和「希望」。', bg: '主角唐泰斯被冤枉關了十四年，逃出來後花了好多年復仇。小說最後，他在留給年輕朋友的信裡寫下這句話，勸他們在最痛苦的時候也不要放棄。', w: [['wisdom', '智慧'], ['contain', '包含'], ['hope', '希望']] },
  { q: 'Some books are to be tasted, others to be swallowed, and some few to be chewed and digested.', who: 'Francis Bacon', src: '培根〈論讀書〉（Of Studies），《論說文集》1625 年版', zh: '有些書淺嘗即可，有些書可以吞下去，只有少數的書要細細咀嚼、好好消化。', bg: '培根把讀書比成吃東西：不是每本書都要從頭到尾仔細讀，有的翻翻就好，有的讀過就好，真正重要的少數幾本才需要反覆思考。', w: [['taste', '品嚐'], ['swallow', '吞下'], ['digest', '消化；理解吸收']] },
  { q: 'There is neither happiness nor misery in the world; there is only the comparison of one state with another, nothing more.', who: 'Alexandre Dumas', src: '大仲馬《基度山恩仇記》最後一章唐泰斯的信，1844–1846 年（1846 年英譯本）', zh: '世上沒有幸福，也沒有不幸，只有一種狀態和另一種狀態的比較，如此而已。', bg: '唐泰斯經歷過最深的絕望，才懂得什麼是最大的快樂。他在信裡說，一個人要先體會過痛苦，才知道活著有多好。', w: [['misery', '痛苦、不幸'], ['comparison', '比較'], ['state', '狀態']] },
  { q: 'The journey of a thousand li commenced with a single step.', who: '老子', src: '《道德經》第六十四章「千里之行，始於足下」（James Legge 1891 年英譯）', zh: '千里之行，始於足下。', bg: '老子說，再大的事都是從很小的地方開始：合抱的大樹從小芽長起，九層高臺從一堆土蓋起。所以要在事情還小、還容易的時候就著手。li（里）是中國的長度單位。', w: [['journey', '旅程'], ['commence', '開始（正式用字）'], ['single', '單一的']] },
  { q: 'Once upon a time, I, Chuang Tzŭ, dreamt I was a butterfly.', who: '莊子', src: '《莊子・齊物論》「昔者莊周夢為胡蝶」（Herbert A. Giles 1889 年英譯）', zh: '從前，我莊周夢見自己變成一隻蝴蝶。', bg: '莊子醒來後分不清：是莊周夢見自己變成蝴蝶，還是蝴蝶夢見自己變成莊周？他用這個故事說明，我們以為很清楚的界線（人和物、夢和醒）其實沒有那麼絕對。', w: [['dream', '做夢（過去式 dreamt／dreamed）'], ['butterfly', '蝴蝶'], ['once upon a time', '從前']] },
  { q: 'Rectitude is the power of deciding upon a certain course of conduct in accordance with reason, without wavering.', who: '新渡戶稻造（引一位武士的話）', src: '新渡戶稻造《武士道》第三章〈義〉，1900 年（英文原著）', zh: '義，就是依照道理決定該怎麼做，而且毫不動搖的能力。', bg: '新渡戶稻造用英文寫《武士道》，向西方人介紹日本武士的道德。他在〈義〉這一章引用一位有名武士的定義，說「義」是武士道最重要的品德。', w: [['rectitude', '正直、正義'], ['conduct', '行為'], ['waver', '動搖、猶豫']] },
  { q: 'Be not proud because thou art learned; but discourse with the ignorant man, as with the sage.', who: '普塔霍特普（Ptah-hotep）', src: '《普塔霍特普箴言》，古埃及約西元前 2400 年（Battiscombe Gunn 1906 年英譯）', zh: '不要因為自己有學問就驕傲；跟無知的人談話，要像跟智者談話一樣。', bg: '這是現存最古老的智慧書之一，據說是古埃及一位宰相老了以後，寫給接班兒子的做人道理。第一條就是要謙虛，因為學問永遠學不完。thou art 是古英文的 you are。', w: [['proud', '驕傲的'], ['learned', '有學問的（讀作 LER-nid）'], ['sage', '智者']] },
  { q: 'Fair speech is more rare than the emerald that is found by slave-maidens on the pebbles.', who: '普塔霍特普（Ptah-hotep）', src: '《普塔霍特普箴言》，古埃及約西元前 2400 年（Battiscombe Gunn 1906 年英譯）', zh: '好的言語比綠寶石還難得，而綠寶石卻是女僕在小石子堆裡就能撿到的。', bg: '普塔霍特普說，好話很珍貴，但不只屬於有學問的人：就像寶石可能被最普通的人在路邊撿到，智慧的話也可能出自任何人口中。', w: [['fair', '（古）美好的'], ['emerald', '綠寶石'], ['pebble', '小石子']] },
  { q: 'Whoso shall offer Me in faith and love a leaf, a flower, a fruit, water poured forth, that offering I accept.', who: '《薄伽梵歌》', src: '《薄伽梵歌》第九章（Edwin Arnold 1885 年英譯 The Song Celestial）', zh: '凡是帶著信心和愛，獻給我一片葉、一朵花、一顆果子或一點水的人，我都接受那份供品。', bg: '在《薄伽梵歌》裡，黑天（Krishna）對王子阿周那說：獻給神的東西貴不貴重不重要，重要的是心意。這句話常被用來說明印度教「虔誠之道」的精神。', w: [['offer', '獻上'], ['faith', '信心、信仰'], ['offering', '供品']] },
  { q: 'There is no better, there is no more open door by which you can enter into the study of natural philosophy, than by considering the physical phenomena of a candle.', who: 'Michael Faraday', src: '法拉第《蠟燭的化學史》第一講，1860–1861 年聖誕講座', zh: '要走進自然科學的研究，沒有比觀察一根蠟燭的物理現象更好、更敞開的門了。', bg: '法拉第在倫敦皇家研究院為青少年做聖誕講座，只用一根蠟燭，就講出燃燒、空氣、水和化學反應的道理。natural philosophy 是當時對「自然科學」的叫法。', w: [['phenomena', '現象（phenomenon 的複數）'], ['natural philosophy', '（舊）自然科學'], ['consider', '仔細思考、觀察']] },
  { q: 'And the life of man, solitary, poor, nasty, brutish, and short.', who: 'Thomas Hobbes', src: '霍布斯《利維坦》第十三章，1651 年', zh: '而人的一生，孤獨、貧窮、骯髒、野蠻，而且短暫。', bg: '霍布斯想像：如果沒有政府和法律，每個人都要靠自己防備別人，社會就會變成「所有人對抗所有人」的戰爭，人生就會是這個樣子。所以他主張人們需要一個強大的國家來維持秩序。原書拼成 poore，這裡用現代拼法。', w: [['solitary', '孤獨的'], ['nasty', '惡劣的、骯髒的'], ['brutish', '野蠻的']] },
  { q: 'Man is naturally a political animal.', who: 'Aristotle', src: '亞里斯多德《政治學》第一卷第二章（William Ellis 1776 年英譯）', zh: '人天生是政治的動物。', bg: '亞里斯多德說的 political 來自希臘文 polis（城邦）。他的意思是：人天生就要和別人一起生活在城邦、社會裡，才能過好的生活；離開社會還能活得好的，不是野獸就是神。', w: [['naturally', '天生地'], ['political', '政治的；（這裡）群居於城邦的'], ['animal', '動物']] },
  { q: 'Do I contradict myself? Very well then I contradict myself, (I am large, I contain multitudes.)', who: 'Walt Whitman', src: '惠特曼〈自我之歌〉第 51 節，《草葉集》', zh: '我自相矛盾嗎？那好吧，我就是自相矛盾。（我很遼闊，我包容萬千。）', bg: '惠特曼認為一個人本來就不是單純、一致的：心裡同時有很多想法、很多面向，這不是缺點，而是人的豐富。這句常被拿來說「人可以有矛盾，可以改變」。', w: [['contradict', '矛盾、反駁'], ['contain', '包含'], ['multitude', '眾多、大量']] },
  { q: 'Call me Ishmael.', who: 'Herman Melville', src: '梅爾維爾《白鯨記》第一章第一句，1851 年', zh: '叫我以實瑪利吧。', bg: '這是英文小說最有名的開頭之一。敘述者不說自己的真名，只說「叫我以實瑪利」，以實瑪利是聖經裡被趕到曠野流浪的人，暗示他是一個四處漂泊的人。', w: [['call', '叫、稱呼'], ['narrator', '敘述者'], ['opening line', '開頭第一句']] },
  { q: 'Let there be no compulsion in Religion.', who: '《古蘭經》', src: '《古蘭經》第二章第 256 節（J. M. Rodwell 1861 年英譯）', zh: '對於宗教，絕無強迫。', bg: '這是《古蘭經》裡常被引用的一節，一般解讀是：信仰應該出於自願，不能用武力逼人改信。歷代學者對它的適用範圍有不同的看法。', w: [['compulsion', '強迫'], ['religion', '宗教'], ['let there be', '要有、讓……存在']] },
  { q: 'The mind is its own place, and in itself can make a Heaven of Hell, a Hell of Heaven.', who: 'John Milton', src: '彌爾頓《失樂園》第一卷，1667', zh: '心靈自有它的天地，它本身能把地獄變成天堂，也能把天堂變成地獄。', bg: '這是撒旦被打入地獄後說的話：他不肯認輸，說環境不重要，心怎麼想才重要。後來這句常被單獨引用，意思是快樂或痛苦很大部分取決於自己怎麼看。', w: [['mind', '心靈、頭腦'], ['place', '地方、天地'], ['heaven', '天堂']] },
  { q: 'Man is born free; and everywhere he is in chains.', who: 'Jean-Jacques Rousseau', src: '盧梭《社會契約論》第一卷第一章，1762（G. D. H. Cole 英譯）', zh: '人生而自由，卻無處不在枷鎖之中。', bg: '這是《社會契約論》開頭第一句。盧梭想問的是：既然人天生自由，什麼樣的社會規則才算正當？他的答案是人民共同同意的規則。這本書影響了後來的法國大革命。', w: [['born', '出生'], ['everywhere', '到處'], ['chains', '鎖鏈、枷鎖']] },
  { q: 'It is not from the benevolence of the butcher, the brewer, or the baker, that we expect our dinner, but from their regard to their own interest.', who: 'Adam Smith', src: '亞當・斯密《國富論》第一卷第二章，1776', zh: '我們能吃到晚餐，不是因為肉販、釀酒師或麵包師傅心地好，而是因為他們在乎自己的利益。', bg: '亞當・斯密用這個例子說明市場怎麼運作：每個人為了自己賺錢去做別人需要的東西，結果大家都得到好處。這是經濟學最常被引用的句子之一。', w: [['benevolence', '仁慈、善心'], ['butcher', '肉販'], ['interest', '利益']] },
  { q: 'We must cultivate our garden.', who: 'Voltaire', src: '伏爾泰《憨第德》最後一句，1759', zh: '我們得好好耕種自己的園子。', bg: '主角憨第德一路被教導「這是所有可能世界中最好的一個」，卻遇到戰爭、地震和各種災難。最後他不再空談大道理，只說要好好照顧自己的園子，意思是腳踏實地做好眼前的事。', w: [['cultivate', '耕種、培養'], ['garden', '花園、菜園'], ['must', '必須']] },
  { q: 'We have it in our power to begin the world over again.', who: 'Thomas Paine', src: '潘恩《常識》附錄，1776', zh: '我們有能力讓世界重新開始。', bg: '潘恩主張北美殖民地不必再聽英國國王的，可以自己建立新的國家和制度。這句話鼓勵讀者：歷史不是只能照舊，一般人也能動手改變。', w: [['power', '力量、能力'], ['begin over again', '從頭再來'], ['have it in one\'s power', '有能力做到']] },
  { q: 'These are the times that try men\'s souls.', who: 'Thomas Paine', src: '潘恩〈美國危機〉第一篇，1776 年 12 月', zh: '這是考驗人心的時刻。', bg: '1776 年冬天，美國獨立軍連吃敗仗、士氣低落。潘恩寫了這篇文章，華盛頓下令讀給士兵聽，鼓勵大家撐過最難的時候。現在英文常用這句形容艱難的時期。', w: [['try', '考驗（這裡不是「嘗試」）'], ['soul', '靈魂、內心'], ['times', '時期、時代']] },
  { q: 'The world is full of obvious things which nobody by any chance ever observes.', who: 'Arthur Conan Doyle', src: '柯南・道爾《巴斯克維爾的獵犬》第三章，1902', zh: '這世界充滿明顯的事，卻偏偏沒有人注意到。', bg: '福爾摩斯在書裡說這句話，提醒華生：破案靠的常常不是神祕的線索，而是大家都看得到、卻沒仔細看的小地方。', w: [['obvious', '明顯的'], ['by any chance', '碰巧、偶然'], ['observe', '觀察、注意到']] },
  { q: 'I keep six honest serving-men (They taught me all I knew).', who: 'Rudyard Kipling', src: '吉卜林《原來如此的故事》〈大象的孩子〉結尾的詩，1902', zh: '我有六個誠實的僕人（我知道的一切都是他們教的）。', bg: '詩的下一句說出這六個僕人的名字：What、Why、When、How、Where、Who。意思是會問問題的人才學得到東西，後來新聞寫作常用它提醒記者要問清楚「5W1H」。', w: [['serving-man', '（舊說法）男僕'], ['honest', '誠實的'], ['taught', 'teach 的過去式']] },
  { q: 'Truth is my light.', who: '首爾大學校訓', src: '拉丁文 Veritas lux mea，印在校徽上', zh: '真理是我的光。', bg: '韓國首爾大學 1946 年成立，校徽上用拉丁文寫著這句話，意思是追求真理就像有光指引方向。lux（光）是 lucid、illuminate 的字根，veritas（真理）是 verify 的字根。', w: [['truth', '真理、事實'], ['light', '光；指引']] },
  { q: 'Open covenants of peace, openly arrived at.', who: 'Woodrow Wilson', src: '威爾遜〈十四點和平原則〉第一點，1918 年 1 月 8 日', zh: '公開締結的和平條約，以公開的方式達成。', bg: '第一次世界大戰還沒結束時，美國總統威爾遜在國會演說提出戰後和平的十四個原則，第一點就是反對國家之間私下簽祕密條約。', w: [['covenant', '盟約、條約'], ['openly', '公開地'], ['arrive at', '達成（協議、結論）']] },
  { q: 'Whereof one cannot speak, thereof one must be silent.', who: 'Ludwig Wittgenstein', src: '維根斯坦《邏輯哲學論》第 7 條（C. K. Ogden 英譯，1922）', zh: '凡不可說的，就應該保持沉默。', bg: '奧地利哲學家維根斯坦認為，語言只能清楚描述世界上的事實；倫理、人生意義這些超出語言界限的東西，硬要說只會變成胡話。這是全書最後一句，也是唯一只有一句話的一條。', w: [['whereof', '（古英文）關於那個……'], ['thereof', '（古英文）對於那個'], ['silent', '沉默的']] },
  { q: 'Two things fill the mind with ever new and increasing admiration and awe: the starry heavens above and the moral law within.', who: 'Immanuel Kant', src: '康德《實踐理性批判》結論（1788；T. K. Abbott 英譯）', zh: '有兩樣東西，越常、越深入地思考，就越讓人心中充滿常新而且不斷增加的讚嘆和敬畏：頭上的星空，和心中的道德法則。', bg: '德國哲學家康德把無限的宇宙和人內在的良知並列：星空讓人覺得自己渺小，道德法則卻讓人看見自己的尊嚴。這句話後來刻在他的墓碑上。原文中間還有一句「越常、越深入地思考」，這裡為了好記省略了。', w: [['admiration', '讚嘆'], ['awe', '敬畏'], ['starry', '布滿星星的']] },
  { q: 'Wisdom and virtue.', who: '香港大學校訓', src: '拉丁文 Sapientia et Virtus，中文校訓「明德格物」', zh: '智慧與德行。', bg: '香港大學 1911 年創校，拉丁文校訓的意思是學問和品德要同時追求。中文校訓「明德格物」取自《大學》的「明明德」和「格物致知」。', w: [['wisdom', '智慧'], ['virtue', '美德、德行']] },
  { q: 'To travel hopefully is a better thing than to arrive.', who: 'Robert Louis Stevenson', src: '史蒂文生〈黃金國〉（El Dorado），收在《給少男少女》（Virginibus Puerisque），1881', zh: '懷著希望前進，比抵達終點更美好。', bg: '蘇格蘭作家史蒂文生認為，人生的樂趣在於一直有想追求的東西；真的到達了，反而會失落。這句話後面接著 and the true success is to labour（真正的成功在於努力的過程）。', w: [['hopefully', '懷著希望地'], ['arrive', '抵達']] },
  { q: 'An adventure is only an inconvenience rightly considered.', who: 'G. K. Chesterton', src: '切斯特頓〈追帽子〉（On Running After One\'s Hat），收在《萬事皆可思》（All Things Considered），1908', zh: '冒險，只不過是換個角度看的不便。', bg: '英國作家切斯特頓寫倫敦淹水、追被風吹走的帽子這些麻煩事，主張只要換個心態，生活裡的不方便都能變成冒險。下一句是 An inconvenience is only an adventure wrongly considered.（不便只是看錯角度的冒險）。', w: [['adventure', '冒險'], ['inconvenience', '不便、麻煩'], ['rightly', '正確地']] },
  { q: 'One of the pleasantest things in the world is going a journey; but I like to go by myself.', who: 'William Hazlitt', src: '哈茲里特〈論旅行〉（On Going a Journey），收在《席間閒談》（Table Talk），1821', zh: '世上最愉快的事之一就是去旅行，但我喜歡一個人去。', bg: '英國散文家哈茲里特認為，一個人走在鄉間可以自由思考、不用顧慮別人，是真正放鬆的方式。這是那篇文章的第一句。', w: [['pleasant', '令人愉快的'], ['journey', '旅程'], ['by myself', '獨自']] },
  { q: 'Under a government which imprisons any unjustly, the true place for a just man is also a prison.', who: 'Henry David Thoreau', src: '梭羅〈公民不服從〉（Civil Disobedience），1849', zh: '在一個不公正地監禁任何人的政府之下，正直的人真正該待的地方也是監獄。', bg: '梭羅因為拒繳支持奴隸制和美墨戰爭的稅而被關了一晚。他認為，面對不義的法律，有良心的人寧可坐牢也不要配合。', w: [['imprison', '監禁'], ['unjustly', '不公正地'], ['just', '正直的']] },
  { q: 'Trust thyself: every heart vibrates to that iron string.', who: 'Ralph Waldo Emerson', src: '愛默生〈自立〉（Self-Reliance），收在《散文集第一輯》，1841', zh: '相信你自己：每一顆心都會隨著那根鐵弦震動。', bg: '愛默生主張每個人都該聽從自己內心的判斷，不要盲目跟從社會和傳統。thyself 是古英文的 yourself。', w: [['thyself', '你自己（古英文）'], ['vibrate', '震動'], ['string', '弦']] },
  { q: 'Water, water, every where, / Nor any drop to drink.', who: 'Samuel Taylor Coleridge', src: '柯勒律治〈古舟子詠〉（The Rime of the Ancient Mariner），1817 年版', zh: '水啊，水啊，到處都是水，卻沒有一滴能喝。', bg: '老水手的船在無風的海上停住，四周全是海水，大家卻快渴死了。現在常用來形容「東西很多，卻沒有一樣是你需要的」。', w: [['every where', '到處（現在寫成 everywhere）'], ['drop', '一滴'], ['nor', '也不']] },
  { q: 'When you know a thing, to hold that you know it; and when you do not know a thing, to allow that you do not know it;—this is knowledge.', who: 'Confucius', src: '《論語・為政》第十七章（James Legge 英譯，1861）', zh: '知之為知之，不知為不知，是知也。', bg: '孔子對學生子路說的話。子路個性急、愛逞強，孔子提醒他：老實承認自己不懂，才是真正的智慧。英文用 to hold（認為）和 to allow（承認）兩個動詞對比。', w: [['hold', '認為；主張'], ['allow', '承認'], ['knowledge', '知識；真正的知道']] },
  { q: 'What you do not want done to yourself, do not do to others.', who: 'Confucius', src: '《論語・衛靈公》第二十四章（James Legge 英譯，1861）', zh: '己所不欲，勿施於人。', bg: '子貢問孔子：有沒有一個字可以一輩子照著做？孔子說是「恕」，接著說了這句。很多文化都有類似的「金律」。', w: [['want', '想要'], ['done to', '被（別人）對待'], ['others', '別人']] },
  { q: 'To be great is to be misunderstood.', who: 'Ralph Waldo Emerson', src: '愛默生〈自立〉（Self-Reliance），收在《散文集》第一輯，1841', zh: '偉大，就是被誤解。', bg: '愛默生鼓勵人相信自己的想法，不必怕前後不一致、不怕別人不懂。他在這句前面列舉了畢達哥拉斯、蘇格拉底、伽利略、牛頓：這些人當時都被誤解過。', w: [['great', '偉大的'], ['misunderstood', '被誤解的']] },
  { q: 'If you shed tears when you miss the sun, you also miss the stars.', who: 'Rabindranath Tagore', src: '《漂鳥集》第 6 首，1916（作者自己英譯）', zh: '如果你因為錯過太陽而流淚，你也會錯過群星。', bg: '泰戈爾用很短的句子說：一直為失去的東西難過，就會看不見眼前還有的美好。', w: [['shed tears', '流淚'], ['miss', '錯過；想念']] },
  { q: 'Men are disturbed not by things, but by the views which they take of things.', who: 'Epictetus', src: '《手冊》第 5 節，約西元 125 年（T. W. Higginson 1865 年英譯）', zh: '讓人不安的不是事情本身，而是人對事情的看法。', bg: '當過奴隸的斯多噶哲學家愛比克泰德教學生：發生什麼事我們管不了，但怎麼看待它是自己可以決定的。', w: [['disturb', '使不安'], ['view', '看法']] },
  { q: 'Heaven does not create one person above another, nor one person below another.', who: 'Fukuzawa Yukichi（福澤諭吉）', src: '《勸學》（学問のすゝめ）初編，1872；日文原文「天は人の上に人を造らず人の下に人を造らずと言えり」，英文為本 App 自譯', zh: '天不在人之上造人，也不在人之下造人。', bg: '明治時代的教育家福澤諭吉用這句話開頭，接著說：人生來平等，後來的差別來自有沒有學問，所以要努力學習。', w: [['create', '創造'], ['above / below', '在……之上／之下']] },
  { q: 'He who knows other men is discerning; he who knows himself is intelligent.', who: 'Laozi（老子）', src: '《道德經》第 33 章（James Legge 1891 年英譯）；原文「知人者智，自知者明」', zh: '了解別人是聰明，了解自己才是真正的明白。', bg: '老子認為看懂別人不難，難的是誠實面對自己；同一章還說「勝人者有力，自勝者強」。', w: [['discerning', '有洞察力的'], ['intelligent', '明智的']] },
  { q: 'I do not wish them to have power over men; but over themselves.', who: 'Mary Wollstonecraft', src: '《女權辯護》第 4 章，1792', zh: '我不希望她們擁有支配男人的權力，而是能夠支配自己。', bg: '沃斯通克拉夫特主張女性受教育，不是為了跟男人爭權，而是讓女性能用理性做自己的主人。', w: [['wish', '希望'], ['power over', '支配……的權力']] },
  { q: 'It is better to be a human being dissatisfied than a pig satisfied; better to be Socrates dissatisfied than a fool satisfied.', who: 'John Stuart Mill', src: '《效益主義》第 2 章，1863', zh: '做一個不滿足的人，勝過做一隻滿足的豬；做不滿足的蘇格拉底，勝過做滿足的傻瓜。', bg: '彌爾回應「效益主義只追求快樂，跟豬沒兩樣」的批評，說明快樂有高低之分，思考和求知的快樂比較高。', w: [['dissatisfied', '不滿足的'], ['satisfied', '滿足的']] },
  { q: "The great man is he who does not lose his child's-heart.", who: 'Mencius（孟子）', src: '《孟子・離婁下》（James Legge 英譯）；原文「大人者，不失赤子之心」', zh: '偉大的人，是沒有失去赤子之心的人。', bg: '孟子認為人天生有善心，長大後被利益和世故蓋住了；真正了不起的人能一直保有小孩那樣真誠、單純的心。', w: [['great man', '有德行的偉人（大人）'], ["child's-heart", '赤子之心']] },
  { q: 'The world that we have to deal with politically is out of reach, out of sight, out of mind. It has to be explored, reported, and imagined.', who: 'Walter Lippmann', src: '《輿論》（Public Opinion）第一章，1922', zh: '我們在政治上必須面對的世界，伸手搆不著、眼睛看不見、腦子想不到。它必須靠探索、報導和想像才能了解。', bg: '美國記者李普曼發現，人對遠方發生的事只能靠新聞和別人的描述，在腦中拼出一幅圖像，再根據這幅圖像行動。這句話提醒我們：讀新聞時要知道自己看到的只是「報導出來的世界」。', w: [['out of reach', '搆不著'], ['out of mind', '想不到、被遺忘'], ['explore', '探索']] },
  { q: 'Indifference is its natural environment, for laughter has no greater foe than emotion.', who: 'Henri Bergson', src: '《笑》（Laughter）第一章，1900；Brereton、Rothwell 1911 年英譯', zh: '冷眼旁觀是笑的天然環境，因為笑最大的敵人就是情感。', bg: '法國哲學家柏格森注意到：如果我們同情一個跌倒的人，就笑不出來；要先把感情放一邊，事情才會顯得好笑。its 指的是「滑稽、可笑的事」。', w: [['indifference', '漠不關心、冷眼旁觀'], ['foe', '敵人'], ['emotion', '情感']] },
  { q: 'Such friendship enhances prosperity, and relieves adversity of its burden by halving and sharing it.', who: 'Cicero', src: '《論友誼》（De Amicitia）第 6 章，西元前 44 年（E. S. Shuckburgh 英譯）', zh: '這樣的友誼讓順境更加美好，也把逆境的重擔分成兩半、一起承擔，讓它變輕。', bg: '古羅馬政治家西塞羅晚年借一位老人之口談友誼：真正的朋友在你得意時跟你一起高興，在你倒楣時幫你分擔。', w: [['enhance', '增進、使更好'], ['prosperity', '順境、興旺'], ['adversity', '逆境、困境'], ['halve', '減半']] },
  { q: 'It takes life to love Life.', who: 'Edgar Lee Masters', src: '《匙河集》（Spoon River Anthology）〈Lucinda Matlock〉，1915', zh: '要真正活過，才懂得熱愛生命。', bg: '詩裡的老婦人活到九十六歲，生了十二個孩子、埋葬了八個，一輩子辛勤工作；她從墳墓裡對抱怨連連的晚輩說：生命很強大，是你們太軟弱了。', w: [['it takes', '需要……（才能）'], ['life', '生活的經歷；生命']] },
  { q: "If I should die, think only this of me: That there's some corner of a foreign field That is for ever England.", who: 'Rupert Brooke', src: '十四行詩〈士兵〉（The Soldier），1914', zh: '如果我死了，只要這樣想我：在異國的田野某個角落，有一塊地方永遠屬於英格蘭。', bg: '英國詩人布魯克在第一次世界大戰剛開始時寫下這首詩，想像自己戰死埋在外國，那片土地也因此有了故鄉的一部分；他自己 1915 年在前往戰場途中病逝，葬在希臘的小島上。', w: [['should', '萬一（假設語氣）'], ['corner', '角落'], ['foreign', '外國的'], ['for ever', '永遠']] },
  { q: 'All that we see or seem Is but a dream within a dream.', who: 'Edgar Allan Poe', src: '詩〈夢中之夢〉（A Dream Within a Dream），1849', zh: '我們所見、所顯現的一切，不過是夢中的一場夢。', bg: '愛倫坡晚年寫的短詩：詩人站在海浪拍打的岸邊，手裡握著一把金色的沙，怎麼握都留不住，沙從指縫流回大海；他問，難道一切都只是夢中之夢嗎？', w: [['seem', '看起來、顯得'], ['but', '只不過（＝only）'], ['within', '在……之中']] },
  { q: 'The hero of my tale, whom I love with all the strength of my soul, … is—the truth.', who: 'Leo Tolstoy', src: '《塞瓦斯托波爾故事》〈五月的塞瓦斯托波爾〉，1855；Isabel F. Hapgood 英譯', zh: '我這個故事的主角——我用盡靈魂全部力量去愛的那一位——是真實。', bg: '年輕的托爾斯泰親身在克里米亞戰爭的塞瓦斯托波爾圍城當砲兵軍官，他寫戰爭不美化、不寫英雄，只寫士兵的恐懼、虛榮和死亡；這篇最後他說，故事裡沒有壞人也沒有英雄，唯一的主角是「真實」。', w: [['tale', '故事'], ['strength', '力量'], ['soul', '靈魂、內心']] },
  { q: 'The chess-board is the world, the pieces are the phenomena of the universe, the rules of the game are what we call the laws of Nature.', who: 'Thomas Henry Huxley', src: '演講〈博雅教育，以及在哪裡找到它〉（A Liberal Education），1868，收在《世俗講道集》', zh: '棋盤就是世界，棋子是宇宙中的種種現象，遊戲規則就是我們所說的自然定律。', bg: '「達爾文的鬥牛犬」赫胥黎對倫敦的工人學院演講：人生就像一盤跟看不見的對手下的棋，對手從不犯規，但也從不手下留情；所謂教育，就是學會這盤棋的規則。', w: [['phenomena', '現象（phenomenon 的複數）'], ['universe', '宇宙'], ['laws of Nature', '自然定律']] },
  { q: 'When a man is tired of London, he is tired of life; for there is in London all that life can afford.', who: 'Samuel Johnson', src: '包斯威爾《約翰生傳》（The Life of Samuel Johnson），記 1777 年 9 月 20 日的談話，1791 出版', zh: '一個人厭倦了倫敦，就是厭倦了人生；因為人生所能給的一切，倫敦都有。', bg: '編《英語詞典》的約翰生一輩子愛倫敦。朋友包斯威爾問他，住久了會不會膩，他這樣回答；這句話後來成了倫敦人最愛引用的一句。', w: [['tired of', '厭倦'], ['afford', '提供、給得起']] },
  { q: 'What do we live for, if it is not to make life less difficult to each other?', who: 'George Eliot', src: '小說《米德鎮的春天》（Middlemarch）第 72 章，1871–1872', zh: '如果不是為了讓彼此的日子好過一點，我們活著是為了什麼？', bg: '小說裡的多蘿西婭聽說醫生利德蓋特被人誣陷，決定站出來幫他。朋友勸她別管閒事，她就說了這句話。作者 George Eliot 是女作家 Mary Ann Evans 的筆名。', w: [['live for', '為了……而活'], ['difficult', '困難的']] },
  { q: 'The History of the world is but the Biography of great men.', who: 'Thomas Carlyle', src: '演講集《論英雄、英雄崇拜與歷史上的英雄事蹟》（On Heroes, Hero-Worship, and the Heroic in History）第一講，1840 年 5 月 5 日', zh: '世界的歷史，不過是偉人的傳記。', bg: '蘇格蘭作家卡萊爾在倫敦連講六場「英雄」，從北歐神奧丁講到拿破崙。這句「偉人史觀」很有名，也被很多人反對，例如後來的史賓賽就說偉人也是社會造出來的。', w: [['but', '只不過（＝only）'], ['biography', '傳記']] },
];
const todayIdx = (skip = 0) => {
  const d = new Date();
  const n = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5);
  return (((n + skip) % QUOTES.length) + QUOTES.length) % QUOTES.length;
};
let skip = 0, sheetIdx = -1, sheetZh = true, listOpen = false;
// 收藏的名言：用英文原句當代號（加新名言、順序改變也不會亂掉）；存在手機和 kv-qfav（會一起備份）
let fav = new Set();
try { fav = new Set(JSON.parse(localStorage.getItem('ep-qfav') || '[]')); } catch {}
let favSynced = false;
function favSync(redraw) {
  if (favSynced || !window.api?.kvGet) return;
  favSynced = true;
  Promise.resolve(window.api.kvGet('qfav')).then((v) => {
    if (!Array.isArray(v)) return;
    const n = fav.size;
    v.forEach((q) => fav.add(q));
    if (fav.size !== n) favSave(), redraw?.();
  }).catch(() => {});
}
function favSave() {
  const a = [...fav];
  try { localStorage.setItem('ep-qfav', JSON.stringify(a)); } catch {}
  try { window.api?.kvSet?.('qfav', a); } catch {}
}
const isFav = (i) => fav.has(QUOTES[i]?.q);
function favToggle(i) {
  const q = QUOTES[i]?.q;
  if (!q) return;
  fav.has(q) ? fav.delete(q) : fav.add(q);
  favSave();
}
const favBtn = (i) => `<button class="btn subtle sm qt-fav${isFav(i) ? ' on' : ''}" data-qfav="${i}" aria-pressed="${isFav(i)}">${isFav(i) ? '★ 已收藏' : '☆ 收藏'}</button>`;
const favList = () => QUOTES.map((x, i) => [x, i]).filter(([x]) => fav.has(x.q));
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// 名言的國家或地區（由來頁「同一個國家的其他名言」用）
const COUNTRY = {
  'Benjamin Franklin': '美國', 'Abraham Lincoln': '美國', 'Mark Twain': '美國', 'Thomas Jefferson 等': '美國', 'Thomas Edison': '美國',
  'Ralph Waldo Emerson': '美國', 'John F. Kennedy': '美國', 'Horace Mann': '美國', 'Henry David Thoreau': '美國', 'George Washington': '美國',
  'Frederick Douglass': '美國', 'Franklin D. Roosevelt': '美國', 'Charles W. Eliot': '美國', 'Booker T. Washington': '美國', '美國制憲會議': '美國',
  '麻省理工學院（MIT）校訓': '美國', '菲利普斯中學（Phillips Academy Andover）校訓': '美國', '耶魯大學校訓': '美國',
  '美國菲利普斯中學（Phillips Academy、Phillips Exeter Academy）校訓': '美國', '哈佛大學校訓': '美國',
  'William Shakespeare': '英國', 'John Donne': '英國', 'Jane Austen': '英國', 'Isaac Newton': '英國', 'Emmeline Pankhurst 與婦女社會政治聯盟': '英國',
  'Elizabeth I': '英國', 'Charles Dickens': '英國', 'Oscar Wilde': '愛爾蘭',
  'Marcus Aurelius': '古羅馬', 'Confucius': '中國', 'Julius Caesar': '古羅馬', 'Pericles': '古希臘', 'Charles Darwin': '英國', 'Walt Whitman': '美國', 'John Milton': '英國', 'Jean-Jacques Rousseau': '法國（日內瓦出生）', 'Adam Smith': '英國（蘇格蘭）', 'Voltaire': '法國', 'Herman Melville': '美國', '《古蘭經》': '阿拉伯', 'Michael Faraday': '英國', 'Thomas Hobbes': '英國', 'Aristotle': '古希臘', '普塔霍特普（Ptah-hotep）': '古埃及', '《薄伽梵歌》': '印度', '老子': '中國', '莊子': '中國', '新渡戶稻造（引一位武士的話）': '日本', 'Francis Bacon': '英國', 'Hippocrates': '古希臘', 'Alexandre Dumas': '法國', 'Baruch Spinoza': '荷蘭', 'David Hume': '英國（蘇格蘭）', 'John Stuart Mill': '英國', 'Seneca': '古羅馬', 'Socrates': '古希臘', 'René Descartes': '法國',
  'Leo Tolstoy': '俄國', 'Fyodor Dostoevsky': '俄國', 'Anton Chekhov': '俄國',
  '雪梨大學校訓': '澳洲', '墨爾本大學校訓': '澳洲', 'Henry Parkes': '澳洲',
  'Laozi（老子）': '中國', 'Mary Wollstonecraft': '英國', 'John Stuart Mill': '英國',
  'Mencius（孟子）': '中國', 'Walter Lippmann': '美國', 'Henri Bergson': '法國',
  'Epictetus': '古羅馬', 'Cicero': '古羅馬', 'Edgar Lee Masters': '美國', 'Rupert Brooke': '英國', 'Edgar Allan Poe': '美國', 'Thomas Henry Huxley': '英國', 'Samuel Johnson': '英國', 'George Eliot': '英國', 'Thomas Carlyle': '英國（蘇格蘭）', 'Fukuzawa Yukichi（福澤諭吉）': '日本',
  '孔子': '中國', '孫子': '中國', '岡倉天心': '日本', '韓國首爾大學校訓': '韓國',
  'Swami Vivekananda': '印度', '佛陀（《法句經》）': '印度', '《奧義書》': '印度', 'Michel de Montaigne': '法國', 'Rabindranath Tagore': '印度', 'Kahlil Gibran': '黎巴嫩',
  '南非開普敦大學校訓': '南非', 'Benito Juárez': '墨西哥',
  'Comenius（Jan Amos Komenský）': '捷克', 'al-Mutanabbi（穆太奈比）': '伊拉克', '阿坎族諺語（Sankofa）': '迦納', '越南諺語': '越南',
  'Leonardo da Vinci': '義大利', 'Simón Bolívar': '委內瑞拉', '清華大學校訓': '中國、台灣',
  'Omar Khayyám': '伊朗（波斯）', '福澤諭吉': '日本', 'José Martí': '古巴', '毛利諺語（Meri Ngāroto）': '紐西蘭', '迦納大學校訓': '迦納',
};
export const countryOf = (x) => x.c || COUNTRY[x.who] || '';

export function quoteHtml() {
  favSync(() => { const h = document.getElementById('home-quote'); if (h) h.innerHTML = quoteHtml(); });
  const i = todayIdx(skip), x = QUOTES[i];
  return `<section class="quote-card"><div class="today-head"><b>今日名言</b><span>${esc(x.who)}</span></div>
    <blockquote class="qt-en" data-qopen="${i}">${esc(x.q)}</blockquote>
    <p class="qt-zh">${esc(x.zh)}</p>
    <p class="qt-src">— ${esc(x.who)}，${esc(x.src)}</p>
    <div class="qt-act"><button class="btn primary sm" data-qopen="${i}">看由來（中英對照）</button><button class="btn subtle sm" data-qsay>🔊 聽這句</button><button class="btn subtle sm" data-qnext>換一句</button>${favBtn(i)}${fav.size ? `<button class="btn subtle sm" data-qfavlist>我的收藏（${fav.size}）</button>` : ''}</div></section>`;
}

const qsItem = (y, i) => `<button class="qs-item" data-qopen="${i}"><span>${esc(y.q.length > 70 ? y.q.slice(0, 68) + '…' : y.q)}</span><small>${esc(y.who)}｜${esc(y.zh.length > 30 ? y.zh.slice(0, 29) + '…' : y.zh)}</small></button>`;

// 點進去的頁面：原文、翻譯、出處、由來（英文一句、中文一句）、重點字、讀全文
function sheetHtml() {
  if (listOpen === 'fav') {
    const f = favList();
    return `<div class="qs-top"><button class="btn subtle sm" data-qclose>✕ 關閉</button><b>我的收藏（${f.length}）</b><button class="btn subtle sm" data-qlist>所有名言</button></div>
      ${f.length ? `<div class="qs-list">${f.map(([y, i]) => qsItem(y, i)).join('')}</div>` : '<p class="muted">還沒有收藏的名言。在名言下面按「☆ 收藏」，就會出現在這裡。</p>'}`;
  }
  if (listOpen) {
    return `<div class="qs-top"><button class="btn subtle sm" data-qclose>✕ 關閉</button><b>所有名言（${QUOTES.length}）</b></div>
      <div class="qs-list">${QUOTES.map((x, i) => `<button class="qs-item" data-qopen="${i}"><span>${esc(x.q.length > 70 ? x.q.slice(0, 68) + '…' : x.q)}</span><small>${esc(x.who)}｜${esc(x.zh.length > 30 ? x.zh.slice(0, 29) + '…' : x.zh)}</small></button>`).join('')}</div>`;
  }
  const x = QUOTES[sheetIdx], st = storyOf(x.q);
  // 同一本書（由來頁的 book 一樣）或同一位作者的其他名言
  const sameBook = QUOTES.map((y, i) => [y, i]).filter(([y, i]) => i !== sheetIdx && (y.who === x.who || (st?.book && storyOf(y.q)?.book === st.book)));
  return `<div class="qs-top"><button class="btn subtle sm" data-qclose>✕ 關閉</button><button class="btn subtle sm" data-qlist>所有名言</button>${fav.size ? `<button class="btn subtle sm" data-qfavlist>我的收藏（${fav.size}）</button>` : ''}</div>
    <blockquote class="qt-en qs-q">${esc(x.q)}</blockquote>
    <p class="qt-zh">${esc(x.zh)}</p>
    <p class="qt-src">— ${esc(x.who)}，${esc(x.src)}</p>
    <div class="qt-act"><button class="btn subtle sm" data-qsay>🔊 聽這句</button>${favBtn(sheetIdx)}${st?.book ? `<button class="btn subtle sm" data-qbook="${esc(st.book)}">📖 讀全文</button>` : ''}</div>
    <h3 class="qs-h">由來 The Story<button class="btn subtle sm" data-qzh>${sheetZh ? '只看英文' : '顯示中文'}</button></h3>
    ${st ? `<div class="qs-story">${st.s.map(([en, zh]) => `<p><span class="qs-en" data-qsent="${esc(en)}">${esc(en)} <button class="say-mini" data-speak="${esc(en)}" aria-label="聽這句">🔊</button></span>${sheetZh ? `<span class="qs-zh">${esc(zh)}</span>` : ''}</p>`).join('')}</div>` : ''}
    <h3 class="qs-h">小知識</h3><p class="qs-bg">${esc(x.bg)}</p>
    <h3 class="qs-h">重點字</h3><div class="qt-words">${x.w.map(([a, b]) => `<span><b>${esc(a)}</b> ${esc(b)}</span>`).join('')}</div>
    ${sameBook.length ? `<h3 class="qs-h">${st?.book && sameBook.some(([y]) => storyOf(y.q)?.book === st.book) ? '同一本書的其他名言' : `${esc(x.who)}的其他名言`}</h3><div class="qs-list qs-same qs-book">${sameBook.map(([y, i]) => qsItem(y, i)).join('')}</div>` : ''}
    ${(() => {
      const c = countryOf(x), same = c ? QUOTES.map((y, i) => [y, i]).filter(([y, i]) => i !== sheetIdx && countryOf(y) === c && !sameBook.some(([, j]) => j === i)) : [];
      return same.length ? `<h3 class="qs-h">同一個國家的其他名言（${esc(c)}）</h3><div class="qs-list qs-same">${same.map(([y, i]) => `<button class="qs-item" data-qopen="${i}"><span>${esc(y.q.length > 70 ? y.q.slice(0, 68) + '…' : y.q)}</span><small>${esc(y.who)}｜${esc(y.zh.length > 30 ? y.zh.slice(0, 29) + '…' : y.zh)}</small></button>`).join('')}</div>` : '';
    })()}
    <div class="qs-nav">${sheetIdx > 0 ? `<button class="btn subtle sm" data-qopen="${sheetIdx - 1}">← 上一句</button>` : '<span></span>'}${sheetIdx < QUOTES.length - 1 ? `<button class="btn subtle sm" data-qopen="${sheetIdx + 1}">下一句 →</button>` : ''}</div>`;
}
function sheet(speak) {
  let el = document.getElementById('quote-sheet');
  if (!el) {
    el = document.createElement('div');
    el.id = 'quote-sheet';
    el.className = 'quote-sheet';
    el.setAttribute('role', 'dialog');
    document.body.append(el);
    el.addEventListener('click', (e) => {
      const o = e.target.closest('[data-qopen]');
      if (o) { sheetIdx = +o.dataset.qopen; listOpen = false; el.innerHTML = sheetHtml(); el.scrollTop = 0; return; }
      if (e.target.closest('[data-qclose]')) { el.remove(); document.body.classList.remove('qs-lock'); return; }
      if (e.target.closest('[data-qlist]')) { listOpen = true; el.innerHTML = sheetHtml(); el.scrollTop = 0; return; }
      if (e.target.closest('[data-qfavlist]')) { listOpen = 'fav'; el.innerHTML = sheetHtml(); el.scrollTop = 0; return; }
      const fv = e.target.closest('[data-qfav]');
      if (fv) { favToggle(+fv.dataset.qfav); el.innerHTML = sheetHtml(); const h = document.getElementById('home-quote'); if (h) h.innerHTML = quoteHtml(); return; }
      if (e.target.closest('[data-qzh]')) { sheetZh = !sheetZh; el.innerHTML = sheetHtml(); return; }
      if (e.target.closest('[data-qsay]')) return speak(QUOTES[sheetIdx].q);
      const sn = e.target.closest('[data-qsent]');
      if (sn && !getSelection().toString().trim()) return speak(sn.dataset.qsent);
      const bk = e.target.closest('[data-qbook]');
      if (bk) { el.remove(); document.body.classList.remove('qs-lock'); window.dispatchEvent(new CustomEvent('ep-open-book', { detail: bk.dataset.qbook })); }
    });
  }
  document.body.classList.add('qs-lock');
  el.innerHTML = sheetHtml();
  el.scrollTop = 0;
}

export function quoteClick(e, box, speak) {
  const o = e.target.closest('[data-qopen]');
  if (o) return (sheetIdx = +o.dataset.qopen), (listOpen = false), sheet(speak), true;
  if (e.target.closest('[data-qsay]')) return speak(QUOTES[todayIdx(skip)].q), true;
  if (e.target.closest('[data-qnext]')) return skip++, (box.innerHTML = quoteHtml()), true;
  const fv = e.target.closest('[data-qfav]');
  if (fv) return favToggle(+fv.dataset.qfav), (box.innerHTML = quoteHtml()), true;
  if (e.target.closest('[data-qfavlist]')) return (listOpen = 'fav'), sheet(speak), true;
  return false;
}
