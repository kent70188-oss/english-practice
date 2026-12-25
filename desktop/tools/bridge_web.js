// 手機網頁版：沒有 Python 後端。考卷、聽力、逐字稿、翻譯都是事先下載好放在 data/ 的靜態檔案；
// 自己的紀錄（錯題、單字、成績、設定）存在這支手機的瀏覽器裡（localStorage）。
import { snapVersion, snapWarm } from './web_snap.js';
window.EP_WEB = true;
const VERSION = '__VERSION__';
snapVersion(VERSION);
setTimeout(() => snapWarm(['data/books/index.json', 'lessons.json', 'drills.json', 'dialogs.json', 'wordspace.json', 'v7000.json', 'scenes.json', 'videos.json']), 6000);
const DATA = 'data/';
const mem = {};
const read = (k, d) => {
  if (k in mem) return structuredClone(mem[k]);
  try {
    const v = localStorage.getItem('ep-' + k);
    return v == null ? d : JSON.parse(v);
  } catch {
    return d;
  }
};
// 可以丟掉的快取（之後會重新抓）：手機的儲存空間（約 5 MB）滿了時先清這些，
// 免得單字測驗進度、錯題本這些重要資料存不進去（以前存不進去也不會說，進度就像不見了）
const CACHE_KEY = /^(ep-translations|ep-dict-online|ep-zh-|tr-pauses:)/;
function freeSpace() {
  const ks = Object.keys(localStorage).filter((k) => CACHE_KEY.test(k));
  ks.sort((a, b) => (localStorage.getItem(b) || '').length - (localStorage.getItem(a) || '').length);
  for (const k of ks.slice(0, Math.max(1, Math.ceil(ks.length / 2)))) localStorage.removeItem(k);
  return ks.length > 0;
}
const write = (k, v) => {
  mem[k] = structuredClone(v);
  const s = JSON.stringify(v);
  for (let tries = 0; tries < 4; tries++) {
    try {
      localStorage.setItem('ep-' + k, s);
      return v;
    } catch {
      if (CACHE_KEY.test('ep-' + k)) return v; // 快取本身存不下就算了
      if (!freeSpace()) break;
    }
  }
  if (!CACHE_KEY.test('ep-' + k)) window.dispatchEvent(new CustomEvent('ep-save-fail', { detail: k }));
  return v;
};
const NO = (what) => Promise.reject(new Error(`手機版沒有「${what}」，請用電腦版。`));
const cacheJ = new Map();
// 壓縮過的資料（字典、單字例句：path.gz）。舊手機（iOS 16.4 以前）沒有內建解壓縮，用下面的 inflate
const MEDIA = '../english-practice-media/'; // 音檔倉庫（考卷聽力、例句語音），網址開頭一樣，算同一個網站
let movedList = null;
async function mediaMoved() { // 哪些聽力音檔已經搬到音檔倉庫；剛抓到、還沒搬過去的新考卷先從 data/ 讀
  if (movedList) return movedList;
  const j = await fetch(MEDIA + 'media/index.json').then((r) => (r.ok ? r.json() : null)).catch(() => null);
  return Array.isArray(j) ? (movedList = new Set(j)) : null;
}
async function getGz(url) {
  const r = await fetch(url + '.gz').catch(() => null);
  if (!r?.ok) return fetch(url); // 還沒換成壓縮檔，或沒網路時手機裡存的是以前那份
  const b = new Uint8Array(await r.arrayBuffer());
  if (b[0] !== 0x1f || b[1] !== 0x8b) return new Response(b); // 伺服器已經先解開了
  if (window.DecompressionStream) return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip')));
  return new Response(inflate(b.subarray(10), new DataView(b.buffer).getUint32(b.length - 4, true)));
}
// 最簡單的 deflate 解壓縮（RFC 1951）；size＝解開後的大小
function inflate(src, size) {
  const out = new Uint8Array(size);
  let pos = 0, bit = 0, o = 0;
  const bits = (n) => { let v = 0; for (let i = 0; i < n; i++) { v |= ((src[pos] >> bit) & 1) << i; if (++bit === 8) (bit = 0), pos++; } return v; };
  const table = (lens) => { // 每種長度有幾個碼、依序是哪些符號
    const count = new Uint16Array(16), offs = new Uint16Array(16), sym = new Uint16Array(lens.length);
    for (const l of lens) count[l]++;
    count[0] = 0;
    for (let i = 1; i < 16; i++) offs[i] = offs[i - 1] + count[i - 1];
    lens.forEach((l, i) => { if (l) sym[offs[l]++] = i; });
    return { count, sym };
  };
  const decode = ({ count, sym }) => {
    let code = 0, first = 0, index = 0;
    for (let l = 1; l < 16; l++) {
      code |= bits(1);
      if (code - count[l] < first) return sym[index + code - first];
      index += count[l]; first = (first + count[l]) << 1; code <<= 1;
    }
    throw new Error('壓縮檔壞了');
  };
  const LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258];
  const LX = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
  const DB = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577];
  for (let last = 0; !last;) {
    last = bits(1);
    const type = bits(2);
    if (type === 0) {
      if (bit) (bit = 0), pos++;
      const n = src[pos] | (src[pos + 1] << 8);
      out.set(src.subarray(pos + 4, pos + 4 + n), o); pos += 4 + n; o += n;
      continue;
    }
    let lit, dist;
    if (type === 1) {
      lit = table(Array.from({ length: 288 }, (_, i) => (i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8)));
      dist = table(Array(30).fill(5));
    } else {
      const nl = bits(5) + 257, nd = bits(5) + 1, nc = bits(4) + 4, cl = Array(19).fill(0), lens = [];
      for (let i = 0; i < nc; i++) cl[[16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15][i]] = bits(3);
      const ct = table(cl);
      while (lens.length < nl + nd) {
        const s = decode(ct);
        if (s < 16) { lens.push(s); continue; }
        const v = s === 16 ? lens[lens.length - 1] : 0;
        for (let n = s === 16 ? 3 + bits(2) : s === 17 ? 3 + bits(3) : 11 + bits(7); n > 0; n--) lens.push(v);
      }
      lit = table(lens.slice(0, nl)); dist = table(lens.slice(nl));
    }
    for (let s = decode(lit); s !== 256; s = decode(lit)) {
      if (s < 256) { out[o++] = s; continue; }
      const n = LB[s - 257] + bits(LX[s - 257]), d = decode(dist), back = DB[d] + bits(d < 4 ? 0 : (d >> 1) - 1);
      for (let i = 0; i < n; i++, o++) out[o] = out[o - back];
    }
  }
  return out;
}
window.EP_GZ = getGz;
// 清單先用手機裡的，網站有新的時 web_snap.js 會通知：丟掉記住的舊資料，請畫面更新（app.js）
addEventListener('ep-new', (e) => {
  cacheJ.delete(e.detail);
  dispatchEvent(new CustomEvent('ep-data', { detail: e.detail }));
});
async function getJSON(path, fallback, get = fetch) {
  if (cacheJ.has(path)) return cacheJ.get(path);
  const p = get(DATA + path)
    .then((r) => (r.ok ? r.json() : fallback === undefined ? Promise.reject(new Error('找不到資料')) : fallback))
    .catch((e) => {
      cacheJ.delete(path);
      if (fallback !== undefined) return fallback;
      throw e;
    });
  cacheJ.set(path, p);
  return p;
}
// 考卷 PDF 2026-12-25 起搬到音檔倉庫（主倉庫網站快滿）：先讀 data/，沒有再讀那邊（剛抓到的新考卷還在 data/）
const getBytes = async (path) => {
  for (const base of path.startsWith('papers/') ? [MEDIA, DATA] : [DATA]) {
    const r = await fetch(base + path).catch(() => null);
    if (r?.ok) return new Uint8Array(await r.arrayBuffer());
  }
  return null;
};
async function sha16(s) {
  const h = await crypto.subtle.digest('SHA-1', new TextEncoder().encode(s));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, '0')).join('').slice(0, 16);
}

// ---------- 離線字典（依前兩個字母分檔） ----------
const dkey = (w) => (w.slice(0, 2) + '__').slice(0, 2).replace(/[^a-z]/g, '_');
const shard = (kind, w) => getJSON(`dict/${kind}-${dkey(w)}.json`, {}, getGz);
const glossText = (zh) => {
  if (!zh?.length) return '';
  return zh[0].text.split(/[;；,，]/).map((x) => x.trim()).filter(Boolean).slice(0, 2).join('、').slice(0, 40);
};
async function row(w) {
  const r = (await shard('w', w))[w];
  if (!r) return null;
  const [phon, zh, en, levels, forms, kind] = r;
  return { word: w, phon, zh, en, levels: levels ? levels.split(' ') : [], forms, kind: kind || (w.includes(' ') ? 'phrase' : 'word'), phrases: w.includes(' ') ? [] : await related(w) };
}
async function related(w) {
  return ((await shard('p', w))[w] || []).map(([word, gloss]) => ({ word, gloss }));
}
async function baseOf(tok) {
  return (await shard('f', tok))[tok]?.[0] || tok;
}
async function lookup(word) {
  // 考卷 PDF 的連字號常常是長破折號（landing–gear）：一律換成一般的 -
  let w = dashFix(word).trim().toLowerCase().replace(/\s+/g, ' ').replace(/^[^a-z]+|[^a-z]+$/g, '');
  if (!w) return null;
  const hit = await row(w);
  if (hit) return hit;
  if (w.includes(' ')) {
    const toks = w.split(' ');
    for (const t of [toks, [await baseOf(toks[0]), ...toks.slice(1)]]) {
      for (let n = t.length; n > 1; n--) {
        const cand = t.slice(0, n).join(' ');
        const h = await row(cand);
        if (h) return cand !== w ? { ...h, from: { word: w, kind: '片語' } } : h;
        if (n === 2)
          for (const holder of ['sb', 'sth']) {
            const h2 = await row(`${t[0]} ${holder} ${t[1]}`);
            if (h2) return { ...h2, from: { word: w, kind: '片語' } };
          }
      }
    }
    return null;
  }
  const f = (await shard('f', w))[w];
  if (f) {
    const b = await row(f[0]);
    if (b) return { ...b, from: { word: w, kind: f[1] } };
  }
  for (const [suf, rep] of [['ies', 'y'], ['es', ''], ['s', ''], ['ed', ''], ['ed', 'e'], ['ing', ''], ['ing', 'e'], ['ly', '']]) {
    if (w.endsWith(suf) && w.length > suf.length + 2) {
      const b = await row(w.slice(0, -suf.length) + rep);
      if (b) return { ...b, from: { word: w, kind: '變化形' } };
    }
  }
  // 有連字號的字（landing-gear、well-known）：字典裡常常寫成分開或連在一起
  if (w.includes('-')) {
    for (const v of [w.replace(/-/g, ' '), w.replace(/-/g, '')]) {
      const h = await lookup(v);
      if (h) return h.from ? h : { ...h, from: { word: w, kind: '寫法' } };
    }
  }
  return null;
}
// 線上字典：landing-gear 查不到就用 landing gear 再查一次
async function onlineAny(w0) {
  const w = dashFix(w0).trim().toLowerCase().replace(/^[^a-z]+|[^a-z]+$/g, '');
  return (await onlineLookup(w)) || (w.includes('-') ? await onlineLookup(w.replace(/-/g, ' ')) : null);
}
const dashFix = (t) => (t || '').replace(/[\u2010-\u2015\u2212]/g, '-');
// 內建字典查不到（新的詞彙）：上網查英英字典（Free Dictionary API，資料來自維基詞典），再翻成中文，查過的存在手機裡
async function onlineLookup(w) {
  const cache = read('dict-online', {});
  await s2tReady;
  if (cache[w] !== undefined) return twDeep(cache[w]);
  let entry = null;
  try {
    const r = await fetch('https://api.dictionaryapi.dev/api/v2/entries/en/' + encodeURIComponent(w));
    if (r.ok) {
      const j = (await r.json())[0];
      const POS = { noun: '名詞', verb: '動詞', adjective: '形容詞', adverb: '副詞', preposition: '介系詞', conjunction: '連接詞', pronoun: '代名詞', interjection: '感嘆詞' };
      const means = (j.meanings || []).slice(0, 4);
      const defs = means.map((m) => m.definitions?.[0]?.definition || '').filter(Boolean);
      let zh = {};
      try { zh = await translateMany(defs); } catch {}
      entry = {
        word: w, phon: (j.phonetic || j.phonetics?.find((p) => p.text)?.text || '').replace(/^\/|\/$/g, ''),
        zh: means.map((m) => ({ pos: POS[m.partOfSpeech] || m.partOfSpeech, text: zh[(m.definitions?.[0]?.definition || '').replace(/\s+/g, ' ').trim()] || m.definitions?.[0]?.definition || '' })),
        en: means.map((m) => ({ pos: m.partOfSpeech, text: m.definitions?.[0]?.definition || '' })),
        levels: [], forms: {}, kind: w.includes(' ') ? 'phrase' : 'word', phrases: [], online: true,
      };
    }
  } catch {
    return null; // 沒網路：下次再查
  }
  const all = { ...cache, [w]: entry };
  const ks = Object.keys(all);
  write('dict-online', ks.length > 600 ? Object.fromEntries(ks.slice(-400).map((k) => [k, all[k]])) : all);
  return entry;
}
const index = () => getJSON('dict/index.json', [], getGz); // [字, 簡短中文, kind, 有級數, 中文]
async function searchWords(q, limit = 60) {
  q = (q || '').trim().toLowerCase();
  if (!q) return [];
  const idx = await index();
  if (/[a-z]/.test(q)) {
    const rows = idx.filter((r) => r[0].startsWith(q));
    rows.sort((a, b) => (b[0] === q) - (a[0] === q) || (a[2] === 'phrase') - (b[2] === 'phrase') || b[3] - a[3] || a[0].length - b[0].length || (a[0] < b[0] ? -1 : 1));
    const out = rows.slice(0, limit).map((r) => ({ word: r[0], gloss: r[1], kind: r[2] }));
    const base = await lookup(q);
    if (base && !out.some((o) => o.word === base.word)) out.unshift({ word: base.word, gloss: glossText(base.zh), kind: base.kind, from: q });
    return out;
  }
  const rows = idx.filter((r) => r[4].includes(q));
  rows.sort((a, b) => (a[2] === 'phrase') - (b[2] === 'phrase') || b[4].startsWith(q) - a[4].startsWith(q) || b[3] - a[3] || a[0].length - b[0].length);
  return rows.slice(0, limit).map((r) => ({ word: r[0], gloss: r[1], kind: r[2] }));
}
async function searchPhrases(q, limit = 60) {
  q = (q || '').trim().toLowerCase();
  if (!q) return [];
  const idx = (await index()).filter((r) => r[2] === 'phrase');
  let rows;
  if (/[a-z]/.test(q)) {
    const toks = q.split(/\s+/);
    const alt = [(await baseOf(toks[0])), ...toks.slice(1)].join(' ');
    rows = idx.filter((r) => r[0].startsWith(q) || r[0].includes(' ' + q) || r[0].startsWith(alt));
    rows.sort((a, b) => b[0].startsWith(q) - a[0].startsWith(q) || a[0].length - b[0].length);
  } else {
    rows = idx.filter((r) => r[4].includes(q));
    rows.sort((a, b) => b[4].startsWith(q) - a[4].startsWith(q) || a[0].length - b[0].length);
  }
  return rows.slice(0, limit).map((r) => ({ word: r[0], gloss: r[1] }));
}

// ---------- 簡體 → 繁體（台灣用字）：跟電腦版一樣用 OpenCC 的對照表（data/s2t.json），手機上翻譯出來的中文一律轉成繁體 ----------
let S2T = null;
const s2tReady = getJSON('s2t.json', null).then((d) => {
  if (!d) return;
  const map = new Map(Object.entries(d.m));
  const maxLen = Math.max(1, ...Object.keys(d.p).map((k) => [...k].length));
  S2T = { map, p: d.p, maxLen };
});
const CJK = /[\u3400-\u9fff]/;
// 大陸用語 → 台灣用語（跟 core/s2t.py 的 TW_TERMS 一樣）
const TW_TERMS = [
  [/(\d)\s*平方米/g, '$1平方公尺'], [/(\d)\s*立方米/g, '$1立方公尺'], [/(\d)\s*厘米/g, '$1公分'], [/(\d)\s*毫米/g, '$1公釐'],
  [/(\d)\s*千米/g, '$1公里'], [/(\d)\s*米(?![飯粉糕酒])/g, '$1公尺'],
  ...[['要么', '要嘛'], ['答复', '答覆'], ['反复', '反覆'], ['視頻', '影片'], ['軟件', '軟體'], ['硬件', '硬體'], ['網絡', '網路'], ['互聯網', '網際網路'], ['數據庫', '資料庫'], ['鼠標', '滑鼠'], ['短信', '簡訊'], ['打印', '列印'], ['屏幕', '螢幕'], ['激光', '雷射'], ['服務器', '伺服器'], ['智能手機', '智慧型手機'], ['數碼', '數位'], ['博客', '部落格'], ['鏈接', '連結'], ['默認', '預設'], ['出租車', '計程車'], ['自行車', '腳踏車'], ['西紅柿', '番茄'], ['菠蘿', '鳳梨'], ['酸奶', '優格'], ['方便面', '泡麵'], ['土豆泥', '馬鈴薯泥'], ['U盤', '隨身碟'], ['充電寶', '行動電源'], ['播客', 'Podcast'], ['澳大利亞', '澳洲'], ['印度尼西亞', '印尼'], ['新西蘭', '紐西蘭'], ['悉尼', '雪梨'], ['堪培拉', '坎培拉'], ['珀斯', '伯斯'], ['繫統', '系統'], ['信息', '訊息'], ['托託', '托托'], ['質量', '品質'], ['登錄', '登入'], ['賬戶', '帳戶']].map(([a, b]) => [new RegExp(a, 'g'), b]),
];
const twTerms = (t) => TW_TERMS.reduce((x, [r, b]) => x.replace(r, b), t);
function tw(text) {
  if (!text || typeof text !== 'string' || !CJK.test(text)) return text;
  if (!S2T) return twTerms(text);
  const ch = [...text]; // 用「字」來算（有些中文字在 JavaScript 裡佔兩格）
  let out = '';
  for (let i = 0; i < ch.length; ) {
    let hit = false;
    for (let L = Math.min(S2T.maxLen, ch.length - i); L > 1; L--) {
      const v = S2T.p[ch.slice(i, i + L).join('')];
      if (v) { out += v; i += L; hit = true; break; }
    }
    if (!hit) { out += S2T.map.get(ch[i]) || ch[i]; i++; }
  }
  return twTerms(out);
}
const twDeep = (o) => (typeof o === 'string' ? tw(o) : Array.isArray(o) ? o.map(twDeep) : o && typeof o === 'object' ? Object.fromEntries(Object.entries(o).map(([k, v]) => [k, twDeep(v)])) : o);

// ---------- 翻譯：先找事先翻好的，沒有就在手機上直接連翻譯服務 ----------
const tcache = () => read('translations', {});
const inflight = new Map();
// ---------- 沒網路時的翻譯：用 App 裡已經翻好的句子（例句、教學、對話、場景、看過或下載的逐字稿）----------
const KNOWN = new Map();
const knorm = (t) => (t || '').toLowerCase().replace(/[“”"‘’]/g, "'").replace(/[^a-z0-9' ]+/g, ' ').replace(/\s+/g, ' ').trim();
const KCJK = /[一-鿿]/;
function addKnown(en, zh) {
  if (typeof en !== 'string' || typeof zh !== 'string' || !zh || !KCJK.test(zh) || !/[A-Za-z]/.test(en)) return;
  const k = knorm(en);
  if (k && k.includes(' ') && !KNOWN.has(k)) KNOWN.set(k, { en: en.trim(), zh: tw(zh) });
}
function walkKnown(o, depth = 0) {
  if (!o || typeof o !== 'object' || depth > 8) return;
  if (Array.isArray(o)) {
    for (let i = 0; i + 1 < o.length; i++) if (typeof o[i] === 'string' && typeof o[i + 1] === 'string' && !KCJK.test(o[i])) addKnown(o[i], o[i + 1]);
    for (const x of o) if (x && typeof x === 'object') walkKnown(x, depth + 1);
    return;
  }
  if (typeof o.en === 'string' && typeof o.zh === 'string') addKnown(o.en, o.zh);
  for (const v of Object.values(o)) if (v && typeof v === 'object') walkKnown(v, depth + 1);
}
let knownBase = null;
function loadKnownBase() {
  if (!knownBase) {
    knownBase = (async () => {
      await s2tReady;
      const app = ['lessons.json', 'dialogs.json', 'scenes.json'];
      for (const f of app) walkKnown(await fetch(f).then((r) => r.json()).catch(() => null));
      walkKnown(await getJSON('v7000_ex.json', {}, getGz).catch(() => ({})));
      // 下載到手機（或看過）的逐字稿
      try {
        for (const name of await caches.keys()) {
          const c = await caches.open(name);
          for (const req of await c.keys()) if (/\/podcast\/tr\/[0-9a-f]+\.json/.test(req.url)) walkKnown(await (await c.match(req)).json().catch(() => null));
        }
      } catch {}
    })();
  }
  return knownBase;
}
async function offlineSentence(t) {
  await loadKnownBase();
  const k = knorm(t);
  if (!k) return null;
  const hit = KNOWN.get(k);
  if (hit) return { ...hit, exact: true };
  // 反白的是一句話的一部分（至少 3 個字）→ 給整句的翻譯
  if (k.split(' ').length >= 3) {
    for (const v of KNOWN.values()) if (knorm(v.en).includes(k)) return { ...v, exact: false };
  }
  return null;
}

// MyMemory 免費額度用完時，會把警告文字放在「譯文」欄位，不能當成翻譯
const BAD_ZH = /MYMEMORY WARNING|QUERY LENGTH LIMIT|INVALID (SOURCE|TARGET) LANGUAGE|YOU USED ALL AVAILABLE FREE/i;
// book：在背景翻整本書。多等一下 Google，連不上就回傳 null（之後再試），不用額度很少的備用翻譯
// 對半分開再翻，到對得上為止（比一句一句翻少連很多次）
async function halves(lines) {
  const h = lines.length >> 1, a = await liveTranslate(lines.slice(0, h), true), b = a && (await liveTranslate(lines.slice(h), true));
  return a && [...a, ...(b || Array(lines.length - h))];
}
async function liveTranslate(lines, book) {
  const q = lines.join('\n');
  try {
    const u = 'https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=zh-TW&dt=t&q=' + encodeURIComponent(q);
    // 4 秒沒回應就改用備用翻譯，不要一直等
    const r = await fetch(u, { signal: AbortSignal.timeout?.(book ? 15000 : 4000) });
    if (r.ok) {
      const j = await r.json();
      const zh = j[0].map((x) => x[0]).join('');
      const parts = zh.split('\n');
      if (parts.length === lines.length) return parts.map((s) => s.trim());
      if (lines.length === 1) return [zh.trim()];
      if (book) return await halves(lines); // 行數對不上
    } else if (book && lines.length > 1 && [400, 413, 414].includes(r.status)) return await halves(lines); // 網址太長
  } catch {}
  if (book) return null;
  // 備用：MyMemory（一次一句）
  const out = [];
  for (const t of lines) {
    try {
      const r = await fetch('https://api.mymemory.translated.net/get?langpair=en|zh-TW&q=' + encodeURIComponent(t.slice(0, 480)), { signal: AbortSignal.timeout?.(6000) });
      const z = r.ok ? (await r.json()).responseData?.translatedText || '' : '';
      out.push(BAD_ZH.test(z) ? '' : z);
    } catch {
      out.push('');
    }
  }
  return out;
}
async function translateMany(texts, { book = false } = {}) {
  await s2tReady;
  texts = (texts || []).map((t) => (t || '').replace(/\s+/g, ' ').trim().slice(0, 600));
  const cache = tcache();
  const pre = await getJSON('translations.json', {});
  const out = {};
  const todo = [];
  for (const t of texts) {
    if (!t) continue;
    const had = BAD_ZH.test(cache[t] || '') ? pre[t] : cache[t] || pre[t];
    if (had) out[t] = tw(had);
    else if (!todo.includes(t)) todo.push(t);
  }
  const fresh = {};
  // 每次連線的網址不能太長：照字數分批（約 1500 字元一批；整本書一批 3500，連線次數少、比較快也比較不會被擋）
  const MAXC = book ? 3500 : 1500, MAXN = book ? 40 : 15;
  const batches = [];
  let cur = [], len = 0;
  for (const t of todo) {
    if (cur.length && (len + t.length > MAXC || cur.length >= MAXN)) batches.push(cur), (cur = []), (len = 0);
    cur.push(t);
    len += t.length;
  }
  if (cur.length) batches.push(cur);
  for (const part of batches) {
    const zh = await liveTranslate(part, book);
    if (!zh) break; // 被擋了就先停，不要一直連
    part.forEach((t, k) => (zh[k] || (book && zh[k] === '')) && (fresh[t] = tw(zh[k])));
  }
  // 整本書的翻譯已經存在書裡，不放進共用快取（會把其他翻譯擠掉）
  if (!book && Object.keys(fresh).length) {
    const all = { ...cache, ...fresh };
    const keys = Object.keys(all);
    write('translations', keys.length > 3000 ? Object.fromEntries(keys.slice(-2000).map((k) => [k, all[k]])) : all);
  }
  Object.assign(out, fresh);
  if (todo.length && !Object.keys(fresh).length) throw new Error('翻譯失敗，請確認手機有連上網路');
  return out;
}

// ---------- 錯題、單字、紀錄 ----------
function addWrong(items) {
  const book = read('wrongbook', {});
  for (const it of items || []) {
    const key = `${it.paperId}#${it.q}`;
    const old = book[key];
    if (it.correct) {
      if (old) {
        old.streak = (old.streak || 0) + 1;
        old.mastered = old.streak >= 4;
        const d = new Date(); d.setDate(d.getDate() + [1, 2, 4, 7, 15, 30][Math.min(old.streak - 1, 5)]);
        old.due = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
      }
      continue;
    }
    if (old) {
      for (const [k, v] of Object.entries(it)) if (k !== 'addedAt') old[k] = v;
      old.wrongCount = (old.wrongCount || 1) + 1;
      old.streak = 0;
      old.mastered = false;
      old.due = it.lastWrong;
    } else book[key] = { ...it, key, wrongCount: 1, streak: 0, mastered: false, due: it.lastWrong };
  }
  return write('wrongbook', book);
}
function setVocab(word, patch) {
  const v = read('vocab', {});
  v[word] = { ...(v[word] || {}), ...patch };
  write('vocab', v);
  return v[word];
}
const SETTINGS = { model: '', explainAll: false, theme: 'system', speechRate: 0.8, voice: '', color: 'blue' };

// ---------- 自己匯入的試卷：PDF 存在這支手機的瀏覽器資料庫（IndexedDB），不會上傳 ----------
const idb = () => new Promise((ok, bad) => {
  const r = indexedDB.open('ep-files', 1);
  r.onupgradeneeded = () => r.result.createObjectStore('files');
  r.onsuccess = () => ok(r.result);
  r.onerror = () => bad(r.error);
});
async function fileOp(mode, key, val) {
  const db = await idb();
  return new Promise((ok, bad) => {
    const tx = db.transaction('files', mode === 'get' ? 'readonly' : 'readwrite');
    const st = tx.objectStore('files');
    const r = mode === 'get' ? st.get(key) : mode === 'put' ? st.put(val, key) : st.delete(key);
    r.onsuccess = () => ok(r.result);
    r.onerror = () => bad(r.error);
  });
}
const readFile = (f) => (f ? f.arrayBuffer().then((b) => new Uint8Array(b)) : null);
async function importPaper(opts) {
  const pf = document.getElementById('imp-file')?.files?.[0];
  if (!pf) throw new Error('請先選擇試卷 PDF');
  const af = document.getElementById('imp-ans')?.files?.[0];
  if (!af && !opts.keyText) throw new Error('請輸入答案，或選擇答案 PDF');
  const id = 'custom-' + Date.now();
  await fileOp('put', id, { paper: await readFile(pf), answer: af ? await readFile(af) : null, key: opts.keyText || null });
  const level = ['gsat', 'ast', 'tvet', 'police'].includes(opts.exam) ? 'senior' : 'junior';
  const meta = { id, custom: true, exam: opts.exam || 'other', examName: '自行匯入', level, year: null, title: opts.title || pf.name.replace(/\.pdf$/i, ''), minutes: level === 'senior' ? 100 : 60 };
  write('custom', [meta, ...read('custom', [])]);
  for (const k of ['imp-file', 'imp-ans']) document.getElementById(k) && (document.getElementById(k).value = '');
  return meta;
}

let progressCb = () => {};
const api = {
  getAppInfo: async () => ({ name: '英文練習', version: VERSION, web: true }),
  getCatalog: async () => {
    const c = await getJSON('catalog.json');
    // sources：告訴介面題庫清單已經是新版的（手機版不用在背景重新抓題庫清單）
    return { ...c, sources: ['cap', 'gsat', 'ast', 'tvet', 'police', 'listen', 'listen_hs', 'listen_toefl'], papers: [...read('custom', []), ...c.papers] };
  },
  refreshCatalog: () => api.getCatalog(),
  loadPaper: async (id) => {
    if (id.startsWith('custom-')) {
      const meta = read('custom', []).find((p) => p.id === id);
      const f = await fileOp('get', id);
      if (!meta || !f) throw new Error('找不到這份匯入的試卷（可能已經被刪除）');
      return { meta, paper: f.paper, answer: f.answer || null, manualKey: f.key || null, explanations: {}, youtube: null, web: null };
    }
    const m = await getJSON(`papers/${id}/meta.json`);
    const [paper, answer] = await Promise.all([getBytes(`papers/${id}/paper.pdf`), m.hasAnswer ? getBytes(`papers/${id}/answer.pdf`) : null]);
    const moved = m.meta.audio?.length ? await mediaMoved() : null;
    const meta = { ...m.meta, audio: (m.meta.audio || []).map((a) => (moved?.has(a) ? MEDIA : DATA) + a) };
    return { meta, paper, answer: m.hasAnswer ? answer : null, manualKey: m.manualKey || null, explanations: {}, youtube: null, web: null };
  },
  loadSchoolExplain: async () => null,
  importPaper: (opts) => importPaper(opts || {}),
  deletePaper: async (id) => {
    write('custom', read('custom', []).filter((p) => p.id !== id));
    await fileOp('del', id).catch(() => {});
    return true;
  },
  getSettings: async () => ({ ...SETTINGS, ...read('settings', {}), hasKey: false, keyPreview: '', models: [] }),
  setSettings: async (patch) => {
    const s = read('settings', {});
    for (const k of ['theme', 'speechRate', 'voice', 'color']) if (k in patch) s[k] = patch[k];
    write('settings', s);
    return true;
  },
  testAi: () => NO('AI 詳解'),
  explain: () => NO('AI 詳解'),
  aiAnswerKey: () => NO('AI 對答案'),
  findWebExplanations: async () => ({ items: [] }),
  findYoutube: async () => ({ items: [] }),
  findEssays: async () => ({ items: [] }),
  getWrongbook: async () => read('wrongbook', {}),
  addWrong: async (items) => addWrong(items),
  updateWrong: async (key, patch) => {
    const book = read('wrongbook', {});
    if (book[key]) Object.assign(book[key], patch), write('wrongbook', book);
    return book[key] || null;
  },
  deleteWrong: async (key) => {
    const book = read('wrongbook', {});
    delete book[key];
    write('wrongbook', book);
    return true;
  },
  getVocabState: async () => read('vocab', {}),
  getV7k: async () => read('v7000', {}),
  saveV7k: async (d) => (write('v7000', d), true),
  setVocabState: async (word, patch) => setVocab(word, patch),
  lookupWord: async (w) => {
    const d = (await lookup(w)) || (await onlineAny(w));
    if (!d) throw new Error('內建字典查不到這個字');
    return { ...d, offline: true };
  },
  lookupOffline: async (w) => (await lookup(w)) || (await onlineAny(w)),
  offlineGloss: async (ws) => {
    const out = {};
    for (const w of (ws || []).slice(0, 500)) out[w] = glossText((await lookup(w))?.zh);
    return out;
  },
  searchWords: (q) => searchWords(q),
  searchPhrases: (q) => searchPhrases(q),
  // 句子／作文批改：LanguageTool 免費服務（一分鐘最多 20 次）
  grammarCheck: async (text, lang) => {
    const r = await fetch('https://api.languagetool.org/v2/check', { method: 'POST', body: new URLSearchParams({ text: (text || '').slice(0, 3000), language: ['en-US', 'en-AU', 'en-GB'].includes(lang) ? lang : 'en-US', motherTongue: 'zh-TW' }) });
    if (r.status === 429) throw new Error('檢查太頻繁了，等一分鐘再按');
    if (!r.ok) throw new Error('檢查服務暫時連不上（' + r.status + '）');
    return r.json();
  },
  translateText: async (t) => {
    t = (t || '').replace(/\s+/g, ' ').trim().slice(0, 2000);
    if (!t) return '';
    // 同一句正在翻（例如反白時背景先開始翻）就等同一個結果，不重複連線
    if (!inflight.has(t)) {
      const p = translateMany([t]).then((o) => o[t] || '');
      inflight.set(t, p);
      p.finally(() => inflight.delete(t)).catch(() => {});
    }
    return inflight.get(t);
  },
  translateMany: (ts, opt) => translateMany(ts, opt),
  offlineSentence: (t) => offlineSentence(t),
  getCorpus: async () => {
    // 網站上已經整理好的考卷用網站的（文字有修正過）；手機自己掃描的只補網站上沒有的考卷（例如自己匯入的）
    const site = await getJSON('corpus.json', {});
    const extra = Object.fromEntries(Object.entries(read('corpus-extra', {})).filter(([k]) => !site[k]));
    return { ...site, ...extra };
  },
  saveCorpusPaper: async (id, d) => (write('corpus-extra', { ...read('corpus-extra', {}), [id]: d }), true),
  paperZh: async (pid, units) => {
    // 事先翻好的 → 這支手機翻過的 → 現在翻（長文章切成句子，翻好存在手機裡）
    const pre = await getJSON(`papers/${pid}/zh.json`, {});
    const mine = read('zh-' + pid, {});
    const out = { ...pre };
    const todo = [];
    for (const [k, t0] of units || []) {
      const t = (t0 || '').replace(/\s+/g, ' ').trim();
      if (!t || out[k]) continue;
      if (mine[k]?.en === t) out[k] = mine[k].zh;
      else todo.push([k, t]);
    }
    if (todo.length) {
      const pieces = [];
      for (const [k, t] of todo) {
        let buf = '';
        for (const sen of t.split(/(?<=[.!?"”])\s+(?=[A-Z(“"])/)) {
          if (buf && buf.length + sen.length > 450) pieces.push([k, buf]), (buf = '');
          buf += (buf ? ' ' : '') + sen;
        }
        if (buf) pieces.push([k, buf]);
      }
      const zh = {};
      for (let i = 0; i < pieces.length; i += 15) {
        progressCb(`翻譯考卷…（${Math.min(i + 15, pieces.length)}/${pieces.length}）`);
        const part = pieces.slice(i, i + 15);
        let res = {};
        try {
          res = await translateMany(part.map((p) => p[1]));
        } catch (e) {
          if (!i) throw e;
        }
        for (const [k, en] of part) zh[k] = (zh[k] || '') + (res[en.replace(/\s+/g, ' ').trim().slice(0, 600)] || '');
      }
      progressCb('');
      for (const [k, t] of todo) if (zh[k]) (mine[k] = { en: t, zh: zh[k] }), (out[k] = zh[k]);
      write('zh-' + pid, mine);
    }
    await s2tReady;
    return twDeep(out);
  },
  podcastFeeds: () => getJSON('podcast/feeds.json', []),
  getPodcast: async (url) => {
    const feeds = await getJSON('podcast/feeds.json', []);
    const f = feeds.find((x) => x.url === url);
    if (!f) throw new Error('找不到這個節目');
    const [d, silent] = await Promise.all([getJSON(`podcast/${f.id}.json`), getJSON('podcast/silent.json', {})]);
    // 原始音檔整集都沒聲音的集數（例如 VOA 停播後的空白節目）不要列出來
    const sl = silent?.silent || [];
    if (d?.episodes && sl.length) d.episodes = d.episodes.filter((e) => !sl.includes(e.audio));
    return d;
  },
  podcastAudio: async (url) => (url || '').replace('/proto/http/', '/proto/https/').replace(/^http:\/\//, 'https://'),
  // 小筆資料（例如聽到哪裡），存在 ep-kv-名稱，會一起備份
  kvGet: async (n) => read('kv-' + n, null),
  kvSet: async (n, v) => (write('kv-' + n, v), true),
  // 聽力考卷的 AI 聽寫（每 2 小時的自動更新產生）
  getListenScript: async (pid) => {
    const d = await getJSON(`papers/${encodeURIComponent(pid)}/listen.json`, null);
    return d ? twDeep(d) : null;
  },
  getTranscript: async (url, refresh, ep) => {
    const key = await sha16((ep && (ep.audio || ep.link)) || url);
    const r = await fetch(`${DATA}podcast/tr/${key}.json`);
    if (!r.ok) throw new Error('這一集還沒有逐字稿。每個節目最新的集數會自動準備好：有官方逐字稿的直接用，沒有的用 AI 語音辨識自動寫出英文、再翻成中文（每 2 小時更新一次，新的一集大約半天內會有）。');
    await s2tReady;
    const tr = twDeep(await r.json());
    walkKnown(tr);
    const miss = (tr.lines || []).filter((l) => l.en && !l.zh);
    if (miss.length) {
      try {
        const zh = await translateMany(miss.map((l) => l.en));
        for (const l of miss) l.zh = zh[l.en.replace(/\s+/g, ' ').trim().slice(0, 600)] || '';
      } catch {}
    }
    return tr;
  },
  saveTranscript: () => NO('語音辨識逐字稿'),
  extendTranscript: () => NO('語音辨識逐字稿'),
  podcastCacheInfo: async (audios) => {
    // 哪幾集已經用 AI 對好時間／AI 聽寫好（每 2 小時更新的 data/podcast/ai.json）
    let ai = {};
    ai = await getJSON('podcast/ai.json', {});
    const out = {};
    for (const a of audios || []) out[a] = { tr: ai[await sha16(a)] || '', local: '' };
    return out;
  },
  asrStatus: async () => ({ ready: false, web: true }),
  asrPrepare: () => NO('語音辨識'),
  asrBegin: () => NO('語音辨識'),
  asrFeed: () => NO('語音辨識'),
  asrEnd: () => NO('語音辨識'),
  addPodcastFeed: () => NO('新增節目'),
  addCustomWord: async (word) => {
    const w = (word || '').trim().toLowerCase().replace(/[^a-z' -]/g, '').trim();
    if (!w) throw new Error('請選一個英文單字');
    return setVocab(w, { custom: true, addedAt: new Date().toISOString() });
  },
  getHistory: async () => read('history', []),
  addHistory: async (rec) => (write('history', [rec, ...read('history', [])].slice(0, 500)), true),
  deleteHistory: async (date) => (write('history', read('history', []).filter((h) => h.date !== date)), true),
  clearHistory: async () => (write('history', []), true),
  clearWrongbook: async () => (write('wrongbook', {}), write('vocab', {}), true),
  getAllProgress: async () => read('progress', {}),
  getProgress: async (id) => read('progress', {})[id] || null,
  saveProgress: async (id, st) => {
    const all = read('progress', {});
    if (st) all[id] = st;
    else delete all[id];
    write('progress', all);
    return true;
  },
  clearProgress: async (id = null) => {
    if (id) return api.saveProgress(id, null);
    write('progress', {});
    return true;
  },
  clearCache: async () => (cacheJ.clear(), true),
  openExternal: async (url) => {
    if (/^https?:\/\//.test(url)) window.open(url, '_blank', 'noopener');
    return true;
  },
  setFullscreen: async () => true,
  onProgress: (cb) => (progressCb = cb || (() => {})),
};

export const ready = Promise.resolve((window.api = api));
