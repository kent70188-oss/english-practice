import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8861, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
await page.goto('http://localhost:8861/'); await page.waitForTimeout(3000);
console.log('errs', errs, await page.evaluate(() => document.querySelector('#v7-home')?.innerText.slice(0, 60)));
console.log('場景卡：', await page.evaluate(() => document.querySelectorAll('[data-v7scene]').length));
await page.evaluate(() => document.querySelector('.v7-scenes')?.scrollIntoView()); await page.screenshot({ path: '/tmp/sc_home.png' });
await page.evaluate(() => document.querySelector('[data-v7scene="kitchen"]').click()); await page.waitForTimeout(600);
await page.screenshot({ path: '/tmp/sc_list.png' });
const lexN = await page.evaluate(() => [document.querySelectorAll('.v7-srow').length, document.querySelectorAll('.v7-srow .v7-hex [data-v7say]').length, document.querySelectorAll('.v7-srow .v7-hex p b').length]);
console.log('場景生活例句（字數、有例句、有標出單字）：', JSON.stringify(lexN));
if (!(lexN[0] && lexN[0] === lexN[1] && lexN[2] >= lexN[0] - 3)) errs.push('場景生活例句沒顯示');
let lifeSeen = 0;
await page.evaluate(() => document.querySelector('[data-v7="scenelearn"]').click()); await page.waitForTimeout(500);
await page.screenshot({ path: '/tmp/sc_q.png' });
// 一直點第一個選項／按下一題，直到結束（拼字就送出空白）
for (let k = 0; k < 3000; k++) {
  const st = await page.evaluate(() => {
    const r = document.querySelector('#v7-run');
    if (r.querySelector('.v7-done')) return 'done';
    const nx = r.querySelector('[data-v7="next"]'); if (nx) { const lz = r.querySelector('[data-v7zh]'); const life = /生活例句/.test(r.innerText) ? 'L' : ''; if (lz) lz.click(); nx.click(); return 'n' + life + (lz && life ? 'Z' : ''); }
    const os = [...r.querySelectorAll('[data-v7opt]')]; const o = os[Math.floor(Math.random() * os.length)]; if (o) { o.click(); return 'o'; }
    const f = r.querySelector('form'); if (f) { f.requestSubmit(); return 's'; }
    return 'x';
  });
  if (st === 'nLZ') lifeSeen++;
  if (st === 'done') break; if (k > 2990) console.log('卡住', st); await page.waitForTimeout(5);
}
console.log('答題畫面有生活例句：', lifeSeen); if (lifeSeen < 30) errs.push('答題畫面沒有生活例句');
console.log('結束畫面：', await page.evaluate(() => document.querySelector('.v7-done')?.innerText.replace(/\n+/g, ' | ')));
const S = await page.evaluate(() => JSON.parse(localStorage.getItem('ep-v7000') || localStorage.getItem('ep-v7k') || '{}'));
console.log('排進複習的字：', Object.keys(S.words || {}).length, '今天新字名額用掉：', JSON.stringify(S.newToday || {}));
await page.screenshot({ path: '/tmp/sc_done.png' });
await page.evaluate(() => document.querySelector('[data-v7="close"]').click()); await page.waitForTimeout(500);
console.log('廚房：', await page.evaluate(() => document.querySelector('[data-v7scene="kitchen"]').innerText.replace(/\n/g, ' ')));
await page.waitForTimeout(1500); await page.reload(); await page.waitForTimeout(3000);
console.log('重新整理後廚房：', await page.evaluate(() => document.querySelector('[data-v7scene="kitchen"]').innerText.replace(/\n/g, ' ')), await page.evaluate(() => Object.keys(localStorage).filter((k) => /v7/.test(k))));
console.log('錯誤：', errs);
await b.close(); server.close();
