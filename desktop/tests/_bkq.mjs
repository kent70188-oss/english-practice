// 閱讀的放大鏡：點開、搜尋、按 ✕ 收回去；320／390 寬、亮深色不可以擠出畫面。用法：EP_WEB=… node tests/_bkq.mjs [截圖資料夾]
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB, T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' }, bad = [], ck = (n, ok, x = '') => { console.log(ok ? '✓' : '✗', n, x); ok || bad.push(n); };
const sv = http.createServer((q, r) => { const p = path.join(root, decodeURIComponent(q.url.split('?')[0]).slice(1) || 'index.html'); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); }); await new Promise((r) => sv.listen(0, r));
const b = await chromium.launch();
for (const [w, th] of [[320, 'light'], [390, 'dark']]) {
  const c = await b.newContext({ serviceWorkers: 'block', viewport: { width: w, height: 844 }, isMobile: true, hasTouch: true, colorScheme: th }); await c.route(/^https?:\/\/(?!localhost)/, (r) => r.abort()); const p = await c.newPage(); p.on('pageerror', (e) => bad.push(e.message));
  await p.goto(`http://localhost:${sv.address().port}/`); await p.waitForFunction(() => document.querySelector('#home-body')?.innerText.length > 50); await p.evaluate(() => document.querySelector('button[data-tab=read]').click()); await p.waitForSelector('.bk-card');
  const n = () => p.evaluate(() => document.querySelectorAll('.bk-kind').length), all = await n();
  await p.tap('[data-bkq]'); await p.fill('#bk-q', '傲慢與偏見'); await p.waitForTimeout(200); const hit = await n();
  const s = await p.evaluate(() => { const r = [...document.querySelectorAll('.bk-search > *')].map((x) => x.getBoundingClientRect()); return { small: r.some((x) => x.height < 44 || x.width < 44), out: r.at(-1).right > innerWidth, font: parseFloat(getComputedStyle(document.querySelector('#bk-q')).fontSize), input: Math.round(r[0].width) }; });
  ck(`${w} 排版`, !s.small && !s.out && s.font >= 16, JSON.stringify(s)); if (process.argv[2]) await p.screenshot({ path: `${process.argv[2]}/bkq-${w}.png` });
  await p.tap('[data-bkqx]'); await p.waitForTimeout(300); ck(`${w} 收回放大鏡、書單恢復`, hit < all && (await n()) === all && (await p.evaluate(() => !document.querySelector('#bk-q') && !!document.querySelector('[data-bkq]'))), `${all}→${hit}→${await n()}`);
  await p.tap('[data-bkq]'); await p.waitForTimeout(300); ck(`${w} 可以再打開，是空的`, (await p.inputValue('#bk-q')) === ''); await c.close();
}
console.log(bad.length ? '有問題 ' + bad.join('；') : 'OK'); await b.close(); sv.close();
