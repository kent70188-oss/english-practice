// 經典好書「自己上傳」：匯入原文書（txt、md、html、epub、pdf），切章切句，在手機裡慢慢自動翻成繁體中文，
// 讀的時候可以自己改翻譯。書只存在這台裝置（IndexedDB），不會上傳到網站。
// 另外：所有書（包括內建的經典好書）的翻譯都可以自己校正，校正存在 kv「bkfix」（會跟著備份）。

let api = null, pdfjs = null;
export function initMyBooks(a, p) { api = a; pdfjs = p; }

// ---------- IndexedDB ----------
let dbp = null;
function db() {
  dbp ||= new Promise((ok, no) => {
    const r = indexedDB.open('ep-mybooks', 1);
    r.onupgradeneeded = () => { r.result.createObjectStore('books', { keyPath: 'id' }); r.result.createObjectStore('ch'); };
    r.onsuccess = () => ok(r.result);
    r.onerror = () => no(r.error);
  });
  return dbp;
}
async function tx(store, mode, fn) {
  const d = await db();
  return new Promise((ok, no) => {
    const t = d.transaction(store, mode);
    const s = t.objectStore(store);
    const res = fn(s);
    t.oncomplete = () => ok(res?.result ?? res);
    t.onerror = () => no(t.error);
  });
}
const idbAll = () => tx('books', 'readonly', (s) => s.getAll());
const idbPutBook = (b) => tx('books', 'readwrite', (s) => s.put(b));
const idbGetCh = (k) => tx('ch', 'readonly', (s) => s.get(k));
const idbPutCh = (k, v) => tx('ch', 'readwrite', (s) => s.put(v, k));

export const isMy = (id) => typeof id === 'string' && id.startsWith('my-');
let CACHE = null;
export async function listMy() {
  try { CACHE = (await idbAll()).sort((a, b) => (b.added || 0) - (a.added || 0)); } catch { CACHE = []; }
  return CACHE;
}
export const myCached = () => CACHE || [];
export async function getMyChapter(id, n) {
  const c = await idbGetCh(`${id}/${n}`);
  if (!c) throw new Error('找不到這一章');
  return c;
}
export async function deleteMy(id) {
  const b = (await idbAll()).find((x) => x.id === id);
  if (!b) return;
  await tx('ch', 'readwrite', (s) => b.chapters.forEach((c) => s.delete(`${id}/${c.n}`)));
  await tx('books', 'readwrite', (s) => s.delete(id));
  await listMy();
  fire();
}
const fire = () => window.dispatchEvent(new CustomEvent('ep-mybooks'));

// ---------- 讀檔 ----------
const ABBR = /\b(Mr|Mrs|Ms|Dr|St|Jr|Sr|Prof|Capt|Col|Gen|Lt|Rev|Hon|Mt|vs|etc|No|Vol|Ch|e\.g|i\.e|U\.S|U\.K)\./g;
export function sentences(p) {
  const t = p.replace(/\s+/g, ' ').trim().replace(ABBR, (m) => m.replace(/\./g, '∯'));
  const out = t.split(/(?<=[.!?…]["”’»)\]]*)\s+(?=["“‘«(\[]?[A-Z0-9])/).map((s) => s.replace(/∯/g, '.').trim()).filter(Boolean);
  // 太長的句子（詩、清單）再用分號切
  return out.flatMap((s) => (s.length > 420 ? s.split(/(?<=[;:])\s+/) : [s]));
}
const HEAD = /^\s*((chapter|book|part|section|canto|act|scene|letter|volume)\s+([0-9ivxlcdm]+|[a-z-]+)\b.{0,70}|(prologue|epilogue|preface|introduction|contents)\b.{0,60}|[ivxlcdm]{1,7}\.?|\d{1,3}\.?)\s*$/i;

function textToChapters(text, fallbackTitle) {
  text = text.replace(/\r\n?/g, '\n').replace(/\u00a0/g, ' ');
  // 古騰堡的書頭書尾
  const s = text.search(/\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n/i);
  if (s >= 0) text = text.slice(text.indexOf('\n', s) + 1);
  const e = text.search(/\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG/i);
  if (e >= 0) text = text.slice(0, e);
  const paras = text.split(/\n\s*\n+/).map((p) => p.trim()).filter(Boolean);
  const chs = [];
  let cur = null;
  for (const p of paras) {
    const one = p.split('\n').length === 1 && p.length < 90;
    if (one && HEAD.test(p) && !/^contents$/i.test(p.trim())) {
      cur = { title: p.replace(/\s+/g, ' ').trim(), paras: [] };
      chs.push(cur);
      continue;
    }
    if (!cur) { cur = { title: fallbackTitle, paras: [] }; chs.push(cur); }
    cur.paras.push(p);
  }
  return chs.filter((c) => c.paras.length);
}
function htmlToChapters(html, fallbackTitle) {
  const doc = new DOMParser().parseFromString(html, 'text/html');
  doc.querySelectorAll('script,style,nav').forEach((x) => x.remove());
  const chs = [];
  let cur = null;
  const walk = (el) => {
    for (const n of el.children) {
      const tag = n.tagName.toLowerCase();
      if (/^h[1-3]$/.test(tag)) {
        const t = n.textContent.replace(/\s+/g, ' ').trim();
        if (t) { cur = { title: t.slice(0, 120), paras: [] }; chs.push(cur); }
      } else if (/^(p|blockquote|li|pre|h[4-6])$/.test(tag)) {
        const t = n.textContent.replace(/\s+/g, ' ').trim();
        if (t) { if (!cur) { cur = { title: fallbackTitle, paras: [] }; chs.push(cur); } cur.paras.push(t); }
      } else walk(n);
    }
  };
  walk(doc.body || doc.documentElement);
  return { title: doc.querySelector('title')?.textContent.trim() || '', chapters: chs.filter((c) => c.paras.length) };
}
// 最簡單的 zip 讀取（epub）：用瀏覽器內建的 DecompressionStream 解壓
async function unzip(buf) {
  const v = new DataView(buf), u8 = new Uint8Array(buf);
  let eocd = -1;
  for (let i = buf.byteLength - 22; i >= Math.max(0, buf.byteLength - 70000); i--) if (v.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  if (eocd < 0) throw new Error('不是有效的 epub（zip）檔');
  const n = v.getUint16(eocd + 10, true);
  let p = v.getUint32(eocd + 16, true);
  const files = {};
  const dec = new TextDecoder();
  for (let k = 0; k < n; k++) {
    const method = v.getUint16(p + 10, true), size = v.getUint32(p + 20, true);
    const nl = v.getUint16(p + 28, true), el = v.getUint16(p + 30, true), cl = v.getUint16(p + 32, true);
    const off = v.getUint32(p + 42, true);
    const name = dec.decode(u8.subarray(p + 46, p + 46 + nl));
    files[name] = { method, size, off };
    p += 46 + nl + el + cl;
  }
  return async (name) => {
    const f = files[name] || files[decodeURIComponent(name)];
    if (!f) return null;
    const lnl = v.getUint16(f.off + 26, true), lel = v.getUint16(f.off + 28, true);
    const data = u8.subarray(f.off + 30 + lnl + lel, f.off + 30 + lnl + lel + f.size);
    if (f.method === 0) return dec.decode(data);
    const ds = new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw')));
    return await ds.text();
  };
}
async function epubToChapters(buf) {
  const get = await unzip(buf);
  const cont = await get('META-INF/container.xml');
  const opfPath = cont?.match(/full-path="([^"]+)"/)?.[1];
  if (!opfPath) throw new Error('讀不到 epub 的目錄');
  const opf = new DOMParser().parseFromString(await get(opfPath), 'application/xml');
  const base = opfPath.includes('/') ? opfPath.slice(0, opfPath.lastIndexOf('/') + 1) : '';
  const items = Object.fromEntries([...opf.getElementsByTagName('item')].map((i) => [i.getAttribute('id'), i.getAttribute('href')]));
  const title = opf.getElementsByTagName('dc:title')[0]?.textContent?.trim() || '';
  const author = opf.getElementsByTagName('dc:creator')[0]?.textContent?.trim() || '';
  const chs = [];
  for (const ref of opf.getElementsByTagName('itemref')) {
    const href = items[ref.getAttribute('idref')];
    if (!href) continue;
    const html = await get(base + href.split('#')[0]);
    if (!html) continue;
    const r = htmlToChapters(html, '');
    const paras = r.chapters.flatMap((c) => (c.title ? [] : []).concat(c.paras));
    if (paras.join(' ').length < 200) continue; // 封面、版權頁、目錄
    chs.push({ title: r.chapters.find((c) => c.title)?.title || r.title || `Part ${chs.length + 1}`, paras: r.chapters.flatMap((c) => c.paras) });
  }
  return { title, author, chapters: chs };
}
async function pdfToText(buf) {
  if (!pdfjs) throw new Error('這個版本不支援 PDF');
  const doc = await pdfjs.getDocument({ data: new Uint8Array(buf) }).promise;
  const pages = [];
  for (let i = 1; i <= doc.numPages; i++) {
    const c = await (await doc.getPage(i)).getTextContent();
    let last = null, txt = '';
    for (const it of c.items) {
      const y = it.transform?.[5];
      if (last != null && Math.abs(y - last) > 18) txt += '\n\n';
      else if (last != null && Math.abs(y - last) > 2) txt += '\n';
      txt += it.str;
      last = y;
    }
    pages.push(txt);
  }
  // PDF 每行都會斷：單一換行接起來，空行才分段
  return pages.join('\n\n').replace(/-\n(?=[a-z])/g, '').replace(/([^\n])\n(?!\n)/g, '$1 ');
}

export async function importFile(file, onStep = () => {}) {
  const name = file.name.replace(/\.[^.]+$/, '');
  const ext = (file.name.match(/\.([^.]+)$/)?.[1] || '').toLowerCase();
  onStep('讀檔中…');
  let title = name, author = '', chs;
  if (ext === 'epub') {
    const r = await epubToChapters(await file.arrayBuffer());
    title = r.title || name; author = r.author; chs = r.chapters;
  } else if (ext === 'pdf') {
    chs = textToChapters(await pdfToText(await file.arrayBuffer()), name);
  } else if (ext === 'html' || ext === 'htm' || ext === 'xhtml') {
    const r = htmlToChapters(await file.text(), name);
    title = r.title || name; chs = r.chapters;
  } else if (ext === 'txt' || ext === 'md' || ext === '') {
    const t = await file.text();
    const m = t.match(/^Title:\s*(.+)$/m), a = t.match(/^Author:\s*(.+)$/m);
    if (m) title = m[1].trim();
    if (a) author = a[1].trim();
    chs = textToChapters(t.replace(/^(Title|Author|Translator|Release [Dd]ate|Language|Credits|Produced by|Character set encoding|Most recently updated):.*$/gm, '').replace(/^#+\s*/gm, ''), name);
  } else throw new Error('目前支援 txt、md、html、epub、pdf 檔');
  onStep('切章、切句中…');
  // 每章不要太長：超過 400 句就再分段
  const out = [];
  for (const c of chs) {
    const lines = [];
    for (const p of c.paras) {
      const ss = sentences(p);
      ss.forEach((s, k) => lines.push({ en: s, zh: '', ...(k === ss.length - 1 ? { para: true } : {}) }));
    }
    for (let k = 0; k < lines.length; k += 400) out.push({ title: lines.length > 400 ? `${c.title}（${k / 400 + 1}）` : c.title, lines: lines.slice(k, k + 400) });
  }
  if (!out.length) throw new Error('檔案裡找不到文字（如果是掃描的 PDF，裡面只有圖片，沒辦法匯入）');
  const words = out.reduce((a, c) => a + c.lines.reduce((x, l) => x + l.en.split(' ').length, 0), 0);
  if (/[\u4e00-\u9fff]/.test(out[0].lines.slice(0, 20).map((l) => l.en).join('')) && !/[a-z]{3}/i.test(out[0].lines[0].en)) throw new Error('看起來不是英文書；目前只能匯入英文原文，翻成繁體中文');
  const id = 'my-' + Date.now().toString(36);
  const book = {
    id, my: true, added: Date.now(), title, zh: title, author: author || '自己上傳', level: '', region: '', kind: '我上傳的書',
    desc: `自己上傳的書（${file.name}，約 ${words.toLocaleString()} 字）。只存在這台裝置；中文是自動翻譯，讀的時候點句子可以自己修改。`,
    chapters: out.map((c, i) => ({ n: i + 1, title: c.title, zh_title: '', words: c.lines.reduce((x, l) => x + l.en.split(' ').length, 0), lines: c.lines.length, done: 0 })),
  };
  for (let i = 0; i < out.length; i++) await idbPutCh(`${id}/${i + 1}`, { title: out[i].title, zh_title: '', lines: out[i].lines });
  await idbPutBook(book);
  await listMy();
  fire();
  translateLoop();
  return id;
}

// ---------- 自動翻譯（在背景一章一章翻） ----------
// 整段一起翻（看得到上下文，he/she、時態比較不會錯），再切回一句一句；對不上的那段、可疑的句子再一句一句翻
const key = (t) => t.replace(/\s+/g, ' ').trim().slice(0, 600);
export function splitZh(t) {
  return (t || '').split(/(?<=[。！？!?…])(?![」』”’）)"'。！？!?…])|(?<=[。！？!?…][」』”’）)"'])(?=[「『“‘("']|\s|$)/).map((x) => x.trim()).filter(Boolean);
}
export function suspicious(en, zh) {
  en = (en || '').trim(); zh = (zh || '').trim();
  if (!/[A-Za-z]{2}/.test(en)) return false;
  if (!zh) return true;
  const n = (zh.match(/[\u4e00-\u9fff]/g) || []).length;
  if (!n) return true;
  const latin = (zh.match(/[A-Za-z]/g) || []).length, letters = (en.match(/[A-Za-z]/g) || []).length;
  if (latin > Math.max(12, n)) return true;
  if (letters >= 40 && n < letters * 0.12) return true;
  if (letters >= 8 && n > letters * 1.6 + 10) return true;
  return false;
}
async function translateCtx(lines) {
  const groups = [];
  let cur = [];
  lines.forEach((l, i) => { if (cur.length && cur.reduce((a, x) => a + x.en.length + 1, 0) + l.en.length > 520) { groups.push(cur); cur = []; } cur.push(l); if (l.para || cur.length >= 6 || i === lines.length - 1) { groups.push(cur); cur = []; } });
  const joined = groups.map((g) => g.map((l) => l.en).join(' '));
  const z = await api.translateMany(joined);
  const single = [];
  groups.forEach((g, k) => {
    const t = z?.[key(joined[k])];
    if (!t) { single.push(...g); return; }
    if (g.length === 1) { g[0].zh = t; return; }
    const parts = splitZh(t);
    if (parts.length === g.length) g.forEach((l, i) => (l.zh = parts[i]));
    else single.push(...g);
  });
  const redo = [...single, ...lines.filter((l) => l.zh && suspicious(l.en, l.zh) && !single.includes(l))];
  if (redo.length) {
    try {
      const z2 = await api.translateMany(redo.map((l) => l.en));
      for (const l of redo) { const t = z2?.[key(l.en)]; if (t && (!l.zh || !suspicious(l.en, t))) l.zh = t; }
    } catch {}
  }
  return lines.filter((l) => l.zh).length;
}
let running = false;
export async function translateLoop() {
  if (running || !api?.translateMany) return;
  running = true;
  try {
    for (;;) {
      if (!navigator.onLine) break;
      const books = await listMy();
      const b = books.find((x) => x.chapters.some((c) => c.done < 1));
      if (!b) break;
      const c = b.chapters.find((x) => x.done < 1);
      const k = `${b.id}/${c.n}`;
      const d = await idbGetCh(k);
      const todo = d.lines.filter((l) => !l.zh);
      if (!todo.length) { c.done = 1; await idbPutBook(b); continue; }
      const part = todo.slice(0, 30);
      let got = 0;
      try { got = await translateCtx(part); } catch { break; }
      if (!got) break;
      await idbPutCh(k, d);
      c.done = Math.round((d.lines.filter((l) => l.zh).length / d.lines.length) * 100) / 100;
      if (c.done >= 0.999) c.done = 1;
      await idbPutBook(b);
      fire();
      await new Promise((r) => setTimeout(r, 800));
    }
  } finally { running = false; }
}
window.addEventListener('online', () => translateLoop());

// ---------- 自己改翻譯 ----------
let FIX = null;
async function fixes() {
  if (FIX) return FIX;
  try { FIX = (await api?.kvGet?.('bkfix')) || {}; } catch { FIX = {}; }
  return FIX;
}
export async function loadFixes() { await fixes(); }
export const fixOf = (book, ch, i) => FIX?.[`${book}:${ch}:${i}`];
export async function saveLine(book, ch, i, zh) {
  zh = (zh || '').trim();
  if (isMy(book)) {
    const k = `${book}/${ch}`;
    const d = await idbGetCh(k);
    if (d?.lines?.[i]) { d.lines[i].zh = zh; d.lines[i].fixed = true; await idbPutCh(k, d); }
    return d;
  }
  const f = await fixes();
  if (zh) f[`${book}:${ch}:${i}`] = zh; else delete f[`${book}:${ch}:${i}`];
  try { await api?.kvSet?.('bkfix', f); } catch {}
  return null;
}
export async function retranslate(text) {
  const z = await api.translateMany([text]);
  return z?.[text.replace(/\s+/g, ' ').trim().slice(0, 600)] || z?.[text] || '';
}
