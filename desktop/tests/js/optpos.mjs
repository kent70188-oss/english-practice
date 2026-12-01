import fs from 'fs';
import * as pdfjsLib from 'pdfjs-dist/legacy/build/pdf.mjs';
import { extractPages, parseOptionPositions } from '/home/claude/english-past-exams/renderer/parser.js';
const root='/home/claude/english-past-exams/node_modules/pdfjs-dist/';
for (const f of ['cap_paper','gsat_paper','bctest_paper']) {
  const doc = await pdfjsLib.getDocument({data:new Uint8Array(fs.readFileSync(`/home/claude/english-past-exams/tests/fixtures/${f}.pdf`)), cMapUrl: root+'cmaps/', cMapPacked:true, standardFontDataUrl: root+'standard_fonts/'}).promise;
  const pages = await extractPages(doc);
  const pos = parseOptionPositions(pages, Array.from({length:60},(_, i)=>i+1));
  const qs = Object.keys(pos);
  console.log(f, 'questions with positions:', qs.length, 'first:', JSON.stringify(pos[qs[0]]?.A), 'letters q1:', Object.keys(pos[qs[0]]||{}).join(''));
}
