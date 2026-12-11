// 聽力：VOA 節目按播放後，播放器的播放鍵要點得到（不能被別的東西蓋住），而且真的會播
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8877, r));
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
await ctx.route(/\.(mp3|mp4|m4a)(\?|$)/, (r) => r.request().url().startsWith('http://localhost') ? r.continue() : r.fulfill({ status: 200, contentType: 'audio/mp4', body: fs.readFileSync('/tmp/test70.mp4') }));
await ctx.route(/translate\.googleapis|mymemory|dictionaryapi/, (r) => r.fulfill({ status: 200, contentType: 'text/plain', body: '' }));
// 模擬「上次聽到快結束」（使用者回報 27:42／29:57 那兩集按播放沒反應）
const pod = JSON.parse(fs.readFileSync('/home/claude/english-practice/data/podcast/voa-podcast.json', 'utf8'));
const silent = JSON.parse(fs.readFileSync('/home/claude/english-practice/data/podcast/silent.json', 'utf8')).silent || [];
const live = pod.episodes.filter((e) => !silent.includes(e.audio));
const a0 = live[0].audio, a1 = live[1].audio;
await ctx.addInitScript(([a0, a1]) => { if (!localStorage.getItem('ep-kv-listen')) localStorage.setItem('ep-kv-listen', JSON.stringify({ eps: { [a0]: { t: 1651, dur: 1797, done: false, at: Date.now(), title: 'x' }, [a1]: { t: 300, dur: 1797, done: false, at: Date.now(), title: 'y' } }, last: a0 })); }, [a0, a1]);
const page = await ctx.newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
await page.goto('http://localhost:8877/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="listen"]').click()); await page.waitForTimeout(600);
await page.evaluate(() => document.querySelector('[data-mlg="voa"]').click()); await page.waitForTimeout(1500);
const feeds = await page.evaluate(() => [...document.querySelectorAll('#pod-feed option')].map((o) => o.value));
console.log('VOA 節目：', feeds.join(', '));
// 快聽完的集數：顯示已聽完、按播放從頭開始；聽到一半的照樣接著聽
await page.evaluate(() => { const s = document.querySelector('#pod-feed'); s.value = 'voa-podcast'; s.onchange(); }); await page.waitForTimeout(2000);
const badges = await page.evaluate(() => [0, 1].map((i) => document.querySelector(`.pod-info[data-tr="${i}"]`)?.innerText.match(/已聽完|聽到 [\d:／]+/)?.[0]));
console.log('進度標籤：', badges);
await page.evaluate(() => document.querySelector('[data-ep="0"]').click()); await page.waitForTimeout(2500);
const t0 = await page.evaluate(() => document.querySelector('#pod-audio').currentTime);
console.log('快聽完那集從', Math.round(t0), '秒開始');
if (badges[0] !== '已聽完' || t0 > 10) errs.push('快聽完的集數沒有從頭播');
for (const fid of feeds) {
  await page.evaluate(() => document.querySelector('[data-epback]')?.click()); await page.waitForTimeout(500);
  await page.evaluate((v) => { const s = document.querySelector('#pod-feed'); s.value = v; s.onchange(); }, fid); await page.waitForTimeout(2500);
  await page.evaluate(() => document.querySelector('[data-ep="0"]').click()); await page.waitForTimeout(2500);
  const st = await page.evaluate(() => { const a = document.querySelector('#pod-audio'); if (!a) return { audio: false }; a.scrollIntoView({ block: 'center' }); const r = a.getBoundingClientRect(); const top = document.elementFromPoint(r.left + 20, r.top + r.height / 2); return { audio: true, h: Math.round(r.height), hit: top === a ? 'audio' : (top?.className || top?.tagName), paused: a.paused, t: Math.round(a.currentTime), src: a.src.slice(0, 60), err: a.error?.code || 0 }; });
  await page.evaluate(() => document.querySelector('#pod-audio')?.pause());
  console.log(fid, JSON.stringify(st));
  if (!st.audio || st.hit !== 'audio' || st.err) errs.push(fid + ' 播放器有問題');
}
// 整集沒聲音的集數不列出來
const shown = await page.evaluate(() => [...document.querySelectorAll('.pod-info b')].map((b) => b.textContent));
console.log('列出的集數：', shown.length, '有 3/31、3/30 嗎：', shown.some((t) => /March 3[01], 2025/.test(t)));
if (shown.some((t) => /March 3[01], 2025/.test(t))) errs.push('沒聲音的集數還在清單上');
console.log('錯誤：', errs);
await b.close(); server.close();
