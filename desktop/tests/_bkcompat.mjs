// 電腦版匯出的備份，手機版匯入後讀得到
import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8890, r));
const desk = { app: 'english-practice', version: 1, at: '2026-12-02T19:00:00', ls: { 'ep-history': JSON.stringify([{ date: '2026-12-01T10:00', score: 88, paperId: 'cap-114', title: '會考 114' }]), 'ep-v7000': JSON.stringify({ words: { apple: [1, '2026-12-04', 2, 0] }, log: { '2026-12-01': 5 }, levels: [1, 2], perDay: 15, hist: {} }) }, files: [] };
fs.writeFileSync('/tmp/desk-backup.json', JSON.stringify(desk));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
page.on('pageerror', (e) => console.log('ERR', e.message));
page.on('dialog', (d) => d.accept());
await page.goto('http://localhost:8890/'); await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelector('[data-tab="settings"]').click()); await page.waitForTimeout(800);
console.log('電腦版專用列在手機上隱藏：', await page.evaluate(() => getComputedStyle(document.querySelector('#bk-desk')).display));
await page.setInputFiles('#bk-in', '/tmp/desk-backup.json'); await page.waitForTimeout(3000);
console.log('匯入後：', await page.evaluate(() => ({ history: JSON.parse(localStorage.getItem('ep-history') || '[]').length, v7: Object.keys(JSON.parse(localStorage.getItem('ep-v7000') || '{}').words || {}) })));
await b.close(); server.close();
