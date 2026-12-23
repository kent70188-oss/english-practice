// 讀原文書：txt、md、html、epub、pdf → 一章一章、一句一句；還有章名編號、統一譯名、檢查譯文。
// 只有純計算，不碰網路和資料庫：App（mybooks.js）和「AI 書籍翻譯」頁（tools/ai_book/）用同一份。

export const norm = (t) => (t || '').replace(/\s+/g, ' ').trim();
export const cjk = (t) => (t.match(/[\u4e00-\u9fff]/g) || []).length;

// ---------- 讀檔 ----------
const ABBR = /\b(Mr|Mrs|Ms|Dr|St|Jr|Sr|Prof|Capt|Col|Gen|Lt|Rev|Hon|Mt|vs|e\.g|i\.e|U\.S|U\.K|[A-HJ-Z](?=\.\s*[A-Z])|(?:No|Vol|Ch|Fig|pp?)(?=\.\s*\d))\./g;
export function sentences(p) {
  const t = p.replace(/\s+/g, ' ').trim().replace(ABBR, (m) => m.replace(/\./g, '∯'));
  const out = t.split(/(?<=[.!?…]["”’»)\]]*)\s+(?=["“‘«(\[]*[A-ZÀ-Þ0-9])/).map((s) => s.replace(/∯/g, '.').trim()).filter(Boolean);
  // 太長的句子（詩、清單）再用分號切
  return out.flatMap((s) => (s.length > 420 ? s.split(/(?<=[;:])\s+/) : [s]));
}
// 章節標題：Chapter 3、BOOK II: The Road、Part One、Prologue、單獨一行的 IV 或 12。
// 「Part of me wanted to stay.」這種普通句子不能當成標題
const NUMW = 'one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty';
const HEAD1 = new RegExp(`^(chapter|book|part|section|canto|act|scene|letter|volume)\\s+(?:the\\s+)?(\\d{1,3}|[ivxlc]{1,8}|(?:${NUMW})(?:[- ](?:${NUMW}))?|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|last)\\b(.{0,80})$`, 'i');
export function isHead(p) {
  p = p.replace(/\s+/g, ' ').trim();
  if (!p || p.length > 100) return false;
  const m = p.match(HEAD1);
  if (m) return !m[3] || /^\s*[.:—–-]/.test(m[3]) || (/^\s+["“‘(]?[A-Z0-9]/.test(m[3]) && !/[a-z][.,;]$/.test(m[3]));
  if (/^(prologue|epilogue|preface|introduction|foreword|afterword|conclusion|appendix)\b/i.test(p)) return p.split(' ').length <= 10 && !/[a-z][.,;]$/.test(p);
  return /^(?=[IVXLC])(?:X{0,3}|XL|LX{0,3}|XC|C)(?:IX|IV|V?I{0,3})\.?$/.test(p) || /^\d{1,3}\.?$/.test(p);
}

// ---------- 假的章名 ----------
// 單獨一行的數字常常是表格、註腳、頁碼，不是章名。照 1、2、3… 排、每段有足夠內文的才算
const weakNum = (t) => { t = norm(t).replace(/（\d+）$/, '').replace(/\.$/, ''); return /^\d{1,3}$/.test(t) ? ['d', +t] : /^[IVXLC]+$/.test(t) && isHead(t) ? ['r', toNum(t)] : null; };
const nWords = (c) => c.lines.reduce((a, l) => a + l.en.split(' ').length, 0);
function falseHeads(groups) {
  const bad = new Set(), weak = groups.map((g) => weakNum(g.title)), words = groups.map(nWords);
  const strong = groups.filter((g, i) => !weak[i] && isHead(g.title)).length;
  for (const kind of ['d', 'r']) {
    const at = weak.flatMap((w, i) => (w?.[0] === kind ? [i] : []));
    if (!at.length) continue;
    const v = at.map((i) => weak[i][1]), mid = at.map((i) => words[i]).sort((a, b) => a - b)[at.length >> 1];
    const steps = v.slice(1).filter((x, k) => x === v[k] + 1 || x === 1).length;
    if (at.length > 1 && v[0] <= 2 && steps >= (at.length - 1) * 0.9 && mid >= (strong ? 60 : 5)) continue; // 編號很整齊：真的是章
    // 編號很亂：只挑出照順序、中間隔了夠多內文的
    const ok = [];
    let sum = 0, want = 1, last = -1;
    if (strong < 3) for (const i of at) {
      sum = 0;
      for (let k = Math.max(0, last); k < i; k++) sum += words[k];
      if (weak[i][1] === want && (last < 0 || sum >= 200)) ok.push(i), (last = i), want++;
    }
    for (const i of at) if (ok.length < 3 || !ok.includes(i)) bad.add(i);
  }
  return bad;
}
// 把假的章併回上一章，太長的再分段（每段 400 句）。沒有要改的回傳 null；map：原本第幾章 → [新的第幾章, 從第幾句開始]
export function regroup(chs, bookTitle) {
  const base = (t) => (t || '').replace(/（\d+）$/, ''), groups = [];
  chs.forEach((c, i) => {
    const g = groups.at(-1), k = +(c.title.match(/（(\d+)）$/)?.[1] || 0);
    if (g && k > 1 && base(c.title) === g.title) g.parts.push(i), g.lines.push(...c.lines);
    else groups.push({ title: k === 1 ? base(c.title) : c.title, zh_title: k === 1 ? base(c.zh_title) : c.zh_title || '', lines: [...c.lines], parts: [i] });
  });
  const bad = falseHeads(groups);
  if (!bad.size) return null;
  const out = [], map = [];
  let cur = null;
  const flush = () => {
    if (!cur) return;
    const long = cur.lines.length > 400;
    for (const [i, at] of cur.at) map[i] = [out.length + 1 + Math.floor(at / 400), at % 400];
    for (let k = 0; k < cur.lines.length; k += 400) out.push({ title: long ? `${cur.title}（${k / 400 + 1}）` : cur.title, zh_title: cur.zh_title && long ? `${cur.zh_title}（${k / 400 + 1}）` : cur.zh_title, lines: cur.lines.slice(k, k + 400) });
  };
  groups.forEach((g, gi) => {
    if (!bad.has(gi) || !cur) { flush(); cur = { title: bad.has(gi) ? bookTitle : g.title, zh_title: bad.has(gi) ? '' : g.zh_title, lines: [], at: [] }; }
    if (bad.has(gi)) {
      if (cur.lines.length) cur.lines[cur.lines.length - 1] = { ...cur.lines.at(-1), para: true };
      cur.lines.push({ en: norm(g.title), zh: norm(g.title), para: true }); // 數字留著，只是不當章名
    }
    let off = cur.lines.length;
    for (const i of g.parts) cur.at.push([i, off]), (off += chs[i].lines.length);
    cur.lines.push(...g.lines);
  });
  flush();
  return { chapters: out, map };
}

function textToChapters(text, fallbackTitle) {
  text = text.replace(/\r\n?/g, '\n').replace(/\u00a0/g, ' ');
  // 古騰堡的書頭書尾
  const s = text.search(/\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n/i);
  if (s >= 0) text = text.slice(text.indexOf('\n', s) + 1);
  const e = text.search(/\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG/i);
  if (e >= 0) text = text.slice(0, e);
  // markdown 的 # 標題
  text = text.replace(/^#{1,3}[ \t]+(.+?)[ \t]*#*$/gm, '\n\n\u0001$1\n\n').replace(/^#{4,6}[ \t]+/gm, '');
  const paras = text.split(/\n\s*\n+/).map((p) => p.trim()).filter(Boolean);
  const chs = [];
  let cur = null;
  for (const p of paras) {
    const md = p[0] === '\u0001';
    if (md || (!p.includes('\n') && isHead(p))) {
      cur = { title: p.replace('\u0001', '').replace(/\s+/g, ' ').trim(), paras: [] };
      chs.push(cur);
      continue;
    }
    if (!cur) { cur = { title: fallbackTitle, paras: [] }; chs.push(cur); }
    cur.paras.push(p);
  }
  return chs.filter((c) => c.paras.length);
}
const BLOCK = 'p,div,h1,h2,h3,h4,h5,h6,li,ul,ol,dl,blockquote,section,article,table,tr,pre,figure';
function htmlToChapters(html, fallbackTitle, epub) {
  // xhtml 的 <title/>、<a id="x"/> 用 html 讀會把後面的內文整個吃掉
  html = html.replace(/<(title|script|style|a|span|p|div|i|b|em|strong|td)\b([^<>]*?)\/>/gi, '<$1$2></$1>');
  const doc = new DOMParser().parseFromString(html, 'text/html');
  const docTitle = doc.querySelector('title')?.textContent.replace(/\s+/g, ' ').trim() || '';
  doc.querySelectorAll('script,style,nav,sup a,a sup,.pagenum,.pageno').forEach((x) => x.remove());
  doc.querySelectorAll('br').forEach((x) => x.replaceWith(' '));
  const txt = (n) => n.textContent.replace(/\s+/g, ' ').trim();
  // 用哪一層標題分章：整本書的 html 選第一個出現兩次以上的；epub 一個檔通常就是一章，裡面真的有好幾個「Chapter」才再分
  const hs = [1, 2, 3].map((k) => [...doc.querySelectorAll('h' + k)].map(txt).filter(Boolean));
  let level = epub ? hs.findIndex((h) => h.filter(isHead).length > 1) : hs.findIndex((h) => h.length > 1);
  if (level < 0) level = hs.findIndex((h) => h.length);
  level++;
  const chs = [];
  let cur = null;
  const add = (t) => { if (!t) return; if (!cur) { cur = { title: fallbackTitle, paras: [] }; chs.push(cur); } cur.paras.push(t); };
  const head = (t) => {
    // 「CHAPTER I」下一行才是章名：接在一起
    if (cur && !cur.paras.length && isHead(cur.title) && !isHead(t)) cur.title = `${cur.title}: ${t}`.slice(0, 120);
    else { cur = { title: t.slice(0, 120), paras: [] }; chs.push(cur); }
  };
  const walk = (el) => {
    let run = ''; // 沒有包在 <p> 裡的文字
    const flush = () => { add(run.replace(/\s+/g, ' ').trim()); run = ''; };
    for (const n of el.childNodes) {
      if (n.nodeType === 3) { run += n.data; continue; }
      if (n.nodeType !== 1) continue;
      const tag = n.tagName.toLowerCase();
      if (!n.matches(BLOCK) && !n.querySelector(BLOCK)) { run += n.textContent; continue; }
      flush();
      const t = txt(n);
      if (!t) continue;
      if (/^h[1-6]$/.test(tag)) {
        if (+tag[1] <= level || (cur && !cur.paras.length && isHead(cur.title) && +tag[1] <= 3)) head(t); else add(t);
      } else if (n.querySelector(BLOCK)) walk(n);
      else add(t);
    }
    flush();
  };
  walk(doc.body || doc.documentElement);
  return { title: docTitle, chapters: chs.filter((c) => c.paras.length) };
}
// 舊的 txt 常常不是 UTF-8（例如 Windows-1252），硬用 UTF-8 讀，引號和重音字母會變成 �
export function decodeText(buf) {
  const u = new Uint8Array(buf);
  if (u[0] === 0xff && u[1] === 0xfe) return new TextDecoder('utf-16le').decode(u);
  if (u[0] === 0xfe && u[1] === 0xff) return new TextDecoder('utf-16be').decode(u);
  try { return new TextDecoder('utf-8', { fatal: true }).decode(u); } catch { return new TextDecoder('windows-1252').decode(u); }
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
    if (f.method === 0) return decodeText(data);
    const ds = new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw')));
    return decodeText(await ds.arrayBuffer());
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
  let broken = 0;
  for (const ref of opf.getElementsByTagName('itemref')) {
    const href = items[ref.getAttribute('idref')];
    if (!href) continue;
    let html = null;
    try { html = await get(base + href.split('#')[0]); } catch { broken++; }
    if (!html) continue;
    const r = htmlToChapters(html, '', true);
    if (r.chapters.flatMap((c) => c.paras).join(' ').length < 200) continue; // 封面、版權頁、目錄
    r.chapters.forEach((c) => chs.push({ title: c.title || (r.title && r.title !== title ? r.title : `Part ${chs.length + 1}`), paras: c.paras }));
  }
  if (!chs.length && (broken || (await get('META-INF/encryption.xml').catch(() => null)))) throw new Error('這本電子書有加密保護（DRM），沒辦法讀取內文');
  return { title, author, chapters: chs };
}
// PDF：每頁先組成一行一行，拿掉頁碼和每頁重複的書名、章名，再用行距、縮排判斷段落（跨頁的段落接起來）
export function pdfLinesToText(pages) {
  const strip = (t) => t.replace(/^\s*\d{1,4}\s+|\s+\d{1,4}\s*$/g, '').trim();
  const edge = (pg) => [...new Set([0, 1, pg.length - 2, pg.length - 1])].filter((i) => pg[i]);
  const seen = new Map();
  for (const pg of pages) for (const k of new Set(edge(pg).map((i) => strip(pg[i].text)))) seen.set(k, (seen.get(k) || 0) + 1);
  const kept = new Set();
  const all = [];
  for (const pg of pages) {
    const drop = new Set(), ed = edge(pg);
    for (const i of ed) {
      const t = pg[i].text.trim(), k = strip(t);
      if (/^[-–—\s]*(page\s*)?\d{1,4}[-–—\s]*$/i.test(t) || /^[ivxl]{1,7}$/.test(t)) drop.add(i); // 頁碼
      else if (seen.get(k) >= 3 && k.length < 90) { if (isHead(k) && !kept.has(k)) kept.add(k); else drop.add(i); }
    }
    all.push(pg.filter((_, i) => !drop.has(i)));
  }
  const med = (a) => a.sort((x, y) => x - y)[a.length >> 1] || 0;
  const flat = all.flat();
  const size = med(flat.map((l) => l.size));
  const gap = med(all.flatMap((pg) => pg.slice(1).map((l, i) => pg[i].y - l.y)).filter((g) => g > 0));
  let out = '', prev = null;
  for (const pg of all) {
    const left = med(pg.map((l) => Math.round(l.x)));
    pg.forEach((l, i) => {
      const t = l.text.trim(), big = l.size > size * 1.2;
      const ended = prev && /[.!?:…]["”’)\]]*$/.test(prev.text.trim());
      let brk = !prev || big !== prev.big || isHead(t) || isHead(prev.text);
      if (!brk) brk = i === 0 ? ended : pg[i - 1].y - l.y > gap * 1.45 || pg[i - 1].y < l.y - gap || (ended && l.x > left + size * 0.8 && l.x < left + size * 5);
      if (!prev) out = t;
      else if (brk) out += '\n\n' + t;
      else if (/[A-Za-z]-$/.test(out) && /^[a-z]/.test(t)) out = out.slice(0, -1) + t;
      else out += ' ' + t;
      prev = { text: t, big };
    });
  }
  return out;
}
async function pdfToText(buf, pdfjs, onStep) {
  if (!pdfjs) throw new Error('這個版本不支援 PDF');
  const doc = await pdfjs.getDocument({ data: new Uint8Array(buf) }).promise;
  const pages = [];
  for (let i = 1; i <= doc.numPages; i++) {
    if (i % 20 === 0) onStep(`讀 PDF 第 ${i}/${doc.numPages} 頁…`);
    const page = await doc.getPage(i);
    const c = await page.getTextContent();
    const lines = [];
    let cur = null;
    for (const it of c.items) {
      if (!it.transform) continue;
      const [x, y] = [it.transform[4], it.transform[5]], size = Math.hypot(it.transform[2], it.transform[3]) || it.height || 0;
      if (cur && Math.abs(y - cur.y) <= Math.max(2, cur.size * 0.4)) {
        if (x - cur.end > cur.size * 0.2 && !/\s$/.test(cur.text) && !/^\s/.test(it.str)) cur.text += ' ';
        cur.text += it.str; cur.end = x + (it.width || 0);
      } else if (it.str.trim()) { cur = { text: it.str, x, y, size, end: x + (it.width || 0) }; lines.push(cur); }
    }
    pages.push(lines.filter((l) => l.text.trim()));
    page.cleanup?.();
  }
  return pdfLinesToText(pages);
}

// 回傳 { title, author, words, chapters: [{ title, lines: [{ en, zh: '', para }] }] }
export async function readBook(file, { pdfjs, onStep = () => {} } = {}) {
  const name = file.name.replace(/\.[^.]+$/, '');
  const ext = (file.name.match(/\.([^.]+)$/)?.[1] || '').toLowerCase();
  onStep('讀檔中…');
  let title = name, author = '', chs;
  if (ext === 'epub') {
    const r = await epubToChapters(await file.arrayBuffer());
    title = r.title || name; author = r.author; chs = r.chapters;
  } else if (ext === 'pdf') {
    chs = textToChapters(await pdfToText(await file.arrayBuffer(), pdfjs, onStep), name);
  } else if (ext === 'html' || ext === 'htm' || ext === 'xhtml') {
    const r = htmlToChapters(decodeText(await file.arrayBuffer()), name);
    title = r.title || name; chs = r.chapters;
  } else if (ext === 'txt' || ext === 'md' || ext === '') {
    const t = decodeText(await file.arrayBuffer());
    const m = t.match(/^Title:\s*(.+)$/m), a = t.match(/^Author:\s*(.+)$/m);
    if (m) title = m[1].trim();
    if (a) author = a[1].trim();
    chs = textToChapters(t.replace(/^(Title|Author|Translator|Release [Dd]ate|Language|Credits|Produced by|Character set encoding|Most recently updated):.*$/gm, ''), name);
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
  const fix = regroup(out, title);
  if (fix) out.splice(0, out.length, ...fix.chapters.map(({ zh_title, ...c }) => c));
  const words = out.reduce((a, c) => a + c.lines.reduce((x, l) => x + l.en.split(' ').length, 0), 0);
  if (/[\u4e00-\u9fff]/.test(out[0].lines.slice(0, 20).map((l) => l.en).join('')) && !/[a-z]{3}/i.test(out[0].lines[0].en)) throw new Error('看起來不是英文書；目前只能匯入英文原文，翻成繁體中文');
  return { title, author, words, chapters: out };
}

// ---------- 章名 ----------
const NUMS = Object.fromEntries(NUMW.split('|').map((w, i) => [w, i < 20 ? i + 1 : (i - 17) * 10]));
Object.assign(NUMS, { first: 1, second: 2, third: 3, fourth: 4, fifth: 5, sixth: 6, seventh: 7, eighth: 8, ninth: 9, tenth: 10 });
const KINDS = { chapter: '章', book: '卷', part: '部', section: '節', canto: '歌', act: '幕', scene: '場', letter: '封信', volume: '冊' };
function toNum(t) {
  t = t.toLowerCase();
  if (/^\d+$/.test(t)) return +t;
  if (NUMS[t]) return NUMS[t];
  const two = t.split(/[- ]/);
  if (two.length === 2 && NUMS[two[0]] >= 20 && NUMS[two[1]] < 10) return NUMS[two[0]] + NUMS[two[1]];
  if (!/^[ivxlc]+$/.test(t)) return 0;
  const v = { i: 1, v: 5, x: 10, l: 50, c: 100 };
  return [...t].reduce((a, c, i) => a + (v[c] < (v[t[i + 1]] || 0) ? -v[c] : v[c]), 0);
}
// 「CHAPTER IV: THE ROAD」→ ['第 4 章', 'The Road']：編號自己換，只有章名送去翻
export function titleParts(t) {
  t = norm(t).replace(/（\d+）$/, '');
  const m = t.match(HEAD1), n = m && toNum(m[2]);
  let pre = '', rest = t;
  if (n) { pre = `第 ${n} ${KINDS[m[1].toLowerCase()]}`; rest = m[3].replace(/^[\s.:—–-]+/, ''); }
  else if (isHead(t) && toNum(t.replace('.', ''))) { pre = `第 ${toNum(t.replace('.', ''))} 章`; rest = ''; }
  if (rest && !/[a-z]/.test(rest)) rest = rest.toLowerCase().replace(/(^|\s)[a-z]/g, (x) => x.toUpperCase()); // 全大寫的章名機器常常不翻
  return [pre, rest];
}

// ---------- 統一譯名 ----------
const reEsc = (t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
// names：[{ en, zh: 要用的譯名, alt: [機器翻譯可能會寫成的樣子] }]；只改原文真的有那個名字的句子
export function applyNames(en, zh, names) {
  if (!zh || !names?.length) return zh;
  // 先把所有要換的位置找好、一次換完，才不會把剛換好的字又換一次
  const map = new Map();
  for (const n of [...names].sort((a, b) => b.en.length - a.en.length)) {
    if (!n.zh || !new RegExp(`(?<![A-Za-z])${reEsc(n.en)}(?![A-Za-z])`).test(en)) continue;
    if (!map.has(n.zh)) map.set(n.zh, n.zh);
    for (const a of n.alt || []) if (a && a.length > 1 && !map.has(a)) map.set(a, n.zh);
    if (!map.has(n.en)) map.set(n.en, n.zh);
  }
  if (!map.size) return zh;
  const keys = [...map.keys()].sort((a, b) => b.length - a.length);
  const re = new RegExp(keys.map((k) => (/^[A-Za-z]/.test(k) ? `(?<![A-Za-z])${reEsc(k)}(?![A-Za-z])` : reEsc(k))).join('|'), 'g');
  return zh.replace(re, (m) => map.get(m));
}

// ---------- 檢查譯文 ----------
// 免費翻譯額度用完時，回來的「譯文」其實是警告文字
export const BAD = /MYMEMORY WARNING|QUERY LENGTH LIMIT|INVALID (SOURCE|TARGET) LANGUAGE|YOU USED ALL AVAILABLE FREE/i;
export function suspicious(en, zh) {
  en = (en || '').trim(); zh = (zh || '').trim();
  if (!/[A-Za-z]{2}/.test(en)) return false;
  if (!zh || BAD.test(zh)) return true;
  const n = cjk(zh);
  if (!n) return true;
  const latin = (zh.match(/[A-Za-z]/g) || []).length, letters = (en.match(/[A-Za-z]/g) || []).length;
  if (latin > Math.max(12, n)) return true;
  if (letters >= 40 && n < letters * 0.12) return true;
  if (letters >= 8 && n > letters * 1.6 + 10) return true;
  return false;
}
// 標點統一成台灣的寫法
export function tidyZh(t) {
  return (t || '').replace(/“/g, '「').replace(/”/g, '」')
    .replace(/([\u4e00-\u9fff」』）])\s*,\s*(?=[\u4e00-\u9fff「『（])/g, '$1，')
    .replace(/([\u4e00-\u9fff」』）])\s*([?!])/g, (m, a, b) => a + (b === '?' ? '？' : '！'))
    .replace(/([\u4e00-\u9fff，。！？；：」』])\s+(?=[\u4e00-\u9fff「『，。！？；：」』])/g, '$1').trim();
}
