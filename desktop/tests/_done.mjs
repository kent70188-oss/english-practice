import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8873, r));
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
const MP4 = fs.readFileSync('/tmp/test70.mp4');
await ctx.route(/\.(mp3|mp4|m4a)(\?|$)/, (r) => {
  if (r.request().url().startsWith('http://localhost')) return r.continue();
  const m = /bytes=(\d+)-(\d*)/.exec(r.request().headers().range || '');
  if (!m) return r.fulfill({ status: 200, contentType: 'video/mp4', headers: { 'accept-ranges': 'bytes' }, body: MP4 });
  const a = +m[1], z = m[2] ? +m[2] : MP4.length - 1;
  return r.fulfill({ status: 206, contentType: 'video/mp4', headers: { 'accept-ranges': 'bytes', 'content-range': `bytes ${a}-${z}/${MP4.length}` }, body: MP4.subarray(a, z + 1) });
});
await ctx.route(/translate\.googleapis|mymemory|dictionaryapi|ytimg|youtube-nocookie/, (r) => r.fulfill({ status: 200, contentType: 'text/plain', body: '' }));
const page = await ctx.newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
await page.goto('http://localhost:8873/'); await page.waitForTimeout(2500);
const toEnd = (sel) => page.evaluate(async (sel) => { const v = document.querySelector(sel); v.muted = true; await v.play().catch(() => {}); await new Promise((r) => setTimeout(r, 400)); v.currentTime = v.duration - 0.5; await new Promise((r) => setTimeout(r, 1500)); }, sel);
// 影片
await page.evaluate(() => document.querySelector('[data-tab="video"]').click()); await page.waitForTimeout(3000);
await page.evaluate(() => document.querySelector('[data-vsrc^="voa:"]')?.click()); await page.waitForTimeout(1500);
await page.evaluate(() => document.querySelector('[data-vep="0"]').click()); await page.waitForTimeout(2500);
await toEnd('#vid-player');
await page.evaluate(() => document.querySelector('[data-vsrc^="voa:"]')?.click()); await page.waitForTimeout(800);
console.log('影片：', await page.evaluate(() => document.querySelector('[data-vep="0"]')?.innerText.replace(/\n/g, ' ').slice(0, 60)));
// YouTube
const hasYt = await page.evaluate(() => !!document.querySelector('[data-yt]'));
if (hasYt) { await page.evaluate(() => document.querySelector('[data-yt]').click()); await page.waitForTimeout(500); console.log('YouTube：', await page.evaluate(() => document.querySelector('[data-yt]').innerText.replace(/\n/g, ' ').slice(0, 50))); }
// 閱讀
await page.evaluate(() => document.querySelector('[data-tab="read"]').click()); await page.waitForTimeout(1500);
await page.evaluate(() => document.querySelector('[data-rf="voa-asitis"]').click()); await page.waitForTimeout(2000);
await page.evaluate(() => document.querySelector('[data-rep="0"]').click()); await page.waitForTimeout(3500);
await toEnd('#rd-audio');
await page.evaluate(() => document.querySelector('[data-rback]').click()); await page.waitForTimeout(800);
console.log('閱讀：', await page.evaluate(() => document.querySelector('[data-rep="0"]')?.innerText.replace(/\n/g, ' ').slice(0, 60)));
// 教學
await page.evaluate(() => document.querySelector('[data-tab="lessons"]').click()); await page.waitForTimeout(1200);
await page.evaluate(() => document.querySelector('[data-ls="talk-greet"]').click()); await page.waitForTimeout(300);
const nq = await page.evaluate(() => document.querySelectorAll('.ls-q').length);
for (let i = 0; i < nq; i++) { await page.evaluate((i) => document.querySelector(`.ls-opt[data-q="${i}"]`).click(), i); await page.waitForTimeout(60); }
await page.evaluate(() => document.querySelector('[data-lsback]').click()); await page.waitForTimeout(300);
console.log('教學：', await page.evaluate(() => document.querySelector('[data-ls="talk-greet"].ls-item')?.innerText.replace(/\n/g, ' ')));
// 重新整理後還在
await page.reload(); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="read"]').click()); await page.waitForTimeout(1500);
await page.evaluate(() => document.querySelector('[data-rf="voa-asitis"]').click()); await page.waitForTimeout(1500);
console.log('重新整理後閱讀：', await page.evaluate(() => document.querySelector('[data-rep="0"]')?.innerText.includes('已讀完')));
// 測驗卡片：放一筆作答紀錄
await page.evaluate(() => document.querySelector('[data-tab="library"]').click()); await page.waitForTimeout(1500);
await page.evaluate(() => { const id = document.querySelector('.paper')?.dataset.id; const k = Object.keys(localStorage).find((k) => /history/.test(k)) || 'ep-history'; localStorage.setItem(k, JSON.stringify([{ paperId: id, date: Date.now(), percent: 84, score: 84, total: 100 }])); });
await page.reload(); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="library"]').click()); await page.waitForTimeout(1500);
console.log('試卷卡片文字：', await page.evaluate(() => document.querySelector('.paper.done .foot')?.innerText.replace(/\n/g, ' ')));
console.log('試卷卡片（有做過的）：', await page.evaluate(() => [...document.querySelectorAll('.paper.done')].length, '張'));
await page.screenshot({ path: '/tmp/done_lib.png' });
console.log('錯誤：', errs);
await b.close(); server.close();
