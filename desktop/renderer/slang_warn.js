// 本意很普通，但在俚語裡是粗話、歧視字眼，或在某些國家意思完全不同的字。
// 查單字（按住單字的小卡、單字頁）時會顯示「⚠️ 小心歧義」和說明。
// kind：粗話＝別在正式場合說；歧視＝會嚴重冒犯人；容易誤會＝不同國家或語境意思不同
// ok：平常的意思；bad：要小心的意思；use：比較安全的說法（可省略）
export const SLANG = {
  pussy: { kind: '粗話', ok: '小貓咪（兒語，跟 pussycat、puss 一樣）。', bad: '很粗俗地指女性陰部；也用來罵男人「孬種、膽小鬼」。cat 本身很安全，有問題的是 pussy。', use: '說貓咪就用 cat、kitty、kitten。' },
  cock: { kind: '粗話', ok: '公雞；也是 cockpit（駕駛艙）、cocktail 等字的一部分，那些字都正常。', bad: '單獨用時是男性生殖器的粗話。', use: '公雞說 rooster（美、澳）或 cockerel（英）。' },
  dick: { kind: '粗話', ok: '男生名字 Richard 的暱稱（現在很少人這樣叫了）。', bad: '男性生殖器的粗話；也用來罵人「混蛋」：Don\'t be a dick.', use: '叫 Richard 本人時先問他喜歡怎麼被稱呼（Rich、Rick）。' },
  ass: { kind: '粗話', ok: '驢子（較舊的說法，聖經、寓言裡常見）。', bad: '美國指「屁股」（粗）；也罵人「笨蛋」：Don\'t be an ass.', use: '驢子說 donkey；屁股在澳洲、英國說 bum 比較不粗。' },
  balls: { kind: '粗話', ok: '球（複數）。', bad: '俚語指睪丸；He\'s got balls. 是很粗的「他很有種」；Balls! 在英國是「胡說」。', use: '「有膽量」說 He\'s brave／He\'s got guts.' },
  nuts: { kind: '容易誤會', ok: '堅果。', bad: 'He\'s nuts. 是「他瘋了」（口語，不算粗）；nuts 也是睪丸的粗俗說法。', use: '說堅果時加上種類比較清楚：almonds、peanuts。' },
  tit: { kind: '粗話', ok: '山雀（一種小鳥，例如 blue tit 藍山雀）。', bad: '複數 tits 是胸部的粗話；英國、澳洲也用 tit 罵人「笨蛋」。', use: '說胸部用 chest 或 breasts。' },
  beaver: { kind: '粗話', ok: '河狸；也是加拿大的代表動物。', bad: '美國俚語很粗俗地指女性陰部。', use: '講動物時沒問題，只是別拿來開玩笑。' },
  screw: { kind: '粗話', ok: '螺絲；擰緊（screw the lid on）。', bad: '指「上床」（粗）；screw you 是罵人。screw up（搞砸）、I\'m screwed（我完了）則是很常見的口語，但不正式。', use: '正式場合說 I made a mistake／We\'re in trouble.' },
  bang: { kind: '粗話', ok: '砰的一聲；猛敲（bang on the door）；美國的 bangs 是「瀏海」，很正常。', bad: '俚語指「上床」（粗）。', use: '' },
  bone: { kind: '粗話', ok: '骨頭；I have a bone to pick with you.（我有帳要跟你算）是正常說法。', bad: '當動詞指「上床」（粗）；boner 是勃起。', use: '' },
  shag: { kind: '粗話', ok: '長毛地毯（shag carpet）；也是一種水鳥（鸕鶿）。', bad: '英國、澳洲指「上床」（粗）。', use: '' },
  hump: { kind: '粗話', ok: '駱駝的駝峰；路上的減速丘（speed hump）。', bad: '當動詞指動物交配，或粗俗地指人上床。', use: '減速丘照常說 speed hump 沒問題。' },
  lay: { kind: '容易誤會', ok: '放、鋪（lay the table）；下蛋（lay eggs）。', bad: 'get laid 是「上床」（粗）；a good lay 是很冒犯的說法。', use: '' },
  blow: { kind: '容易誤會', ok: '吹、颳風。', bad: 'blow job 是口交的粗話；Blow me! 是罵人。blow up（爆炸、發飆）、blow it（搞砸）則是正常口語。', use: '' },
  suck: { kind: '容易誤會', ok: '吸、吸吮。', bad: 'This sucks.／You suck. 是「很爛、你很爛」，算口語不算很粗，但不禮貌；suck 也跟性有關的粗話連在一起。', use: '比較禮貌：That\'s disappointing／That\'s not great.' },
  jerk: { kind: '粗話', ok: '猛拉、急動（a sudden jerk）。', bad: '名詞是罵人「混蛋」；jerk off 是自慰的粗話。', use: '' },
  prick: { kind: '粗話', ok: '刺、扎（prick your finger）。', bad: '男性生殖器的粗話；也罵人「混蛋」。', use: '' },
  knob: { kind: '粗話', ok: '門把、旋鈕。', bad: '英國、澳洲指男性生殖器，也罵人「白痴」。', use: '門把說 door handle 也可以。' },
  tool: { kind: '容易誤會', ok: '工具。', bad: 'He\'s a tool. 是「他是個蠢蛋、被人利用的人」；也是生殖器的粗話。', use: '' },
  pecker: { kind: '粗話', ok: '會啄的鳥（woodpecker 啄木鳥是正常字）。', bad: '美國俚語指男性生殖器。英國舊說法 keep your pecker up 是「打起精神」，現在少用。', use: '' },
  spunk: { kind: '粗話', ok: '勇氣、活力（較舊的說法）。', bad: '英國、澳洲指精液（粗）；澳洲口語 a spunk 又是「帥哥、正妹」。', use: '說勇氣用 courage、guts。' },
  snatch: { kind: '粗話', ok: '搶、一把抓走（snatch a bag）。', bad: '名詞是女性陰部的粗話。', use: '動詞用法沒問題。' },
  muff: { kind: '粗話', ok: '暖手筒；當動詞是「失手、漏接」（muff a catch，板球、足球常用）。', bad: '名詞俚語是女性陰部的粗話。', use: '' },
  stiff: { kind: '容易誤會', ok: '僵硬的、痠痛的（a stiff neck）。', bad: '名詞俚語指屍體；也跟勃起有關。', use: 'I\'ve got a stiff neck. 照常說沒問題。' },
  horny: { kind: '粗話', ok: '有角的、角質的（字面意思，現在很少用）。', bad: '幾乎都被理解成「性慾很強」。', use: '' },
  randy: { kind: '容易誤會', ok: '美國男生名字 Randy。', bad: '英國、澳洲的 randy 是「慾火焚身、很想要」，所以有人自我介紹 I\'m Randy 時，英澳人可能偷笑。', use: '' },
  easy: { kind: '容易誤會', ok: '容易的。', bad: '單說 She\'s easy／He\'s easy 是「他很隨便（很容易上床）」，很冒犯。', use: '要說 She\'s easy to talk to／easy to work with，後面一定要接清楚。' },
  hooker: { kind: '容易誤會', ok: '橄欖球的「鉤球員」（scrum 中間負責鉤球的位置，澳洲、紐西蘭很常聽到）。', bad: '一般口語是「妓女」。', use: '看球時說沒問題，其他時候別亂用。' },
  bitch: { kind: '粗話', ok: '母狗（養狗、配種的人會用）。', bad: '罵女人的粗話；bitching 是「一直抱怨」。', use: '母狗說 female dog。' },
  ho: { kind: '粗話', ok: 'Ho ho ho（聖誕老人的笑聲）；hoe（鋤頭）。', bad: 'ho 是罵女人「妓女」的粗話。', use: '' },
  hoe: { kind: '容易誤會', ok: '鋤頭；鋤地。', bad: '發音跟罵女人的粗話 ho 一樣。', use: '說園藝工具時沒問題。' },
  fag: { kind: '歧視', ok: '英國口語的「香菸」。', bad: '在美國和大多數地方是罵男同志的歧視字眼，非常冒犯。', use: '說香菸用 cigarette；澳洲口語是 smoke 或 dart。' },
  faggot: { kind: '歧視', ok: '英國一種肉丸料理；舊時指一捆柴。', bad: '罵男同志最嚴重的歧視字眼之一，千萬不要說。', use: '' },
  gay: { kind: '容易誤會', ok: '舊時是「快樂、愉快」（舊詩歌、聖誕歌裡常見）；現在主要指同性戀，這個用法本身是中性的。', bad: '用 That\'s so gay. 來說「很遜、很爛」是冒犯人的。', use: '說同性戀用 gay 沒問題，別拿來當貶義。' },
  queer: { kind: '容易誤會', ok: '舊時是「奇怪的」（舊書常見）。', bad: '以前是罵同性戀的字，現在很多同志社群拿來自稱，但外人用來形容別人可能冒犯。', use: '說奇怪用 strange、odd。' },
  dyke: { kind: '歧視', ok: '堤防（也拼成 dike）。', bad: '罵女同志的歧視字眼（社群裡有人拿來自稱，但外人別用）。', use: '堤防說 levee 或 embankment 比較不會誤會。' },
  retard: { kind: '歧視', ok: '動詞「延遲、減緩」（科學、技術用語，例如 flame retardant 阻燃劑）。', bad: '名詞或形容詞 retarded 罵人「智障」，非常冒犯。', use: '技術用語照常；描述人說 intellectual disability。' },
  chink: { kind: '歧視', ok: '小裂縫、縫隙（a chink in the wall）；a chink in his armour 是「弱點」，是正常成語。', bad: '罵華人、東亞人的歧視字眼，非常冒犯。如果有人這樣叫你，那是種族歧視。', use: '' },
  oriental: { kind: '歧視', ok: '「東方的」，形容物品還可以（oriental rugs 東方地毯）。', bad: '用來稱呼人（an Oriental）是過時又冒犯的說法。', use: '說人用 Asian，或直接說國籍 Taiwanese。' },
  coloured: { kind: '歧視', ok: '有顏色的（coloured pencils 色鉛筆）。', bad: '用來稱呼人（coloured people）是過時又冒犯的說法。', use: '說 people of colour（美國常用），或說具體的族裔。' },
  cracker: { kind: '容易誤會', ok: '餅乾、鹹餅乾；聖誕拉炮（Christmas cracker，英澳聖誕節很常見）。', bad: '美國俚語是罵白人的貶義字。', use: '' },
  root: { kind: '粗話', ok: '根；美國的 root for 是「替……加油」。', bad: '澳洲、紐西蘭的 root 是「上床」的粗話，說 I root for… 會讓人偷笑。', use: '澳洲說 I barrack for… 或 I support…。' },
  fanny: { kind: '容易誤會', ok: '美國口語的「屁股」，fanny pack 是腰包。', bad: '在澳洲、英國是女性陰部的粗話。', use: '腰包在澳洲說 bum bag。' },
  rubber: { kind: '容易誤會', ok: '橡膠；澳洲、英國的橡皮擦。', bad: '美國口語常指保險套。', use: '跟美國人說 eraser。' },
  thong: { kind: '容易誤會', ok: '澳洲的 thongs 是夾腳拖。', bad: '美國、英國的 thong 是丁字褲。', use: '跟美國人說 flip-flops。' },
  pissed: { kind: '粗話', ok: '（沒有完全正常的意思，本身就是口語）', bad: '澳洲、英國是「喝醉了」，美國是「很生氣」（= pissed off）。兩邊都算粗話。', use: '喝醉說 drunk，生氣說 annoyed、upset。' },
  bum: { kind: '容易誤會', ok: '澳洲、英國口語的「屁股」，不算粗（bum bag 腰包）。', bad: '美國的 bum 是「流浪漢、遊手好閒的人」。', use: '' },
  piece: { kind: '容易誤會', ok: '一片、一塊、一件（a piece of cake 很簡單）。', bad: '拿來形容人（She\'s a nice piece）是把女生當東西看的粗俗說法；美國俚語 piece 也指槍。', use: '只用在東西上。' },
  pants: { kind: '容易誤會', ok: '美國的 pants 是長褲。', bad: '澳洲、英國的 pants 常指內褲；說 I spilled coffee on my pants 在澳洲聽起來是弄髒內褲。', use: '在澳洲說長褲用 trousers 或 jeans。' },
  bloody: { kind: '粗話', ok: '流血的、血淋淋的。', bad: '澳洲、英國口語當加強語氣（bloody hot 熱死了），算輕微的粗話，朋友間常聽到，但正式場合、跟客人說話時不要用。', use: '加強語氣用 really、so。' },
  shout: { kind: '容易誤會', ok: '大叫、大喊。', bad: '澳洲口語的 shout 是「請客」：It\'s my shout.＝這次我請。不是要大叫。', use: '' },
  jumper: { kind: '容易誤會', ok: '澳洲、英國的 jumper 是毛衣、針織上衣。', bad: '美國的 jumper 是無袖連身裙（背心裙）；也可以指「跳樓的人」。', use: '跟美國人說毛衣用 sweater。' },
  hook: { kind: '容易誤會', ok: '鉤子；hook up the printer（接好印表機）。', bad: '兩個人 hooked up 現在大多是「發生關係、親熱」。', use: '見面說 meet up、catch up。' },
};

// 也認得常見變化：cocks、screwed、jerking、tits……
export function slangOf(...words) {
  for (const raw of words) {
    const w = String(raw || '').toLowerCase().trim();
    if (!w) continue;
    if (SLANG[w]) return [w, SLANG[w]];
    for (const suf of ['s', 'es', 'ed', 'ing', 'y']) {
      if (w.endsWith(suf) && SLANG[w.slice(0, -suf.length)]) return [w.slice(0, -suf.length), SLANG[w.slice(0, -suf.length)]];
    }
    if (w.endsWith('ied') || w.endsWith('ies')) { const b = w.slice(0, -3) + 'y'; if (SLANG[b]) return [b, SLANG[b]]; }
    // screwing → screw、jerked → jerk 已處理；pissed 本身就在表裡；hooked → hook
  }
  return null;
}

export function slangHtml(esc, ...words) {
  const hit = slangOf(...words);
  if (!hit) return '';
  const [w, s] = hit;
  return `<div class="slang-warn"><b>⚠️ 小心歧義（${esc(s.kind)}）：${esc(w)}</b><p><span>平常：</span>${esc(s.ok)}</p><p><span>要小心：</span>${esc(s.bad)}</p>${s.use ? `<p><span>建議：</span>${esc(s.use)}</p>` : ''}</div>`;
}
