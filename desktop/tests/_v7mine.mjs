// 單字本的字（含不在 7000 字表的字和片語）也排進每天的單字測驗
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8840, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.addInitScript(() => { window.__said = []; window.speechSynthesis.speak = (u) => window.__said.push(u.text); HTMLMediaElement.prototype.play = function () { window.__said.push(this.src.includes("/exsay/") ? "AI:" + this.src : this.src); return Promise.resolve(); }; });
await page.goto('http://localhost:8840/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-v7="per"]') || document.querySelector('.v7-more summary').click());
await page.evaluate(async () => { for (const w of ['environment', 'look forward to', 'arvo', 'serendipity']) await window.api.addCustomWord(w).catch(() => {}); });
await page.reload(); await page.waitForTimeout(3000);
const note = await page.evaluate(() => document.querySelector('.v7-mine')?.textContent);
console.log('首頁：', note);
await page.tap('[data-v7="start"]'); await page.waitForTimeout(1500);
const seen = new Set(); let tags = [];
for (let i = 0; i < 40; i++) {
  const t = await page.evaluate(() => { const r = document.querySelector('#v7-run'); if (!r || r.classList.contains('hidden')) return null; return { tags: [...r.querySelectorAll('.v7-tag')].map((x) => x.textContent), q: r.querySelector('.v7-q')?.innerText.slice(0, 30), n: r.querySelector('.v7-top .muted')?.textContent }; });
  if (!t) break;
  if (t.tags.includes('單字本')) seen.add(t.q);
  await page.evaluate(() => document.querySelector('[data-v7opt]')?.click() || (document.querySelector('#v7-spell') && (document.querySelector('#v7-spell').value = 'x', document.querySelector('#v7-run form')?.requestSubmit())));
  await page.waitForTimeout(200);
  await page.evaluate(() => document.querySelector('#v7-run [data-v7=next]')?.click()); await page.waitForTimeout(200);
}
console.log('出現單字本的題目：', seen.size, [...seen]);
console.log(note && seen.size >= 3 ? 'OK' : '問題', errs);
await b.close(); server.close();
