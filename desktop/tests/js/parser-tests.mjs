// 解析器與爬蟲測試：node test/run-tests.mjs
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';
import * as pdfjsLib from 'pdfjs-dist/legacy/build/pdf.mjs';
import { parseBlankPositions, parseScriptMasks, parseOptionPositions, extractPages, parseCapAnswerKey, parseGenericAnswerKey, parseManualKey, parsePaper, buildExam, grade, parseInlineKey, parseExplanationBlocks } from '../../renderer/parser.js';

const require = createRequire(import.meta.url);
const here = path.dirname(fileURLToPath(import.meta.url));
const fx = (f) => path.join(here, '..', 'fixtures', f);
const pdfRoot = path.dirname(require.resolve('pdfjs-dist/package.json'));
const expected = JSON.parse(fs.readFileSync(fx('expected.json'), 'utf8'));

let fail = 0;
const check = (name, cond, extra = '') => {
  console.log(`${cond ? '✓' : '✗'} ${name}${extra ? '  ' + extra : ''}`);
  if (!cond) fail++;
};

async function load(f) {
  const doc = await pdfjsLib.getDocument({
    data: new Uint8Array(fs.readFileSync(fx(f))),
    cMapUrl: path.join(pdfRoot, 'cmaps') + '/',
    cMapPacked: true,
    standardFontDataUrl: path.join(pdfRoot, 'standard_fonts') + '/',
  }).promise;
  return extractPages(doc);
}
const diff = (a, b) => Object.keys(b).filter((k) => a[k] !== b[k]);

// 學力檢測：選項「○」疊字母要合成「(A)」，6 份的第 16～35 題四個選項都要讀到
for (const id of ['saa-113-7', 'saa-113-8', 'saa-114-7', 'saa-114-8', 'saa-115-7', 'saa-115-8']) {
  const pos = parseOptionPositions(await load(path.join('..', '..', '..', 'data', 'papers', id, 'paper.pdf')), Array.from({ length: 20 }, (_, k) => k + 16));
  check(`學力檢測 ${id}：20 題的選項都讀到`, Object.values(pos).filter((o) => Object.keys(o).sort().join('') === 'ABCD').length === 20);
}

// 會考
{
  const key = parseCapAnswerKey(await load('cap_answer.pdf'));
  const bad = diff(key, expected.cap_english);
  check('會考答案表：只取英語閱讀欄（43 題）', Object.keys(key).length === 43 && bad.length === 0, `讀到 ${Object.keys(key).length} 題，錯 ${bad.length} 題 ${bad.slice(0, 5)}`);
  const info = parsePaper(await load('cap_paper.pdf'));
  check('會考試題本：讀出題數 43', info.expectedCount === 43, String(info.expectedCount));
  check('會考試題本：找到各題頁碼', Object.keys(info.questionPos).length === 43, String(Object.keys(info.questionPos).length));
  const exam = buildExam({ meta: { exam: 'cap', minutes: 60 }, paperInfo: info, key });
  check('會考：建立 43 題、皆 A–D、無警告', exam.questions.length === 43 && exam.questions.every((q) => q.options.join('') === 'ABCD') && !exam.warnings.length);
  const ans = {};
  exam.questions.forEach((q, i) => (ans[q.q] = i < 30 ? q.answer : 'Z'));
  const g = grade(exam, ans);
  check('會考批改：答對 30 題', g.correct === 30 && g.total === 43, `${g.correct}/${g.total}`);
}

// 學測
{
  const key = parseGenericAnswerKey(await load('gsat_answer.pdf'));
  const bad = diff(key, expected.gsat);
  check('學測答案：讀出 47 題且正確', bad.length === 0 && Object.keys(key).length === 47, `讀到 ${Object.keys(key).length}，錯 ${bad}`);
  const info = parsePaper(await load('gsat_paper.pdf'));
  console.log('   大題：', info.sections.map((s) => `${s.title}[${s.questions[0]}-${s.questions.at(-1)}] ${s.points}分 ${s.maxLetter || ''}`).join(' | '));
  check('學測：讀出 5 個大題', info.sections.length === 5);
  const exam = buildExam({ meta: { exam: 'gsat', minutes: 100 }, paperInfo: info, key });
  const q25 = exam.questions.find((q) => q.q === 25);
  const q33 = exam.questions.find((q) => q.q === 33);
  check('學測：文意選填 A–J', q25.options.length === 10, q25.options.join(''));
  check('學測：篇章結構每題 2 分', q33.points === 2, String(q33.points));
  check('學測：選擇題滿分 = 62 + 混合題選擇 1 題', exam.totalPoints === 63, String(exam.totalPoints));
  const all = {};
  exam.questions.forEach((q) => (all[q.q] = q.answer));
  const g = grade(exam, all);
  check('學測批改：全對得滿分', g.score === g.maxScore && g.percent === 100, `${g.score}/${g.maxScore}`);
}

// 手動答案
check('手動答案「1 A 2 c 3.D」', JSON.stringify(parseManualKey('1 A 2 c 3.D')) === '{"1":"A","2":"C","3":"D"}');
check('手動答案「ABCD」', parseManualKey('ABCD')[4] === 'D');

// 基測：答案印在題號前
{
  const pages = await load('bctest_paper.pdf');
  const { key, masks } = parseInlineKey(pages);
  const bad = diff(key, expected.bctest);
  const nMasks = Object.values(masks).reduce((s, a) => s + a.length, 0);
  check('基測：從題號前讀出 45 題答案', Object.keys(key).length === 45 && bad.length === 0, `讀到 ${Object.keys(key).length}，錯 ${bad}`);
  check('基測：45 個答案都有遮罩位置', nMasks === 45, String(nMasks));
  const m = masks[0][2]; // 第 3 題（答案與題號分開的文字塊）
  check('基測：遮罩只蓋住「（Ｂ）」不蓋到題號', m[2] - m[0] > 15 && m[2] - m[0] < 40, `寬 ${(m[2] - m[0]).toFixed(1)}`);
  const info = parsePaper(pages);
  check('基測：找到各題頁碼', Object.keys(info.questionPos).length === 45, String(Object.keys(info.questionPos).length));
  const exam = buildExam({ meta: { exam: 'bctest', minutes: 60 }, paperInfo: info, key });
  check('基測：45 題皆 A–D', exam.questions.length === 45 && exam.questions.every((q) => q.options.join('') === 'ABCD'));
}

// 學校文字詳解切段
{
  const blocks = parseExplanationBlocks(await load('cap_explain.pdf'));
  check('文字詳解：切出 7 題', Object.keys(blocks).length === 7, Object.keys(blocks).join(','));
  check('文字詳解：第 3 題內容正確', blocks[3].includes('第3題：see') && !blocks[3].includes('第4題'));
  check('文字詳解：題組文章翻譯附在第 6、7 題', blocks[6].includes('題組的文章翻譯') && blocks[7].includes('題組的文章翻譯') && !blocks[5].includes('題組'));
}

// 高中英聽看圖題：「第 1 題」標題，選項 (A)～(D) 印在圖片角落
{
  const mk = (x, y, str) => ({ str, raw: str, x, y, w: str.length * 6, h: 12 });
  const pos = parseOptionPositions([{ index: 0, width: 600, height: 800, items: [mk(50, 760, '高中英語聽力測驗'), mk(480, 760, '第 2 頁'), mk(60, 720, '第 1 題'), mk(200, 500, '(A)'), mk(450, 500, '(B)'), mk(200, 300, '(C)'), mk(450, 300, '(D)'), mk(60, 260, '第 2 題'), mk(200, 100, '(A)'), mk(450, 100, '(B)'), mk(200, 60, '(C)'), mk(450, 60, '(D)')] }], [1, 2]);
  check('高中英聽：看圖題「第 N 題」也能點選', pos[1] && pos[2] && Object.keys(pos[1]).join('') === 'ABCD' && pos[2].A.y === 100);
}

// 會考聽力：前面的注意事項有 1.～4. 編號，看圖題是「第 1 題」、選項 (A)(B)(C) 在同一行
{
  const mk = (x, y, str) => ({ str, raw: str, x, y, w: str.length * 6, h: 12 });
  const items = [mk(50, 780, '1. 本測驗共 21 題'), mk(50, 770, '2. 每題播放兩次'), mk(50, 760, '3. 請作答'), mk(50, 750, '4. 不可攜帶'),
    mk(50, 700, '第 1 題'), mk(50, 680, '(A)'), mk(250, 680, '(B)'), mk(450, 680, '(C)'),
    mk(50, 500, '第 2 題'), mk(50, 480, '（Ａ）'), mk(250, 480, '（Ｂ）'), mk(450, 480, '（Ｃ）'),
    mk(50, 300, '5. What does the man mean?'), mk(50, 280, '(A) Yes. (B) No. (C) Maybe.')];
  const pos = parseOptionPositions([{ index: 0, width: 600, height: 800, items }], [1, 2, 5]);
  check('會考聽力：注意事項編號後的「第 1 題」也能點選（含全形選項）', pos[1]?.C && pos[2]?.C && pos[5]?.C && !pos[3]);
}

// 會考閱讀：封面注意事項 1.～3.，之後第 1 題才開始
{
  const mk = (x, y, str) => ({ str, raw: str, x, y, w: str.length * 6, h: 12 });
  const items = [mk(50, 780, '1. 請先確認'), mk(50, 770, '2. 試題本共 43 題'), mk(50, 760, '3. 請用 2B 鉛筆'),
    mk(50, 700, '1. Look at the picture. A ____ is flying.'), mk(60, 680, '(A) bird'), mk(60, 670, '(B) butterfly'), mk(60, 660, '(C) kite'), mk(60, 650, '(D) plane'),
    mk(50, 600, '2. When I was a teenager, I was very ____.'), mk(60, 580, '(A) happy (B) lazy (C) popular (D) shy'),
    mk(50, 540, '3. Lena does not want to go ____.'), mk(60, 520, '(A) dancing (B) hiking (C) sailing (D) shopping')];
  const pos = parseOptionPositions([{ index: 0, width: 600, height: 800, items }], [1, 2, 3]);
  check('會考閱讀：注意事項編號後的第 1～3 題也能點選', pos[1]?.D?.y === 650 && pos[2]?.D && pos[3]?.D);
}

// 篇章結構、混合題：文章裡的空格
{
  const mk = (x, y, str) => ({ str, raw: str, x, y, w: str.length * 6, h: 12 });
  const items = [mk(50, 780, '第 31 至 34 題為題組'), mk(50, 760, 'Smiling is a gesture. In 1700s about 30 people'), mk(60, 740, '31'), mk(80, 740, 'In the West, portraits.'),
    mk(50, 700, 'judged as less intelligent.'), mk(200, 700, '__32__'), mk(50, 600, 'with __47__, and local'), mk(50, 580, '49. Which stores should they go to?'), mk(50, 560, '50. Which phrase is used?')];
  const pos = parseBlankPositions([{ index: 0, width: 600, height: 800, items }], [30, 31, 32], [47, 48, 49, 50]);
  check('篇章結構：空格可以點、題組標題和文章裡的數字不算', pos[31]?.y === 740 && pos[32]?.y === 700 && !pos[30]);
  check('混合題：填空、簡答都有作答線', pos[47]?.text && pos[49]?.text && pos[50]?.text);
  const items2 = [mk(50, 600, 'coexists harmoniously with'), mk(260, 600, '47'), mk(290, 600, ', and local'), mk(50, 580, 'features are perfectly'), mk(200, 580, '48'), mk(50, 540, '49. While visiting Wonder Village, the Chen family'), mk(50, 500, '50. Which phrase is used?')];
  const pos2 = parseBlankPositions([{ index: 0, width: 600, height: 800, items: items2 }], [49], [47, 48, 50]);
  check('學測 115：47、48（畫線空格）可以打字、49 題（選商店 A～F）可以選', pos2[47]?.text && pos2[48]?.text && !pos2[49] && pos2[50]?.text);
}

// 指考：第 20 題被文章空格帶歪、21～35 沒有題號行，36 題以後也要能點
{
  const mk = (x, y, str) => ({ str, raw: str, x, y, w: str.length * 6, h: 12 });
  const items = [mk(50, 790, '19. (A) so (B) as (C) if (D) or'), mk(50, 775, '21 . Who is correct? How do dialects differ'), mk(50, 760, '20. (A) Indeed (B) Nevertheless (C) For example (D) In short'),
    mk(50, 700, 'own __21__. Who is correct?'), mk(50, 600, 'Located in Black Canyon'), mk(50, 560, '36. What is the passage about?'), mk(60, 545, '(A) a dam'), mk(60, 530, '(B) a canyon'), mk(60, 515, '(C) a city'), mk(60, 500, '(D) a river'),
    mk(50, 460, '37. Which is true?'), mk(60, 445, '(A) x (B) y (C) z (D) w')];
  const pos = parseOptionPositions([{ index: 0, width: 600, height: 800, items }], [19, 20, 36, 37]);
  check('指考：20 題接回來、36 題之後可以點', pos[19]?.D && pos[20]?.D && pos[36]?.D && pos[37]?.D);
}

// 統測：封面注意事項 1.～7. 把順序帶歪，第二輪依「N.」開頭找回來
{
  const mk = (x, y, str) => ({ str, raw: str, x, y, w: str.length * 6, h: 12 });
  const cover = [1, 2, 3, 4, 5, 6, 7].map((n, i) => mk(50, 790 - i * 10, `${n}. 注意事項第 ${n} 條`));
  const qs = [1, 2, 3, 4, 5, 6].flatMap((n, i) => [mk(50, 680 - i * 60, `${n}. Sentence number ${n} ____ here.`), mk(60, 665 - i * 60, '(A) one (B) two (C) three (D) four')]);
  const pos = parseOptionPositions([{ index: 0, width: 600, height: 800, items: [...cover, mk(50, 700, '- 1 -')] }, { index: 1, width: 600, height: 800, items: qs }], [1, 2, 3, 4, 5, 6]);
  check('統測：注意事項後的第 1～6 題都能點', [1, 2, 3, 4, 5, 6].every((q) => pos[q]?.D?.page === 1));
}

// 學測：第 20 題後面接文意選填的字庫 (A)～(J)，不能算成第 20 題的選項
{
  const mk = (x, y, str) => ({ str, raw: str, x, y, w: str.length * 6, h: 12 });
  const items = [mk(50, 700, '20. (A) cheap (B) loud (C) rare (D) heavy'), mk(50, 680, '三、文意選填（占10分）'), mk(50, 660, '說明：第21題至第30題'),
    mk(50, 640, 'The museum __21__ opened.'), mk(50, 620, '(A) which (B) visitors (C) ancient (D) display (E) rarely'), mk(50, 600, '(F) famous (G) attract (H) since (I) local (J) designed')];
  const pos = parseOptionPositions([{ index: 0, width: 600, height: 800, items }], [20]);
  check('學測：第 20 題不會吃到文意選填的字庫', pos[20] && Object.keys(pos[20]).join('') === 'ABCD' && pos[20].A.y === 700);
}

// 統測：圖表刻度「60.00」「13.4」不是題號
{
  const mk = (x, y, str) => ({ str, raw: str, x, y, w: str.length * 6, h: 12 });
  const items = [mk(50, 780, '30. What is it?'), mk(60, 765, '(A) a (B) b (C) c (D) d'), mk(50, 740, '60.00'), mk(50, 720, '13.4'), mk(50, 700, '31. Which is right?'), mk(60, 685, '(A) a (B) b (C) c (D) d'), mk(50, 660, '32. Why?'), mk(60, 645, '(A) a (B) b (C) c (D) d')];
  const pg = [{ index: 0, width: 600, height: 800, items }];
  const pos = parseOptionPositions(pg, [30, 31, 32]);
  const bp = parseBlankPositions(pg, [], [43, 44, 60]);
  check('統測：圖表刻度不是題號', pos[30] && pos[31] && pos[32] && !bp[60]);
}

// 統測非選擇題：句子重組、中譯英題目下面可以直接打字；填充（①②）不重複
{
  const mk = (x, y, str) => ({ str, raw: str, x, y, w: str.length * 6, h: 12 });
  const items = [mk(50, 790, '二、非選擇題'), mk(50, 770, 'I. 填充'), mk(50, 750, '1. 美國著名攀岩家'), mk(70, 735, 'managed to r'), mk(150, 735, '①'), mk(50, 700, 'II. 句子重組'), mk(50, 680, '說明：'),
    mk(50, 660, '2. fake health information online / The police officer / was made by AI'), mk(70, 645, 'reported that'), mk(50, 600, 'III. 中譯英'), mk(50, 560, '3. 所有的生命都應該被尊重。')];
  const pos = parseBlankPositions([{ index: 0, width: 600, height: 800, items }], [], []);
  check('統測：句子重組、中譯英可以直接打字', pos['f0-2']?.text && pos['f0-3']?.text && !pos['f0-1']);
}

// 學測：封面說明提到「非選擇題」，選擇題不能出現作答線
{
  const mk = (x, y, str) => ({ str, raw: str, x, y, w: str.length * 6, h: 12 });
  const items = [mk(50, 790, '作答注意事項：選擇題與非選擇題請分別作答'), mk(50, 700, '40. What does them refer to?'), mk(60, 685, '(A) Stairs. (B) Confines. (C) Attackers. (D) Defenders.'),
    mk(50, 600, '第參部分、非選擇題（占 28 分）'), mk(50, 580, '一、中譯英（占 8 分）'), mk(50, 560, '1. 螺旋樓梯很受歡迎。')];
  const pos = parseBlankPositions([{ index: 0, width: 600, height: 800, items }], [], []);
  check('學測：選擇題不會出現作答線，非選擇題才有', !pos['f0-40'] && pos['f0-1']?.text && pos['f0-1'].label === '1');
  const items2 = [mk(50, 600, '第參部分、非選擇題'), mk(50, 580, '1. 現在越來越多老師使用英文。'), mk(50, 565, '2. 他們將學生分組。'), mk(50, 545, '二、英文作文（占20分）')];
  const p2 = parseBlankPositions([{ index: 0, width: 600, height: 800, items: items2 }], [], []);
  check('學測中譯英：每題一條作答線', p2['f0-1']?.text && p2['f0-2']?.text && p2['f0-2'].label === '2');
}

// 綜合測驗「16. (A) … (B) …」選項和題號同一行：一定變成卷子上的選項，不出現旁邊的按鈕
{
  const mk = (x, y, str) => ({ str, raw: str, x, y, w: str.length * 6, h: 12 });
  const items = [mk(50, 700, '16.'), mk(70, 700, '(A) accommodate'), mk(200, 700, '(B) compensate'), mk(330, 700, '(C) anticipate'), mk(460, 700, '(D) reinforce'), mk(50, 685, '17.'), mk(70, 685, '(A) a'), mk(330, 685, '(B) b'), mk(70, 670, '(C) c'), mk(330, 670, '(D) d')];
  const bp = parseBlankPositions([{ index: 0, width: 600, height: 800, items }], [16, 17], []);
  check('綜合測驗：題號旁不出現按鈕，改成卷子上的選項', bp[16]?.opts?.D && bp[17]?.opts?.D);
}

// 托福練習卷：交卷前遮住印在卷上的錄音稿
{
  const mk = (y, str) => ({ str, raw: str, x: 50, y, w: str.length * 5, h: 10 });
  const m = parseScriptMasks([{ index: 0, width: 600, height: 800, items: [mk(760, 'Listen to a conversation.'), mk(740, 'Man: Did you get my email?'), mk(720, 'Woman: Not yet.'), mk(700, '9. What does the man want?'), mk(680, '(A) A ride (B) Help')] }]);
  check('托福：遮住 2 行錄音稿、不遮題目', m[0]?.length === 2 && m[0].every((r) => r[1] > 710));
}

// 會考聽力：答案表的「聽力」欄
{
  const ans = await load('cap_answer.pdf');
  const k = parseCapAnswerKey(ans, '聽');
  check('會考聽力：讀出 21 題聽力答案', Object.keys(k).length === 21 && JSON.stringify(k) !== JSON.stringify(parseCapAnswerKey(ans)), `${Object.keys(k).length} 題`);
}

// 警專：英文科頁面（由合併 PDF 挑出）、單選 2 分＋多重選擇 4 分
{
  const pages = await load('police_en.pdf');
  const key = JSON.parse(fs.readFileSync(fx('police_key.json'), 'utf8'));
  const info = parsePaper(pages);
  const exam = buildExam({ meta: { exam: 'police', title: 't' }, paperInfo: info, key });
  const q31 = exam.questions.find((q) => q.q === 31);
  const q35 = exam.questions.find((q) => q.q === 35);
  check('警專：40 題、總分 100', exam.questions.length === 40 && exam.totalPoints === 100, `${exam.questions.length} 題 ${exam.totalPoints} 分`);
  check('警專：31～40 題是多選、選項到 E（單一答案的題目也一樣）', q31.multi && q35.multi && q35.options.join('') === 'ABCDE' && !exam.questions[0].multi);
  const pos = parseOptionPositions(pages, exam.questions.map((q) => q.q));
  check('警專：卷面找到 (A)～(E) 選項位置', Object.keys(pos).length >= 38 && pos[33] && pos[33].E, `${Object.keys(pos).length} 題`);
  const all = Object.fromEntries(exam.questions.map((q) => [q.q, q.answer]));
  check('警專：全對 100 分', grade(exam, all).score === 100);
  const ans32 = key[32];
  const oneOff = ans32.includes('B') ? ans32.replace('B', '') : (ans32 + 'B').split('').sort().join('');
  const g = grade(exam, { ...all, 32: oneOff, 33: 'A' });
  const wrong33 = ['A', 'B', 'C', 'D', 'E'].filter((o) => 'A'.includes(o) !== key[33].includes(o)).length;
  check('警專：多選錯一個選項得一半、錯兩個以上 0 分', g.score === 100 - 2 - (wrong33 === 1 ? 2 : 4), `${g.score}`);
}

// TOEIC 閱讀（101～120 題，三位數題號）
{
  const pages = await load('toeic_reading.pdf');
  const key = JSON.parse(fs.readFileSync(fx('toeic_key.json'), 'utf8'));
  const exam = buildExam({ meta: { exam: 'cert', title: 't' }, paperInfo: parsePaper(pages), key });
  const pos = parseOptionPositions(pages, exam.questions.map((q) => q.q));
  check('TOEIC：讀到 101～120 題並找到卷面選項', exam.questions.length === 20 && exam.questions[0].q === 101 && Object.keys(pos).length === 20, `${exam.questions.length} 題、${Object.keys(pos).length} 題有位置`);
}

console.log(fail ? `\n${fail} 項失敗` : '\n全部通過');
process.exit(fail ? 1 : 0);
