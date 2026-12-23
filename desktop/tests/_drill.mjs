// 聽力小練習：數字聽力、發音分辨
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8844, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.addInitScript(() => { window.__said = []; window.speechSynthesis.speak = (u) => window.__said.push(u.text); HTMLMediaElement.prototype.play = function () { window.__said.push(this.src.includes("/exsay/") ? "AI:" + this.src : this.src); return Promise.resolve(); }; });
await page.goto('http://localhost:8844/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-v7="per"]') || document.querySelector('.v7-more summary')?.click());
await page.evaluate(() => document.querySelector('.nav [data-tab=lessons]').click()); await page.waitForTimeout(1500);
const res = {};
for (const sel of ['[data-drill="num"]:not([data-drcat])', '[data-drill="num"][data-drcat="phone"]', '[data-drill="pair"]']) {
  await page.evaluate((s) => document.querySelector(s).click(), sel); await page.waitForTimeout(500);
  let n = 0;
  for (let i = 0; i < 12; i++) {
    const ok = await page.evaluate(() => { const o = document.querySelector('.dr-opt:not([disabled])'); if (!o) return false; o.click(); return true; });
    if (!ok) break; n++; await page.waitForTimeout(150);
    if (sel.includes('pair') && i === 0) await page.screenshot({ path: '/tmp/drill.png' });
    await page.evaluate(() => document.querySelector('[data-drnext]')?.click()); await page.waitForTimeout(150);
  }
  res[sel] = [n, await page.evaluate(() => document.querySelector('.ls-lesson h2')?.textContent)];
  await page.evaluate(() => document.querySelector('[data-drend]').click()); await page.waitForTimeout(300);
}
console.log(JSON.stringify(res), 'said', await page.evaluate(() => window.__said.length));
console.log(Object.values(res).every(([n, h]) => n === 10 && /完成/.test(h)) ? 'OK' : '問題', errs);
await b.close(); server.close();
