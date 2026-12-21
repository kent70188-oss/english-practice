// 詞彙空間：日常用語和論文常見詞彙。每個字有英美音標、中英釋義、詞根詞綴、搭配、同反義、例句（tools/wordspace_src → wordspace.json）。
// 記憶模式可以在同一輪裡隨時切換；照艾賓浩斯遺忘曲線排複習（當天、1、2、4、7、15、30 天）；完成每天的目標自動打卡。
import { ctx, $, esc, speak, markDaily } from './ui.js';

const DAYS = [0, 1, 2, 4, 7, 15, 30, 60]; // 升到第 k 階段後，隔幾天再複習（第 0 階段＝當天）
const MASTER = 6; // 撐過 15 天的複習，算「記住了」
const SAME_DAY_MIN = 15; // 新字學完後，當天幾分鐘後再考一次
const MODES = [
  ['mix', '混合', '每個字隨機換一種方式'],
  ['flip', '翻卡', '看單字，翻面對答案'],
  ['en', '英→中', '看英文，回想中文意思'],
  ['zh', '中→英', '看中文，回想英文單字'],
  ['listen', '聽音', '聽發音，選出單字'],
  ['context', '例句', '看例句上下文，選出單字'],
  ['cover', '遮釋義', '釋義遮起來，主動回想'],
];
const POS_ZH = { n: '名詞', v: '動詞', adj: '形容詞', adv: '副詞', prep: '介系詞', conj: '連接詞', pron: '代名詞' };

let D = null; // { decks, words, news }
let S = null; // 自己的進度
let tab = 'today';
let run = null; // 正在學的這一輪
let lib = { q: '', deck: 'all', st: 'all' };
let drawerWord = null;

const pad = (n) => String(n).padStart(2, '0');
const dayStr = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const today = () => dayStr();
const dayStart = (offset = 0) => { const d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() + offset); return d.getTime(); };
const addDays = (s, n) => { const d = new Date(s + 'T00:00:00'); d.setDate(d.getDate() + n); return dayStr(d); };
const md = (s) => `${+s.slice(5, 7)}/${+s.slice(8, 10)}`;
const fmtDate = (ms) => { const d = new Date(ms); return `${d.getMonth() + 1}/${d.getDate()}`; };
const shuffle = (a) => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const posText = (p) => p.split('/').map((x) => x.replace('.', '')).map((x) => `${x}. ${POS_ZH[x] || ''}`.trim()).join('／');

async function load() {
  if (!D) D = await (await fetch('wordspace.json')).json();
  if (!S) {
    try { S = (await ctx.api.kvGet?.('wordspace')) || {}; } catch { S = {}; }
    S.w ||= {}; // 字: [階段, 下次複習時間(ms), 記得次數, 忘了次數, 第一次學的日期]
    S.log ||= {}; // 日期: { n: 新學幾個, r: 複習幾次 }
    S.check ||= {}; // 打卡的日期
    S.perDay ||= 10;
    S.mode ||= 'mix';
    S.accent ||= 'us';
  }
}
let saveT;
function save() { clearTimeout(saveT); saveT = setTimeout(() => ((saveT = null), ctx.api.kvSet?.('wordspace', S).catch(() => {})), 300); }
function flush() { if (saveT && S) { clearTimeout(saveT); saveT = null; ctx.api.kvSet?.('wordspace', S).catch(() => {}); } }
addEventListener('pagehide', flush);
document.addEventListener('visibilitychange', () => document.hidden && flush());

// ---------- 進度計算 ----------
const byW = () => (D._by ||= new Map(D.words.map((x) => [x.w, x])));
const dueList = () => D.words.filter((x) => S.w[x.w] && S.w[x.w][1] <= Date.now());
const dueTodayList = () => D.words.filter((x) => S.w[x.w] && S.w[x.w][1] < dayStart(1));
const newToday = () => S.log[today()]?.n || 0;
const freshList = () => D.decks.flatMap((d) => D.words.filter((x) => x.deck === d.id && !S.w[x.w])); // 照學習計畫的階段順序
const newLeft = () => Math.min(Math.max(0, S.perDay - newToday()), freshList().length);
const status = (x) => { const s = S.w[x.w]; return !s ? 'new' : s[0] >= MASTER ? 'master' : 'learning'; };
function goalDone() { return newLeft() === 0 && dueTodayList().length === 0 && (newToday() > 0 || (S.log[today()]?.r || 0) > 0); }
function streak() {
  let n = 0;
  for (let k = S.check[today()] ? 0 : 1; ; k++) { if (!S.check[addDays(today(), -k)]) break; n++; }
  return n;
}
function longest() {
  const days = Object.keys(S.check).sort();
  let best = 0, cur = 0, prev = null;
  for (const d of days) { cur = prev && addDays(prev, 1) === d ? cur + 1 : 1; best = Math.max(best, cur); prev = d; }
  return best;
}
function tryCheckIn() {
  if (S.check[today()] || !goalDone()) return false;
  S.check[today()] = 1;
  save();
  markDaily('words');
  return true;
}

// ---------- 發音（英式／美式） ----------
function voiceFor(accent) {
  try {
    const vs = speechSynthesis.getVoices().filter((v) => v.lang.replace('_', '-').toLowerCase().startsWith(accent === 'uk' ? 'en-gb' : 'en-us'));
    vs.sort((a, b) => (/natural|neural|online|enhanced|premium|siri/i.test(b.name) ? 1 : 0) - (/natural|neural|online|enhanced|premium|siri/i.test(a.name) ? 1 : 0));
    return vs[0] ? vs[0].voiceURI || vs[0].name : null;
  } catch { return null; }
}
function say(text, accent) {
  const v = accent ? voiceFor(accent) : null;
  if (v) speak(text, { voice: v });
  else speak(text);
}
const sayBtn = (text, label = '🔊', accent = '') => `<button class="ws-say" data-say="${esc(text)}" data-acc="${accent}" aria-label="唸出 ${esc(text)}">${label}</button>`;

// 例句：{單字} 變成粗體（或挖空）
const exHtml = (s, blank) => esc(s).replace(/\{([^{}]+)\}/g, (_, w) => (blank ? '<span class="ws-blank">＿＿＿＿</span>' : `<mark>${w}</mark>`));
const exPlain = (s) => s.replace(/[{}]/g, '');

// ---------- 完整詞條 ----------
function entryHtml(x, { hideDef = false } = {}) {
  const part = (p, label) => (p ? `<div class="ws-morph-part"><span class="ws-morph-tag">${label}</span><b>${esc(p.m)}</b><small>${esc(p.d)}</small></div>` : '');
  const s = S.w[x.w];
  return `<article class="ws-entry">
    <header class="ws-entry-head">
      <div><h2 class="ws-word">${esc(x.w)}</h2><span class="ws-pos">${esc(posText(x.pos))}</span></div>
      <span class="ws-st ws-st-${status(x)}">${{ new: '還沒學', learning: '學習中', master: '已記住' }[status(x)]}${s && status(x) !== 'new' ? `・下次 ${fmtDate(s[1])}` : ''}</span>
    </header>
    <div class="ws-ipa"><span>英 /${esc(x.uk)}/ ${sayBtn(x.w, '🔊', 'uk')}</span><span>美 /${esc(x.us)}/ ${sayBtn(x.w, '🔊', 'us')}</span></div>
    <div class="ws-def${hideDef ? ' ws-covered' : ''}" ${hideDef ? 'data-uncover tabindex="0" role="button" aria-label="點一下看釋義"' : ''}>
      <p class="ws-zh">${esc(x.zh)}</p><p class="ws-en">${esc(x.en)}</p>
      ${hideDef ? '<span class="ws-cover-hint">先在心裡說出意思，再點一下看答案</span>' : ''}
    </div>
    <section class="ws-sec"><h3>例句</h3>${x.ex.map((e) => `<div class="ws-ex"><p class="ws-ex-en">${exHtml(e[0])} ${sayBtn(exPlain(e[0]), '🔊')}</p><p class="ws-ex-zh">${esc(e[1])}</p><span class="ws-ctx">${esc(e[2])}</span></div>`).join('')}</section>
    <section class="ws-sec"><h3>詞根詞綴</h3>
      <div class="ws-morph">${part(x.pre, '前綴')}${part(x.root, '詞根')}${part(x.suf, '後綴')}</div>
      <p class="ws-ety"><b>詞源</b>${esc(x.ety)}</p>
      <p class="ws-mem"><b>聯想記憶</b>${esc(x.mem)}</p>
    </section>
    <section class="ws-sec"><h3>常見搭配</h3><ul class="ws-col">${x.col.map((c) => `<li><span>${esc(c[0])}</span><small>${esc(c[1])}</small></li>`).join('')}</ul></section>
    <section class="ws-sec ws-nyms">
      <div><h3>同義詞</h3><p>${x.syn.map((w) => `<span class="ws-chip">${esc(w)}</span>`).join('') || '—'}</p></div>
      <div><h3>反義詞</h3><p>${x.ant.map((w) => `<span class="ws-chip">${esc(w)}</span>`).join('') || '—'}</p></div>
    </section>
  </article>`;
}

// ---------- 頁面 ----------
export async function renderSpace() {
  const box = $('#space-body');
  if (!box) return;
  await load();
  const tabs = [['today', '今天'], ['lib', '詞庫'], ['plan', '計畫與紀錄']];
  box.innerHTML = `<header class="ws-head">
      <div><h1>詞彙空間</h1><p class="page-sub">日常用語和論文常見詞彙，${D.words.length} 個字都附詞根詞綴、搭配和例句。照遺忘曲線複習，每天完成目標就打卡。</p></div>
      <div class="seg ws-tabs" role="tablist">${tabs.map(([k, n]) => `<button role="tab" data-wstab="${k}" aria-selected="${tab === k}">${n}</button>`).join('')}</div>
    </header>
    <div class="ws-body">${tab === 'today' ? todayHtml() : tab === 'lib' ? libHtml() : planHtml()}</div>`;
  box.onclick = onPageClick;
  box.oninput = (e) => {
    if (e.target.id === 'ws-q') { lib.q = e.target.value; $('#ws-list').innerHTML = libListHtml(); }
  };
  box.onchange = (e) => {
    if (e.target.id === 'ws-per') { S.perDay = +e.target.value; save(); renderSpace(); }
    if (e.target.id === 'ws-acc') { S.accent = e.target.value; save(); }
  };
}

function todayHtml() {
  const due = dueTodayList().length;
  const nNew = newLeft();
  const doneNew = newToday();
  const doneRev = S.log[today()]?.r || 0;
  const total = due + nNew + doneNew + Math.min(doneRev, 999);
  const doneAll = doneNew + doneRev;
  const pctDone = total ? Math.round((doneAll / Math.max(1, doneNew + doneRev + due + nNew)) * 100) : 0;
  const checked = !!S.check[today()];
  const sk = streak();
  const week = [...Array(7)].map((_, i) => addDays(today(), i - 6));
  const mins = Math.max(1, Math.round(nNew * 1.5 + due * 0.5));
  const news = newsOfDay();
  const story = storyOfDay();
  return `<div class="ws-grid">
    <section class="ws-card ws-goal">
      <h2 class="ws-card-title">今天的目標</h2>
      <div class="ws-nums">
        <div><b>${due}</b><span>要複習</span></div>
        <div><b>${nNew}</b><span>新字</span></div>
        <div><b>${doneAll}</b><span>今天已完成</span></div>
      </div>
      <div class="ws-bar" aria-label="今天完成 ${pctDone}%"><i style="width:${goalDone() ? 100 : pctDone}%"></i></div>
      ${due || nNew
        ? `<button class="btn accent big ws-go" data-ws="start">開始今天的學習<small>約 ${mins} 分鐘</small></button>`
        : `<p class="ws-done-line">${goalDone() || checked ? '今天的目標完成了。想多練可以從詞庫挑字，或明天再來。' : '還沒有要複習的字。'}</p>${freshList().length ? '<button class="btn ws-go" data-ws="more">再學 5 個新字</button>' : ''}`}
      <div class="ws-modepick"><span>預設的記憶方式（學的時候也能隨時切換）</span>
        <div class="ws-modes">${MODES.map(([k, n, d]) => `<button class="ws-mode${S.mode === k ? ' on' : ''}" data-wsmode="${k}" title="${d}">${n}</button>`).join('')}</div>
      </div>
    </section>
    <section class="ws-card ws-check${checked ? ' done' : ''}">
      <h2 class="ws-card-title">每日打卡</h2>
      <div class="ws-streak"><b>${sk}</b><span>天<br>連續打卡</span></div>
      <div class="ws-week">${week.map((d) => `<span class="${S.check[d] ? 'on' : ''}${d === today() ? ' now' : ''}" title="${d}">${'日一二三四五六'[new Date(d + 'T00:00:00').getDay()]}</span>`).join('')}</div>
      <p class="ws-check-msg">${checked ? '今天已打卡。明天記得回來，複習的字會在對的時間出現。' : `完成今天的複習和新字就會自動打卡${due + nNew ? `，還差 ${due ? `${due} 個複習` : ''}${due && nNew ? '、' : ''}${nNew ? `${nNew} 個新字` : ''}` : ''}。`}</p>
      <p class="ws-check-sub">最長連續 ${longest()} 天・累計 ${Object.keys(S.check).length} 天</p>
    </section>
    ${news ? `<section class="ws-card ws-news">
      <h2 class="ws-card-title">今日時事表達</h2>
      <p class="ws-news-topic">${esc(news.topic)}</p>
      <p class="ws-news-exp">${esc(news.exp)} ${sayBtn(news.exp.split(' / ')[0])}</p>
      <p class="ws-news-zh">${esc(news.zh)}</p>
      <p class="ws-news-note">${esc(news.note)}</p>
      <p class="ws-news-ex">${exHtml(news.ex[0])} ${sayBtn(exPlain(news.ex[0]))}</p><p class="ws-news-exzh">${esc(news.ex[1])}</p>
      <p class="ws-src">新聞來源：${esc(news.src)}</p>
    </section>` : ''}
    ${story ? `<section class="ws-card ws-story">
      <h2 class="ws-card-title">字的故事</h2>
      <p class="ws-story-word">${esc(story.w)}<small>${esc(story.zh)}</small></p>
      <p>${esc(story.ety)}</p>
      <button class="btn subtle" data-wsopen="${esc(story.w)}">看完整詞條</button>
    </section>` : ''}
  </div>`;
}
// 時事表達：今天以前最新的一則；都看過就照日期輪流
function newsOfDay() {
  if (!D.news?.length) return null;
  const past = D.news.filter((n) => n.date <= today());
  const n = Math.floor(dayStart() / 86400000);
  if (past.length && past.at(-1).date >= addDays(today(), -1)) return past.at(-1);
  const pool = past.length ? past : D.news;
  return pool[n % pool.length];
}
function storyOfDay() {
  const pool = D.words.filter((x) => x.ety.length > 40);
  return pool[Math.floor(dayStart() / 86400000) % pool.length];
}

function libHtml() {
  return `<div class="ws-lib">
    <div class="ws-lib-tools">
      <label class="search"><input id="ws-q" placeholder="搜尋英文、中文或詞根（例如 spect）" value="${esc(lib.q)}" aria-label="搜尋詞庫"></label>
      <div class="ws-filter">${[['all', '全部'], ...D.decks.map((d) => [d.id, d.name])].map(([k, n]) => `<button class="ws-fchip${lib.deck === k ? ' on' : ''}" data-wsdeck="${k}">${esc(n)}</button>`).join('')}</div>
      <div class="ws-filter">${[['all', '全部狀態'], ['new', '還沒學'], ['learning', '學習中'], ['master', '已記住']].map(([k, n]) => `<button class="ws-fchip${lib.st === k ? ' on' : ''}" data-wsst="${k}">${n}</button>`).join('')}</div>
    </div>
    <div class="ws-list" id="ws-list">${libListHtml()}</div>
  </div>`;
}
function libListHtml() {
  const q = lib.q.trim().toLowerCase();
  const list = D.words.filter((x) => (lib.deck === 'all' || x.deck === lib.deck) && (lib.st === 'all' || status(x) === lib.st)
    && (!q || x.w.toLowerCase().includes(q) || x.zh.includes(q) || [x.pre, x.root, x.suf].some((p) => p && p.m.toLowerCase().includes(q))));
  if (!list.length) return '<p class="ws-empty">找不到符合的字。換個關鍵字或清除篩選試試。</p>';
  return list.map((x) => `<button class="ws-row" data-wsopen="${esc(x.w)}"><span class="ws-dot ws-st-${status(x)}" aria-hidden="true"></span><b>${esc(x.w)}</b><span class="ws-row-pos">${esc(x.pos)}</span><span class="ws-row-zh">${esc(x.zh)}</span><span class="ws-row-deck">${esc(D.decks.find((d) => d.id === x.deck)?.name || '')}</span></button>`).join('');
}

function planHtml() {
  let day = today();
  let carry = newToday(); // 今天已經學的新字也算在今天的額度裡
  const stages = D.decks.map((d, i) => {
    const all = D.words.filter((x) => x.deck === d.id);
    const got = all.filter((x) => S.w[x.w]).length;
    const master = all.filter((x) => status(x) === 'master').length;
    const left = all.length - got;
    let end = null;
    if (left) {
      let n = left;
      while (n > 0) { const room = S.perDay - carry; if (room <= 0) { day = addDays(day, 1); carry = 0; continue; } const take = Math.min(room, n); n -= take; carry += take; }
      end = day;
    }
    return { d, i, all: all.length, got, master, end };
  });
  const cur = stages.find((s) => s.got < s.all);
  const finish = stages.filter((s) => s.end).at(-1)?.end;
  const heat = [...Array(16 * 7)].map((_, i) => addDays(today(), i - (16 * 7 - 1)));
  return `<div class="ws-plan">
    <section class="ws-card">
      <h2 class="ws-card-title">階段學習計畫</h2>
      <p class="ws-muted">每天 ${S.perDay} 個新字，照下面的順序學：先打好日常基礎，再進入論文用字，最後是新聞。${finish ? `照這個速度，預計 ${md(finish)} 學完全部新字；之後只要複習。` : '全部的字都學過了，接下來照遺忘曲線複習就好。'}</p>
      <ol class="ws-stages">${stages.map((s) => `<li class="${s === cur ? 'now' : s.got === s.all ? 'done' : ''}">
        <span class="ws-stage-n">${s.i + 1}</span>
        <div class="ws-stage-body"><div class="ws-stage-top"><b>${esc(s.d.name)}</b><span class="ws-kind">${esc(s.d.kind)}</span><span class="ws-stage-st">${s.got === s.all ? '已學完' : s === cur ? '進行中' : '還沒開始'}</span></div>
          <small>${esc(s.d.desc)}・${s.all} 個字${s.end ? `・預計 ${md(s.end)} 學完` : ''}</small>
          <div class="ws-bar2"><i style="width:${(s.master / s.all) * 100}%"></i><em style="width:${(s.got / s.all) * 100}%"></em></div>
          <small class="ws-muted">學過 ${s.got}・記住 ${s.master}</small></div></li>`).join('')}</ol>
      <div class="ws-set"><label>每天新字 <select id="ws-per">${[5, 10, 15, 20, 30].map((n) => `<option ${n === S.perDay ? 'selected' : ''}>${n}</option>`).join('')}</select> 個</label>
        <label>主要發音 <select id="ws-acc"><option value="us" ${S.accent === 'us' ? 'selected' : ''}>美式</option><option value="uk" ${S.accent === 'uk' ? 'selected' : ''}>英式</option></select></label></div>
    </section>
    <section class="ws-card">
      <h2 class="ws-card-title">遺忘曲線怎麼排複習</h2>
      <div class="ws-curve">${['學新字', '當天', '1 天', '2 天', '4 天', '7 天', '15 天', '30 天'].map((t, i) => `<span${i ? '' : ' class="first"'}>${t}</span>`).join('<i aria-hidden="true">→</i>')}</div>
      <p class="ws-muted">新字學完後，同一輪裡會再考一次（當天複習）。之後每次按「記得」就往後延；按「模糊」會留在同一階段、隔天再看；按「忘了」會回到起點，當天再考一次。撐過 15 天那一次，就算記住了。</p>
    </section>
    <section class="ws-card">
      <h2 class="ws-card-title">打卡紀錄</h2>
      <div class="ws-heat" role="img" aria-label="最近 16 週的打卡紀錄">${heat.map((d) => { const n = (S.log[d]?.n || 0) + (S.log[d]?.r || 0); return `<span class="${S.check[d] ? 'c' : n ? 'p' : ''}" title="${d}${n ? `：${n} 次` : ''}"></span>`; }).join('')}</div>
      <p class="ws-muted"><span class="ws-key c"></span>打卡　<span class="ws-key p"></span>有練習但沒完成目標</p>
    </section>
  </div>`;
}

function onPageClick(e) {
  const t = e.target.closest('[data-wstab]');
  if (t) return (tab = t.dataset.wstab), renderSpace();
  const sb = e.target.closest('[data-say]');
  if (sb) return say(sb.dataset.say, sb.dataset.acc || S.accent);
  const m = e.target.closest('[data-wsmode]');
  if (m) { S.mode = m.dataset.wsmode; save(); return renderSpace(); }
  const op = e.target.closest('[data-wsopen]');
  if (op) return openDrawer(op.dataset.wsopen);
  const dk = e.target.closest('[data-wsdeck]');
  if (dk) { lib.deck = dk.dataset.wsdeck; return renderSpace(); }
  const st = e.target.closest('[data-wsst]');
  if (st) { lib.st = st.dataset.wsst; return renderSpace(); }
  const a = e.target.closest('[data-ws]')?.dataset.ws;
  if (a === 'start') return start(0);
  if (a === 'more') return start(5);
}

// ---------- 詞條抽屜（詞庫、字的故事、學習中都能打開） ----------
function openDrawer(w) {
  const x = byW().get(w);
  if (!x) return;
  drawerWord = w;
  let dr = $('#ws-drawer');
  if (!dr) {
    dr = document.createElement('div');
    dr.id = 'ws-drawer';
    dr.className = 'ws-drawer';
    dr.setAttribute('role', 'dialog');
    dr.setAttribute('aria-modal', 'true');
    document.body.append(dr);
    dr.addEventListener('click', (e) => {
      if (e.target === dr || e.target.closest('[data-wsclose]')) return closeDrawer();
      const sb = e.target.closest('[data-say]');
      if (sb) say(sb.dataset.say, sb.dataset.acc || S.accent);
    });
  }
  dr.innerHTML = `<div class="ws-drawer-panel"><button class="btn subtle ws-drawer-x" data-wsclose aria-label="關閉">關閉</button>${entryHtml(x)}</div>`;
  dr.classList.add('open');
  setTimeout(() => dr.querySelector('[data-wsclose]')?.focus(), 30);
}
function closeDrawer() { $('#ws-drawer')?.classList.remove('open'); drawerWord = null; }
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && drawerWord) closeDrawer(); });

// ---------- 學習（一輪） ----------
function start(extra) {
  const due = dueList().sort((a, b) => S.w[a.w][1] - S.w[b.w][1]).slice(0, 120);
  const nNew = extra || newLeft();
  const fresh = freshList().slice(0, nNew);
  // 先複習幾個舊字暖身，再穿插新字；新字學完 3～4 題後會再考一次（當天複習）
  const queue = [];
  const rev = due.map((x) => ({ w: x.w, kind: 'test' }));
  queue.push(...rev.splice(0, 5));
  for (const x of fresh) { queue.push({ w: x.w, kind: 'learn' }); if (rev.length) queue.push(rev.shift()); }
  queue.push(...rev);
  if (!queue.length) return;
  run = { queue, i: 0, done: 0, ok: 0, again: {}, checked: !!S.check[today()] };
  openRun();
  draw();
}
function openRun() {
  let ov = $('#ws-run');
  if (!ov) {
    ov = document.createElement('div');
    ov.id = 'ws-run';
    ov.className = 'ws-run';
    document.body.append(ov);
    ov.addEventListener('click', onRunClick);
    ov.addEventListener('submit', (e) => { e.preventDefault(); checkTyped(); });
  }
  ov.classList.remove('hidden');
  document.body.classList.add('v7-open');
}
function closeRun() {
  $('#ws-run')?.classList.add('hidden');
  document.body.classList.remove('v7-open');
  run = null;
  flush();
  renderSpace();
}
const curItem = () => run.queue[run.i];
function modeOf(it) {
  if (it.kind === 'learn') return 'learn';
  if (S.mode !== 'mix') return S.mode;
  if (!it.mix) {
    const x = byW().get(it.w);
    const st = S.w[it.w]?.[0] || 0;
    // 越熟的字用越難的方式（翻卡、英→中 → 遮釋義、例句 → 聽音、中→英）
    const pool = st <= 1 ? ['flip', 'en', 'cover'] : st <= 3 ? ['en', 'context', 'cover', 'listen'] : ['zh', 'listen', 'context'];
    it.mix = pool[Math.floor(Math.random() * pool.length)];
    if (it.mix === 'context' && !x.ex.length) it.mix = 'en';
  }
  return it.mix;
}
function options(x) {
  const same = D.words.filter((y) => y !== x && y.deck === x.deck);
  const others = shuffle(same.length >= 3 ? same : D.words.filter((y) => y !== x)).slice(0, 3);
  return shuffle([x, ...others]).map((y) => y.w);
}

function draw() {
  if (run.i >= run.queue.length) return finish();
  const it = curItem();
  const x = byW().get(it.w);
  const mode = modeOf(it);
  if ((mode === 'listen' || mode === 'context') && !it.opts) it.opts = options(x);
  if (mode === 'context' && it.exi == null) it.exi = Math.floor(Math.random() * x.ex.length);
  const total = run.queue.length;
  const st = S.w[it.w];
  const tag = it.kind === 'learn' ? '新字' : it.retry ? '再考一次' : st && st[0] === 0 ? '當天複習' : `第 ${(st?.[0] || 0) + 1} 次複習`;
  $('#ws-run').innerHTML = `<div class="ws-run-box">
    <div class="ws-run-top">
      <button class="btn subtle" data-wsr="close">結束</button>
      <span class="ws-prog"><i style="width:${(run.i / total) * 100}%"></i></span>
      <span class="ws-muted">${run.i + 1}／${total}</span>
    </div>
    <div class="ws-run-modes" role="radiogroup" aria-label="記憶方式（可以隨時切換）">${MODES.map(([k, n, d]) => `<button class="ws-mode${S.mode === k ? ' on' : ''}" role="radio" aria-checked="${S.mode === k}" data-wsrm="${k}" title="${d}">${n}</button>`).join('')}</div>
    <div class="ws-run-tag"><span class="ws-pill">${tag}</span><span class="ws-pill ghost">${esc(D.decks.find((d) => d.id === x.deck)?.name || '')}</span>${it.kind !== 'learn' ? `<button class="ws-linkbtn" data-wsopen="${esc(x.w)}">看完整詞條</button>` : ''}</div>
    <div class="ws-run-card">${cardHtml(it, x, mode)}</div>
    <div class="ws-run-foot">${footHtml(it, mode)}</div>
  </div>`;
  if (!it.spoke && (mode === 'listen' || (mode === 'flip' && !it.revealed) || mode === 'learn')) { it.spoke = true; say(x.w, S.accent); }
  if (mode === 'zh' && !it.revealed) setTimeout(() => $('#ws-type')?.focus(), 40);
}

function cardHtml(it, x, mode) {
  const ipa = `<div class="ws-ipa center"><span>英 /${esc(x.uk)}/ ${sayBtn(x.w, '🔊', 'uk')}</span><span>美 /${esc(x.us)}/ ${sayBtn(x.w, '🔊', 'us')}</span></div>`;
  const answer = `<div class="ws-answer"><p class="ws-zh">${esc(x.zh)}</p><p class="ws-en">${esc(x.en)}</p><p class="ws-ex-en">${exHtml(x.ex[0][0])}</p><p class="ws-ex-zh">${esc(x.ex[0][1])}</p></div>`;
  if (mode === 'learn') return `<p class="ws-hint">新字：先讀一遍詞條，跟著唸，再看詞根怎麼組成。等一下會再考一次。</p>${entryHtml(x)}`;
  if (mode === 'flip') return `<div class="ws-flip${it.revealed ? ' back' : ''}" data-wsr="reveal" role="button" tabindex="0" aria-label="${it.revealed ? '' : '點一下翻面'}">
      <div class="ws-flip-front"><h2 class="ws-big">${esc(x.w)}</h2><span class="ws-pos">${esc(posText(x.pos))}</span>${ipa}${it.revealed ? '' : '<p class="ws-tap">點卡片翻面（或按空白鍵）</p>'}</div>
      ${it.revealed ? answer : ''}</div>`;
  if (mode === 'en') return `<h2 class="ws-big">${esc(x.w)}</h2><span class="ws-pos center">${esc(posText(x.pos))}</span>${ipa}
      <p class="ws-q">這個字是什麼意思？先在心裡說出中文。</p>${it.revealed ? answer : ''}`;
  if (mode === 'zh') return `<p class="ws-zh big">${esc(x.zh)}</p><span class="ws-pos center">${esc(posText(x.pos))}</span>
      <p class="ws-q">英文是哪個字？（提示：${esc(x.w[0])} 開頭，${x.w.length} 個字母）</p>
      <form class="ws-typebox"><input id="ws-type" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="可以打出來，也可以直接看答案" value="${esc(it.typed || '')}" ${it.revealed ? 'disabled' : ''}><button class="btn" ${it.revealed ? 'disabled' : ''}>對答案</button></form>
      ${it.revealed ? `${it.typed != null && it.typed !== '' ? `<p class="ws-typed ${it.typedOk ? 'ok' : 'bad'}">${it.typedOk ? '拼對了！' : `你拼的是 <s>${esc(it.typed)}</s>`}</p>` : ''}<h2 class="ws-big">${esc(x.w)}</h2>${ipa}<p class="ws-en center">${esc(x.en)}</p>` : ''}`;
  if (mode === 'listen') return `<button class="ws-listen" data-say="${esc(x.w)}" data-acc="${S.accent}" aria-label="再聽一次">🔊</button><p class="ws-q">聽發音，選出你聽到的字（可以再按喇叭）</p>${optsHtml(it, x)}${it.revealed ? answer : ''}`;
  if (mode === 'context') { const e = x.ex[it.exi]; return `<p class="ws-cloze">${exHtml(e[0], !it.revealed)}</p><p class="ws-ex-zh center">${esc(e[1])}</p><p class="ws-q">根據上下文，空格要填哪個字？（可能要換成適當的形式）</p>${optsHtml(it, x)}${it.revealed ? answer : ''}`; }
  if (mode === 'cover') return `<p class="ws-hint">釋義先遮起來：看單字和例句，主動回想意思，再點遮住的地方對答案。</p>${entryHtml(x, { hideDef: !it.revealed })}`;
  return '';
}
function optsHtml(it, x) {
  return `<div class="ws-opts">${it.opts.map((w) => { let c = ''; if (it.revealed) c = w === x.w ? 'ok' : w === it.picked ? 'bad' : 'dim'; return `<button class="ws-opt ${c}" data-wsopt="${esc(w)}" ${it.revealed ? 'disabled' : ''}>${esc(w)}</button>`; }).join('')}</div>`;
}
function footHtml(it, mode) {
  if (mode === 'learn') return '<button class="btn accent big" data-wsr="learned">記住了，下一個</button>';
  if (!it.revealed) {
    if (mode === 'listen' || mode === 'context') return '<button class="btn subtle" data-wsr="reveal">不知道，看答案</button>';
    return `<button class="btn accent big" data-wsr="reveal">${mode === 'flip' ? '翻面' : '看答案'}<small>空白鍵</small></button>`;
  }
  const hint = it.auto ? `<p class="ws-muted center">${it.auto === 'good' ? '答對了！不確定的話也可以改按「模糊」。' : '答錯了，建議按「忘了」，等一下會再考一次。'}</p>` : '';
  return `${hint}<div class="ws-rate">
    <button class="ws-r bad${it.auto === 'again' ? ' sug' : ''}" data-wsrate="again"><b>忘了</b><small>當天再考</small></button>
    <button class="ws-r mid" data-wsrate="hard"><b>模糊</b><small>${nextText(it.w, 'hard')}</small></button>
    <button class="ws-r good${it.auto === 'good' ? ' sug' : ''}" data-wsrate="good"><b>記得</b><small>${nextText(it.w, 'good')}</small></button></div>`;
}
function nextText(w, r) {
  const s = S.w[w]?.[0] || 0;
  if (r === 'good') { const k = Math.min(s + 1, DAYS.length - 1); return `${DAYS[k]} 天後`; }
  return s === 0 ? '當天再看' : '明天再看';
}

function reveal() {
  const it = curItem();
  if (!it || it.revealed) return;
  it.revealed = true;
  draw();
}
function checkTyped() {
  const it = curItem();
  const v = ($('#ws-type')?.value || '').trim();
  it.typed = v;
  it.typedOk = v.toLowerCase() === it.w.toLowerCase();
  if (v) it.auto = it.typedOk ? 'good' : 'again';
  reveal();
}
function rate(r) {
  const it = curItem();
  const w = it.w;
  const s = S.w[w] || [0, Date.now(), 0, 0, today()];
  if (r === 'good') {
    const k = Math.min(s[0] + 1, DAYS.length - 1);
    S.w[w] = [k, dayStart(DAYS[k]), s[2] + 1, s[3], s[4]];
    run.ok++;
  } else if (r === 'hard') {
    S.w[w] = [s[0], s[0] === 0 ? Date.now() + SAME_DAY_MIN * 60000 : dayStart(1), s[2], s[3], s[4]];
  } else {
    S.w[w] = [0, Date.now() + SAME_DAY_MIN * 60000, s[2], s[3] + 1, s[4]];
  }
  // 忘了、或新字還在第 0 階段就按模糊：這一輪裡隔幾題再考一次（同一個字最多再考 2 次）
  if ((r === 'again' || (r === 'hard' && S.w[w][0] === 0)) && (run.again[w] || 0) < 2) {
    run.again[w] = (run.again[w] || 0) + 1;
    run.queue.splice(Math.min(run.i + 4, run.queue.length), 0, { w, kind: 'test', retry: true });
  }
  if (!it.retry) (S.log[today()] ||= {}).r = (S.log[today()].r || 0) + 1;
  run.done++;
  next();
}
function learned() {
  const it = curItem();
  if (!S.w[it.w]) {
    S.w[it.w] = [0, Date.now() + SAME_DAY_MIN * 60000, 0, 0, today()];
    (S.log[today()] ||= {}).n = (S.log[today()].n || 0) + 1;
  }
  // 當天複習：隔 3～4 題再考一次
  run.queue.splice(Math.min(run.i + 4, run.queue.length), 0, { w: it.w, kind: 'test' });
  next();
}
function next() {
  save();
  run.i++;
  draw();
}
function finish() {
  const justChecked = tryCheckIn() && !run.checked;
  const sk = streak();
  $('#ws-run').innerHTML = `<div class="ws-run-box ws-finish">
    <h2>${justChecked ? '打卡成功！' : '這一輪完成了'}</h2>
    ${justChecked ? `<p class="ws-finish-streak"><b>${sk}</b> 天連續打卡</p>` : ''}
    <div class="ws-nums"><div><b>${run.done}</b><span>這一輪做了幾題</span></div><div><b>${run.ok}</b><span>按「記得」</span></div><div><b>${D.words.filter((x) => S.w[x.w] && S.w[x.w][1] < dayStart(2) && S.w[x.w][1] >= dayStart(1)).length}</b><span>明天要複習</span></div></div>
    <p class="ws-muted center">${goalDone() ? '今天的目標都完成了。' : dueTodayList().length ? `今天還有 ${dueTodayList().length} 個字等一下要複習（新字學完 ${SAME_DAY_MIN} 分鐘後會再出現）。` : ''}</p>
    <button class="btn accent big" data-wsr="close">回到詞彙空間</button>
  </div>`;
}

function onRunClick(e) {
  const sb = e.target.closest('[data-say]');
  if (sb) { e.stopPropagation(); return say(sb.dataset.say, sb.dataset.acc || S.accent); }
  const op = e.target.closest('[data-wsopen]');
  if (op) return openDrawer(op.dataset.wsopen);
  const rm = e.target.closest('[data-wsrm]');
  if (rm) { // 切換記憶方式：這一題還沒評分就直接換成新的方式重出
    S.mode = rm.dataset.wsrm;
    save();
    const it = curItem();
    if (it) { delete it.mix; if (it.kind !== 'learn') Object.assign(it, { revealed: false, picked: null, auto: null, typed: null, opts: null, exi: null, spoke: false }); }
    return draw();
  }
  const o = e.target.closest('[data-wsopt]');
  if (o) {
    const it = curItem();
    if (it.revealed) return;
    it.picked = o.dataset.wsopt;
    it.auto = it.picked === it.w ? 'good' : 'again';
    say(it.w, S.accent);
    return reveal();
  }
  if (e.target.closest('[data-uncover]')) return reveal();
  const r = e.target.closest('[data-wsrate]');
  if (r) return rate(r.dataset.wsrate);
  const a = e.target.closest('[data-wsr]')?.dataset.wsr;
  if (a === 'close') return closeRun();
  if (a === 'reveal') return reveal();
  if (a === 'learned') return learned();
}
document.addEventListener('keydown', (e) => {
  if (!run || $('#ws-run')?.classList.contains('hidden') || drawerWord) return;
  if (e.target.closest?.('input, textarea, select')) return;
  const it = curItem();
  if (!it) return;
  if (e.key === ' ' || e.key === 'Enter') {
    e.preventDefault();
    if (modeOf(it) === 'learn') return learned();
    if (!it.revealed) return reveal();
  }
  if (it.revealed && modeOf(it) !== 'learn') {
    if (e.key === '1') rate('again');
    if (e.key === '2') rate('hard');
    if (e.key === '3') rate('good');
  }
});

// ---------- 首頁的小卡 ----------
export async function spaceHomeCard(box) {
  if (!box) return;
  try { await load(); } catch { return; }
  const due = dueTodayList().length;
  const nNew = newLeft();
  const sk = streak();
  box.innerHTML = `<button class="ws-home" data-go="space">
    <span class="ws-home-main"><b>詞彙空間</b><small>${S.check[today()] ? '今天已打卡' : due || nNew ? `今天 ${due} 個複習、${nNew} 個新字` : '今天的目標完成了'}・日常用語和論文詞彙</small></span>
    <span class="ws-home-streak"><b>${sk}</b><small>天連續</small></span>
  </button>`;
}
