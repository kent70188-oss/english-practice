// 備份還原存不下時要整個退回；網路很慢時先用手機裡存過的資料
// 用法：EP_WEB=<建好的手機版> node tests/_safety.mjs
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
let hang = false;
const server = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]), p = path.join(root, u.endsWith('/') ? u + 'index.html' : u);
  if (hang && u.includes('/data/')) return; // 一直不回
  if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.writeHead(404).end();
  r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r);
});
await new Promise((r) => server.listen(0, r));
const at = `http://localhost:${server.address().port}/`;
let bad = 0; const ok = (n, v, more = '') => { if (!v) bad++; console.log(v ? '✓' : '✗', n, v ? '' : more); };
const b = await chromium.launch();
{ // 備份
  const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: 'block' })).newPage();
  const said = []; page.on('dialog', (d) => { said.push(d.message()); d.accept(); });
  await page.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
  await page.goto(at); await page.waitForTimeout(1500);
  await page.evaluate(() => { localStorage.setItem('ep-test', '原本的'); document.querySelector('[data-tab="settings"]').click(); });
  await page.waitForTimeout(700);
  const file = (ls) => ({ name: 'b.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify({ app: 'english-practice', version: 1, at: new Date().toISOString(), ls, files: [] })) });
  const input = page.locator('#bk-row input[type=file], #bk-file').first();
  await input.setInputFiles(file({ 'ep-test': '新的', 'ep-big': 'x'.repeat(6e6) })); await page.waitForTimeout(800);
  ok('存不下：退回原本的紀錄', (await page.evaluate(() => [localStorage.getItem('ep-test'), localStorage.getItem('ep-big')])).join() === '原本的,', said.join('｜'));
  ok('存不下：有告訴使用者', /空間不夠/.test(said.at(-1) || ''), said.join('｜'));
  await input.setInputFiles(file({ 'ep-test': '新的' })); await page.waitForTimeout(1800);
  ok('正常還原', (await page.evaluate(() => localStorage.getItem('ep-test'))) === '新的', said.join('｜'));
}
{ // 慢網路
  const page = await (await b.newContext()).newPage();
  await page.goto(at); await page.evaluate(() => navigator.serviceWorker.ready); await page.waitForTimeout(1000); await page.reload(); await page.waitForTimeout(1000);
  const get = () => page.evaluate(async () => { const t = Date.now(); const r = await fetch('data/catalog.json').then((x) => x.text()); return [r.length, Date.now() - t]; });
  const [n] = await get(); await page.waitForTimeout(300); hang = true;
  const [m, ms] = await get();
  // 12/25 密碼鎖版的 sw 把 catalog.json 算進 App 檔案（NAMES），網站沒回應時 0.4 秒內就用存過的，不用等 5 秒
  ok('網站沒回應：用存過的（不超過 9 秒）', m === n && ms < 9000, `${m} ${ms}`);
}
await b.close(); server.closeAllConnections(); server.close(); console.log(bad ? `✗ ${bad}` : 'OK'); process.exit(bad ? 1 : 0);
