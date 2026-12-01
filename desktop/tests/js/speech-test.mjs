// 發音測試：中文 Windows（預設中文語音）也要用英文聲音唸，並且不唸出空格線、選項代號、中文
import { chromium } from 'playwright';
import http from 'http';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css' };
const server = http.createServer((req, res) => {
  const p = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end();
  res.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(8767, r));
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1200, height: 900 } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
await page.addInitScript(() => {
  const V = (name, lang, def = false) => ({ name, lang, voiceURI: name, localService: true, default: def });
  const voices = [V('Microsoft Hanhan - Chinese (Traditional, Taiwan)', 'zh-TW', true), V('Microsoft Zira - English (United States)', 'en-US'), V('Microsoft David - English (United States)', 'en-US'), V('Microsoft Hazel - English (United Kingdom)', 'en-GB'), V('Microsoft Aria Online (Natural) - English (United States)', 'en-US')];
  window.__spoken = [];
  Object.defineProperty(window, 'speechSynthesis', { value: { getVoices: () => voices, speak: (u) => window.__spoken.push({ text: u.text, voice: u.voice?.name, lang: u.lang, rate: u.rate }), cancel: () => {}, addEventListener: () => {} } });
  window.SpeechSynthesisUtterance = function (t) { this.text = t; };
  let settings = { theme: 'light', speechRate: 0.7, voice: '' };
  window.api = new Proxy({ getSettings: async () => settings, setSettings: async (p) => Object.assign(settings, p), getCatalog: async () => ({ papers: [], errors: [] }), getHistory: async () => [], getAppInfo: async () => ({ name: '英文歷屆考題', version: 'test' }), onProgress: () => {}, openExternal: async (u) => (window.__opened = u) },
    { get: (t, k) => (k === 'then' ? undefined : t[k] || (async () => ({}))) });
});
await page.goto('http://localhost:8767/renderer/index.html');
await page.waitForTimeout(800);
const clean = await page.evaluate(async () => {
  const m = await import('/renderer/ui.js');
  return [
    m.speechText('1. The mayor has such a ______ schedule that it takes weeks. (A) hasty (B) tight'),
    m.speechText('Jane started as an ＿＿＿ art designer 珍一開始是業餘設計師'),
    m.speechText('bring sb up'),
    m.speechText("make up one's mind…"),
  ];
});
await page.click('.nav-items.bottom [data-tab=settings]');
await page.waitForSelector('.voice');
await page.click('#speech-test');
const first = await page.evaluate(() => window.__spoken.at(-1));
await page.click('.voice[data-voice*="Hazel"]');
await page.waitForTimeout(100);
const chosen = await page.evaluate(() => window.__spoken.at(-1));
await page.click('.voice[data-voice*="David"] [data-try]');
const tried = await page.evaluate(() => window.__spoken.at(-1));
await page.click('#voice-add');
const opened = await page.evaluate(() => window.__opened);
await page.screenshot({ path: (process.env.SHOTS || '/tmp') + '/voices.png', fullPage: true });
const voiceText = await page.$eval('#voice-list', (e) => e.innerText.replace(/\s+/g, ' '));
const result = { voiceText, clean, first, chosen, tried, opened, errors };
console.log(JSON.stringify(result, null, 1));
const ok = !/[_（一-鿿]|\(A\)|^1\./.test(clean.join(' ')) && /Zira|Aria/.test(first.voice) && /^en/.test(first.lang) && /Hazel/.test(chosen.voice) && /David/.test(tried.voice) && first.rate === 0.7 && opened === 'ms-settings:speech' && !errors.length;
console.log(ok ? '全部通過' : '有錯誤');
await browser.close();
server.close();
process.exit(ok ? 0 : 1);
