import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
let trKey = null;
const fake = { url: '', source: 'page', timingBy: 'whisper', timingVer: 3, lines: [
  { en: 'Hi Phil. How do you find tests and exams?', zh: '嗨 Phil，你覺得考試怎麼樣？' },
  { en: 'This episode is brought to you by Acme Bank.', zh: '本集由 Acme 銀行贊助。', ad: true },
  { en: 'Open an account today and get fifty dollars.', zh: '今天開戶送五十美元。', ad: true },
  { en: 'Well, it has been a while since I have taken an exam.', zh: '嗯，我已經很久沒考試了。' }],
  timing: { lines: [[1, 1.3, 1.6, 1.9, 2.2, 2.5, 2.8, 3.1, 3.4], [6, 6.3, 6.6, 6.9, 7.2, 7.5, 7.8, 8.1], [9, 9.3, 9.6, 9.9, 10.2, 10.5, 10.8, 11.1], [20, 20.3, 20.6, 20.9, 21.2, 21.5, 21.8, 22.1, 22.4, 22.7, 23]], end: 25, dur: 0 } };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]);
  if (/\/podcast\/tr\/[0-9a-f]{16}\.json$/.test(u)) { res.writeHead(200, { 'content-type': 'application/json' }); return res.end(JSON.stringify(fake)); }
  if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8895, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
page.on('pageerror', (e) => console.log('ERR', e.message));
await page.addInitScript(() => {
  HTMLMediaElement.prototype.play = function () { return Promise.resolve(); };
  Object.defineProperty(HTMLMediaElement.prototype, 'duration', { get() { return 30; } });
  let ct = 0; Object.defineProperty(HTMLMediaElement.prototype, 'currentTime', { get() { return ct; }, set(v) { ct = v; this.dispatchEvent(new Event('timeupdate')); } });
  Object.defineProperty(HTMLMediaElement.prototype, 'paused', { get() { return false; } });
});
await page.goto('http://localhost:8895/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="listen"]').click()); await page.waitForTimeout(1000);
await page.evaluate(() => document.querySelector('[data-mlg="bbc"]')?.click()); await page.waitForSelector('[data-ep]', { timeout: 20000 });
await page.evaluate(() => document.querySelector('[data-ep]').click()); await page.waitForTimeout(600);
await page.evaluate(() => document.querySelector('[data-tr]').click()); await page.waitForTimeout(2000);
console.log('廣告標籤：', await page.evaluate(() => [...document.querySelectorAll('.tr-tag.ad')].length), '跳過按鈕：', await page.evaluate(() => document.querySelectorAll('[data-skipad]').length));
await page.evaluate(() => { const a = document.querySelector('#pod-audio'); a.currentTime = 7; a.dispatchEvent(new Event('timeupdate')); }); await page.waitForTimeout(400);
console.log('播到廣告（7 秒）浮動按鈕出現：', await page.evaluate(() => !document.querySelector('.tr-skip-fab').classList.contains('hidden')));
await page.evaluate(() => document.querySelector('.tr-ad')?.scrollIntoView({ block: 'center' })); await page.waitForTimeout(300); await page.screenshot({ path: '/tmp/ads.png' });
await page.evaluate(() => document.querySelector('.tr-skip-fab').click()); await page.waitForTimeout(400);
console.log('按跳過後時間：', await page.evaluate(() => document.querySelector('#pod-audio').currentTime), '浮動按鈕隱藏：', await page.evaluate(() => document.querySelector('.tr-skip-fab').classList.contains('hidden')));
await b.close(); server.close();
