import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8823, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
await page.goto('http://localhost:8823/'); await page.waitForTimeout(3000);
await page.evaluate(() => document.querySelector('[data-tab="dict"]').click()); await page.waitForTimeout(800);
for (const w of ['give', 'ubiquitous']) {
  await page.fill('#word-q', w); await page.waitForTimeout(1500);
  await page.evaluate((w) => document.querySelector(`.wl-list [data-word="${w}"]`)?.click(), w); await page.waitForTimeout(2500);
  const r = await page.evaluate(() => ({ h: document.querySelector('#entry .hw h2')?.textContent, rich: !!document.querySelector('#entry .ws-detail'), sum: document.querySelector('#entry .ws-detail summary')?.textContent }));
  if (r.rich) { await page.evaluate(() => document.querySelector('#entry .ws-detail summary').click()); await page.waitForTimeout(400); r.morph = await page.evaluate(() => document.querySelectorAll('#entry .ws-detail .ws-ex').length); await page.screenshot({ path: '/tmp/rich.png' }); }
  console.log(JSON.stringify(r));
}
console.log('errs', errs); await b.close(); server.close();
