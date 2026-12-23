import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.pdf': 'application/pdf', '.wasm': 'application/wasm', '.mp3': 'audio/mpeg' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8809, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.goto('http://localhost:8809/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="library"]').click()); await page.waitForTimeout(800);
await page.evaluate(() => document.querySelector('.paper[data-id="cap-113"]').click()); await page.waitForTimeout(6000);
await page.evaluate(() => document.querySelector('.coach button')?.click()); await page.waitForTimeout(500);
await page.screenshot({ path: '/tmp/e-1.png' });
for (let i = 0; i < 6; i++) { await page.evaluate(() => document.querySelector('#pdf-scroll').scrollBy(0, 150)); await page.waitForTimeout(80); }
await page.waitForTimeout(500); await page.screenshot({ path: '/tmp/e-2.png' });
const hidden = await page.evaluate(() => document.body.classList.contains('exam-bars-hidden'));
await page.evaluate(() => document.querySelector('#exam-fab').click()); await page.waitForTimeout(500); await page.screenshot({ path: '/tmp/e-3.png' });
// 聽力試卷
await page.evaluate(() => document.querySelector('#btn-back').click()); await page.waitForTimeout(800);
await page.evaluate(() => { document.querySelector('[data-tab="listen"]').click(); document.querySelector('[data-lsub="exam"]').click(); }); await page.waitForTimeout(1500);
await page.evaluate(() => document.querySelector('#listen-body .paper').click()); await page.waitForTimeout(6000);
await page.evaluate(() => document.querySelector('.coach button')?.click()); await page.waitForTimeout(500);
await page.screenshot({ path: '/tmp/e-4.png' });
console.log(JSON.stringify({ hidden, errs }));
await b.close(); server.close();
