import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8871, r));
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
await ctx.route(/\.(mp3|mp4|m4a)(\?|$)/, (r) => r.request().url().startsWith('http://localhost') ? r.continue() : r.fulfill({ status: 200, contentType: 'video/mp4', body: fs.readFileSync('/tmp/test70.mp4') }));
await ctx.route(/translate\.googleapis|mymemory|ytimg|youtube-nocookie|dictionaryapi/, (r) => r.fulfill({ status: 200, contentType: 'text/plain', body: '' }));
const page = await ctx.newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
await page.addInitScript(() => { window.__lsPrep = async (id) => { const has = () => document.querySelector(`[data-ls="${id}"]`); if (has()) return; const n = document.querySelectorAll('[data-lscat]').length; for (let i = 0; i < n; i++) { const c = document.querySelectorAll('[data-lscat]')[i]; if (!c) break; if (c.getAttribute('aria-expanded') !== 'true') { c.click(); for (let k = 0; k < 20 && document.querySelectorAll('[data-lscat]')[i]?.getAttribute('aria-expanded') !== 'true'; k++) await new Promise((r) => setTimeout(r, 25)); } if (has()) return; } }; });  // 教學頁改成分類卡：要先打開課程所在的分類
await page.goto('http://localhost:8871/'); await page.waitForTimeout(2500);
const today = () => page.evaluate(() => [document.querySelector('.today-head span')?.textContent, [...document.querySelectorAll('.today-item')].map((x) => x.classList.contains('done'))]);
console.log('1. 首頁今日任務：', await today());
// 學完一課
await page.evaluate(() => document.querySelector('[data-tab="lessons"]').click()); await page.waitForTimeout(1200);
console.log('2. 句子複習（還沒學）：', await page.evaluate(() => document.querySelector('.ls-rv')?.innerText.replace(/\n/g, ' ')));
await page.evaluate(() => window.__lsPrep('talk-order')); await page.evaluate(() => document.querySelector('[data-ls=\"talk-order\"]').click()); await page.waitForTimeout(300);
const nq = await page.evaluate(() => document.querySelectorAll('.ls-q').length);
for (let i = 0; i < nq; i++) { await page.evaluate((i) => document.querySelector(`.ls-opt[data-q="${i}"]`).click(), i); await page.waitForTimeout(60); }
await page.evaluate(() => document.querySelector('[data-lsback]').click()); await page.waitForTimeout(300);
console.log('3. 學完一課後：', await page.evaluate(() => document.querySelector('.ls-rv')?.innerText.replace(/\n/g, ' ')));
// 把句子改成今天到期，測複習
await page.evaluate(() => { const k = Object.keys(localStorage).find((k) => /lessons/.test(k)); const v = JSON.parse(localStorage.getItem(k)); for (const c of Object.values(v.cards)) c.due = '2000-01-01'; localStorage.setItem(k, JSON.stringify(v)); });
await page.reload(); await page.waitForTimeout(2000);
await page.evaluate(() => document.querySelector('[data-tab="lessons"]').click()); await page.waitForTimeout(1200);
console.log('4. 到期：', await page.evaluate(() => document.querySelector('.ls-rv')?.innerText.replace(/\n/g, ' ')));
await page.evaluate(() => document.querySelector('[data-rvstart]').click()); await page.waitForTimeout(300);
await page.screenshot({ path: '/tmp/rv.png' });
for (let k = 0; k < 80; k++) {
  const st = await page.evaluate(() => { if (/複習完成/.test(document.querySelector('#lessons-body').innerText)) return 'done'; const n = document.querySelector('[data-rvnext]'); if (n) { n.click(); return 'n'; } const o = [...document.querySelectorAll('[data-rv]')]; o[Math.floor(Math.random() * o.length)]?.click(); return 'o'; });
  if (st === 'done') break; await page.waitForTimeout(40);
}
console.log('5. 複習結束：', await page.evaluate(() => document.querySelector('.ls-lesson p')?.textContent));
// 邊聽邊讀
await page.evaluate(() => document.querySelector('[data-tab="read"]').click()); await page.waitForTimeout(1500);
await page.evaluate(() => document.querySelector('[data-rf="voa-asitis"]').click()); await page.waitForTimeout(2000);
console.log('6. 閱讀節目：', await page.evaluate(() => [...document.querySelectorAll('[data-rf] b')].map((x) => x.textContent)), '篇數', await page.evaluate(() => document.querySelectorAll('[data-rep]').length));
await page.evaluate(() => document.querySelector('[data-rep="0"]').click()); await page.waitForTimeout(4000);
console.log('7. 文章：', await page.evaluate(() => [document.querySelector('.rd-art h2')?.textContent, document.querySelectorAll('.rd-s').length, document.querySelector('.rd-text')?.innerText.slice(0, 80)]));
await page.evaluate(() => document.querySelector('[data-rs="1"]')?.click()); await page.waitForTimeout(200);
console.log('8. 點句子看中文：', await page.evaluate(() => document.querySelector('.rd-zh')?.textContent));
await page.evaluate(async () => { const a = document.querySelector('#rd-audio'); a.muted = true; await a.play().catch(() => {}); a.currentTime = 20; }); await page.waitForTimeout(1500);
console.log('9. 反白：', await page.evaluate(() => document.querySelectorAll('.rd-s.on').length));
await page.screenshot({ path: '/tmp/rd.png' });
// 聽滿 60 秒（快轉模擬：播放速度 4 倍）
await page.evaluate(async () => { const a = document.querySelector('#rd-audio'); a.currentTime = 0; a.playbackRate = 4; await a.play().catch(() => {}); }); await page.waitForTimeout(17000);
await page.evaluate(() => document.querySelector('[data-tab="home"]').click()); await page.waitForTimeout(800);
console.log('10. 首頁今日任務：', await today());
await page.screenshot({ path: '/tmp/today.png' });
console.log('錯誤：', errs);
await b.close(); server.close();
