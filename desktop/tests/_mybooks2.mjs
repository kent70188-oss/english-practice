// 自己上傳的書：切章切句、編碼、PDF 頁碼、長句、翻譯服務被擋、同時修改、人名對照、舊書檢查
// 用法：EP_WEB=<build_web.py 建出來的資料夾> node _mybooks2.mjs
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import os from 'os'; import path from 'path';
import { execFileSync } from 'child_process';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(0, r));
const url = `http://localhost:${server.address().port}/`;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mybooks-'));
let bad = 0;
const eq = (name, got, want) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) bad++; console.log(ok ? '✓' : '✗', name, ok ? '' : `\n   得到 ${JSON.stringify(got)}\n   應該 ${JSON.stringify(want)}`); };

const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 900 }, isMobile: true, serviceWorkers: 'block' });
// 假的 Google：每一句英文回一句中文；Darcy 翻成「達西」
let mode = 'ok', calls = 0, memory = 0, delay = 0;
const zhOf = (line) => line.split(/(?<=[.!?])\s+/).map((s) => (/Darcy/.test(s) ? '達西' : '') + '這是一句翻譯好的中文句子' + '字'.repeat(Math.floor(s.length / 6)) + (/\?$/.test(s) ? '？' : '。')).join('');
await ctx.route(/translate\.googleapis/, async (r) => {
  calls++;
  if (mode === '429') return r.fulfill({ status: 429, body: '' });
  if (delay) await new Promise((x) => setTimeout(x, delay));
  const q = new URL(r.request().url()).searchParams.get('q');
  r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([[[q.split('\n').map((l) => (l === 'Darcy' ? '達西' : zhOf(l))).join('\n'), q]]]) });
});
await ctx.route(/mymemory/, (r) => { memory++; r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ responseData: { translatedText: 'MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS FOR TODAY.' } }) }); });
await ctx.route(/ytimg|youtube|dictionaryapi/, (r) => r.fulfill({ status: 200, body: '' }));
const page = await ctx.newPage(); const errs = []; page.on('pageerror', (e) => errs.push(e.message));
page.on('dialog', (d) => d.accept());
await page.goto(url); await page.waitForTimeout(2000);

// ---------- 純函式 ----------
const u = await page.evaluate(async () => {
  const m = { ...(await import('./mybooks.js')), ...(await import('./bookfile.js')) };
  const L = (y, text, x = 50, size = 10) => ({ y, text, x, size });
  const pg = (n, head, body) => [L(780, head), ...body.map((t, i) => (typeof t === 'string' ? L(750 - i * 12, t) : { ...L(750 - i * 12, t[0]), ...t[1] })), L(20, String(n))];
  return {
    s1: m.sentences('"Are you sure?" No. He was not. J. K. Rowling met Mr. Lee at No. 5 Main St. today.'),
    heads: ['Chapter 3', 'CHAPTER IV: THE ROAD', 'Part One', 'IV.', 'Prologue', 'Part of me wanted to stay.', 'Book them now', 'Mild', 'Act now', 'Chapter one was dull and he slept.'].map(m.isHead),
    titles: ['CHAPTER IV: THE ROAD', 'Chapter Twenty-One', 'XII.', 'The Fall'].map(m.titleParts),
    al: [m.aligned(['Where are you going?', 'I am going home now, she said to him quietly.'], ['你要去哪裡？', '她輕聲對他說，我現在要回家了。']), m.aligned(['Where are you going?', 'I am going home now, she said to him quietly.'], ['她輕聲對他說，我現在要回家了。', '你要去哪裡？'])],
    pieces: m.pieces('word '.repeat(300)).map((x) => x.length <= 500),
    tidy: m.tidyZh('他說: “你好 嗎?” 然後,走了'),
    names: [m.applyNames('Mr. Darcy left Darcyville.', '達西離開了 Darcyville，Darcy 走了', [{ en: 'Darcy', zh: '達西先生', alt: ['達西'] }]), m.applyNames('He left.', '達西離開', [{ en: 'Darcy', zh: '達爾西', alt: ['達西'] }]), m.applyNames('Darcy left.', '達西先生離開', [{ en: 'Darcy', zh: '達西先生', alt: ['達西'] }])],
    found: m.findNames(Array(4).fill('Then Mr. Darcy went to New York with Elizabeth, and I saw Darcy again.')).map((x) => x.en),
    enc: m.decodeText(new Uint8Array([0x93, 0x48, 0x69, 0x94, 0x20, 0x63, 0x61, 0x66, 0xe9]).buffer),
    pdf: m.pdfLinesToText([
      pg(1, 'MY GREAT BOOK', ['Chapter 1', 'It was a dark night and the', 'wind was howl-', 'ing. He was not', 'sure that he would']),
      pg(2, 'MY GREAT BOOK', ['arrive in time.', ['A new paragraph starts here.', { x: 65 }], 'And it goes on.']),
      pg(3, 'MY GREAT BOOK', ['Chapter 2', 'The end came quickly.'])]),
  };
});
eq('切句：No. 是一句話、人名縮寫不切', u.s1, ['"Are you sure?"', 'No.', 'He was not.', 'J. K. Rowling met Mr. Lee at No. 5 Main St. today.']);
eq('章節標題判斷', u.heads, [true, true, true, true, true, false, false, false, false, false]);
eq('章名編號', u.titles, [['第 4 章', 'The Road'], ['第 21 章', ''], ['第 12 章', ''], ['', 'The Fall']]);
eq('句子對齊檢查', u.al, [true, false]);
eq('長句分段', u.pieces.every(Boolean), true);
eq('標點', u.tidy, '他說: 「你好嗎？」然後，走了');
eq('套用譯名', u.names, ['達西先生離開了 Darcyville，達西先生 走了', '達西離開', '達西先生離開']);
eq('找人名', u.found.sort(), ['Darcy', 'Elizabeth', 'New York']);
eq('Windows-1252', u.enc, '“Hi” café');
eq('PDF 頁碼、書名、跨頁', u.pdf, 'Chapter 1\n\nIt was a dark night and the wind was howling. He was not sure that he would arrive in time.\n\nA new paragraph starts here. And it goes on.\n\nChapter 2\n\nThe end came quickly.');

// ---------- 匯入檔案 ----------
const imp = async (name, data) => {
  const f = path.join(dir, name); if (data) fs.writeFileSync(f, data);
  await page.evaluate(() => (document.querySelector('#set-imp-msg').textContent = ''));
  await page.setInputFiles('#set-bkfile', f);
  await page.waitForFunction(() => /匯入/.test(document.querySelector('#set-imp-msg').textContent), null, { timeout: 15000 });
  return page.evaluate(() => document.querySelector('[data-setopen]')?.dataset.setopen);
};
const book = (id) => page.evaluate(async (i) => { const m = await import('./mybooks.js'); const bk = (await m.listMy()).find((x) => x.id === i); return bk && { ...bk, ch: await Promise.all(bk.chapters.map((c) => m.getMyChapter(i, c.n))) }; }, id);
const until = async (id, fn, ms = 20000) => { const t = Date.now(); let v; while (Date.now() - t < ms) { v = await book(id); if (fn(v)) return v; await page.waitForTimeout(250); } console.log('等太久'); return v; };
const allDone = (v) => v.titled && v.chapters.every((c) => c.done === 1);

// epub：<title/> 自閉合、一個檔兩章、章名分兩行、沒有 <p> 的 <div>
execFileSync('python3', ['-c', `
import sys, zipfile
z = zipfile.ZipFile(sys.argv[1], 'w', zipfile.ZIP_DEFLATED)
z.writestr('META-INF/container.xml', '<container><rootfiles><rootfile full-path="O/c.opf"/></rootfiles></container>')
z.writestr('O/c.opf', '<package xmlns:dc="http://purl.org/dc/elements/1.1/"><metadata><dc:title>Epub Tale</dc:title></metadata><manifest><item id="a" href="a.xhtml"/><item id="b" href="b.xhtml"/></manifest><spine><itemref idref="a"/><itemref idref="b"/></spine></package>')
p = 'The fox ran across the field and the farmer watched it go. ' * 5
z.writestr('O/a.xhtml', '<html><head><title/></head><body><h2>CHAPTER I</h2><h3>The Fox</h3><p>%s<sup><a href="#n">1</a></sup></p><h2>CHAPTER II</h2><p>%s</p></body></html>' % (p, p))
z.writestr('O/b.xhtml', '<html><head><title>x</title></head><body><h1>The End</h1><div>%s</div><div>Second <i>block</i> here.</div><h2>Notes</h2><p>Small.</p></body></html>' % p)
z.close()`, path.join(dir, 't.epub')]);
let v = await until(await imp('t.epub'), allDone);
eq('epub 章節', v.chapters.map((c) => c.title), ['CHAPTER I: The Fox', 'CHAPTER II', 'The End']);
eq('epub 沒有 <p> 的段落', v.ch[2].lines.slice(-3).map((l) => l.en), ['Second block here.', 'Notes', 'Small.']);
eq('章名有中文', [/^第 1 章　/.test(v.chapters[0].zh_title), v.chapters[1].zh_title], [true, '第 2 章']);
eq('全部翻好、對得上', v.ch.every((c) => c.lines.every((l) => /[一-鿿]/.test(l.zh))), true);

// 真的 PDF
const pp = await (await b.newContext()).newPage();
await pp.setContent(`<style>@page{size:A5;margin:20mm}p{text-indent:2em;margin:0;font:12px/1.5 serif}h2{break-before:page;font-size:20px}</style>${[1, 2].map((n) => `<h2>Chapter ${n}</h2>${'<p>The old man walked slowly along the river bank, and nobody in the village knew where he was going or why. He never told them.</p>'.repeat(18)}`).join('')}`);
await pp.pdf({ path: path.join(dir, 'r.pdf'), preferCSSPageSize: true, displayHeaderFooter: true, headerTemplate: '<div style="font-size:8px;margin-left:20mm">RIVER TALES</div>', footerTemplate: '<div style="font-size:8px;margin-left:60mm" class="pageNumber"></div>' });
v = await until(await imp('r.pdf'), allDone);
eq('PDF 章節和句數', v.chapters.map((c) => [c.title, c.lines]), [['Chapter 1', 36], ['Chapter 2', 36]]);
eq('PDF 沒有混進頁首', v.ch.some((c) => c.lines.some((l) => /RIVER TALES/.test(l.en))), false);

// 翻譯服務被擋：不存警告文字、不用備用翻譯、恢復後自己接著翻；超過 600 字的長句要翻完整
mode = '429'; memory = 0;
const long = 'He walked and walked, ' + 'over the hill and through the wood, '.repeat(24) + 'until he slept.';
const id = await imp('n.txt', `# One\n\nMr. Darcy smiled. Did Darcy speak? He saw Darcy again.\n\n${long}\n\n* * *\n\n# Two\n\n${'He met Darcy at the gate. She was not there. '.repeat(20)}`);
await page.waitForTimeout(1500);
v = await book(id);
eq('被擋時沒有存進奇怪的譯文', [v.ch.some((c) => c.lines.some((l) => l.zh)), memory], [false, 0]);
eq('markdown 標題', v.chapters.map((c) => c.title), ['One', 'Two']);
const c0 = calls; await page.waitForTimeout(3000);
eq('被擋時不會一直連', calls - c0 <= 1, true);
mode = 'ok'; delay = 700;
await page.evaluate((i) => import('./mybooks.js').then((m) => m.translateFirst(i, 2)), id);
await page.evaluate(() => window.dispatchEvent(new Event('online'))); // 網路恢復會立刻再試
await page.waitForTimeout(300);
// 背景正在翻同一章時，自己改一句
await page.evaluate((i) => import('./mybooks.js').then((m) => m.saveLine(i, 2, 1, '我自己翻的')), id);
v = await until(id, (x) => x.chapters[1].done === 1);
eq('正在讀的章先翻', v.chapters[0].done, 0);
eq('同時修改不會被蓋掉', [v.ch[1].lines[1].zh, v.ch[1].lines[1].fixed], ['我自己翻的', true]);
delay = 0;
v = await until(id, allDone);
const ll = v.ch[0].lines.find((l) => l.en.length > 600);
eq('長句沒有被截斷', !!ll && ll.zh.length >= 120, true);
eq('分隔線照原樣', v.ch[0].lines.find((l) => l.en === '* * *').zh, '* * *');

// 人名對照（用畫面操作）
await page.evaluate(() => document.querySelector('[data-setopen]').click()); await page.waitForTimeout(1500);
await page.click('[data-bknames]'); await page.waitForSelector('.bk-name');
const row = page.locator('.bk-name', { hasText: 'Darcy' });
eq('自動帶出機器譯名', await row.locator('[data-nalt]').inputValue(), '達西');
await row.locator('[data-nzh]').fill('達爾西');
if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT });
eq('對照表不超出畫面', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
await page.click('[data-bknamesave]'); await page.waitForFunction(() => /存好了/.test(document.querySelector('#bk-names').textContent));
v = await book(id);
const dz = v.ch.flatMap((c) => c.lines).filter((l) => /Darcy/.test(l.en) && !l.fixed);
eq('整本換成同一個譯名', dz.length > 20 && dz.every((l) => l.zh.includes('達爾西') && !l.zh.includes('達西')), true);

// 讀的時候重翻這一章：打開的中文會自己補上，校正過的保留
await page.evaluate(() => document.querySelector('[data-bkch="2"]').click()); await page.waitForTimeout(800);
await page.evaluate(() => document.querySelector('[data-bkzh]').click()); await page.waitForTimeout(200);
delay = 600;
await page.evaluate(() => document.querySelector('[data-bkredo]').click()); await page.waitForTimeout(300);
const w0 = await page.evaluate(() => document.querySelectorAll('#read-body .rd-zh[data-wait]').length);
await page.waitForFunction(() => !document.querySelector('#read-body .rd-zh[data-wait]'), null, { timeout: 15000 });
v = await book(id);
eq('重翻：畫面自己更新、譯名和校正都保留', [w0 > 0, v.ch[1].lines[0].zh.startsWith('達爾西'), v.ch[1].lines[1].zh], [true, true, '我自己翻的']);
delay = 0;

// 以前匯入的書：壞掉的句子會自動清掉重翻
await page.evaluate((i) => new Promise((ok) => { const r = indexedDB.open('ep-mybooks', 1); r.onsuccess = () => { const t = r.result.transaction(['books', 'ch'], 'readwrite'); const bs = t.objectStore('books'), cs = t.objectStore('ch'); bs.get(i).onsuccess = (e) => { const x = e.target.result; delete x.qc; bs.put(x); }; cs.get(i + '/1').onsuccess = (e) => { const x = e.target.result; x.lines[0].zh = 'MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS'; cs.put(x, i + '/1'); }; t.oncomplete = ok; }; }), id);
await page.reload();
v = await until(id, (x) => x.qc === 2 && allDone(x) && !/MYMEMORY/.test(x.ch[0].lines[0].zh), 25000);
eq('舊書的警告文字會重翻', /[一-鿿]/.test(v.ch[0].lines[0].zh), true);

// 「AI 書籍翻譯」頁匯出的檔案：直接就是中英對照；再匯入一次會更新，自己校正過的留著
const ai = (zh) => JSON.stringify({ format: 'ep-book', src: 'abc', title: 'AI Tale', author: 'X', names: [{ en: 'Bo', zh: '小波', alt: [] }], chapters: [{ title: 'Chapter 1', zh_title: '第 1 章', lines: [{ en: 'Bo ran.', zh }, { en: 'Bo slept.', zh: '小波睡了。', para: true }] }] });
const aid = await imp('ai.json', ai('小波跑了。'));
v = await book(aid);
eq('匯入 AI 翻好的書', [v.chapters[0].done, v.ch[0].lines[0].zh, v.titled], [1, '小波跑了。', true]);
await page.evaluate((i) => import('./mybooks.js').then((m) => m.saveLine(i, 1, 1, '小波睡著了。')), aid);
const aid2 = await imp('ai.json', ai('小波跑走了。'));
v = await book(aid2);
eq('再匯入一次是更新', [aid2 === aid, v.ch[0].lines.map((l) => l.zh)], [true, ['小波跑走了。', '小波睡著了。']]);

// 表格、註腳、頁碼的數字不是章；編號整齊的才是
const rg = await page.evaluate(async () => {
  const { regroup } = await import('./bookfile.js');
  const C = (title, n = 300) => ({ title, zh_title: '', lines: Array.from({ length: Math.max(1, Math.round(n / 10)) }, (_, i) => ({ en: `${title} aa bb cc dd ee ff gg hh ${i}.`, zh: '' })) });
  const go = (...a) => regroup(a, 'BOOK')?.chapters.map((c) => c.title) || 'same';
  return {
    table: go(C('Chapter 1', 1000), C('99', 10), C('28', 10), C('Chapter 2', 900), C('8', 30), C('7', 220), C('Chapter 3'), C('9', 10), C('5', 20)),
    clean: go(C('1'), C('2'), C('3'), C('4')),
    parts: go(C('Part One', 20), C('1'), C('2'), C('3'), C('Part Two', 20), C('1'), C('2')),
    roman: go(C('I'), C('II'), C('III')),
    noisy: go(C('1', 2000), C('44', 10), C('17', 10), C('2', 2000), C('120', 10), C('9', 10), C('3', 2000)),
    none: go(C('12', 10), C('99', 10), C('8', 10)),
    notes: go(C('Chapter 1'), C('Chapter 2'), C('1', 10), C('2', 12), C('3', 9)),
    named: go(C('The Fox'), C('The End')),
  };
});
eq('分章：表格數字併回去', rg.table, ['Chapter 1', 'Chapter 2', 'Chapter 3']);
eq('分章：1 2 3 4 是章', rg.clean, 'same');
eq('分章：每一部從 1 重新開始', rg.parts, 'same');
eq('分章：羅馬數字', rg.roman, 'same');
eq('分章：真的章夾雜數字', rg.noisy, ['1', '2', '3']);
eq('分章：全是雜的數字', rg.none, ['BOOK']);
eq('分章：書末註腳', rg.notes, ['Chapter 1', 'Chapter 2']);
eq('分章：普通章名不動', rg.named, 'same');

// 以前匯入、已經分錯的書：打開 App 自動併好；翻譯、校正、讀到哪裡、看過的都對得上
await page.evaluate(() => new Promise((ok) => { const r = indexedDB.open('ep-mybooks', 1); r.onsuccess = () => { const t = r.result.transaction(['books', 'ch'], 'readwrite'); const chs = [['CHAPTER I', 450], ['99', 3], ['28', 2], ['CHAPTER II', 5], ['8', 4]].flatMap(([title, n]) => { const L = Array.from({ length: n }, (_, i) => ({ en: `${title} line ${i}.`, zh: `第${i}句中文`, ...(title === '28' && i === 1 ? { fixed: true, zh: '我校正的' } : {}) })); return n > 400 ? [[`${title}（1）`, L.slice(0, 400)], [`${title}（2）`, L.slice(400)]] : [[title, L]]; });
  chs.forEach(([title, lines], i) => t.objectStore('ch').put({ title, zh_title: '', lines }, `my-old1/${i + 1}`)); t.objectStore('books').put({ id: 'my-old1', my: true, qc: 2, titled: true, added: 1, title: 'OLD', zh: 'OLD', author: 'x', desc: '', kind: '我上傳的書', chapters: chs.map(([title, lines], i) => ({ n: i + 1, title, zh_title: '', words: 9, lines: lines.length, done: 1 })) }); t.oncomplete = () => { r.result.close(); localStorage.setItem('ep-books', JSON.stringify({ 'my-old1': { ch: 4, line: 1 } })); localStorage.setItem('ep-seen', JSON.stringify({ 'bk:my-old1:1': 5, 'bk:my-old1:2': 6, 'bk:my-old1:3': 7, 'bk:my-old1:5': 9 })); ok(); }; }; }));
await page.reload(); await page.waitForTimeout(1500);
v = await book('my-old1');
eq('舊書自動併章', v.chapters.map((c) => [c.title, c.lines]), [['CHAPTER I（1）', 400], ['CHAPTER I（2）', 57], ['CHAPTER II', 10]]);
const at = await page.evaluate(() => ({ p: JSON.parse(localStorage.getItem('ep-books'))['my-old1'], s: Object.keys(JSON.parse(localStorage.getItem('ep-seen'))).sort() }));
eq('讀到的那一句還在', v.ch[at.p.ch - 1].lines[at.p.line].en, '28 line 1.');
eq('校正保留', v.ch[at.p.ch - 1].lines[at.p.line].zh, '我校正的');
eq('每一句都還在', v.ch.flatMap((c) => c.lines).filter((l) => / line /.test(l.en)).length, 464);
eq('看過的記號', at.s, ['bk:my-old1:1']);
await page.reload(); await page.waitForTimeout(1200); eq('不會重複整理', (await book('my-old1')).chapters.length, 3);

// 重複匯入：同一本不再多一份；以前已經重複的，按一下合併，翻譯、校正、位置都保留
const dupTxt = '# One\n\nThe grey cat sat by the door. It looked at the rain.\n\n# Two\n\nNobody came home that night. The cat slept alone.';
const k1 = await imp('dup.txt', dupTxt), nb = () => page.evaluate(() => import('./mybooks.js').then((m) => m.listMy()).then((l) => l.length)), n1 = await nb();
await until(k1, allDone);
const k2 = await imp('other name.txt', dupTxt);
eq('同一本不會再多一份', [k2 === k1, await nb(), /已經匯入過/.test(await page.evaluate(() => document.querySelector('#set-imp-msg').textContent))], [true, n1, true]);
await page.evaluate((id) => new Promise((ok) => { const r = indexedDB.open('ep-mybooks', 1); r.onsuccess = () => { const t = r.result.transaction(['books', 'ch'], 'readwrite'), B = t.objectStore('books'), C = t.objectStore('ch'); B.get(id).onsuccess = (e) => { const x = e.target.result; delete x.sig; B.put(x); B.put({ ...x, id: 'my-twin', renamed: true, title: '灰貓', zh: '灰貓', added: 5 }); }; for (const n of [1, 2]) C.get(`${id}/${n}`).onsuccess = (e) => { const d = e.target.result; if (n === 1) { const m = structuredClone(d); m.lines[0].zh = ''; C.put(m, `${id}/1`); } if (n === 2) { d.lines[1].zh = '貓自己睡了。'; d.lines[1].fixed = true; } C.put(d, `my-twin/${n}`); }; t.oncomplete = () => { r.result.close(); localStorage.setItem('ep-books', JSON.stringify({ [id]: { ch: 2, line: 1, t: 9 } })); localStorage.setItem('ep-bk-fav', '["my-twin"]'); localStorage.setItem('ep-seen', JSON.stringify({ 'bk:my-twin:1': 3 })); ok(); }; }; }), k1);
await page.reload(); await page.waitForTimeout(2000);
await page.evaluate(() => { document.querySelector('button[data-tab=read]').click(); document.querySelector('[data-rf="books"]').click(); }); await page.waitForSelector('[data-bkmerge]');
if (process.env.SHOT2) await page.screenshot({ path: process.env.SHOT2 });
eq('書單提醒重複', await nb(), n1 + 1);
await page.click('[data-bkmerge]'); await page.waitForFunction(() => !document.querySelector('[data-bkmerge]'), null, { timeout: 8000 });
v = await book(k1);
eq('合併成一本，留正在讀的', [await nb(), await book('my-twin'), v.zh], [n1, undefined, '灰貓']);
eq('翻譯補上、校正保留', [/[一-鿿]/.test(v.ch[0].lines[0].zh), v.ch[1].lines[1].zh, v.ch[1].lines[1].fixed], [true, '貓自己睡了。', true]);
eq('位置、書架、看過的章', await page.evaluate((id) => [JSON.parse(localStorage.getItem('ep-books'))[id].ch, JSON.parse(localStorage.getItem('ep-bk-fav')).join() === id, !!JSON.parse(localStorage.getItem('ep-seen'))[`bk:${id}:1`]], k1), [2, true, true]);

// 翻到一半刪掉，不會又跑回來
delay = 800;
const del = await imp('d.txt', 'She went home. '.repeat(200));
await page.waitForTimeout(300);
await page.evaluate((i) => import('./mybooks.js').then((m) => m.deleteMy(i)), del);
await page.waitForTimeout(2500);
eq('刪掉的書不會又出現', await book(del), undefined);
eq('沒有程式錯誤', errs, []);
console.log(bad ? `NG：${bad} 項` : 'OK');
await b.close(); server.close(); fs.rmSync(dir, { recursive: true, force: true });
process.exit(bad ? 1 : 0);
