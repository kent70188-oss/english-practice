// 詞彙空間：日常用語和論文常見詞彙。每個字有英美音標、中英釋義、詞根詞綴、搭配、同反義、例句（tools/wordspace_src → wordspace.json）。
// 記憶模式可以在同一輪裡隨時切換；照艾賓浩斯遺忘曲線排複習（當天、1、2、4、7、15、30 天）；完成每天的目標自動打卡。
import { titleTabs } from './titletabs.js';
import { ctx, $, esc, speak, sayBtn as mini, markDaily, icon } from './ui.js';
import { v7Data, setProgressSource, openScene } from './v7000.js';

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
let V7 = null; // 7000 單字、場景單字、單字本（v7000.js）
let ALL = null; // 全部的字：詞彙空間的完整詞條＋7000／場景／單字本的基本資料
let STAGES = null; // 學習計畫的階段
let S = null; // 自己的進度
let tab = 'today';
let run = null; // 正在學的這一輪
let lib = { q: '', deck: 'all', st: 'all', n: 200 };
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

const LVN = ['', '國小～國中基礎', '國中', '高中', '高中', '高中（學測）', '高中進階（分科）'];
// 沒有完整詞條的字：例句裡把這個字（含變化形）用 {} 標出來，才能挖空、反白
function brace(sent, h) {
  const base = h.toLowerCase().replace(/[^a-z' -]/g, '');
  if (!base) return sent;
  const stem = base.length > 4 ? base.replace(/(e|y)$/, '') : base;
  const re = new RegExp(`\\b(${stem.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}[a-z]*)\\b`, 'i');
  return re.test(sent) ? sent.replace(re, '{$1}') : sent;
}
function buildAll() {
  const rich = new Map(D.words.map((x) => [x.w.toLowerCase(), x]));
  ALL = D.words.map((x) => Object.assign(x, { rich: true }));
  for (const v of V7?.LIST || []) {
    const k = v.w.toLowerCase();
    const r = rich.get(k) || rich.get((v.h || '').toLowerCase());
    if (r) { if (v.mine) r.mine = true; continue; }
    const ex = [];
    for (const e of (V7.EX?.[v.w] || []).slice(0, 3)) if (e[1]) ex.push([brace(e[1], v.h || v.w), e[2] || '', `考古題：${e[0]}`]);
    if (v.sx) ex.unshift([brace(v.sx[0], v.h || v.w), v.sx[1], '生活例句']);
    ALL.push({ w: v.w, h: v.h || v.w, pos: v.p || '', zh: v.sz || v.z || '', kk: v.k || '', ex, col: [], syn: [], ant: [], basic: true, mine: !!v.mine,
      deck: v.l > 0 ? 'v7-' + v.l : v.l === 0 ? 'scene' : 'mine', lv: v.l });
  }
  for (const x of ALL) if (x.mine && x.deck !== 'mine' && !x.rich) x.deck2 = 'mine';
  STAGES = [...D.decks.map((d) => ({ ...d, group: 'rich' })),
    { id: 'mine', name: '我的單字本', desc: '你自己加進單字本的字（優先排進每天的新字）', kind: '單字本', group: 'mine' },
    ...[1, 2, 3, 4, 5, 6].map((l) => ({ id: 'v7-' + l, name: `7000 單字第 ${l} 級`, desc: LVN[l], kind: '7000', group: 'v7' })),
    { id: 'scene', name: '場景單字', desc: '依生活場景分類的字，在「場景」分頁一個場景一個場景學', kind: '場景', group: 'scene' }];
  D._by = null;
}
const inStage = (x, id) => x.deck === id || (id === 'mine' && x.mine);
async function load() {
  if (!D) D = await (await fetch('wordspace.json')).json();
  if (!V7) { try { V7 = await v7Data(); } catch { V7 = { LIST: [], SCN: null, S: { words: {} }, EX: {} }; } }
  if (!ALL) buildAll();
  if (!S) {
    try { S = (await ctx.api.kvGet?.('wordspace')) || {}; } catch { S = {}; }
    S.w ||= {}; // 字: [階段, 下次複習時間(ms), 記得次數, 忘了次數, 第一次學的日期]
    S.log ||= {}; // 日期: { n: 新學幾個, r: 複習幾次 }
    S.check ||= {}; // 打卡的日期
    S.perDay ||= 10;
    S.mode ||= 'mix';
    S.accent ||= 'us';
    S.on ||= [...D.decks.map((d) => d.id), 'mine', ...(V7.S?.levels || [1, 2]).map((l) => 'v7-' + l)];
    // 以前「7000 單字測驗」的複習紀錄搬過來（只搬一次）：v7 第 s 階段的間隔＝這裡第 s+1 階段
    if (!S.v7moved) {
      for (const [w, v] of Object.entries(V7.S?.words || {})) {
        if (S.w[w] || !Array.isArray(v)) continue;
        const due = new Date((v[1] || today()) + 'T00:00:00').getTime();
        S.w[w] = [Math.min((v[0] || 0) + 1, DAYS.length - 1), isNaN(due) ? Date.now() : due, v[2] || 0, v[3] || 0, null];
      }
      S.v7moved = 1;
      save();
    }
  }
  // 場景單字的進度也看這裡（v7000.js 的 MASTER 是 4，這裡是 6）
  setProgressSource((w) => (S.w[w] ? [Math.max(0, S.w[w][0] - 2)] : undefined));
}
let saveT;
function save() { clearTimeout(saveT); saveT = setTimeout(() => ((saveT = null), ctx.api.kvSet?.('wordspace', S).catch(() => {})), 300); }
function flush() { if (saveT && S) { clearTimeout(saveT); saveT = null; ctx.api.kvSet?.('wordspace', S).catch(() => {}); } }
addEventListener('pagehide', flush);
document.addEventListener('visibilitychange', () => document.hidden && flush());

// ---------- 進度計算 ----------
const byW = () => (D._by ||= new Map(ALL.map((x) => [x.w, x])));
const dueList = () => ALL.filter((x) => S.w[x.w] && S.w[x.w][1] <= Date.now());
const dueTodayList = () => ALL.filter((x) => S.w[x.w] && S.w[x.w][1] < dayStart(1));
const newToday = () => S.log[today()]?.n || 0;
// 每天的新字：單字本的字先排，再照學習計畫的階段順序（只排有打勾的階段）
const freshList = () => {
  const seen = new Set();
  const out = [];
  for (const st of [STAGES.find((x) => x.id === 'mine'), ...STAGES.filter((x) => x.id !== 'mine')]) {
    if (!S.on.includes(st.id)) continue;
    for (const x of ALL) if (inStage(x, st.id) && !S.w[x.w] && !seen.has(x.w)) seen.add(x.w), out.push(x);
  }
  return out;
};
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
  const v = accent === 'uk' ? voiceFor(accent) : null; // 美式：speak() 會先播真人或 AI 錄音，沒有錄音才用手機語音
  if (v) speak(text, { voice: v });
  else speak(text);
}
const sayBtn = (text, label = '🔊', accent = '') => `<button class="ws-say" data-say="${esc(text)}" data-acc="${accent}" aria-label="唸出 ${esc(text)}">${label}</button>`;

// 例句：{單字} 變成粗體（或挖空）
const exHtml = (s, blank) => esc(s).replace(/\{([^{}]+)\}/g, (_, w) => (blank ? '<span class="ws-blank">＿＿＿＿</span>' : `<mark>${w}</mark>`));
const exPlain = (s) => s.replace(/[{}]/g, '');

// ---------- 完整詞條 ----------
const deckName = (x) => STAGES.find((d) => d.id === x.deck)?.name || '';
function basicEntryHtml(x, hideDef) {
  return `<article class="ws-entry">
    <header class="ws-entry-head">
      <div><h2 class="ws-word">${esc(x.w)}</h2><span class="ws-pos">${esc(posText(x.pos || ''))}</span></div>
      <span class="ws-st ws-st-${status(x)}">${{ new: '還沒學', learning: '學習中', master: '已記住' }[status(x)]}${S.w[x.w] && status(x) !== 'new' ? `・下次 ${fmtDate(S.w[x.w][1])}` : ''}</span>
    </header>
    <div class="ws-ipa">${x.kk ? `<span>KK ${esc(x.kk)}</span>` : ''}<span>英式 ${sayBtn(x.h, '🔊', 'uk')}</span><span>美式 ${sayBtn(x.h, '🔊', 'us')}</span></div>
    <div class="ws-def${hideDef ? ' ws-covered' : ''}" ${hideDef ? 'data-uncover tabindex="0" role="button" aria-label="點一下看釋義"' : ''}>
      <p class="ws-zh">${esc(x.zh)}</p>${hideDef ? '<span class="ws-cover-hint">先在心裡說出意思，再點一下看答案</span>' : ''}
    </div>
    ${x.ex.length ? `<section class="ws-sec"><h3>例句</h3>${x.ex.map((e) => `<div class="ws-ex"><p class="ws-ex-en">${exHtml(e[0])} ${sayBtn(exPlain(e[0]), '🔊')}</p>${e[1] ? `<p class="ws-ex-zh">${esc(e[1])}</p>` : ''}<span class="ws-ctx">${esc(e[2])}</span></div>`).join('')}</section>` : ''}
    <p class="ws-muted ws-basic-note">${esc(deckName(x))}。這個字的英式／美式音標、英文釋義、詞根詞綴、搭配和同反義詞還在整理中，會從常用的字先補。</p>
  </article>`;
}
function entryHtml(x, { hideDef = false } = {}) {
  if (x.basic) return basicEntryHtml(x, hideDef);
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
    <section class="ws-sec"><h3>常見搭配</h3><ul class="ws-col">${x.col.map((c) => `<li><span>${esc(c[0])} ${sayBtn(c[0])}</span><small>${esc(c[1])}</small></li>`).join('')}</ul></section>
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
  const tabs = [['today', '今天'], ['lib', '詞庫'], ['scene', '場景'], ['plan', '計畫']];
  box.innerHTML = `<header class="ws-head">
      <div>${titleTabs('space')}<p class="page-sub">共 ${ALL.length} 個字，照遺忘曲線複習，每天完成目標就打卡。</p></div>
      <div class="seg ws-tabs" role="tablist">${tabs.map(([k, n]) => `<button role="tab" data-wstab="${k}" aria-selected="${tab === k}">${n}</button>`).join('')}</div>
    </header>
    <div class="ws-body">${tab === 'today' ? todayHtml() : tab === 'lib' ? libHtml() : tab === 'scene' ? sceneHtml() : planHtml()}</div>`;
  box.onclick = onPageClick;
  box.oninput = (e) => {
    if (e.target.id === 'ws-q') { lib.q = e.target.value; lib.n = 200; $('#ws-list').innerHTML = libListHtml(); }
  };
  box.onchange = (e) => {
    if (e.target.id === 'ws-per') { S.perDay = +e.target.value; save(); renderSpace(); }
    if (e.target.id === 'ws-acc') { S.accent = e.target.value; save(); }
    const on = e.target.closest('[data-wson]');
    if (on) { const id = on.dataset.wson; S.on = on.checked ? [...new Set([...S.on, id])] : S.on.filter((x) => x !== id); save(); renderSpace(); }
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
  const story = storyOfDay();
  const half = dayRun();
  return `<div class="ws-grid">
    <section class="ws-card ws-goal">
      <h2 class="ws-card-title">今天的目標</h2>
      <div class="ws-nums">
        <div><b>${due}</b><span>要複習</span></div>
        <div><b>${nNew}</b><span>新字</span></div>
        <div><b>${doneAll}</b><span>今天已完成</span></div>
      </div>
      <div class="ws-bar" aria-label="今天完成 ${pctDone}%"><i style="width:${goalDone() ? 100 : pctDone}%"></i></div>
      ${half
        ? `<button class="btn accent big ws-go" data-ws="start">接著上次繼續<small>第 ${half.i}／${half.n} 題</small></button>`
        : due || nNew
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
    ${story ? `<section class="ws-card ws-story">
      <h2 class="ws-card-title">字的故事</h2>
      <p class="ws-story-word">${esc(story.w)}<small>${esc(story.zh)}</small></p>
      <p>${esc(story.ety)}</p>
      <button class="btn subtle" data-wsopen="${esc(story.w)}">看完整詞條</button>
    </section>` : ''}
  </div>`;
}
function storyOfDay() {
  const pool = D.words.filter((x) => x.ety.length > 40);
  return pool[Math.floor(dayStart() / 86400000) % pool.length];
}

function libHtml() {
  return `<div class="ws-lib">
    <div class="ws-lib-tools">
      <label class="search"><input id="ws-q" placeholder="搜尋英文、中文或詞根（例如 spect）" value="${esc(lib.q)}" aria-label="搜尋詞庫"></label>
      <div class="ws-filter">${[['all', '全部'], ['rich', '有完整詞條'], ['mine', '我的單字本'], ['v7', '7000 單字'], ['scene', '場景單字'], ...D.decks.map((d) => [d.id, d.name])].map(([k, n]) => `<button class="ws-fchip${lib.deck === k ? ' on' : ''}" data-wsdeck="${k}">${esc(n)}</button>`).join('')}</div>
      <div class="ws-filter">${[['all', '全部狀態'], ['new', '還沒學'], ['learning', '學習中'], ['master', '已記住']].map(([k, n]) => `<button class="ws-fchip${lib.st === k ? ' on' : ''}" data-wsst="${k}">${n}</button>`).join('')}</div>
    </div>
    <div class="ws-list" id="ws-list">${libListHtml()}</div>
  </div>`;
}
function libListHtml() {
  const q = lib.q.trim().toLowerCase();
  const inLib = (x) => lib.deck === 'all' || (lib.deck === 'rich' ? x.rich : lib.deck === 'v7' ? /^v7-/.test(x.deck) : lib.deck === 'mine' ? x.mine : x.deck === lib.deck);
  const list = ALL.filter((x) => inLib(x) && (lib.st === 'all' || status(x) === lib.st)
    && (!q || x.w.toLowerCase().includes(q) || x.zh.includes(q) || [x.pre, x.root, x.suf].some((p) => p && p.m.toLowerCase().includes(q))));
  if (!list.length) return '<p class="ws-empty">找不到符合的字。換個關鍵字或清除篩選試試。</p>';
  const more = list.length > lib.n ? `<button class="btn subtle ws-libmore" data-wslibmore>再顯示 ${Math.min(200, list.length - lib.n)} 個（共 ${list.length} 個）</button>` : '';
  return list.slice(0, lib.n).map((x) => `<button class="ws-row" data-wsopen="${esc(x.w)}"><span class="ws-dot ws-st-${status(x)}" aria-hidden="true"></span><b>${esc(x.w)}</b><span class="ws-row-pos">${esc(x.pos)}</span><span class="ws-row-zh">${esc(x.zh)}</span><span class="ws-row-deck">${esc(deckName(x))}</span></button>`).join('') + more;
}

function sceneHtml() {
  const SCN = V7?.SCN;
  if (!SCN?.scenes?.length) return '<p class="ws-empty">讀不到場景單字。</p>';
  const stat = (sc) => ({ got: sc.items.filter((x) => S.w[x.w]).length, all: sc.items.length });
  const next = SCN.scenes.find((sc) => stat(sc).got < sc.items.length);
  return `<p class="ws-muted">依生活場景記單字：同一個場景的字一起學比較好記。點一個場景先看整頁、聽發音，再按「開始學」用同一套記憶方式背，學過的字一樣照遺忘曲線回來複習。</p>
    ${SCN.groups.map((g) => { const list = SCN.scenes.filter((sc) => sc.group === g.id); return list.length ? `<section class="ws-sgroup"><h3>${esc(g.name)}</h3><div class="ws-scenes">${list.map((sc) => { const st = stat(sc); return `<button class="ws-scene${st.got === st.all ? ' done' : ''}${sc === next ? ' next' : ''}" data-wsscene="${esc(sc.id)}"><span class="ws-sicon" aria-hidden="true">${sc.icon}</span><span><b>${esc(sc.name)}</b><small>${st.got === st.all ? '已學完' : st.got ? `學了 ${st.got}／${st.all}` : `${st.all} 個字`}${sc === next ? '・建議下一個' : ''}</small></span></button>`; }).join('')}</div></section>` : ''; }).join('')}`;
}
function planHtml() {
  let day = today();
  let carry = newToday(); // 今天已經學的新字也算在今天的額度裡
  const order = [STAGES.find((x) => x.id === 'mine'), ...STAGES.filter((x) => x.id !== 'mine')];
  const stages = order.map((d, i) => {
    const all = ALL.filter((x) => inStage(x, d.id));
    const got = all.filter((x) => S.w[x.w]).length;
    const master = all.filter((x) => status(x) === 'master').length;
    const left = all.length - got;
    let end = null;
    if (left && S.on.includes(d.id)) {
      let n = left;
      while (n > 0) { const room = S.perDay - carry; if (room <= 0) { day = addDays(day, 1); carry = 0; continue; } const take = Math.min(room, n); n -= take; carry += take; }
      end = day;
    }
    return { d, i, all: all.length, got, master, end };
  });
  const cur = stages.find((s) => s.all && s.got < s.all && S.on.includes(s.d.id));
  const finish = stages.filter((s) => s.end).at(-1)?.end;
  const heat = [...Array(16 * 7)].map((_, i) => addDays(today(), i - (16 * 7 - 1)));
  return `<div class="ws-plan">
    <section class="ws-card">
      <h2 class="ws-card-title">階段學習計畫</h2>
      <p class="ws-muted">每天 ${S.perDay} 個新字，照下面的順序學（打勾的階段才會排進每天的新字；你的單字本最優先）。${finish ? `照這個速度，預計 ${md(finish)} 學完全部新字；之後只要複習。` : '全部的字都學過了，接下來照遺忘曲線複習就好。'}</p>
      <ol class="ws-stages">${stages.filter((s) => s.all).map((s, k) => `<li class="${s === cur ? 'now' : s.got === s.all ? 'done' : ''}${S.on.includes(s.d.id) ? '' : ' off'}">
        <label class="ws-stage-on"><input type="checkbox" data-wson="${s.d.id}" ${S.on.includes(s.d.id) ? 'checked' : ''} aria-label="把「${esc(s.d.name)}」排進每天的新字"><span class="ws-stage-n">${k + 1}</span></label>
        <div class="ws-stage-body"><div class="ws-stage-top"><b>${esc(s.d.name)}</b><span class="ws-kind">${esc(s.d.kind)}</span><span class="ws-stage-st">${s.got === s.all ? '已學完' : !S.on.includes(s.d.id) ? '不排新字' : s === cur ? '進行中' : '還沒開始'}</span></div>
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
  if (e.target.closest('[data-wslibmore]')) { lib.n += 200; $('#ws-list').innerHTML = libListHtml(); return; }
  const sc = e.target.closest('[data-wsscene]');
  if (sc) return openScene(sc.dataset.wsscene);
  const dk = e.target.closest('[data-wsdeck]');
  if (dk) { lib.deck = dk.dataset.wsdeck; lib.n = 200; return renderSpace(); }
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
// 背到一半離開、關掉 App：記住這一輪的題目和做到第幾題，再按「開始」就從同一題接著做。
// 每天的學習只接當天的；場景單字、單字本各記各的，放 7 天
const RUN_KEY = 'ep-wsrun';
const runKey = (only, practice) => (only ? `${practice ? 'p' : 'l'}:${[...only].map((w) => String(w).toLowerCase()).sort().join('|')}` : 'day');
function runsRead() {
  let a = {};
  try { a = JSON.parse(localStorage.getItem(RUN_KEY) || '{}') || {}; } catch {}
  for (const [k, r] of Object.entries(a)) if (!Array.isArray(r?.queue) || (k === 'day' ? r.day !== today() : Date.now() - r.at > 7 * 86400000)) delete a[k];
  return a;
}
function runsWrite(a) { try { localStorage.setItem(RUN_KEY, JSON.stringify(a)); } catch {} }
function saveRun() {
  if (!run) return;
  const a = runsRead();
  if (run.i >= run.queue.length) delete a[run.key];
  else if (run.i > 0 || run.queue[0].revealed) a[run.key] = { day: run.day, at: Date.now(), queue: run.queue, i: run.i, done: run.done, ok: run.ok, again: run.again };
  runsWrite(a);
}
function loadRun(key) {
  const r = runsRead()[key];
  if (!r) return null;
  const known = byW();
  const before = r.queue.slice(0, r.i).filter((q) => known.has(q.w)).length; // 中途從單字本刪掉的字跳過
  const queue = r.queue.filter((q) => known.has(q.w));
  if (before >= queue.length) return null;
  queue[before].spoke = false;
  return { key, day: r.day, queue, i: before, done: r.done || 0, ok: r.ok || 0, again: r.again || {}, checked: !!S.check[today()] };
}
// 「開始」按鈕上的字：這一輪做到一半就顯示第幾題
const dayRun = () => { const r = loadRun('day'); return r && { i: r.i + 1, n: r.queue.length }; };

function start(extra, only, practice) {
  const key = runKey(only, practice);
  const saved = loadRun(key);
  if (saved) { run = saved; openRun(); return draw(); }
  const pick = only ? new Set(only.map((w) => String(w).toLowerCase())) : null;
  const pk = (x) => pick.has(x.w.toLowerCase()) || pick.has((x.h || '').toLowerCase());
  const due = (pick ? (practice ? ALL.filter((x) => pk(x) && S.w[x.w]) : dueList().filter(pk)) : dueList()).sort((a, b) => S.w[a.w][1] - S.w[b.w][1]).slice(0, 120);
  const nNew = pick ? 999 : extra || newLeft();
  const fresh = (pick ? ALL.filter((x) => pk(x) && !S.w[x.w]) : freshList()).slice(0, nNew);
  // 先複習幾個舊字暖身，再穿插新字；新字學完 3～4 題後會再考一次（當天複習）
  const queue = [];
  const rev = due.map((x) => ({ w: x.w, kind: 'test' }));
  queue.push(...rev.splice(0, 5));
  for (const x of fresh) { queue.push({ w: x.w, kind: 'learn' }); if (rev.length) queue.push(rev.shift()); }
  queue.push(...rev);
  if (!queue.length) return;
  run = { key, day: today(), queue, i: 0, done: 0, ok: 0, again: {}, checked: !!S.check[today()] };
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
    if (it.mix === 'context' && !hasCloze(x)) it.mix = 'en';
  }
  return it.mix;
}
const hasCloze = (x) => x.ex.some((e) => /\{/.test(e[0]));
function options(x) {
  const same = ALL.filter((y) => y !== x && y.deck === x.deck);
  const others = shuffle(same.length >= 3 ? same : ALL.filter((y) => y !== x)).slice(0, 3);
  return shuffle([x, ...others]).map((y) => y.w);
}

function draw() {
  saveRun();
  if (run.i >= run.queue.length) return finish();
  const it = curItem();
  const x = byW().get(it.w);
  const mode = modeOf(it);
  if ((mode === 'listen' || mode === 'context') && !it.opts) it.opts = options(x);
  if (mode === 'context' && it.exi == null) { const ok = x.ex.map((e, i) => (/\{/.test(e[0]) ? i : -1)).filter((i) => i >= 0); it.exi = ok.length ? ok[Math.floor(Math.random() * ok.length)] : -1; }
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
    <div class="ws-run-tag"><span class="ws-pill">${tag}</span><span class="ws-pill ghost">${esc(deckName(x))}</span>${it.kind !== 'learn' ? `<button class="ws-linkbtn" data-wsopen="${esc(x.w)}">看完整詞條</button>` : ''}</div>
    <div class="ws-run-card">${cardHtml(it, x, mode)}</div>
    <div class="ws-run-foot">${footHtml(it, mode)}</div>
  </div>`;
  if (!it.spoke && (mode === 'listen' || (mode === 'flip' && !it.revealed) || mode === 'learn')) { it.spoke = true; say(x.h || x.w, S.accent); }
  if (mode === 'zh' && !it.revealed) setTimeout(() => $('#ws-type')?.focus(), 40);
}

function cardHtml(it, x, mode) {
  const ipa = x.basic ? `<div class="ws-ipa center">${x.kk ? `<span>KK ${esc(x.kk)}</span>` : ''}<span>英式 ${sayBtn(x.h, '🔊', 'uk')}</span><span>美式 ${sayBtn(x.h, '🔊', 'us')}</span></div>`
    : `<div class="ws-ipa center"><span>英 /${esc(x.uk)}/ ${sayBtn(x.w, '🔊', 'uk')}</span><span>美 /${esc(x.us)}/ ${sayBtn(x.w, '🔊', 'us')}</span></div>`;
  const answer = `<div class="ws-answer"><p class="ws-zh">${esc(x.zh)}</p>${x.en ? `<p class="ws-en">${esc(x.en)}</p>` : ''}${x.ex[0] ? `<p class="ws-ex-en">${exHtml(x.ex[0][0])} ${sayBtn(exPlain(x.ex[0][0]))}</p><p class="ws-ex-zh">${esc(x.ex[0][1])}</p>` : ''}</div>`;
  if (mode === 'learn') return `<p class="ws-hint">新字：先讀一遍詞條，跟著唸，再看詞根怎麼組成。等一下會再考一次。</p>${entryHtml(x)}`;
  if (mode === 'flip') return `<div class="ws-flip${it.revealed ? ' back' : ''}" data-wsr="reveal" role="button" tabindex="0" aria-label="${it.revealed ? '' : '點一下翻面'}">
      <div class="ws-flip-front"><h2 class="ws-big">${esc(x.w)}</h2><span class="ws-pos">${esc(posText(x.pos))}</span>${ipa}${it.revealed ? '' : '<p class="ws-tap">點卡片翻面（或按空白鍵）</p>'}</div>
      ${it.revealed ? answer : ''}</div>`;
  if (mode === 'en') return `<h2 class="ws-big">${esc(x.w)}</h2><span class="ws-pos center">${esc(posText(x.pos))}</span>${ipa}
      <p class="ws-q">這個字是什麼意思？先在心裡說出中文。</p>${it.revealed ? answer : ''}`;
  if (mode === 'zh') return `<p class="ws-zh big">${esc(x.zh)}</p><span class="ws-pos center">${esc(posText(x.pos))}</span>
      <p class="ws-q">英文是哪個字？（提示：${esc(x.w[0])} 開頭，${x.w.length} 個字母）</p>
      <form class="ws-typebox"><input id="ws-type" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="可以打出來，也可以直接看答案" value="${esc(it.typed || '')}" ${it.revealed ? 'disabled' : ''}><button class="btn" ${it.revealed ? 'disabled' : ''}>對答案</button></form>
      ${it.revealed ? `${it.typed != null && it.typed !== '' ? `<p class="ws-typed ${it.typedOk ? 'ok' : 'bad'}">${it.typedOk ? '拼對了！' : `你拼的是 <s>${esc(it.typed)}</s>`}</p>` : ''}<h2 class="ws-big">${esc(x.w)}</h2>${ipa}${x.en ? `<p class="ws-en center">${esc(x.en)}</p>` : ''}` : ''}`;
  if (mode === 'listen') return `<button class="ws-listen" data-say="${esc(x.w)}" data-acc="${S.accent}" aria-label="再聽一次">🔊</button><p class="ws-q">聽發音，選出你聽到的字（可以再按喇叭）</p>${optsHtml(it, x)}${it.revealed ? answer : ''}`;
  if (mode === 'context' && it.exi < 0) return `<p class="ws-hint">這個字還沒有可以挖空的例句，先用「英→中」的方式。</p><h2 class="ws-big">${esc(x.w)}</h2>${ipa}${it.revealed ? answer : ''}`;
  if (mode === 'context') { const e = x.ex[it.exi]; return `<p class="ws-cloze">${exHtml(e[0], !it.revealed)}${it.revealed ? ` ${sayBtn(exPlain(e[0]))}` : ''}</p><p class="ws-ex-zh center">${esc(e[1])}</p><p class="ws-q">根據上下文，空格要填哪個字？（可能要換成適當的形式）</p>${optsHtml(it, x)}${it.revealed ? answer : ''}`; }
  if (mode === 'cover') return `<p class="ws-hint">釋義先遮起來：看單字和例句，主動回想意思，再點遮住的地方對答案。</p>${entryHtml(x, { hideDef: !it.revealed })}`;
  return '';
}
function optsHtml(it, x) {
  return `<div class="ws-opts">${it.opts.map((w) => { let c = ''; if (it.revealed) c = w === x.w ? 'ok' : w === it.picked ? 'bad' : 'dim'; return it.revealed ? `<div class="ws-opt opt-done ${c}">${esc(w)}</div>` : `<button class="ws-opt" data-wsopt="${esc(w)}">${esc(w)}</button>`; }).join('')}</div>`;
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
    <button class="btn accent big" data-wsr="close">回到背單字</button>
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
  if (!run || $('#ws-run')?.classList.contains('hidden') || $('#ws-run')?.style.display === 'none' || drawerWord) return;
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

// ---------- 首頁：今日時事 ----------
// 整篇文章（data/news.json，自動更新抓 Global Voices，CC BY 3.0）＋自己寫的短篇（wordspace.json 的 news），都只留最近 5 天
const NEWS_URL = window.EP_WEB ? 'data/news.json' : 'https://kent70188-oss.github.io/english-practice/data/news.json';
const NEWS_DAYS = 5;
let NEWS = null; // [{ full: true, … } 整篇｜{ topic, story, exp, … } 短篇]，新的在前面
let newsZh = true;
async function loadNews() {
  await load();
  if (NEWS) return NEWS;
  let full = [];
  let ok = true;
  try { const r = await fetch(NEWS_URL, { cache: 'no-cache' }); full = r.ok ? (await r.json()).items || [] : []; } catch { ok = false; }
  const edge = addDays(today(), -(NEWS_DAYS - 1));
  const short = (D.news || []).filter((n) => n.date <= today()).sort((a, b) => (a.date < b.date ? 1 : -1)).filter((n, i) => n.date >= edge || (!full.length && i < 5));
  const list = [...full.map((n) => ({ ...n, full: true })), ...short].sort((a, b) => (a.date === b.date ? !!b.full - !!a.full : a.date < b.date ? 1 : -1));
  if (ok) NEWS = list;
  return list;
}
const newsDay = (d) => d.slice(5).replace('-', '/');
const newsTitle = (n) => (n.full ? n.zh || n.title : n.topic);
export async function homeNewsCard(box) {
  if (!box) return;
  let list;
  try { list = await loadNews(); } catch { return; }
  const n = list[0];
  if (!n) return (box.innerHTML = '');
  const lead = n.full ? n.lines.find((l) => !l.h)?.en : n.story?.[0]?.[0];
  const key = list.find((x) => x.exp);
  box.innerHTML = `<section class="hm-card hm-news" data-wsnews="0" role="button" tabindex="0">
    <div class="hm-card-h"><h2>今日時事</h2><span class="hm-src">${esc(newsDay(n.date))}</span></div>
    <p class="hm-news-title">${esc(newsTitle(n))}</p>
    ${lead ? `<p class="hm-news-lead">${esc(lead)} ${mini(lead)}</p>` : ''}
    ${key ? `<p class="hm-news-key"><span>今天的表達</span><b>${esc(key.exp)} ${mini(key.exp.split(' / ')[0])}</b>${esc(key.zh)}</p>` : ''}
    <button class="btn gray hm-go" data-wsnews="0">${n.full ? `看整篇（中英對照，約 ${n.words} 字）` : '看內容（中英對照）'}</button>
    <button class="btn subtle hm-go hm-newsall" data-wsnewsall>全部新聞（${list.length} 篇）</button>
  </section>`;
}
// 內文一段一段連著排（不做格子）：上面整段英文、下面整段中文；點一句唸那一句，段落後面的喇叭唸整段
const newsPara = (ls) => {
  const zh = ls.map((l) => l.zh).join('');
  return `<div class="ws-np"><p class="ws-np-en">${ls.map((l) => `<span data-newsay>${esc(l.en)}</span>`).join(' ')} ${sayBtn(ls.map((l) => l.en).join(' '))}</p>${zh && newsZh ? `<p class="ws-np-zh">${esc(zh)}</p>` : ''}</div>`;
};
function fullHtml(n) {
  const out = [];
  let cur = [];
  const flush = () => { if (cur.length) out.push(newsPara(cur)); cur = []; };
  for (const l of n.lines) {
    if (l.h) { flush(); out.push(`<h3 class="ws-news-sub">${esc(l.en)}${l.zh && newsZh ? `<small>${esc(l.zh)}</small>` : ''}</h3>`); continue; }
    cur.push(l);
    if (l.p) flush();
  }
  flush();
  return `<p class="ws-news-en">${esc(n.title)} ${sayBtn(n.title)}</p>
    <p class="ws-news-by">${esc(n.by)}・Global Voices・約 ${n.words} 字</p>
    <div class="ws-newsbody">${out.join('')}</div>
    <p class="ws-news-src">文章來自 <a href="#" data-open="${esc(n.url)}">Global Voices 原文</a>，作者 ${esc(n.by)}，依 <a href="#" data-open="https://creativecommons.org/licenses/by/3.0/">CC BY 3.0</a> 授權轉載；圖片和連結沒有放，中文是自動翻譯。</p>`;
}
const shortHtml = (n) => `<div class="ws-newsbody">${newsPara((n.story || []).map((x) => ({ en: x[0], zh: x[1] })))}</div>
    <section class="ws-keybox"><span class="hm-eyebrow">今天的表達</span><p class="ws-key-exp">${esc(n.exp)} ${sayBtn(n.exp.split(' / ')[0])}</p><p class="ws-key-zh">${esc(n.zh)}</p><p>${esc(n.note)}</p>
      <p class="ws-ex-en">${exHtml(n.ex[0])} ${sayBtn(exPlain(n.ex[0]))}</p><p class="ws-ex-zh">${esc(n.ex[1])}</p></section>
    <p class="ws-news-src">這則是 App 參考新聞報導、用自己的話寫的短文；新聞來源：${esc(n.src)}。</p>`;
// 上面固定一排：全部新聞／上一篇／下一篇／中文開關／關閉
const newsTool = (attr, ic, text, cls = '') => `<button class="rd-tool ${cls}" ${attr}><span class="ic">${icon(ic)}</span><span>${text}</span></button>`;
function newsBar(i) {
  const list = i < 0;
  return `<div class="ws-newsbar">${list ? '<b class="ws-newsbar-t">全部新聞</b>' : `${newsTool('data-wsnewsall', 'list', '全部新聞')}
    ${newsTool(i > 0 ? `data-wsnews="${i - 1}"` : 'disabled', 'back', '上一篇')}${newsTool(i < NEWS.length - 1 ? `data-wsnews="${i + 1}"` : 'disabled', 'back', '下一篇', 'flip')}
    ${newsTool(`data-wsnewszh aria-pressed="${newsZh}"`, 'words', newsZh ? '只看英文' : '顯示中文', newsZh ? '' : 'on')}`}${newsTool('data-wsclose', 'x', '關閉')}</div>`;
}
function newsRows() {
  let day = '';
  return NEWS.map((x, k) => {
    const head = x.date !== day ? `<h3 class="ws-news-day">${x.date === today() ? '今天' : esc(newsDay(x.date))}</h3>` : '';
    day = x.date;
    return `${head}<button class="ws-newsrow${k === newsAt ? ' on' : ''}" data-wsnews="${k}"><b>${esc(newsTitle(x))}</b>${x.full ? `<span lang="en">${esc(x.title)}</span>` : ''}<small>${x.full ? `整篇・約 ${x.words} 字` : `短文・學 ${esc(x.exp)}`}</small></button>`;
  }).join('');
}
let newsAt = -1;
function newsDrawer(html, top = 0) {
  let dr = $('#ws-drawer');
  if (!dr) { openDrawer(D.words[0].w); dr = $('#ws-drawer'); }
  drawerWord = 'news';
  dr.innerHTML = `<div class="ws-drawer-panel ws-newsp">${html}</div>`;
  dr.classList.add('open');
  dr.querySelector('.ws-drawer-panel').scrollTop = top;
}
const openNewsList = () => newsDrawer(`${newsBar(-1)}<p class="ws-news-by">保留最近 ${NEWS_DAYS} 天，共 ${NEWS.length} 篇</p>${newsRows()}`);
function openNews(i, keep) {
  const n = NEWS?.[i];
  if (!n) return;
  newsAt = i;
  const next = NEWS[i + 1];
  newsDrawer(`${newsBar(i)}
    <span class="ws-news-date">${esc(newsDay(n.date))}　第 ${i + 1}／${NEWS.length} 篇</span>
    <h2 class="ws-news-h">${esc(newsTitle(n))}</h2>
    ${n.full ? fullHtml(n) : shortHtml(n)}
    ${next ? `<button class="ws-newsnext" data-wsnews="${i + 1}"><small>下一篇</small><b>${esc(newsTitle(next))}</b></button>` : ''}
    <button class="btn subtle ws-newsall" data-wsnewsall>看全部新聞</button>`, keep ? $('.ws-newsp')?.scrollTop || 0 : 0);
}
document.addEventListener('click', async (e) => {
  const s = e.target.closest('[data-newsay]');
  if (s && !getSelection().toString().trim()) return say(s.textContent, S.accent);
  if (e.target.closest('[data-wsnewszh]')) return (newsZh = !newsZh), openNews(newsAt, true);
  const all = e.target.closest('[data-wsnewsall]');
  const b = e.target.closest('[data-wsnews]');
  if (!all && (!b || e.target.closest('[data-say], [data-speak]') || (!e.target.closest('button') && getSelection().toString().trim()))) return; // 正在反白查字，不要打開
  NEWS ||= await loadNews();
  if (all) return openNewsList();
  openNews(+b.dataset.wsnews);
});
export async function wsToday() {
  await load();
  return { due: dueTodayList().length, nNew: newLeft(), checked: !!S.check[today()], streak: streak(), half: dayRun(), fresh: freshList().length };
}
export async function wsStart(extra = 0) { await load(); start(extra); }

// 場景單字「開始學」、單字頁「用卡片背」都交給這裡
document.addEventListener('ws-start', async (e) => {
  await load();
  start(0, e.detail.words, e.detail.practice);
});
// 字典查到的字如果有完整詞條，字典畫面底下可以展開看（字根、詞源、搭配、例句）
export async function wsRichHtml(word) {
  await load();
  const k = String(word || '').toLowerCase();
  const x = ALL.find((y) => y.rich && (y.w.toLowerCase() === k || (y.h || '').toLowerCase() === k));
  return x ? entryHtml(x) : '';
}
export async function startWords(words) {
  await load();
  start(0, words, true);
}
