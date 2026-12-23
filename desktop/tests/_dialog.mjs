// 情境對話練習：選回答、看解說、做完打勾、句子進複習
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8843, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.addInitScript(() => { window.__said = []; window.speechSynthesis.speak = (u) => window.__said.push(u.text); HTMLMediaElement.prototype.play = function () { window.__said.push(this.src.includes("/exsay/") ? "AI:" + this.src : this.src); return Promise.resolve(); }; });
await page.goto('http://localhost:8843/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-v7="per"]') || document.querySelector('.v7-more summary')?.click());
await page.evaluate(() => document.querySelector('.nav [data-tab=lessons]').click()); await page.waitForTimeout(1500);
const items = await page.evaluate(() => [...document.querySelectorAll('[data-dlg]')].map((b) => b.innerText.replace(/\s+/g, ' ')));
console.log('對話：', items);
await page.evaluate(() => document.querySelector('[data-dlg]').click()); await page.waitForTimeout(600);
const think = await page.evaluate(() => ({ prompt: !!document.querySelector('.dg-think [data-dreveal]'), opts: document.querySelectorAll('.dg-opt').length, box: document.querySelector('[data-dthink]')?.checked }));
console.log('先自己想模式：', JSON.stringify(think));
let n = 0;
for (let i = 0; i < 20; i++) {
  await page.evaluate(() => document.querySelector('[data-dreveal]')?.click()); await page.waitForTimeout(150);
  const has = await page.evaluate(() => { const b = [...document.querySelectorAll('.dg-opt')]; if (!b.length) return false; (b.find((x) => x.dataset.dopt !== '0') || b[0]).click(); return true; });
  if (!has) break; n++; await page.waitForTimeout(300);
}
await page.screenshot({ path: '/tmp/dialog.png', fullPage: false });
const r = await page.evaluate(() => ({ done: document.querySelector('.dg-done')?.innerText.replace(/\s+/g, ' '), fb: document.querySelectorAll('.dg-fb.bad').length, said: window.__said.length }));
console.log('回答了', n, '題', JSON.stringify(r));
await page.evaluate(() => document.querySelector('[data-dend]').click()); await page.waitForTimeout(500);
const after = await page.evaluate(() => ({ item: document.querySelector('[data-dlg]').innerText.replace(/\s+/g, ' '), daily: localStorage.getItem('ep-daily') }));
console.log(JSON.stringify(after));
// 關掉模式後直接出現選項
await page.evaluate(() => document.querySelector('[data-dlg]').click()); await page.waitForTimeout(400);
await page.evaluate(() => document.querySelector('[data-dthink]').click()); await page.waitForTimeout(300);
const off = await page.evaluate(() => ({ opts: document.querySelectorAll('.dg-opt').length, prompt: !!document.querySelector('[data-dreveal]'), ls: localStorage.getItem('ep-dlg-think') }));
console.log('關掉模式：', JSON.stringify(off));
console.log(think.prompt && think.opts === 0 && think.box && off.opts === 3 && !off.prompt && off.ls === '0' && items.length >= 5 && n === 6 && /對話完成/.test(r.done) && r.fb === 6 && /已完成/.test(after.item) && /lesson/.test(after.daily) ? 'OK' : '問題', errs);
await b.close(); server.close();
