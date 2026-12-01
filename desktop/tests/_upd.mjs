import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const [k1,k2,k3] = '3125553910c17da8,c4010da5a60f6e0d,9a3d4aa7efe2cae3'.split(',');
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]);
  if (u === '/data/podcast/ai.json') { res.writeHead(200, {'content-type':'application/json'}); return res.end(JSON.stringify({[k1]:'sync',[k2]:'sync',[k3]:'ai'})); }
  if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8840, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
page.on('pageerror', (e) => console.log('ERR', e.message));
await page.goto('http://localhost:8840/'); await page.waitForTimeout(3000);
await page.screenshot({ path: '/tmp/upd-home.png' });
await page.evaluate(() => document.querySelector('[data-tab="listen"]').click()); await page.waitForTimeout(1500);
await page.evaluate(() => document.querySelector('[data-mlg="bbc"]')?.click()); await page.waitForSelector('[data-ep]', { timeout: 20000 }); await page.waitForTimeout(1500);
console.log(await page.evaluate(() => [...document.querySelectorAll('.pod-badge')].slice(0, 5).map((b) => b.textContent)));
await page.screenshot({ path: '/tmp/upd-listen.png' });
// 按「知道了」後重新整理就不再出現
await page.evaluate(() => document.querySelector('[data-tab="home"]').click());
await page.evaluate(() => document.querySelector('.upd-note button')?.click());
await page.reload(); await page.waitForTimeout(3000);
console.log('reload 後還有提示嗎', await page.evaluate(() => !!document.querySelector('.upd-note')));
await b.close(); server.close();
