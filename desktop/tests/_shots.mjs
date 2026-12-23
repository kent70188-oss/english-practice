import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8853, r));
const b = await chromium.launch();
const W = +(process.env.W || 390);
const ctx = await b.newContext({ viewport: { width: W, height: +(process.env.H || 844) }, isMobile: W < 700, colorScheme: 'dark' });
await ctx.addInitScript(() => { try { localStorage.setItem('ep-theme', 'dark'); } catch {} });
await ctx.route(/translate\.googleapis|mymemory/, (r) => r.fulfill({ status: 200, body: '' }));
const page = await ctx.newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
await page.goto('http://localhost:8853/'); await page.waitForTimeout(3500);
await page.evaluate(() => document.querySelector('.whatsnew button, #web-news button')?.click());
await page.evaluate(() => document.documentElement.dataset.theme = 'dark');
for (const [tab, extra] of [['home'], ['words'], ['listen', 'general'], ['space'], ['library'], ['lessons'], ['video'], ['read']]) {
  await page.evaluate((t) => document.querySelector(`[data-tab="${t}"]`)?.click(), tab); await page.waitForTimeout(400);
  if (extra) await page.evaluate((g) => document.querySelector(`[data-lsub="${g}"], [data-mlg="${g}"]`)?.click(), extra);
  await page.waitForTimeout(2500);
  await page.screenshot({ path: `/tmp/s-${tab}-${W}.png` });
}
await page.evaluate(() => document.querySelector('[data-tab="home"]').click()); await page.waitForTimeout(1500);
await page.evaluate(() => document.querySelector('.hm-news [data-wsnews]')?.click()); await page.waitForTimeout(800);
await page.screenshot({ path: `/tmp/s-news-${W}.png` });
console.log(errs);
await b.close(); server.close();
