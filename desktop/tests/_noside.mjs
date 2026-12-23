// 每一頁都不能左右滑動：找出超出畫面寬度的東西（展開所有摺疊區）。用法：EP_WEB=<手機版> node tests/_noside.mjs
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB, T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const sv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), p = path.join(root, u.endsWith('/') ? u + 'index.html' : u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); }); await new Promise((r) => sv.listen(0, r));
const b = await chromium.launch(); let bad = 0;
await Promise.all([320, 375, 393, 430].map(async (w) => {
  const c = await b.newContext({ viewport: { width: w, height: 852 }, isMobile: true, hasTouch: true, serviceWorkers: 'block', colorScheme: 'dark' }); await c.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
  await c.addInitScript(() => { // 手機上才有的東西：很多名字很長的英文語音、已經匯入長檔名的書、備份過
    speechSynthesis.getVoices = () => ['Samantha (Enhanced)', 'Aaron 語音 com.apple.ttsbundle.siri_male_en-US_premium_very_long_name', 'Daniel'].map((name) => ({ name, lang: 'en-US', voiceURI: name, localService: true }));
    localStorage.setItem('ep-off-auto', '1'); });
  const p = await c.newPage(); await p.goto(`http://localhost:${sv.address().port}/`, { waitUntil: 'commit' }); await p.waitForTimeout(2500);
  for (const tab of ['home', 'library', 'space', 'listen', 'lessons', 'read', 'video', 'settings']) {
    await p.evaluate((t) => document.querySelector(`button[data-tab=${t}]`).click(), tab); await p.waitForTimeout(700);
    const r = await p.evaluate(async (t) => {
      const v = document.querySelector(`#view-${t}`); if (t === 'settings') { v.querySelectorAll('details').forEach((d) => (d.open = true)); const L = 'a_very_long_file_name_without_spaces_0327725_final_version_from_download.pdf'; document.querySelector('#set-imp-msg').innerHTML = `<div class="set-imp-row"><span>已匯入「${L}」，正在背景翻成中文。</span><button class="btn subtle">去讀這本書</button></div>`; document.querySelector('#upd-check-msg').textContent = L; for (const m of v.querySelectorAll('[id$=msg]:not(#set-imp-msg)')) m.textContent = L; } await new Promise((x) => setTimeout(x, 400));
      const out = [];
      for (const e of v.querySelectorAll('*')) { const q = e.getBoundingClientRect(); if (!q.width || q.right <= innerWidth + 1) continue; let a = e.parentElement, clip = false; while (a && a !== v) { if (/auto|scroll|hidden|clip/.test(getComputedStyle(a).overflowX)) { clip = true; break; } a = a.parentElement; } if (!clip) out.push(`${e.tagName}.${e.className || e.id} ${Math.round(q.right)}`); }
      const sc = [v, v.parentElement, document.scrollingElement].filter((x) => { x.scrollLeft = 50; const m = x.scrollLeft; x.scrollLeft = 0; return m > 0; }).map((x) => `${x.id || x.className || x.tagName} 可左右滑 ${x.scrollWidth}/${x.clientWidth}`);
      const pan = [v, v.parentElement].filter((x) => x.scrollWidth > x.clientWidth + 1).map((x) => x.id || x.className);
      return { sc, pan, out: out.slice(0, 5) };
    }, tab);
    if (r.sc.length || r.out.length || r.pan.length) { bad++; console.log('✗', w, tab, JSON.stringify(r)); }
  }
  if (w === 393) { // 改好書名這類提示會自己消失；進行中的會留著
    const st = await p.evaluate(async () => { const { setStatus } = await import('./ui.js'), e = document.querySelector('#status'), z = (t) => new Promise((x) => setTimeout(x, t)), o = []; setStatus('分析試題中'); await z(3300); o.push(e.textContent, e.classList.contains('done')); setStatus('書名改好了'); o.push(e.textContent, e.classList.contains('done')); await z(3300); o.push(e.textContent); return o; });
    const ok = JSON.stringify(st) === JSON.stringify(['分析試題中', false, '書名改好了', true, '']); if (!ok) bad++; console.log(ok ? '✓' : '✗', '提示自己消失', JSON.stringify(st));
    if (process.env.SHOT) { await p.evaluate(() => document.querySelector('#set-imp-msg').scrollIntoView({ block: 'center' })); await p.screenshot({ path: process.env.SHOT }); }
  }
  await c.close();
}));
console.log(bad ? `NG ${bad}` : 'OK'); await b.close(); sv.close(); process.exit(bad ? 1 : 0);
