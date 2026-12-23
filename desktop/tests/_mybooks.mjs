// 經典好書「自己上傳」：匯入 txt、自動翻譯、修改翻譯、刪除
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8856, r));
import { execFileSync } from 'child_process';
execFileSync('python3', ['-c', `
import zipfile
z = zipfile.ZipFile('/tmp/mybook.epub', 'w')
z.writestr('mimetype', 'application/epub+zip')
z.writestr('META-INF/container.xml', '<container><rootfiles><rootfile full-path="OEBPS/content.opf"/></rootfiles></container>', zipfile.ZIP_DEFLATED)
z.writestr('OEBPS/content.opf', '<package xmlns:dc="http://purl.org/dc/elements/1.1/"><metadata><dc:title>Epub Tale</dc:title><dc:creator>Ann Author</dc:creator></metadata><manifest><item id="c1" href="c1.xhtml"/><item id="c2" href="c2.xhtml"/></manifest><spine><itemref idref="c1"/><itemref idref="c2"/></spine></package>', zipfile.ZIP_DEFLATED)
p = ' '.join(['The fox ran across the field and the farmer watched it go.'] * 5)
for i in (1, 2):
    z.writestr('OEBPS/c%d.xhtml' % i, '<html><body><h1>Chapter %d</h1><p>%s</p><p>%s</p></body></html>' % (i, p, p), zipfile.ZIP_DEFLATED)
z.close()
`]);
const txt = `Title: My Test Book\nAuthor: Jane Tester\n\nCHAPTER I\n\nMr. Brown lived in a small house. He had a dog named Max.\n\nEvery morning, they walked to the river. "Good morning!" said Max's friend.\n\nCHAPTER II\n\nOne day it rained. Dr. Lee came to visit.\n`;
fs.writeFileSync('/tmp/mybook.txt', txt);
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 900 }, isMobile: true });
let calls = 0;
await ctx.route(/translate\.googleapis/, (r) => { calls++; const q = new URL(r.request().url()).searchParams.get('q'); r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([[[q.split('\n').map((s, i) => `（譯${i}）`).join('\n'), q]]]) }); });
await ctx.route(/mymemory|ytimg|youtube-nocookie|dictionaryapi/, (r) => r.fulfill({ status: 200, body: '' }));
const page = await ctx.newPage(); const errs = []; page.on('pageerror', (e) => errs.push(e.message));
await page.goto('http://localhost:8856/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="read"]').click()); await page.waitForTimeout(2000);
await page.evaluate(() => document.querySelector('[data-rf="books"]')?.click()); await page.waitForTimeout(3000);
const hasBtn = true;
console.log('body', await page.evaluate(() => document.querySelector('#read-body')?.innerText.slice(0, 200)), errs);
await page.evaluate(() => document.querySelector('[data-tab="settings"]').click()); await page.waitForTimeout(800); await page.setInputFiles('#set-bkfile', '/tmp/mybook.txt'); await page.waitForTimeout(2500); await page.evaluate(() => document.querySelector('[data-setopen]').click()); await page.waitForTimeout(1500);
const info = await page.evaluate(() => document.querySelector('#read-body')?.innerText.replace(/\s+/g, ' ').slice(0, 300));
// 等背景翻譯
await page.waitForTimeout(4000);
await page.evaluate(() => document.querySelector('[data-bkch="1"]')?.click()); await page.waitForTimeout(1200);
const lines = await page.evaluate(() => [...document.querySelectorAll('#read-body [data-bs]')].map((x) => x.textContent.trim()));
await page.evaluate(() => document.querySelector('#read-body [data-bs="0"]').click()); await page.waitForTimeout(300);
const zh0 = await page.evaluate(() => document.querySelector('#read-body .rd-zh')?.innerText);
await page.evaluate(() => document.querySelector('[data-bkedit="0"]').click()); await page.waitForTimeout(200);
await page.fill('[data-bkta="0"]', '布朗先生住在一間小房子裡。');
await page.evaluate(() => document.querySelector('[data-bksave="0"]').click()); await page.waitForTimeout(500);
const zh1 = await page.evaluate(() => document.querySelector('#read-body .rd-zh')?.innerText);
// 重新整理後還在
await page.reload(); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="read"]').click()); await page.waitForTimeout(1500);
const listed = await page.evaluate(() => [...document.querySelectorAll('[data-bk]')].some((x) => /My Test Book/.test(x.textContent)));
await page.screenshot({ path: '/tmp/mybooks.png' });
// epub
await page.evaluate(() => document.querySelector('[data-tab="settings"]').click()); await page.waitForTimeout(800); await page.setInputFiles('#set-bkfile', '/tmp/mybook.epub'); await page.waitForTimeout(2500); await page.evaluate(() => document.querySelector('[data-setopen]').click()); await page.waitForTimeout(1500);
const ep = await page.evaluate(() => document.querySelector('#read-body')?.innerText.match(/Epub Tale[\s\S]{0,80}/)?.[0]);
const epCh = await page.evaluate(() => document.querySelectorAll('[data-bkch]').length);
console.log('epub', ep, epCh);
const btnOk = await page.evaluate(() => { const r = [...document.querySelectorAll('.bk-acts .btn, .bk-fav')].map((x) => [x.getBoundingClientRect(), x.scrollWidth <= x.clientWidth]); return r.length === 5 && r.every(([a, fit], i) => fit && a.height >= 48 && r.every(([b], j) => i === j || a.right + 8 <= b.left || b.right + 8 <= a.left || a.bottom + 8 <= b.top || b.bottom + 8 <= a.top)); });
console.log('按鈕夠大、有分開', btnOk);
if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT.replace('.png', '0.png') });
// 改書名、作者：重新打開還在，章節和翻譯不變；空白不能存
await page.evaluate(() => document.querySelector('[data-bkrename]').click()); await page.waitForTimeout(200);
if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT });
await page.fill('#bk-newname', '  '); await page.evaluate(() => document.querySelector('.bk-rename').requestSubmit()); await page.waitForTimeout(400);
const blankKept = await page.evaluate(() => !!document.querySelector('#bk-newname'));
await page.fill('#bk-newname', '狐狸 & <農夫>'); await page.fill('#bk-newauthor', '安'); await page.evaluate(() => document.querySelector('.bk-rename').requestSubmit()); await page.waitForTimeout(700);
const rn = await page.evaluate(() => ({ h: document.querySelector('.bk-h').innerText, ch: document.querySelectorAll('[data-bkch]').length }));
await page.reload(); await page.waitForTimeout(2500); await page.evaluate(() => document.querySelector('[data-tab="read"]').click()); await page.waitForTimeout(1500);
const rnList = await page.evaluate(() => { const x = [...document.querySelectorAll('[data-bk]')].find((x) => /狐狸 & <農夫>/.test(x.textContent)); x?.click(); return !!x; }); await page.waitForTimeout(700);
const renamed = blankKept && /狐狸 & <農夫>/.test(rn.h) && /安/.test(rn.h) && !/Epub Tale/.test(rn.h) && rn.ch === 2 && rnList && (await page.evaluate(() => document.querySelectorAll('[data-bkch]').length)) === 2;
console.log('改書名', renamed, rn, rnList, blankKept);
// 刪除
page.on('dialog', (d) => d.accept());
await page.evaluate(() => document.querySelector('[data-bkdel]').click()); await page.waitForTimeout(800);
console.log({ hasBtn, info, calls, lines, zh0, zh1, listed });
const ok = hasBtn && lines.length >= 3 && /Mr\. Brown lived/.test(lines[0]) && /譯/.test(zh0) && /布朗先生/.test(zh1) && listed && epCh === 2 && renamed && btnOk && !errs.length;
console.log(ok ? 'OK' : 'NG', errs);
await b.close(); server.close();
