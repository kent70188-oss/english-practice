import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8864, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
// 記下每個 Audio 播放時的速度
await page.addInitScript(() => { const p = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { (window.__rates ||= []).push([this.src.split('/').pop(), this.playbackRate]); return p.call(this).catch(() => {}); }; });
await page.goto('http://localhost:8864/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="settings"]').click()); await page.waitForTimeout(600);
for (const r of ['0.6', '1.2']) {
  await page.evaluate((r) => { const s = document.querySelector('#speech-rate'); s.value = r; s.dispatchEvent(new Event('input')); s.dispatchEvent(new Event('change')); }, r);
  await page.evaluate(() => document.querySelector('#speech-test-word').click()); await page.waitForTimeout(400);
}
console.log('真人錄音播放速度：', await page.evaluate(() => window.__rates));
console.log('錯誤：', errs);
await b.close(); server.close();
