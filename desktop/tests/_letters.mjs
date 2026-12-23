import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8830, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
page.on('crash', () => console.log('CRASH')); page.on('pageerror', (e) => console.log('ERR', e.message));
await page.goto('http://localhost:8830/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="words"]').click()); await page.waitForTimeout(1500);
const btns = await page.evaluate(() => [...document.querySelectorAll('#view-words button')].map((b) => b.textContent.trim()).filter((t) => /^[A-Z]$/.test(t)).length);
console.log('letters', btns);
for (const L of 'ABCDEFGH') {
  const t0 = Date.now();
  await page.evaluate((L) => [...document.querySelectorAll('#view-words button')].find((b) => b.textContent.trim() === L)?.click(), L);
  await page.waitForTimeout(400);
  const m = await page.evaluate(() => ({ nodes: document.querySelectorAll('#view-words *').length, heap: Math.round((performance.memory?.usedJSHeapSize || 0) / 1e6) }));
  console.log(L, Date.now() - t0, 'ms', JSON.stringify(m));
}
await b.close(); server.close();
