// 「AI 書籍翻譯」頁（tools/ai_book/）：用假的 Claude 和假的資料庫走一遍；再把匯出的檔案匯入 App
// 用法：[EP_WEB=<建好的手機版>] node tests/_aibook.mjs [截圖資料夾]
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import os from 'os'; import path from 'path'; import { fileURLToPath } from 'url';
const desk = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), web = process.env.EP_WEB, shots = process.argv[2];
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((q, r) => {
  let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html';
  const p = u.startsWith('/ai/') ? (u === '/ai/bookfile.js' ? path.join(desk, 'renderer/bookfile.js') : path.join(desk, 'tools/ai_book', u.slice(4))) : web && path.join(web, u);
  if (!p || !fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end();
  r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r);
});
await new Promise((r) => server.listen(0, r));
const at = `http://localhost:${server.address().port}`;
let bad = 0;
const eq = (n, got, want) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) bad++; console.log(ok ? '✓' : '✗', n, ok ? '' : `\n  得到 ${JSON.stringify(got)}\n  應該 ${JSON.stringify(want)}`); };
const b = await chromium.launch(), ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, serviceWorkers: 'block' });
await ctx.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
const page = await ctx.newPage(), errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
// 假的 claude：資料庫放在 sessionStorage（重新整理還在），規則和正式的一樣嚴格
await page.addInitScript(() => {
  if (!location.pathname.startsWith('/ai/')) return;
  const M = (window.MOCK = { calls: [], mode: 'ok', saved: null });
  const key = 'mockdb', all = () => JSON.parse(sessionStorage.getItem(key) || '{}'), keep = (o) => sessionStorage.setItem(key, JSON.stringify(o));
  const seg = (p, n) => { if (p.split('/').length % 2 !== n || p.split('/').some((s) => !/^[\w\-.~:@+]+$/.test(s))) throw new TypeError('path ' + p); };
  const snap = (p) => { const v = all()[p]; return { id: p.split('/').pop(), exists: v !== undefined, data: () => v, metadata: {} }; };
  const db = {
    doc: (p) => (seg(p, 0), { get: async () => snap(p), set: async (v) => { if (JSON.stringify(v).length > 250000) throw { code: 'invalid_argument' }; const o = all(); o[p] = v; keep(o); }, delete: async () => { const o = all(); delete o[p]; keep(o); } }),
    collection: (p) => (seg(p, 1), { get: async () => ({ docs: Object.keys(all()).filter((k) => k.startsWith(p + '/') && !k.slice(p.length + 1).includes('/')).map(snap) }) }),
  };
  const sample = async () => ({ text: 'x', truncated: false });
  sample.json = async (input, o) => {
    const t = typeof input === 'string' ? input : input.map((x) => x.content).join('\n---\n');
    M.calls.push(t);
    await new Promise((r, no) => { setTimeout(r, M.delay || 5); o?.signal?.addEventListener('abort', () => no({ code: 'cancelled' })); });
    if (M.refuse && t.includes(M.refuse)) throw { code: 'refused' };
    if (M.mode === 'limit' || (M.limitAfter && M.calls.length > M.limitAfter)) throw { code: 'rate_limited', reason: 'usage_limit' };
    if (/審稿編輯/.test(t)) return { fix: [{ i: 2, zh: '小波跑得很快，<b>校對過</b>。' }], unsure: [{ i: 3, why: '這裡的 it 可能指狗' }] };
    if (/正在跟讀者討論/.test(t)) return { answer: '你說得對，這是慣用語。', zh: '我在開你玩笑。', rule: '慣用語翻意思', name: { en: 'Bo', zh: '阿寶' } };
    const ids = [...t.split('要翻的句子')[1].matchAll(/^(\d+)\. (.*)$/gm)];
    const out = ids.map(([, i, en]) => ({ i: +i, zh: (/\bBo\b/.test(en) ? '小波' : '他們') + '這一句翻譯好了，內容完整。' }));
    if (M.mode === 'miss') { M.mode = 'ok'; out.splice(1, 1); }
    return { t: out, names: [{ en: 'Bo', zh: '小波' }, { en: 'Nobody', zh: '不存在' }], title: '一條狗' };
  };
  window.claude = { use: async (n) => ({ sample, db, user: { id: async () => 'u1' }, downloads: { save: async (x) => ((M.saved = x), { status: 'saved' }) } })[n] };
});
const shot = async (n) => { if (!shots) return; fs.mkdirSync(shots, { recursive: true }); for (const t of ['light', 'dark']) { await page.emulateMedia({ colorScheme: t }); await page.screenshot({ path: `${shots}/${n}-${t}.png` }); } };
const wide = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
const idle = () => page.waitForFunction(() => document.querySelector('#stop').hidden && !document.querySelector('#read').hidden && document.querySelector('.s'));
const zh = (i) => page.locator(`#s${i} .z`).textContent();
await page.goto(at + '/ai/'); await page.waitForFunction(() => !document.querySelector('#file').disabled);
await shot('home');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'aibook-'));
const txt = path.join(dir, 'dog.txt');
fs.writeFileSync(txt, `Title: My Dog\nAuthor: A. Writer\n\nCHAPTER I: A DOG\n\nThere was a dog called Bo. Bo ran very fast. I saw it. "I am pulling your leg," he said.\n\n${'They went to the river with Bo and sat there. '.repeat(50)}\n\nCHAPTER II\n\n${'They came home late again. '.repeat(5)}<img src=x onerror=alert(1)> ended it.\n`);
await page.setInputFiles('#file', txt); await idle();
eq('匯入：章節', await page.locator('#ch option').allTextContents(), ['CHAPTER I: A DOG', 'CHAPTER II']);
eq('匯入：句數', await page.locator('.s').count(), 54);
await page.evaluate(() => (MOCK.mode = 'miss'));
await page.click('#go'); await page.waitForTimeout(100); await idle();
eq('整章翻好、漏掉的有補', await page.locator('.s.has').count(), 54);
eq('校對的修改有套用、不會變成標籤', await zh(1), '小波跑得很快，<b>校對過</b>。');
eq('不確定的句子有標出來', await page.locator('#s2').getAttribute('class'), 's has odd');
eq('章名', await page.locator('#chh').innerText(), '第 1 章　一條狗\nCHAPTER I: A DOG');
const c0 = await page.evaluate(() => MOCK.calls);
eq('第二批帶著固定譯名和前文', [/Bo = 小波/.test(c0.at(-1)), /前文（已經翻好/.test(c0.at(-1)), /不存在/.test(c0.at(-1))], [true, true, false]);
await shot('read'); eq('手機不超出畫面', await wide(), true);
// 提出問題
await page.click('#s3'); await page.click('#kinds label:nth-child(1)'); await page.fill('#q-text', '這是開玩笑吧'); await page.click('#q-send');
await page.waitForSelector('[data-take]'); await shot('ask');
eq('Claude 看得到問題和上下文', await page.evaluate(() => [/意思不對。這是開玩笑吧/.test(MOCK.calls.at(-1)), /【這一句】"I am pulling/.test(MOCK.calls.at(-1))]), [true, true]);
await page.check('[data-rule]'); await page.click('[data-take]'); await page.waitForTimeout(300);
eq('採用新譯文', await zh(3), '我在開你玩笑。');
await page.click('#q-undo'); await page.waitForTimeout(100);
eq('可以換回上一版', await zh(3), '他們這一句翻譯好了，內容完整。');
await page.click('#q-edit'); await page.fill('#e-text', '「我在逗你啦。」他說。'); await page.click('#e-save'); await page.waitForTimeout(100);
eq('自己改', await zh(3), '「我在逗你啦。」他說。');
await page.click('#ask [data-close]');
// 用量到上限：停下來、不會一直試
await page.selectOption('#ch', '2'); await page.waitForTimeout(100);
await page.evaluate(() => { MOCK.mode = 'limit'; MOCK.calls = []; });
await page.click('#go'); await page.waitForTimeout(300); await idle();
eq('用量到上限只問一次、說清楚', [await page.evaluate(() => MOCK.calls.length), /用量到上限/.test(await page.locator('#say').innerText())], [1, true]);
eq('規則會用在後面的翻譯', await page.evaluate(() => /慣用語翻意思/.test(MOCK.calls[0])), true);
await page.evaluate(() => { MOCK.mode = 'ok'; MOCK.delay = 3000; });
await page.click('#go'); await page.waitForTimeout(100); await page.click('#stop'); await page.waitForTimeout(200);
eq('停止', [await page.locator('#stop').isHidden(), await page.locator('.s.has').count()], [true, 0]);
await page.evaluate(() => { MOCK.delay = 5; });
// 人名設定：整本一起換
await page.click('#more'); await shot('settings'); eq('設定不超出畫面', await wide(), true);
eq('只收原文真的有的名字', await page.locator('.name').count(), 1);
await page.locator('.name input').nth(1).fill('波波'); await page.click('#o-save'); await page.waitForTimeout(400);
await page.selectOption('#ch', '1'); await page.waitForTimeout(200);
eq('改譯名：別章也換了', await zh(1), '波波跑得很快，<b>校對過</b>。');
await page.reload(); await page.waitForSelector('.book'); await shot('shelf');
eq('重新整理還在', await page.locator('.book').innerText().then((t) => /My Dog[\s\S]*2 章/.test(t)), true);
await page.click('[data-open]'); await idle();
eq('自己改的還在', await zh(3), '「我在逗你啦。」他說。');
await page.click('#more'); await page.click('#o-export'); await page.waitForFunction(() => MOCK.saved);
const out = await page.evaluate(() => MOCK.saved), j = JSON.parse(out.data);
eq('匯出', [out.filename, j.format, j.chapters.length, j.chapters[0].lines[3].fixed, j.names[0].zh], ['My Dog.epbook.json', 'ep-book', 2, true, '波波']);
await page.click('#opt [data-close]'); await page.click('#back'); await page.click('[data-del]'); await page.click('#y-ok'); await page.waitForTimeout(400);
eq('刪除：書和內容都清掉', await page.evaluate(() => sessionStorage.getItem('mockdb')), '{}');
// 匯出的檔案匯回這個頁面
const f = path.join(dir, out.filename); fs.writeFileSync(f, out.data);
await page.setInputFiles('#file', f); await idle();
eq('匯回來：譯文和校正都在', [await zh(3), await page.locator('#s3').getAttribute('class')], ['「我在逗你啦。」他說。', 's has fixed']);
if (web) { // 匯入 App
  const app = await ctx.newPage(); app.on('pageerror', (e) => errs.push('App ' + e.message)); await app.goto(at + '/'); await app.waitForTimeout(2000);
  const r = await app.evaluate(async ([name, data]) => { const m = await import('./mybooks.js'); const id = await m.importFile(new File([data], name)); const c = await m.getMyChapter(id, 1); const e = JSON.parse(await (await m.exportBook(id)).text()); return [c.lines[3].zh, !!c.lines[3].fixed, e.src, e.chapters[0].lines.length]; }, [out.filename, out.data]);
  eq('App 匯入、再匯出', r, ['「我在逗你啦。」他說。', true, j.src, 54]);
}
// 一次多本：壞的不影響其他本；全部接著翻；Claude 不願意翻的那本跳過；用量到上限全部停
await page.click('#back'); await page.click('[data-del]'); await page.click('#y-ok'); await page.waitForTimeout(300);
const many = ['one', 'two', 'three'].map((n) => { const p = path.join(dir, `${n}.txt`); fs.writeFileSync(p, `CHAPTER I\n\nBook ${n} starts now. It is ${n}.\n\nCHAPTER II\n\nIt ends here at ${n}.\n`); return p; }), broken = path.join(dir, 'bad.xyz'); fs.writeFileSync(broken, 'x');
await page.evaluate(() => { MOCK.mode = 'ok'; MOCK.calls = []; MOCK.refuse = 'Book two'; });
await page.setInputFiles('#file', [many[0], broken, many[1], many[2]]); await page.waitForFunction(() => document.querySelectorAll('.book').length === 3 && !document.querySelector('#file').disabled);
eq('一次匯入多本、停在書單', [/匯入了 3 本.*bad\.xyz/.test(await page.locator('#note').innerText()), await page.locator('#home').isVisible(), await page.locator('#allbooks').innerText()], [true, true, '3 本還沒翻完，全部接著翻']); await shot('many'); eq('書單不超出畫面', await wide(), true);
await page.click('#allbooks'); await page.click('#y-ok'); await page.waitForFunction(() => document.querySelector('#q-say').textContent, null, { timeout: 15000 });
eq('全部接著翻、跳過不能翻的', [await page.locator('#q-say').innerText(), await page.evaluate(() => [...document.querySelectorAll('.book')].filter((x) => /100%/.test(x.innerText)).length)], ['翻完 2 本。 「two」有一段 Claude 不願意處理，先跳過。', 2]);
await page.evaluate(() => { MOCK.saved = null; }); await page.locator('.book', { hasText: 'three' }).locator('[data-out]').click(); await page.waitForFunction(() => MOCK.saved); eq('書單上直接匯出', await page.evaluate(() => [MOCK.saved.filename, JSON.parse(MOCK.saved.data).chapters.length]), ['three.epbook.json', 2]);
await page.evaluate(() => { MOCK.refuse = ''; MOCK.calls = []; MOCK.limitAfter = 1; }); await page.setInputFiles('#file', [many[0], many[2]]); await page.waitForFunction(() => document.querySelectorAll('.book').length === 5 && !document.querySelector('#file').disabled); await page.click('#allbooks'); await page.click('#y-ok'); await page.waitForFunction(() => /用量到上限/.test(document.querySelector('#q-say').textContent), null, { timeout: 8000 });
eq('用量到上限：全部停下、不再試', await page.evaluate(() => MOCK.calls.length), 2);
await page.evaluate(() => { MOCK.limitAfter = 0; MOCK.delay = 1500; MOCK.calls = []; }); await page.click('#allbooks'); await page.click('#y-ok'); await page.waitForTimeout(500); await page.click('#stop'); await page.waitForFunction(() => /停下來了/.test(document.querySelector('#q-say').textContent), null, { timeout: 5000 }); eq('按停止就停', await page.evaluate(() => MOCK.calls.length), 1);
eq('沒有程式錯誤', errs, []);
await b.close(); server.close(); console.log(bad ? `✗ ${bad} 項不對` : 'OK'); process.exit(bad ? 1 : 0);
