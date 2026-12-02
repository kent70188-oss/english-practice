import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8860, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
page.on('pageerror', (e) => console.log('ERR', e.message));
const d = (n) => { const x = new Date(); x.setDate(x.getDate() + n); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`; };
// 模擬：5 天前、4 天前、昨天各考過（舊版只記到今天的 hist），今天還沒考 → 連續 1 天、這 30 天中斷 2 天
const S = { levels: [1, 2], perDay: 15, log: { [d(-5)]: 10, [d(-4)]: 8, [d(-1)]: 12 }, hist: {},
  words: { apple: [0, d(-4), 1, 0], book: [1, d(-2), 2, 0], cat: [0, d(0), 1, 1], dog: [2, d(3), 3, 0], egg: [0, d(-3), 1, 0] } };
await page.addInitScript((S) => { const k = Object.keys(localStorage); localStorage.setItem('ep-v7000', JSON.stringify(S)); }, S);
await page.goto('http://localhost:8860/'); await page.waitForTimeout(3000);
console.log('首頁：', await page.evaluate(() => document.querySelector('.v7-streak')?.innerText));
await page.evaluate(() => document.querySelector('[data-v7="hist"]')?.click()); await page.waitForTimeout(800);
console.log('日期按鈕：', await page.evaluate(() => [...document.querySelectorAll('[data-v7day]')].map((x) => x.innerText.replace(/\n/g, ' '))));
await page.screenshot({ path: '/tmp/v7hist.png' });
await b.close(); server.close();
