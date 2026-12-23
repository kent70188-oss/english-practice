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
for (const [tab, extra] of [['home'],['library'],['wrong'],['words'],['space'],['listen','general'],['lessons'],['read'],['video'],['dict'],['settings'],['history']]) {
  await page.evaluate((t) => document.querySelector(`[data-tab="${t}"]`)?.click(), tab); await page.waitForTimeout(400);
  if (extra) await page.evaluate((g) => document.querySelector(`[data-lsub="${g}"], [data-mlg="${g}"]`)?.click(), extra);
  await page.waitForTimeout(2000);
  const sm = await page.evaluate(() => [...document.querySelectorAll('.main button, .main .btn')].filter((b) => { const r = b.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.height < 40 && b.offsetParent; }).map((b) => `${Math.round(b.getBoundingClientRect().height)}px .${b.className.replace(/ /g,'.')} 「${b.textContent.trim().replace(/\s+/g,' ').slice(0, 18)}」`));
  console.log('##', tab, '\n   ' + [...new Set(sm)].slice(0, 30).join('\n   '));
}
console.log(errs); await b.close(); server.close();
