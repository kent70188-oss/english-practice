// 手機下方選單：切換每一頁後，捲動的目標都不能超出頭尾（iPhone 會卡在外面）。用法：EP_WEB=<手機版> node tests/_navscroll.mjs
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB; const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const sv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), p = path.join(root, u.endsWith('/') ? u + 'index.html' : u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); }); await new Promise((r) => sv.listen(0, r));
const b = await chromium.launch(), c = await b.newContext({ serviceWorkers: 'block', viewport: { width: 393, height: 852 }, isMobile: true, hasTouch: true }); await c.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
const p = await c.newPage(); await p.goto(`http://localhost:${sv.address().port}/`); await p.waitForSelector('[data-hmws]'); await p.waitForTimeout(800);
await p.evaluate(() => { const n = document.querySelector('#nav'); window.__to = []; for (const k of ['scrollTo', 'scrollBy']) { const o = n[k].bind(n); n[k] = (a) => { window.__to.push((k === 'scrollBy' ? n.scrollLeft : 0) + a.left); o(a); }; } });
let bad = 0;
for (const t of ['space', 'home', 'video', 'home', 'read', 'library', 'home', 'lessons', 'video', 'space', 'home']) {
  await p.tap(`#nav [data-tab=${t}]`); await p.waitForTimeout(900);
  const r = await p.evaluate((t) => { const n = document.querySelector('#nav'), a = n.getBoundingClientRect(), c = n.querySelector(`[data-tab=${t}]`).getBoundingClientRect(); return { to: Math.round(window.__to.at(-1)), at: Math.round(n.scrollLeft), max: n.scrollWidth - n.clientWidth, seen: c.left >= a.left - 1 && c.right <= a.right + 1 }; }, t);
  const ok = r.to >= 0 && r.to <= r.max && r.seen; ok || bad++; console.log(ok ? '✓' : '✗', t, JSON.stringify(r));
}
console.log(bad ? '有問題' : 'OK'); await b.close(); sv.close(); process.exit(bad ? 1 : 0);
