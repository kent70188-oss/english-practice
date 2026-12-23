// 閱讀頁：上方選項可以左右滑動、書單大類／小分類／地區／搜尋、跳到章節的下拉選單、返回鍵夠大、閱讀進度百分比
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web'; // data/books 會被暫時改寫：請用一份自己的複製，不要連到真的 data
const bd = path.join(root, 'data/books');
fs.mkdirSync(path.join(bd, 'zz-test'), { recursive: true });  // 測試用的書（data 是真資料的連結，不要動到真的書）
const bak = fs.existsSync(path.join(bd, 'index.json')) ? fs.readFileSync(path.join(bd, 'index.json')) : null;
const lines = Array.from({ length: 40 }, (_, i) => ({ en: `Sentence number ${i} of the story goes here.`, zh: i === 0 ? '原文' : '', ...(i === 0 ? { bh: '白話解釋' } : {}), ...(i % 4 === 3 ? { para: true } : {}) }));
for (const n of [1, 2, 3]) fs.writeFileSync(path.join(bd, 'zz-test', `${n}.json`), JSON.stringify({ title: `Chapter ${n}`, lines, ...(n === 1 ? { cast: [{ en: 'Xu Xuan', zh: '許宣', note: '主管' }] } : {}) }));
fs.writeFileSync(path.join(bd, 'index.json'), JSON.stringify({ books: [
  { id: 'zz-test', title: 'Oz', zh: '綠野仙蹤', author: 'Baum', level: '初中級', desc: '測試', kind: '經典小說', region: '美洲', chapters: [1, 2, 3].map((n) => ({ n, title: `Chapter ${n}`, zh_title: `第${n}章`, words: 1000, lines: 40, done: 0 })) },
  { id: 'myth', title: 'Myths', zh: '神話', author: 'x', level: '中級', desc: '測試', kind: '神話與史詩', region: '歐洲', chapters: [{ n: 1, title: 'A', words: 500, lines: 10, done: 1 }] }] }));
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8854, r));
const restore = () => { if (bak) fs.writeFileSync(path.join(bd, 'index.json'), bak); else fs.rmSync(path.join(bd, 'index.json'), { force: true }); fs.rmSync(path.join(bd, 'zz-test'), { recursive: true, force: true }); };
process.on('uncaughtException', (e) => { restore(); console.error(e); process.exit(1); });
process.on('unhandledRejection', (e) => { restore(); console.error(e); process.exit(1); });
const b = await chromium.launch();
const out = {};
for (const w of [390, 320]) {
  const page = await (await b.newContext({ viewport: { width: w, height: 800 }, isMobile: true, hasTouch: true })).newPage();
  const errs = []; page.on('pageerror', (e) => errs.push(e.message));
  await page.goto('http://localhost:8854/'); await page.waitForTimeout(2500);
  await page.evaluate(() => document.querySelector('[data-tab=read]').click()); await page.waitForTimeout(1500);
  await page.evaluate(() => document.querySelector('[data-rf=books]').click()); await page.waitForTimeout(1500);
  const strip = await page.evaluate(() => { const s = document.querySelector('.rd-strip'); const r = [...s.children].map((c) => c.getBoundingClientRect().top); return { oneRow: new Set(r.map(Math.round)).size === 1, scrolls: s.scrollWidth > s.clientWidth }; });
  await page.evaluate(() => [...document.querySelectorAll('[data-bkgroup]')].find((x) => x.dataset.bkgroup === '神話與民間故事').click()); await page.waitForTimeout(300);
  const kindOnly = await page.evaluate(() => [...document.querySelectorAll('.bk-card b')].map((x) => x.textContent));
  await page.evaluate(() => document.querySelector('[data-bkgroup=""]').click()); await page.waitForTimeout(300);
  await page.evaluate(() => document.querySelector('[data-bkfilt][aria-expanded="false"]')?.click()); await page.waitForTimeout(300);
  await page.selectOption('#bk-region', '美洲'); await page.waitForTimeout(300);
  const regionOnly = await page.evaluate(() => [...document.querySelectorAll('.bk-card b')].map((x) => x.textContent));
  await page.selectOption('#bk-region', ''); await page.waitForTimeout(300);
  await page.evaluate(() => document.querySelector('[data-bkq]')?.click()); await page.waitForTimeout(300);
  await page.fill('#bk-q', 'myths'); await page.waitForTimeout(300);
  const searched = await page.evaluate(() => [...document.querySelectorAll('.bk-card b')].map((x) => x.textContent));
  await page.fill('#bk-q', ''); await page.waitForTimeout(300);
  await page.evaluate(() => document.querySelector('[data-bk="zz-test"]').click()); await page.waitForTimeout(500);
  const inBook = await page.evaluate(() => document.querySelector('.bk-h')?.firstChild.textContent);
  await page.evaluate(() => document.querySelector('[data-bkfav]').click()); await page.waitForTimeout(300);
  const favOn = await page.evaluate(() => document.querySelector('[data-bkfav]').getAttribute('aria-pressed'));
  const back = await page.evaluate(() => { const r = document.querySelector('.bk-back').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; });
  await page.evaluate(() => document.querySelector('[data-bkch="1"]').click()); await page.waitForTimeout(800);
  await page.evaluate(() => document.querySelector('[data-bs="0"]').click()); await page.waitForTimeout(300);
  const bh = await page.evaluate(() => document.querySelector('.rd-bh')?.textContent);
  const cast = await page.evaluate(() => document.querySelector('.rd-cast li b')?.textContent);
  await page.evaluate(() => document.querySelector('.rd-bar [data-bkback]').click()); await page.waitForTimeout(400);
  await page.evaluate(() => document.querySelector('[data-bkch="2"]').click()); await page.waitForTimeout(800);
  const ch = await page.evaluate(() => document.querySelector('.rd-art h2')?.textContent);
  // 打開章節 → 全螢幕：選單、上面的選項都藏起來，返回和縮小按鈕在文章上方
  const full = await page.evaluate(() => ({ on: document.body.classList.contains('rd-full'), nav: getComputedStyle(document.querySelector('.nav')).display, strip: getComputedStyle(document.querySelector('.ls-top')).display, back: !!document.querySelector('.rd-bar .rd-fullonly[data-bkback]')?.offsetParent, gap: (() => { const pb = document.querySelector('.rd-pb'); return pb ? Math.round(pb.getBoundingClientRect().height) : -1; })(), lh: getComputedStyle(document.querySelector('.rd-text')).lineHeight }));
  await page.screenshot({ path: `/tmp/readfull-${w}.png` });
  await page.evaluate(() => document.querySelector('[data-rdfull]').click()); await page.waitForTimeout(300);
  const small = await page.evaluate(() => ({ on: document.body.classList.contains('rd-full'), strip: getComputedStyle(document.querySelector('.ls-top')).display }));
  await page.evaluate(() => document.querySelector('[data-rdfull]').click()); await page.waitForTimeout(300);
  // 捲到一半 → 書單顯示百分比
  await page.evaluate(() => { const el = document.querySelector('[data-bs="20"]'); el.scrollIntoView({ block: 'start' }); document.querySelector('#view-read').dispatchEvent(new Event('scroll')); }); await page.waitForTimeout(1500);
  await page.evaluate(() => document.querySelector('.rd-bar [data-bkback]').click()); await page.waitForTimeout(400);
  const notFull = await page.evaluate(() => !document.body.classList.contains('rd-full'));
  const resume = await page.evaluate(() => document.querySelector('.bk-resume')?.innerText.replace(/\s+/g, ' '));
  await page.evaluate(() => document.querySelector('[data-bkback]').click()); await page.waitForTimeout(400);
  const card = await page.evaluate(() => [...document.querySelectorAll('.bk-card')].find((c) => c.dataset.bk === 'zz-test')?.querySelector('.bk-tags').textContent);
  const recent = await page.evaluate(() => [...document.querySelectorAll('.bk-last')].map((x) => x.dataset.bk));
  const shelf = await page.evaluate(() => [...document.querySelectorAll('.bk-shelf [data-bk]')].map((x) => x.dataset.bk));
  const over = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
  out[w] = { strip, kindOnly, regionOnly, searched, recent, shelf, favOn, bh, cast, inBook, back, ch, full, small, notFull, resume, card, over, errs };
  await page.screenshot({ path: `/tmp/readui-${w}.png` });
}
console.log(JSON.stringify(out, null, 1));
const ok = Object.values(out).every((o) => o.strip.oneRow && o.kindOnly.join() === '神話' && o.regionOnly.join() === '綠野仙蹤' && o.searched.join() === '神話' && o.recent.join() === 'zz-test' && o.shelf.join() === 'zz-test' && o.favOn === 'true' && o.bh === '白話：白話解釋' && o.cast === '許宣' && o.inBook === '綠野仙蹤' && o.back[1] >= 44 && o.ch === 'Chapter 2' && o.full.on && o.full.nav === 'none' && o.full.strip === 'none' && o.full.back && o.full.gap > 0 && o.full.gap < 14 && !o.small.on && o.small.strip !== 'none' && o.notFull && /全書讀了約 \d+%/.test(o.resume || '') && /讀了 \d+%/.test(o.card || '') && !o.over && !o.errs.length);
console.log(ok ? 'OK' : '問題');
restore();
await b.close(); server.close();
