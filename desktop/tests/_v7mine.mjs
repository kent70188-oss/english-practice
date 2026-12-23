// 單字本的字（含不在 7000 字表的字和片語）也排進每天的單字測驗
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8840, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.addInitScript(() => { window.__said = []; window.speechSynthesis.speak = (u) => window.__said.push(u.text); HTMLMediaElement.prototype.play = function () { window.__said.push(this.src.includes("/exsay/") ? "AI:" + this.src : this.src); return Promise.resolve(); }; });
await page.goto('http://localhost:8840/'); await page.waitForTimeout(2500);
await page.evaluate(async () => { for (const w of ['environment', 'look forward to', 'arvo', 'serendipity']) await window.api.addCustomWord(w).catch(() => {}); });
await page.reload(); await page.waitForTimeout(3000);
// 單字本的字也在詞彙空間：優先排進今天的新字
await page.evaluate(() => document.querySelector('[data-tab="words"]').click()); await page.waitForTimeout(800);
const note = await page.evaluate(() => document.querySelector('[data-act="flash"]')?.textContent);
console.log('單字頁按鈕：', note, await page.evaluate(() => document.querySelector('#words-body')?.innerText.slice(0, 300)));
await page.evaluate(() => document.querySelector('[data-act="flash"]').click()); await page.waitForTimeout(1500);
console.log('run:', await page.evaluate(() => document.querySelector('#ws-run')?.className + ' ' + document.querySelector('#ws-run')?.innerText.slice(0, 200)));
const seen = new Set();
for (let i = 0; i < 30; i++) {
  const t = await page.evaluate(() => { const r = document.querySelector('#ws-run'); if (!r || r.classList.contains('hidden') || r.querySelector('.ws-finish')) return null; return { w: r.querySelector('.ws-word, .ws-big')?.textContent, learn: !!r.querySelector('[data-wsr=learned]') }; });
  if (!t) break;
  if (t.learn) { seen.add(t.w); await page.evaluate(() => document.querySelector('[data-wsr=learned]').click()); }
  else { await page.evaluate(() => { const o = document.querySelector('.ws-opt:not(:disabled)'); if (o) o.click(); else if (document.querySelector('[data-uncover]')) document.querySelector('[data-uncover]').click(); else document.querySelector('[data-wsr=reveal]')?.click(); }); await page.waitForTimeout(60); await page.evaluate(() => document.querySelector('[data-wsrate=good]')?.click()); }
  await page.waitForTimeout(80);
}
console.log('單字本的字：', seen.size, [...seen]);
console.log(note && seen.size >= 3 ? 'OK' : '問題', errs);
await b.close(); server.close();
