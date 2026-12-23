import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.pdf': 'application/pdf', '.png': 'image/png', '.wasm': 'application/wasm', '.mp3': 'audio/mpeg' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8801, r));
const b = await chromium.launch();
const W = +(process.argv[2] || 390);
const page = await (await b.newContext({ viewport: { width: W, height: 844 }, isMobile: W < 800, hasTouch: W < 800 })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
await page.goto('http://localhost:8801/'); await page.waitForTimeout(2500);
const tabs = (process.argv[3] || 'home,library,wrong,words,dict,listen,history,settings').split(',');
for (const t of tabs) {
  await page.evaluate((t) => document.querySelector(`[data-tab="${t}"]`)?.click(), t); await page.waitForTimeout(1500);
  await page.screenshot({ path: `/tmp/ep-${W}-${t}.png` });
}
console.log(JSON.stringify(errs.slice(0, 10)));
await b.close(); server.close();
