// 單字測驗：中途「結束」再進來，進度要接著算（不是又從 1 開始）；手機儲存空間滿了時，答題進度還是要存得進去
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8836, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.addInitScript(() => { window.__said = []; window.speechSynthesis.speak = (u) => window.__said.push(u.text); HTMLMediaElement.prototype.play = function () { window.__said.push(this.src.includes("/exsay/") ? "AI:" + this.src : this.src); return Promise.resolve(); }; });
await page.goto('http://localhost:8836/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-v7="per"]') || document.querySelector('.v7-more summary').click());
const tot = () => page.evaluate(() => document.querySelector('#v7-run')?.innerText.replace(/\s+/g, ' ').slice(0, 40));
await page.tap('[data-v7="start"]'); await page.waitForTimeout(600);
console.log('第一次開始：', await tot());
for (let i = 0; i < 6; i++) { await page.evaluate(() => document.querySelector('[data-v7opt]')?.click()); await page.waitForTimeout(250); await page.evaluate(() => document.querySelector('#v7-run [data-v7=next]')?.click()); await page.waitForTimeout(250); }
console.log('答了 6 題：', await tot());
await page.evaluate(() => [...document.querySelectorAll('#v7-run button')].find((b) => b.textContent.trim() === '結束')?.click()); await page.waitForTimeout(800);
console.log('首頁：', await page.evaluate(() => document.querySelector('#v7-home')?.innerText.slice(0, 200)));
await page.tap('[data-v7="start"]'); await page.waitForTimeout(600);
console.log('再開始：', await tot());
await page.reload(); await page.waitForTimeout(2500);
await page.tap('[data-v7="start"]'); await page.waitForTimeout(600);
console.log('重新整理後再開始：', await tot());
// 錯題練習：答錯自動加入；單字本不自動加，按「加入單字本」才加；今日任務做完一整輪才打勾
const bk = await page.evaluate(async () => {
  const J = (k) => JSON.parse(localStorage.getItem(k) || '{}');
  const run = document.querySelector('#v7-run');
  const q = run.querySelector('.v7-q').innerText;
  const wrongOpt = [...run.querySelectorAll('[data-v7opt]')].find((b) => !q.includes(b.textContent)) || run.querySelector('[data-v7opt]');
  wrongOpt.click();
  await new Promise((r) => setTimeout(r, 500));
  const ok = !!run.querySelector('.v7-fb.ok');
  const book = Object.keys(J('ep-wrongbook')).length;
  const vocab0 = Object.values(J('ep-vocab')).filter((v) => v.custom).length;
  run.querySelector('[data-v7add]')?.click();
  await new Promise((r) => setTimeout(r, 500));
  return { ok, book, vocab0, vocab1: Object.values(J('ep-vocab')).filter((v) => v.custom).length, daily: JSON.stringify(J('ep-daily')), booked: run.querySelector('.v7-booked')?.textContent };
});
console.log('錯題／單字本／今日任務：', JSON.stringify(bk));
console.log((bk.ok || bk.book >= 1) && bk.vocab0 === 0 && bk.vocab1 === 1 && !/words/.test(bk.daily) ? '錯題 OK' : '錯題 問題');
// 儲存空間塞滿快取時，答題進度還是要存得進去（會先清快取）
await page.evaluate(() => document.querySelector('#v7-run [data-v7=next]')?.click()); await page.waitForTimeout(400);
const filled = await page.evaluate(() => { let n = 0; for (const sz of [500000, 50000, 5000, 500, 50, 5]) { const big = 'x'.repeat(sz); try { for (let i = 0; i < 400; i++) { localStorage.setItem('ep-zh-fill' + n, big); n++; } } catch {} } return n; });
const before = await page.evaluate(() => localStorage.getItem('ep-v7000')?.length || 0);
await page.evaluate(() => document.querySelector('[data-v7opt]')?.click()); await page.waitForTimeout(800);
const after = await page.evaluate(() => ({ len: localStorage.getItem('ep-v7000')?.length || 0, left: Object.keys(localStorage).filter((k) => k.startsWith('ep-zh-fill')).length }));
console.log('塞了', filled, '個快取；進度存檔大小', before, '→', after.len, '；剩下快取', after.left);
console.log(after.len !== before ? '儲存空間 OK' : '儲存空間 問題');
await b.close(); server.close();
