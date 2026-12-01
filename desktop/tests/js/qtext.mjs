import fs from 'fs';
import * as pdfjsLib from 'pdfjs-dist/legacy/build/pdf.mjs';
import { extractPages, parseQuestionTexts, classifyQuestion } from '../../renderer/parser.js';
const root = new URL('../../node_modules/pdfjs-dist/', import.meta.url).pathname;
for (const [f, qs] of [['cap_paper', [1, 43]], ['gsat_paper', [3, 12, 40, 47]], ['bctest_paper', [1, 3]]]) {
  const doc = await pdfjsLib.getDocument({ data: new Uint8Array(fs.readFileSync(new URL(`../fixtures/${f}.pdf`, import.meta.url))), cMapUrl: root + 'cmaps/', cMapPacked: true, standardFontDataUrl: root + 'standard_fonts/' }).promise;
  const t = parseQuestionTexts(await extractPages(doc));
  for (const q of qs) console.log(f, q, JSON.stringify(t[q]), '→', classifyQuestion({ ...t[q], answer: 'A' }).category);
}
