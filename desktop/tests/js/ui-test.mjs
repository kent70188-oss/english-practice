// 介面測試：headless Chromium + 模擬的後端
import { chromium } from 'playwright';
import http from 'http';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { execFileSync } from 'child_process';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const OUT = process.env.SHOTS || '/tmp';
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.pdf': 'application/pdf' };
// 內建離線字典：直接呼叫 Python 的 core/offline_dict（用真的 data/dict.sqlite）
const offline = (fn, arg) => execFileSync('python3', ['-c', `import sys,json;sys.path.insert(0,'.');from core import offline_dict as o;print(json.dumps(getattr(o,sys.argv[1])(json.loads(sys.argv[2])),ensure_ascii=False))`, fn, JSON.stringify(arg)], { cwd: root }).toString();
const server = http.createServer((req, res) => {
  if (req.url.startsWith('/__off')) {
    const u = new URL(req.url, 'http://x');
    res.writeHead(200, { 'content-type': 'application/json' });
    return res.end(offline(u.searchParams.get('fn'), JSON.parse(u.searchParams.get('arg'))));
  }
  const p = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) return res.writeHead(404).end();
  res.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(8765, r));

const mock = () => {
  const papers = [
    { id: 'cap-113', exam: 'cap', level: 'junior', year: 113, title: '113 年國中教育會考 英語（閱讀）', minutes: 60, f: 'cap' },
    { id: 'cap-112', exam: 'cap', level: 'junior', year: 112, title: '112 年國中教育會考 英語（閱讀）', minutes: 60, f: 'cap' },
    { id: 'cap-111', exam: 'cap', level: 'junior', year: 111, title: '111 年國中教育會考 英語（閱讀）', minutes: 60, f: 'cap' },
    { id: 'bctest-95-1', exam: 'bctest', level: 'junior', year: 95, round: '第一次', title: '95 年第一次國中基測 英語', minutes: 60, f: 'bctest', inlineKey: true },
    { id: 'gsat-115', exam: 'gsat', level: 'senior', year: 115, title: '115 學年度學測 英文考科', minutes: 100, f: 'gsat' },
    { id: 'ast-110', exam: 'ast', level: 'senior', year: 110, title: '110 學年度指考 英文考科', minutes: 80, f: 'gsat' },
    { id: 'tvet-114', exam: 'tvet', level: 'senior', year: 114, title: '114 學年度統測 共同科目英文', minutes: 100, f: 'gsat' },
    { id: 'cert-toeic-sample', exam: 'cert', level: 'senior', year: null, label: 'TOEIC', round: '多益官方樣題・閱讀', title: 'TOEIC 多益 官方樣題（閱讀 101～200 題）', minutes: 75, f: 'toeic' },
    { id: 'listen-toefl-pt1-m1', exam: 'listen_toefl', level: 'senior', year: null, round: '練習卷 1 聽力 Module 1', title: 'TOEFL 練習卷 1 聽力 Module 1', minutes: 36, f: 'toefl', listen: true, audio: [], audioError: '壓縮檔裡找不到音檔', audioUrl: 'https://www.ets.org/x.zip' },
    { id: 'police-44', exam: 'police', level: 'senior', year: 114, round: '第 44 期', title: '警專第 44 期（114 學年度）正期組 英文', minutes: 80, f: 'police' },
  ];
  const off = async (fn, arg) => (await fetch(`/__off?fn=${fn}&arg=${encodeURIComponent(JSON.stringify(arg))}`)).json();
  const get = async (u) => new Uint8Array(await (await fetch(u)).arrayBuffer());
  const history = [
    { paperId: 'cap-112', title: '112 年國中教育會考 英語（閱讀）', date: '2026-11-10T10:00:00Z', percent: 51, scoreText: '答對 22 / 43 題', seconds: 3400 },
    { paperId: 'cap-112', title: '112 年國中教育會考 英語（閱讀）', date: '2026-11-20T10:00:00Z', percent: 62, scoreText: '答對 27 / 43 題', seconds: 3300 },
    { paperId: 'cap-112', title: '112 年國中教育會考 英語（閱讀）', date: '2026-11-26T10:00:00Z', percent: 70, scoreText: '答對 30 / 43 題', seconds: 3000 },
    { paperId: 'cap-111', title: '111 年國中教育會考 英語（閱讀）', date: '2026-11-24T10:00:00Z', percent: 74, scoreText: '答對 32 / 43 題', seconds: 3100 },
    { paperId: 'gsat-115', title: '115 學年度學測 英文考科', date: '2026-11-25T10:00:00Z', percent: 48, scoreText: '30 / 63 分', seconds: 5000 },
  ].reverse();
  const book = {};
  const vocab = {};
  window.__opened = [];
  window.api = {
    getAppInfo: async () => ({ name: '英文歷屆考題', version: '2.2.0' }),
    getCatalog: async () => ({ papers, errors: [], updatedAt: new Date().toISOString() }),
    refreshCatalog: async () => ({ papers, errors: [], updatedAt: new Date().toISOString() }),
    loadPaper: async (id) => {
      const p = papers.find((x) => x.id === id);
      if (p.f === 'toeic') return { meta: p, paper: await get('/tests/fixtures/toeic_reading.pdf'), answer: null, manualKey: await (await fetch('/tests/fixtures/toeic_key.json')).json(), explanations: {}, youtube: null, web: null };
      if (p.f === 'toefl') return { meta: p, paper: await get('/tests/fixtures/toefl_listen.pdf'), answer: null, manualKey: await (await fetch('/tests/fixtures/toefl_key.json')).json(), explanations: {}, youtube: null, web: null };
      if (p.f === 'police') return { meta: p, paper: await get('/tests/fixtures/police_en.pdf'), answer: null, manualKey: await (await fetch('/tests/fixtures/police_key.json')).json(), explanations: {}, youtube: null, web: null };
      return { meta: p, paper: await get(`/tests/fixtures/${p.f}_paper.pdf`), answer: p.inlineKey ? null : await get(`/tests/fixtures/${p.f}_answer.pdf`), manualKey: null, explanations: {}, youtube: null, web: null };
    },
    findWebExplanations: async () => {
      await new Promise((r) => setTimeout(r, 150));
      const pq = {};
      for (let q = 1; q <= 6; q++) pq[q] = [{ text: `${q}. Tom usually ___ to school by bus.\n【中譯】湯姆通常搭公車上學。\n【解析】usually 表示習慣，主詞 Tom 為第三人稱單數，用現在簡單式 goes。`, url: 'https://example-school.edu.tw/113-english.pdf', domain: 'example-school.edu.tw' }];
      return { sources: [{ url: 'https://example-school.edu.tw/113-english.pdf', domain: 'example-school.edu.tw', count: 6 }], perQuestion: pq };
    },
    findYoutube: async () => ({ videos: [{ videoId: 'vidA', title: '113會考英文 完整詳解', channel: '王老師英文', length: '52:10', stampCount: 3 }],
      perQuestion: { 1: [{ videoId: 'vidA', title: '113會考英文 完整詳解', channel: '王老師英文', seconds: 35, label: '00:35 第1題' }] } }),
    getSettings: async () => ({ hasKey: false, theme: window.__theme || 'light' }),
    setSettings: async () => true, testAi: async () => true, aiAnswerKey: async () => null, explain: async () => ({}),
    getHistory: async () => history, addHistory: async (r) => true,
    deleteHistory: async (d) => { const i = history.findIndex((h) => h.date === d); if (i >= 0) history.splice(i, 1); return true; },
    clearHistory: async () => (history.length = 0, true), clearWrongbook: async () => true, clearProgress: async () => true, clearCache: async () => true,
    getProgress: async () => null, saveProgress: async () => true,
    translateMany: async (ts) => { await new Promise((r) => setTimeout(r, 100)); return Object.fromEntries(ts.map((t) => [t, '（整句翻譯）' + t.slice(0, 15)])); },
    translateText: async (t) => { await new Promise((r) => setTimeout(r, 100)); return '（整句翻譯）' + t.slice(0, 20) + '…的中文'; },
    addCustomWord: async (w) => ({ custom: true }),
    getAllProgress: async () => ({ 'gsat-115': { answers: { 1: 'A', 2: 'B', 3: 'C' }, remaining: 4200, savedAt: '2026-11-29T09:00:00Z' } }),
    getWrongbook: async () => book,
    addWrong: async (items) => {
      for (const it of items) {
        const key = `${it.paperId}#${it.q}`;
        if (it.correct) { if (book[key]) book[key].streak = (book[key].streak || 0) + 1; continue; }
        book[key] = book[key] ? { ...book[key], ...it, wrongCount: book[key].wrongCount + 1 } : { ...it, key, wrongCount: 1, streak: 0, mastered: false, due: it.lastWrong };
      }
      return book;
    },
    updateWrong: async (k, p) => Object.assign(book[k], p), deleteWrong: async (k) => delete book[k],
    getVocabState: async () => vocab, setVocabState: async (w, p) => (vocab[w] = { ...(vocab[w] || {}), ...p }),
    lookupWord: async (w) => { const D = { ice: ['冰', 'water that has frozen and become solid', 'There is ice on the road.', '路上有冰。', '/aɪs/'], oil: ['油', 'a thick liquid used for cooking', 'Fry the onions in a little oil.', '用一點油炒洋蔥。', '/ɔɪl/'], salt: ['鹽', 'a white substance used to give flavour to food', 'Add a pinch of salt.', '加一小撮鹽。', '/sɔːlt/'], sugar: ['糖', 'a sweet substance used in food and drinks', 'Do you take sugar in your tea?', '你的茶要加糖嗎？', '/ˈʃʊɡə(r)/'] }[w] || ['（測試）', 'test definition', 'Example.', '例句。', '/test/'];
      return { word: w, oxford: [{ word: w, pos: 'noun', phon: { 英: D[4], 美: D[4] }, senses: [
        { def: D[1], def_zh: '（中譯）' + D[0] + '的解釋', grammar: '[uncountable]', label: '', patterns: [`a little ${w}`], examples: [D[2]], examples_zh: [D[3]] },
        { def: 'a second, less common meaning used for testing', grammar: '[countable]', label: '', patterns: [], examples: [] }] }],
      cambridge: null, zh: { google: [{ pos: '名詞', terms: [D[0], D[0] + '類'] }, { pos: '動詞', terms: ['加' + D[0]] }], yahoo: [{ pos: 'n.', meanings: [D[0] + '；' + D[0] + '類'] }], short: D[0] },
      links: { oxford: 'https://www.oxfordlearnersdictionaries.com/definition/english/' + w, cambridge: 'https://dictionary.cambridge.org/' } }; },
    lookupOffline: async (w) => off('lookup', w),
    searchPhrases: async (q) => off('search_phrases', q),
    searchWords: async (q) => off('search_words', q),
    offlineGloss: async (ws) => { const o = {}; for (const w of ws) o[w] = await off('short_gloss', w); return o; },
    setFullscreen: async (on) => (window.__full = on),
    getCorpus: async () => ({}), saveCorpusPaper: async () => true,
    podcastAudio: async () => 'media/podcast/uitest.mp3',
    podcastCacheInfo: async (list) => Object.fromEntries(list.map((a) => [a, { tr: '', local: '' }])),
    saveTranscript: async (audio, lines) => ({ lines: lines.map((en) => ({ en, zh: '中' + en })), source: 'asr' }),
    paperZh: async (id, units) => Object.fromEntries(units.map(([k, t]) => [k, '（中）' + t.slice(0, 20)])),
    findEssays: async () => [{ text: 'Last summer I joined a volunteer program. '.repeat(20), url: 'https://www.ceec.edu.tw/x', domain: 'www.ceec.edu.tw', official: true, words: 140, score: 5 }],
    asrStatus: async () => ({ pkg: true, model: true }),
    asrBegin: async () => 'sid',
    asrFeed: async () => 1,
    asrEnd: async () => [{ w: 'hello', s: 7.0, e: 7.4 }, { w: 'this', s: 7.6, e: 7.8 }, { w: 'is', s: 7.9, e: 8.0 }, { w: 'six', s: 8.1, e: 8.4 }, { w: 'minute', s: 8.5, e: 8.8 }, { w: 'english', s: 8.9, e: 9.3 }, { w: 'neil', s: 90.0, e: 90.5 }],
    getTranscript: async () => ({ lines: [{ en: 'Hello. This is 6 Minute English.', zh: '你好，這裡是六分鐘英語。' }, { en: 'Neil', zh: '尼爾' }] }),
    podcastFeeds: async () => [{ id: 'bbc-6min', group: 'bbc', name: 'BBC 6 Minute English', level: '中級', url: 'x' }, { id: 'au-sbs', group: 'au', name: 'SBS Learn English', level: '初中級', url: 'itunes:1598253687' }],
    getPodcast: async () => ({ title: 'BBC 6 Minute English', desc: 'Learn and practise useful English.', episodes: [{ title: 'Why do we love cats?', date: 'Thu, 20 Nov 2026 10:00:00 GMT', audio: 'data:audio/mpeg;base64,', duration: '6:12', link: 'https://www.bbc.co.uk/learningenglish', desc: 'Neil and Beth talk about cats.' }] }),
    openExternal: async (u) => (window.__opened.push(u), true), importPaper: async () => null, deletePaper: async () => true,
    onProgress: () => {},
  };
  window.__theme = localStorage.getItem('t') || 'light';
  window.confirm = () => true;
  window.alert = (m) => ((window.__lastAlert = m), console.log('ALERT ' + m));
};

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
page.on('pageerror', (e) => (errors.push(e.message), console.log('PAGEERR', e.message)));
page.on('console', (m) => m.type() === 'error' && (errors.push(m.text()), console.log('CONSOLEERR', m.text())));
await page.addInitScript(mock);
const shot = (n) => page.screenshot({ path: `${OUT}/v32-${n}.png` });
await page.goto('http://localhost:8765/renderer/index.html');
await page.waitForSelector('.tile');
await shot('1-home');
await page.click('.tile[data-go="library"]');
await page.waitForSelector('.paper');

// 會考：第一次作答會看到說明
await page.click('.paper[data-id="cap-113"]');
await page.waitForSelector('#coach:not(.hidden)');
await page.waitForTimeout(700);
await shot('2-coach');
await page.click('#coach-ok');
const navHidden = await page.$eval('.nav', (n) => getComputedStyle(n).display === 'none');
await page.click('#btn-full');
await page.waitForTimeout(300);
const fullOn = await page.evaluate(() => window.__full);
await shot('2b-focus');
await page.keyboard.press('Escape');
// 在考卷上用滑鼠左鍵拖曳反白一段英文（先按住一下再拖）：交卷前不給翻譯，交卷後才有
const dragPaper = async (name) => {
  for (let i = 0; i < 12; i++) {
    const found = await page.evaluate(() => [...document.querySelectorAll('#pdf-pages .textLayer span')].some((s) => /[A-Za-z]{2,} [A-Za-z]{2,}/.test(s.textContent)));
    if (found) break;
    await page.evaluate(() => document.querySelector('#pdf-scroll').scrollBy(0, 700));
    await page.waitForTimeout(250);
  }
  const span = await page.evaluate(() => {
    const sp = [...document.querySelectorAll('#pdf-pages .textLayer span')].find((s) => /[A-Za-z]{2,} [A-Za-z]{2,}/.test(s.textContent) && s.getBoundingClientRect().width > 80);
    if (!sp) return null;
    sp.scrollIntoView({ block: 'center' });
    const b = sp.getBoundingClientRect();
    return { x0: b.left + 2, x1: b.right - 2, y: b.top + b.height / 2, text: sp.textContent };
  });
  if (!span) return null;
  await page.mouse.move(span.x0, span.y);
  await page.mouse.down();
  await page.waitForTimeout(600);
  await page.mouse.move(span.x1, span.y, { steps: 12 });
  await page.mouse.up();
  await page.waitForTimeout(600);
  const pop = await page.$eval('#pop', (p) => (p.classList.contains('hidden') ? '' : p.innerText.slice(0, 80)));
  await shot(name);
  await page.keyboard.press('Escape');
  await page.mouse.click(5, 300);
  return { text: span.text.slice(0, 40), pop };
};
const paperBefore = await dragPaper('2c-paper-locked');
await page.evaluate(() => document.querySelector('#pdf-scroll').scrollTo(0, 0));
const ids = await page.$$eval('.bub', (b) => [...new Set(b.map((x) => x.dataset.q))]);
for (const q of ids) await page.click(`.bub[data-q="${q}"][data-l="${'ABCD'[q % 4]}"]`);
await page.click('#btn-submit');
await page.waitForSelector('.res-score');
const paperAfter = await dragPaper('2d-paper-after');
await page.click('#btn-back');

// 基測
await page.click('.paper[data-id="bctest-95-1"]');
await page.waitForSelector('.bub');
const coachAgain = await page.$eval('#coach', (c) => !c.classList.contains('hidden'));
const bq = await page.$$eval('.bub', (b) => [...new Set(b.map((x) => x.dataset.q))]);
for (const q of bq) await page.click(`.bub[data-q="${q}"][data-l="${'ABCD'[(q * 7) % 4]}"]`);
await page.click('#btn-submit');
await page.waitForSelector('.res-score');

// 錯題：按住單字、反白句子
await page.click('#btn-back');
await page.click('.nav [data-tab=wrong]');
await page.waitForSelector('.wcard');
const pos = await page.evaluate(() => {
  const el = [...document.querySelectorAll('.wstem')].find((e) => /water/.test(e.textContent)) || document.querySelector('.wstem');
  const node = el.firstChild;
  const i = node.textContent.indexOf('water');
  const r = document.createRange();
  r.setStart(node, i);
  r.setEnd(node, i + 3);
  const b = r.getBoundingClientRect();
  return { x: b.left + b.width / 2, y: b.top + b.height / 2 };
});
await page.mouse.move(pos.x, pos.y);
await page.mouse.down();
await page.waitForTimeout(700);
await page.mouse.up();
await page.waitForSelector('#pop:not(.hidden) .pzh');
await page.waitForTimeout(200);
await shot('3-longpress');
const popWord = await page.$eval('#pop .pw b', (b) => b.textContent);
await page.keyboard.press('Escape');
const selPos = await page.evaluate(() => {
  const el = document.querySelectorAll('.wstem')[1];
  const r = document.createRange();
  r.selectNodeContents(el);
  const sel = getSelection();
  sel.removeAllRanges();
  sel.addRange(r);
  const b = el.getBoundingClientRect();
  return { x: b.right - 20, y: b.top + b.height / 2 };
});
await page.mouse.move(selPos.x, selPos.y);
await page.mouse.down();
await page.mouse.up();
await page.waitForTimeout(100);
await page.evaluate(() => {
  const el = document.querySelectorAll('.wstem')[1];
  const r = document.createRange();
  r.selectNodeContents(el);
  getSelection().removeAllRanges();
  getSelection().addRange(r);
  el.dispatchEvent(new MouseEvent('mouseup', { bubbles: true, clientX: 700, clientY: 400 }));
});
await page.waitForFunction(() => /整句翻譯/.test(document.querySelector('#pop .tr')?.textContent || ''));
await shot('4-select');
await page.keyboard.press('Escape');
// 真的用滑鼠左鍵拖曳反白（模擬 pywebview 預設的「body 不可選取」樣式，確認錯題頁仍可反白）
await page.addStyleTag({ content: 'body { -webkit-user-select: none; user-select: none; }' });
await page.mouse.click(5, 300);
const dragRect = await page.evaluate(() => { const el = document.querySelectorAll('.wstem')[2] || document.querySelector('.wstem'); el.scrollIntoView({ block: 'center' }); const b = el.getBoundingClientRect(); return { x0: b.left + 1, x1: Math.min(b.right - 2, b.left + 360), y: b.top + 11 }; });
await page.mouse.move(dragRect.x0, dragRect.y);
await page.mouse.down();
await page.mouse.move(dragRect.x1, dragRect.y, { steps: 10 });
await page.mouse.up();
await page.waitForTimeout(500);
const wrongDrag = await page.$eval('#pop', (p) => (p.classList.contains('hidden') ? '' : p.innerText.slice(0, 60)));
await shot('4b-wrong-drag');
await page.keyboard.press('Escape');
await page.mouse.click(5, 300);
// 長按練習選項不會選到答案
await page.click('#btn-practice');
await page.waitForSelector('.popt');
const ob = await page.$eval('.popt[data-pick="A"] span:last-child', (e) => { const b = e.getBoundingClientRect(); return { x: b.left + 8, y: b.top + b.height / 2 }; });
await page.mouse.move(ob.x, ob.y);
await page.mouse.down();
await page.waitForTimeout(700);
await page.mouse.up();
await page.waitForTimeout(200);
const pickedByLongPress = await page.$('.feedback');
await page.keyboard.press('Escape');

// 單字：拖動分隔線
await page.click('.nav [data-tab=words]');
await page.waitForSelector('.zh-def');
const sp = await page.$eval('#splitter', (e) => { const b = e.getBoundingClientRect(); return { x: b.left + 4, y: b.top + 300 }; });
const w0 = await page.$eval('.wl', (e) => e.getBoundingClientRect().width);
await page.mouse.move(sp.x, sp.y);
await page.mouse.down();
await page.mouse.move(sp.x + 140, sp.y, { steps: 6 });
await page.mouse.up();
const w1 = await page.$eval('.wl', (e) => e.getBoundingClientRect().width);
await page.waitForTimeout(300);
await shot('5-words');

// 片語分頁：查內建片語字典
await page.click('.seg [data-tab=phrase]');
await page.fill('#word-q', 'bring up');
await page.waitForSelector('.witem[data-adhoc]');
await page.click('.witem[data-word="bring up"]');
await page.waitForSelector('.entry .zh-def');
await page.waitForTimeout(300);
await shot('5b-phrases');
const phraseEntry = await page.$eval('.entry .zh-def', (e) => e.textContent);
await page.click('[data-act=add]');
await page.waitForTimeout(200);
const phraseCount = await page.$eval('.seg [data-tab=phrase] .count', (e) => e.textContent);
await page.click('.seg [data-tab=word]');
await page.waitForSelector('.witem');
await page.click('.witem');
await page.waitForSelector('.pchip', { timeout: 5000 }).catch(() => {});
await shot('5c-word-phrases');

// 片語：反白一段片語 → 片語卡
// 警專：多重選擇題可以選好幾個，交卷後部分給分
await page.click('.nav [data-tab=library]');
await page.waitForSelector('.paper[data-id="police-44"]');
await page.click('.chip[data-exam]', { timeout: 1000 }).catch(() => {});
const toeicBubbles = await page.$$eval('[data-level="cert"]', (b) => b.length); // 檢定樣題已拿掉 → 0
await page.click('[data-level="all"]');
// 學測：文意選填、篇章結構點空格作答；混合題填字
await page.click('.paper[data-id="gsat-115"]');
await page.waitForSelector('.bub');
await page.waitForTimeout(800);
const gsatBlank = await page.evaluate(() => ({ blanks: [...document.querySelectorAll('.blank-bub:not(.essay)')].map((b) => b.dataset.bq), inputs: [...document.querySelectorAll('.blank-in')].map((b) => b.dataset.tq), essays: [...document.querySelectorAll('.blank-bub.essay')].map((b) => b.dataset.eq), sub: document.querySelector('#cmdbar').innerText.slice(0, 120) }));
const b31 = await page.$('.blank-bub[data-bq="31"]');
if (b31) {
  await b31.scrollIntoViewIfNeeded();
  await b31.click();
  await page.click('#blank-pop [data-bpo="C"]');
  gsatBlank.picked31 = await page.$eval('.blank-bub[data-bq="31"]', (b) => b.textContent);
  await shot('15-gsat-blank');
}
const in47 = await page.$('.blank-in[data-tq="47"]');
if (in47) {
  await in47.scrollIntoViewIfNeeded();
  await in47.fill('diversity');
  await shot('15b-gsat-47');
}
await page.click('#btn-free');
await page.fill('textarea[data-free="英文作文"]', 'I like apples. They are sweet.');
await page.click('[data-essays]');
await page.waitForSelector('.essay-card');
gsatBlank.free = await page.$eval('#flyout', (f) => f.innerText.slice(0, 160));
await shot('15c-gsat-free');
await page.click('#btn-back');
await page.click('.paper[data-id="police-44"]');
await page.waitForSelector('.bub[data-q="33"][data-l="E"]');
const key = await page.evaluate(async () => (await (await fetch('/tests/fixtures/police_key.json')).json()));
for (let q = 1; q <= 30; q++) await page.click(`.bub[data-q="${q}"][data-l="${key[q]}"]`);
for (let q = 31; q <= 40; q++) for (const L of key[q]) await page.click(`.bub[data-q="${q}"][data-l="${L}"]`);
// 第 32 題多選一個錯的選項 → 一半分數
const extra = ['A', 'B', 'C', 'D', 'E'].find((L) => !key[32].includes(L));
await page.click(`.bub[data-q="32"][data-l="${extra}"]`);
const multiSel = await page.$$eval('.bub[data-q="32"].sel', (b) => b.map((x) => x.dataset.l).join(''));
await page.click('#btn-submit');
await page.waitForSelector('.res-score');
const policeScore = await page.$eval('.res-score', (e) => e.textContent.replace(/\s+/g, ' ').trim());
await page.click('#btn-zh');
await page.waitForSelector('#flyout .zh-q', { timeout: 10000 }).catch(() => {});
const zhPanel = await page.$eval('#flyout', (f) => f.innerText.slice(0, 120));
await page.click('#btn-zh');
await shot('9b-police-result');
await page.click('#btn-back');

// 查字典（左邊選單）＋返回上一筆＋輸入不會重複字元
await page.click('.nav [data-tab=words]');
await page.waitForSelector('.seg [data-tab=word]');
await page.click('.seg [data-tab=word]');
await page.waitForSelector('.witem');
await page.click('.nav [data-tab=dict]');
await page.waitForSelector('#word-q');
await page.click('#word-q');
await page.keyboard.type('went', { delay: 60 });
await page.waitForSelector('.witem[data-word="go"]');
const typed = await page.$eval('#word-q', (e) => e.value);
await page.click('.witem[data-word="go"]');
await page.waitForSelector('.pchip');
await shot('10-dict');
await page.click('.pchip');
await page.waitForTimeout(300);
const chipWord = await page.$eval('.entry h2', (e) => e.textContent);
await page.click('.entry [data-act=back]');
await page.waitForTimeout(300);
const back1 = await page.$eval('.entry h2', (e) => e.textContent);
// 單字頁：出現在歷屆考卷的哪一題
await page.click('.nav [data-tab=words]');
await page.waitForSelector('.witem');
await page.click('.witem[data-word="oil"]');
await page.waitForSelector('.occ li', { timeout: 20000 }).catch(() => {});
const occCount = await page.$$eval('.occ li', (l) => l.length);
const occText = occCount ? await page.$eval('.occ li', (l) => l.innerText.slice(0, 80)) : '';
await shot('12-word-occ');
await page.click('.nav [data-tab=wrong]');
await page.waitForSelector('.wcard');
const opt = await page.$$eval('#wrong-paper option', (o) => o.map((x) => x.value).filter((v) => v !== 'all')[0]);
await page.selectOption('#wrong-paper', opt);
await page.waitForTimeout(200);
const wrongPaperCount = await page.$$eval('.wcard', (c) => c.length);
await page.evaluate(() => document.querySelector('#view-wrong').scrollTo(0, 1500));
await page.waitForTimeout(300);
await shot('11-wrong-paper');
const zhText = await page.$$eval('.wzh', (e) => e.slice(0, 3).map((x) => x.innerText));
const toTop = await page.$eval('#to-top', (b) => !b.classList.contains('hidden'));
const stickyTop = await page.$eval('.sticky-filters', (e) => Math.round(e.getBoundingClientRect().top));
await page.click('#to-top');
await page.waitForTimeout(600);
const qviewOk = { toTop, stickyTop, after: await page.$eval('#view-wrong', (e) => e.scrollTop) };
await page.keyboard.down('Alt'); await page.keyboard.press('ArrowLeft'); await page.keyboard.up('Alt');
await page.waitForTimeout(300);
const backTab = await page.$eval('.nav [aria-current=page]', (e) => e.dataset.tab);

// 托福聽力：裁掉白邊、播放列顯示音檔問題
const openListen = async (g) => {
  if (await page.$eval('#listen-sub', (e) => e.classList.contains('hidden'))) await page.click('.nav [data-tab=listen]');
  await page.click(`[data-lsub=${g}]`);
};
await openListen('exam');
await page.click('.paper[data-id="listen-toefl-pt1-m1"]');
await page.waitForSelector('.bub');
await shot('14-toefl');
const toefl = await page.evaluate(() => ({ clip: !!document.querySelector('.pdf-clip'), clipW: document.querySelector('.pdf-clip')?.clientWidth, bubs: document.querySelectorAll('.bub').length, bar: document.querySelector('#audio-bar').innerText.slice(0, 40), cropBtn: !!document.querySelector('#btn-crop') }));
await page.click('#btn-crop');
await page.waitForTimeout(500);
const toeflFull = await page.evaluate(() => !!document.querySelector('.pdf-clip'));
await page.click('#btn-back').catch(() => {});

// 聽力：Podcast
await openListen('au');
const auFeeds = await page.$$eval('#pod-feed option', (o) => o.map((x) => x.textContent));
await openListen('bbc');
await page.waitForSelector('.pod-ep');
await page.click('.pod-ep [data-ep="0"]');
await page.waitForSelector('#pod-audio');
await page.click('.pod-ep [data-tr="0"]');
await page.waitForSelector('.tr-zh');
await shot('13-podcast');
const trLines = await page.$$eval('.tr-line', (l) => l.length);
const trOk = await page.$eval('.tr-lines', (e) => e.innerText.slice(0, 60));
const podOk = !!(await page.$('#pod-audio'));
await page.evaluate(() => document.activeElement?.blur());
await page.evaluate(() => { const a = document.querySelector('#pod-audio'); a.pause(); a._played = 0; a.play = () => ((a._played = 1), Promise.resolve()); });
await page.keyboard.press('Space');
const spacePlay = await page.$eval('#pod-audio', (a) => a._played);
await openListen('au');
await openListen('bbc');
const noAutoplay = await page.$eval('#pod-audio', (a) => !a.hasAttribute('autoplay'));
{
  const box = await page.$('.tr-en .tw:not(.spk)');
  const bb = await box.boundingBox();
  await page.mouse.move(bb.x + bb.width / 2, bb.y + bb.height / 2);
  await page.mouse.down();
  await page.waitForTimeout(900);
  await page.mouse.up();
  await page.waitForTimeout(600);
}
const trPop = await page.$eval('#pop', (p) => (p.classList.contains('hidden') ? '' : p.innerText.slice(0, 40)));
await page.click('[data-pod="dlall"]');
await page.waitForFunction(() => window.__lastAlert, null, { timeout: 30000 }).catch(() => {});
const dlAll = await page.evaluate(() => ({ alert: window.__lastAlert, badges: document.querySelector('.pod-ep')?.innerText.slice(0, 120) }));
await page.$eval('#pod-audio', (a) => (a._mark = 1));
await page.click('[data-trmode=zh]');
await page.click('[data-trsize="1"]');
await page.click('[data-trbig]');
const trKeep = await page.evaluate(() => {
  const a = document.querySelector('#pod-audio');
  Object.defineProperty(a, 'duration', { value: 100, configurable: true });
  Object.defineProperty(a, 'currentTime', { value: 90, configurable: true, writable: true });
  a.dispatchEvent(new Event('timeupdate'));
  return { sameAudio: a._mark === 1, big: document.querySelector('#tr-box').classList.contains('big'), size: getComputedStyle(document.querySelector('.tr-zh')).fontSize, now: document.querySelector('.tr-line.now')?.dataset.tl, zh: document.querySelector('.tr-lines').innerText.slice(0, 20) };
});
await page.click('[data-trmode=both]');
await page.waitForFunction(() => /已依音檔/.test(document.querySelector('#tr-status')?.innerText || ''), null, { timeout: 15000 }).catch(() => {});
const trAlign = await page.evaluate(() => {
  const a = document.querySelector('#pod-audio');
  const at = (x) => (Object.defineProperty(a, 'currentTime', { value: x, configurable: true, writable: true }), a.dispatchEvent(new Event('timeupdate')), document.querySelector('.tr-line.now')?.dataset.tl);
  const r = { status: document.querySelector('#tr-status').innerText.slice(0, 30), at3: at(3) };
  at(40);
  r.word = document.querySelector('.tw.on')?.innerText;
  return r;
});
await shot('13b-transcript-big');
await page.click('[data-trauto]');
await page.waitForFunction(() => /語音辨識自動校正/.test(document.querySelector('#tr-status')?.innerText || ''), null, { timeout: 20000 }).catch(() => {});
const trAuto = await page.evaluate(() => {
  const a = document.querySelector('#pod-audio');
  const at = (x) => (Object.defineProperty(a, 'currentTime', { value: x, configurable: true, writable: true }), a.dispatchEvent(new Event('timeupdate')), [document.querySelector('.tr-line.now')?.dataset.tl, document.querySelector('.tw.on')?.innerText]);
  const r = { status: document.querySelector('#tr-status').innerText.slice(0, 40), at8_2: at(8.2), at90_2: at(90.2) };
  document.querySelector('.tr-lines').scrollTop = 0;
  return r;
});
await page.click('[data-trnow]');
await page.click('[data-trbig]');

// 成績
await page.click('.nav [data-tab=history]');
await page.waitForSelector('.pcard');
await shot('6-history');
const trend = await page.$eval('.pcard .trend', (e) => e.textContent);

// 深色
await page.click('.nav-items.bottom [data-tab=settings]');
await page.click('[data-theme-opt="dark"]');
await page.click('.nav [data-tab=home]');
await shot('7-home-dark');
await page.click('.nav [data-tab=words]');
await page.click('.seg [data-tab=word]').catch(() => {});
await page.waitForSelector('.zh-def');
await shot('8-words-dark');

await page.click('.nav [data-tab=settings]');
await page.uncheck('[data-big="pod"]');
await page.click('#big-dl-go');
await page.waitForFunction(() => /全部下載完成|已停止/.test(document.querySelector('#big-dl-msg')?.textContent || ''), null, { timeout: 60000 }).catch(() => {});
const bigDl = await page.$eval('#big-dl-msg', (e) => e.textContent);
await shot('16-settings-bigdl');
console.log(JSON.stringify({ noAutoplay, bigDl, zhPanel, trPop, spacePlay, auFeeds, dlAll, gsatBlank, toefl, toeflFull, trAuto, trAlign, trKeep, zhText, podOk, trOk, occText, typed, occCount, qviewOk, chipWord, back1, toeicBubbles, wrongPaperCount, backTab, multiSel, policeScore, wrongDrag, paperBefore, paperAfter, navHidden, fullOn, phraseEntry, phraseCount, coachAgain, popWord, pickedByLongPress: !!pickedByLongPress, w0, w1, trend, errors }, null, 1));
await browser.close();
server.close();
