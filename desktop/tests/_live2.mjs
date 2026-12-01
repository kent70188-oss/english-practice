import { chromium } from 'playwright';
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
const page = await ctx.newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message));
const d = new Date(); const day = (n) => { const x = new Date(); x.setDate(x.getDate() + n); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`; };
const words = {}; ['a/an', 'ability', 'able', 'about', 'above', 'abroad', 'across', 'act', 'action', 'actor/actress', 'add', 'afraid', 'after', 'afternoon', 'again'].forEach((w, i) => (words[w] = [0, day(1), i % 3 ? 1 : 0, i % 3 ? 0 : 1]));
const old = { words, levels: [1, 2], perDay: 15, log: { [day(0)]: 15 }, newToday: { [day(0)]: 15 } };
await page.addInitScript((o) => { if (!localStorage.getItem('ep-v7000')) localStorage.setItem('ep-v7000', JSON.stringify(o)); }, old);
await page.goto('https://kent70188-oss.github.io/english-practice/?t=' + Date.now()); await page.waitForTimeout(4000);
const r = await page.evaluate(() => ({ card: document.querySelector('.v7-card')?.innerText.replace(/\n+/g, ' | ').slice(0, 300), hist: !!document.querySelector('[data-v7="hist"]') }));
await page.screenshot({ path: '/tmp/live-home.png' });
if (r.hist) { await page.tap('[data-v7="hist"]'); await page.waitForTimeout(800); await page.screenshot({ path: '/tmp/live-hist.png' }); }
console.log(JSON.stringify({ r, errs }));
await b.close();
