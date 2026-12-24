// 掃描：每個分頁的每「種」按鈕點一次，點開之後再點一層；收集錯誤、404、超出畫面、undefined／NaN、同一頁重複的選項、太小的按鈕
// 用法：EP_WEB=<建好的手機版> node tests/_crawl.mjs [desk] [分頁,分頁…]（分頁同時跑，約 1 分鐘）
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const desk = process.argv.includes('desk');
const only = process.argv.slice(2).find((a) => a !== 'desk');
const TABS = only ? only.split(',') : ['home', 'library', 'wrong', 'history', 'space', 'words', 'dict', 'listen', 'lessons', 'read', 'video', 'settings'];
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.pdf': 'application/pdf', '.png': 'image/png', '.wasm': 'application/wasm', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.ogg': 'audio/ogg' };
const miss = new Set();
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = u.startsWith('/english-practice-media/') ? path.join(process.env.EP_MEDIA || '/home/claude/epm', u.slice('/english-practice-media'.length)) : path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) { miss.add(u); return res.writeHead(404).end(); } res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(0, r));
const b = await chromium.launch();
const SKIP = /刪除|清除|清空|重設|重置|匯入|還原|移除|登出|下載|匯出|備份|選擇檔案|開啟資料夾|全部重來|reset/i;
const errs = new Set(), report = {};
const note = (k, v) => { if (v.length) report[k] = v; };

async function runTab(t) {
  const ctx = await b.newContext({ serviceWorkers: 'block', ...(desk ? { viewport: { width: 1280, height: 800 } } : { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }) });
  await ctx.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
  const page = await ctx.newPage();
  let where = t;
  page.on('pageerror', (e) => /'localStorage' property/.test(e.message) || errs.add(`[${where}] ${e.message}`)); // 前者是 YouTube 播放框沒網路時自己的訊息
  page.on('console', (m) => { if (m.type() === 'error' && /localhost/.test(m.location().url) && !/沒有英文語音|Failed to load resource|net::ERR/.test(m.text())) errs.add(`[${where}] ${m.text().slice(0, 160)}`); });
  page.on('dialog', (d) => d.accept());
  await page.addInitScript(() => { localStorage.setItem('ep-off-auto', '0'); if (window.speechSynthesis) window.speechSynthesis.speak = () => {}; HTMLMediaElement.prototype.play = function () { return Promise.resolve(); }; });
  const open = async () => { // 每次都重新打開 App，從這一頁的起點開始
    await page.goto(`http://localhost:${server.address().port}/`);
    await page.waitForFunction((x) => document.querySelector('#home-body > *') && document.querySelector(`[data-tab="${x}"], [data-gotab="${x}"]`), t);
    await page.evaluate((x) => (document.querySelector(`.nav [data-tab="${x}"]`) || document.querySelector(`[data-gotab="${x}"]`)).click(), t);
    await page.waitForTimeout(700);
  };
  const look = async (name) => {
    const r = await page.evaluate((mobile) => {
      const vw = innerWidth, wide = [], small = new Set();
      const seen = (e) => { const c = getComputedStyle(e), r = e.getBoundingClientRect(); return r.width && r.height && c.visibility !== 'hidden' && !e.closest('.hidden'); };
      const inScroll = (e) => { for (let p = e.parentElement; p; p = p.parentElement) if (/auto|scroll|hidden/.test(getComputedStyle(p).overflowX) && p !== document.body && p.getBoundingClientRect().right <= vw + 2) return true; return false; };
      const page_ = document.querySelector('.page:not(.hidden)') || document.body;
      for (const e of page_.querySelectorAll('*')) {
        if (!seen(e)) continue;
        if (e.getBoundingClientRect().right > vw + 2 && !inScroll(e)) wide.push(`${e.tagName}.${e.className?.baseVal ?? e.className} "${(e.textContent || '').trim().slice(0, 14)}"`);
        if (mobile && e.matches('button:not(.blank-bub), select, summary') && e.getBoundingClientRect().height < 36 && !(parseFloat(getComputedStyle(e, '::after').height) >= 36)) small.add(`${e.className || e.tagName}「${(e.innerText || e.ariaLabel || '').trim().slice(0, 10)}」${Math.round(e.getBoundingClientRect().height)}`);
      }
      const odd = (page_.innerText.match(/.{0,12}(undefined|NaN|\[object Object\]).{0,12}/g) || []).slice(0, 4);
      const n = {}; for (const e of page_.querySelectorAll('button[data-gotab], button[data-go], button.accent')) if (seen(e)) { const k = e.innerText.trim(); if (k) n[k] = (n[k] || 0) + 1; }
      return { wide: wide.slice(0, 4), odd, small: [...small].slice(0, 6), dup: Object.keys(n).filter((k) => n[k] > 1) };
    }, !desk);
    note(`超出畫面：${name}`, r.wide); note(`奇怪文字：${name}`, r.odd); note(`按鈕太小：${name}`, r.small); note(`重複選項：${name}`, r.dup);
  };
  // 同一種按鈕（class＋data 屬性名）只點前兩個
  const list = () => page.evaluate((skip) => {
    const v = document.querySelector('.ws-drawer') || document.querySelector('.page:not(.hidden)') || document.body, n = {}, out = [];
    window.__els = [...v.querySelectorAll('button, summary, [role=button]')].filter((e) => e.offsetParent && !e.disabled);
    window.__els.forEach((e, i) => { const k = e.className + Object.keys(e.dataset).join(); n[k] = (n[k] || 0) + 1; const label = (e.innerText || e.title || e.className).trim().replace(/\s+/g, ' ').slice(0, 18); if (n[k] <= 2 && !new RegExp(skip).test(label)) out.push([i, label, k]); });
    return out;
  }, SKIP.source);
  const click = (i) => page.evaluate((k) => window.__els[k]?.click(), i);
  await open(); await page.waitForTimeout(2000); await look(t);
  const first = await list(); const known = new Set(first.map((x) => x[2])); let n = 0;
  for (const [i, label] of first.slice(0, 30)) {
    await open(); await list(); where = `${t} › ${label}`;
    await click(i); n++; await page.waitForTimeout(500); await look(where);
    for (const [, l2, k2] of (await list()).filter((x) => !known.has(x[2])).slice(0, 5)) { // 點開之後才出現的按鈕
      const again = (await list()).find((x) => x[2] === k2); if (!again) continue;
      known.add(k2); where = `${t} › ${label} › ${l2}`; await click(again[0]); n++; await page.waitForTimeout(350); await look(where);
    }
  }
  report[`點了：${t}`] = n;
  await ctx.close();
}
const queue = [...TABS];
await Promise.all([1, 2, 3, 4].map(async () => { while (queue.length) { const t = queue.shift(); await runTab(t).catch((e) => errs.add(`[${t}] 測試中斷：${e.message.split('\n')[0]}`)); } }));
console.log(JSON.stringify({ mode: desk ? '電腦' : '手機', errs: [...errs], missing: [...miss].slice(0, 30), report }, null, 1));
await b.close(); server.close();
process.exit(errs.size ? 1 : 0);
