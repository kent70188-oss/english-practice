// 手動加進 data/papers/ 的考卷：讀出每一題的文字，補進 data/corpus.json（查單字出現在哪一題、整份中文翻譯都靠它）
// 用法（先 npm i pdfjs-dist@4）：node tools/pdf_corpus.mjs [考卷 id …]   → 沒寫 id 就補還沒有的
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
import * as pdfjsLib from 'pdfjs-dist/legacy/build/pdf.mjs';
import { extractPages, parseCorpus } from '../renderer/parser.js';

const data = new URL('../../data/', import.meta.url).pathname;
const pdfRoot = path.dirname(createRequire(import.meta.url).resolve('pdfjs-dist/package.json'));
const read = (f) => JSON.parse(fs.readFileSync(data + f, 'utf8'));
const SHORT = { cap: '會考', bctest: '基測', saa: '學力檢測', gsat: '學測', ast: '指考', tvet: '統測', police: '警專' };
const corpus = read('corpus.json'), ids = process.argv.slice(2);
for (const p of read('catalog.json').papers) {
  if (p.listen || (ids.length ? !ids.includes(p.id) : corpus[p.id])) continue;
  const doc = await pdfjsLib.getDocument({ data: new Uint8Array(fs.readFileSync(`${data}papers/${p.id}/paper.pdf`)), cMapUrl: `${pdfRoot}/cmaps/`, cMapPacked: true, standardFontDataUrl: `${pdfRoot}/standard_fonts/`, verbosity: 0 }).promise;
  const { questions, passages } = parseCorpus(await extractPages(doc));
  corpus[p.id] = { v: 1, label: `${SHORT[p.exam]} ${p.period || p.year}${p.period ? ' 期' : p.round ? ` ${p.round}` : ''}`, exam: p.exam, year: p.year, questions, passages };
  console.log(p.id, corpus[p.id].label, Object.keys(questions).length, '題', passages.length, '篇');
}
fs.writeFileSync(data + 'corpus.json', JSON.stringify(corpus));
