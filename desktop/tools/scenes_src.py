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
    ("cleaning", "home", "清潔與洗衣", "🧹", "打掃房間、洗衣服、倒垃圾", """
🧹|broom|n.|掃把
🧹|dustpan|n.|畚箕
🧽|mop|n./v.|拖把；拖地
🪣|bucket|n.|水桶
🌀|vacuum cleaner|n.|吸塵器（口語 vacuum）
🧤|rubber gloves|n.|橡膠手套
🧽|scrub brush|n.|刷子
🧻|cloth|n.|抹布
🍽️|tea towel|n.|擦碗布（澳式；美式 dish towel）
🧴|spray bottle|n.|噴瓶
🧪|bleach|n.|漂白水
🧴|cleaner|n.|清潔劑
🧺|washing machine|n.|洗衣機
🌬️|dryer|n.|烘衣機
🧼|laundry detergent|n.|洗衣精
🧴|fabric softener|n.|衣物柔軟精
🪢|clothesline|n.|曬衣繩
📎|peg|n.|曬衣夾（澳式；美式 clothespin）
👕|hanger|n.|衣架
♨️|iron|n./v.|熨斗；燙衣服
🟫|ironing board|n.|燙衣板
🗑️|bin bag|n.|垃圾袋（美式 trash bag）
♻️|recycling|n.|資源回收（澳洲是黃蓋垃圾桶）
🧹|sweep|v.|掃地
🧽|wipe|v.|擦
🪟|dust|v.|撣灰塵
🧺|do the laundry|phr.|洗衣服
🍽️|do the dishes|phr.|洗碗（澳式也說 wash up）
🗑️|take out the rubbish|phr.|倒垃圾
🧹|tidy up|phr.|整理；收拾
"""),
    ("furniture", "home", "家具與擺設", "🪑", "買家具、布置房間、看租屋廣告", """
🪑|furniture|n.|家具（不可數）
🪑|chair|n.|椅子
🍽️|dining table|n.|餐桌
💻|desk|n.|書桌
🪑|stool|n.|凳子
🛋️|recliner|n.|躺椅
📺|TV stand|n.|電視櫃
🫖|side table|n.|邊桌（也說 end table）
💡|floor lamp|n.|立燈
🪟|blinds|n.|百葉窗
🏺|vase|n.|花瓶
🗄️|shelf|n.|架子（複數 shelves）
🗄️|cabinet|n.|櫥櫃
🛏️|bedside table|n.|床頭櫃
🛏️|bunk bed|n.|上下鋪（背包客棧常見）
🛏️|single bed|n.|單人床
🛏️|double bed|n.|雙人床
🛏️|queen bed|n.|加大雙人床
🧳|chest of drawers|n.|五斗櫃
🪞|full-length mirror|n.|全身鏡
🟫|rug|n.|小地毯
🖼️|poster|n.|海報
🕰️|clock|n.|時鐘
🧸|beanbag|n.|懶骨頭
🪴|pot plant|n.|盆栽（澳式說法）
🔧|assemble|v.|組裝（買 IKEA 家具要自己組）
🛒|second-hand|adj.|二手的
🛋️|unfurnished|adj.|不附家具的
"""),
    ("clothes", "wear", "衣著配件", "👕", "買衣服、描述穿著、看天氣穿衣", """
👕|T-shirt|n.|T 恤
👔|shirt|n.|襯衫
👕|polo shirt|n.|Polo 衫
🧥|hoodie|n.|連帽上衣
🧶|jumper|n.|毛衣（澳式；美式 sweater）
🧥|jacket|n.|夾克；外套
🧥|coat|n.|大衣
🎽|singlet|n.|背心（澳式；美式 tank top）
👖|jeans|n.|牛仔褲
👖|trousers|n.|長褲（美式 pants）
🩳|shorts|n.|短褲
👗|dress|n.|洋裝
👗|skirt|n.|裙子
🩲|underwear|n.|內衣褲
🧦|socks|n.|襪子
👟|sneakers|n.|運動鞋（澳式也說 runners）
🩴|thongs|n.|夾腳拖（澳式！美式 flip-flops）
👢|boots|n.|靴子
🦺|work boots|n.|工作安全鞋（工地、農場要穿）
👠|high heels|n.|高跟鞋
🧢|cap|n.|鴨舌帽
👒|hat|n.|帽子（澳洲太陽大，戶外工作一定要戴）
🧣|scarf|n.|圍巾
🧤|gloves|n.|手套
🕶️|sunglasses|n.|太陽眼鏡（澳式口語 sunnies）
👜|handbag|n.|手提包
🎒|backpack|n.|後背包
👛|wallet|n.|皮夾
⌚|watch|n.|手錶
🩱|swimsuit|n.|泳衣（澳式口語 swimmers、cossie）
☂️|umbrella|n.|雨傘
📏|size|n.|尺寸
👀|try on|phr.|試穿
✅|fit|v.|（尺寸）合身
"""),
    ("restaurant", "food", "餐廳點餐", "🍽️", "外食、咖啡廳、外帶", """
🍽️|menu|n.|菜單
🪑|table for two|phr.|兩位（入座時說）
📞|booking|n.|訂位（美式 reservation）
🥗|starter|n.|前菜（美式 appetizer）
🍝|main|n.|主餐（澳式；美式 entrée 是主菜）
🍰|dessert|n.|甜點
🥤|drink|n.|飲料
💧|tap water|n.|自來水（澳洲餐廳免費提供）
🧾|bill|n.|帳單（美式 check）
💰|tip|n./v.|小費（澳洲不強制給）
🥡|takeaway|n.|外帶（澳式；美式 takeout）
🍴|dine in|phr.|內用
🧑‍🍳|order|n./v.|點餐；點的餐
🙋|I'd like...|phr.|我想要……
⏳|ready|adj.|好了（例：Are you ready to order?）
🥩|medium rare|adj.|三分熟
🌶️|spicy|adj.|辣的
🥜|allergy|n.|過敏
🥬|vegetarian|adj./n.|素食的；素食者
🌱|vegan|adj./n.|全素的；全素者
☕|flat white|n.|小白咖啡（澳洲最常見的咖啡）
☕|long black|n.|澳式美式咖啡
🥑|smashed avo|n.|酪梨抹醬吐司（澳洲早午餐招牌）
🥧|meat pie|n.|肉派（澳洲國民小吃）
🍟|chips|n.|薯條（澳式；美式 fries）
🧂|sauce|n.|醬（澳洲說 tomato sauce＝番茄醬）
🍻|BYO|phr.|可自帶酒水（Bring Your Own）
💳|split the bill|phr.|分開付
😋|delicious|adj.|好吃的
🍽️|share|v.|分著吃
"""),
    ("doctor", "au", "看醫生", "🩺", "在澳洲看 GP、拿藥、描述症狀", """
🩺|GP|n.|家庭醫生（General Practitioner，澳洲看病先找 GP）
🏥|clinic|n.|診所（澳洲也說 medical centre）
🏥|hospital|n.|醫院
🚑|emergency|n.|急診（澳洲急救電話 000）
📅|appointment|n.|預約
💊|chemist|n.|藥局（澳式；也說 pharmacy）
📝|prescription|n.|處方箋
💊|medicine|n.|藥
💊|tablet|n.|藥錠
🩹|bandage|n.|繃帶（小 OK 繃澳洲叫 band-aid）
🌡️|fever|n.|發燒
🤧|cold|n.|感冒
🤒|flu|n.|流感
😷|cough|n./v.|咳嗽
🤕|headache|n.|頭痛
🤢|stomachache|n.|胃痛；肚子痛
🦷|toothache|n.|牙痛
🗣️|sore throat|n.|喉嚨痛
👃|runny nose|n.|流鼻水
🤢|feel sick|phr.|想吐；不舒服
😵|dizzy|adj.|頭暈的
🩸|bleed|v.|流血
🦴|broken|adj.|骨折的；斷了的
🤕|injury|n.|受傷
🔥|burn|n.|燒燙傷
🐝|allergic|adj.|過敏的
💉|vaccine|n.|疫苗
🩻|X-ray|n.|X 光
🧾|health insurance|n.|醫療保險（打工度假要自己買）
💳|Medicare|n.|澳洲全民健保（部分國家才能用）
☀️|sunburn|n.|曬傷
"""),
    ("farm", "au", "農場打工", "🚜", "採果、包裝、88 天農場工作會遇到的字", """
🧑‍🌾|farmer|n.|農夫
🚜|tractor|n.|拖拉機
🌾|field|n.|田地
🍓|strawberry|n.|草莓
🍌|banana|n.|香蕉
🥭|mango|n.|芒果
🍇|grape|n.|葡萄
🫐|blueberry|n.|藍莓
🧺|bucket|n.|水桶
📦|crate|n.|條板箱；裝水果的箱子
✂️|pick|v.|採摘
🌱|plant|v./n.|種植；植物
✂️|prune|v.|修剪（樹枝）
💧|water|v.|澆水
🐛|pest|n.|害蟲
🏭|packing shed|n.|包裝廠
📏|sort|v.|分類；挑選
⚖️|weigh|v.|秤重
🧤|gloves|n.|手套
🧢|hat|n.|帽子（澳洲太陽很大一定要戴）
🧴|sunscreen|n.|防曬乳
💦|hydrated|adj.|水分充足的
☀️|heat|n.|熱；高溫
🕔|early start|phr.|一早開工
💵|piece rate|n.|論件計酬（按採收量算薪水）
⏱️|hourly rate|n.|時薪
👷|supervisor|n.|領班；主管
🏕️|accommodation|n.|住宿
🚐|transport|n.|交通接送
📅|season|n.|產季
🗓️|88 days|phr.|88 天（二簽要完成的農場工作天數）
"""),
    ("weather", "people", "天氣", "⛅", "聊天氣、看氣象、決定穿什麼", """
☀️|sunny|adj.|晴朗的
☁️|cloudy|adj.|多雲的
🌧️|rainy|adj.|下雨的
⛈️|storm|n.|暴風雨
⚡|lightning|n.|閃電
🌩️|thunder|n.|雷
🌬️|windy|adj.|颳風的
🌫️|foggy|adj.|有霧的
🌡️|temperature|n.|溫度（澳洲用攝氏）
🔥|hot|adj.|熱的
🥵|humid|adj.|潮濕悶熱的
🧊|cold|adj.|冷的
🍃|cool|adj.|涼爽的
😊|mild|adj.|溫和的
❄️|freezing|adj.|極冷的
🌦️|shower|n.|陣雨
🌈|rainbow|n.|彩虹
☀️|UV|n.|紫外線（澳洲很強，要擦防曬）
🔥|bushfire|n.|森林大火（澳洲夏天常見）
🌊|flood|n.|淹水
🌀|cyclone|n.|熱帶氣旋（澳洲北部的颱風）
💨|heatwave|n.|熱浪
🌸|spring|n.|春天（澳洲是 9～11 月）
🏖️|summer|n.|夏天（澳洲是 12～2 月）
🍂|autumn|n.|秋天（澳洲是 3～5 月）
⛄|winter|n.|冬天（澳洲是 6～8 月）
📺|forecast|n.|天氣預報
🌤️|What's the weather like?|phr.|天氣怎麼樣？
"""),
    ("feelings", "people", "情緒感受", "😊", "說出自己的感覺、關心別人", """
😊|happy|adj.|開心的
😢|sad|adj.|難過的
😠|angry|adj.|生氣的
😨|scared|adj.|害怕的
😰|nervous|adj.|緊張的
😟|worried|adj.|擔心的
😫|stressed|adj.|有壓力的
😴|tired|adj.|累的
🥱|bored|adj.|無聊的
🤩|excited|adj.|興奮的
😌|relaxed|adj.|放鬆的
😲|surprised|adj.|驚訝的
😕|confused|adj.|困惑的
😳|embarrassed|adj.|尷尬的
🥹|proud|adj.|驕傲的；自豪的
😔|lonely|adj.|寂寞的
🏠|homesick|adj.|想家的
😤|frustrated|adj.|挫折的；氣惱的
🙏|grateful|adj.|感激的
😌|calm|adj.|冷靜的
🤗|comfortable|adj.|自在的；舒服的
😒|annoyed|adj.|煩躁的
😞|disappointed|adj.|失望的
💪|confident|adj.|有自信的
😬|anxious|adj.|焦慮的
🙂|How are you going?|phr.|你好嗎？（澳式打招呼）
👍|I'm good, thanks.|phr.|我很好，謝謝。
🫂|Are you OK?|phr.|你還好嗎？
"""),
    ("transport", "go", "交通工具", "🚌", "通勤、搭車、開車、問路", """
🚗|car|n.|汽車
🚌|bus|n.|公車
🚆|train|n.|火車
🚊|tram|n.|路面電車（墨爾本很多）
🚇|subway|n.|地鐵（澳洲多說 metro）
⛴️|ferry|n.|渡輪（雪梨、布里斯本常搭）
🚕|taxi|n.|計程車
📱|rideshare|n.|叫車服務（Uber 等）
🚲|bicycle|n.|腳踏車（口語 bike）
🛴|e-scooter|n.|電動滑板車
🏍️|motorbike|n.|機車（澳式；美式 motorcycle）
🚐|van|n.|廂型車
🛻|ute|n.|皮卡貨車（澳式；美式 pickup truck）
🚜|tractor|n.|拖拉機（農場會看到）
🚚|truck|n.|卡車
🚐|campervan|n.|露營車
🚏|bus stop|n.|公車站
🚉|platform|n.|月台
🎫|Opal card|n.|雪梨交通卡（墨爾本叫 myki）
💳|tap on|phr.|上車刷卡
💳|tap off|phr.|下車刷卡
🔁|change|v.|轉車
🛣️|highway|n.|公路（澳洲也說 freeway、motorway）
🚦|traffic light|n.|紅綠燈
🚸|pedestrian crossing|n.|行人穿越道
🅿️|car park|n.|停車場（美式 parking lot）
⛽|petrol station|n.|加油站（美式 gas station）
🪪|driver licence|n.|駕照（澳式拼法 licence）
🪪|learner's permit|n.|學習駕照（L 牌）
🚗|give way|phr.|讓路（澳洲路標，美式 yield）
↩️|roundabout|n.|圓環（澳洲非常多，先讓右邊來車）
⏰|timetable|n.|時刻表
"""),
    ("beach", "au", "海邊", "🏖️", "去海邊游泳、衝浪、曬太陽會用到的字", """
🏖️|beach|n.|海灘
🌊|wave|n.|浪
🏄|surf|v.|衝浪
🏄|surfboard|n.|衝浪板
🛟|lifeguard|n.|救生員
🚩|flag|n.|旗子
🌀|rip|n.|離岸流（澳洲口語）
💧|current|n.|水流
🏊|swim|v.|游泳
🤿|snorkel|v.|浮潛
🧴|sunscreen|n.|防曬乳
🔥|sunburn|n.|曬傷
🕶️|sunglasses|n.|太陽眼鏡
👒|hat|n.|帽子
🩱|swimsuit|n.|泳衣
🥽|goggles|n.|泳鏡
🏝️|sand|n.|沙子
🐚|shell|n.|貝殼
🪨|rock|n.|岩石
🌅|shore|n.|岸邊
🌊|tide|n.|潮汐
⛱️|umbrella|n.|傘；海灘傘
🧺|towel|n.|毛巾；浴巾
🚿|shower|n.|淋浴（海邊的沖水處）
🪼|jellyfish|n.|水母
🦈|shark|n.|鯊魚
🐬|dolphin|n.|海豚
🌡️|shade|n.|陰涼處
🪣|bucket|n.|水桶
🚑|sting|v.|螫；叮
"""),
    ("camping", "au", "露營", "⛺", "露營、自駕、國家公園會用到的字", """
⛺|tent|n.|帳篷
🏕️|campsite|n.|營地
🛏️|sleeping bag|n.|睡袋
🔦|torch|n.|手電筒（澳洲說法，美式 flashlight）
🔥|campfire|n.|營火
🪵|firewood|n.|木柴
🍳|stove|n.|爐子
🥫|can|n.|罐頭
🧊|cooler|n.|保冷箱（澳洲人常叫 esky）
💧|tap|n.|水龍頭
🚻|toilet|n.|廁所
🚿|shower|n.|淋浴
🦟|mosquito|n.|蚊子
🧴|repellent|n.|防蚊液
🐍|snake|n.|蛇
🕷️|spider|n.|蜘蛛
🦘|kangaroo|n.|袋鼠
🌲|bush|n.|叢林（澳洲說法，指野外）
🥾|hike|v.|健行
🗺️|track|n.|步道（澳洲說法，trail）
⛰️|lookout|n.|觀景台
🌌|stars|n.|星星
🌙|night|n.|夜晚
🚙|caravan|n.|露營拖車
🔌|power|n.|電；電源
🎒|backpack|n.|背包
🧭|map|n.|地圖
📵|signal|n.|訊號
🧯|fire ban|n.|禁火令
🏞️|national park|n.|國家公園
"""),
    ("cafe", "au", "咖啡店打工", "☕", "在咖啡店站櫃檯、做咖啡、收拾會用到的字", """
☕|coffee|n.|咖啡
🫘|bean|n.|豆子；咖啡豆
⚙️|grinder|n.|磨豆機
☕|espresso|n.|濃縮咖啡
🥛|milk|n.|牛奶
🫧|froth|v.|打奶泡
🌡️|steam|v.|用蒸氣加熱
🥤|cup|n.|杯子
🧢|lid|n.|杯蓋
📦|takeaway|adj.|外帶的
🍽️|tray|n.|托盤
🥐|pastry|n.|酥皮點心
🥪|sandwich|n.|三明治
🍰|cake|n.|蛋糕
🧁|muffin|n.|馬芬
💳|register|n.|收銀機
🧾|receipt|n.|收據
💵|change|n.|找的零錢
🫙|tip|n.|小費
🧽|wipe|v.|擦拭
🧹|sweep|v.|掃地
🗑️|bin|n.|垃圾桶（澳洲說法）
🍯|sugar|n.|糖
🍵|tea|n.|茶
🧊|iced|adj.|加冰的
🔥|hot|adj.|熱的
⏰|rush|n.|尖峰時段
📋|order|n.|點單
🙋|customer|n.|客人
👩‍🍳|barista|n.|咖啡師
"""),
    ("gym", "au", "健身房", "🏋️", "辦健身房會員、上課、運動會用到的字", """
🏋️|gym|n.|健身房
🪪|membership|n.|會員資格
📝|contract|n.|合約
🏃|treadmill|n.|跑步機
🚴|bike|n.|腳踏車；飛輪車
🏋️|weights|n.|啞鈴、槓片等重量器材
💪|muscle|n.|肌肉
🔁|rep|n.|（動作的）一下
🔢|set|n.|組
🧘|stretch|v.|伸展
🔥|warm up|v.|暖身
❄️|cool down|v.|緩和、收操
🫁|breathe|v.|呼吸
💦|sweat|v.|流汗
🧴|towel|n.|毛巾
🔒|locker|n.|置物櫃
🚿|change room|n.|更衣室
💧|water bottle|n.|水壺
👟|sneakers|n.|運動鞋
🧑‍🏫|trainer|n.|教練
📅|class|n.|團體課
🧘|yoga|n.|瑜伽
🏊|pool|n.|游泳池
⏱️|timer|n.|計時器
🩹|injury|n.|受傷
🦵|knee|n.|膝蓋
🔙|back|n.|背
🥤|protein|n.|蛋白質
⚖️|weight|n.|體重
🎯|goal|n.|目標
"""),
    ("construction", "au", "工地", "🏗️", "在工地打工、做粗工（labourer）會用到的字", """
🏗️|site|n.|工地
👷|worker|n.|工人（工地粗工叫 labourer）
⛑️|hard hat|n.|安全帽
🦺|vest|n.|背心（工地的反光背心）
👢|boots|n.|靴子（工地的鋼頭鞋）
🧤|gloves|n.|手套
🥽|goggles|n.|護目鏡
🔨|hammer|n.|鐵鎚
🪚|saw|n.|鋸子
🔩|screw|n.|螺絲
🪛|drill|n.|電鑽
🪜|ladder|n.|梯子
🧱|brick|n.|磚塊
🪵|timber|n.|木材（澳洲說法）
🏗️|crane|n.|起重機
🚧|barrier|n.|圍欄；路障
⚠️|hazard|n.|危險；危險因素
🦺|safety|n.|安全
🛒|wheelbarrow|n.|手推車
🪣|concrete|n.|混凝土
📐|measure|v.|測量
✂️|cut|v.|切；割
🏋️|lift|v.|抬；舉起
🧹|clean up|v.|清理
☀️|sunscreen|n.|防曬乳
💧|hydrated|adj.|水分充足的
⏰|break|n.|休息時間（工地的小休息澳洲人叫 smoko）
🪪|white card|n.|白卡（澳洲工地安全證照）
👨‍💼|supervisor|n.|主管；工頭
🩹|first aid|n.|急救
"""),
    ("warehouse", "au", "倉庫與工廠", "📦", "在倉庫、物流中心、工廠打工會用到的字", """
📦|warehouse|n.|倉庫
🏭|factory|n.|工廠
📦|box|n.|箱子
📦|package|n.|包裹
🏷️|label|n.|標籤
🔢|code|n.|代碼；條碼（barcode）
📱|scanner|n.|掃描器
🧾|order|n.|訂單
🛒|trolley|n.|推車（澳洲說法）
🚜|forklift|n.|堆高機
🪵|pallet|n.|棧板
📏|shelf|n.|架子
🗂️|stock|n.|庫存
📋|list|n.|清單
✅|check|v.|檢查
📤|ship|v.|出貨
📥|receive|v.|收貨
🔄|sort|v.|分類
📦|pack|v.|打包
🎞️|tape|n.|膠帶
✂️|cutter|n.|美工刀
⚖️|scale|n.|秤
🚚|truck|n.|卡車
🚪|dock|n.|裝卸貨平台
🧊|freezer|n.|冷凍庫
🔁|shift|n.|班
🌙|night shift|n.|夜班
⏱️|target|n.|目標量
🦺|safety|n.|安全
👨‍💼|team leader|n.|組長
"""),
    ("bank", "au", "銀行與金錢", "🏦", "開戶、轉帳、領錢、繳帳單會用到的字", """
🏦|bank|n.|銀行
🧾|account|n.|帳戶
💳|card|n.|卡片
💳|debit card|n.|金融卡（簽帳卡）
💳|credit card|n.|信用卡
🏧|ATM|n.|提款機
🔢|PIN|n.|密碼（卡片的）
💵|cash|n.|現金
🪙|coin|n.|硬幣
💸|fee|n.|手續費
🔁|transfer|v.|轉帳
📥|deposit|v.|存款
📤|withdraw|v.|領錢
📈|interest|n.|利息
💰|savings|n.|存款；儲蓄
🧮|balance|n.|餘額
📄|statement|n.|對帳單
🏢|branch|n.|分行（澳洲的分行代碼叫 BSB）
#️⃣|number|n.|號碼
🧾|bill|n.|帳單
📆|due|adj.|到期的
💲|pay|v.|付款
💼|salary|n.|薪水
🗓️|weekly|adj.|每週的
🔐|password|n.|密碼（帳號的）
📲|app|n.|應用程式
⚠️|scam|n.|詐騙
🛡️|secure|adj.|安全的
🧑‍💼|teller|n.|櫃員
🪪|ID|n.|身分證明
"""),
    ("driving", "au", "開車與道路", "🚗", "在澳洲開車、加油、停車會用到的字", """
🚗|car|n.|汽車
🪪|licence|n.|駕照（澳洲拼法）
⛽|petrol|n.|汽油（澳洲說法）
⛽|servo|n.|加油站（澳洲口語）
🛞|tyre|n.|輪胎（澳洲拼法）
🔑|key|n.|鑰匙
🪑|seatbelt|n.|安全帶
🧭|GPS|n.|導航
🛣️|highway|n.|公路
🛣️|freeway|n.|高速公路
↩️|U-turn|n.|迴轉
🔄|roundabout|n.|圓環
🚦|lights|n.|紅綠燈
🛑|stop|v.|停下
🅿️|parking|n.|停車
🎫|ticket|n.|罰單；停車票
💸|fine|n.|罰款
📷|camera|n.|測速照相
⚡|speed|n.|速度
📏|limit|n.|限制；速限
🦘|kangaroo|n.|袋鼠
🌙|night|n.|夜晚
🚧|detour|n.|繞道（道路施工叫 roadworks）
🔧|mechanic|n.|修車師傅
🔋|battery|n.|電瓶
🛻|ute|n.|皮卡貨車（澳洲說法）
🚙|caravan|n.|露營拖車
🧾|rego|n.|車輛註冊（澳洲口語）
🛡️|insurance|n.|保險
🚨|accident|n.|事故
"""),
    ("hostel", "au", "背包客棧", "🛏️", "住背包客棧（hostel）會用到的字", """
🛏️|hostel|n.|背包客棧
🧳|backpacker|n.|背包客
🛏️|dorm|n.|多人房
🛏️|bunk|n.|上下鋪
🔼|top|adj.|上面的
🔽|bottom|adj.|下面的
🛌|sheet|n.|床單
🧺|laundry|n.|洗衣房；要洗的衣服
🔒|locker|n.|置物櫃
🔑|padlock|n.|掛鎖
🧾|reception|n.|櫃檯
📅|check-in|n.|入住
📤|checkout|n.|退房
🍳|kitchen|n.|廚房
🥫|shelf|n.|架子（廚房放食物的）
🏷️|name|n.|名字（貼在食物上）
🧊|fridge|n.|冰箱
🚿|shower|n.|淋浴間
🛋️|common room|n.|交誼廳
📶|internet|n.|網路（無線網路叫 Wi-Fi）
🔇|quiet|adj.|安靜的
🌙|curfew|n.|門禁
🎉|party|n.|派對
🗺️|tour|n.|旅遊行程
🚌|shuttle|n.|接駁車
💼|job board|n.|工作公告欄
🧹|clean|v.|打掃
🔁|work for accommodation|n.|打工換宿
💵|deposit|n.|押金
⭐|review|n.|評價
"""),
    ("garden", "au", "園藝與除草", "🌿", "做園藝、除草、整理院子的工作會用到的字", """
🌿|garden|n.|花園；院子
🌱|plant|v.|種植
🌳|tree|n.|樹
🌿|bush|n.|灌木
🍃|leaf|n.|葉子
🌾|grass|n.|草
🚜|mower|n.|割草機
✂️|trim|v.|修剪
🪓|cut|v.|砍；剪
🧤|gloves|n.|手套
💧|hose|n.|水管
🚿|water|v.|澆水
🪴|pot|n.|花盆
🟤|soil|n.|土壤
🧪|fertilizer|n.|肥料（澳洲拼成 fertiliser）
🌸|flower|n.|花
🌼|weed|n.|雜草
🍂|rake|v.|耙
🗑️|green waste|n.|園藝垃圾
🛒|wheelbarrow|n.|手推車
🪜|ladder|n.|梯子
🐜|ant|n.|螞蟻
🕷️|spider|n.|蜘蛛
🐍|snake|n.|蛇
☀️|shade|n.|陰涼處
💦|sprinkler|n.|灑水器
🪵|mulch|n.|覆蓋物（木屑等）
🧱|path|n.|小路；步道
🏡|yard|n.|院子
🧑‍🌾|gardener|n.|園丁
"""),
    ("hotel", "au", "飯店房務", "🏨", "在飯店做房務（housekeeping）、櫃檯會用到的字", """
🏨|hotel|n.|飯店
🧹|housekeeping|n.|房務
🛏️|bed|n.|床
🛌|pillow|n.|枕頭
🛌|blanket|n.|毯子
🧺|linen|n.|床單、毛巾等布品
🛁|bathtub|n.|浴缸
🚽|toilet|n.|馬桶
🧴|shampoo|n.|洗髮精
🧼|soap|n.|肥皂
🧻|toilet paper|n.|衛生紙
🧽|vacuum|v.|用吸塵器吸
🪟|mirror|n.|鏡子
🗑️|rubbish|n.|垃圾（澳洲說法）
🚪|guest|n.|房客
🔑|key card|n.|房卡
🚫|do not disturb|phr.|請勿打擾
🛒|cart|n.|推車
🧾|checklist|n.|檢查表
🛎️|reception|n.|櫃檯
🧳|luggage|n.|行李
⬆️|lift|n.|電梯（澳洲說法）
🍳|breakfast|n.|早餐
🛎️|room service|n.|客房服務
🧊|fridge|n.|冰箱（房間的小冰箱叫 minibar）
🔧|maintenance|n.|維修
⏰|late checkout|n.|延後退房
🧴|towel|n.|毛巾
🪣|bucket|n.|水桶
🧤|gloves|n.|手套
"""),
    ("postoffice", "au", "郵局與寄包裹", "📮", "寄信、寄包裹回台灣、領包裹會用到的字", """
📮|post office|n.|郵局
✉️|letter|n.|信
📦|parcel|n.|包裹（澳洲說法）
🏷️|address|n.|地址
🔢|code|n.|代碼（郵遞區號澳洲叫 postcode）
💌|envelope|n.|信封
📮|stamp|n.|郵票
✈️|airmail|n.|航空郵件
🚢|sea mail|n.|海運郵件
⚡|express|adj.|快遞的
📋|form|n.|表格
🛃|customs|n.|海關
📃|declaration|n.|申報單
⚖️|weigh|v.|秤重
💰|postage|n.|郵資
🔍|tracking|n.|追蹤（包裹）
#️⃣|number|n.|號碼
📬|mailbox|n.|信箱
📭|PO box|n.|郵政信箱
🚚|deliver|v.|寄送
🏠|delivery|n.|投遞；送貨
📝|signature|n.|簽名
🪪|ID|n.|身分證明
📦|box|n.|箱子
🎞️|tape|n.|膠帶
🫧|bubble wrap|n.|氣泡紙
💔|fragile|adj.|易碎的
⏳|delay|n.|延誤
↩️|return|v.|退回
📩|collect|v.|領取
"""),
    ("chemist", "au", "藥局與藥妝", "💊", "去藥局（chemist）買藥、買生活用品會用到的字", """
💊|tablet|n.|藥錠
💊|capsule|n.|膠囊
🧴|cream|n.|乳霜；藥膏
🩹|bandage|n.|繃帶
🩹|plaster|n.|OK 繃（澳洲、英國說法）
🌡️|thermometer|n.|溫度計
🤧|cold|n.|感冒
🤒|fever|n.|發燒
😷|cough|n.|咳嗽
🤕|headache|n.|頭痛
🤢|nausea|n.|噁心
🌼|allergy|n.|過敏
😴|drowsy|adj.|想睡的
💉|vaccine|n.|疫苗
🧾|prescription|n.|處方
🧑‍⚕️|pharmacist|n.|藥劑師
⏱️|dose|n.|劑量
🍽️|meal|n.|一餐
🧴|sunscreen|n.|防曬乳
🦟|repellent|n.|防蚊液
🧴|lotion|n.|乳液
🪥|toothpaste|n.|牙膏
🧻|tissue|n.|面紙
💧|eye drops|n.|眼藥水
🩸|blood pressure|n.|血壓
🍬|lozenge|n.|喉糖
🌡️|painkiller|n.|止痛藥
🔥|burn|n.|燒燙傷
🐝|sting|n.|叮咬
📦|pack|n.|一盒；一包
"""),
    ("office", "au", "辦公室與行政工作", "💼", "在辦公室、接待櫃檯、行政工作會用到的字", """
💼|office|n.|辦公室
🖥️|computer|n.|電腦
🖨️|printer|n.|印表機
📠|scan|v.|掃描
📧|email|n.|電子郵件
📎|attachment|n.|附件
📅|meeting|n.|會議
🗓️|calendar|n.|行事曆
☎️|call|n.|電話
📝|note|n.|筆記；便條
📂|file|n.|檔案
🗄️|folder|n.|資料夾
🔐|login|n.|登入帳號
🔑|access|n.|權限
📊|report|n.|報告
📋|task|n.|任務
⏰|deadline|n.|截止期限
👥|team|n.|團隊
🧑‍💼|manager|n.|主管；經理
🤝|client|n.|客戶
🛎️|reception|n.|接待櫃檯
📦|supplies|n.|辦公用品
🖊️|pen|n.|原子筆
📄|paper|n.|紙
☕|kitchen|n.|茶水間
🪪|badge|n.|識別證
🏢|floor|n.|樓層
🔄|update|n.|最新消息；更新
✅|approve|v.|核准
🕘|roster|n.|班表（澳洲說法）
"""),
    ("market", "au", "市集與農夫市集", "🧺", "逛週末市集、農夫市集會用到的字", """
🧺|market|n.|市集
🌽|farmers market|n.|農夫市集
⛺|stall|n.|攤位
🍓|fresh|adj.|新鮮的
🍎|fruit|n.|水果
🥬|vegetables|n.|蔬菜
🍯|honey|n.|蜂蜜
🍞|bread|n.|麵包
🧀|cheese|n.|起司
🌱|organic|adj.|有機的
🏡|local|adj.|本地的
🏷️|price|n.|價格
💲|bargain|n.|划算的東西
⚖️|kilo|n.|公斤
🧾|per|prep.|每（per kilo＝每公斤）
👜|bag|n.|袋子
💵|cash|n.|現金
💳|card|n.|卡片
🍳|sample|n.|試吃品
🎨|handmade|adj.|手工的
🕯️|candle|n.|蠟燭
💍|jewelry|n.|首飾（澳洲拼成 jewellery）
👕|second-hand|adj.|二手的
🎶|busker|n.|街頭藝人
☕|food truck|n.|餐車
🌞|Saturday|n.|星期六
⏰|early|adj.|早的
🌧️|cancelled|adj.|取消的
🌸|flowers|n.|花
🫙|jar|n.|罐子
"""),
    ("wildlife", "au", "澳洲動物與大自然", "🦘", "在澳洲看動物、去國家公園、注意安全會用到的字", """
🦘|kangaroo|n.|袋鼠
🐨|koala|n.|無尾熊
🦘|wallaby|n.|小袋鼠
🦔|echidna|n.|針鼴
🦆|platypus|n.|鴨嘴獸
🐦|cockatoo|n.|鳳頭鸚鵡
🦜|parrot|n.|鸚鵡
🦅|eagle|n.|老鷹
🐍|snake|n.|蛇
🦎|lizard|n.|蜥蜴
🕷️|spider|n.|蜘蛛
🐊|crocodile|n.|鱷魚
🦈|shark|n.|鯊魚
🐋|whale|n.|鯨魚
🐬|dolphin|n.|海豚
🐢|turtle|n.|海龜
🪸|reef|n.|珊瑚礁
🌳|gum tree|n.|尤加利樹（澳洲說法）
🌲|forest|n.|森林
🏜️|desert|n.|沙漠
⛰️|cliff|n.|懸崖
🌊|waterfall|n.|瀑布
🔥|bushfire|n.|叢林大火
🚫|feed|v.|餵食
📷|photo|n.|照片
🔭|wildlife|n.|野生動物
🦺|ranger|n.|巡山員
🪧|sign|n.|告示牌
☠️|venomous|adj.|有毒的（咬人會中毒）
🏥|bite|n.|咬傷
"""),
    ("laundromat", "au", "洗衣與自助洗衣店", "🧺", "在家洗衣服、去自助洗衣店（laundromat）會用到的字", """
🧺|laundromat|n.|自助洗衣店
🌀|washing machine|n.|洗衣機
🔥|dryer|n.|烘衣機
🧴|detergent|n.|洗衣精
🌸|fabric softener|n.|衣物柔軟精
🪙|coin|n.|硬幣
🧺|basket|n.|洗衣籃
👕|load|n.|一次洗的量
🌡️|cold wash|n.|冷水洗
♨️|hot wash|n.|熱水洗
⏱️|cycle|n.|洗衣程序
🧦|sock|n.|襪子
👖|jeans|n.|牛仔褲
🛏️|sheets|n.|床單
👚|delicate|adj.|易損的；精緻的
🎨|colour|n.|顏色（澳洲拼法）
⚪|whites|n.|白色衣物
🧼|stain|n.|污漬
🔁|spin|v.|脫水
👔|iron|v.|燙衣服
🪢|clothesline|n.|曬衣繩
📎|peg|n.|曬衣夾（澳洲說法）
🌞|dry|v.|晾乾；弄乾
💧|wet|adj.|濕的
👕|shrink|v.|縮水
🧹|lint|n.|棉絮
📏|fold|v.|摺
🫧|bubbles|n.|泡泡
🚫|bleach|n.|漂白劑
⏰|finished|adj.|完成的
"""),
    ("dentist", "au", "牙醫診所", "🦷", "看牙醫、洗牙、補牙時會聽到和用到的字", """
🦷|dentist|n.|牙醫
😖|toothache|n.|牙痛
🦷|tooth|n.|牙齒
🦷|teeth|n.|牙齒（複數）
🩸|gum|n.|牙齦
🕳️|cavity|n.|蛀牙的洞
🔧|filling|n.|補牙；填補物
🧼|clean|n.|洗牙（口語）
🪥|toothbrush|n.|牙刷
🧴|toothpaste|n.|牙膏
🧵|floss|v.|用牙線清潔
📸|x-ray|n.|X 光片
💉|injection|n.|注射；打針
😶|numb|adj.|麻麻的、沒感覺
🦷|wisdom tooth|n.|智齒
🔨|crown|n.|牙套（假牙冠）
🦷|root canal|n.|根管治療
🗑️|extraction|n.|拔牙
🫦|rinse|v.|漱口
👄|mouth|n.|嘴巴
😬|bite|v.|咬
❄️|sensitive|adj.|敏感的（冰的會痠）
🩹|bleed|v.|流血
💊|painkiller|n.|止痛藥
🔍|check-up|n.|檢查
📅|appointment|n.|預約
💰|quote|n.|報價
🧾|insurance|n.|保險
🧑‍⚕️|receptionist|n.|櫃檯人員
🪑|chair|n.|椅子（診療椅）
"""),
    ("fastfood", "au", "速食店打工", "🍔", "在漢堡店、炸雞店打工時，點餐、出餐、清潔會用到的字", """
🍔|burger|n.|漢堡
🍟|chips|n.|薯條（澳洲說法）
🍗|nuggets|n.|雞塊
🥤|drink|n.|飲料
🧊|ice|n.|冰塊
🥫|sauce|n.|醬料
🧂|salt|n.|鹽
🍳|grill|n.|烤盤
🛢️|fryer|n.|炸鍋
🚗|drive-through|n.|得來速
🧾|order|n.|訂單；點餐
🔔|counter|n.|櫃檯
💳|till|n.|收銀機
🎒|takeaway|n.|外帶
🍽️|dine-in|adj.|內用的
🥡|tray|n.|托盤
🧤|gloves|n.|手套
🧢|cap|n.|帽子
👕|uniform|n.|制服
🧽|mop|v.|拖地
🗑️|bin|n.|垃圾桶
🧽|sponge|n.|海綿
⏱️|rush|n.|尖峰時段
👨‍🍳|crew|n.|員工（工作團隊）
🧑‍💼|supervisor|n.|領班；主管
🌙|close|v.|打烊；做關店工作
📋|roster|n.|班表
🔥|hot|adj.|燙的
🥶|freezer|n.|冷凍庫
🍦|sundae|n.|聖代
"""),
    ("pub", "au", "酒吧與小酒館", "🍺", "在澳洲 pub 點酒、看球、聚會時會用到的字", """
🍺|beer|n.|啤酒
🍷|wine|n.|葡萄酒
🍏|cider|n.|蘋果酒
🥤|soft drink|n.|汽水（無酒精飲料）
🚰|tap|n.|（啤酒）生啤酒頭；水龍頭
🍾|bottle|n.|瓶子
🥫|can|n.|罐子
🧑‍🍳|bartender|n.|酒保
🪪|ID|n.|身分證件
🚪|bouncer|n.|酒吧門口的保全
🔁|round|n.|（請大家喝的）一輪
🙋|shout|n.|請客（澳洲口語）
🪑|stool|n.|高腳凳
🍽️|bistro|n.|（pub 裡的）餐廳區
🧾|tab|n.|記帳（最後一起付）
🧊|ice|n.|冰塊
🍋|lemon|n.|檸檬
🥜|peanuts|n.|花生
📺|screen|n.|螢幕
🏉|match|n.|比賽
🎤|trivia|n.|益智問答（trivia night）
🎶|band|n.|樂團
💃|dance|v.|跳舞
🚕|taxi|n.|計程車
🥴|drunk|adj.|喝醉的
💧|water|n.|水
🕐|closing time|n.|打烊時間
🚫|underage|adj.|未成年的
🧥|cloakroom|n.|衣帽間
🍟|wedges|n.|楔形馬鈴薯塊
"""),
    ("classroom", "au", "語言學校教室", "🏫", "在澳洲上英文課、語言學校上課時會用到的字", """
📚|textbook|n.|課本
📓|notebook|n.|筆記本
✏️|pencil|n.|鉛筆
🖊️|pen|n.|原子筆
🧑‍🏫|teacher|n.|老師
🧑‍🎓|classmate|n.|同學
📝|homework|n.|回家作業
🗓️|timetable|n.|課表
⏰|break|n.|下課休息時間
📋|attendance|n.|出席
🧪|exam|n.|考試
✅|answer|n.|答案
❓|question|n.|問題
🗣️|discussion|n.|討論
👥|group|n.|小組
🧑‍🤝‍🧑|partner|n.|搭檔
📖|dictionary|n.|字典
🖥️|board|n.|黑板；白板
🖍️|marker|n.|白板筆
📄|handout|n.|講義
📊|level|n.|程度；級數
📈|progress|n.|進步
🎓|certificate|n.|證書
🧾|course|n.|課程
💬|presentation|n.|上台報告
🤔|meaning|n.|意思
🔤|spelling|n.|拼字
🗒️|vocabulary|n.|單字
👂|listening|n.|聽力
🔁|repeat|v.|重複；再說一次
"""),
    ("servo", "au", "加油站（servo）", "⛽", "澳洲人叫加油站 servo，加油、付錢、買零食都會用到", """
⛽|petrol|n.|汽油
🛢️|diesel|n.|柴油
🚗|tank|n.|油箱
🔢|pump|n.|加油機
💧|fuel|n.|燃料
🧾|receipt|n.|收據
💳|card|n.|卡片；信用卡
🏪|counter|n.|櫃檯
🧽|window|n.|車窗；窗戶
🪣|bucket|n.|水桶
🌬️|air|n.|空氣（輪胎打氣）
🛞|tyre|n.|輪胎
📏|pressure|n.|壓力；胎壓
🛢|oil|n.|機油
💦|water|n.|水
🧊|ice|n.|冰塊
🥤|drink|n.|飲料
🍫|snack|n.|零食
🥧|pie|n.|派（肉派）
☕|coffee|n.|咖啡
🗺️|map|n.|地圖
🚻|toilet|n.|廁所
🔑|key|n.|鑰匙
🅿️|parking|n.|停車
🚙|car|n.|汽車
📍|location|n.|地點
💲|price|n.|價格
📉|discount|n.|折扣
🕛|open|adj.|營業中
🌙|overnight|adj.|整夜的
"""),
    ("library", "au", "圖書館", "📚", "澳洲的公共圖書館免費辦證，可以借書、上網、參加英文會話角", """
📚|book|n.|書
💳|membership|n.|會員資格
🪪|card|n.|借書證；卡片
🔁|return|v.|歸還
📅|due|adj.|到期的
💰|fine|n.|罰款
🔖|loan|n.|借出；借閱
⏳|renew|v.|續借
📋|reserve|v.|預約
🗄️|shelf|n.|書架
🔤|title|n.|書名
✍️|author|n.|作者
📰|newspaper|n.|報紙
📖|magazine|n.|雜誌
💻|computer|n.|電腦
🖨️|printer|n.|印表機
📠|scanner|n.|掃描器
📶|wifi|n.|無線網路
🔇|quiet|adj.|安靜的
🧑‍💼|librarian|n.|圖書館員
👶|children|n.|小孩
🎧|headphones|n.|耳機
🗣️|conversation|n.|對話；會話
👥|volunteer|n.|志工
🗓️|event|n.|活動
🧾|form|n.|表格
🆔|identification|n.|身分證明
🏠|address|n.|地址
🔑|locker|n.|置物櫃
🪑|desk|n.|書桌
"""),
    ("cinema", "au", "電影院", "🎬", "在澳洲看電影：買票、選位子、買爆米花", """
🎬|movie|n.|電影
🎟️|ticket|n.|票
🕖|session|n.|場次
💺|seat|n.|座位
🧾|booking|n.|訂位
🍿|popcorn|n.|爆米花
🥤|soft drink|n.|汽水
🧃|combo|n.|套餐
🍫|chocolate|n.|巧克力
🖥️|screen|n.|銀幕
🔊|sound|n.|聲音；音效
🕶️|glasses|n.|眼鏡（3D 眼鏡）
🧒|child|n.|小孩
🎓|student|n.|學生
💸|discount|n.|折扣
🗓️|Tuesday|n.|星期二
⏰|start|v.|開始
⌛|trailer|n.|預告片
🚪|exit|n.|出口
🚻|toilet|n.|廁所
📵|phone|n.|手機
🤫|quiet|adj.|安靜的
🎭|drama|n.|劇情片
😂|comedy|n.|喜劇
😱|horror|n.|恐怖片
🎞️|subtitle|n.|字幕
🌟|review|n.|評論
⭐|rating|n.|分級；評分
🧥|cold|adj.|冷的
👫|friend|n.|朋友
"""),
    ("mechanic", "au", "修車廠", "🔧", "車子出問題：保養、換輪胎、問報價", """
🔧|mechanic|n.|技師、修車師傅
🏚️|garage|n.|修車廠；車庫
⚙️|engine|n.|引擎
🔋|battery|n.|電瓶、電池
🛑|brake|n.|煞車
🛢️|oil|n.|機油
🛞|tire|n.|輪胎（澳洲拼 tyre）
🎡|wheel|n.|車輪
🧽|filter|n.|濾網、濾清器
🧾|quote|n.|報價
📄|invoice|n.|帳單、發票
🛡️|warranty|n.|保固
📯|horn|n.|喇叭
💡|headlight|n.|大燈
🌧️|wiper|n.|雨刷
🦶|clutch|n.|離合器
🔀|gear|n.|檔位
💨|exhaust|n.|排氣管
💧|leak|n.|漏（油、水）
🔩|bolt|n.|螺栓
🪛|screwdriver|n.|螺絲起子
🟤|rust|n.|鏽
🚗|dent|n.|凹痕
✏️|scratch|n.|刮痕
🔍|inspection|n.|檢查
🚚|tow|v.|拖吊
🧳|spare|adj.|備用的
🎚️|pressure|n.|壓力；胎壓
🧊|coolant|n.|冷卻液
➰|belt|n.|皮帶
"""),
    ("bushwalk", "au", "國家公園健行", "🥾", "去國家公園走步道：路線、裝備、安全、野生動物", """
🥾|boots|n.|登山鞋
🎒|backpack|n.|背包
🗺️|map|n.|地圖
🧭|compass|n.|指南針
🛤️|track|n.|步道（澳洲常說 walking track）
⛰️|summit|n.|山頂
🌄|lookout|n.|觀景台
💧|waterfall|n.|瀑布
🏞️|valley|n.|山谷
🪨|cliff|n.|懸崖
🌳|forest|n.|森林
🌿|fern|n.|蕨類
🐍|snake|n.|蛇
🕷️|spider|n.|蜘蛛
🦟|insect|n.|昆蟲
🩸|leech|n.|水蛭
🧴|sunscreen|n.|防曬乳
🧢|hat|n.|帽子
🚰|water|n.|水
🍫|snack|n.|點心、零食
🩹|bandage|n.|繃帶
📱|reception|n.|手機訊號（澳洲常說 no reception）
🔦|torch|n.|手電筒（澳洲、英國說法）
⏱️|distance|n.|距離
📈|steep|adj.|陡的
🪜|step|n.|階梯
🚧|closed|adj.|封閉的
🔥|bushfire|n.|森林大火
🧑‍🚒|ranger|n.|國家公園管理員
🏕️|campsite|n.|營地
"""),
    ("kitchenhand", "au", "餐廳廚房打工", "🍳", "在餐廳廚房當幫手：備料、洗碗、聽廚師指令", """
🧑‍🍳|chef|n.|主廚
🔪|knife|n.|刀子
🪵|board|n.|砧板（chopping board）
🥕|chop|v.|切塊、剁
🧅|peel|v.|削皮、剝皮
🥄|ladle|n.|湯勺
🍳|pan|n.|平底鍋
🫕|pot|n.|鍋子
🔥|stove|n.|爐子
♨️|oven|n.|烤箱
🧊|freezer|n.|冷凍庫
❄️|fridge|n.|冰箱
🍽️|plate|n.|盤子
🧽|dishwasher|n.|洗碗機；洗碗工
🧴|detergent|n.|清潔劑
🧤|gloves|n.|手套
👕|apron|n.|圍裙
🧂|salt|n.|鹽
🫒|oil|n.|油
🧈|butter|n.|奶油
🥩|meat|n.|肉
🐟|fish|n.|魚
🥬|vegetable|n.|蔬菜
🍲|sauce|n.|醬汁
🧾|order|n.|點單
🔔|ready|adj.|準備好的
⏲️|timer|n.|計時器
🗑️|bin|n.|垃圾桶（澳洲說法）
⚠️|slippery|adj.|滑的
🔥|burn|v.|燙傷；燒焦
"""),
    ("vineyard", "au", "葡萄園打工", "🍇", "葡萄園採收、修剪：工具、天氣、按件計酬", """
🍇|grape|n.|葡萄
🌿|vine|n.|葡萄藤
🍷|winery|n.|酒莊
✂️|secateurs|n.|修枝剪（澳洲、英國說法）
🪣|bucket|n.|水桶
📦|bin|n.|大採收箱
🧺|basket|n.|籃子
🚜|tractor|n.|拖拉機
🌾|row|n.|一排（葡萄樹的行）
🪵|post|n.|樁子
🧵|wire|n.|鐵線
🌱|prune|v.|修剪
🤲|pick|v.|採摘
🍃|leaf|n.|葉子
🌞|harvest|n.|採收；採收期
⏰|shift|n.|班
💵|rate|n.|費率、工資標準
📏|piece|n.|按件（piece rate 按件計酬）
🧢|hat|n.|帽子
🕶️|sunglasses|n.|太陽眼鏡
🧤|gloves|n.|手套
🥵|heat|n.|炎熱
💧|hydrated|adj.|有補充水分的
🐝|bee|n.|蜜蜂
🕷️|spider|n.|蜘蛛
🩹|cut|n.|割傷
🧑‍🌾|supervisor|n.|領班、主管
🚐|ute|n.|小貨卡（澳洲說法）
☕|break|n.|休息時間
🍂|season|n.|季節；產季
"""),
    ("packingshed", "au", "包裝廠打工", "📦", "水果包裝廠：輸送帶、分級、裝箱、安全規定", """
🏭|shed|n.|包裝廠、棚子
➰|conveyor|n.|輸送帶
🍎|apple|n.|蘋果
🥭|mango|n.|芒果
🍊|orange|n.|柳丁、橘子
🔎|sort|v.|分類、挑選
🏷️|grade|n.|等級
📦|carton|n.|紙箱
🧻|tray|n.|托盤
🪵|pallet|n.|棧板
🏗️|forklift|n.|堆高機
🦺|vest|n.|反光背心
🥽|goggles|n.|護目鏡
👂|earplugs|n.|耳塞
🧤|gloves|n.|手套
🥾|boots|n.|工作靴
⚖️|weigh|v.|秤重
🏷️|label|n.|標籤
📟|scanner|n.|掃描器
🚛|truck|n.|卡車
❄️|storage|n.|倉儲、存放
⏱️|overtime|n.|加班
☕|break|n.|休息時間
🔔|siren|n.|警報、上下班鈴聲
🧹|sweep|v.|掃地
⚠️|hazard|n.|危險、危害
🩹|injury|n.|受傷
📋|induction|n.|新人安全講習
🧑‍💼|supervisor|n.|主管、領班
💵|wage|n.|薪水
"""),
    ("hairsalon", "au", "理髮院、美髮店", "💇", "剪頭髮、染髮、跟設計師溝通想要的髮型", """
💇|haircut|n.|剪頭髮
✂️|scissors|n.|剪刀
🪒|razor|n.|剃刀
🔌|clippers|n.|電動推剪
🪮|comb|n.|梳子
🖌️|brush|n.|刷子；梳子
🚿|wash|v.|洗
🧴|shampoo|n.|洗髮精
🧴|conditioner|n.|潤髮乳
💨|dryer|n.|吹風機
🎨|dye|v.|染
🌈|colour|n.|顏色（澳洲、英國拼法）
✨|highlights|n.|挑染
📏|length|n.|長度
⬇️|short|adj.|短的
⬆️|long|adj.|長的
➖|fringe|n.|瀏海（澳洲、英國說法）
↔️|layers|n.|層次
🧔|beard|n.|鬍子
👨|moustache|n.|小鬍子（澳洲、英國拼法）
🪞|mirror|n.|鏡子
📸|photo|n.|照片
💺|chair|n.|椅子
📅|appointment|n.|預約
🚶|walk|v.|走（walk-in 不用預約）
🧑‍🎨|stylist|n.|設計師
💈|barber|n.|男士理髮師
🌀|curly|adj.|捲的
➰|straight|adj.|直的
💵|tip|n.|小費
"""),
    ("opshop", "au", "二手慈善商店", "🛍️", "逛二手店、捐東西、在 op shop 當志工", """
🛍️|op shop|n.|二手慈善商店（澳洲說法）
🎁|donation|n.|捐贈品
🤲|donate|v.|捐贈
🙋|volunteer|n.|志工
👕|second-hand|adj.|二手的
🏷️|price tag|n.|價格標籤
🧥|coat hanger|n.|衣架
👗|rack|n.|衣架（一整排的）
📚|bookshelf|n.|書架
🍽️|crockery|n.|碗盤
🖼️|frame|n.|相框
🧸|toy|n.|玩具
👟|pre-loved|adj.|別人用過的（委婉說法）
🧶|knit|v.|編織
🔖|bargain|n.|便宜貨、划算的東西
💰|cash only|phr.|只收現金
🧹|sort|v.|分類整理
🗑️|rag|n.|破布、抹布
🧾|receipt|n.|收據
🏪|charity|n.|慈善機構
"""),
    ("computer", "home", "電腦與手機", "💻", "用電腦、手機：密碼、檔案、上網、出問題", """
💻|laptop|n.|筆記型電腦
🔌|charger|n.|充電器
🔋|battery|n.|電池
📶|signal|n.|訊號
🔑|password|n.|密碼
👤|account|n.|帳號
📧|email|n.|電子郵件
📎|attachment|n.|附件
💾|file|n.|檔案
📁|folder|n.|資料夾
⬇️|download|v.|下載
⬆️|upload|v.|上傳
🔄|update|n.|更新
🖨️|printer|n.|印表機
🖱️|mouse|n.|滑鼠
⌨️|keyboard|n.|鍵盤
🖥️|screen|n.|螢幕
🔊|speaker|n.|喇叭
🎧|headphones|n.|耳機
📷|camera|n.|相機；鏡頭
🔍|search|v.|搜尋
🌐|website|n.|網站
🔗|link|n.|連結
🧩|app|n.|應用程式
🐛|virus|n.|病毒
🛡️|backup|n.|備份
🔒|lock|v.|鎖住
↩️|restart|v.|重新開機
🧹|delete|v.|刪除
📋|copy|v.|複製
"""),
    ("skiresort", "au", "滑雪場打工", "🎿", "澳洲雪季（6–9 月）在雪場工作：租借、纜車、天氣、安全", """
🎿|ski|n.|滑雪板；v. 滑雪
🏂|snowboard|n.|單板滑雪板
🥾|boot|n.|靴子（雪靴）
🪖|helmet|n.|安全帽
🥽|goggles|n.|護目鏡
🧤|glove|n.|手套
🚡|lift|n.|纜車（滑雪場的升降椅）
🎫|pass|n.|通行證；季票
⛷️|slope|n.|斜坡；雪道
🟢|beginner|n.|初學者
🏔️|summit|n.|山頂
❄️|snow|n.|雪
🌨️|blizzard|n.|暴風雪
🌫️|visibility|n.|能見度
🧊|icy|adj.|結冰的；很滑的
🌡️|freezing|adj.|極冷的
🏷️|rental|n.|租借
📏|size|n.|尺寸
🔧|adjust|v.|調整
🧑‍🏫|instructor|n.|教練
📚|lesson|n.|課程
⛑️|patrol|n.|巡邏隊（雪場救護隊）
🚑|injury|n.|受傷
🦵|knee|n.|膝蓋
🛑|closed|adj.|關閉的
🗺️|trail|n.|路線；雪道
🛖|lodge|n.|山屋；度假小屋
🔥|fireplace|n.|壁爐
🛏️|accommodation|n.|住宿
🚌|shuttle|n.|接駁車
🕒|shift|n.|班
🧥|uniform|n.|制服
"""),
    ("christmas", "au", "澳洲的聖誕節與新年", "🎄", "夏天的聖誕節：烤肉、海灘、禮物、Boxing Day 特價、跨年煙火", """
🎄|Christmas|n.|聖誕節
🎅|Santa|n.|聖誕老人
🎁|present|n.|禮物
🎀|wrap|v.|包裝（禮物）
🧦|stocking|n.|聖誕襪
🌟|decoration|n.|裝飾
💡|lights|n.|燈飾
🍖|ham|n.|火腿
🦐|prawn|n.|蝦子
🥧|pudding|n.|布丁
🍰|pavlova|n.|帕芙洛娃蛋白蛋糕
🍷|toast|n.|敬酒；乾杯
🎶|carol|n.|聖誕頌歌
🕯️|candle|n.|蠟燭
⛪|church|n.|教堂
👨‍👩‍👧|relatives|n.|親戚
🏖️|holiday|n.|假期
☀️|heatwave|n.|熱浪
🏏|cricket|n.|板球
🛍️|sale|n.|特價
🏷️|discount|n.|折扣
🧾|receipt|n.|收據
🎆|fireworks|n.|煙火
🕛|midnight|n.|午夜
📅|countdown|n.|倒數
🎉|celebrate|v.|慶祝
🥂|cheers|interj.|乾杯；謝啦
🙏|grateful|adj.|感激的
📝|resolution|n.|新年新希望
🚧|crowd|n.|人群
"""),
    ("pool", "au", "游泳池與海邊安全", "🏊", "公共游泳池、救生員、防曬：澳洲夏天一定會用到", """
🏊|swim|v.|游泳
🏊|pool|n.|游泳池
🛟|lifeguard|n.|救生員
🎽|lane|n.|水道
🌊|deep|adj.|深的
🚸|shallow|adj.|淺的
🤿|goggles|n.|蛙鏡
🧢|cap|n.|泳帽
🩱|swimsuit|n.|泳衣
🏖️|towel|n.|毛巾
🚿|shower|n.|淋浴
🔐|locker|n.|置物櫃
🧴|sunscreen|n.|防曬乳
🕶️|sunglasses|n.|太陽眼鏡
☂️|shade|n.|陰涼處
🌡️|sunburn|n.|曬傷
💧|thirsty|adj.|口渴的
🚩|flag|n.|旗子
⚠️|warning|n.|警告
🌀|current|n.|水流；海流
🌊|wave|n.|浪
🪼|jellyfish|n.|水母
🦈|shark|n.|鯊魚
🆘|rescue|v.|救援
📣|whistle|n.|哨子
🫁|breathe|v.|呼吸
🦵|kick|v.|踢水
🧒|float|v.|漂浮
🏃|slippery|adj.|滑的
🤽|dive|v.|跳水；潛水
"""),
    ("bakery", "jobs", "麵包店打工", "🥐", "澳洲街角麵包店：早班、烤箱、肉派和香腸卷", """
🍞|bread|n.|麵包
🥖|loaf|n.|一條（麵包）
🥐|croissant|n.|可頌
🥧|pie|n.|派
🌭|sausage roll|n.|香腸卷
🍰|cake|n.|蛋糕
🧁|muffin|n.|瑪芬
🍪|biscuit|n.|餅乾
🌾|flour|n.|麵粉
🧂|salt|n.|鹽
🧈|butter|n.|奶油
🥚|egg|n.|蛋
🍬|sugar|n.|糖
🫓|dough|n.|麵團
🌀|knead|v.|揉（麵團）
⏲️|timer|n.|計時器
🔥|oven|n.|烤箱
🧤|oven mitt|n.|隔熱手套
🍳|tray|n.|烤盤
🔪|slice|v.|切片
🎂|icing|n.|糖霜
🗑️|leftover|n.|剩下的東西
🥶|freezer|n.|冷凍庫
📦|display|n.|展示櫃
🛍️|paper bag|n.|紙袋
🏷️|label|n.|標籤
⚠️|allergy|n.|過敏
🥜|nut|n.|堅果
🌱|gluten-free|adj.|無麩質的
🌅|early shift|n.|早班
"""),
    ("hardware", "living", "五金行（Bunnings）", "🔨", "澳洲人週末最愛逛的五金量販店：工具、園藝、DIY", """
🔨|hammer|n.|鐵鎚
🪛|screwdriver|n.|螺絲起子
🔩|screw|n.|螺絲
📌|nail|n.|釘子
🔧|spanner|n.|扳手
🪚|saw|n.|鋸子
🔌|drill|n.|電鑽
📏|tape measure|n.|捲尺
🎨|paint|n.|油漆
🖌️|paintbrush|n.|油漆刷
🧤|gloves|n.|手套
🥽|safety glasses|n.|護目鏡
🪜|ladder|n.|梯子
🧵|rope|n.|繩子
🩹|tape|n.|膠帶
🧴|glue|n.|膠水
💡|light bulb|n.|燈泡
🔋|battery|n.|電池
🔌|extension cord|n.|延長線
🌱|seeds|n.|種子
🪴|pot|n.|花盆
🌿|soil|n.|土壤
🚿|hose|n.|水管
🪣|bucket|n.|水桶
🛒|trolley|n.|手推車
🌭|sausage sizzle|n.|（店門口的）烤香腸攤
🧾|receipt|n.|收據
🔁|refund|n.|退款
📍|aisle|n.|走道
🙋|team member|n.|（店裡的）店員
"""),
    ("hospital", "au", "醫院急診", "🏥", "在澳洲半夜受傷或急病去醫院急診（ED）會用到的字", """
🚑|ambulance|n.|救護車
🏥|emergency department|n.|急診室（ED）
🧑‍⚕️|triage nurse|n.|檢傷護理師
⏳|waiting room|n.|候診室
🩺|doctor|n.|醫生
📋|Medicare card|n.|澳洲健保卡
🛂|travel insurance|n.|旅遊保險
🩹|bandage|n.|繃帶
🧵|stitches|n.|縫針
🦴|fracture|n.|骨折
🩼|crutches|n.|拐杖
🩻|X-ray|n.|X 光
🧪|blood test|n.|驗血
💉|injection|n.|打針
💧|drip|n.|點滴
🌡️|fever|n.|發燒
🤢|nauseous|adj.|想吐的
😵|dizzy|adj.|頭暈的
🫁|breathe|v.|呼吸
🩸|bleed|v.|流血
🔥|burn|n.|燙傷
🦵|sprain|n.|扭傷
🤧|allergy|n.|過敏
💊|painkiller|n.|止痛藥
📝|discharge|v.|出院
🛏️|admit|v.|讓（病人）住院
⚕️|specialist|n.|專科醫生
🔢|pain scale|n.|疼痛分數（0～10）
📞|emergency contact|n.|緊急聯絡人
🧾|bill|n.|帳單
"""),
    ("festival", "au", "音樂節與大型活動", "🎪", "去音樂節、市集、跨年煙火等大型活動會用到的字", """
🎪|festival|n.|節慶；音樂節
🎫|ticket|n.|門票
📲|e-ticket|n.|電子票
🪪|wristband|n.|手環（入場憑證）
🚪|entry|n.|入口；入場
🧍|queue|n./v.|排隊（的隊伍）
🎤|stage|n.|舞台
🎸|band|n.|樂團
🗓️|line-up|n.|演出陣容
🌟|headliner|n.|壓軸大牌
👥|crowd|n.|人群
🍔|food truck|n.|餐車
💧|water station|n.|飲水站
🚻|portaloo|n.|流動廁所（澳洲口語）
🧴|sunscreen|n.|防曬乳
🧥|cloakroom|n.|寄物處
🔒|locker|n.|置物櫃
👮|security|n.|保全；安檢
🚫|prohibited|adj.|禁止的
🪪|ID|n.|身分證件
⛑️|first aid|n.|急救（站）
🗺️|site map|n.|場地地圖
📍|meeting point|n.|集合點
🎶|set|n.|（一場）演出
🔁|encore|n.|安可
🙋|volunteer|n./v.|志工；當志工
🚌|shuttle bus|n.|接駁車
⏰|sold out|adj.|賣完的
🌧️|rain or shine|phr.|不論晴雨
🎉|atmosphere|n.|氣氛
"""),
    ("moving", "home", "搬家", "📦", "換租屋處、找搬家公司、退租搬走會用到的字", """
📦|move house|phr.|搬家
🚚|removalist|n.|搬家公司（澳洲說法）
🚐|van|n.|廂型車
📦|cardboard box|n.|紙箱
🧻|bubble wrap|n.|氣泡紙
🎞️|packing tape|n.|封箱膠帶
🖊️|label|n./v.|標籤；貼標籤
🥂|fragile|adj.|易碎的
📋|inventory|n.|物品清單
🛋️|furniture|n.|家具
🪛|disassemble|v.|拆開（家具）
🔧|assemble|v.|組裝
🛏️|mattress|n.|床墊
🧺|pack|v.|打包
📤|unpack|v.|拆箱整理
🗑️|get rid of|phr.|丟掉、處理掉
🛍️|garage sale|n.|車庫拍賣
🏷️|Facebook Marketplace|n.|臉書二手市集
🔑|hand back the keys|phr.|交還鑰匙
🧹|end-of-lease clean|n.|退租清潔
🏠|new place|n.|新住處
📮|change of address|n.|地址變更
✉️|mail redirection|n.|郵件轉寄
⚡|connect|v.|接通（水電、網路）
🔌|disconnect|v.|停掉（水電）
🧾|quote|n.|報價
⏱️|hourly rate|n.|按小時計費
🏋️|heavy|adj.|重的
🙋|give someone a hand|phr.|幫某人一把
🚪|doorway|n.|門口、門框
🪜|stairs|n.|樓梯
🅿️|loading zone|n.|卸貨區
"""),
    ("surfing", "outdoor", "衝浪課", "🏄", "上衝浪課、租板、看海況會用到的字", """
🏄|surfboard|n.|衝浪板
🧽|foam board|n.|軟板（初學用）
🩱|wetsuit|n.|防寒衣
🦶|leg rope|n.|腳繩（澳洲說法）
🕯️|wax|n./v.|衝浪蠟；上蠟
🌊|wave|n.|浪
🌊|swell|n.|湧浪
📏|wave height|n.|浪高
🌬️|offshore wind|n.|離岸風
💨|onshore wind|n.|向岸風
🌗|tide|n.|潮汐
⬆️|high tide|n.|滿潮
⬇️|low tide|n.|乾潮
⚠️|rip current|n.|離岸流
🚩|flags|n.|（海灘的）紅黃旗
🧑‍🚒|lifeguard|n.|救生員
🏄|paddle|v.|划水
🤸|pop up|phr.|（從趴著）站起來
⚖️|balance|n./v.|平衡
🫧|whitewash|n.|白浪（碎浪後的白色泡沫）
🌀|break|n./v.|浪頭破碎處；破浪
🔁|set|n.|一組（大浪）
🙅|drop in|phr.|搶浪（衝浪大忌）
🌊|wipe out|phr.|摔下浪
🪸|reef|n.|礁石
🏖️|sandbar|n.|沙洲
🧴|zinc|n.|防曬鋅膏
🧑‍🏫|instructor|n.|教練
👥|lesson|n.|課程
🏷️|board hire|n.|租衝浪板
"""),
    ("bbq", "outdoor", "烤肉聚會", "🍖", "澳洲後院烤肉、公園烤肉台會用到的字", """
🔥|barbecue|n./v.|烤肉；烤肉架
🍖|barbie|n.|烤肉（澳洲口語）
🌭|sausage|n.|香腸
🥖|sausage sizzle|n.|香腸麵包（募款烤肉攤）
🍔|patty|n.|漢堡肉排
🥩|steak|n.|牛排
🍤|prawn|n.|蝦子（澳洲說法）
🧅|onion|n.|洋蔥
🍞|bread roll|n.|小餐包
🥗|coleslaw|n.|高麗菜沙拉
🍅|tomato sauce|n.|番茄醬（澳洲說法）
🍯|marinade|n.|醃醬
🍴|tongs|n.|夾子
🍳|hotplate|n.|烤盤
🔥|grill|n./v.|烤架；燒烤
🧴|cooking oil|n.|食用油
🔥|charcoal|n.|木炭
🧯|gas bottle|n.|瓦斯桶
🧊|esky|n.|保冷箱（澳洲說法）
🧊|ice|n.|冰塊
🍺|stubby holder|n.|啤酒罐保冷套
🍾|BYO|adj.|自備酒水
🍽️|bring a plate|phr.|帶一道菜來
🧻|paper towel|n.|廚房紙巾
🪑|camping chair|n.|露營椅
🧢|backyard|n.|後院
🌳|picnic table|n.|野餐桌
🚮|rubbish bin|n.|垃圾桶
🔥|total fire ban|n.|全面禁火令
🦟|insect repellent|n.|防蚊液
"""),
    ("fishing", "outdoor", "釣魚", "🎣", "在澳洲碼頭、海邊、河口釣魚會用到的字", """
🎣|fishing rod|n.|釣竿
🌀|reel|n./v.|捲線器；收線
🧵|fishing line|n.|釣線
🪝|hook|n.|魚鉤
🪱|bait|n.|魚餌
🐟|lure|n.|假餌
⚓|sinker|n.|鉛墜
🔴|float|n.|浮標
🥅|net|n.|網子
🪣|bucket|n.|水桶
🧰|tackle box|n.|釣具箱
🌉|jetty|n.|小碼頭、棧橋（澳洲常用）
🌊|pier|n.|碼頭、突堤
⛴️|wharf|n.|碼頭（停船的地方）
🚤|boat ramp|n.|下水坡道
🦺|life jacket|n.|救生衣
🐠|catch|n./v.|漁獲；抓到
😮|bite|n.|魚咬鉤
🎯|cast|v.|拋竿
🔄|reel in|phr.|收線把魚拉上來
🔓|release|v.|放生
📏|size limit|n.|尺寸限制（太小要放回去）
🔢|bag limit|n.|每人每天可帶走的數量上限
📄|fishing licence|n.|釣魚執照
🐟|snapper|n.|笛鯛（澳洲常見的海魚）
🐟|flathead|n.|牛尾魚（扁頭魚）
🐟|bream|n.|鯛魚
🦑|squid|n.|魷魚
🌗|tide|n.|潮汐
🪨|rock fishing|n.|磯釣（在岩岸釣魚）
"""),
    ("outback", "au", "內陸自駕（outback）", "🏜️", "開車去澳洲內陸、住公路休息站會用到的字", """
🏜️|outback|n.|內陸荒原（澳洲人煙稀少的內陸）
⛽|roadhouse|n.|公路休息站（加油、吃飯、住宿）
🚛|road train|n.|公路列車（拖好幾節車廂的大卡車）
🛣️|highway|n.|公路
🗺️|map|n.|地圖
📶|signal|n.|（手機）訊號
🛰️|satellite phone|n.|衛星電話
💧|water|n.|水
🧴|sunscreen|n.|防曬乳
🪰|fly|n.|蒼蠅
🕸️|fly net|n.|防蠅頭網
🌵|scrub|n.|灌木叢
🔴|red dirt|n.|紅土
🌪️|dust|n.|灰塵
🦘|kangaroo|n.|袋鼠
🐫|camel|n.|駱駝
🐄|cattle station|n.|大型牧牛場
🏞️|gorge|n.|峽谷
🪨|rock|n.|岩石
⭐|stars|n.|星星（夜空）
🌅|sunset|n.|日落
🔥|campfire|n.|營火
🚙|four-wheel drive|n.|四輪驅動車
🛞|spare tyre|n.|備胎
🛢️|fuel|n.|燃料、油
🌡️|heat|n.|炎熱
🚧|dirt road|n.|泥土路
🌊|flood|n.|洪水
🔋|battery|n.|電池
🧭|remote|adj.|偏遠的
🏘️|town|n.|小鎮
🧑‍🌾|local|n.|當地人
"""),
    ("footy", "au", "看球賽（footy）", "🏉", "去球場看澳式足球、橄欖球、板球會用到的字", """
🏉|footy|n.|足球賽（澳洲口語，多指澳式足球或橄欖球）
🏟️|stadium|n.|體育場
🎫|ticket|n.|票
🪑|seat|n.|座位
🚪|gate|n.|入口（幾號門）
🧢|supporter|n.|球迷、支持者
🧣|scarf|n.|圍巾（球隊圍巾）
🎽|jersey|n.|球衣
🏆|grand final|n.|總決賽
📅|fixture|n.|賽程表
🔢|scoreboard|n.|記分板
⏱️|quarter|n.|一節（比賽分四節）
⏸️|half-time|n.|中場休息
🥅|goal|n.|得分、球門
🎯|kick|v./n.|踢
✋|mark|n.|接住高球（澳式足球術語）
👨‍⚖️|umpire|n.|裁判（澳式足球、板球用）
🙌|cheer|v.|歡呼、加油
📣|chant|n./v.|口號；齊聲喊
🔥|rival|n.|對手、死對頭
🏏|cricket|n.|板球
🧺|test match|n.|國際板球對抗賽
🌭|pie|n.|肉派（球場經典小吃）
🍺|beer garden|n.|戶外啤酒區
🚆|match-day train|n.|比賽日加開的火車
📺|replay|n.|重播
🤝|draw|n.|平手
🏅|ladder|n.|積分榜（澳洲說法）
🚫|send off|phr.|（被裁判）罰下場
🎉|win|v.|贏
"""),
]
