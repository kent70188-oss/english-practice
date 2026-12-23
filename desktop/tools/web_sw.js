// 手機版離線：
// 1. App 本身（程式、畫面、教學、單字表）安裝時就整包存進手機，沒有網路也能打開每一頁
// 2. 看過的資料（考卷、逐字稿…）會順便存一份；「設定 → 離線使用」可以一次下載字典、發音、考卷
// 3. 下載的音檔（單字發音、例句、Podcast 集數）沒網路時從手機播放，也支援拖動進度條（分段讀取）
const BUILD = '__BUILD__';
const APP = 'ep-app-' + BUILD; // App 本身（每次更新換新的）
const DATA = 'ep-data'; // 看過的資料
const OFF = 'ep-offline'; // 使用者下載的離線資料
const APP_FILES = /*APP_FILES*/[];

self.addEventListener('install', (e) => {
  self.skipWaiting();
  e.waitUntil(caches.open(APP).then((c) => Promise.all(APP_FILES.map((f) => c.add(new Request(f, { cache: 'reload' })).catch(() => {})))));
});
self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if ((k.startsWith('ep-app-') && k !== APP) || k === 'ep-v2') await caches.delete(k);
    await clients.claim();
  })());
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
  const saved = async () => (await caches.match(req)) || (await caches.match(req, { ignoreSearch: true }));
  if (req.headers.has('x-ep-off')) return void e.respondWith(fetch(req.url, { cache: 'no-cache' })); // 離線下載自己會存，這裡不要再存一份（以前每個檔案都占兩倍空間）
  const net = fetch(req, { cache: 'no-cache' }) // 每次都問一下網站有沒有新版（沒變就很快），更新後馬上看得到
    .then((res) => {
      if (res.ok) {
        const copy = res.clone();
        (async () => { // 離線資料裡已經有的，直接更新那一份，不另外存
          const off = isData && (await caches.open(OFF)), had = off && (await off.match(url.origin + url.pathname));
          await (had ? off.put(url.origin + url.pathname, copy) : (await caches.open(isData ? DATA : APP)).put(req, copy));
        })().catch(() => {}); // 空間滿了就不存
      }
      return res;
    });
  const answer = net.catch(async () => (await saved()) || (req.mode === 'navigate' && (await caches.match('index.html', { ignoreSearch: true }))) || Response.error());
  // 網路很慢：資料等 5 秒還沒來，手機裡存過的先拿出來用（程式檔不這樣做，免得新舊版混在一起）
  const slow = () => new Promise((ok) => setTimeout(async () => { const r = await saved().catch(() => null); if (r) ok(r); }, 5000));
  e.respondWith(isData ? Promise.race([answer, slow()]) : answer);
});
