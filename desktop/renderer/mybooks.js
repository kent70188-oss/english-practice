// 經典好書「自己上傳」：匯入原文書（讀檔、切章切句在 bookfile.js），在手機裡慢慢自動翻成繁體中文，
// 讀的時候可以自己改翻譯。書只存在這台裝置（IndexedDB），不會上傳到網站。
// 另外：所有書（包括內建的經典好書）的翻譯都可以自己校正，校正存在 kv「bkfix」（會跟著備份）。

import { readBook, titleParts, applyNames, suspicious, tidyZh, BAD, norm, cjk, regroup } from './bookfile.js';
import { remapSeen, isSeen, markSeen } from './ui.js';

let api = null, pdfjs = null;
export function initMyBooks(a, p) { api = a; pdfjs = p; }

// ---------- IndexedDB ----------
// iPhone 把 App 放到背景時會切斷資料庫連線，之後用舊連線一定失敗：重新連一次再做。
// 每件事都包在一個交易裡，失敗就是什麼都沒存，所以重做是安全的
let dbp = null;
function db() {
  dbp ||= new Promise((ok, no) => {
    const r = indexedDB.open('ep-mybooks', 1);
    r.onupgradeneeded = () => { r.result.createObjectStore('books', { keyPath: 'id' }); r.result.createObjectStore('ch'); };
    r.onsuccess = () => { r.result.onclose = () => (dbp = null); ok(r.result); };
    r.onerror = () => no(r.error);
    setTimeout(() => no(new Error('資料庫沒有回應')), 15000);
  });
  return dbp;
}
async function withDb(fn) {
  try { return await fn(await db()); } catch (e) {
    if (e?.name === 'QuotaExceededError') throw e;
    dbp?.then((d) => d.close(), () => {});
    dbp = null;
    await new Promise((r) => setTimeout(r, 300));
    try { return await fn(await db()); } catch (e2) { dbp = null; throw e2; }
  }
}
const tx = (store, mode, fn) => withDb((d) => new Promise((ok, no) => {
  const t = d.transaction(store, mode), res = fn(t.objectStore(store));
  t.oncomplete = () => ok(res?.result ?? res);
  t.onerror = t.onabort = () => no(t.error || new Error('資料庫連線中斷'));
}));
const idbAll = () => tx('books', 'readonly', (s) => s.getAll());
const idbPutBook = (b) => tx('books', 'readwrite', (s) => s.put(b));
const idbGetCh = (k) => tx('ch', 'readonly', (s) => s.get(k));

// 讀出來、改、存回去放在同一個交易：背景翻譯和自己改的翻譯不會互相蓋掉；已經刪掉的書也不會又存回來
function modify(store, k, fn) {
  return withDb((d) => new Promise((ok, no) => {
    const t = d.transaction(store, 'readwrite'), s = t.objectStore(store), r = s.get(k);
    let out;
    r.onsuccess = () => {
      if (!r.result) return;
      out = r.result;
      fn(out);
      if (store === 'books') s.put(out); else s.put(out, k);
    };
    t.oncomplete = () => ok(out);
    t.onerror = () => no(t.error);
    t.onabort = () => no(t.error);
  }));
}

export const isMy = (id) => typeof id === 'string' && id.startsWith('my-');
// 以前匯入的書：表格、註腳的數字被當成章，自動併回去（翻譯、校正、讀到哪裡都保留）。每本只做一次
const SPLIT = 1;
async function fixSplit(id) {
  let map = null;
  await withDb((d) => new Promise((ok, no) => {
    map = null;
    const t = d.transaction(['books', 'ch'], 'readwrite'), B = t.objectStore('books'), C = t.objectStore('ch'), r = B.get(id);
    r.onsuccess = () => {
      const b = r.result;
      if (!b || b.split === SPLIT) return;
      const got = [];
      let left = b.chapters.length;
      const done = () => {
        const all = got.every((x) => Array.isArray(x?.lines)), fix = all && regroup(b.chapters.map((c, i) => ({ title: c.title, zh_title: c.zh_title || '', lines: got[i].lines })), b.title);
        b.split = SPLIT;
        if (fix) {
          map = fix.map;
          b.chapters.forEach((c) => C.delete(`${id}/${c.n}`));
          fix.chapters.forEach((c, i) => C.put(c, `${id}/${i + 1}`));
          b.chapters = chMeta(fix.chapters);
        }
        B.put(b);
      };
      if (!left) return done();
      b.chapters.forEach((c, i) => { C.get(`${id}/${c.n}`).onsuccess = (e) => { got[i] = e.target.result; if (!--left) done(); }; });
    };
    t.oncomplete = ok; t.onerror = t.onabort = () => no(t.error);
  }));
  if (!map) return;
  remapSeen(`bk:${id}:`, map);
  try {
    const a = JSON.parse(localStorage.getItem('ep-books') || '{}'), p = a[id], m = p?.ch && map[p.ch - 1];
    if (m) { Object.assign(p, { ch: m[0], line: (p.line || 0) + m[1] }); if (p.line >= 400) (p.ch += Math.floor(p.line / 400)), (p.line %= 400); localStorage.setItem('ep-books', JSON.stringify(a)); }
  } catch {}
}
// 內文的指紋（只看英文字母，不管分章、數字、書名）：一樣就是同一本書
function sigOf(chs) {
  let a = 0x811c9dc5, b = 0x9e3779b9, n = 0;
  for (const c of chs) for (const l of c?.lines || []) for (const x of l.en.toLowerCase()) if (x >= 'a' && x <= 'z') { const k = x.charCodeAt(0); a = Math.imul(a ^ k, 16777619); b = Math.imul(b ^ k, 2654435761) + n | 0; n++; }
  return n ? `${n}-${(a >>> 0).toString(36)}-${(b >>> 0).toString(36)}` : '';
}
let fixing = null;
const fixAll = () => (fixing ||= (async () => {
  for (const b of await idbAll()) {
    if (b.split !== SPLIT) await fixSplit(b.id).catch(() => {});
    if (b.sig === undefined) try {
      const now = (await idbAll()).find((x) => x.id === b.id), chs = [];
      for (const c of now?.chapters || []) chs.push(await idbGetCh(`${b.id}/${c.n}`));
      await modify('books', b.id, (x) => { x.sig = sigOf(chs); });
    } catch {}
  }
})().catch(() => { fixing = null; }));
// 重複匯入的書：[[要留的, 重複的…], …]。留最近在讀的，其次翻得多的
const posAll = () => { try { return JSON.parse(localStorage.getItem('ep-books') || '{}'); } catch { return {}; } };
export function dupeBooks() {
  const by = {}, pos = posAll(), got = (b) => b.chapters.reduce((a, c) => a + c.done * c.lines, 0);
  for (const b of myCached()) if (b.sig) (by[b.sig] ||= []).push(b);
  return Object.values(by).filter((g) => g.length > 1).map((g) => g.sort((a, b) => (pos[b.id]?.t || 0) - (pos[a.id]?.t || 0) || got(b) - got(a)));
}
// 合併成一本：翻好的、自己校正的、譯名、書架、看過的章都併到留下的那本，再刪掉重複的
export async function mergeDupes() {
  await listMy();
  let n = 0;
  for (const [keep, ...rest] of dupeBooks()) {
    const zh = new Map(), names = [...(keep.names || [])];
    for (const b of rest) {
      for (const c of b.chapters) for (const l of (await idbGetCh(`${b.id}/${c.n}`))?.lines || []) if (l.zh && (!zh.has(l.en) || (l.fixed && !zh.get(l.en).fixed))) zh.set(l.en, l);
      for (const x of b.names || []) if (!names.some((y) => y.en === x.en)) names.push(x);
    }
    for (const c of keep.chapters) {
      const d = await modify('ch', `${keep.id}/${c.n}`, (x) => x.lines.forEach((l) => {
        const o = zh.get(l.en);
        if (o && !l.fixed && (o.fixed || !l.zh)) { l.zh = o.zh; delete l.fail; if (o.fixed) l.fixed = true; }
      }));
      if (d) await setDone(keep.id, c.n, d);
    }
    const ren = !keep.renamed && rest.find((b) => b.renamed);
    await modify('books', keep.id, (x) => { x.names = names; });
    if (ren) await renameMy(keep.id, ren.zh, ren.author);
    try {
      const pos = posAll(), fav = JSON.parse(localStorage.getItem('ep-bk-fav') || '[]'), ids = rest.map((b) => b.id);
      for (const b of rest) {
        if (b.chapters.length === keep.chapters.length) for (const c of b.chapters) if (isSeen(`bk:${b.id}:${c.n}`)) markSeen(`bk:${keep.id}:${c.n}`);
        delete pos[b.id];
      }
      localStorage.setItem('ep-books', JSON.stringify(pos));
      if (fav.some((i) => ids.includes(i))) localStorage.setItem('ep-bk-fav', JSON.stringify([...new Set(fav.map((i) => (ids.includes(i) ? keep.id : i)))]));
      if (ids.includes(focus)) focusBook(keep.id);
    } catch {}
    for (const b of rest) { await deleteMy(b.id); n++; }
  }
  return n;
}
let CACHE = null, failed = false;
// 讀不到（資料庫連線斷了）跟「沒有書」不一樣：保留上次的書單，畫面上會說明；must：備份、匯入時一定要讀得到，不然會存成沒有書
export async function listMy(must) {
  await fixAll();
  try { CACHE = (await idbAll()).sort((a, b) => (b.added || 0) - (a.added || 0)); failed = false; } catch {
    failed = true;
    if (must) throw new Error('暫時讀不到你匯入的書，請把 App 關掉再打開一次');
  }
  return CACHE || [];
}
export const myFailed = () => failed;
// 打開 App、切回 App 時重新讀一次，有變就更新畫面
export async function syncMy() {
  const was = CACHE && !failed ? CACHE.map((b) => b.id).join() : null;
  await listMy();
  if (failed || (was ?? '') !== CACHE.map((b) => b.id).join()) fire();
}
document.addEventListener('visibilitychange', () => { if (!document.hidden && CACHE) syncMy(); });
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
// ---------- 備份 ----------
// 每本 { b: 書的資料, ch: [每一章] }；備份檔和雲端備份共用（tools/web.js、cloud.js）
export async function dumpBooks() {
  const out = [];
  for (const b of await listMy(true)) out.push({ b, ch: await Promise.all(b.chapters.map((c) => idbGetCh(`${b.id}/${c.n}`))) });
  return out.filter((x) => x.ch.length && x.ch.every((c) => Array.isArray(c?.lines)));
}
// 還原：手機上沒有的書加回來；已經有的只補上還沒翻的句子和校正，不會被比較舊的備份蓋掉。回傳加回來幾本
export async function restoreBooks(list) {
  const str = (x) => (typeof x === 'string' ? x : ''), have = new Map((await listMy(true)).map((b) => [b.id, b]));
  let n = 0;
  for (const x of Array.isArray(list) ? list : []) {
    const b = x?.b;
    if (!/^my-[\w-]+$/.test(b?.id) || !Array.isArray(x.ch) || !x.ch.length || !x.ch.every((c) => Array.isArray(c?.lines))) continue;
    const old = have.get(b.id);
    if (old) {
      const zh = new Map();
      for (const c of x.ch) for (const l of c.lines) if (str(l?.zh) && (!zh.has(l.en) || l.fixed)) zh.set(l.en, l);
      for (const c of old.chapters) {
        const d = await modify('ch', `${b.id}/${c.n}`, (y) => y.lines.forEach((l) => { const o = zh.get(l.en); if (o && !l.fixed && (o.fixed || !l.zh)) { l.zh = o.zh; delete l.fail; if (o.fixed) l.fixed = true; } }));
        if (d) await setDone(b.id, c.n, d);
      }
      continue;
    }
    const chs = x.ch.map((c) => ({ title: str(c.title), zh_title: str(c.zh_title), lines: c.lines.filter((l) => str(l?.en)).map((l) => ({ en: l.en, zh: str(l.zh), ...(l.para ? { para: true } : {}), ...(l.fixed ? { fixed: true } : {}) })) }));
    try {
      await tx('ch', 'readwrite', (s) => chs.forEach((c, i) => s.put(c, `${b.id}/${i + 1}`)));
      await idbPutBook({ ...b, my: true, title: str(b.title), zh: str(b.zh) || str(b.title), author: str(b.author), desc: str(b.desc), names: Array.isArray(b.names) ? b.names : [], sig: sigOf(chs), chapters: chMeta(chs) });
      n++;
    } catch { throw new Error(`空間不夠，「${str(b.zh)}」沒有加回來`); }
  }
  await listMy();
  fire();
  return n;
}
// 改書名、作者。用檔名當標題的章節（例如「0327725（2）」）跟著改；章節內容、翻譯、讀到哪裡都不動
export async function renameMy(id, name, author) {
  const zh = name.replace(/\s+/g, ' ').trim().slice(0, 120);
  if (!zh) throw new Error('書名不能空白');
  await modify('books', id, (b) => {
    const olds = [b.title, b.zh].filter(Boolean);
    const swap = (t) => { for (const o of olds) if (t?.startsWith(o) && /^(（\d+）)?$/.test(t.slice(o.length))) return zh + t.slice(o.length); return t; };
    b.chapters.forEach((c) => { c.title = swap(c.title); c.zh_title = swap(c.zh_title); });
    b.title = b.zh = zh;
    b.author = author.replace(/\s+/g, ' ').trim().slice(0, 80) || '自己上傳';
    b.renamed = true;
  });
  await listMy();
  fire();
}
const fire = (detail) => window.dispatchEvent(new CustomEvent('ep-mybooks', { detail }));

let again = false; // 剛剛匯入的檔案，書架裡已經有了
export const wasDup = () => again;
export async function importFile(file, onStep = () => {}) {
  again = false;
  if (/\.json$/i.test(file.name)) return importTranslated(file);
  const { title, author, chapters: out, words } = await readBook(file, { pdfjs: /\.pdf$/i.test(file.name) ? await pdfjs?.() : null, onStep });
  const chs = regroup(out, title)?.chapters || out, sig = sigOf(chs), had = sig && (await listMy(true)).find((b) => b.sig === sig);
  if (had) { again = true; return had.id; } // 已經有這本了：不再存一份
  const id = 'my-' + Date.now().toString(36);
  onStep('存進這台裝置…');
  await saveBook({ id, title, author, desc: `自己上傳的書（${file.name}，約 ${words.toLocaleString()} 字）。只存在這台裝置；中文是自動翻譯，讀的時候點句子可以自己修改。` }, out);
  return id;
}
const chMeta = (chs) => chs.map((c, i) => ({ n: i + 1, title: c.title, zh_title: c.zh_title || '', words: c.lines.reduce((x, l) => x + l.en.split(' ').length, 0), lines: c.lines.length, done: doneOf(c.lines) }));
async function saveBook(meta, chs) {
  const { id } = meta;
  chs = regroup(chs, meta.title)?.chapters || chs;
  try {
    await tx('ch', 'readwrite', (s) => chs.forEach((c, i) => s.put({ title: c.title, zh_title: c.zh_title || '', lines: c.lines }, `${id}/${i + 1}`)));
    await idbPutBook({
      my: true, qc: QC, split: SPLIT, added: Date.now(), zh: meta.title, level: '', region: '', kind: '我上傳的書', ...meta, author: meta.author || '自己上傳',
      sig: sigOf(chs), chapters: chMeta(chs),
    });
  } catch { throw new Error('存不下這本書，請先清出一些裝置空間'); }
  await listMy();
  fire();
  translateLoop();
}
// 匯出成檔案：原文、翻譯、自己的校正、人名對照都在裡面，在別台裝置「匯入書籍」選它就能接著讀
export async function exportBook(id) {
  const b = (await listMy()).find((x) => x.id === id);
  if (!b) throw new Error('找不到這本書');
  const chapters = [];
  for (const c of b.chapters) {
    const d = await getMyChapter(id, c.n);
    chapters.push({ title: c.title, zh_title: c.zh_title || '', lines: d.lines.map(({ en, zh, para, fixed }) => ({ en, zh, ...(para ? { para } : {}), ...(fixed ? { fixed } : {}) })) });
  }
  const j = { format: 'ep-book', src: id.replace(/^my-(ai-)?/, ''), title: b.title, author: b.author === '自己上傳' ? '' : b.author, names: b.names || [], chapters };
  return new File([JSON.stringify(j)], `${b.title.replace(/[\\/:*?"<>|]/g, '_').slice(0, 60)}.epbook.json`, { type: 'application/json' });
}
// 「AI 書籍翻譯」頁匯出的檔案：{ format: 'ep-book', src, title, author, names, chapters: [{ title, zh_title, lines }] }
// 同一本再匯入一次＝更新；在 App 裡自己校正過的句子保留。還沒翻的句子由背景翻譯補上
async function importTranslated(file) {
  let j;
  try { j = JSON.parse(await file.text()); } catch { throw new Error('讀不懂這個檔案'); }
  if (j?.format !== 'ep-book' || !Array.isArray(j.chapters) || !j.chapters.length) throw new Error('這不是「AI 書籍翻譯」匯出的檔案');
  const str = (x) => (typeof x === 'string' ? x : '');
  const src = str(j.src).replace(/[^\w-]/g, '') || Date.now().toString(36);
  const old = (await listMy()).find((b) => b.id === 'my-' + src || b.id === 'my-ai-' + src);
  const id = old?.id || 'my-ai-' + src;
  const chs = [], mine = new Map(); // 自己校正過的句子，照原文找（章節重新分過，位置會不同）
  for (const c of old?.chapters || []) for (const l of (await idbGetCh(`${id}/${c.n}`))?.lines || []) if (l.fixed) mine.set(l.en, l);
  for (const c of j.chapters) {
    chs.push({
      title: str(c.title), zh_title: str(c.zh_title),
      lines: (c.lines || []).map((l) => {
        const w = mine.get(l.en);
        return { en: str(l.en), zh: w ? w.zh : str(l.zh), ...(l.para ? { para: true } : {}), ...(w || l.fixed ? { fixed: true } : {}) };
      }),
    });
  }
  const names = (Array.isArray(j.names) ? j.names : []).filter((n) => str(n?.en) && str(n.zh)).map((n) => ({ en: n.en, zh: n.zh, n: 0, alt: (Array.isArray(n.alt) ? n.alt : []).filter(str) }));
  await saveBook({ id, title: str(j.title) || file.name, author: str(j.author), names, titled: chs.every((c) => c.zh_title), desc: '從翻譯檔匯入的書。只存在這台裝置；讀的時候點句子可以自己修改。', ...(old?.renamed ? { title: old.title, author: old.author, renamed: true } : {}) }, chs); // 自己改過的書名，更新時保留
  return id;
}

// ---------- 自動翻譯（在背景一章一章翻） ----------
// 整段一起翻（看得到上下文，he/she、時態比較不會錯），再切回一句一句；對不上的那段、可疑的句子再一句一句翻
const QC = 2; // 翻譯規則的版本：以前匯入的書會照新規則檢查一次，有問題的句子重翻
const MAX_FAIL = 3; // 一句試幾次還是翻不出來就先跳過，不要卡住整本書
const PIECE = 500; // 一次送出的一段最多幾個字元（翻譯介面超過 600 會被截斷）
export function splitZh(t) {
  return (t || '').split(/(?<=[。！？!?…])(?![」』”’）)"'。！？!?…])|(?<=[。！？!?…][」』”’）)"'])(?=[「『“‘("']|\s|$)/).map((x) => x.trim()).filter(Boolean);
}
// 切回來的句數一樣，不代表每句都對得上（可能一句被拆開、另外兩句被併起來）：再看問號和長度比例
export function aligned(en, zh) {
  if (en.length !== zh.length) return false;
  const len = (a) => a.reduce((x, t) => x + t.length, 0);
  const avg = len(zh) / Math.max(1, len(en));
  return en.every((e, i) => {
    if (suspicious(e, zh[i])) return false;
    if (/\?["”’')\]]*$/.test(e) !== /[？?]/.test(zh[i]) && !/\?/.test(e.slice(0, -3))) return false;
    const r = zh[i].length / e.length / avg;
    return e.length < 25 || (r > 0.45 && r < 2.2);
  });
}
// 長句切成幾小段：先在標點，沒有標點就在空格
export function pieces(t) {
  t = norm(t);
  const out = [];
  while (t.length > PIECE) {
    const w = t.slice(0, PIECE);
    let k = Math.max(...['. ', '; ', ': ', '! ', '? '].map((x) => w.lastIndexOf(x)));
    if (k < PIECE * 0.3) k = w.lastIndexOf(', ');
    if (k < PIECE * 0.3) k = w.lastIndexOf(' ');
    if (k < 1) k = PIECE - 1;
    out.push(t.slice(0, k + 1).trim());
    t = t.slice(k + 1).trim();
  }
  if (t) out.push(t);
  return out;
}
async function trLong(texts, opt) {
  const ps = texts.map(pieces);
  const all = ps.flat();
  if (!all.length) return texts.map(() => '');
  const z = (await api.translateMany(all, opt)) || {};
  // 有一小段沒翻到，整句就當成沒翻到，不要存半句（undefined：還沒連上，下次再翻；空字串：連上了但沒有結果）
  return ps.map((p) => (p.some((x) => z[x] === undefined) ? undefined : p.every((x) => z[x]) ? p.map((x) => z[x].trim()).join('') : ''));
}
const BOOK = { book: true }; // 整本書的翻譯不放進共用的翻譯快取，也不用品質差、額度很少的備用翻譯
// lines：[{ i, en, para }]；回傳每一句的中文（翻不出來的是空字串，還沒連上的是 undefined）
export async function translateCtx(lines) {
  const zh = lines.map(() => undefined);
  const groups = [];
  let cur = [], len = 0;
  const cutGroup = () => { if (cur.length) groups.push(cur); cur = []; len = 0; };
  lines.forEach((l, k) => {
    if (!/[A-Za-z]/.test(l.en)) { zh[k] = l.en; cutGroup(); return; } // * * *、數字：不用翻
    if (cur.length && (len + l.en.length > PIECE || l.i !== lines[k - 1].i + 1)) cutGroup();
    cur.push(k); len += l.en.length + 1;
    if (l.para || cur.length >= 6) cutGroup();
  });
  cutGroup();
  if (!groups.length) return zh;
  const res = await trLong(groups.map((g) => g.map((k) => lines[k].en).join(' ')), BOOK);
  const redo = [];
  groups.forEach((g, n) => {
    if (res[n] === undefined) return;
    const parts = g.length === 1 ? [res[n]] : splitZh(res[n]);
    if (g.length === 1 ? !suspicious(lines[g[0]].en, parts[0]) : aligned(g.map((k) => lines[k].en), parts)) g.forEach((k, i) => (zh[k] = parts[i]));
    else redo.push(...g);
  });
  if (redo.length) {
    // 逐句重翻時連不上：已經翻好的先存，這幾句下次再翻
    let z = [];
    try { z = await trLong(redo.map((k) => lines[k].en), BOOK); } catch {}
    redo.forEach((k, i) => { if (z[i] !== undefined) zh[k] = BAD.test(z[i]) ? '' : z[i]; });
  }
  return zh.map((t) => t && tidyZh(t));
}

// ---------- 人名、專有名詞：整本書用同一個譯名 ----------
const NOTNAME = new Set(('I I\'m I\'ll I\'ve I\'d The A An And But Or If He She It They We You His Her Their My Our Your This That These Those There Then When What Who Why How Where Yes No Oh Ah Well Not Now So As At In On Of To For From With By '
  + 'Mr Mrs Ms Miss Dr Sir Madam Lady Lord Captain Colonel Uncle Aunt God Lord Christmas Easter Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June July August September October November December '
  + 'English French German American British Chinese Japanese Chapter Book Part CHAPTER').split(' '));
export function findNames(lines) {
  const cnt = new Map();
  for (const l of lines) {
    // 句首和引號後面的大寫不算，只看句子中間的
    for (const m of l.matchAll(/(?<=[a-z,;]\s|\b(?:Mr|Mrs|Ms|Miss|Dr)\.?\s)[A-Z][a-zà-ÿ]+(?:[’'-][A-Z][a-zà-ÿ]+)?(?:\s[A-Z][a-zà-ÿ]+){0,2}/g)) {
      const w = m[0].split(' ');
      while (w.length && NOTNAME.has(w[0])) w.shift();
      while (w.length && NOTNAME.has(w[w.length - 1])) w.pop();
      if (w.length && w.every((x) => x.length > 1)) cnt.set(w.join(' '), (cnt.get(w.join(' ')) || 0) + 1);
    }
  }
  // New York 的 York 不要另外列；Elizabeth Bennet 的 Elizabeth 常常單獨出現，要列
  for (const [k, n] of cnt) if (k.includes(' ')) for (const w of k.split(' ')) if (cnt.has(w) && cnt.get(w) < n) cnt.delete(w);
  return [...cnt].filter(([, n]) => n >= 3).sort((a, b) => b[1] - a[1]).slice(0, 60).map(([en, n]) => ({ en, n }));
}
// 打開對照表：找出常出現的名字，附上機器翻譯的譯名
export async function bookNames(id) {
  const b = (await listMy()).find((x) => x.id === id);
  if (!b) return [];
  const saved = b.names || [];
  const lines = [];
  for (const c of b.chapters) lines.push(...((await idbGetCh(`${id}/${c.n}`))?.lines || []).map((l) => l.en));
  const found = findNames(lines).filter((x) => !saved.some((s) => s.en === x.en));
  let z = {};
  try { z = (await api.translateMany(found.map((x) => x.en), BOOK)) || {}; } catch {}
  return [...saved.map((s) => ({ ...s })), ...found.map((x) => ({ ...x, zh: '', alt: z[x.en] && cjk(z[x.en]) && !BAD.test(z[x.en]) ? [z[x.en].trim()] : [] }))];
}
// 存對照表，並套用到已經翻好的句子（自己校正過的不動）；回傳改了幾句
export async function saveNames(id, list) {
  const old = Object.fromEntries((((await listMy()).find((x) => x.id === id) || {}).names || []).map((n) => [n.en, n]));
  const names = list.filter((n) => n.en && n.zh).map((n) => {
    const o = old[n.en];
    const alt = [...new Set([...(n.alt || []), ...(o?.alt || []), ...(o && o.zh !== n.zh ? [o.zh] : [])])].filter((a) => a && a !== n.zh);
    return { en: n.en, zh: n.zh, n: n.n || 0, alt };
  });
  const b = await modify('books', id, (x) => { x.names = names; });
  let changed = 0;
  for (const c of b?.chapters || []) {
    await modify('ch', `${id}/${c.n}`, (d) => d.lines.forEach((l) => {
      if (l.fixed || !l.zh) return;
      const t = applyNames(l.en, l.zh, names);
      if (t !== l.zh) { l.zh = t; changed++; }
    }));
  }
  await listMy();
  return changed;
}

async function translateTitles(b) {
  const parts = b.chapters.map((c) => titleParts(c.title));
  const z = await trLong(parts.map((p) => p[1]), BOOK);
  await modify('books', b.id, (x) => {
    x.titled = true;
    x.chapters.forEach((c, i) => {
      const t = cjk(z[i] || '') && !BAD.test(z[i]) ? applyNames(parts[i][1], tidyZh(z[i]), x.names).replace(/[。.]$/, '') : '';
      if (t || (parts[i][0] && !parts[i][1])) c.zh_title = [parts[i][0], t].filter(Boolean).join('　') + (c.title.match(/（\d+）$/)?.[0] || '');
    });
  });
}

// ---------- 背景翻譯 ----------
const pending = (l) => !l.zh && !l.fixed && !(l.fail >= MAX_FAIL);
function doneOf(lines) {
  const left = lines.filter(pending).length;
  return left ? Math.min(0.99, Math.floor((1 - left / lines.length) * 100) / 100) : 1;
}
function setDone(id, n, d) {
  return modify('books', id, (b) => {
    const c = b.chapters.find((x) => x.n === n);
    if (c) c.done = doneOf(d.lines);
  });
}
// 以前匯入的書：備用翻譯的警告文字、沒翻到的、被截斷的長句清掉重翻
async function recheck(b) {
  for (const c of b.chapters) {
    let dirty = false;
    const d = await modify('ch', `${b.id}/${c.n}`, (x) => x.lines.forEach((l) => {
      if (l.fixed || !l.zh) return;
      if (l.en.length > 600 || suspicious(l.en, l.zh)) { l.zh = ''; delete l.fail; dirty = true; }
    }));
    if (d && dirty) await setDone(b.id, c.n, d);
  }
  await modify('books', b.id, (x) => { x.qc = QC; });
}
let running = false, wake = null, first = null, busyUntil = 0;
// 「一次翻完」：這本先翻、螢幕保持亮著（手機鎖起來或切到別的 App，網頁程式會被暫停，翻譯就停了）
let focus = null, lock = null;
const rate = { id: null, t: 0, w: 0 };
const wakeOn = async () => { if (focus && !lock && !document.hidden) try { lock = await navigator.wakeLock?.request('screen'); lock?.addEventListener('release', () => (lock = null)); } catch {} };
document.addEventListener('visibilitychange', () => { if (!document.hidden && focus) wakeOn(), wake?.(); });
export function focusBook(id) {
  focus = id;
  rate.id = null;
  if (id) { wakeOn(); wake?.(); translateLoop(); } else { lock?.release?.().catch(() => {}); lock = null; }
  fire({});
}
// 給畫面看的狀態：在翻哪一本哪一章、等到幾點、大約還要幾分鐘
let now = null;
export function myState(b) {
  const left = b.chapters.reduce((a, c) => a + (c.words || 0) * (1 - c.done), 0), sp = rate.id === b.id && rate.w > 300 ? rate.w / (Date.now() - rate.t) : 0;
  return { focus: focus === b.id, n: running && now?.id === b.id ? now.n : null, other: running && now && now.id !== b.id, wait: myBusy() ? Math.max(1, Math.ceil((busyUntil - Date.now()) / 60000)) : 0, mins: sp ? Math.max(1, Math.ceil(left / sp / 60000)) : 0 };
}
export const retryNow = () => { if (wake) wake(); else translateLoop(); };
const myBusy = () => busyUntil > Date.now(); // 翻譯服務暫時不讓連，正在等
const sleep = (ms) => new Promise((r) => { const t = setTimeout(done, ms); function done() { clearTimeout(t); wake = null; r(); } wake = done; });
// 正在讀的那一章先翻
export function translateFirst(id, n) { first = isMy(id) ? { id, n } : null; if (first) translateLoop(); }
// 整章重翻（自己校正過的不動）
export async function redoChapter(id, n) {
  const d = await modify('ch', `${id}/${n}`, (x) => x.lines.forEach((l) => { if (!l.fixed) { l.zh = ''; delete l.fail; } }));
  if (d) await setDone(id, n, d);
  translateFirst(id, n);
  return d;
}
export async function translateLoop() {
  if (!api?.translateMany) return;
  if (running) return;
  running = true;
  let bad = 0;
  try {
    for (;;) {
      if (!navigator.onLine) break;
      const books = await listMy();
      const old = books.find((x) => x.qc !== QC);
      if (old) { await recheck(old); continue; }
      const open = (x) => x.chapters.some((c) => c.done < 1);
      if (focus && !books.some((x) => x.id === focus && (open(x) || !x.titled))) focusBook(null); // 翻完了
      const b = books.find((x) => x.id === focus) || books.find((x) => x.id === first?.id && open(x)) || books.find((x) => open(x) || !x.titled);
      if (!b) break;
      let saved = false;
      try {
        const c = b.chapters.find((x) => b.id === first?.id && x.n === first.n && x.done < 1) || (b.titled && b.chapters.find((x) => x.done < 1));
        if (!c) { await translateTitles(b); saved = true; } else {
          const k = `${b.id}/${c.n}`;
          const d = await idbGetCh(k);
          let size = 0;
          const part = (d?.lines || []).map((l, i) => ({ i, en: l.en, para: l.para, l })).filter((x) => pending(x.l)).filter((x, i) => i < 100 && (size += x.en.length) < 7000 + (i ? 0 : 1e6));
          now = { id: b.id, n: c.n };
          if (rate.id !== b.id) Object.assign(rate, { id: b.id, t: Date.now(), w: 0 });
          if (!part.length) { await modify('books', b.id, (x) => { x.chapters.find((y) => y.n === c.n).done = 1; }); continue; }
          const zh = await translateCtx(part);
          // 翻的時候使用者可能改過同一章：重新讀、只填還空著的句子
          const saved1 = await modify('ch', k, (x) => part.forEach((p, j) => {
            const l = x.lines[p.i];
            if (!l || !pending(l) || l.en !== p.en) return;
            if (zh[j]) { l.zh = applyNames(l.en, zh[j], b.names); delete l.fail; saved = true; } else if (zh[j] === '') { l.fail = (l.fail || 0) + 1; saved = true; }
          }));
          if (saved) rate.w += part.reduce((a, x) => a + x.en.split(' ').length, 0);
          if (saved1) await setDone(b.id, c.n, saved1);
          await listMy();
          fire({ id: b.id, n: c.n });
        }
      } catch { saved = false; }
      if (saved) { bad = 0; busyUntil = 0; await sleep(300); continue; }
      // 翻譯服務暫時不讓連（一次翻太多）：等一下再試，越等越久，最多 10 分鐘
      const wait = Math.min(600000, 20000 * 2 ** bad++);
      busyUntil = Date.now() + wait;
      fire({});
      await sleep(wait);
      busyUntil = 0;
      rate.id = null; // 等待的時間不算進速度
    }
  } finally { running = false; busyUntil = 0; now = null; fire({}); }
}
window.addEventListener('online', () => { wake?.(); translateLoop(); });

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
    // 清空＝不要自己的翻譯，交給自動翻譯重翻
    const d = await modify('ch', `${book}/${ch}`, (c) => {
      const l = c.lines[i];
      if (!l) return;
      l.zh = zh; delete l.fail;
      if (zh) l.fixed = true; else delete l.fixed;
    });
    if (d) await setDone(book, ch, d);
    if (!zh) translateLoop();
    return d;
  }
  const f = await fixes();
  if (zh) f[`${book}:${ch}:${i}`] = zh; else delete f[`${book}:${ch}:${i}`];
  try { await api?.kvSet?.('bkfix', f); } catch {}
  return null;
}
export async function retranslate(text, book) {
  const [t] = await trLong([text]);
  if (!t || BAD.test(t)) throw new Error('翻譯失敗');
  const b = isMy(book) && myCached().find((x) => x.id === book);
  return applyNames(text, tidyZh(t), b?.names);
}
