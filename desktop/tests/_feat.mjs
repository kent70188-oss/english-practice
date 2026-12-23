import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8816, r));
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, acceptDownloads: true });
const page = await ctx.newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.addInitScript(() => { window.speechSynthesis.speak = () => {}; });
// 讓每個字都到期、而且熟練度不同 → 會出各種題型
const day = (n) => { const x = new Date(); x.setDate(x.getDate() + n); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`; };
const ws = ['abandon', 'environment', 'museum', 'fruit', 'apple', 'reluctant', 'ability', 'able', 'about', 'above', 'abroad', 'across'];
const words = Object.fromEntries(ws.map((w, i) => [w, [i % 4, day(-1), 2, 0]]));
await page.addInitScript((o) => { if (!localStorage.getItem('ep-v7000')) localStorage.setItem('ep-v7000', JSON.stringify(o)); }, { words, levels: [1], perDay: 0, log: {}, hist: {} });
await page.goto('http://localhost:8816/'); await page.waitForTimeout(3000);
await page.tap('[data-v7="start"]'); await page.waitForTimeout(800);
const modes = {};
for (let i = 0; i < 40; i++) {
  if (await page.$('.v7-done')) break;
  const m = await page.evaluate(() => document.querySelectorAll('.v7-tags .v7-tag')[2]?.textContent);
  if (m && !modes[m]) { modes[m] = 1; await page.screenshot({ path: `/tmp/f-${Object.keys(modes).length}.png` }); }
  if (await page.$('#v7-spell')) { await page.fill('#v7-spell', 'abandon'); await page.evaluate(() => document.querySelector('.v7-spellbox .btn').click()); }
  else await page.evaluate(() => document.querySelector('[data-v7opt]').click());
  await page.waitForTimeout(150);
  if (m === '例句填空' && !modes.cs) { modes.cs = 1; await page.screenshot({ path: '/tmp/f-cloze-fb.png' }); }
  await page.evaluate(() => document.querySelector('.v7-top [data-v7=next]')?.click()); await page.waitForTimeout(120);
}
await page.evaluate(() => document.querySelector('[data-v7="close"]')?.click()); await page.waitForTimeout(400);
// 簡體轉繁體（離線測不到網路翻譯，直接測轉換）
const tw = await page.evaluate(async () => (await window.api.paperZh('cap-114', [])) && 'ok');
await page.evaluate(() => document.querySelector('[data-tab="settings"]').click()); await page.waitForTimeout(800);
await page.evaluate(() => document.querySelector('#bk-row').scrollIntoView()); await page.screenshot({ path: '/tmp/f-bk.png' });
const dl = page.waitForEvent('download', { timeout: 8000 }).catch(() => null);
await page.evaluate(() => document.querySelector('#bk-out').click());
const d = await dl; let size = 0; if (d) { const p = await d.path(); size = fs.statSync(p).size; fs.copyFileSync(p, '/tmp/backup.json'); }
console.log(JSON.stringify({ modes: Object.keys(modes), tw, backup: size, errs }));
await b.close(); server.close();
