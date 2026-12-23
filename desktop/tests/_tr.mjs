import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8818, r));
const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
await page.goto('http://localhost:8818/'); await page.waitForTimeout(2500);
await page.tap('.nav [data-tab="listen"]'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('.pod-ep [data-ep]').click()); await page.waitForTimeout(1500);
await page.evaluate(() => { const a = document.querySelector('#pod-audio'); a.muted = true; a.play(); }); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('#tr-box') || document.querySelector('.pod-ep [data-tr]').click()); await page.waitForTimeout(2500); // 按播放就會整頁打開這一集
await page.evaluate(() => document.querySelectorAll('[data-tlrep]')[2]?.click()); await page.waitForTimeout(3000);
const loop = await page.evaluate(() => ({ on: !!document.querySelector('[data-tlrep].on'), t: document.querySelector('#pod-audio').currentTime }));

await page.evaluate(() => document.querySelectorAll('[data-tlsay]')[1]?.click()); await page.waitForTimeout(500);
await page.evaluate(() => document.querySelector('.tr-lines').scrollIntoView()); await page.waitForTimeout(300);
await page.screenshot({ path: '/tmp/tr.png' });
await page.evaluate(() => document.querySelector('[data-tab="history"]').click()); await page.waitForTimeout(800);
await page.screenshot({ path: '/tmp/wr.png' });
await page.evaluate(() => document.querySelector('[data-tab="wrong"]').click()); await page.waitForTimeout(800);
const wsub = await page.evaluate(() => document.querySelector('#wrong-sub').textContent + ' | ' + document.querySelector('#btn-practice').textContent);
console.log(JSON.stringify({ loop, wsub, errs }));
await b.close(); server.close();
