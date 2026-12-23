// 小心歧義：查單字小卡、單字頁要顯示粗話／歧視字的說明；教學課的「!:」要顯示紅色提醒
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8836, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
await page.addInitScript(() => { window.__lsPrep = async (id) => { const has = () => document.querySelector(`[data-ls="${id}"]`); if (has()) return; const n = document.querySelectorAll('[data-lscat]').length; for (let i = 0; i < n; i++) { const c = document.querySelectorAll('[data-lscat]')[i]; if (!c) break; if (c.getAttribute('aria-expanded') !== 'true') { c.click(); for (let k = 0; k < 20 && document.querySelectorAll('[data-lscat]')[i]?.getAttribute('aria-expanded') !== 'true'; k++) await new Promise((r) => setTimeout(r, 25)); } if (has()) return; } }; });  // 教學頁改成分類卡：要先打開課程所在的分類
await page.goto('http://localhost:8836/'); await page.waitForTimeout(2500);
const r = await page.evaluate(async () => {
  const m = await import('./pop.js');
  const out = {};
  for (const w of ['pussy', 'cats', 'screwed', 'thongs']) { await m.showWord(w, 100, 200).catch(() => {}); await new Promise((r) => setTimeout(r, 300)); out[w] = document.querySelector('#pop .slang-warn b')?.textContent || ''; }
  return out;
});
console.log(JSON.stringify(r));
await page.evaluate(() => { document.querySelector('#pop')?.classList.add('hidden'); document.querySelector('[data-tab="lessons"]').click(); }); await page.waitForTimeout(1200);
await page.evaluate(() => window.__lsPrep('proverbs-idioms')); await page.evaluate(() => document.querySelector('[data-ls=\"proverbs-idioms\"]').click());
await page.waitForTimeout(800);
const warn = await page.evaluate(() => [...document.querySelectorAll('.ls-warn')].map((x) => x.textContent.slice(0, 20)));
console.log('課內提醒：', warn.length, warn[0]);
const ok = r.pussy.includes('小心歧義') && !r.cats && r.screwed.includes('screw') && r.thongs.includes('thong') && warn.length >= 5 && !errs.length;
console.log(ok ? 'OK' : '問題', errs);
await page.screenshot({ path: '/tmp/slang.png' });
await b.close(); server.close();
