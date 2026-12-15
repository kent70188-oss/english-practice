// 首頁「今日名言」：顯示、背景和單字、換一句、手機寬度不超出
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8851, r));
const b = await chromium.launch();
for (const w of [320, 390]) {
  const page = await (await b.newContext({ viewport: { width: w, height: 800 } })).newPage();
  const errs = []; page.on('pageerror', (e) => errs.push(e.message));
  await page.goto('http://localhost:8851/'); await page.waitForTimeout(2500);
  const q1 = await page.evaluate(() => document.querySelector('.qt-en')?.innerText);
  await page.evaluate(() => document.querySelector('[data-qmore]').click()); await page.waitForTimeout(200);
  const more = await page.evaluate(() => document.querySelector('.qt-more')?.innerText.slice(0, 40));
  await page.evaluate(() => document.querySelector('[data-qnext]').click()); await page.waitForTimeout(200);
  const q2 = await page.evaluate(() => document.querySelector('.qt-en')?.innerText);
  const over = await page.evaluate(() => [...document.querySelectorAll('.quote-card *')].filter((e) => e.getBoundingClientRect().right > innerWidth + 1).length);
  if (w === 390) await page.evaluate(() => document.querySelector('.quote-card').scrollIntoView()), await page.screenshot({ path: '/tmp/quote.png' });
  console.log(w, JSON.stringify({ q1: q1?.slice(0, 50), more, changed: q1 !== q2, over, errs }));
}
await b.close(); server.close();
