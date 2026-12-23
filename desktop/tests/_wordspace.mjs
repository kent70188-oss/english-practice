// 詞彙空間：今天的目標、學一輪（新字→當天複習）、中途切換記憶方式、評分排複習、打卡、詞庫搜尋、詞條抽屜、計畫頁
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8851, r));
const b = await chromium.launch();
const W = +(process.env.W || 390);
const page = await (await b.newContext({ viewport: { width: W, height: 844 }, isMobile: W < 700, hasTouch: W < 700 })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.addInitScript(() => { window.__said = []; window.speechSynthesis.speak = (u) => window.__said.push(u.text); HTMLMediaElement.prototype.play = function () { window.__said.push(this.src); return Promise.resolve(); }; });
await page.goto('http://localhost:8851/'); await page.waitForTimeout(2500);
const home = await page.evaluate(() => document.querySelector('#hm-next')?.innerText.replace(/\s+/g, ' '));
console.log('首頁小卡：', home);
await page.evaluate(() => document.querySelector('[data-tab="words"]').click()); await page.waitForTimeout(500); await page.evaluate(() => document.querySelector('[data-gotab="space"]').click()); await page.waitForTimeout(800);
const today = await page.evaluate(() => ({ vis: !document.querySelector('#view-space').classList.contains('hidden'), nav: document.querySelector('.nav [data-tab=words]').getAttribute('aria-current'), nums: [...document.querySelectorAll('.ws-goal .ws-nums b')].map((x) => x.textContent), story: !!document.querySelector('.ws-story') }));
console.log('今天：', JSON.stringify(today));
await page.screenshot({ path: `/tmp/ws-today-${W}.png`, fullPage: true });
// 換預設方式成「翻卡」，開始學
await page.evaluate(() => document.querySelector('[data-wsmode=flip]').click()); await page.waitForTimeout(200);
await page.evaluate(() => document.querySelector('[data-ws=start]').click()); await page.waitForTimeout(500);
const learn = await page.evaluate(() => ({ entry: !!document.querySelector('#ws-run .ws-entry'), morph: document.querySelectorAll('#ws-run .ws-morph-part').length, ex: document.querySelectorAll('#ws-run .ws-ex').length, mark: document.querySelectorAll('#ws-run .ws-ex mark').length, tag: document.querySelector('.ws-pill')?.textContent }));
console.log('新字詞條：', JSON.stringify(learn));
await page.screenshot({ path: `/tmp/ws-learn-${W}.png` });
let modesSeen = new Set(), steps = 0, switched = 0;
const order = ['en', 'zh', 'listen', 'context', 'cover', 'flip', 'mix'];
for (let i = 0; i < 80; i++) {
  const st = await page.evaluate(() => ({ fin: !!document.querySelector('.ws-finish'), learn: !!document.querySelector('[data-wsr=learned]'), rate: !!document.querySelector('[data-wsrate]'), opt: !!document.querySelector('.ws-opt:not(:disabled)'), tag: document.querySelector('.ws-pill')?.textContent }));
  if (st.fin) break;
  if (st.learn) { await page.evaluate(() => document.querySelector('[data-wsr=learned]').click()); steps++; await page.waitForTimeout(80); continue; }
  if (!st.rate) {
    // 還沒看答案時，切換記憶方式（每種都試一次），確認同一題會換方式重出
    if (switched < order.length) {
      const m = order[switched++];
      await page.evaluate((m) => document.querySelector(`[data-wsrm=${m}]`).click(), m); await page.waitForTimeout(80);
      const on = await page.evaluate(() => ({ on: document.querySelector('.ws-run-modes .on')?.dataset.wsrm, card: document.querySelector('.ws-run-card').className, hasOpts: !!document.querySelector('.ws-opt'), hasType: !!document.querySelector('#ws-type'), covered: !!document.querySelector('.ws-covered'), flip: !!document.querySelector('.ws-flip') }));
      modesSeen.add(on.on + ':' + (on.hasOpts ? 'opts' : on.hasType ? 'type' : on.covered ? 'cover' : on.flip ? 'flip' : 'plain'));
    }
    const opt = await page.evaluate(() => !!document.querySelector('.ws-opt:not(:disabled)'));
    if (opt) await page.evaluate(() => document.querySelector('.ws-opt').click());
    else if (await page.evaluate(() => !!document.querySelector('#ws-type'))) { await page.fill('#ws-type', 'wrongword'); await page.evaluate(() => document.querySelector('.ws-typebox button').click()); }
    else if (await page.evaluate(() => !!document.querySelector('[data-uncover]'))) await page.evaluate(() => document.querySelector('[data-uncover]').click());
    else await page.evaluate(() => document.querySelector('[data-wsr=reveal]').click());
    await page.waitForTimeout(80);
  }
  await page.evaluate(() => document.querySelector('[data-wsrate=good]').click()); steps++;
  await page.waitForTimeout(80);
}
await page.screenshot({ path: `/tmp/ws-finish-${W}.png` });
const fin = await page.evaluate(() => ({ txt: document.querySelector('.ws-finish')?.innerText.replace(/\s+/g, ' '), daily: localStorage.getItem('ep-daily') }));
console.log('步數', steps, '模式', [...modesSeen].join(' '), JSON.stringify(fin));
await page.waitForTimeout(600);
const saved = await page.evaluate(() => { const k = Object.keys(localStorage).find((k) => /wordspace/.test(k)); const v = JSON.parse(localStorage.getItem(k) || '{}'); return { k, n: Object.keys(v.w || {}).length, check: Object.keys(v.check || {}), stages: [...new Set(Object.values(v.w || {}).map((x) => x[0]))] }; });
console.log('存檔：', JSON.stringify(saved));
await page.evaluate(() => document.querySelector('.ws-finish [data-wsr=close]').click()); await page.waitForTimeout(400);
const after = await page.evaluate(() => ({ check: document.querySelector('.ws-check')?.className, streak: document.querySelector('.ws-streak b')?.textContent }));
console.log('打卡：', JSON.stringify(after));
// 詞庫：搜尋詞根、打開抽屜
await page.evaluate(() => document.querySelector('[data-wstab=lib]').click()); await page.waitForTimeout(300);
await page.fill('#ws-q', 'spect'); await page.waitForTimeout(200);
const hits = await page.evaluate(() => [...document.querySelectorAll('.ws-row b')].map((x) => x.textContent));
console.log('搜尋 spect：', hits);
await page.evaluate(() => document.querySelector('.ws-row').click()); await page.waitForTimeout(300);
const dr = await page.evaluate(() => ({ open: document.querySelector('#ws-drawer')?.classList.contains('open'), word: document.querySelector('#ws-drawer .ws-word')?.textContent, ipa: document.querySelector('#ws-drawer .ws-ipa')?.innerText.replace(/\s+/g, ' ') }));
console.log('抽屜：', JSON.stringify(dr));
await page.screenshot({ path: `/tmp/ws-drawer-${W}.png` });
await page.evaluate(() => document.querySelector('#ws-drawer [data-say][data-acc=uk]').click()); await page.waitForTimeout(100);
await page.evaluate(() => document.querySelector('[data-wsclose]').click()); await page.waitForTimeout(200);
await page.evaluate(() => document.querySelector('[data-wstab=plan]').click()); await page.waitForTimeout(300);
const plan = await page.evaluate(() => ({ stages: document.querySelectorAll('.ws-stages li').length, now: document.querySelector('.ws-stages li.now b')?.textContent, heat: document.querySelectorAll('.ws-heat span').length, heatC: document.querySelectorAll('.ws-heat span.c').length, over: document.documentElement.scrollWidth > innerWidth + 1 }));
console.log('計畫：', JSON.stringify(plan));
await page.screenshot({ path: `/tmp/ws-plan-${W}.png`, fullPage: true });
// 單字頁的入口
await page.evaluate(() => document.querySelector('.nav [data-tab=words]').click()); await page.waitForTimeout(500);
await page.evaluate(() => document.querySelector('[data-gotab=space]').click()); await page.waitForTimeout(300);
const back = await page.evaluate(() => !document.querySelector('#view-space').classList.contains('hidden'));
const ok = today.vis && today.nav === 'page' && learn.entry && learn.morph >= 1 && learn.ex >= 2 && learn.mark >= 2 && modesSeen.size >= 7 && /打卡成功/.test(fin.txt || '') && /words/.test(fin.daily || '') && saved.n >= 10 && saved.check.length === 1 && /done/.test(after.check) && after.streak === '1' && hits.includes('perspective') && dr.open && /英/.test(dr.ipa) && plan.stages >= 6 && plan.heatC === 1 && !plan.over && back;
console.log(ok ? 'OK' : '問題', errs);
await b.close(); server.close();
