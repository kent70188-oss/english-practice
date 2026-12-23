// 備份連匯入的書一起存：備份檔、雲端（模擬 GitHub）、還原不蓋掉現有的。用法：EP_WEB=<手機版> node tests/_bkbooks.mjs
import { chromium } from 'playwright'; import http from 'http'; import fs from 'fs'; import path from 'path'; import os from 'os';
const root = process.env.EP_WEB, T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' }, tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'bkb-'));
const sv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), p = path.join(root, u.endsWith('/') ? u + 'index.html' : u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); }); await new Promise((r) => sv.listen(0, r));
const b = await chromium.launch(), bad = [], ck = (n, ok, x = '') => { console.log(ok ? '✓' : '✗', n, JSON.stringify(x)); ok || bad.push(n); };
const gh = {}; let puts = [];
const J = (r, o, s = 200) => r.fulfill({ status: s, contentType: 'application/json', body: JSON.stringify(o) });
async function phone() {
  const c = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, serviceWorkers: 'block' });
  await c.route(/^https?:\/\/(?!localhost)/, (r) => { const q = r.request(), u = decodeURIComponent(new URL(q.url()).pathname); if (!/api\.github\.com/.test(q.url())) return r.abort(); const m = u.match(/^\/repos\/me\/bk\/contents\/(\w+)(?:\/(.+))?$/);
    if (u === '/repos/me/bk') return J(r, { private: true, permissions: { push: true } }); const k = m && `${m[1]}/${m[2]}`;
    if (!m[2]) { const l = Object.keys(gh).filter((x) => x.startsWith(m[1] + '/')).map((x) => ({ type: 'file', name: x.split('/')[1], sha: gh[x].sha, size: 1 })); return J(r, l, l.length ? 200 : 404); }
    if (q.method() === 'PUT') { const d = JSON.parse(q.postData()); if (gh[k] && gh[k].sha !== d.sha) return J(r, {}, 409); gh[k] = { t: Buffer.from(d.content, 'base64').toString(), sha: 's' + Math.random() }; puts.push(k); return J(r, {}, 201); }
    return !gh[k] ? J(r, {}, 404) : q.headers().accept.includes('raw') ? r.fulfill({ status: 200, body: gh[k].t }) : J(r, { sha: gh[k].sha }); });
  await c.addInitScript(() => { localStorage.setItem('ep-off-auto', '0'); navigator.canShare = () => false; });
  const p = await c.newPage(); p.alerts = []; p.on('dialog', (d) => { p.alerts.push(d.message()); d.accept(); }); p.on('pageerror', (e) => bad.push(e.message)); await p.goto(`http://localhost:${sv.address().port}/`, { waitUntil: 'commit' }); await p.waitForTimeout(2500); await p.evaluate(() => document.querySelector('button[data-tab=settings]').click()); await p.waitForSelector('#bk-out', { state: 'attached' }); return p;
}
const dump = (p) => p.evaluate(async () => (await (await import('./mybooks.js')).dumpBooks()).map((x) => [x.b.id, x.b.zh, x.ch.map((c) => c.lines.map((l) => [l.en, l.zh, !!l.fixed]))]));
const A = await phone(), f1 = path.join(tmp, 'fox.txt'), f2 = path.join(tmp, 'cat.txt'); fs.writeFileSync(f1, 'Chapter 1\n\nThe fox ran.\n\nChapter 2\n\nIt slept.'); fs.writeFileSync(f2, 'A cat sat here.');
await A.setInputFiles('#set-bkfile', [f1, f2]); await A.waitForFunction(() => document.querySelectorAll('.set-imp-row').length === 2);
await A.evaluate(async () => { const m = await import('./mybooks.js'), b = (await m.listMy()).find((x) => x.title === 'fox'); await m.saveLine(b.id, 1, 0, '狐狸跑了。'); await m.renameMy(b.id, '狐狸的書', '安'); localStorage.setItem('ep-books', JSON.stringify({ [b.id]: { ch: 2, line: 0, t: 5 } })); });
const a1 = await dump(A), fox = a1.find((x) => x[1] === '狐狸的書');
// 備份檔 → 另一支手機
const [dl] = await Promise.all([A.waitForEvent('download'), A.evaluate(() => document.querySelector('#bk-out').click())]), bf = path.join(tmp, 'b.json'); await dl.saveAs(bf); ck('備份檔有兩本書', JSON.parse(fs.readFileSync(bf)).books?.length === 2);
const B = await phone(), nav = (p) => p.waitForEvent('load', { timeout: 10000 }); await Promise.all([nav(B), B.setInputFiles('#bk-in', bf)]); await B.waitForTimeout(2000);
ck('新手機還原：書、校正、書名都一樣', JSON.stringify(await dump(B)) === JSON.stringify(a1), B.alerts.at(-1)); ck('讀到哪裡也在', await B.evaluate((i) => JSON.parse(localStorage.getItem('ep-books'))[i]?.ch, fox[0]) === 2);
// 舊備份不蓋掉後來改的；後來才匯入的書和位置不會不見
await A.evaluate(async (i) => { const m = await import('./mybooks.js'); await m.saveLine(i, 1, 0, '那隻狐狸跑走了。'); }, fox[0]); const f3 = path.join(tmp, 'dog.txt'); fs.writeFileSync(f3, 'A dog barked twice.'); await A.setInputFiles('#set-bkfile', f3); await A.waitForTimeout(800); await A.evaluate(async () => { const m = await import('./mybooks.js'), i = (await m.listMy()).find((x) => x.title === 'dog').id, p = JSON.parse(localStorage.getItem('ep-books')); p[i] = { ch: 1, line: 0, t: 9 }; localStorage.setItem('ep-books', JSON.stringify(p)); });
await Promise.all([nav(A), A.setInputFiles('#bk-in', bf)]); await A.waitForTimeout(2000); const a2 = await dump(A); ck('舊備份不蓋掉新的校正、新書還在', a2.length === 3 && a2.find((x) => x[0] === fox[0])[2][0][0][1] === '那隻狐狸跑走了。', a2.length); ck('新書讀到哪裡還在', await A.evaluate(() => Object.keys(JSON.parse(localStorage.getItem('ep-books'))).length) === 2);
// 雲端
const up = async (p, act) => { await p.evaluate((a) => document.querySelector(`[data-cloud=${a}]`).click(), act); await p.waitForTimeout(1800); };
await A.evaluate(() => document.querySelector('button[data-tab=settings]').click()); await A.fill('#cloud-repo', 'me/bk'); await A.fill('#cloud-token', 't'); await up(A, 'save'); ck('雲端：每本一個檔', puts.filter((x) => /^books/.test(x)).length === 3 && puts.length === 4, puts); const day = gh[puts.find((x) => /^backups/.test(x))].t; ck('每天那份不含書的內容', !/fox ran/.test(day) && JSON.parse(day).bookIds.length === 3);
puts = []; await up(A, 'up'); ck('沒變的書不重傳', puts.length === 1, puts); puts = []; await A.evaluate(async (i) => { const m = await import('./mybooks.js'); await m.saveLine(i, 2, 0, '牠睡了。'); }, fox[0]); await up(A, 'up'); ck('改過的那本才重傳', puts.filter((x) => /^books/.test(x)).join() === `books/${fox[0]}.json`, puts);
const C = await phone(); await C.evaluate(() => localStorage.setItem('gh-backup', JSON.stringify({ repo: 'me/bk', token: 't', last: Date.now() }))); await C.reload(); await C.waitForTimeout(2500); await C.evaluate(() => document.querySelector('button[data-tab=settings]').click()); await up(C, 'list'); await Promise.all([nav(C), C.evaluate(() => document.querySelector('.cloud-item').click())]); await C.waitForTimeout(2000); ck('從雲端還原到新手機', JSON.stringify(await dump(C)) === JSON.stringify(await dump(A)), C.alerts.at(-1));
console.log(bad.length ? '有問題 ' + bad : 'OK'); await b.close(); sv.close(); fs.rmSync(tmp, { recursive: true, force: true }); process.exit(bad.length ? 1 : 0);
