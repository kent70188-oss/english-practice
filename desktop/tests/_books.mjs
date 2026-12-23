// 閱讀 → 經典小說：書單 → 章節 → 點句子看中文、全部中文、讀完下一章、記住讀到哪裡（用假的書測）
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const bd = path.join(root, 'data/books');
const made = !fs.existsSync(path.join(bd, 'index.json'));
if (made) {
  fs.mkdirSync(path.join(bd, 'oz'), { recursive: true });
  const ch = (n) => ({ title: `Chapter ${n} — The Cyclone`, zh_title: '龍捲風', lines: [{ en: 'Dorothy lived in the midst of the great Kansas prairies.', zh: '桃樂絲住在堪薩斯大草原的中間。' }, { en: 'Her house was small.', zh: '她的房子很小。', para: true }, { en: 'Toto played all day long.', zh: '' }] });
  fs.writeFileSync(path.join(bd, 'oz/1.json'), JSON.stringify(ch(1))); fs.writeFileSync(path.join(bd, 'oz/2.json'), JSON.stringify(ch(2)));
  fs.writeFileSync(path.join(bd, 'index.json'), JSON.stringify({ books: [{ id: 'oz', title: 'The Wonderful Wizard of Oz', zh: '綠野仙蹤', author: 'L. Frank Baum', level: '初中級', desc: '測試用', chapters: [{ n: 1, title: 'Chapter 1 — The Cyclone', zh_title: '龍捲風', words: 1200, lines: 3, done: 0.67 }, { n: 2, title: 'Chapter 2', words: 900, lines: 3, done: 0 }] }] }));
}
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8849, r));
const b = await chromium.launch();
const out = {};
for (const w of [390, 320]) {
  const page = await (await b.newContext({ viewport: { width: w, height: 800 }, isMobile: true, hasTouch: true })).newPage();
  const errs = []; page.on('pageerror', (e) => errs.push(e.message));
  await page.goto('http://localhost:8849/'); await page.waitForTimeout(2500);
  await page.evaluate(() => (document.querySelector('.nav [data-tab=read]') || document.querySelector('[data-tab=read]'))?.click()); await page.waitForTimeout(1500);
  await page.evaluate(() => document.querySelector('[data-rf=books]').click()); await page.waitForTimeout(1500);
  const list = await page.evaluate(() => document.querySelector('.bk-card')?.innerText.replace(/\s+/g, ' '));
  await page.evaluate(() => document.querySelector('[data-bk=oz]').click()); await page.waitForTimeout(500);
  const chs = await page.evaluate(() => document.querySelectorAll('[data-bkch]').length);
  await page.evaluate(() => document.querySelector('.vid-ep[data-bkch="1"]').click()); await page.waitForTimeout(1200);
  const text = await page.evaluate(() => document.querySelector('.rd-text')?.innerText.slice(0, 80));
  await page.evaluate(() => document.querySelector('[data-bs="0"]').click()); await page.waitForTimeout(300);
  const zh1 = await page.evaluate(() => document.querySelector('.rd-zh')?.innerText);
  await page.evaluate(() => document.querySelector('[data-bkzh]').click()); await page.waitForTimeout(300);
  const allzh = await page.evaluate(() => document.querySelectorAll('.rd-zh').length);
  const over = await page.evaluate(() => [...document.querySelectorAll('#read-body *')].filter((e) => e.getBoundingClientRect().right > innerWidth + 1).map((e) => e.className || e.tagName).slice(0, 5));
  await page.evaluate(() => document.querySelector('[data-bs="2"]').click()); await page.waitForTimeout(300);
  await page.evaluate(() => document.querySelector('[data-bkback]').click()); await page.waitForTimeout(500);
  const resume = await page.evaluate(() => document.querySelector('.bk-resume')?.innerText.replace(/\s+/g, ' '));
  const listHasPos = await page.evaluate(() => 0);
  await page.evaluate(() => document.querySelector('[data-bkjump]').click()); await page.waitForTimeout(1500);
  const mark = await page.evaluate(() => document.querySelector('.bk-mark')?.dataset.bs);
  // 捲到一半 → 回章節列表 → 跳回去，畫面要回到差不多的地方
  await page.evaluate(() => { const v = document.getElementById('view-read'); v.scrollTop = v.scrollHeight / 2; }); await page.waitForTimeout(1200);
  const y1 = await page.evaluate(() => document.getElementById('view-read').scrollTop);
  await page.evaluate(() => document.querySelector('[data-bkback]').click()); await page.waitForTimeout(500);
  const resume2 = await page.evaluate(() => document.querySelector('.bk-resume small:nth-of-type(2)')?.innerText);
  await page.evaluate(() => document.querySelector('[data-bkjump]').click()); await page.waitForTimeout(1800);
  const y2 = await page.evaluate(() => document.getElementById('view-read').scrollTop);
  out['scroll' + w] = { y1, y2, resume2 };
  await page.evaluate(() => document.querySelector('[data-bkdone]').click()); await page.waitForTimeout(1200);
  const ch2 = await page.evaluate(() => document.querySelector('.rd-art h2')?.innerText);
  await page.reload(); await page.waitForTimeout(2000);
  await page.evaluate(() => document.querySelector('[data-tab=read]')?.click()); await page.waitForTimeout(800);
  await page.evaluate(() => document.querySelector('[data-rf=books]').click()); await page.waitForTimeout(1200);
  const remember = await page.evaluate(() => document.querySelector('.bk-card')?.innerText.replace(/\s+/g, ' '));
  if (w === 390) { await page.evaluate(() => document.querySelector('[data-bk=oz]')?.click()); await page.waitForTimeout(300); await page.screenshot({ path: '/tmp/bk-ch.png' }); await page.evaluate(() => document.querySelector('[data-bkback]')?.click()); await page.waitForTimeout(300); await page.screenshot({ path: '/tmp/bk-list.png' }); }
  out[w] = { resume, mark, list, chs, text, zh1, allzh, over, ch2, remember, errs };
}
console.log(JSON.stringify(out, null, 1));
if (made) fs.rmSync(bd, { recursive: true });
await b.close(); server.close();
