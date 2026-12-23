// 情境對話練習：選回答、看解說、做完打勾、句子進複習
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8862, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('dialog', (d) => d.accept());
await page.addInitScript(() => { window.__said = []; window.speechSynthesis.speak = (u) => window.__said.push(u.text); HTMLMediaElement.prototype.play = function () { window.__said.push(this.src.includes("/exsay/") ? "AI:" + this.src : this.src); return Promise.resolve(); }; });
await page.goto('http://localhost:8862/'); await page.waitForTimeout(2500);
// LanguageTool 用假的回應（測試環境不連外）
let sent = null;
await page.route('https://api.languagetool.org/**', async (r) => {
  sent = new URLSearchParams(r.request().postData());
  const t = sent.get('text');
  const at = (w) => t.indexOf(w);
  await r.fulfill({ status: 200, contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: JSON.stringify({ matches: [
    { message: 'The verb tense may be wrong.', offset: at('go'), length: 2, replacements: [{ value: 'went' }], rule: { id: 'X', category: { id: 'GRAMMAR' }, issueType: 'grammar' } },
    { message: 'Possible spelling mistake found.', offset: at('beech'), length: 5, replacements: [{ value: 'beach' }, { value: 'beech' }], rule: { id: 'Y', category: { id: 'TYPOS' }, issueType: 'misspelling' } },
  ] }) });
});
await page.goto('http://localhost:8862/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('.nav [data-tab=lessons]').click()); await page.waitForTimeout(1200);
await page.evaluate(() => document.querySelector('[data-wropen]').click()); await page.waitForTimeout(300);
const p1 = await page.evaluate(() => document.querySelector('.wr-ptitle')?.innerText);
await page.fill('#wr-text', 'draft text');
await page.evaluate(() => document.querySelector('[data-wrnext]').click()); await page.waitForTimeout(200);
await page.evaluate(() => document.querySelector('[data-wrans]').click()); await page.waitForTimeout(200);
const p2 = await page.evaluate(() => ({ t: document.querySelector('.wr-ptitle')?.innerText, ans: document.querySelector('.wr-ans p')?.innerText, draft: document.querySelector('#wr-text').value }));
console.log('題目：', p1, '→', JSON.stringify(p2));
const promptOk = !!p1 && p1 !== p2.t && p2.ans?.length > 20 && p2.draft === 'draft text';
await page.fill('#wr-text', 'Yesterday I go to the beech with my friends.');
await page.evaluate(() => document.querySelector('[data-wrcheck]').click()); await page.waitForTimeout(1500);
const r1 = await page.evaluate(() => ({ n: document.querySelectorAll('.wr-item').length, mk: document.querySelectorAll('.wr-mk').length, h: document.querySelector('.wr-res h3')?.innerText, cats: [...document.querySelectorAll('.wr-item .wr-cat')].map((x) => x.innerText) }));
console.log('檢查結果：', JSON.stringify(r1), '語言', sent?.get('language'));
await page.evaluate(() => document.querySelector('[data-wrfix="1"][data-wrrep="0"]').click()); await page.waitForTimeout(200);
await page.evaluate(() => document.querySelector('[data-wrall]').click()); await page.waitForTimeout(200);
const r2 = await page.evaluate(() => ({ text: document.querySelector('#wr-text').value, h: document.querySelector('.wr-res h3')?.innerText }));
console.log('套用後：', JSON.stringify(r2));
// 離開再回來，草稿還在
await page.evaluate(() => document.querySelector('[data-wrback]').click()); await page.waitForTimeout(300);
await page.reload(); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('.nav [data-tab=lessons]').click()); await page.waitForTimeout(1200);
await page.evaluate(() => document.querySelector('[data-wropen]').click()); await page.waitForTimeout(300);
const draft = await page.evaluate(() => document.querySelector('#wr-text').value);
const over = await page.evaluate(() => [...document.querySelectorAll('#lessons-body *')].filter((e) => e.getBoundingClientRect().right > innerWidth + 1).length);
console.log('草稿：', draft, '超出畫面', over);
console.log(promptOk && r1.n === 2 && r1.mk === 2 && r2.text === 'Yesterday I went to the beach with my friends.' && draft === r2.text && !over ? 'OK' : '問題', errs);
await b.close(); server.close();
