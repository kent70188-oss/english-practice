// 掃描版考卷：把 tesseract 文字辨識的結果（每頁用 \f 分開）交給跟 PDF 一樣的解析器，產生題庫（corpus）的一筆
// 用法：node tools/ocr_corpus.mjs <辨識出的文字檔>   → 印出 {questions, passages}
import fs from 'fs';
import { normalize, parseCorpus } from '../renderer/parser.js';

const txt = fs.readFileSync(process.argv[2], 'utf8');
const pages = txt.split('\f').map((pg, index) => {
  const lines = pg.split('\n').map((l) => l.replace(/\s+/g, ' ').trim())
    // 辨識常把中文字一個一個隔開：「請 考生 依 指 示」→「請考生依指示」
    .map((l) => l.replace(/(?<=[㐀-鿿　-〿＀-￯])\s+(?=[㐀-鿿　-〿＀-￯])/g, ''))
    .filter((l) => l && !/^[\W_]{1,3}$/.test(l));
  const items = lines.map((l, i) => ({ str: normalize(l), raw: l, x: 40, y: 800 - i * 14, w: l.length * 6, h: 10 }));
  return { index, width: 600, height: 842, items };
});
process.stdout.write(JSON.stringify(parseCorpus(pages)));
