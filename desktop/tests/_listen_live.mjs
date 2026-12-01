import { webkit, chromium, devices } from 'playwright';
const eng = process.argv[2] === 'webkit' ? webkit : chromium;
const b = await eng.launch();
const ctx = await b.newContext({ ...devices['iPhone 13'] });
const page = await ctx.newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => m.type() === 'error' && errs.push(m.text().slice(0, 200)));
await page.goto('https://kent70188-oss.github.io/english-practice/?t=' + Date.now()); await page.waitForTimeout(4000);
const nav = await page.evaluate(() => { const b = document.querySelector('[data-tab="listen"]'); const r = b.getBoundingClientRect(); return { x: r.x, w: r.width, vis: getComputedStyle(b).display }; });
await page.locator('[data-tab="listen"]').scrollIntoViewIfNeeded();
await page.tap('[data-tab="listen"]'); await page.waitForTimeout(800);
await page.screenshot({ path: '/tmp/ll-1.png' });
const sub = await page.evaluate(() => ({ hidden: document.querySelector('#listen-sub').classList.contains('hidden'), view: !document.querySelector('#view-listen').classList.contains('hidden'), disp: getComputedStyle(document.querySelector('#listen-sub')).display }));
let after = null;
if (!sub.hidden) { await page.tap('[data-lsub="bbc"]'); await page.waitForTimeout(3000); after = await page.evaluate(() => ({ view: !document.querySelector('#view-listen').classList.contains('hidden'), body: document.querySelector('#listen-body')?.innerText.slice(0, 120) })); }
await page.screenshot({ path: '/tmp/ll-2.png' });
console.log(JSON.stringify({ nav, sub, after, errs }));
await b.close();
