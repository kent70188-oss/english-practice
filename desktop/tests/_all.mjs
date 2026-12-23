import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.pdf': 'application/pdf', '.png': 'image/png', '.wasm': 'application/wasm', '.mp3': 'audio/mpeg' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8804, r));
const b = await chromium.launch();
const W = +(process.argv[2] || 390), H = +(process.argv[3] || 844);
const page = await (await b.newContext({ viewport: { width: W, height: H }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.addInitScript(() => { window.speechSynthesis.speak = () => {}; });
await page.goto('http://localhost:8804/'); await page.waitForTimeout(3000);
const shot = (n) => page.screenshot({ path: `/tmp/a-${W}-${n}.png` });
const bad = {};
const audit = (n) => page.evaluate(() => {
  const vw = innerWidth; const out = [];
  for (const e of document.querySelectorAll('.main *, .v7-run *')) {
    const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    if (!r.width || s.visibility === 'hidden' || s.display === 'none') continue;
    if ((r.right > vw + 1 || r.left < -1) && !e.closest('.pdf-scroll, .nav-items, [style*="overflow"]')) out.push([e.tagName + '.' + (e.className?.baseVal ?? e.className), Math.round(r.left), Math.round(r.right), (e.textContent || '').trim().slice(0, 16)]);
  }
  return out.slice(0, 6);
}).then((x) => x.length && (bad[n] = x));
await shot('home'); await audit('home');
await page.evaluate(() => document.querySelector('.v7-more summary')?.click()); await page.waitForTimeout(300); await page.evaluate(() => document.querySelector('.v7-more').scrollIntoView()); await shot('home2'); await audit('home2');
await page.evaluate(() => document.querySelector('[data-v7="start"]').click()); await page.waitForTimeout(800); await shot('q1'); await audit('q1');
await page.evaluate(() => document.querySelector('[data-v7opt="0"]').click()); await page.waitForTimeout(300); await shot('q2'); await audit('q2');
await page.evaluate(() => document.querySelector('[data-v7="close"]').click()); await page.waitForTimeout(500);
for (const t of ['library', 'wrong', 'words', 'dict', 'history', 'settings']) {
  await page.evaluate((t) => document.querySelector(`[data-tab="${t}"]`).click(), t); await page.waitForTimeout(1200);
  await shot(t); await audit(t);
}
await page.evaluate(() => document.querySelector('#view-settings').scrollBy(0, 700)); await page.waitForTimeout(500); await shot('settings2'); await audit('settings2');
await page.evaluate(() => document.querySelector('#view-settings').scrollBy(0, 900)); await page.waitForTimeout(500); await shot('settings3');
console.log(JSON.stringify({ bad, errs: errs.slice(0, 5) }, null, 1));
await b.close(); server.close();
