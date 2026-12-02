"""場景單字（自己整理的常用字，依生活場景分類）。每個字：圖示|英文|詞性|中文
修改後執行 python tools/build_scenes.py 產生 renderer/scenes.json（會自動加上 KK 音標）"""

GROUPS = [
    ("people", "人與生活"),
    ("home", "住：家裡"),
    ("food", "食：吃喝"),
    ("wear", "衣：穿著"),
    ("go", "行：交通"),
    ("au", "澳洲生活"),
]

SCENES = [
    ("body", "people", "身體部位", "🧍", "看醫生、運動、描述外表都用得到", """
👤|head|n.|頭
💇|hair|n.|頭髮
🙂|face|n.|臉
🤨|forehead|n.|額頭
🤨|eyebrow|n.|眉毛
👁️|eye|n.|眼睛
👁️|eyelash|n.|睫毛
👂|ear|n.|耳朵
👃|nose|n.|鼻子
👄|mouth|n.|嘴巴
👄|lip|n.|嘴唇
🦷|tooth|n.|牙齒（複數 teeth）
👅|tongue|n.|舌頭
😶|cheek|n.|臉頰
🧔|chin|n.|下巴
🧣|neck|n.|脖子
🧍|throat|n.|喉嚨
🤷|shoulder|n.|肩膀
💪|arm|n.|手臂
💪|elbow|n.|手肘
⌚|wrist|n.|手腕
✋|hand|n.|手
☝️|finger|n.|手指
👍|thumb|n.|大拇指
💅|nail|n.|指甲
🫁|chest|n.|胸部
🤰|stomach|n.|肚子；胃
🧍|back|n.|背
🧍|waist|n.|腰
🍑|hip|n.|臀部；髖部
🦵|leg|n.|腿
🦵|knee|n.|膝蓋
🦶|ankle|n.|腳踝
🦶|foot|n.|腳（複數 feet）
🦶|heel|n.|腳跟
🦶|toe|n.|腳趾
🫀|heart|n.|心臟
🧠|brain|n.|腦
🦴|bone|n.|骨頭
🩸|blood|n.|血
🫱|skin|n.|皮膚
💪|muscle|n.|肌肉
"""),
    ("kitchen", "home", "廚房", "🍳", "煮飯、洗碗、整理廚房", """
🍳|stove|n.|爐子
♨️|oven|n.|烤箱
📦|microwave|n.|微波爐
🧊|refrigerator|n.|冰箱（口語 fridge）
🧊|freezer|n.|冷凍庫
🚰|sink|n.|水槽
🚰|tap|n.|水龍頭（美式 faucet）
🍽️|dishwasher|n.|洗碗機
🗄️|cupboard|n.|櫥櫃
🧱|counter|n.|流理台（澳式 bench）
🍳|frying pan|n.|平底鍋
🍲|pot|n.|鍋子
🫖|kettle|n.|熱水壺
🍞|toaster|n.|烤麵包機
🥤|blender|n.|果汁機
🔪|knife|n.|刀子
🪵|cutting board|n.|砧板
🥄|spoon|n.|湯匙
🍴|fork|n.|叉子
🥢|chopsticks|n.|筷子
🥣|bowl|n.|碗
🍽️|plate|n.|盤子
☕|mug|n.|馬克杯
🥛|glass|n.|玻璃杯
🥄|ladle|n.|湯杓
🍳|spatula|n.|鍋鏟
🧽|sponge|n.|海綿
🧴|dish soap|n.|洗碗精
🧻|paper towel|n.|廚房紙巾
🗑️|rubbish bin|n.|垃圾桶（美式 trash can）
🧂|salt|n.|鹽
⚫|pepper|n.|胡椒
🛢️|oil|n.|油
🔥|boil|v.|煮沸；水煮
🍳|fry|v.|煎；炸
🥘|stir-fry|v.|快炒
♨️|bake|v.|烘烤
🔪|chop|v.|切碎
🧼|rinse|v.|沖洗
"""),
    ("bathroom", "home", "浴室", "🛁", "洗澡、刷牙、上廁所", """
🚽|toilet|n.|馬桶；廁所
🧻|toilet paper|n.|衛生紙
🚿|shower|n.|淋浴；蓮蓬頭
🛁|bathtub|n.|浴缸
🚰|basin|n.|洗手台
🪞|mirror|n.|鏡子
🧼|soap|n.|肥皂
🧴|shampoo|n.|洗髮精
🧴|conditioner|n.|潤髮乳
🧴|body wash|n.|沐浴乳
🪥|toothbrush|n.|牙刷
🦷|toothpaste|n.|牙膏
🧵|dental floss|n.|牙線
🧴|mouthwash|n.|漱口水
🧖|towel|n.|毛巾
🧖|bath mat|n.|浴室踏墊
🪒|razor|n.|刮鬍刀
🌬️|hair dryer|n.|吹風機
🪮|comb|n.|梳子
🧴|lotion|n.|乳液
🧴|sunscreen|n.|防曬乳
🧺|laundry basket|n.|髒衣籃
🪠|plunger|n.|通馬桶的吸盤
🌀|drain|n.|排水孔
🪮|hairbrush|n.|髮梳（圓梳、氣墊梳）
🧴|shaving cream|n.|刮鬍泡
🦻|cotton bud|n.|棉花棒（澳式；美式 Q-tip）
🤧|tissue|n.|面紙
⚖️|scale|n.|體重計（也說 bathroom scales）
🗄️|bathroom cabinet|n.|浴室收納櫃
🚿|flush|v.|沖（馬桶）
🧼|wash|v.|洗
🪥|brush|v.|刷（牙）
🧖|dry|v.|擦乾；弄乾
"""),
    ("airport", "go", "機場", "✈️", "出國、轉機、入境都用得到", """
🛂|passport|n.|護照
📄|visa|n.|簽證
🎫|ticket|n.|機票；票
🎫|boarding pass|n.|登機證
🧾|check-in counter|n.|報到櫃台
🧳|luggage|n.|行李（不可數，也說 baggage）
🧳|suitcase|n.|行李箱
🎒|carry-on|n.|隨身行李
🏷️|baggage claim|n.|行李提領處
⚖️|overweight|adj.|超重的
🛃|customs|n.|海關
🛂|immigration|n.|入境審查
🔍|security check|n.|安全檢查
🚪|gate|n.|登機門
🛫|departure|n.|出發；出境
🛬|arrival|n.|抵達；入境
🔁|transfer|n.|轉機
⏰|delay|n./v.|延誤
❌|cancel|v.|取消
🪑|aisle seat|n.|靠走道座位
🪟|window seat|n.|靠窗座位
🧑‍✈️|flight attendant|n.|空服員
🧑‍✈️|pilot|n.|機長；飛行員
💺|seat belt|n.|安全帶
🛫|take off|v.|起飛
🛬|land|v.|降落
✈️|flight|n.|班機
🛫|board|v.|登機
💱|currency exchange|n.|外幣兌換
🛍️|duty-free|adj.|免稅的
📝|declare|v.|申報（海關）
🍎|quarantine|n.|檢疫（澳洲入境對食物查得很嚴）
"""),
    ("jobs", "people", "工作職業", "💼", "自我介紹、找工作、聊天", """
👩‍🏫|teacher|n.|老師
👨‍⚕️|doctor|n.|醫生
👩‍⚕️|nurse|n.|護理師
🦷|dentist|n.|牙醫
💊|pharmacist|n.|藥師
👮|police officer|n.|警察
🚒|firefighter|n.|消防員
🧑‍🍳|chef|n.|主廚
🧑‍🍳|cook|n.|廚師
🍽️|waiter|n.|服務生（女性 waitress）
☕|barista|n.|咖啡師
🧹|cleaner|n.|清潔人員
🧑‍🌾|farmer|n.|農夫
🍓|fruit picker|n.|採果工
🏗️|builder|n.|建築工人
🔌|electrician|n.|電工
🔧|plumber|n.|水電工（管線）
🔧|mechanic|n.|技師；修車師傅
🚚|driver|n.|司機
📦|warehouse worker|n.|倉庫工人
💈|hairdresser|n.|美髮師
🛒|cashier|n.|收銀員
🏨|receptionist|n.|櫃台人員
📊|accountant|n.|會計師
⚖️|lawyer|n.|律師
💻|engineer|n.|工程師
🎨|designer|n.|設計師
📰|journalist|n.|記者
🧑‍💼|manager|n.|經理
🤝|colleague|n.|同事
👔|boss|n.|老闆
🧾|salary|n.|薪水
⏱️|part-time|adj.|兼職的
🗓️|full-time|adj.|全職的
🌙|night shift|n.|夜班
📄|resume|n.|履歷（澳式也說 CV）
🗣️|interview|n.|面試
"""),
    ("living", "home", "客廳與臥室", "🛋️", "家裡最常待的地方", """
🛋️|sofa|n.|沙發（也說 couch）
🪑|armchair|n.|單人沙發
🫖|coffee table|n.|茶几
📺|television|n.|電視（TV）
🎮|remote control|n.|遙控器
🟫|carpet|n.|地毯
🪟|curtain|n.|窗簾
🪟|window|n.|窗戶
🚪|door|n.|門
💡|lamp|n.|檯燈；燈
💡|light switch|n.|電燈開關
🔌|power point|n.|插座（澳式；美式 outlet）
🖼️|picture frame|n.|相框
🪴|plant|n.|盆栽
📚|bookshelf|n.|書架
🛏️|bed|n.|床
🛏️|pillow|n.|枕頭
🛏️|blanket|n.|毯子
🛏️|sheet|n.|床單
🛏️|mattress|n.|床墊
🧸|cushion|n.|靠墊
👗|wardrobe|n.|衣櫃
🗄️|drawer|n.|抽屜
⏰|alarm clock|n.|鬧鐘
🪞|dresser|n.|梳妝台；五斗櫃
🌬️|air conditioner|n.|冷氣（aircon）
🌀|fan|n.|電風扇
🔥|heater|n.|暖氣機
"""),
    ("supermarket", "au", "超市購物", "🛒", "Woolworths、Coles 等澳洲超市", """
🛒|trolley|n.|購物推車（美式 cart）
🧺|basket|n.|購物籃
🗂️|aisle|n.|貨架走道
🧾|receipt|n.|收據
💳|card|n.|卡（刷卡）
💵|cash|n.|現金
🛍️|bag|n.|袋子（澳洲超市袋子要另外買）
🤖|self-checkout|n.|自助結帳
🏷️|price tag|n.|價格標籤
🏷️|on special|phr.|特價中（澳式說法）
🍎|fruit|n.|水果
🥦|vegetable|n.|蔬菜（口語 veggies）
🥩|meat|n.|肉
🐔|chicken|n.|雞肉
🐟|seafood|n.|海鮮
🥛|milk|n.|牛奶
🧀|cheese|n.|起司
🥚|egg|n.|蛋
🍞|bread|n.|麵包
🍚|rice|n.|米；飯
🍝|pasta|n.|義大利麵
❄️|frozen food|n.|冷凍食品
🥫|canned food|n.|罐頭
🧃|juice|n.|果汁
🍪|snack|n.|零食
🧻|toilet roll|n.|捲筒衛生紙
🧼|detergent|n.|洗衣精
⚖️|per kilo|phr.|每公斤
📅|use-by date|n.|食用期限
📅|best-before date|n.|最佳賞味期限
💰|discount|n.|折扣
🔁|refund|n.|退款
"""),
    ("rental", "au", "租屋", "🏠", "在澳洲找房子、簽約、跟房東溝通", """
🏠|rent|n./v.|房租；租
🏠|rental|n.|出租的房子
🔑|landlord|n.|房東
🏢|real estate agent|n.|房仲
🧑‍🤝‍🧑|housemate|n.|室友（澳式 flatmate）
🛏️|share house|n.|分租雅房的房子
🚪|room|n.|房間
🛋️|furnished|adj.|附家具的
📄|lease|n.|租約
💰|bond|n.|押金（澳洲由政府機構保管）
📆|per week|phr.|每週（澳洲房租多半按週計）
🧾|bills included|phr.|含水電網路費
💡|electricity|n.|電費；電
🚰|water|n.|水費；水
📶|internet|n.|網路（澳洲常說 Wi-Fi 或 NBN）
🔍|inspection|n.|看房；房屋檢查
📝|application|n.|租屋申請
🆔|reference|n.|推薦人；推薦信
🔧|repair|n./v.|修理
🐛|pest|n.|害蟲
🧹|bond clean|n.|退租大掃除（為了拿回押金）
🚪|move in|v.|搬進來
📦|move out|v.|搬出去
📢|notice|n.|（搬家）通知
🚗|parking|n.|停車位
🧺|laundry|n.|洗衣間；要洗的衣服
🏠|unit|n.|公寓（澳式；美式 apartment）
🏡|house|n.|透天房子
🏘️|suburb|n.|郊區；區域（澳洲地址都寫 suburb）
"""),
]
