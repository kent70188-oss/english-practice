// 情境對話練習：選回答、看解說、做完打勾、句子進複習
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8857, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.addInitScript(() => { window.__said = []; window.speechSynthesis.speak = (u) => window.__said.push(u.text); HTMLMediaElement.prototype.play = function () { window.__said.push(this.src.includes("/exsay/") ? "AI:" + this.src : this.src); return Promise.resolve(); }; });
await page.goto('http://localhost:8857/'); await page.waitForTimeout(2500);
await page.goto('http://localhost:8857/'); await page.waitForTimeout(2500);
const r = await page.evaluate(async () => { const out = {}; for (const w of ['landing–gear', 'well–known', 'an apple pie to you']) { try { const d = await window.api.lookupOffline(w); out[w] = d ? [d.word, d.from?.kind || ''] : null; } catch (e) { out[w] = 'ERR ' + e.message; } } return out; });
console.log(JSON.stringify(r));
const ex = await page.evaluate(async () => (await (await window.EP_GZ('data/v7000_ex.json')).json()).abandon);
console.log(JSON.stringify(ex).slice(0, 200));
console.log(r['well–known']?.[0] === 'well-known' && r['an apple pie to you']?.[1] === '片語' ? 'OK' : '問題', errs);
await b.close(); server.close();
