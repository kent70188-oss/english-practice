// 手機版離線：
// 1. App 本身（程式、畫面、教學、單字表）安裝時就整包存進手機，沒有網路也能打開每一頁
// 2. 看過的資料（考卷、逐字稿…）會順便存一份；「設定 → 離線使用」可以一次下載字典、發音、考卷
// 3. 下載的音檔（單字發音、例句、Podcast 集數）沒網路時從手機播放，也支援拖動進度條（分段讀取）
const BUILD = '__BUILD__';
const VER = '__VER__';
const APP = 'ep-app-' + BUILD; // App 本身（每次更新換新的）
const DATA = 'ep-data'; // 看過的資料
const OFF = 'ep-offline'; // 使用者下載的離線資料
const APP_FILES = /*APP_FILES*/[]; // [檔名, 內容的 sha1 前 10 碼]
// 節目、影片清單：手機裡有就馬上給，同時去網站拿新的，有變再通知畫面更新
const LIST = /\/data\/(podcast\/(titles\/)?[\w-]+\.json|videos-\w+\.json|(catalog|corpus|s2t|news|books\/index|words\/index)\.json)$/;
// App 的畫面和程式（文字檔）整包放在 sw-shell.js，跟著這支背景程式一起讀進來：打開 App 不用等手機的暫存（Cache Storage）。
// 使用者下載了幾萬個離線檔案時，iPhone 第一次讀暫存要好幾秒，那段時間整片黑
importScripts('sw-shell.js?v=__SHELL__');
if (self.SHELL?.id !== '__SHELL__') throw new Error('還不是新版 sw-shell.js'); // 網站剛更新、還拿到舊檔：這次不換
const TYPE = { js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', html: 'text/html', json: 'application/json' };
const BASE = new URL('./', self.location.href).pathname;
const reply = (body, f) => new Response(body, { headers: { 'Content-Type': `${TYPE[f.split('.').pop()] || 'text/html'}; charset=utf-8` } });
// ---- 密碼鎖：SHELL.e 是加密過的程式。鑰匙是輸入密碼後（web_lock.js）存在這支裝置的 IndexedDB，沒有鑰匙就只看得到密碼畫面 ----
const NAMES = new Set(SHELL.n || Object.keys(SHELL.f)), LOCKED = new Set(/*LOCKED*/[]); // LOCKED：另外加密的 json（<檔名>.enc）
/*INFLATE*/
const lockKey = () => new Promise((ok) => {
  const r = indexedDB.open('ep-lock', 1);
  r.onupgradeneeded = () => r.result.createObjectStore('k');
  r.onerror = () => ok(null);
  r.onsuccess = () => { const q = r.result.transaction('k', 'readonly').objectStore('k').get('key'); q.onsuccess = () => { ok(q.result || null); r.result.close(); }; q.onerror = () => { ok(null); r.result.close(); }; };
});
async function unseal(u) { // 格式見 tools/lock.py
  const jwk = (await lockKey()) || (await new Promise((r) => setTimeout(r, 300)), await lockKey()); // 剛切回來時資料庫偶爾讀不到，再試一次
  if (!jwk) throw new Error('還沒輸入密碼');
  const EC = { name: 'ECDH', namedCurve: 'P-256' }, eph = u.slice(12, 77);
  const mine = await crypto.subtle.importKey('jwk', jwk, EC, false, ['deriveBits']), other = await crypto.subtle.importKey('raw', eph, EC, false, []);
  const sec = new Uint8Array(await crypto.subtle.deriveBits({ name: 'ECDH', public: other }, mine, 256)), mix = new Uint8Array(97);
  mix.set(sec); mix.set(eph, 32);
  const key = await crypto.subtle.importKey('raw', await crypto.subtle.digest('SHA-256', mix), 'AES-GCM', false, ['decrypt']);
  const gz = new Uint8Array(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: u.slice(77, 89) }, key, u.slice(89)));
  if (self.DecompressionStream) return new Response(new Blob([gz]).stream().pipeThrough(new DecompressionStream('gzip'))).text();
  return new TextDecoder().decode(inflate(gz.subarray(10), new DataView(gz.buffer).getUint32(gz.length - 4, true)));
}
let opened = SHELL.f ? Promise.resolve(SHELL.f) : null;
const files = () => (opened ||= unseal(Uint8Array.from(atob(SHELL.e), (c) => c.charCodeAt(0))).then(JSON.parse).catch(() => (opened = null)));
if (SHELL.e) files(); // 先解好，等一下馬上拿得到
const shell = async (f) => { const all = NAMES.has(f) && (await files()); return all ? reply(all[f], f) : null; };
const sha = async (buf) => [...new Uint8Array(await crypto.subtle.digest('SHA-1', buf))].map((x) => x.toString(16).padStart(2, '0')).join('').slice(0, 10);

// 新版安裝：內容沒變的檔案從手機裡的舊版複製，只下載有變的（以前每次更新都重新下載整包 8 MB）
async function install() {
  const now = await caches.open(APP), olds = [];
  for (const k of await caches.keys()) if (k.startsWith('ep-app-') && k !== APP) olds.push(await caches.open(k));
  const one = async ([f, h]) => {
    for (const c of olds) {
      const r = await c.match(f);
      if (r && (await sha(await r.clone().arrayBuffer())) === h) return now.put(f, r);
    }
    const r = await fetch(f + '?v=' + h, { cache: 'reload' });
    if (!r.ok) throw new Error(f);
    // 網站剛更新時可能還拿到舊檔：程式檔對不上就整個不換，下次打開再裝，新舊版不會混在一起
    if (/(\/|\.(js|mjs|css|html|json))$/.test(f) && (await sha(await r.clone().arrayBuffer())) !== h) throw new Error('還不是新版 ' + f);
    return now.put(f, r);
  };
  const todo = [...APP_FILES];
  await Promise.all(Array.from({ length: 6 }, async () => { while (todo.length) await one(todo.shift()); }));
}

self.addEventListener('install', (e) => {
  e.waitUntil((async () => {
    try { await install(); } catch (err) { await caches.delete(APP); throw err; }
    // 裝好先等著，畫面會挑安全的時候叫它換（renderer/webupdate.js），不然就等 App 關掉再開：畫面載到一半就換，新舊程式會混在一起、整個打不開。
    // （很舊的版本不會回報「開好了」，直接換過去）
    for (const k of await caches.keys()) if (k.startsWith('ep-app-') && k !== APP) {
      const r = await (await caches.open(k)).match('sw-reg.js');
      if (r && (await r.text()).includes('ep-ready')) return;
    }
    await self.skipWaiting();
  })());
});
// 這裡不能做慢的事（例如刪舊檔）：做完以前 iPhone 不會給畫面，整片黑
self.addEventListener('activate', (e) => e.waitUntil(clients.claim()));
self.addEventListener('message', (e) => {
  if (e.data === 'ep-skip') self.skipWaiting();
  if (e.data === 'ep-ver') e.ports[0]?.postMessage(VER);
  if (e.data === 'ep-open') e.waitUntil(files().then((f) => e.ports[0]?.postMessage(!!f))); // 密碼畫面問：開得了嗎
  // 新版真的打開了，才刪舊版的檔案
  if (e.data === 'ep-ready' && self.registration.active?.scriptURL && !self.registration.waiting && !self.registration.installing) e.waitUntil((async () => {
    if (!(await (await caches.open(APP)).match('./'))) return;
    for (const k of await caches.keys()) if ((k.startsWith('ep-app-') && k !== APP) || k === 'ep-v2') await caches.delete(k);
  })().catch(() => {}));
});

const isMedia = (url, req) => req.headers.has('range') || /\.(mp3|m4a|wav|aac|ogg|mp4)$/i.test(url.pathname) || req.destination === 'audio' || req.destination === 'video';

// 從手機裡的整個檔案切出瀏覽器要的那一段（拖動進度條時會要一段一段的）
async function fromBlob(res, range) {
  const blob = await res.blob();
  const type = res.headers.get('Content-Type') || 'audio/mpeg';
  const size = blob.size;
  const m = /bytes=(\d*)-(\d*)/.exec(range || '');
  if (!m) return new Response(blob, { status: 200, headers: { 'Content-Type': type, 'Content-Length': String(size), 'Accept-Ranges': 'bytes' } });
  let s = m[1] === '' ? Math.max(0, size - Number(m[2])) : Number(m[1]);
  let e = m[1] !== '' && m[2] !== '' ? Math.min(Number(m[2]), size - 1) : size - 1;
  if (s >= size) return new Response(null, { status: 416, headers: { 'Content-Range': `bytes */${size}` } });
  return new Response(blob.slice(s, e + 1), { status: 206, headers: { 'Content-Type': type, 'Content-Length': String(e - s + 1), 'Content-Range': `bytes ${s}-${e}/${size}`, 'Accept-Ranges': 'bytes' } });
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (isMedia(url, req)) {
    // 音檔、影片：有下載到手機就從手機播，沒有就照常從網路讀（不另外存，太大）
    e.respondWith((async () => {
      const hit = (await caches.open(OFF).then((c) => c.match(req.url, { ignoreSearch: url.origin === location.origin }))) || (url.origin === location.origin && (await caches.match(req.url, { ignoreSearch: true })));
      if (hit) return fromBlob(hit, req.headers.get('range'));
      return fetch(req);
    })());
    return;
  }
  if (url.origin !== location.origin) return;
  const isData = /\/data\/|\/english-practice-media\//.test(url.pathname);
  if (!isData) {
    const name = req.mode === 'navigate' ? './' : url.pathname.slice(BASE.length);
    // App 本身：直接用手機裡的這一版，打開不用等網路（有新版時 sw.js 會在背景裝好，web.js 再換過去）
    e.respondWith((async () => {
      const now = await shell(name); // 還沒輸入密碼時是 null：打開頁面會拿到密碼畫面
      if (now) return now;
      if (LOCKED.has(name)) {
        const enc = (await Promise.race([caches.open(APP).then((app) => app.match(name + '.enc')).catch(() => null), new Promise((ok) => setTimeout(ok, 3000))])) || (await fetch(name + '.enc', { cache: 'no-cache' }));
        return reply(await unseal(new Uint8Array(await enc.arrayBuffer())), name);
      }
      const find = caches.open(APP).then((app) => (req.mode === 'navigate' ? app.match('./') : app.match(url.origin + url.pathname))).catch(() => null);
      // 手機的儲存空間卡住：最多等 3 秒就改從網站拿，不要一直黑著
      const hit = await Promise.race([find, new Promise((ok) => setTimeout(ok, 3000))]);
      return hit || fetch(req.url, { cache: 'no-cache' }).catch(async () => (await find) || Response.error());
    })());
    return;
  }
  const saved = async () => (await (await caches.open(OFF)).match(url.origin + url.pathname)) || (await caches.match(req)) || (await caches.match(req, { ignoreSearch: true }));
  if (req.headers.has('x-ep-off')) return void e.respondWith(fetch(req.url, { cache: 'no-cache' })); // 離線下載自己會存，這裡不要再存一份（以前每個檔案都占兩倍空間）
  const must = req.headers.has('x-ep-fresh'); // 畫面已經有清單、在背景要最新的（web_snap.js）：只給網站上的，慢也等，絕不拿手機裡的舊檔頂替
  const quick = !must && LIST.test(url.pathname) && req.cache !== 'no-store', old = quick ? saved().catch(() => null) : null;
  const net = (quick ? old : Promise.resolve()).then(() => fetch(req, { cache: 'no-cache' })) // 每次都問一下網站有沒有新版（沒變就很快），更新後馬上看得到
    .then((res) => {
      if (res.ok) {
        const copy = res.clone(), cmp = quick && res.clone();
        e.waitUntil((async () => { // 離線資料裡已經有的，直接更新那一份，不另外存
          const was = quick && (await old);
          const differ = was && (await was.clone().text()) !== (await cmp.text());
          const off = await caches.open(OFF), had = await off.match(url.origin + url.pathname);
          await (had ? off.put(url.origin + url.pathname, copy) : (await caches.open(DATA)).put(req, copy)).catch(() => {}); // 空間滿了就不存
          if (differ) (await clients.get(e.clientId))?.postMessage({ epData: url.pathname.split('/data/')[1] });
        })().catch(() => {}));
      }
      return res;
    });
  if (must) return void e.respondWith(net);
  const answer = net.catch(async () => (await saved()) || Response.error());
  if (quick) {
    e.waitUntil(net.catch(() => {}));
    const first = old.then((r) => (r ? r.clone() : answer));
    // 試題清單：首頁要等它才畫得出來，暫存半秒還沒讀到就先用 App 裡附的那份
    const name = url.pathname.slice(BASE.length), spare = async () => (await shell(name)) || first;
    if (NAMES.has(name)) return void e.respondWith(Promise.race([first.then((r) => (r.ok ? r : spare())), new Promise((ok) => setTimeout(() => ok(spare()), 400))]));
    return void e.respondWith(first);
  }
  // 網路很慢：資料等 2 秒還沒來，手機裡存過的先拿出來用
  const slow = () => new Promise((ok) => setTimeout(async () => { const r = await saved().catch(() => null); if (r) ok(r); }, 2000));
  e.respondWith(Promise.race([answer, slow()]));
});
