// 設定頁：內容自動更新狀態（正常／超過 4 小時沒跑提醒／抓不到就不顯示）
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8855, r));
const b = await chromium.launch();
const out = {};
for (const [name, hours] of [['ok', 1], ['late', 9], ['none', null]]) {
  const ctx = await b.newContext({ viewport: { width: 360, height: 800 }, isMobile: true, hasTouch: true, serviceWorkers: 'block' });
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', (e) => errs.push(e.message));
  await page.route('**/data/status.json*', (r) => hours == null ? r.fulfill({ status: 404, body: '' }) : r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ updated: new Date(Date.now() - hours * 3600000).toISOString(), run: '1' }) }));
  await page.goto('http://localhost:8855/'); await page.waitForTimeout(2000);
  await page.evaluate(() => document.querySelector('[data-tab=settings]').click()); await page.waitForTimeout(800);
  out[name] = await page.evaluate(() => { const el = document.querySelector('#upd-status'); return { cls: el.className, text: el.innerText.slice(0, 40), shown: !!el.offsetParent }; });
  out[name].errs = errs;
  if (name === 'late') await page.screenshot({ path: '/tmp/updstatus.png' });
  await ctx.close();
}
console.log(JSON.stringify(out, null, 1));
const ok = out.ok.shown && out.ok.text.includes('正常') && out.late.shown && out.late.cls.includes('late') && out.late.text.includes('9 小時') && !out.none.shown && Object.values(out).every((o) => !o.errs.length);
console.log(ok ? 'OK' : '問題');
await b.close(); server.close();
