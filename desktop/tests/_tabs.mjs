// 完全關掉 App 再打開：手機暫存很慢（預設 5 秒）、網路慢時，每一頁多久看得到內容；清單有新的會自己換；沒網路也看得到
// 用法：EP_WEB=<手機版> node tests/_tabs.mjs [暫存延遲毫秒]
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB, lag = +(process.argv[2] ?? 5000), T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.jpg': 'image/jpeg' };
let net = 0, slow = false; const over = {};
const sv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]).slice(1) || 'index.html', p = path.join(root, u); if (over[u] == null && (!fs.existsSync(p) || fs.statSync(p).isDirectory())) return r.writeHead(404).end(); let b = over[u] ?? fs.readFileSync(p);
  if (u === 'sw.js') b = Buffer.from(`{const T0=Date.now();const w=async()=>{const d=T0+${lag}-Date.now();if(self.SLOW!==0&&d>0)await new Promise(r=>setTimeout(r,d));};const o=caches.open.bind(caches),m=caches.match.bind(caches);caches.open=async n=>{await w();return o(n)};caches.match=async(...a)=>{await w();return m(...a)};}\n` + b);
  setTimeout(() => { r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream', 'cache-control': 'no-cache' }); r.end(b); }, net); }); await new Promise((r) => sv.listen(0, r));
const dir = fs.mkdtempSync('/tmp/tabs-'), url = `http://localhost:${sv.address().port}/`, bad = [], ck = (n, ok, x = '') => { console.log(ok ? '✓' : '✗', n, x); ok || bad.push(n); };
let c, p; const open = async () => { c = await chromium.launchPersistentContext(dir, { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }); await c.route(/^https?:\/\/(?!localhost)/, (r) => r.abort()); await c.addInitScript(() => localStorage.setItem('ep-off-auto', '0')); p = await c.newPage(); p.on('pageerror', (e) => bad.push(e.message)); await p.goto(url, { waitUntil: 'commit' }); };
const TABS = { listen: '.pod-ep', video: '.vid-item', read: '.bk-card', lessons: '.cat-card', space: '.ws-go', library: '.paper' };
const see = (t) => p.evaluate(async ([t, sel]) => { const t0 = performance.now(); while (performance.now() - t0 < 15000) { document.querySelector(`#view-${t}`)?.classList.contains('hidden') && document.querySelector(`button[data-tab=${t}]`)?.click(); if (document.querySelector(`#view-${t} ${sel}`)?.checkVisibility()) return Math.round(performance.now() - t0); await new Promise((r) => setTimeout(r, 20)); } return 99999; }, [t, TABS[t]]);
await open(); await p.waitForFunction(() => navigator.serviceWorker.controller, null, { timeout: 30000 }); for (const t in TABS) await see(t); await p.waitForTimeout(6500); await c.close();
net = 700; const out = {};
for (const t in TABS) { await open(); await p.waitForFunction(() => document.querySelector('#home-body')?.innerText.length > 50, null, { timeout: 20000 }); out[t] = await see(t); await c.close(); }
console.log('重開後點進去 → 看到內容（毫秒）', JSON.stringify(out)); ck('每一頁一秒內', Object.values(out).every((x) => x < 1000));
if (!process.argv.includes('time')) {
  net = 50; const idx = JSON.parse(fs.readFileSync(root + '/data/books/index.json')); idx.books[0].zh = '全新書名測試'; over['data/books/index.json'] = Buffer.from(JSON.stringify(idx));
  await open(); await see('read'); await p.waitForTimeout(500); ck('書單有新的：自己換上', await p.waitForFunction(() => /全新書名測試/.test(JSON.stringify([...document.querySelectorAll('#read-body .bk-card')].map((x) => x.innerText))), null, { timeout: 12000 }).then(() => true, () => false));
  await p.evaluate(() => document.querySelector('.bk-card').click()); await p.waitForTimeout(500); await p.evaluate(() => document.querySelector('[data-bkch]').click()); await p.waitForSelector('#read-body [data-bs]', { timeout: 20000 }); await p.waitForTimeout(800);
  await see('listen'); await p.evaluate(() => document.querySelector('.pod-info').click()); await p.waitForTimeout(7000); const n0 = await p.evaluate(() => document.querySelector('#listen-body').innerText.length); await c.close();
  sv.close(); sv.closeAllConnections(); await open(); const r = {}; for (const t in TABS) r[t] = await see(t); ck('沒網路：每一頁都有內容', Object.values(r).every((x) => x < 1500), JSON.stringify(r));
  await see('read'); const ch = await p.evaluate(async () => { const t0 = performance.now(); document.querySelector('#view-read .bk-card')?.click(); await new Promise((r) => setTimeout(r, 200)); document.querySelector('[data-bkch]')?.click(); while (performance.now() - t0 < 15000 && !document.querySelector('#read-body [data-bs]')) await new Promise((r) => setTimeout(r, 20)); return Math.round(performance.now() - t0); }); ck('上次讀的那一章馬上打開', ch < 1500, ch); await c.close();
}
console.log(bad.length ? '有問題 ' + bad.join('；') : 'OK'); sv.close(); fs.rmSync(dir, { recursive: true, force: true }); process.exit(0);
