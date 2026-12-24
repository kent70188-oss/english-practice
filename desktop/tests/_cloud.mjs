// 雲端備份（模擬 GitHub）：連線、備份、清單、還原、公開倉庫要擋
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8899, r));
const files = {}; let isPrivate = true; const log = [];
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
await ctx.route('https://api.github.com/**', async (route) => {
  const req = route.request(); const u = new URL(req.url()); const m = req.method();
  const auth = req.headers()['authorization'];
  if (auth !== 'Bearer github_pat_TEST') return route.fulfill({ status: 401, body: '{}' });
  const p = decodeURIComponent(u.pathname);
  log.push(`${m} ${p}`);
  if (p === '/user') return route.fulfill({ status: 200, contentType: 'application/json', body: '{"login":"me"}' });
  if (p === '/repos/me/backup') return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ private: isPrivate, permissions: { push: true } }) });
  if (p === '/repos/me/backup/contents/backups') { const l = Object.entries(files).map(([name, v]) => ({ type: 'file', name, sha: v.sha, size: v.content.length })); return route.fulfill({ status: l.length ? 200 : 404, contentType: 'application/json', body: JSON.stringify(l.length ? l : { message: 'Not Found' }) }); }
  const mm = p.match(/^\/repos\/me\/backup\/contents\/backups\/(.+)$/);
  if (mm) {
    const name = mm[1];
    if (m === 'GET') { if (!files[name]) return route.fulfill({ status: 404, body: '{}' }); return req.headers()['accept'].includes('raw') ? route.fulfill({ status: 200, body: Buffer.from(files[name].content, 'base64').toString('utf8') }) : route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ sha: files[name].sha }) }); }
    if (m === 'PUT') { const bd = JSON.parse(req.postData()); if (files[name] && bd.sha !== files[name].sha) return route.fulfill({ status: 409, body: '{}' }); files[name] = { content: bd.content, sha: 'sha' + Math.random() }; return route.fulfill({ status: 201, contentType: 'application/json', body: '{}' }); }
  }
  route.fulfill({ status: 404, body: '{}' });
});
const page = await ctx.newPage();
page.on('pageerror', (e) => console.log('ERR', e.message));
page.on('dialog', (d) => d.accept());
await page.addInitScript(() => { if (!localStorage.getItem('ep-history')) localStorage.setItem('ep-history', JSON.stringify([{ date: '2026-12-01', score: 77 }])); });
await page.goto('http://localhost:8899/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="settings"]').click()); await page.waitForTimeout(1000);
// 公開倉庫要擋
isPrivate = false;
await page.fill('#cloud-repo', 'https://github.com/me/backup'); await page.fill('#cloud-token', 'github_pat_TEST');
await page.evaluate(() => document.querySelector('[data-cloud="save"]').click()); await page.waitForTimeout(1200);
console.log('公開倉庫：', await page.evaluate(() => document.querySelector('.cloud-msg').textContent));
// 錯的權杖
isPrivate = true;
await page.fill('#cloud-token', 'wrong'); await page.evaluate(() => document.querySelector('[data-cloud="save"]').click()); await page.waitForTimeout(1200);
console.log('錯的權杖：', await page.evaluate(() => document.querySelector('.cloud-msg').textContent));
const look = await page.evaluate(() => { const m = document.querySelector('.cloud-msg'), r = m.getBoundingClientRect(); return [getComputedStyle(m).color, getComputedStyle(m).fontSize, r.top > 0 && r.bottom < innerHeight]; }); console.log('錯誤訊息看得到：', look.join());
await page.screenshot({ path: '/tmp/cloud0.png' });
// 正確（只填倉庫名稱，帳號自己查）
await page.fill('#cloud-repo', 'backup');
await page.fill('#cloud-token', 'github_pat_TEST'); await page.evaluate(() => document.querySelector('[data-cloud="save"]').click()); await page.waitForTimeout(2000);
console.log('連線後：', await page.evaluate(() => document.querySelector('.cloud-bk p').innerText), '｜雲端檔案', Object.keys(files));
await page.screenshot({ path: '/tmp/cloud.png' });
// 改掉本機紀錄，再從雲端還原
await page.evaluate(() => localStorage.setItem('ep-history', '[]'));
await page.evaluate(() => document.querySelector('[data-cloud="list"]').click()); await page.waitForTimeout(1200);
console.log('清單：', await page.evaluate(() => [...document.querySelectorAll('.cloud-item')].map((x) => x.innerText.replace(/\n/g, ' '))));
await Promise.all([page.waitForNavigation({ timeout: 8000 }).catch(() => {}), page.evaluate(() => document.querySelector('.cloud-item').click())]);
await page.waitForTimeout(2000);
console.log('還原後成績：', await page.evaluate(() => JSON.parse(localStorage.getItem('ep-history') || '[]')), '｜權杖有沒有進備份：', Buffer ? '' : '', JSON.stringify(Object.values(files).map((f) => Buffer.from(f.content, 'base64').toString('utf8').includes('github_pat_TEST'))));
await b.close(); server.close();
