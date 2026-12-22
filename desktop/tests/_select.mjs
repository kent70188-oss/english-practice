// 反白查字、例句聲音：每一頁（含蓋在上面的畫面）的英文都要選得起來、選了要跳出翻譯而且看得到；英文句子旁邊要有地方可以聽
// 用法：EP_WEB=<建好的手機版> node tests/_select.mjs [desk]
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB, desk = process.argv.includes('desk');
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.mp3': 'audio/mpeg' };
const sv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), p = path.join(root, u.endsWith('/') ? u + 'index.html' : u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); });
await new Promise((r) => sv.listen(0, r));
const b = await chromium.launch(), out = [], errs = [];
const go = (p, t) => p.evaluate((t) => document.querySelector(`.nav [data-tab=${t}]`).click(), t);
const tap = (p, s, n = 0) => p.evaluate(([s, n]) => { const e = [...document.querySelectorAll(s)].filter((x) => x.getClientRects().length)[n]; e?.click(); return !!e; }, [s, n]);
const wsMode = (m) => async (p) => { await go(p, 'space'); await p.waitForTimeout(900); await p.evaluate(async () => { const w = await import('./wordspace.js'); await w.wsStart(5); }); await p.waitForTimeout(400); await tap(p, `[data-wsrm="${m}"]`);
  for (let i = 0; i < 6 && !(await p.evaluate(() => document.querySelector('.ws-run-foot [data-wsr=reveal]'))); i++) { await tap(p, '[data-wsr=learned]'); await p.waitForTimeout(150); if (await tap(p, '[data-wsrate=good]')) await p.waitForTimeout(150); } };
const FLOWS = {
  首頁: async (p) => go(p, 'home'),
  今日時事: async (p) => { await go(p, 'home'); await p.waitForTimeout(1200); await tap(p, '.hm-news .hm-go'); },
  名言由來: async (p) => { await go(p, 'home'); await p.waitForTimeout(800); await tap(p, '.quote-card [data-qopen]', 1); },
  背單字_新字: async (p) => { await go(p, 'space'); await p.waitForTimeout(900); await p.evaluate(async () => (await import('./wordspace.js')).wsStart(5)); },
  背單字_詞條: async (p) => { await go(p, 'space'); await p.waitForTimeout(900); await tap(p, '[data-wstab=lib]'); await p.waitForTimeout(300); await tap(p, '.ws-row'); },
  ...Object.fromEntries(['flip', 'en', 'listen', 'context', 'cover'].flatMap((m) => [[`背單字_${m}_作答前`, wsMode(m)], [`背單字_${m}_作答後`, async (p) => { await wsMode(m)(p); await p.waitForTimeout(200); if (!(await tap(p, '[data-wsopt]'))) await tap(p, '.ws-run-foot [data-wsr=reveal]'); }]])),
  場景單字: async (p) => { await go(p, 'space'); await p.waitForTimeout(900); await tap(p, '[data-wstab=scene]'); await p.waitForTimeout(300); await tap(p, '[data-wsscene]'); },
  字典: async (p) => { await go(p, 'dict'); await p.waitForTimeout(500); await p.evaluate(async () => { const { state } = await import('./ui.js'); Object.assign(state.words, { selected: 'abandon', adhoc: true, tab: 'word' }); document.querySelector('.nav [data-tab=words]').click(); }); await p.waitForTimeout(2500); },
  教學課文: async (p) => { await go(p, 'lessons'); await p.waitForTimeout(900); await tap(p, '[data-ls]'); },
  教學測驗後: async (p) => { await go(p, 'lessons'); await p.waitForTimeout(900); await tap(p, '[data-ls]'); await p.waitForTimeout(300); const n = await p.evaluate(() => document.querySelectorAll('.ls-q').length); for (let i = 0; i < n; i++) await tap(p, `.ls-opt[data-q="${i}"]`); },
  情境對話: async (p) => { await go(p, 'lessons'); await p.waitForTimeout(900); await p.evaluate(() => document.querySelector('[data-dlg]').click()); await p.waitForTimeout(300); await tap(p, '[data-dreveal]'); await tap(p, '[data-dpick]'); },
  數字聽力: async (p) => { await go(p, 'lessons'); await p.waitForTimeout(900); await p.evaluate(() => document.querySelector('[data-drill=num]').click()); await p.waitForTimeout(300); await tap(p, '[data-drpick]'); },
  寫作參考: async (p) => { await go(p, 'lessons'); await p.waitForTimeout(900); await tap(p, '[data-wropen]'); await p.waitForTimeout(300); await tap(p, '[data-wrans]'); },
  書: async (p) => { await go(p, 'read'); await p.waitForTimeout(1200); await p.evaluate(() => window.dispatchEvent(new CustomEvent('ep-open-book', { detail: 'alice' }))); await p.waitForTimeout(1500); await tap(p, '[data-bs]'); await tap(p, '[data-bs]', 2); },
};
const queue = Object.keys(FLOWS), res = {};
await Promise.all([1, 2, 3, 4].map(async () => {
  while (queue.length) {
    const k = queue.shift(), c = await b.newContext({ serviceWorkers: 'block', ...(desk ? { viewport: { width: 1280, height: 800 } } : { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }) });
    await c.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
    const p = await c.newPage(); p.on('pageerror', (e) => errs.push(`${k}：${e.message}`));
    await p.addInitScript(() => { localStorage.setItem('ep-off-auto', '0'); window.__said = []; window.speechSynthesis.speak = (u) => window.__said.push(u.text); HTMLMediaElement.prototype.play = function () { window.__said.push(this.src); return Promise.resolve(); }; });
    try {
      await p.goto(`http://localhost:${sv.address().port}/`); await p.waitForTimeout(1200); await FLOWS[k](p); await p.waitForTimeout(500);
      const locked = k.endsWith('作答前');
      const info = await p.evaluate(() => {
        const shown = (sel) => [...document.querySelectorAll(sel)].find((e) => getComputedStyle(e).display !== 'none');
        const top = shown('#quote-sheet') || shown('#ws-drawer.open') || shown('#ws-run:not(.hidden)') || shown('#v7-run') || document.querySelector('.page:not(.hidden)') || document.body;
        const no = new Set(), quiet = new Set(); window.__pick = [];
        const tw = document.createTreeWalker(top, NodeFilter.SHOW_TEXT);
        const done = new Set();
        while (tw.nextNode()) {
          const n = tw.currentNode, e = n.parentElement, t = n.textContent.trim();
          if (!/[A-Za-z]{3,}/.test(t) || !e.getClientRects().length || e.closest('button, summary, select, script, a, .pill, .ws-pill, option, textarea')) continue;
          if (getComputedStyle(e).userSelect === 'none') { no.add(t.slice(0, 40)); continue; }
          window.__pick.push(n);
          const blk = e.closest('p, li, blockquote, .ls-ex, .rd-s, .dg-bub, .opt-done, div') || e;
          if (done.has(blk)) continue; done.add(blk);
          const s = blk.innerText.trim();
          if ((s.match(/[A-Za-z]{2,}/g) || []).length >= 5 && !/[\u4e00-\u9fff]/.test(s) && !blk.matches('.opt-done, .rd-s, .ws-en, .ws-chips') && !blk.querySelector('.ws-chip') && !(blk.parentElement.matches('[data-say]') || blk.closest('[data-say], [data-qsent]') || blk.parentElement.querySelector('[data-say], [data-speak], [data-v7say], [data-qsay], [data-wrsayans]'))) quiet.add(s.slice(0, 50));
        }
        return { n: window.__pick.length, no: [...no].slice(0, 5), quiet: [...quiet].slice(0, 5) };
      });
      const r = (res[k] = { 英文段: info.n, 選不起來: info.no, 沒喇叭: info.quiet, 翻譯框: 0, 沒跳: [] });
      const idx = [...new Set([0, .25, .5, .75, .99].map((f) => Math.floor(info.n * f)))].filter((i) => i < info.n);
      for (const i of idx) {
        const g = await p.evaluate(async ({ i, desk }) => {
          const wait = (ms) => new Promise((f) => setTimeout(f, ms));
          getSelection().removeAllRanges(); document.dispatchEvent(new KeyboardEvent('keydown', { key: 'F13' })); await wait(450);
          const n = window.__pick[i]; if (!n.isConnected) return { skip: 1 };
          const m = n.textContent.match(/[A-Za-z]{3,}/); n.parentElement.scrollIntoView({ block: 'center' });
          const R = document.createRange(); R.setStart(n, m.index); R.setEnd(n, m.index + m[0].length); getSelection().addRange(R);
          if (desk) { const q = R.getBoundingClientRect(); n.parentElement.dispatchEvent(new MouseEvent('mouseup', { bubbles: true, button: 0, clientX: q.left, clientY: q.top })); }
          await wait(1100);
          const pop = document.querySelector('#pop'), q = pop.getBoundingClientRect(), on = !pop.classList.contains('hidden');
          const see = on && pop.contains(document.elementFromPoint(q.left + q.width / 2, q.top + Math.min(20, q.height / 2)));
          pop.classList.add('hidden');
          return { on, see, w: m[0], loc: n.parentElement.className || n.parentElement.tagName };
        }, { i, desk });
        if (g.skip) continue;
        if (g.on && g.see) r.翻譯框++; else r.沒跳.push(`${g.w}（${g.loc}${g.on ? '，被蓋住' : ''}）`);
      }
      const sp = await p.evaluate(() => { const e = [...document.querySelectorAll('[data-speak], .ws-say')].filter((x) => x.getClientRects().length).at(-1); if (!e) return null; window.__said = []; e.click(); return window.__said.length; });
      if (sp === 0) r.喇叭沒聲音 = 1;
      if (locked) { if (r.翻譯框) out.push(`${k}：還沒作答就能翻譯`); } else { if (r.沒跳.length) out.push(`${k}：選了沒翻譯 ${r.沒跳}`); }
      if (!info.n && !locked) out.push(`${k}：沒有打開`);
      if (!locked && r.選不起來.length) out.push(`${k}：選不起來 ${r.選不起來.join('｜')}`); if (!locked && r.沒喇叭.length) out.push(`${k}：沒有喇叭 ${r.沒喇叭.join('｜')}`); if (sp === 0) out.push(`${k}：喇叭沒聲音`);
    } catch (e) { out.push(`${k}：中斷 ${e.message.split('\n')[0]}`); }
    await c.close();
  }
}));
for (const [k, r] of Object.entries(res)) console.log(k, '英文', r.英文段, '翻譯框', r.翻譯框);
console.log(out.length || errs.length ? ['✗ 有問題', ...out, ...errs].join('\n') : 'OK'); await b.close(); sv.close(); process.exit(out.length || errs.length ? 1 : 0);
