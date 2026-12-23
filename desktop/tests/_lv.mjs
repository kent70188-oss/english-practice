import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8808, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
await page.goto('http://localhost:8808/'); await page.waitForTimeout(2500);
await page.tap('.v7-more summary'); await page.waitForTimeout(300);
const r = [];
for (const lv of [3, 4, 2]) { await page.tap(`[data-v7lv="${lv}"]`); await page.waitForTimeout(400); r.push(await page.evaluate(() => ({ open: document.querySelector('.v7-more').open, lv: [...document.querySelectorAll('[data-v7lv]:checked')].map((x) => x.dataset.v7lv).join('') }))); }
await page.selectOption('[data-v7="per"]', '20'); await page.waitForTimeout(400);
r.push(await page.evaluate(() => ({ open: document.querySelector('.v7-more').open, per: document.querySelector('[data-v7="per"]').value, today: document.querySelectorAll('.v7-today b')[1].textContent })));
await page.screenshot({ path: '/tmp/lv.png' });
console.log(JSON.stringify(r));
await b.close(); server.close();
