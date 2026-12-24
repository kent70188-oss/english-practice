// iPhone 切到背景會切斷資料庫連線：匯入的書不能因此不見、也不能備份成「沒有書」。用法：EP_WEB=<手機版> node tests/_mylost.mjs
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB, T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const sv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), p = path.join(root, u.endsWith('/') ? u + 'index.html' : u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); }); await new Promise((r) => sv.listen(0, r));
const b = await chromium.launch(), c = await b.newContext({ serviceWorkers: 'block', viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }); await c.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
await c.addInitScript(() => { const o = IDBFactory.prototype.open; window.__dbs = []; window.__dead = false; IDBFactory.prototype.open = function (n, v) { if (n === 'ep-mybooks' && window.__dead) throw new Error('connection lost'); const r = o.call(this, n, v); if (n === 'ep-mybooks') r.addEventListener('success', () => window.__dbs.push(r.result)); return r; }; });
const p = await c.newPage(); let bad = 0; const ck = (n, ok, x = '') => { ok || bad++; console.log(ok ? '✓' : '✗', n, x); }; p.on('pageerror', (e) => ck('錯誤 ' + e.message, false));
const url = `http://localhost:${sv.address().port}/`; await p.goto(url); await p.waitForSelector('[data-hmws]');
fs.writeFileSync('/tmp/lost.txt', 'Chapter 1\n\nThe old man walked slowly along the river.\n\nChapter 2\n\nHe came home late.');
await p.evaluate(() => document.querySelector('button[data-tab=settings]').click()); await p.setInputFiles('#set-bkfile', '/tmp/lost.txt'); await p.waitForFunction(() => /已匯入/.test(document.querySelector('#set-imp-msg').innerText));
const has = () => p.evaluate(() => [...document.querySelectorAll('#read-body .bk-card')].some((x) => x.dataset.bk.startsWith('my-'))), again = async () => { await p.evaluate(() => { document.querySelector('button[data-tab=home]').click(); document.querySelector('button[data-tab=read]').click(); }); await p.waitForTimeout(700); };
const back = () => p.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
await again(); ck('匯入後看得到', await has());
await p.evaluate(() => window.__dbs.forEach((d) => d.close())); await back(); await p.waitForTimeout(1200); await again(); ck('連線斷掉、切回 App：還在', await has());
await p.evaluate(() => { window.__dead = true; window.__dbs.forEach((d) => d.close()); }); await back(); await p.waitForTimeout(2500); await again(); ck('完全讀不到：書單保留＋說明', (await has()) && (await p.evaluate(() => !!document.querySelector('[data-bkagain]'))));
const dump = await p.evaluate(async () => { const m = await import('./mybooks.js'); return m.dumpBooks().then((x) => 'ok' + x.length, (e) => e.message); }); ck('讀不到時不會備份成沒有書', /讀不到/.test(dump), dump);
await p.evaluate(() => { window.__dead = false; document.querySelector('[data-bkagain]').click(); }); await p.waitForTimeout(1500); ck('恢復後說明消失', (await has()) && !(await p.evaluate(() => !!document.querySelector('[data-bkagain]'))));
// 一打開就直接到閱讀，資料庫很慢：讀到後要自己補上
await c.addInitScript(() => { const o = IDBFactory.prototype.open; IDBFactory.prototype.open = function (n, v) { if (n !== 'ep-mybooks') return o.call(this, n, v); const f = {}; setTimeout(() => { const r = o.call(this, n, v); r.onupgradeneeded = () => { f.result = r.result; f.onupgradeneeded?.(); }; r.onsuccess = () => { f.result = r.result; f.onsuccess?.(); }; r.onerror = () => { f.error = r.error; f.onerror?.(); }; }, 4000); return f; }; });
await p.reload(); await p.waitForSelector('[data-hmws]'); await p.evaluate(() => document.querySelector('button[data-tab=read]').click()); await p.waitForTimeout(1200); const early = await has(); await p.waitForTimeout(5500); ck('資料庫很慢：讀到後自動補上', !early && (await has()));
console.log(bad ? '有問題' : 'OK'); await b.close(); sv.close(); process.exit(bad ? 1 : 0);
