// 手機版離線：
// 1. App 本身（程式、畫面、教學、單字表）安裝時就整包存進手機，沒有網路也能打開每一頁
// 2. 看過的資料（考卷、逐字稿…）會順便存一份；「設定 → 離線使用」可以一次下載字典、發音、考卷
// 3. 下載的音檔（單字發音、例句、Podcast 集數）沒網路時從手機播放，也支援拖動進度條（分段讀取）
const BUILD = 'b107cedf9c';
const APP = 'ep-app-' + BUILD; // App 本身（每次更新換新的）
const DATA = 'ep-data'; // 看過的資料
const OFF = 'ep-offline'; // 使用者下載的離線資料
const APP_FILES = ["./", "align.js", "answerrows.js", "app.js", "bookfile.js", "bridge.js", "cloud.js", "corpus.js", "dialogs.json", "drills.json", "grammar.js", "icon-180.png", "icon-192.png", "icon-512.png", "index.html", "keys.js", "lessons.js", "lessons.json", "manifest.json", "mybooks.js", "nowplaying.js", "parser.js", "pop.js", "quotes.js", "quotes_story.js", "scenes.json", "slang_warn.js", "styles.css", "sw-reg.js", "titletabs.js", "ui.js", "updates.js", "updates.json", "v7000.js", "v7000.json", "vendor/pdfjs/cmaps/78-EUC-H.bcmap", "vendor/pdfjs/cmaps/78-EUC-V.bcmap", "vendor/pdfjs/cmaps/78-H.bcmap", "vendor/pdfjs/cmaps/78-RKSJ-H.bcmap", "vendor/pdfjs/cmaps/78-RKSJ-V.bcmap", "vendor/pdfjs/cmaps/78-V.bcmap", "vendor/pdfjs/cmaps/78ms-RKSJ-H.bcmap", "vendor/pdfjs/cmaps/78ms-RKSJ-V.bcmap", "vendor/pdfjs/cmaps/83pv-RKSJ-H.bcmap", "vendor/pdfjs/cmaps/90ms-RKSJ-H.bcmap", "vendor/pdfjs/cmaps/90ms-RKSJ-V.bcmap", "vendor/pdfjs/cmaps/90msp-RKSJ-H.bcmap", "vendor/pdfjs/cmaps/90msp-RKSJ-V.bcmap", "vendor/pdfjs/cmaps/90pv-RKSJ-H.bcmap", "vendor/pdfjs/cmaps/90pv-RKSJ-V.bcmap", "vendor/pdfjs/cmaps/Add-H.bcmap", "vendor/pdfjs/cmaps/Add-RKSJ-H.bcmap", "vendor/pdfjs/cmaps/Add-RKSJ-V.bcmap", "vendor/pdfjs/cmaps/Add-V.bcmap", "vendor/pdfjs/cmaps/Adobe-CNS1-0.bcmap", "vendor/pdfjs/cmaps/Adobe-CNS1-1.bcmap", "vendor/pdfjs/cmaps/Adobe-CNS1-2.bcmap", "vendor/pdfjs/cmaps/Adobe-CNS1-3.bcmap", "vendor/pdfjs/cmaps/Adobe-CNS1-4.bcmap", "vendor/pdfjs/cmaps/Adobe-CNS1-5.bcmap", "vendor/pdfjs/cmaps/Adobe-CNS1-6.bcmap", "vendor/pdfjs/cmaps/Adobe-CNS1-UCS2.bcmap", "vendor/pdfjs/cmaps/Adobe-GB1-0.bcmap", "vendor/pdfjs/cmaps/Adobe-GB1-1.bcmap", "vendor/pdfjs/cmaps/Adobe-GB1-2.bcmap", "vendor/pdfjs/cmaps/Adobe-GB1-3.bcmap", "vendor/pdfjs/cmaps/Adobe-GB1-4.bcmap", "vendor/pdfjs/cmaps/Adobe-GB1-5.bcmap", "vendor/pdfjs/cmaps/Adobe-GB1-UCS2.bcmap", "vendor/pdfjs/cmaps/Adobe-Japan1-0.bcmap", "vendor/pdfjs/cmaps/Adobe-Japan1-1.bcmap", "vendor/pdfjs/cmaps/Adobe-Japan1-2.bcmap", "vendor/pdfjs/cmaps/Adobe-Japan1-3.bcmap", "vendor/pdfjs/cmaps/Adobe-Japan1-4.bcmap", "vendor/pdfjs/cmaps/Adobe-Japan1-5.bcmap", "vendor/pdfjs/cmaps/Adobe-Japan1-6.bcmap", "vendor/pdfjs/cmaps/Adobe-Japan1-UCS2.bcmap", "vendor/pdfjs/cmaps/Adobe-Korea1-0.bcmap", "vendor/pdfjs/cmaps/Adobe-Korea1-1.bcmap", "vendor/pdfjs/cmaps/Adobe-Korea1-2.bcmap", "vendor/pdfjs/cmaps/Adobe-Korea1-UCS2.bcmap", "vendor/pdfjs/cmaps/B5-H.bcmap", "vendor/pdfjs/cmaps/B5-V.bcmap", "vendor/pdfjs/cmaps/B5pc-H.bcmap", "vendor/pdfjs/cmaps/B5pc-V.bcmap", "vendor/pdfjs/cmaps/CNS-EUC-H.bcmap", "vendor/pdfjs/cmaps/CNS-EUC-V.bcmap", "vendor/pdfjs/cmaps/CNS1-H.bcmap", "vendor/pdfjs/cmaps/CNS1-V.bcmap", "vendor/pdfjs/cmaps/CNS2-H.bcmap", "vendor/pdfjs/cmaps/CNS2-V.bcmap", "vendor/pdfjs/cmaps/ETHK-B5-H.bcmap", "vendor/pdfjs/cmaps/ETHK-B5-V.bcmap", "vendor/pdfjs/cmaps/ETen-B5-H.bcmap", "vendor/pdfjs/cmaps/ETen-B5-V.bcmap", "vendor/pdfjs/cmaps/ETenms-B5-H.bcmap", "vendor/pdfjs/cmaps/ETenms-B5-V.bcmap", "vendor/pdfjs/cmaps/EUC-H.bcmap", "vendor/pdfjs/cmaps/EUC-V.bcmap", "vendor/pdfjs/cmaps/Ext-H.bcmap", "vendor/pdfjs/cmaps/Ext-RKSJ-H.bcmap", "vendor/pdfjs/cmaps/Ext-RKSJ-V.bcmap", "vendor/pdfjs/cmaps/Ext-V.bcmap", "vendor/pdfjs/cmaps/GB-EUC-H.bcmap", "vendor/pdfjs/cmaps/GB-EUC-V.bcmap", "vendor/pdfjs/cmaps/GB-H.bcmap", "vendor/pdfjs/cmaps/GB-V.bcmap", "vendor/pdfjs/cmaps/GBK-EUC-H.bcmap", "vendor/pdfjs/cmaps/GBK-EUC-V.bcmap", "vendor/pdfjs/cmaps/GBK2K-H.bcmap", "vendor/pdfjs/cmaps/GBK2K-V.bcmap", "vendor/pdfjs/cmaps/GBKp-EUC-H.bcmap", "vendor/pdfjs/cmaps/GBKp-EUC-V.bcmap", "vendor/pdfjs/cmaps/GBT-EUC-H.bcmap", "vendor/pdfjs/cmaps/GBT-EUC-V.bcmap", "vendor/pdfjs/cmaps/GBT-H.bcmap", "vendor/pdfjs/cmaps/GBT-V.bcmap", "vendor/pdfjs/cmaps/GBTpc-EUC-H.bcmap", "vendor/pdfjs/cmaps/GBTpc-EUC-V.bcmap", "vendor/pdfjs/cmaps/GBpc-EUC-H.bcmap", "vendor/pdfjs/cmaps/GBpc-EUC-V.bcmap", "vendor/pdfjs/cmaps/H.bcmap", "vendor/pdfjs/cmaps/HKdla-B5-H.bcmap", "vendor/pdfjs/cmaps/HKdla-B5-V.bcmap", "vendor/pdfjs/cmaps/HKdlb-B5-H.bcmap", "vendor/pdfjs/cmaps/HKdlb-B5-V.bcmap", "vendor/pdfjs/cmaps/HKgccs-B5-H.bcmap", "vendor/pdfjs/cmaps/HKgccs-B5-V.bcmap", "vendor/pdfjs/cmaps/HKm314-B5-H.bcmap", "vendor/pdfjs/cmaps/HKm314-B5-V.bcmap", "vendor/pdfjs/cmaps/HKm471-B5-H.bcmap", "vendor/pdfjs/cmaps/HKm471-B5-V.bcmap", "vendor/pdfjs/cmaps/HKscs-B5-H.bcmap", "vendor/pdfjs/cmaps/HKscs-B5-V.bcmap", "vendor/pdfjs/cmaps/Hankaku.bcmap", "vendor/pdfjs/cmaps/Hiragana.bcmap", "vendor/pdfjs/cmaps/KSC-EUC-H.bcmap", "vendor/pdfjs/cmaps/KSC-EUC-V.bcmap", "vendor/pdfjs/cmaps/KSC-H.bcmap", "vendor/pdfjs/cmaps/KSC-Johab-H.bcmap", "vendor/pdfjs/cmaps/KSC-Johab-V.bcmap", "vendor/pdfjs/cmaps/KSC-V.bcmap", "vendor/pdfjs/cmaps/KSCms-UHC-H.bcmap", "vendor/pdfjs/cmaps/KSCms-UHC-HW-H.bcmap", "vendor/pdfjs/cmaps/KSCms-UHC-HW-V.bcmap", "vendor/pdfjs/cmaps/KSCms-UHC-V.bcmap", "vendor/pdfjs/cmaps/KSCpc-EUC-H.bcmap", "vendor/pdfjs/cmaps/KSCpc-EUC-V.bcmap", "vendor/pdfjs/cmaps/Katakana.bcmap", "vendor/pdfjs/cmaps/LICENSE", "vendor/pdfjs/cmaps/NWP-H.bcmap", "vendor/pdfjs/cmaps/NWP-V.bcmap", "vendor/pdfjs/cmaps/RKSJ-H.bcmap", "vendor/pdfjs/cmaps/RKSJ-V.bcmap", "vendor/pdfjs/cmaps/Roman.bcmap", "vendor/pdfjs/cmaps/UniCNS-UCS2-H.bcmap", "vendor/pdfjs/cmaps/UniCNS-UCS2-V.bcmap", "vendor/pdfjs/cmaps/UniCNS-UTF16-H.bcmap", "vendor/pdfjs/cmaps/UniCNS-UTF16-V.bcmap", "vendor/pdfjs/cmaps/UniCNS-UTF32-H.bcmap", "vendor/pdfjs/cmaps/UniCNS-UTF32-V.bcmap", "vendor/pdfjs/cmaps/UniCNS-UTF8-H.bcmap", "vendor/pdfjs/cmaps/UniCNS-UTF8-V.bcmap", "vendor/pdfjs/cmaps/UniGB-UCS2-H.bcmap", "vendor/pdfjs/cmaps/UniGB-UCS2-V.bcmap", "vendor/pdfjs/cmaps/UniGB-UTF16-H.bcmap", "vendor/pdfjs/cmaps/UniGB-UTF16-V.bcmap", "vendor/pdfjs/cmaps/UniGB-UTF32-H.bcmap", "vendor/pdfjs/cmaps/UniGB-UTF32-V.bcmap", "vendor/pdfjs/cmaps/UniGB-UTF8-H.bcmap", "vendor/pdfjs/cmaps/UniGB-UTF8-V.bcmap", "vendor/pdfjs/cmaps/UniJIS-UCS2-H.bcmap", "vendor/pdfjs/cmaps/UniJIS-UCS2-HW-H.bcmap", "vendor/pdfjs/cmaps/UniJIS-UCS2-HW-V.bcmap", "vendor/pdfjs/cmaps/UniJIS-UCS2-V.bcmap", "vendor/pdfjs/cmaps/UniJIS-UTF16-H.bcmap", "vendor/pdfjs/cmaps/UniJIS-UTF16-V.bcmap", "vendor/pdfjs/cmaps/UniJIS-UTF32-H.bcmap", "vendor/pdfjs/cmaps/UniJIS-UTF32-V.bcmap", "vendor/pdfjs/cmaps/UniJIS-UTF8-H.bcmap", "vendor/pdfjs/cmaps/UniJIS-UTF8-V.bcmap", "vendor/pdfjs/cmaps/UniJIS2004-UTF16-H.bcmap", "vendor/pdfjs/cmaps/UniJIS2004-UTF16-V.bcmap", "vendor/pdfjs/cmaps/UniJIS2004-UTF32-H.bcmap", "vendor/pdfjs/cmaps/UniJIS2004-UTF32-V.bcmap", "vendor/pdfjs/cmaps/UniJIS2004-UTF8-H.bcmap", "vendor/pdfjs/cmaps/UniJIS2004-UTF8-V.bcmap", "vendor/pdfjs/cmaps/UniJISPro-UCS2-HW-V.bcmap", "vendor/pdfjs/cmaps/UniJISPro-UCS2-V.bcmap", "vendor/pdfjs/cmaps/UniJISPro-UTF8-V.bcmap", "vendor/pdfjs/cmaps/UniJISX0213-UTF32-H.bcmap", "vendor/pdfjs/cmaps/UniJISX0213-UTF32-V.bcmap", "vendor/pdfjs/cmaps/UniJISX02132004-UTF32-H.bcmap", "vendor/pdfjs/cmaps/UniJISX02132004-UTF32-V.bcmap", "vendor/pdfjs/cmaps/UniKS-UCS2-H.bcmap", "vendor/pdfjs/cmaps/UniKS-UCS2-V.bcmap", "vendor/pdfjs/cmaps/UniKS-UTF16-H.bcmap", "vendor/pdfjs/cmaps/UniKS-UTF16-V.bcmap", "vendor/pdfjs/cmaps/UniKS-UTF32-H.bcmap", "vendor/pdfjs/cmaps/UniKS-UTF32-V.bcmap", "vendor/pdfjs/cmaps/UniKS-UTF8-H.bcmap", "vendor/pdfjs/cmaps/UniKS-UTF8-V.bcmap", "vendor/pdfjs/cmaps/V.bcmap", "vendor/pdfjs/cmaps/WP-Symbol.bcmap", "vendor/pdfjs/pdf.min.mjs", "vendor/pdfjs/pdf.worker.min.mjs", "vendor/pdfjs/standard_fonts/FoxitDingbats.pfb", "vendor/pdfjs/standard_fonts/FoxitFixed.pfb", "vendor/pdfjs/standard_fonts/FoxitFixedBold.pfb", "vendor/pdfjs/standard_fonts/FoxitFixedBoldItalic.pfb", "vendor/pdfjs/standard_fonts/FoxitFixedItalic.pfb", "vendor/pdfjs/standard_fonts/FoxitSerif.pfb", "vendor/pdfjs/standard_fonts/FoxitSerifBold.pfb", "vendor/pdfjs/standard_fonts/FoxitSerifBoldItalic.pfb", "vendor/pdfjs/standard_fonts/FoxitSerifItalic.pfb", "vendor/pdfjs/standard_fonts/FoxitSymbol.pfb", "vendor/pdfjs/standard_fonts/LICENSE_FOXIT", "vendor/pdfjs/standard_fonts/LICENSE_LIBERATION", "vendor/pdfjs/standard_fonts/LiberationSans-Bold.ttf", "vendor/pdfjs/standard_fonts/LiberationSans-BoldItalic.ttf", "vendor/pdfjs/standard_fonts/LiberationSans-Italic.ttf", "vendor/pdfjs/standard_fonts/LiberationSans-Regular.ttf", "vendor/pdfjs/wasm/LICENSE_JBIG2", "vendor/pdfjs/wasm/LICENSE_OPENJPEG", "vendor/pdfjs/wasm/LICENSE_PDFJS_JBIG2", "vendor/pdfjs/wasm/LICENSE_PDFJS_OPENJPEG", "vendor/pdfjs/wasm/LICENSE_PDFJS_QCMS", "vendor/pdfjs/wasm/LICENSE_QCMS", "vendor/pdfjs/wasm/jbig2.wasm", "vendor/pdfjs/wasm/jbig2_nowasm_fallback.js", "vendor/pdfjs/wasm/openjpeg.wasm", "vendor/pdfjs/wasm/openjpeg_nowasm_fallback.js", "vendor/pdfjs/wasm/qcms_bg.wasm", "vendor/pdfjs/wasm/quickjs-eval.js", "vendor/pdfjs/wasm/quickjs-eval.wasm", "videos.json", "viewer.js", "web.css", "web.js", "web_offline.js", "words.js", "wordspace.js", "wordspace.json", "writing.js", "writing_prompts.js", "wrong.js"];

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
