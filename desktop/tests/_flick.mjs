import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.pdf': 'application/pdf', '.wasm': 'application/wasm' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8814, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
page.on('dialog', (d) => d.accept());
await page.goto('http://localhost:8814/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="library"]').click()); await page.waitForTimeout(800);
await page.evaluate(() => document.querySelector('.paper[data-id="gsat-113"]').click()); await page.waitForTimeout(6000);
await page.evaluate(() => document.querySelector('.coach button')?.click()); await page.waitForTimeout(500);
// 記錄工具列切換次數＋卷子左右
const r = await page.evaluate(async () => {
  let toggles = 0; let last = document.body.classList.contains('exam-bars-hidden');
  const mo = new MutationObserver(() => { const h = document.body.classList.contains('exam-bars-hidden'); if (h !== last) toggles++, (last = h); });
  mo.observe(document.body, { attributes: true });
  const sc = document.querySelector('#pdf-scroll');
  for (let i = 0; i < 30; i++) { sc.scrollBy(0, 40); await new Promise((r) => setTimeout(r, 30)); }
  await new Promise((r) => setTimeout(r, 600));
  const t1 = toggles;
  for (let i = 0; i < 10; i++) { sc.scrollBy(0, -8); await new Promise((r) => setTimeout(r, 30)); }
  await new Promise((r) => setTimeout(r, 600));
  sc.scrollLeft = 200;
  const left = sc.scrollLeft, sw = sc.scrollWidth, cw = sc.clientWidth;
  const pg = document.querySelector('.pdf-page').getBoundingClientRect();
  return { downToggles: t1, afterSmallUp: toggles, hidden: last, left, sw, cw, pageL: Math.round(pg.left), pageR: Math.round(innerWidth - pg.right) };
});
await page.screenshot({ path: '/tmp/fl.png' });
for (let i = 0; i < 3; i++) { await page.evaluate(() => document.querySelector('#exam-fab')?.click() || 0); await page.evaluate(() => document.querySelector('#zoom-in').click()); await page.waitForTimeout(900); }
const z = await page.evaluate(() => { const sc = document.querySelector('#pdf-scroll'); const pg = document.querySelector('.pdf-page').getBoundingClientRect(); return { zoom: document.querySelector('#zoom-label').textContent, cls: sc.className, left: Math.round(sc.scrollLeft), max: sc.scrollWidth - sc.clientWidth, pageL: Math.round(pg.left), pageR: Math.round(innerWidth - pg.right) }; });
console.log('zoomed', JSON.stringify(z));
console.log(JSON.stringify(r));
await b.close(); server.close();
