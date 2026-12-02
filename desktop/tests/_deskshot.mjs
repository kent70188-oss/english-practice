import { chromium } from 'playwright';
const b = await chromium.launch();
const page = await b.newPage({ viewport: { width: 1280, height: 820 } });
page.on('pageerror', (e) => console.log('ERR', e.message));
await page.addInitScript(() => {
  const call = async (fn, args) => { const r = await fetch('/', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ fn, args }) }); const j = await r.json(); if ('err' in j) throw new Error(j.err); return j.ok; };
  window.pywebview = { api: new Proxy({}, { get: (_, fn) => (...args) => call(fn, args) }) };
});
await page.goto('http://127.0.0.1:8799/index.html'); await page.waitForTimeout(4000);
await page.evaluate(() => document.querySelector('[data-tab="settings"]').click()); await page.waitForTimeout(800);
await page.waitForTimeout(800); await page.evaluate(() => document.querySelector('#cloud-box-desk').scrollIntoView({ block: 'center' }));
console.log('電腦版顯示：', await page.evaluate(() => getComputedStyle(document.querySelector('#bk-desk')).display));
await page.screenshot({ path: '/tmp/desk-bk.png' });
await b.close();
