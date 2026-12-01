// 題庫索引：掃描所有下載的考卷，記下每一題的文字，用來查「這個單字／片語出現在哪一回、哪一題」
import * as pdfjsLib from './vendor/pdfjs/pdf.min.mjs';
import { ctx, state, paperLabel } from './ui.js';
import { extractPages, parseCorpus } from './parser.js';

const VER = 1;
const PDF_OPTS = {
  cMapUrl: new URL('./vendor/pdfjs/cmaps/', location.href).href,
  cMapPacked: true,
  standardFontDataUrl: new URL('./vendor/pdfjs/standard_fonts/', location.href).href,
  wasmUrl: new URL('./vendor/pdfjs/wasm/', location.href).href,
};
if (!pdfjsLib.GlobalWorkerOptions.workerSrc) pdfjsLib.GlobalWorkerOptions.workerSrc = new URL('./vendor/pdfjs/pdf.worker.min.mjs', location.href).href;

export const scan = { running: false, done: 0, total: 0, failed: 0, listeners: new Set(), version: 0 };
const notify = () => scan.listeners.forEach((f) => f());

let loading = null; // 題庫索引讀好之前不要開始掃描（不然會以為每一份都沒掃過、全部重掃）
export function loadCorpus() {
  loading = (async () => {
    try {
      state.corpus = (await ctx.api.getCorpus?.()) || {};
    } catch {
      state.corpus = {};
    }
    scan.version++;
  })();
  return loading;
}

export function scannable() {
  return (state.catalog?.papers || []).filter((p) => !p.custom && !p.listen);
}
export function missing() {
  return scannable().filter((p) => state.corpus?.[p.id]?.v !== VER);
}

// 依序下載、讀出每一份考卷的文字（已掃描過的會跳過）
export async function scanAll() {
  if (scan.running) return;
  if (!loading) loadCorpus();
  await loading;
  const todo = missing();
  if (!todo.length) return;
  scan.running = true;
  scan.done = 0;
  scan.failed = 0;
  scan.total = todo.length;
  notify();
  for (const p of todo) {
    try {
      const data = await ctx.api.loadPaper(p.id);
      const task = pdfjsLib.getDocument({ data: data.paper, ...PDF_OPTS });
      const doc = await task.promise;
      const pages = await extractPages(doc);
      const { questions, passages } = parseCorpus(pages);
      task.destroy?.();
      const entry = { v: VER, label: paperLabel({ paperId: p.id, exam: p.exam, year: p.year }), exam: p.exam, year: p.year, questions, passages };
      state.corpus[p.id] = entry;
      await ctx.api.saveCorpusPaper(p.id, entry);
    } catch (e) {
      console.warn('scan', p.id, e);
      scan.failed++;
    }
    scan.done++;
    scan.version++;
    notify();
  }
  scan.running = false;
  notify();
}

// ---------- 查詢 ----------
const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const HOLDER = /^(sb|sth|somebody|something|someone|one's|oneself|sb's)$/i;

// 由單字／片語做出比對用的正規表示式（包含 went、goes 這些變化形）
export function patternFor(word, formsOf = () => []) {
  const toks = word.toLowerCase().trim().split(/\s+/);
  const alt = (t, i) => {
    if (HOLDER.test(t)) return "[A-Za-z'’]+(?:\\s+[A-Za-z'’]+)?";
    const forms = new Set([t, ...(i === 0 || toks.length === 1 ? formsOf(t) : [])]);
    return `(?:${[...forms].filter(Boolean).map(escRe).join('|')})`;
  };
  return new RegExp(`\\b${toks.map(alt).join('\\s+')}\\b`, 'i');
}

const cacheOcc = new Map();
export function occurrences(word, formsOf) {
  const k = `${scan.version}|${word.toLowerCase()}`;
  if (cacheOcc.has(k)) return cacheOcc.get(k);
  const re = patternFor(word, formsOf);
  const out = [];
  for (const [pid, c] of Object.entries(state.corpus || {})) {
    const seenQ = new Set();
    for (const [q, text] of Object.entries(c.questions || {})) {
      const m = text.match(re);
      if (m) {
        out.push({ paperId: pid, label: c.label, exam: c.exam, year: c.year, q: +q, kind: '題目', text: snippet(text, m.index, m[0].length), hit: m[0] });
        seenQ.add(+q);
      }
    }
    for (const g of c.passages || []) {
      const m = g.text.match(re);
      if (m && !g.qs.some((q) => seenQ.has(q))) {
        out.push({ paperId: pid, label: c.label, exam: c.exam, year: c.year, q: g.qs[0], qs: g.qs, kind: '文章', text: snippet(g.text, m.index, m[0].length), hit: m[0] });
      }
    }
  }
  out.sort((a, b) => (b.year || 0) - (a.year || 0) || a.label.localeCompare(b.label, 'zh-Hant') || a.q - b.q);
  if (cacheOcc.size > 2000) cacheOcc.clear();
  cacheOcc.set(k, out);
  return out;
}

function snippet(text, i, len) {
  // 取出那一句話
  let a = i;
  let b = i + len;
  while (a > 0 && i - a < 220 && !/[.!?。]/.test(text[a - 1])) a--;
  while (b < text.length && b - i < 260 && !/[.!?。]/.test(text[b])) b++;
  return (a > 0 ? '…' : '') + text.slice(a, Math.min(text.length, b + 1)).trim() + (b + 1 < text.length ? '…' : '');
}
