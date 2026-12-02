// 電腦版介面（真的 Python 後端）：每個分頁點一次，看有沒有錯誤
import { chromium } from 'playwright';
const b = await chromium.launch();
const page = await b.newPage({ viewport: { width: 1280, height: 820 } });
const errs = [];
page.on('pageerror', (e) => errs.push(e.message));
page.on('dialog', (d) => d.dismiss());
await page.addInitScript(() => {
  const call = async (fn, args) => { const r = await fetch('/', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ fn, args }) }); const j = await r.json(); if ('err' in j) throw new Error(j.err); return j.ok; };
  window.pywebview = { api: new Proxy({}, { get: (_, fn) => (...args) => call(fn, args) }) };
});
await page.goto('http://127.0.0.1:8799/index.html'); await page.waitForTimeout(4000);
const tabs = await page.evaluate(() => [...new Set([...document.querySelectorAll('[data-tab]')].map((x) => x.dataset.tab))]);
for (const t of tabs) { await page.evaluate((t) => document.querySelector(`[data-tab="${t}"]`).click(), t); await page.waitForTimeout(1200); }
console.log('分頁', tabs.join(','), '｜錯誤', errs.length ? errs : '無');
console.log('7000 單字卡片：', await page.evaluate(() => !!document.querySelector('.v7-card')));
await b.close();
