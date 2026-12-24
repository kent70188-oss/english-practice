// 每一份考卷真的打開、照答案點完、交卷：答案有沒有讀齊、每個選項點不點得到、全對是不是滿分
// 用法：EP_WEB=<建好的手機版> node tests/_papers.mjs [desk] [考卷 id 開頭,…] [--json 檔案]
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web', argv = process.argv.slice(2), desk = argv.includes('desk');
const out = argv.includes('--json') ? argv[argv.indexOf('--json') + 1] : '';
const only = (argv.find((a) => !['desk', '--json', out].includes(a)) || '').split(',').filter(Boolean);
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.pdf': 'application/pdf', '.wasm': 'application/wasm' };
const media = process.env.EP_MEDIA || '/home/claude/epm'; // 考卷 PDF 2026-12-25 起在音檔倉庫
const server = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), mm = /^\/english-practice-media\/(.*)/.exec(u), p = mm ? path.join(media, mm[1]) : path.join(root, u.endsWith('/') ? u + 'index.html' : u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); });
await new Promise((r) => server.listen(0, r));
const ids = JSON.parse(fs.readFileSync(path.join(root, 'data/catalog.json'), 'utf8')).papers.map((p) => p.id).filter((i) => !only.length || only.some((o) => i.startsWith(o)));
const b = await chromium.launch(), res = {}, queue = [...ids];
await Promise.all([1, 2, 3, 4].map(async () => {
  const c = await b.newContext({ viewport: desk ? { width: 1280, height: 800 } : { width: 390, height: 844 }, isMobile: !desk, hasTouch: !desk, serviceWorkers: 'block' });
  await c.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
  const p = await c.newPage(), errs = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('dialog', (d) => d.accept());
  await p.addInitScript(() => localStorage.setItem('coach-exam', '1'));
  await p.goto(`http://localhost:${server.address().port}/`); await p.waitForTimeout(2500);
  while (queue.length) {
    const id = queue.shift(); errs.length = 0;
    const r = await p.evaluate(async (id) => {
      const { openPaper } = await import('./app.js'), { state } = await import('./ui.js'), bad = [];
      const wait = (ms) => new Promise((f) => setTimeout(f, ms));
      await openPaper(id); await wait(400); const x = state.cur; // 等上方工具列量好高度
      if (!x || x.id !== id) return { bad: ['打不開：' + (document.querySelector('.toast, #toast, #status')?.textContent || '')] };
      const qs = x.exam.questions, by = Object.fromEntries(qs.map((q) => [q.q, q])), nums = qs.map((q) => q.q);
      const gap = []; for (let i = nums[0]; i < nums.at(-1); i++) if (!by[i]) gap.push(i);
      if (id === 'gsat-87') gap.splice(0); // 題號本來就從 50 跳到 61
      if (gap.some((n) => !x.gaps.some((g) => g.rows.some((r) => r.key && r.label === `${n}.`)))) bad.push('缺答案：' + gap); if (x.exam.warnings.length) bad.push(...x.exam.warnings);
      const how = { 卷子: 0, 空格: [], 面板: [] };
      let prev = null;
      for (const q of qs) {
        const s = x.optionPos[q.q];
        if (s) {
          how.卷子++;
          const L = Object.keys(s).sort().join(''), W = q.options.join('');
          if (L !== W) bad.push(`第 ${q.q} 題卷子上只有 ${L}，應該有 ${W}`);
          const a = s.A && [s.A.page, -s.A.y]; if (a && prev && a[0] < prev[0]) bad.push(`第 ${q.q} 題的選項跑到前一題前面`); if (a) prev = a;
          if (q.pos && s.A && Math.abs(s.A.page - q.pos.page) > 1) bad.push(`第 ${q.q} 題的選項和題號不同頁（${s.A.page}／${q.pos.page}）`);
        } else if (x.inRows.has(q.q)) how.空格.push(q.q); else how.面板.push(q.q);
      }
      const sc = document.querySelector('#pdf-scroll'), small = new Set();
      for (const e of document.querySelectorAll('#pdf-pages .bub, #pdf-pages  .blank-bub, #pdf-pages .ans-in')) { // 真的點得到嗎（有沒有被別的東西蓋住）
        e.scrollIntoView({ block: 'center', inline: 'center' }); const r = e.getBoundingClientRect(), t = document.elementFromPoint(r.left + r.width / 2, r.top + Math.min(r.height / 2, 200));
        if (t !== e) bad.push(`第 ${e.dataset.q || e.dataset.bq} 題${e.dataset.l || ''} 被蓋住：${t?.className}${t?.dataset?.q || ''}${t?.dataset?.l || ''}`);
        if (r.height < 14) small.add(Math.round(r.height));
      }
      for (const q of qs) for (const L of q.answer === '*' ? 'A' : q.answer.split('|')[0]) { // 照答案點
        const e = document.querySelector(`#pdf-pages .bub[data-q="${q.q}"][data-l="${L}"]`), bb = document.querySelector(`#pdf-pages .blank-bub[data-bq="${q.q}"]`);
        if (e) e.click(); else if (bb) { bb.click(); const o = document.querySelector(`#blank-pop [data-bpo="${L}"]`); if (o) o.click(); else bad.push(`第 ${q.q} 題點空格沒有選項 ${L}`); }
        else { if (document.querySelector('#flyout').classList.contains('hidden')) document.querySelector('#btn-others')?.click(); const o = document.querySelector(`#flyout [data-fq="${q.q}"][data-fo="${L}"]`); if (o) o.click(); else bad.push(`第 ${q.q} 題沒有地方可以作答`); }
      }
      for (const q of qs) if (q.answer !== '*' && x.answers[q.q] !== q.answer.split('|')[0]) bad.push(`第 ${q.q} 題點完是「${x.answers[q.q]}」，答案是「${q.answer}」`);
      const done = document.querySelector('#answered')?.textContent;
      document.querySelector('#btn-submit').click(); await wait(250);
      const g = x.result; if (!g) bad.push('交卷沒有成績'); else if (g.correct !== g.total || Math.abs(g.score - g.maxScore) > .01) bad.push(`全對卻是 ${g.correct}/${g.total}、${g.score}/${g.maxScore}`);
      const marks = [...document.querySelectorAll('#pdf-pages .bub.bad, #pdf-pages .blank-bub.bad')].length; if (marks) bad.push(`全對還有 ${marks} 個紅色`);
      const secs = Object.entries(qs.reduce((a, q) => { const k = q.section; (a[k] ||= { n: 0, 分: 0, 選: q.options.join(''), 多選: !!q.multi }).n++; a[k].分 = Math.round((a[k].分 + q.points) * 100) / 100; return a; }, {})).map(([k, v]) => `${k} ${v.n}題${v.分}分${v.選}${v.多選 ? '多選' : ''}`);
      return { bad, n: qs.length, max: x.exam.totalPoints, done, how, secs, key: qs.map((q) => q.q + q.answer).join(' '), free: x.gaps.flatMap((g) => g.rows).filter((r) => r.key).map((r) => r.label), freeSec: x.freeSections, small: [...small] };
    }, id).catch((e) => ({ bad: ['中斷：' + e.message.split('\n')[0]] }));
    if (errs.length) r.bad.push('程式錯誤：' + [...new Set(errs)].join('｜'));
    res[id] = r;
  }
}));
if (out) fs.writeFileSync(out, JSON.stringify(res, null, 1));
let n = 0; for (const id of ids) { const r = res[id]; if (r.bad.length) n++; console.log(`${r.bad.length ? '✗' : '✓'} ${id}　${r.n ?? 0} 題　${Math.round((r.max || 0) * 100) / 100} 分${r.bad.length ? '\n   ' + r.bad.slice(0, 8).join('\n   ') + (r.bad.length > 8 ? `\n   …共 ${r.bad.length}` : '') : ''}`); }
console.log(n ? `✗ ${n} 份有問題` : 'OK'); await b.close(); server.close(); process.exit(n ? 1 : 0);
