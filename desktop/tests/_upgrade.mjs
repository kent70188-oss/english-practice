// 從舊版更新到新版：不管更新在哪個時間點換過去，都要打得開。用法：node tests/_upgrade.mjs <舊版資料夾> <新版資料夾>
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path';
const [,, A, B] = process.argv; const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const b = await chromium.launch(); let bad = 0;
async function run(name, { delay = 0, book = false, touch = false, harm = '' }) {
  let root = A;
  const sv = http.createServer(async (q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), p = path.join(root, u.endsWith('/') ? u + 'index.html' : u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream', 'cache-control': 'max-age=600' }); fs.createReadStream(p).pipe(r); }); await new Promise((r) => sv.listen(0, r));
  const c = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, colorScheme: 'dark' }), url = `http://localhost:${sv.address().port}/`;
  let p = await c.newPage(); await p.goto(url); await p.waitForFunction(() => navigator.serviceWorker.controller, null, { timeout: 20000 }); await p.waitForTimeout(500);
  if (book) await p.evaluate(() => new Promise((ok) => { const r = indexedDB.open('ep-mybooks', 1); r.onsuccess = () => { const t = r.result.transaction(['books', 'ch'], 'readwrite'), ch = []; for (let i = 0; i < 128; i++) { const title = i === 0 ? '0327725' : String([99, 28, 100, 108, 1, 8, 7, 8, 9, 5][i % 10]), lines = Array.from({ length: i % 5 ? 3 : 90 }, (_, k) => ({ en: `The old man ${i} walked to the ${k} river and he was not seen again.`, zh: k % 2 ? '老人走到河邊，再也沒有人看見他。' : '', para: k % 4 === 3 })); t.objectStore('ch').put({ title, zh_title: '', lines }, `my-x/${i + 1}`); ch.push({ n: i + 1, title, zh_title: '', words: lines.length * 15, lines: lines.length, done: 0.5 }); } t.objectStore('books').put({ id: 'my-x', my: true, qc: 2, titled: true, added: 1, title: '0327725', zh: '0327725', author: '', desc: '', kind: '我上傳的書', chapters: ch }); t.oncomplete = () => { r.result.close(); localStorage.setItem('ep-books', JSON.stringify({ 'my-x': { ch: 128, line: 1, t: Date.now(), text: 'x' } })); ok(); }; }; }));
  if (harm === 'mix') await p.evaluate(async () => { for (const k of await caches.keys()) if (k.startsWith('ep-app-')) await (await caches.open(k)).put('ui.js', new Response('export const x = 1;', { headers: { 'content-type': 'text/javascript' } })); });
  if (harm === 'gone') await p.evaluate(async () => { for (const k of await caches.keys()) if (k.startsWith('ep-app-')) await caches.delete(k); });
  await p.close(); root = B;
  const errs = [], out = [];
  for (let i = 0; i < 3; i++) {
    p = await c.newPage(); p.on('pageerror', (e) => errs.push(e.message.slice(0, 160)));
    if (delay && !i) { const s = await c.newCDPSession(p); await s.send('Emulation.setCPUThrottlingRate', { rate: delay }); }
    await p.goto(url, { waitUntil: 'commit' }); if (touch) p.touchscreen.tap(200, 300).catch(() => {});
    // 第一次會自動換成新版（重新載入）：等到有內容、再過 6 秒還在才算；最多 20 秒
    const full = () => p.waitForFunction(() => document.querySelector('#home-body')?.innerText.length > 100, null, { timeout: 20000 }).catch(() => {});
    await full(); await p.waitForTimeout(i ? 2000 : 6000); await full();
    const r = await Promise.race([p.evaluate(() => { const m = [...document.querySelectorAll('[id^=view-]')].find((x) => x.offsetHeight > 50); return [m?.id || 'none', m?.innerText.length || 0]; }), new Promise((x) => setTimeout(x, 5000, ['卡死', 0]))]);
    if (process.env.SHOT) await p.screenshot({ path: `${process.env.SHOT}/up-${path.basename(A)}-${name.length}-${i}.png` }).catch(() => {});
    out.push(r); await p.close();
  }
  const ok = out.every((r) => r[1] > 100) && (harm === 'mix' || !errs.length); if (!ok) bad++;
  console.log(ok ? '✓' : '✗', name, JSON.stringify(out), errs.join(' | ')); await c.close(); sv.close();
}
await run('一般更新', {}); await run('有 128 章的書', { book: true }); await run('手機慢、馬上點', { book: true, delay: 6, touch: true });
if (A === B) await run('新舊檔混在一起：自己修好', { harm: 'mix', book: true });
await run('程式暫存不見了', { harm: 'gone' });
await b.close(); console.log(bad ? 'NG' : 'OK'); process.exit(bad ? 1 : 0);
