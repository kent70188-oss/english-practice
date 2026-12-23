import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.pdf': 'application/pdf', '.png': 'image/png', '.wasm': 'application/wasm', '.mp3': 'audio/mpeg', '.bcmap': 'application/octet-stream' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8802, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
await page.goto('http://localhost:8802/'); await page.waitForTimeout(2500);
const shot = (n) => page.screenshot({ path: `/tmp/f-${n}.png` });
await shot('home');
await page.click('[data-tab="library"]'); await page.waitForTimeout(1200); await shot('library');
const step = process.argv[2] || 'paper';
if (step === 'paper') {
  await page.evaluate(() => [...document.querySelectorAll('#shelves button, #shelves [data-id], #shelves .paper')].find((e) => /112/.test(e.textContent) && /會考/.test(e.textContent))?.click() || document.querySelector('#shelves [data-id]')?.click());
  await page.waitForTimeout(5000); await page.evaluate(() => document.querySelector('.coach button')?.click()); await page.waitForTimeout(500); await shot('exam');
  await page.evaluate(() => document.querySelector('#pdf-scroll').scrollBy(0, 900)); await page.waitForTimeout(800); await shot('exam2');
}
if (step === 'listen') {
  await page.click('[data-tab="listen"]'); await page.waitForTimeout(500); await shot('lsub');
  await page.click('[data-lsub="bbc"]'); await page.waitForTimeout(2500); await shot('bbc');
  await page.evaluate(() => document.querySelector('#listen-body [data-feed], #listen-body button, #listen-body .feed')?.click()); await page.waitForTimeout(2500); await shot('feed');
  await page.evaluate(() => document.querySelector('.pod-ep [data-tr]')?.click()); await page.waitForTimeout(5000); await shot('ep'); await page.evaluate(() => document.querySelector('#listen-body').closest('.page').scrollBy(0, 600)); await page.waitForTimeout(500); await shot('ep2');
}
console.log(JSON.stringify(errs.slice(0, 8)));
await b.close(); server.close();
