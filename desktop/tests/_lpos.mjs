// 聽到哪裡：播到一半關掉，重新打開首頁有「繼續收聽」、按了從那裡接著聽、清單顯示進度
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8897, r));
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
await ctx.addInitScript(() => {
  HTMLMediaElement.prototype.play = function () { return Promise.resolve(); };
  Object.defineProperty(HTMLMediaElement.prototype, 'duration', { get() { return 360; } });
  const ct = new WeakMap();
  Object.defineProperty(HTMLMediaElement.prototype, 'currentTime', { get() { return ct.get(this) || 0; }, set(v) { ct.set(this, v); } });
});
const page = await ctx.newPage();
page.on('pageerror', (e) => console.log('ERR', e.message));
await page.goto('http://localhost:8897/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="listen"]').click()); await page.waitForTimeout(1000);
await page.evaluate(() => document.querySelector('[data-mlg="bbc"]')?.click()); await page.waitForSelector('[data-ep]', { timeout: 20000 });
await page.evaluate(() => document.querySelector('[data-ep="1"]').click()); await page.waitForTimeout(800);
// 聽到 2:35 暫停
await page.evaluate(() => { const a = document.querySelector('#pod-audio'); a.currentTime = 155; a.dispatchEvent(new Event('timeupdate')); a.dispatchEvent(new Event('pause')); }); await page.waitForTimeout(800);
console.log('存起來的：', await page.evaluate(() => { const d = JSON.parse(localStorage.getItem('ep-kv-listen') || '{}'); const k = d.last; return k ? { title: d.eps[k].title, t: d.eps[k].t } : null; }));
// 重新打開
await page.reload(); await page.waitForTimeout(3000);
console.log('首頁繼續收聽：', await page.evaluate(() => document.querySelector('.lresume')?.innerText.replace(/\n/g, ' ')));
await page.screenshot({ path: '/tmp/lpos-home.png' });
await page.evaluate(() => document.querySelector('[data-lresume]').click()); await page.waitForTimeout(2500);
const a = await page.evaluate(() => { const au = document.querySelector('#pod-audio'); au.dispatchEvent(new Event('loadedmetadata')); return { title: document.querySelector('.pod-now b')?.textContent, t: au.currentTime }; });
console.log('按繼續聽：', a);
console.log('清單上的進度：', await page.evaluate(() => [...document.querySelectorAll('.pod-badge')].map((x) => x.textContent).filter((x) => /聽到|已聽完/.test(x))));
await b.close(); server.close();
