// 掃描：每個分頁、每個可見按鈕點一次，收集錯誤、404、console.error、超出畫面
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.pdf': 'application/pdf', '.png': 'image/png', '.wasm': 'application/wasm', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.ogg': 'audio/ogg' };
const miss = new Set();
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) { miss.add(u); return res.writeHead(404).end(); } res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
const PORT = 8810 + (process.argv[2] === 'desk' ? 1 : 0);
await new Promise((r) => server.listen(PORT, r));
const desk = process.argv[2] === 'desk';
const b = await chromium.launch();
const ctx = await b.newContext(desk ? { viewport: { width: 1280, height: 800 } } : { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
await ctx.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
const page = await ctx.newPage();
const errs = []; const cerr = [];
let where = 'load';
page.on('pageerror', (e) => errs.push(`[${where}] ${e.message}`));
page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource|net::ERR/.test(m.text())) cerr.push(`[${where}] ${m.text().slice(0, 160)}`); });
page.on('dialog', (d) => d.dismiss()); page.on('crash', () => console.error('CRASH at', where)); page.on('close', () => console.error('CLOSE at', where)); page.on('popup', (p) => console.error('POPUP at', where, p.url()));
await page.addInitScript(() => { window.speechSynthesis.speak = () => {}; HTMLMediaElement.prototype.play = function () { return Promise.resolve(); }; });
await page.goto(`http://localhost:${PORT}/`); await page.waitForTimeout(3500);
const SKIP = /刪除|清除|清空|重設|重置|匯入|還原|移除|登出|下載|匯出|備份|選擇檔案|開啟資料夾|全部重來|reset/i;
const overflow = () => page.evaluate(() => {
  const vw = innerWidth; const out = [];
  for (const e of document.querySelectorAll('body *')) {
    const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    if (!r.width || s.visibility === 'hidden' || s.display === 'none' || e.closest('.hidden')) continue;
    if (r.right > vw + 2 && !e.closest('.pdf-scroll, .nav-items, .m-lgroups, .paper-wrap, [style*="overflow"], .nav, .tabs, .chips')) out.push(e.tagName + '.' + (e.className?.baseVal ?? e.className) + ' "' + (e.textContent || '').trim().slice(0, 14) + '" ' + Math.round(r.right));
  }
  return out.slice(0, 4);
});
const report = {};
const goTab = async (t) => { await page.evaluate(() => { if (!document.querySelector('#view-exam').classList.contains('hidden')) document.querySelector('#btn-back')?.click(); }); await page.waitForTimeout(200); await page.evaluate((t) => document.querySelector(`[data-tab="${t}"]`)?.click(), t); await page.waitForTimeout(900); };
const tabs = ['home', 'library', 'listen', 'wrong', 'words', 'dict', 'history', 'settings'];
for (const t of tabs) {
  where = t; await goTab(t);
  const ov = await overflow(); if (ov.length) report['overflow:' + t] = ov;
  // 空白 / 未定義 文字
  const txt = await page.evaluate(() => [...document.querySelectorAll('.page:not(.hidden)')].map((v) => v.innerText).join('\n'));
  const odd = txt.match(/.{0,12}(undefined|NaN|null|\[object Object\]).{0,12}/g); if (odd) report['text:' + t] = odd.slice(0, 4);
  const n = await page.evaluate(() => {
    const v = document.querySelector('.page:not(.hidden)') || document.body;
    const els = [...v.querySelectorAll('button, [data-v7], summary, .paper, a[data-a]')].filter((e) => e.offsetParent);
    window.__btns = els; return els.length;
  });
  let clicked = 0;
  for (let i = 0; i < Math.min(n, 40); i++) {
    await goTab(t);
    const info = await page.evaluate(([i, skip]) => {
      const v = document.querySelector('.page:not(.hidden)') || document.body;
      const els = [...v.querySelectorAll('button, [data-v7], summary, .paper, a[data-a]')].filter((e) => e.offsetParent);
      const e = els[i]; if (!e) return null;
      const label = (e.textContent || e.title || e.className).trim().slice(0, 18);
      if (new RegExp(skip).test(label) || e.type === 'file') return { label, skip: true };
      e.click(); return { label };
    }, [i, SKIP.source]);
    if (!info || info.skip) continue;
    where = `${t} › ${info.label}`; clicked++; console.error('click', where);
    await page.waitForTimeout(500);
    const ov2 = await overflow(); if (ov2.length) report['overflow:' + where] = ov2;
    // 關掉可能開著的考卷 / 彈窗
    await page.evaluate(() => { document.querySelector('[data-v7="close"]')?.click(); document.querySelector('.modal .close, .pop-close')?.click(); });
    if (await page.evaluate(() => !document.querySelector('#view-exam').classList.contains('hidden'))) {
      await page.evaluate(() => document.querySelector('#view-exam [data-act="back"], #view-exam .back, #exam-back')?.click()); await page.waitForTimeout(300);
    }
    await page.keyboard.press('Escape');
  }
  report['clicked:' + t] = clicked;
}
console.log(JSON.stringify({ mode: desk ? 'desk' : 'mobile', errs: [...new Set(errs)].slice(0, 30), cerr: [...new Set(cerr)].slice(0, 20), missing: [...miss].slice(0, 30), report }, null, 1));
await b.close(); server.close();
