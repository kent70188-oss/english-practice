// 背單字：背到一半按結束、關掉 App 再開，都要從同一題接著做；今日時事看得到整篇、最近 5 天。用法：EP_WEB=<手機版> node tests/_wsresume.mjs [截圖資料夾]
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB, dir = process.argv[2]; const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const sv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), p = path.join(root, u.endsWith('/') ? u + 'index.html' : u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); }); await new Promise((r) => sv.listen(0, r));
const b = await chromium.launch(), c = await b.newContext({ serviceWorkers: 'block', colorScheme: 'dark', viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }); await c.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
let p = await c.newPage(), bad = []; const errs = []; const ck = (n, ok, x = '') => { console.log(ok ? '✓' : '✗', n, x); ok || bad.push(n); };
const open = async () => { p.on('pageerror', (e) => errs.push(e.message)); await p.addInitScript(() => { speechSynthesis.speak = () => {}; localStorage.setItem('ep-off-auto', '0'); }); await p.goto(`http://localhost:${sv.address().port}/`); await p.waitForSelector('[data-hmws]'); await p.waitForTimeout(900); };
const click = async (s) => { await p.evaluate((s) => [...document.querySelectorAll(s)].find((e) => e.getClientRects().length)?.click(), s); await p.waitForTimeout(250); };
const at = () => p.evaluate(() => ({ n: document.querySelector('.ws-run-top .ws-muted')?.textContent, w: document.querySelector('.ws-run-card')?.innerText.slice(0, 40), rate: !!document.querySelector('.ws-rate') }));
const step = async () => { await click('[data-wsr=learned]'); if (await p.evaluate(() => !!document.querySelector('.ws-run-foot [data-wsr=reveal]'))) { await click('.ws-run-foot [data-wsr=reveal]'); await click('[data-wsrate=good]'); } };
await open(); await click('[data-hmws]'); await step(); await step(); await step();
const a = await at(); await click('[data-wsr=close]');
await click('.nav [data-tab=home]'); await p.waitForTimeout(700);
const lab = await p.evaluate(() => document.querySelector('#hm-next').innerText); ck('首頁顯示接著第幾題', /第 \d+／\d+ 題/.test(lab), lab.replace(/\n/g, ' ').slice(0, 60)); if (dir) await p.screenshot({ path: dir + '/r1.png' });
await click('[data-hmws]'); let z = await at(); ck('按結束再進來', z.n === a.n && z.w === a.w, `${a.n} → ${z.n}`);
await click('[data-wsrm=en]'); await click('.ws-run-foot [data-wsr=reveal]'); const r1 = await at();
await p.close(); p = await c.newPage(); await open(); await click('[data-hmws]'); z = await at(); ck('關掉 App 再開', z.n === r1.n && z.rate === r1.rate, `${r1.n} → ${z.n}`);
await click('[data-wsr=close]');
// 場景單字各記各的
await p.evaluate(async () => { const v = await import('./v7000.js'); const { SCN } = await v.v7Data(); window.__sc = [SCN.scenes[0], SCN.scenes[1]].map((s) => s.items.map((x) => x.w)); });
const scene = async (i) => { await p.evaluate((i) => document.dispatchEvent(new CustomEvent('ws-start', { detail: { words: window.__sc[i], practice: false } })), i); await p.waitForTimeout(400); };
await scene(0); await step(); await step(); const s0 = await at(); await click('[data-wsr=close]');
await scene(1); const s1 = await at(); ck('別的場景從頭開始', /^1／/.test(s1.n), s1.n); await click('[data-wsr=close]');
await scene(0); z = await at(); ck('場景單字接著做', z.n === s0.n && z.w === s0.w, `${s0.n} → ${z.n}`);
for (let i = 0; i < 900 && !(await p.evaluate(() => !!document.querySelector('.ws-finish'))); i++) await p.evaluate(() => { for (const s of ['[data-wsr=learned]', '[data-wsrate=good]', '.ws-run-foot [data-wsr=reveal]']) { const e = document.querySelector(s); if (e) { e.click(); return; } } });
ck('做完就清掉', await p.evaluate(() => !!document.querySelector('.ws-finish') && Object.keys(JSON.parse(localStorage.getItem('ep-wsrun'))).length === 1)); await click('[data-wsr=close]');
await p.evaluate(() => { const a = JSON.parse(localStorage.getItem('ep-wsrun')); a.day.day = '2020-01-01'; localStorage.setItem('ep-wsrun', JSON.stringify(a)); });
await p.evaluate(async () => (await import('./wordspace.js')).wsStart(5)); await p.waitForTimeout(300); z = await at(); ck('隔天重新出題', /^1／/.test(z.n || ''), z.n); await click('[data-wsr=close]');
// 今日時事
await click('.nav [data-tab=home]'); await p.waitForTimeout(700); await p.evaluate(() => document.querySelector('#hm-news').scrollIntoView()); if (dir) await p.screenshot({ path: dir + '/r2.png' });
await click('.hm-news .hm-go'); await p.waitForTimeout(400);
const nw = () => p.evaluate(() => { const d = document.querySelector('.ws-newsp'); return { en: [...d.querySelectorAll('.ws-np-en')].map((e) => e.innerText).join(' ').split(/\s+/).length, zh: d.querySelectorAll('.ws-np-zh').length, say: d.querySelectorAll('.ws-np .ws-say').length, wide: d.scrollWidth > d.clientWidth + 1, cut: [...d.querySelectorAll('.rd-tool')].some((e) => e.scrollWidth > e.clientWidth), odd: /undefined|NaN/.test(d.innerText) }; });
let n = await nw(); ck('整篇文章', n.en > 400 && n.zh > 8 && n.say > 8 && !n.wide && !n.cut && !n.odd, JSON.stringify(n)); if (dir) await p.screenshot({ path: dir + '/r3.png' });
const h1 = await p.evaluate(() => document.querySelector('.ws-news-h').textContent);
await click('.ws-newsbar [data-wsnewszh]'); n = await nw(); ck('只看英文', n.zh === 0 && n.en > 400); await click('.ws-newsbar [data-wsnewszh]');
await p.evaluate(() => { document.querySelector('.ws-newsp').scrollTop = 900; }); await p.waitForTimeout(200); if (dir) await p.screenshot({ path: dir + '/r4.png' }); ck('按鈕固定在上面', await p.evaluate(() => Math.abs(document.querySelector('.ws-newsbar').getBoundingClientRect().top) < 2));
await click('.ws-newsbar .flip'); const h2 = await p.evaluate(() => [document.querySelector('.ws-news-h').textContent, document.querySelector('.ws-newsp').scrollTop]); ck('下一篇', h2[0] !== h1 && h2[1] === 0);
await click('.ws-newsbar [data-wsnewsall]'); const rows = await p.evaluate(() => document.querySelectorAll('.ws-newsrow').length); ck('全部新聞', rows >= 5, rows); if (dir) await p.screenshot({ path: dir + '/r5.png' });
for (let i = 0; i < rows; i++) { await click('[data-wsnewsall]'); await click(`.ws-newsrow[data-wsnews="${i}"]`); const o = await nw(); if (o.odd || o.wide || o.en < 20) ck('第 ' + i + ' 則', false, JSON.stringify(o)); }
await click('.ws-newsbar [data-wsclose]'); ck('關閉', await p.evaluate(() => !document.querySelector('#ws-drawer.open')));
console.log(bad.length || errs.length ? '有問題 ' + [...bad, ...errs] : 'OK'); await b.close(); sv.close(); process.exit(bad.length || errs.length ? 1 : 0);
