// 離線資料：不重複存、清掉網站已經沒有的舊檔、換過的檔案只重抓那一個、自己下載的集數不動。用法：EP_WEB=<手機版> node tests/_offclean.mjs [截圖資料夾]
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB, T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const F = {}; for (let i = 0; i < 600; i++) F[`books/zz/${i}.json`] = JSON.stringify({ n: i, t: 'x'.repeat(2000) }); F['papers/a/q.pdf'] = 'P'.repeat(5000);
const man = () => { const k = Object.keys(F); return JSON.stringify({ packs: [{ id: 'core', name: '基本', files: ['news.json'], sizes: [2], bytes: 2 }, { id: 'books', name: '書', files: k, sizes: k.map((f) => F[f].length), bytes: 1.3e6 }] }); };
const hits = []; const sv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).slice(1); const s = (b, t) => { r.writeHead(200, { 'content-type': t || 'application/json', 'content-length': Buffer.byteLength(b) }); r.end(b); };
  if (u === 'data/offline.json') return s(man()); if (u.startsWith('data/') && F[u.slice(5)]) { hits.push(u.slice(5)); return s(F[u.slice(5)]); } if (u === 'data/news.json') return s('{}');
  const p = path.join(root, u || 'index.html'); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); s(fs.readFileSync(p), T[path.extname(p)] || 'application/octet-stream'); }); await new Promise((r) => sv.listen(0, r));
const base = `http://localhost:${sv.address().port}/`, b = await chromium.launch(), c = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, colorScheme: 'dark' }); await c.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
const bad = [], errs = []; const ck = (n, ok, x = '') => { console.log(ok ? '✓' : '✗', n, ok ? '' : JSON.stringify(x)); ok || bad.push(n); };
let p = await c.newPage(); await p.goto(base); await p.evaluate(() => localStorage.setItem('ep-off-auto', '0')); await p.evaluate(() => navigator.serviceWorker.ready); await p.waitForTimeout(500);
// 做出「舊版留下的樣子」：每個檔案兩份、一份舊的大 PDF、一個網站已經沒有的檔、一集自己下載的 Podcast
await p.evaluate(async (F) => { const o = await caches.open('ep-offline'), d = await caches.open('ep-data'), R = (t) => new Response(t, { headers: { 'content-type': 'x/y' } }); const U = (f) => new URL('data/' + f, location.href).href;
  await Promise.all(Object.entries(F).flatMap(([f, t]) => [o.put(U(f), R(f.endsWith('pdf') ? t.repeat(3) : t)), d.put(U(f), R(t))])); await o.put(U('old/gone.mp3'), R('old')); await o.put('https://pod.example.com/a.mp3', R('mine')); await d.put(U('podcast/seen.json'), R('{}')); localStorage.setItem('ep-off-auto', '1'); }, F);
await p.close(); hits.length = 0; p = await c.newPage(); p.on('pageerror', (e) => errs.push(e.message)); await p.goto(base);
const st = () => p.evaluate(async () => { const n = async (k) => (await (await caches.open(k)).keys()).map((r) => r.url); const o = await n('ep-offline'), d = await n('ep-data'); return { off: o.length, gone: o.some((u) => /gone/.test(u)), mine: o.some((u) => /pod\.example/.test(u)), dup: d.filter((u) => o.includes(u)).length, seen: d.some((u) => /seen/.test(u)), pdf: (await (await (await caches.open('ep-offline')).match(new URL('data/papers/a/q.pdf', location.href).href)).blob()).size }; });
await p.waitForTimeout(12000); let s = await st();
ck('重複的那份清掉', s.dup === 0, s); ck('網站沒有的舊檔清掉', !s.gone); ck('自己下載的集數還在', s.mine); ck('只看過的資料還在', s.seen); ck('換過的檔案重抓成新的', s.pdf === 5000, s.pdf); ck('其他檔案沒有重新下載', hits.length === 1, hits.slice(0, 5));
await p.evaluate(() => document.querySelector('button[data-tab=settings]').click()); await p.waitForTimeout(1500); ck('顯示全部下載好了', await p.evaluate(() => /全部下載好了/.test(document.querySelector('#off-box').innerText)), await p.evaluate(() => document.querySelector('#off-box').innerText));
// 之後網站更新一章：下次打開只抓那一章；看過的會更新離線那份，不另外存
F['books/zz/5.json'] = JSON.stringify({ n: 5, t: '新翻譯' }); F['books/zz/new.json'] = '{"n":9}'; hits.length = 0; await p.reload(); await p.waitForTimeout(8000); ck('更新時只抓變動的', hits.sort().join() === 'books/zz/5.json,books/zz/new.json', hits.slice(0, 6));
await p.evaluate(() => fetch('data/books/zz/7.json')); await p.waitForTimeout(500); s = await st(); ck('看書不會再多存一份', s.dup === 0, s);
if (process.argv[2]) { await p.evaluate(async () => { await (await caches.open('ep-offline')).delete(new URL('data/books/zz/9.json', location.href).href); localStorage.setItem('ep-off-auto', '0'); }); await p.reload(); await p.waitForTimeout(1200); await p.evaluate(() => document.querySelector('button[data-tab=settings]').click()); await p.waitForTimeout(900); await p.screenshot({ path: process.argv[2] + '/off.png' }); }
await c.setOffline(true); ck('沒網路讀得到', (await p.evaluate(() => fetch('data/books/zz/5.json').then((r) => r.json()))).t === '新翻譯');
console.log(bad.length || errs.length ? '有問題 ' + [...bad, ...errs] : 'OK'); await b.close(); sv.close(); process.exit(bad.length || errs.length ? 1 : 0);
