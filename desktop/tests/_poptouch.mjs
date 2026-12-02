import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8902, r));
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
await ctx.route(/translate\.googleapis|mymemory|dictionaryapi/, (r) => r.fulfill({ status: 200, contentType: 'application/json', body: '[[["（翻譯）","x"]]]' }));
const page = await ctx.newPage();
page.on('pageerror', (e) => console.log('ERR', e.message));
await page.goto('http://localhost:8902/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="listen"]').click()); await page.waitForTimeout(1000);
await page.evaluate(() => document.querySelector('[data-mlg="bbc"]')?.click());
await page.waitForFunction(() => [...document.querySelectorAll('.pod-info p')].filter((p) => p.firstChild?.nodeType === 3 && p.textContent.length > 80).length > 2, null, { timeout: 20000 });
const shown = () => page.evaluate(() => !document.querySelector('#pop').classList.contains('hidden'));
const sel = (n) => page.evaluate((n) => { const el = [...document.querySelectorAll('.pod-info p')].filter((p) => p.firstChild?.nodeType === 3 && p.textContent.length > 80)[1]; el.scrollIntoView({ block: 'center' }); const r = document.createRange(); r.setStart(el.firstChild, 0); r.setEnd(el.firstChild, n); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }, n);
const touch = (t) => page.evaluate((t) => document.querySelector('.pod-info p').dispatchEvent(new TouchEvent(t, { bubbles: true, touches: [] })), t);
// 1. 手指還在螢幕上（拉把手）時不跳出來，放開才出現
await touch('touchstart'); await sel(20); await page.waitForTimeout(700);
console.log('1. 手指還按著（0.7 秒）：', (await shown()) ? '跳出來了 ✗' : '沒有跳出來 ✓');
await touch('touchend'); await page.waitForTimeout(700);
console.log('   放開後：', (await shown()) ? '出現 ✓' : '沒出現 ✗');
// 2. 再碰螢幕調整反白：框不會先關掉再跳出來（不閃）
let closedDuring = false;
await page.exposeFunction('__closed', () => (closedDuring = true));
await page.evaluate(() => new MutationObserver(() => document.querySelector('#pop').classList.contains('hidden') && window.__closed()).observe(document.querySelector('#pop'), { attributes: true }));
await touch('touchstart'); await page.mouse.down(); await sel(45); await page.waitForTimeout(400); await sel(60); await page.mouse.up(); await touch('touchend'); await page.waitForTimeout(1300);
console.log('2. 調整反白時框有沒有關掉又跳出來：', closedDuring ? '有（會閃）✗' : '沒有（不閃）✓', '｜還在：', await shown());
// 3. 點別的地方、反白消失 → 關掉
await page.evaluate(() => getSelection().removeAllRanges()); await page.waitForTimeout(600);
console.log('3. 反白消失後：', (await shown()) ? '還開著 ✗' : '關掉了 ✓');
// 4. 長按不會搶走反白（不會自己選字跳框）
await page.evaluate(() => { const el = document.querySelector('.pod-info p'); const r = el.getBoundingClientRect(); el.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: r.left + 20, clientY: r.top + 8, pointerType: 'touch' })); });
await page.waitForTimeout(800);
console.log('4. 長按 0.8 秒：', (await page.evaluate(() => getSelection().toString())) ? '程式自己選了字 ✗' : '交給 iPhone 自己反白 ✓');
// 5. iPhone 拉把手收不到「放開」：先選一個字，再往後拉成一段 → 要翻整段
await page.evaluate(() => getSelection().removeAllRanges()); await page.waitForTimeout(600);
await sel(5); await page.waitForTimeout(1000);
await touch('touchstart'); await sel(30); await page.waitForTimeout(1800);
const txt = await page.evaluate(() => document.querySelector('#pop .orig')?.textContent || document.querySelector('#pop')?.innerText.slice(0, 40));
console.log('5. 拉把手沒收到放開：', (await shown()) && (txt || '').includes(' ') && (await page.evaluate(() => document.querySelector('#pop .tr')?.textContent)) === '（翻譯）' ? '整段翻譯 ✓' : '沒翻整段 ✗ ' + txt);
await b.close(); server.close();
