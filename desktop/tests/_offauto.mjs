// 離線自動下載：打開 App 不用按就會依序下載資料包；設定頁的開關可以關掉
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.mp3': 'audio/mpeg' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8863, r));
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
await ctx.route((u) => u.protocol === 'https:' && !/googleapis|mymemory|dictionaryapi|github|youtube|ytimg/.test(u.host), (r) => r.fulfill({ status: 200, headers: { 'content-type': 'audio/mpeg', 'access-control-allow-origin': '*' }, body: fs.readFileSync('/tmp/test70.mp4') }));
const page = await ctx.newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
await page.addInitScript(() => ((window.EP_OFF_WAIT = 3000), (window.EP_OFF_SOFT = { files: 3000 }))); await page.goto('http://localhost:8863/'); await page.waitForTimeout(2000);
await page.evaluate(() => navigator.serviceWorker.ready); await page.reload();
// 不按任何按鈕，等自動下載
let st = [];
for (let i = 0; i < 60; i++) {
  await page.waitForTimeout(1000);
  st = await page.evaluate(async () => { const c = await caches.open('ep-offline'); const k = (await c.keys()).map((r) => r.url); return [k.filter((u) => /\/data\/(catalog|corpus|v7000_ex)\.json(\.gz)?$/.test(u)).length, k.filter((u) => /\/data\/dict\//.test(u)).length]; });
  if (st[0] >= 3 && st[1] > 100) break;
}
console.log('自動下載：基本資料', st[0], '字典檔', st[1]);
// 設定頁的開關：關掉就停
await page.evaluate(() => document.querySelector('.nav [data-tab=settings]').click()); await page.waitForTimeout(1500);
const box = await page.evaluate(() => ({ on: document.querySelector('#off-auto')?.checked, run: document.querySelector('.off-pack [data-off="stop"]') ? 1 : 0 }));
await page.evaluate(() => document.querySelector('#off-auto').click()); await page.waitForTimeout(3000);
const after = await page.evaluate(() => ({ ls: localStorage.getItem('ep-off-auto'), run: document.querySelector('.off-pack [data-off="stop"]') ? 1 : 0 }));
console.log('開關：', JSON.stringify(box), '→', JSON.stringify(after));
console.log(st[0] >= 3 && st[1] > 100 && box.on && after.ls === '0' && !after.run ? 'OK' : '問題', errs);
await b.close(); server.close();
