// 沒網路時反白整句：找 App 裡翻好的同一句（或包含它的整句），找不到就列每個字的意思
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8847, r));
const b = await chromium.launch();
const ctx = await b.newContext();
// 這台測試機本來就連不上外面的翻譯服務，等於沒網路
const page = await ctx.newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
await page.goto('http://localhost:8847/'); await page.waitForTimeout(2500);
const show = async (t) => {
  await page.evaluate((t) => { let d = document.getElementById('tsel'); if (!d) { d = document.createElement('p'); d.id = 'tsel'; ([...document.querySelectorAll('.page')].find((e) => e.offsetParent) || document.body).prepend(d); } d.textContent = t; getSelection().removeAllRanges(); document.getElementById('pop')?.classList.add('hidden'); }, t);
  const bx = await page.$('#tsel').then((e) => e.boundingBox());
  await page.mouse.move(bx.x + 1, bx.y + bx.height / 2); await page.mouse.down(); await page.mouse.move(bx.x + bx.width - 1, bx.y + bx.height / 2, { steps: 8 }); await page.mouse.up();
  await page.waitForTimeout(2500);
  return page.evaluate(() => document.getElementById('pop').innerText.replace(/\s+/g, ' ').slice(0, 300));
};
console.log('場景例句：', await show('Brush your teeth twice a day.'));
console.log('一句的一部分：', await show('your teeth twice'));
console.log('不認得的句子：', await show('The absence of smiles stemmed partly from fear.'));
console.log('錯誤：', errs);
await b.close(); server.close();
