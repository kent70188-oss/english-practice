// 書單不可以變舊：手機裡留著很舊的離線書單、網路又慢時，也要換成網站上最新的；關掉重開後不會停在上次的篩選
// 用法：EP_WEB=<手機版> node tests/_bklist.mjs
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB, T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' }; let slow = 0;
const sv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).slice(1) || 'index.html', p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); setTimeout(() => { r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream', 'cache-control': 'no-cache' }); fs.createReadStream(p).pipe(r); }, u === 'data/books/index.json' ? slow : 0); }); await new Promise((r) => sv.listen(0, r));
const dir = fs.mkdtempSync('/tmp/bkl-'), url = `http://localhost:${sv.address().port}/`, bad = [], ck = (n, ok, x = '') => { console.log(ok ? '✓' : '✗', n, x); ok || bad.push(n); }, total = JSON.parse(fs.readFileSync(root + '/data/books/index.json')).books.length;
let c, p; const open = async () => { c = await chromium.launchPersistentContext(dir, { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }); await c.route(/^https?:\/\/(?!localhost)/, (r) => r.abort()); await c.addInitScript(() => localStorage.setItem('ep-off-auto', '0')); p = await c.newPage(); p.on('pageerror', (e) => bad.push(e.message)); await p.goto(url); await p.waitForFunction(() => document.querySelector('#home-body')?.innerText.length > 50); await p.evaluate(() => document.querySelector('button[data-tab=read]').click()); await p.waitForSelector('.bk-card'); };
const count = () => p.evaluate(() => [...document.querySelectorAll('.bk-kind small')].reduce((a, x) => a + parseInt(x.textContent), 0));
const until = async (ms) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if ((await count()) === total) return Date.now() - t0; await p.waitForTimeout(100); } return null; };
await open(); await p.waitForFunction(() => navigator.serviceWorker.controller); await p.waitForTimeout(1500);
// 以前下載的離線書單只有 200 本
await p.evaluate(async () => { const u = new URL('data/books/index.json', location.href).href, d = await (await fetch(u, { cache: 'no-store' })).json(); d.books = d.books.slice(0, 200); await (await caches.open('ep-offline')).put(u, new Response(JSON.stringify(d), { headers: { 'content-type': 'application/json' } })); }); await c.close();
slow = 4000; await open(); console.log('打開時', await count(), '／', total); await p.waitForTimeout(6000); ck('已經有新的，不會退回舊的', (await count()) === total, await count()); await c.close();
await open(); await p.waitForTimeout(500); ck('再開一次還是全部', (await count()) === total, await count());
// 沒有快照（剛更新 App）、只有舊的離線書單：先給舊的，再自己換新的
await p.evaluate(async () => { const u = new URL('data/books/index.json', location.href).href, d = await (await fetch(u, { cache: 'no-store' })).json(); d.books = d.books.slice(0, 200); await (await caches.open('ep-offline')).put(u, new Response(JSON.stringify(d), { headers: { 'content-type': 'application/json' } })); await new Promise((ok) => { const r = indexedDB.open('ep-snap', 1); r.onsuccess = () => { const t = r.result.transaction('s', 'readwrite'); t.objectStore('s').clear(); t.oncomplete = ok; }; }); }); await c.close();
await open(); console.log('剛更新 App，打開時', await count()); const w = await until(12000); ck('自己換成全部', w != null, w);
// 篩選
slow = 0; await p.evaluate(() => { document.querySelector('[data-bkfilt]').click(); }); await p.selectOption('#bk-region', '中國'); await p.waitForTimeout(300); const f = await count(); await c.close(); await open(); await p.waitForTimeout(500); ck('篩選不會留到下次打開', f < total && (await count()) === total, `${f} → ${await count()}`);
await c.close(); console.log(bad.length ? '有問題 ' + bad.join('；') : 'OK'); sv.close(); fs.rmSync(dir, { recursive: true, force: true }); process.exit(0);
