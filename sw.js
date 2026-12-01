// 手機版離線快取：程式檔案先存起來，沒有網路也能打開（考卷、資料第一次看過之後也會存）
const CACHE = 'ep-v2';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(clients.claim()));
self.addEventListener('fetch', (e) => {
  const req = e.request;
  const url = new URL(req.url);
  // 音檔（很大、會分段讀取）、別的網站：不經過快取
  if (url.origin !== location.origin || req.method !== 'GET' || req.headers.has('range') || /\.(mp3|m4a|wav|aac|ogg)$/i.test(url.pathname)) return;
  e.respondWith(
    fetch(req, { cache: 'no-cache' }) // 每次都問一下網站有沒有新版（沒變就很快），更新後馬上看得到
      .then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy));
        }
        return res;
      })
      .catch(() => caches.match(req).then((r) => r || Response.error())),
  );
});
