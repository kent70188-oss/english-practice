import { classifyQuestion as c, detailOf } from '../../renderer/parser.js';
const o = (...a) => Object.fromEntries(a.map((x, i) => ['ABCD'[i], x]));
const cases = [
  [o('cooked', 'was cooking', 'has cooked', 'is going to cook'), 'B', '時態'],
  [o('catches', 'catching', 'to catch', 'caught'), 'B', '動詞形式'],
  [o('but', 'if', 'or', 'so'), 'A', '連接詞'],
  [o('them', 'so', 'one', 'it'), 'D', '代名詞'],
  [o('pretty', 'prettily', 'prettier', 'the prettiest'), 'C', '比較級'],
  [o('ice', 'oil', 'salt', 'sugar'), 'A', '單字'],
  [o('in', 'on', 'at', 'for'), 'B', '介係詞'],
  [o('who', 'which', 'whose', 'what'), 'B', '關係詞'],
  [o('was built', 'built', 'has built', 'is building'), 'A', '被動語態'],
  [o('popular with', 'proud of', 'sorry for', 'worried about'), 'B', '片語'],
  [o('am', 'do', 'have', 'will'), 'B', '助動詞'],
  [o('happy', 'happily', 'happiness', 'unhappy'), 'B', '詞性變化'],
  [o('go', 'goes', 'going', 'went'), 'B', '時態'],
  [o('makes', 'made', 'making', 'has made'), 'B', '時態'],
  [o('Because she wanted to go home early.', 'She was angry with her brother about it.', 'The writer thinks it is a good idea.', 'They will never see each other again.'), 'A', '閱讀理解'],
];
let fail = 0;
for (const [options, answer, want] of cases) {
  const got = c({ options, answer, stem: 'x' }).category;
  console.log(got === want ? '✓' : '✗', Object.values(options).join(' / ').padEnd(60), got, got === want ? '' : `（應為 ${want}）`);
  if (got !== want) fail++;
}
const rd = c({ options: o('Food', 'Travel', 'Music', 'Sports'), answer: 'A', stem: 'What is the main idea of the passage?' }).category;
console.log(rd === '閱讀理解' ? '✓' : '✗', '單字選項的閱讀題 →', rd);
if (rd !== '閱讀理解') fail++;
for (const [cat, a, want] of [['時態', 'was cooking', '過去進行式'], ['時態', 'has cooked', '現在完成式'], ['時態', 'went', '過去簡單式'], ['時態', 'goes', '現在簡單式（第三人稱單數）'], ['動詞形式', 'to catch', '不定詞 to V'], ['被動語態', 'was built', '過去式（被動）'], ['比較級', 'the prettiest', '最高級']]) {
  const d = detailOf(cat, a);
  console.log(d === want ? '✓' : '✗', `細分 ${a} →`, d);
  if (d !== want) fail++;
}
const w = c({ options: o('ice', 'oil', 'salt', 'sugar'), answer: 'A' }).words;
console.log(w.length === 4 ? '✓' : '✗', '單字題會收進單字本', w.join(','));
process.exit(fail ? 1 : 0);
