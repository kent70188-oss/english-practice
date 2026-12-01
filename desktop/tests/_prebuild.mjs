import { chromium } from 'playwright';
const b = await chromium.launch();
const page = await b.newPage();
page.setDefaultTimeout(0);
page.on('pageerror', (e) => console.log('ERR', e.message));
await page.addInitScript(() => {
  const call = async (fn, args) => {
    const r = await fetch('/', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ fn, args }) });
    const j = await r.json();
    if ('err' in j) throw new Error(j.err);
    return j.ok;
  };
  window.pywebview = { api: new Proxy({}, { get: (_, fn) => (...args) => call(fn, args) }) };
});
await page.goto('http://127.0.0.1:8799/index.html');
await page.waitForTimeout(4000);
const ids = await page.evaluate(async () => {
  const c = await import('/corpus.js');
  const { state } = await import('/ui.js');
  await c.loadCorpus();
  await c.scanAll();
  window.__C = state.corpus;
  return Object.keys(state.corpus);
});
console.log('corpus', ids.length);
for (const id of ids) {
  const r = await page.evaluate(async (id) => {
    const corpus = window.__C[id];
    const u = (corpus.passages || []).map((p, i) => [`p${i}`, p.text]);
    for (const [n, t] of Object.entries(corpus.questions || {})) u.push([`q${n}`, t]);
    if (!u.length) return 'empty';
    try { return Object.keys(await window.api.paperZh(id, u)).length + '/' + u.length; } catch (e) { return 'fail ' + e.message; }
  }, id);
  console.log(id, r);
}
await b.close();
