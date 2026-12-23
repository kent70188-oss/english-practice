// 排版掃描：每個分頁 × 寬度 × 亮深色。找：可以左右滑、按鈕疊在一起／黏在一起、太小、字被切掉、深色對比太低
// 用法：EP_WEB=<手機版> node tests/_layout.mjs [寬度,寬度…] [截圖資料夾]
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB, W = (process.argv[2] || '320,390,768,1280').split(',').map(Number), shot = process.argv[3];
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const sv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); }); await new Promise((r) => sv.listen(0, r));
const TABS = ['home', 'library', 'wrong', 'space', 'words', 'dict', 'listen', 'lessons', 'read', 'video', 'settings'], b = await chromium.launch(), out = {};
const add = (k, v) => (out[k] ||= new Set()).add(v);
await Promise.all(W.flatMap((w) => ['light', 'dark'].map(async (th) => {
  const c = await b.newContext({ serviceWorkers: 'block', viewport: { width: w, height: 844 }, isMobile: w < 700, hasTouch: w < 1000, colorScheme: th }); await c.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
  const p = await c.newPage(); p.on('pageerror', (e) => add('程式錯誤', e.message)); await p.goto(`http://localhost:${sv.address().port}/`); await p.waitForFunction(() => document.querySelector('#home-body')?.innerText.length > 50, null, { timeout: 40000 });
  const DEEP = [['listen', '.pod-ep [data-ep]'], ['lessons', '[data-lscat]'], ['lessons', '[data-lscat]', '[data-ls]'], ['read', '[data-bk]'], ['read', '[data-bkch]'], ['space', '.ws-go'], ['home', '#hm-next .btn'], ['library', '.paper[data-id]']];
  for (const [t, ...sel] of [...TABS.map((x) => [x]), ...(DEEP)]) {
    const ok = await p.evaluate((t) => { const x = document.querySelector(`button[data-tab="${t}"]`); x?.click(); return !!x; }, t); if (!ok) { add('沒有這個分頁鈕', t); continue; }
    await p.waitForTimeout(1300); let nm = t; for (const s of sel) { const hit = await p.evaluate((s) => { const x = [...document.querySelectorAll('.page:not(.hidden) ' + s)].find((e) => e.checkVisibility()); x?.click(); return !!x; }, s); if (!hit) { add('內頁沒點到', t + ' ' + s); break; } nm += s; await p.waitForTimeout(1500); } if (shot && w === 390) await p.screenshot({ path: `${shot}/${nm.replace(/\W+/g, '_')}-${th}.png` });
    const r = await p.evaluate((phone) => {
      const res = [], vis = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.opacity !== '0' && e.checkVisibility(); };
      const nm = (e) => `${(e.textContent.trim() || e.getAttribute('aria-label') || e.title || '').replace(/\s+/g, ' ').slice(0, 18)}<${e.id ? '#' + e.id : '.' + String(e.className).split(' ').slice(0, 2).join('.')}>`;
      const scr = document.scrollingElement; if (scr.scrollWidth > innerWidth + 1) res.push(['整頁可左右滑', scr.scrollWidth + '']);
      const v = [...document.querySelectorAll('.page')].find((x) => vis(x)); if (v && v.scrollWidth > v.clientWidth + 1) res.push(['分頁可左右滑', `${v.id} ${v.scrollWidth}>${v.clientWidth}`]);
      const bs = [...document.querySelectorAll('button, a[href], select, input:not([type=hidden]), summary')].filter(vis), R = bs.map((e) => e.getBoundingClientRect());
      const root = v || document.body;
      bs.forEach((e, i) => { const a = R[i]; if (!root.contains(e)) return;
        if (phone && !e.closest('.search, label') && (a.height < 43.5 || a.width < 30) && !e.matches('p a, p button, input[type=checkbox], input[type=radio], input[type=range], .say, [class*=say]') ) res.push(['太小', `${nm(e)} ${Math.round(a.width)}×${Math.round(a.height)}`]);
        if (e.matches('button') && e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflow !== 'visible' && getComputedStyle(e).textOverflow !== 'ellipsis') res.push(['字被切掉', nm(e)]);
        for (let j = i + 1; j < Math.min(bs.length, i + 12); j++) { const f = bs[j], z = R[j]; if (!root.contains(f) || e.contains(f) || f.contains(e)) continue; const ox = Math.min(a.right, z.right) - Math.max(a.left, z.left), oy = Math.min(a.bottom, z.bottom) - Math.max(a.top, z.top); if (ox > 3 && oy > 3) res.push(['疊在一起', `${nm(e)} ✕ ${nm(f)}`]); } });
      const L = (s) => { const m = s.match(/[\d.]+/g)?.map(Number); return m; }, lum = (c) => { const [r, g, b] = c.map((x) => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
      const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) { if (!n.data.trim()) continue; const e = n.parentElement; if (!vis(e)) continue; const s = getComputedStyle(e); if (!/^rgb/.test(s.color)) continue; const fg = L(s.color); if (fg[3] === 0) continue; let bg = null, x = e, img = false; for (; x; x = x.parentElement) { const q = getComputedStyle(x); if (q.backgroundImage !== 'none') { img = true; break; } if (!/^rgb/.test(q.backgroundColor)) { img = true; break; } const k = L(q.backgroundColor); if (k.length === 3 || k[3] === 1) { bg = k.slice(0, 3); break; } if (k[3] > 0) { img = true; break; } } if (img || !bg) continue; const a = lum(fg.slice(0, 3)), z = lum(bg), cr = (Math.max(a, z) + .05) / (Math.min(a, z) + .05); if (cr < 3) res.push(['字太淡', `${n.data.trim().slice(0, 14)}<.${e.className}> ${cr.toFixed(1)}`]); }
      return res; }, w < 700);
    for (const [k, x] of r) add(k, `${nm}｜${x}`.slice(0, 120) + (k === '太小' ? '' : `（${w}${th === 'dark' ? '深' : ''}）`));
  } await c.close(); })));
for (const [k, v] of Object.entries(out)) { console.log(`— ${k} ${v.size}`); for (const x of [...v].slice(0, 40)) console.log('  ', x); } console.log(Object.keys(out).length ? '' : 'OK'); await b.close(); sv.close();
