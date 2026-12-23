import { chromium } from 'playwright';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.EP_WEB || '/home/claude/ep-web';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = http.createServer((req, res) => { let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const p = path.join(root, u); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end(); res.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res); });
await new Promise((r) => server.listen(8822, r));
const b = await chromium.launch();
const page = await (await b.newContext({ viewport: { width: 390, height: 844 } })).newPage();
await page.goto('http://localhost:8822/'); await page.waitForTimeout(4000);
const words = JSON.parse(fs.readFileSync('/home/claude/ep-web/v7000.json', 'utf8')).map((x) => x.h);
const res = await page.evaluate(async (words) => {
  const W = (await import('/ui.js')).state.words;
  const st = { words: 0, entries: 0, noQ: 0, long: 0, header: 0, glued: 0, ex: { noQ: [], long: [], header: [], glued: [] } };
  for (const w of words) {
    W.occAll = true;
    let html;
    try { html = window.__occHtml(w); } catch (e) { continue; }
    if (!html) continue;
    st.words++;
    const doc = new DOMParser().parseFromString(html, 'text/html');
    for (const li of doc.querySelectorAll('.occ li')) {
      st.entries++;
      const t = li.textContent;
      const head = li.querySelector('.occ-head')?.textContent || '';
      if (!li.querySelector('.occ-text')) (st.noQ++, st.ex.noQ.length < 6 && st.ex.noQ.push(w + '｜' + head + '｜' + t.slice(0, 90)));
      if (t.length > 500) (st.long++, st.ex.long.length < 4 && st.ex.long.push(w + '｜' + head + '｜' + t.length));
      if (/第\s*\d+\s*頁|共\s*\d+\s*頁|英\s*文\s*考\s*科|-\s*\d+\s*-/.test(t)) (st.header++, st.ex.header.length < 4 && st.ex.header.push(w + '｜' + head + '｜' + t.slice(0, 100)));
      if (/[a-z]{3,}(?:the|and|you|that)[a-z]{3,}/.test(t.replace(/\b\w{1,17}\b/g, ''))) (st.glued++, st.ex.glued.length < 6 && st.ex.glued.push(w + '｜' + head + '｜' + (t.match(/\S*[a-z]{18,}\S*/) || [''])[0]));
    }
  }
  return st;
}, words);
console.log(JSON.stringify(res, null, 1));
await b.close(); server.close();
