// 首頁「今日名言」：顯示、背景和單字、換一句、手機寬度不超出
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8851, r));
const b = await chromium.launch();
for (const w of [320, 390]) {
  const page = await (await b.newContext({ viewport: { width: w, height: 800 } })).newPage();
  const errs = []; page.on('pageerror', (e) => errs.push(e.message));
  await page.goto('http://localhost:8851/'); await page.waitForTimeout(2500);
  const q1 = await page.evaluate(() => document.querySelector('.qt-en')?.innerText);
  await page.evaluate(() => document.querySelector('.quote-card [data-qopen]').click()); await page.waitForTimeout(300);
  const story = await page.evaluate(() => [document.querySelectorAll('.qs-story .qs-en').length, document.querySelectorAll('.qs-story .qs-zh').length, document.querySelector('.qs-story')?.innerText.slice(0, 60)]);
  await page.evaluate(() => document.querySelector('[data-qzh]').click()); await page.waitForTimeout(150);
  const enOnly = await page.evaluate(() => document.querySelectorAll('.qs-story .qs-zh').length);
  await page.evaluate(() => document.querySelector('[data-qlist]').click()); await page.waitForTimeout(150);
  const list = await page.evaluate(() => document.querySelectorAll('.qs-item').length);
  await page.evaluate(() => document.querySelectorAll('.qs-item')[0].click()); await page.waitForTimeout(150);
  const first = await page.evaluate(() => document.querySelector('.qs-q')?.innerText.slice(0, 30));
  const sameBook = await page.evaluate(async () => {
    document.querySelector('[data-qlist]').click(); await new Promise((r) => setTimeout(r, 150));
    [...document.querySelectorAll('.qs-item')].find((e) => e.textContent.includes('Reading maketh'))?.click(); await new Promise((r) => setTimeout(r, 150));
    const r = [document.querySelector('.qs-book')?.previousElementSibling?.textContent, [...document.querySelectorAll('.qs-book .qs-item')].map((e) => e.textContent.slice(0, 15))];
    [...document.querySelectorAll('.qs-item')][0]; return r;
  });
  if (!sameBook[0]?.includes('同一本書') || !sameBook[1].some((t) => t.startsWith('Some books'))) console.log('同一本書的其他名言 FAIL', JSON.stringify(sameBook));
  await page.evaluate(() => document.querySelector('[data-qlist]').click()); await page.waitForTimeout(150);
  await page.evaluate(() => document.querySelectorAll('.qs-item')[0].click()); await page.waitForTimeout(150);
  const overS = await page.evaluate(() => [...document.querySelectorAll('#quote-sheet *')].filter((e) => e.getBoundingClientRect().right > innerWidth + 1).length);
  if (w === 390) await page.screenshot({ path: '/tmp/qsheet.png' });
  const hasBook = await page.evaluate(() => !!document.querySelector('[data-qbook]'));
  if (hasBook) { await page.evaluate(() => document.querySelector('[data-qbook]').click()); await page.waitForTimeout(1500); }
  const bookOpen = await page.evaluate(() => document.querySelector('.bk-h')?.innerText.slice(0, 30) || '');
  const more = JSON.stringify({ story, enOnly, list, first, overS, hasBook, bookOpen });
  await page.evaluate(() => document.querySelector('[data-tab=home]')?.click()); await page.waitForTimeout(500);
  await page.evaluate(() => document.querySelector('[data-qnext]').click()); await page.waitForTimeout(200);
  const q2 = await page.evaluate(() => document.querySelector('.qt-en')?.innerText);
  const over = await page.evaluate(() => [...document.querySelectorAll('.quote-card *')].filter((e) => e.getBoundingClientRect().right > innerWidth + 1).length);
    console.log(w, JSON.stringify({ q1: q1?.slice(0, 50), more, changed: q1 !== q2, over, errs }));
}
await b.close(); server.close();
