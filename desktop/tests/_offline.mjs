// 離線：App 本身裝好就能離線打開每一頁；設定裡可以下載資料包；Podcast 可以一集一集存到手機、沒網路也能播（含拖動進度條）
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.mp3': 'audio/mpeg' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8841, r));
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
await ctx.route((u) => u.protocol === 'https:' && !/googleapis|mymemory|dictionaryapi|github|youtube|ytimg/.test(u.host), (r) => r.fulfill({ status: 200, headers: { 'content-type': 'audio/mpeg', 'access-control-allow-origin': '*' }, body: fs.readFileSync('/tmp/test70.mp4') }));
const page = await ctx.newPage();
await ctx.addInitScript(() => { try { if (!sessionStorage.getItem('t')) localStorage.setItem('ep-off-auto', '0'); } catch {} }); // 這個測試測手動下載，先關掉自動下載
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.goto('http://localhost:8841/'); await page.waitForTimeout(3000);
await page.evaluate(() => navigator.serviceWorker.ready); await page.reload(); await page.waitForTimeout(3000);
const nApp = await page.evaluate(async () => (await (await caches.open((await caches.keys()).find((k) => k.startsWith('ep-app-')))).keys()).length);
console.log('App 存進手機的檔案：', nApp);
// 設定：離線使用
await page.evaluate(() => document.querySelector('.nav [data-tab=settings]').click()); await page.waitForTimeout(1500);
const packs = await page.evaluate(() => [...document.querySelectorAll('.off-pack')].map((p) => p.innerText.replace(/\s+/g, ' ')));
console.log('資料包：', packs);
await page.evaluate(() => document.querySelector('.off-all [data-off="get"]').click());
for (let i = 0; i < 40 && !(await page.evaluate(() => /下載中/.test(document.querySelector('.off-all')?.innerText || ''))); i++) await page.waitForTimeout(300);
const busy = await page.evaluate(() => document.querySelector('.off-all').innerText.replace(/\s+/g, ' '));
console.log('全部下載中：', busy);
await page.waitForTimeout(4000);
await page.evaluate(() => document.querySelector('.off-all [data-off="stop"]')?.click());
for (let i = 0; i < 40 && (await page.evaluate(() => /下載中/.test(document.querySelector('.off-all')?.innerText || ''))); i++) await page.waitForTimeout(500);
const core = await page.evaluate(() => document.querySelector('.off-all').innerText.replace(/\s+/g, ' '));
console.log('停止後：', core, /已下載|全部下載好/.test(core) ? 'OK' : 'NG');
// Podcast：下載一集（找允許下載的節目）
await page.evaluate(() => document.querySelector('.nav [data-tab=listen]').click()); await page.waitForTimeout(1500);
await page.evaluate(() => document.querySelector('[data-podf]').click()); await page.waitForTimeout(2500);
const offBtn = await page.$('[data-off-act="get"]');
console.log('有下載按鈕：', !!offBtn);
await page.evaluate(() => document.querySelector('[data-off-act="get"]').click());
for (let i = 0; i < 30 && !(await page.$('[data-off-act="del"]')); i++) await page.waitForTimeout(500);
const saved = !!(await page.$('[data-off-act="del"]'));
console.log('存到手機：', saved);
// 斷網：重新打開 App、看教學、單字測驗、播放剛剛存的那一集
await ctx.setOffline(true);
await page.reload(); await page.waitForTimeout(3000);
const shell = await page.evaluate(() => !!document.querySelector('.nav [data-tab=listen]'));
await page.evaluate(() => document.querySelector('.nav [data-tab=lessons]')?.click()); await page.waitForTimeout(1200);
const lessons = await page.evaluate(() => document.querySelectorAll('#lessons-body [data-lesson], #lessons-body .ls-card, #lessons-body button').length);
await page.evaluate(() => document.querySelector('.nav [data-tab=listen]').click()); await page.waitForTimeout(1500);
await page.evaluate(() => document.querySelector('[data-podf]').click()); await page.waitForTimeout(2500);
const listOk = await page.evaluate(() => document.querySelectorAll('.pod-ep').length);
await page.evaluate(() => document.querySelector('[data-ep="0"]').click()); await page.waitForTimeout(2500);
const play = await page.evaluate(async () => { const a = document.querySelector('#pod-audio'); if (!a) return 'no audio'; await new Promise((r) => setTimeout(r, 1000)); a.currentTime = 30; await new Promise((r) => setTimeout(r, 1500)); return { err: a.error?.code || 0, dur: Math.round(a.duration), t: Math.round(a.currentTime), ready: a.readyState }; });
console.log('斷網：App 打開', shell, '教學', lessons, '節目集數', listOk, '播放', JSON.stringify(play));
const ok = nApp > 50 && packs.length >= 5 && /已下載/.test(core) && saved && shell && lessons > 0 && listOk > 0 && play.err === 0 && play.dur > 60 && play.t >= 29;
console.log(ok ? 'OK' : '問題', errs);
await b.close(); server.close();
