import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8901, r));
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
await ctx.route(/translate\.googleapis|mymemory|dictionaryapi/, (r) => r.fulfill({ status: 200, contentType: 'application/json', body: '[[["（翻譯）","x"]]]' }));
const page = await ctx.newPage();
page.on('pageerror', (e) => console.log('ERR', e.message));
await page.goto('http://localhost:8901/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="listen"]').click()); await page.waitForTimeout(1000);
await page.evaluate(() => document.querySelector('[data-mlg="bbc"]')?.click()); await page.waitForFunction(() => [...document.querySelectorAll('.pod-info p')].filter((p) => p.firstChild?.nodeType === 3 && p.textContent.length > 80).length > 2, null, { timeout: 20000 });
async function trySel(where) {
  await page.evaluate(() => document.querySelector('#pop')?.classList.add('hidden'));
  const r = await page.evaluate((where) => {
    const ps = [...document.querySelectorAll('.pod-info p')].filter((p) => p.firstChild?.nodeType === 3 && p.textContent.length > 80);
    // 捲到讓一段描述在畫面上方或下方
    const el = ps[1];
    el.scrollIntoView({ block: where === 'top' ? 'start' : 'end' });
    window.scrollBy(0, where === 'top' ? -120 : 0);
    const tn = el.firstChild; const range = document.createRange(); range.setStart(tn, 0); range.setEnd(tn, Math.min(60, tn.length));
    const s = getSelection(); s.removeAllRanges(); s.addRange(range);
    const b = range.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom) };
  }, where);
  await page.waitForTimeout(1500);
  const p = await page.evaluate(() => { const p = document.querySelector('#pop'); const b = p.getBoundingClientRect(); return { hidden: p.classList.contains('hidden'), dock: p.dataset.dock, top: Math.round(b.top), bottom: Math.round(b.bottom) }; });
  const overlap = !p.hidden && !(p.bottom <= r.top || p.top >= r.bottom);
  console.log(`反白在${where === 'top' ? '上方' : '下方'} ${r.top}–${r.bottom}｜翻譯框貼${p.dock === 'top' ? '上緣' : '下緣'} ${p.top}–${p.bottom}｜有沒有蓋到：${overlap ? '有 ✗' : '沒有 ✓'}`);
  await page.screenshot({ path: `/tmp/popdock-${where}.png` });
}
await trySel('bottom');
await trySel('top');
await b.close(); server.close();
