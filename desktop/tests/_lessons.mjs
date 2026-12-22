import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8869, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
await page.addInitScript(() => { window.__lsPrep = async (id) => { const has = () => document.querySelector(`[data-ls="${id}"]`); if (has()) return; const n = document.querySelectorAll('[data-lscat]').length; for (let i = 0; i < n; i++) { const c = document.querySelectorAll('[data-lscat]')[i]; if (!c) break; if (c.getAttribute('aria-expanded') !== 'true') { c.click(); for (let k = 0; k < 20 && document.querySelectorAll('[data-lscat]')[i]?.getAttribute('aria-expanded') !== 'true'; k++) await new Promise((r) => setTimeout(r, 25)); } if (has()) return; } }; });  // 教學頁改成分類卡：要先打開課程所在的分類
await page.goto('http://localhost:8869/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="lessons"]').click()); await page.waitForTimeout(1200);
console.log('分類：', await page.evaluate(() => [...document.querySelectorAll('[data-lscat]')].map((h) => h.querySelector('.cat-name').textContent + ' ' + h.querySelector('.cat-n').textContent)));
await page.screenshot({ path: '/tmp/ls_list.png' });
// 每一課都打開、全部作答，確認沒錯誤、沒超出畫面、undefined
const ids = await page.evaluate(async () => (await (await fetch('lessons.json')).json()).cats.flatMap((c) => c.lessons.map((l) => l.id)));
let bad = [];
for (const id of ids) {
  if (!(await page.evaluate((id) => !!document.querySelector(`[data-ls="${id}"]`), id))) { await page.evaluate(() => document.querySelector('[data-lsback]')?.click()); await page.waitForTimeout(100); await page.evaluate((id) => window.__lsPrep(id), id); }
  await page.evaluate((id) => { const b = document.querySelector(`[data-ls="${id}"]`) || null; if (b) b.click(); else { document.querySelector('[data-lsback]')?.click(); } }, id);
  await page.waitForTimeout(150);
  if (!(await page.evaluate(() => !!document.querySelector('.ls-lesson')))) { await page.evaluate((id) => { document.querySelector('[data-lsback]')?.click(); }, id); await page.waitForTimeout(100); await page.evaluate((id) => window.__lsPrep(id), id); await page.evaluate((id) => document.querySelector(`[data-ls="${id}"]`).click(), id); await page.waitForTimeout(150); }
  const nq = await page.evaluate(() => document.querySelectorAll('.ls-q').length);
  for (let i = 0; i < nq; i++) { await page.evaluate((i) => document.querySelector(`.ls-opt[data-q="${i}"]`).click(), i); await page.waitForTimeout(40); }
  const r = await page.evaluate(() => ({ txt: document.querySelector('.ls-lesson').innerText, over: [...document.querySelectorAll('.ls-lesson *')].filter((e) => e.getBoundingClientRect().right > innerWidth + 1).length, res: document.querySelector('.ls-result')?.textContent }));
  if (/undefined|NaN/.test(r.txt) || r.over || !r.res) bad.push([id, r.over, r.res]);
  await page.evaluate(() => document.querySelector('[data-lsback]').click()); await page.waitForTimeout(100);
}
console.log('檢查', ids.length, '課，問題：', bad);
console.log('進度：', await page.evaluate(() => document.querySelector('.ls-sum b').textContent));
await page.evaluate(() => window.__lsPrep('talk-order')); await page.evaluate(() => document.querySelector('[data-ls=\"talk-order\"]').click()); await page.waitForTimeout(300);
await page.screenshot({ path: '/tmp/ls_lesson.png' });
await page.evaluate(() => document.querySelector('.ls-quiz').scrollIntoView()); await page.screenshot({ path: '/tmp/ls_quiz.png' });
await page.reload(); await page.waitForTimeout(2000);
await page.evaluate(() => document.querySelector('[data-tab="lessons"]').click()); await page.waitForTimeout(1000);
console.log('重新整理後進度：', await page.evaluate(() => document.querySelector('.ls-sum b').textContent));
console.log('錯誤：', errs);
await b.close(); server.close();
