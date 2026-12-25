import { makeCloud } from './cloud.js';
import { extraBreaks, cnQuotes, pieces } from './paras.js';
import { typeBtn, closeType } from './rdtype.js';
import { pdfjsLib, needPdf } from './pdf.js';
import { ready } from './bridge.js';
import {
  extractPages,
  parseCapAnswerKey,
  parseGenericAnswerKey,
  parseManualKey,
  parseInlineKey, parseScriptMasks,
  parsePaper,
  parseOptionPositions, parseBlankPositions, buildLines, parseCorpus,
  parseQuestionTexts,
  classifyQuestion,
  detailOf,
  buildExam,
  grade,
  accepts,
  answerText,
} from './parser.js';
import { keyNote, keyOf, scanPos, SECTIONS } from './keys.js';
import { planAnswerRows, shiftOf } from './answerrows.js';
import { GRAMMAR } from './grammar.js';
import { sayBtn, nav, navPush, navBack, ctx, state, EXAMS, isHigh, $, $$, esc, errMsg, setStatus, toastError, fmtTime, pct, icon, fillIcons, applyTheme, applyColor, speak, englishVoices, dailyGet, markDaily, isSeen, markSeen, trackDone, statAdd } from './ui.js';
import { wordsOf, lineWeight, envelope, findPauses, alignLines, applyAnchors, wordTimes, alignWords, extraLines } from './align.js';
import { renderWrong, initWrong } from './wrong.js';
import { renderWords } from './words.js';
import { renderLessons } from './lessons.js';
import { TAB_IN, titleTabs } from './titletabs.js';
import { drawUpdates } from './updates.js';
import { initWebUpdate } from './webupdate.js';
import { initNowPlaying } from './nowplaying.js';
import { quoteHtml, quoteClick } from './quotes.js';
import './pop.js';
import { loadCorpus, scanAll } from './corpus.js';
import { weekReport } from './v7000.js';
import { renderSpace, homeNewsCard, wsToday, wsStart } from './wordspace.js';
import { initMyBooks, isMy, listMy, syncMy, myFailed, myCached, getMyChapter, deleteMy, importFile, translateLoop, loadFixes, fixOf, saveLine, retranslate, translateFirst, redoChapter, bookNames, saveNames, exportBook, renameMy, focusBook, myState, retryNow, dupeBooks, mergeDupes, wasDup } from './mybooks.js';

const PDF_OPTS = {
  cMapUrl: new URL('./vendor/pdfjs/cmaps/', location.href).href,
  cMapPacked: true,
  standardFontDataUrl: new URL('./vendor/pdfjs/standard_fonts/', location.href).href,
  wasmUrl: new URL('./vendor/pdfjs/wasm/', location.href).href,
};
let api;

// ---------- 全螢幕（作答專注） ----------
let full = false;
async function setFull(on) {
  if (full === !!on) return;
  full = !!on;
  try { await api?.setFullscreen(full); } catch {}
  if (state.cur) { renderCmdbar(); await rerenderKeepScroll(); }
}
document.addEventListener('keydown', (e) => {
  if (!state.cur) return;
  if (e.key === 'F11') { e.preventDefault(); setFull(!full); }
  if (e.key === 'Escape' && full) setFull(false);
});

// ---------- 導覽 ----------
const PAGES = ['home', 'library', 'wrong', 'words', 'space', 'listen', 'lessons', 'read', 'video', 'history', 'settings', 'exam'];
let curTab = 'home', tabbed = false; // tabbed：已經切過頁（剛打開就點選單時，開好後不要跳回首頁）
export function showTab(tab, { fromBack = false } = {}) {
  if (!fromBack && curTab && curTab !== tab) navPush();
  curTab = tab;
  tabbed = true;
  for (const b of $$('#nav button, .nav-items.bottom button')) {
    if (b.dataset.tab === (TAB_IN[tab] || tab)) b.setAttribute('aria-current', 'page');
    else b.removeAttribute('aria-current');
  }
  // 手機下方選單可以左右滑：把目前這一項移到中間
  const nav = $('#nav'), cur = $('#nav > [aria-current="page"]');
  if (cur && nav.scrollWidth > nav.clientWidth) {
    // 目標要夾在頭尾之間：iPhone 捲到負的位置會停在那裡，選單左邊空一塊
    const n = nav.getBoundingClientRect(), c = cur.getBoundingClientRect(), max = nav.scrollWidth - nav.clientWidth;
    const to = Math.min(max, Math.max(0, nav.scrollLeft + c.left + c.width / 2 - n.left - n.width / 2));
    nav.scrollTo({ left: to, behavior: 'smooth' });
    clearTimeout(nav._fix);
    nav._fix = setTimeout(() => { if (nav.scrollLeft < 0 || nav.scrollLeft > max) nav.scrollLeft = to; }, 600);
  }
  // 「查字典」和「背單字」共用同一個畫面
  const view = tab === 'dict' ? 'words' : tab;
  if (tab === 'dict') state.words.tab = 'dict';
  else if (tab === 'words' && state.words.tab === 'dict') Object.assign(state.words, { tab: 'word', selected: null, adhoc: false, query: '', dictHits: [] });
  for (const v of PAGES) $(`#view-${v}`).classList.toggle('hidden', v !== view);
  $('#to-top').classList.add('hidden');
  // 作答時隱藏左邊選單，整個版面只留考卷
  document.body.classList.toggle('exam-focus', tab === 'exam');
  if (tab !== 'read') { rdFull(false); closeType(); }  // 離開閱讀就結束閱讀全螢幕
  if (tab !== 'exam') setFull(false);
  if (tab === 'home') renderHome();
  if (tab === 'library') renderLibrary();
  if (tab === 'wrong') renderWrong();
  if (tab === 'words' || tab === 'dict') renderWords();
  if (tab === 'space') renderSpace();
  if (tab === 'history') renderHistory();
  if (tab === 'settings' && deskCloud) deskCloud.mount($('#cloud-box-desk'));
  if (tab === 'listen') renderListen();
  if (tab === 'video') renderVideos();
  if (tab === 'lessons') renderLessons();
  if (tab === 'read') renderRead();
  if (tab === 'settings') renderSettings();
  updateBadges();
}
export function updateBadges() {
  const wrong = Object.values(state.book || {}).filter((i) => !i.mastered).length; // 還沒背熟的錯題
  for (const t of ['library', 'wrong', 'history']) $(`#ttl-${t}`).innerHTML = titleTabs(t, { wrong });
}
// 頁面裡的「到某一頁」按鈕（標題列的切換）
document.addEventListener('click', (e) => {
  const g = e.target.closest('[data-gotab]');
  if (g && g.dataset.gotab !== curTab && confirmLeave()) showTab(g.dataset.gotab);
});
$$('.nav button[data-tab]').forEach((b) =>
  b.addEventListener('click', () => {
    if (b.dataset.tab === 'listen') return toggleListenSub(); // 「聽力」點一下展開下面的分類
    if (!confirmLeave()) return;
    leaveExam();
    showTab(b.dataset.tab);
  })
);
function confirmLeave() {
  return !(state.cur && !state.cur.submitted) || confirm('要離開這份試卷嗎？作答進度會自動保存。');
}

// ---------- 首頁 ----------
// ---------- 首頁「今日任務」：單字複習、聽一集或看一支影片、一課教學或句子複習 ----------
const TASKS = [
  ['words', '背單字', '完成今天的複習和新字', 'space'],
  ['listen', '聽一集或看一支影片', 'Podcast、閱讀、影片都算（聽滿 1 分鐘）', 'listen'],
  ['lesson', '一課教學或句子複習', '做完一課的小測驗，或複習到期的句子', 'lessons'],
];
function todayHtml() {
  const d = dailyGet();
  const n = TASKS.filter(([k]) => d[k]).length;
  return `<section class="today-card${n === 3 ? ' all' : ''}"><div class="today-head"><b>今日任務</b><span>${n === 3 ? '🎉 今天 3 項都完成了！' : `完成 ${n}／3 項`}</span></div>
    ${TASKS.map(([k, name, desc, go]) => `<button class="today-item${d[k] ? ' done' : ''}" data-today="${go}"><span class="today-ck">${d[k] ? '✓' : ''}</span><span><b>${name}</b><small>${desc}</small></span></button>`).join('')}</section>`;
}
document.addEventListener('ep-daily', () => { const b = $('#today-box'); if (b) b.innerHTML = todayHtml(); if (curTab === 'home' && $('.hm-hero')) renderHome(); });
// 聽、看滿 1 分鐘就算完成今天的「聽一集或看一支影片」
const heard = new WeakMap();
document.addEventListener('timeupdate', (e) => {
  const m = e.target;
  if (!(m instanceof HTMLMediaElement) || m.paused) return;
  const r = heard.get(m) || { last: m.currentTime, sum: 0 };
  const dt = m.currentTime - r.last;
  if (dt > 0 && dt < 2) r.sum += dt, (r.pend = (r.pend || 0) + dt);
  r.last = m.currentTime;
  heard.set(m, r);
  if (r.pend >= 15) statAdd('listen', Math.round(r.pend)), (r.pend = 0); // 每週學習報告：聽／看了幾分鐘
  if (r.sum >= 60) markDaily('listen');
}, true);
document.addEventListener('click', (e) => {
  const t = e.target.closest('[data-today]');
  if (!t) return;
  const go = t.dataset.today;
  showTab(go);
});
// YouTube 影片在別的網域播放，抓不到播放時間：點開播放就算
document.addEventListener('click', (e) => { if (e.target.closest('[data-yt]')) setTimeout(() => markDaily('listen'), 60000); });
function renderHome() {
  const papers = state.catalog.papers.length;
  const prog = Object.entries(state.allProgress || {}).filter(([id, p]) => p && Object.values(p.answers || {}).some(Boolean) && state.catalog.papers.some((x) => x.id === id))
    .sort((a, b) => (b[1].savedAt || '').localeCompare(a[1].savedAt || ''))[0];
  const hour = new Date().getHours();
  const hello = hour < 5 ? '夜深了' : hour < 11 ? '早安' : hour < 18 ? '午安' : '晚安';
  const d = dailyGet();
  const nDone = TASKS.filter(([k]) => d[k]).length;
  const pct = Math.round((nDone / TASKS.length) * 100);
  const R = 52, C = 2 * Math.PI * R;
  $('#home-body').innerHTML = `
    <section class="hm-hero">
      <div class="hm-hero-txt"><span class="hm-eyebrow">今日進度</span>
        <p class="hm-big"><b>${nDone}</b><span>/ ${TASKS.length} 項</span></p>
        <p class="hm-hero-sub">${hello}！<span id="hm-streak-txt">繼續保持，一次一小步。</span></p></div>
      <svg class="hm-ring" viewBox="0 0 120 120" aria-label="今日任務完成 ${pct}%"><circle cx="60" cy="60" r="${R}" class="hm-ring-bg"/><circle cx="60" cy="60" r="${R}" class="hm-ring-fg" stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - pct / 100)}" transform="rotate(-90 60 60)"/><text x="60" y="68" text-anchor="middle">${pct}%</text></svg>
    </section>
    <section class="hm-next" id="hm-next">${nextStepHtml(prog, papers, d, null)}</section>
    ${prog ? lresumeHtml() : ''}
    <div id="hm-upd"></div>
    <div id="today-box">${todayHtml()}</div>
    <section class="hm-card hm-words hidden" id="hm-words"><div class="hm-sec-h"><h2>單字練習</h2><button class="hm-link" data-go="words">單字本</button></div><div class="hm-wnums"><div><b id="hmw-due">–</b><span>今天要複習</span></div><div><b id="hmw-new">–</b><span>今天的新字</span></div><div><b id="hmw-st">–</b><span>連續打卡</span></div></div><button class="btn accent big hm-go" data-hmws="0" id="hmw-go">開始背單字</button></section>
    <div id="hm-news"></div>
    <div id="home-quote">${quoteHtml()}</div>
    <details class="hm-week"><summary>這 7 天的學習報告</summary><div id="home-week"></div></details>`;
  drawUpdates();
  wsToday().then((w) => {
    if (curTab !== 'home') return;
    const st = $('#hm-streak-txt');
    if (st && w.streak) st.textContent = `已經連續打卡 ${w.streak} 天，繼續保持。`;
    const nx = $('#hm-next');
    if (nx) nx.innerHTML = nextStepHtml(prog, papers, dailyGet(), w);
    $('#hm-words')?.classList.toggle('hidden', !!nx?.querySelector('[data-hmws]')); // 「下一步」已經是背單字，就不再放一張一樣的卡
    const set = (id, v) => { const e = $(id); if (e) e.textContent = v; };
    set('#hmw-due', w.due); set('#hmw-new', w.nNew); set('#hmw-st', `${w.streak || 0} 天`);
    const g = $('#hmw-go');
    if (g && w.half) g.textContent = `繼續背單字（第 ${w.half.i}／${w.half.n} 題）`;
    else if (g && !w.due && !w.nNew) { g.textContent = '今天背完了，再背 5 個新字'; g.dataset.hmws = 5; }
  }).catch(() => {});
  homeNewsCard($('#hm-news'));
  const wk = $('.hm-week');
  wk.addEventListener('toggle', () => wk.open && !wk.dataset.done && ((wk.dataset.done = 1), weekReport($('#home-week'))));
  if (!LPOS.d) lposLoad().then(() => LPOS.d.last && curTab === 'home' && renderHome());
}
// 首頁「下一步」：只放一件最該做的事
function nextStepHtml(prog, papers, d, w) {
  const card = (label, title, desc, btn, attr) => `<span class="hm-eyebrow hm-accent">${label}</span><h2 class="hm-next-title">${title}</h2><p class="hm-next-desc">${desc}</p><button class="btn accent big hm-go" ${attr}>${btn}</button>`;
  if (!papers) return card('第一步', '下載歷屆英文試題', '程式會自動到官方網站下載歷屆英文考題，大約 1～3 分鐘。', '下載試題', 'data-home="download"');
  if (prog) {
    const p = state.catalog.papers.find((x) => x.id === prog[0]);
    return card('下一步・寫考卷', `繼續寫：${esc(p.title)}`, `上次寫到一半，已經填了 ${Object.values(prog[1].answers).filter(Boolean).length} 題。`, '繼續寫', `data-resume="${esc(prog[0])}"`);
  }
  const k = LPOS.d?.last;
  const lp = k && LPOS.d.eps[k];
  if (lp && !lp.done && resumeAt(lp) && !posLoaded(k)) { const v = isVid(lp); return card(v ? '下一步・繼續看影片' : '下一步・繼續收聽', esc(lp.zh || lp.title), `${esc(lp.feed || '')}　上次${v ? '看' : '聽'}到 ${mmss(lp.t)}${lp.dur ? '／' + mmss(lp.dur) : ''}`, v ? '繼續看' : '繼續聽', `data-lresume="${esc(k)}"`); }
  if (!d.words) {
    if (w?.half) return card('下一步・背單字', `接著上次：第 ${w.half.i}／${w.half.n} 題`, '上次背到一半的題目都還在，從同一題接著做。', '繼續背單字', 'data-hmws="0"');
    const t = w ? (w.due || w.nNew ? `今天 ${w.due} 個複習、${w.nNew} 個新字` : '今天的單字都背完了') : '今天的單字';
    return card('下一步・背單字', t, '日常用語、論文詞彙、7000 單字和你的單字本一起照遺忘曲線複習，記憶方式可以隨時切換。', w && !w.due && !w.nNew ? '再背 5 個新字' : '開始背單字', `data-hmws="${w && !w.due && !w.nNew ? 5 : 0}"`);
  }
  if (!d.listen) return card('下一步・聽力', '聽一集 Podcast 或看一支影片', '聽滿 1 分鐘就算完成今天的聽力任務，邊聽可以看逐字稿和中文。', '去聽力', 'data-go="listen"');
  if (!d.lesson) return card('下一步・教學', '上一課教學或複習句子', '做完一課的小測驗，或把到期的句子複習完。', '去教學', 'data-go="lessons"');
  return card('今天的任務都完成了', '太棒了，明天再來', '想多練一點，可以多背幾個新字或寫一份考卷。', '再背 5 個新字', 'data-hmws="5"');
}
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-hmws]');
  if (b) wsStart(+b.dataset.hmws);
});
// 官方或公益的免費英文學習網站（在瀏覽器開啟）
const FREE_LINKS = [
  { name: '酷英 Cool English', desc: '教育部免費英語學習平台，國小到高中職的聽說讀寫、單字文法和遊戲。', url: 'https://www.coolenglish.edu.tw/' },
  { name: '英語自主檢測系統', desc: '教育部國教署免費英語檢測，馬上知道自己的程度和要加強的地方。', url: 'https://www.testmyenglish.edu.tw/' },
  { name: 'GEPT 全民英檢 i 學網', desc: '語言訓練測驗中心的分級聽力、閱讀練習，有詳解和個人化回饋。', url: 'https://prep.gept.org.tw/' },
  { name: 'BBC Learning English 中文版', desc: '中英對照的短課程、今日短語和小測驗，可下載 PDF 和 mp3。', url: 'https://www.bbc.com/ukchina/trad/learningenglish' },
  { name: 'TOEFL TestReady 托福', desc: 'ETS 官方免費托福模擬考，有自動評分和四大項回饋（要免費註冊）。', url: 'https://www.toefltestready.org/' },
  { name: 'IELTS 雅思免費練習考', desc: '英國文化協會的雅思練習考，用歷屆真題，介面和正式考試一樣。', url: 'https://takeielts.britishcouncil.org/prepare-test/practice-tests' },
  { name: '劍橋英檢 KET／PET 樣題', desc: '劍橋官網的 A2 Key、B1 Preliminary 免費樣題和答案（適合國中到高一）。', url: 'https://www.cambridgeenglish.org/exams-and-tests/qualifications/key/preparation/' },
  { name: 'TOEIC Bridge 樣題', desc: 'ETS 官網的多益普級聽讀樣題（比多益淺），官方沒有附答案。', url: 'https://www.ets.org/toeic/test-takers/practice/' },
  { name: 'Duolingo 英檢練習', desc: 'Duolingo English Test 官方練習題，題庫很大，可以一直重做。', url: 'https://englishtest.duolingo.com/' },
];
$('#view-home').addEventListener('click', (e) => {
  const qb = e.target.closest('#home-quote');
  if (qb && quoteClick(e, qb, speak)) return;
  const go = e.target.closest('[data-go]');
  if (go) return showTab(go.dataset.go);
  const res = e.target.closest('[data-resume]');
  if (res) return openPaper(res.dataset.resume);
  if (e.target.closest('[data-home="download"]')) {
    showTab('library');
    $('#btn-refresh').click();
  }
});

// ---------- 題庫 ----------

const EXAM_ORDER = ['cap', 'bctest', 'saa', 'gsat', 'ast', 'tvet', 'police', 'cert'];
const tabOf = (p) => (p.custom ? 'custom' : p.exam);

function renderLibrary() {
  const papers = state.catalog.papers.filter((p) => !p.listen && p.exam !== 'cert'); // 檢定樣題已拿掉
  // 上方分頁：依考試分類（會考、基測、學力檢測、學測、指考、統測、警專），沒有試題的分類不顯示
  const tabs = [['all', '全部'], ...EXAM_ORDER.map((e) => [e, EXAMS[e].short]), ['custom', '自行匯入']];
  const count = (k) => papers.filter((p) => k === 'all' || tabOf(p) === k).length;
  if (state.level !== 'all' && !count(state.level)) state.level = 'all';
  $('#level-filters').innerHTML = tabs
    .filter(([k]) => k === 'all' || count(k))
    .map(([k, t]) => `<button role="tab" data-level="${k}" aria-selected="${state.level === k}">${t}<span class="count">${count(k)}</span></button>`)
    .join('');
  $('#exam-filters').innerHTML = '';
  // 只顯示「這次沒連上、先保留舊清單」這類提示；找不到某類試題就不打擾
  $('#lib-errors').innerHTML = (state.catalog.errors || []).filter((e) => !/基測|沒有找到/.test(e)).map((e) => `<div class="infobar warn"><span class="ic">${icon('info')}</span>${esc(e)}</div>`).join('');
  if (state.catalog.updatedAt) $('#lib-sub').textContent = `共 ${papers.length} 份試題，${new Date(state.catalog.updatedAt).toLocaleDateString('zh-TW')} 更新。`;

  const prog = Object.entries(state.allProgress || {})
    .filter(([id, p]) => p && Object.values(p.answers || {}).some(Boolean) && papers.some((x) => x.id === id))
    .sort((a, b) => (b[1].savedAt || '').localeCompare(a[1].savedAt || ''))[0];
  if (prog) {
    const [id, p] = prog;
    const paper = papers.find((x) => x.id === id);
    $('#resume').innerHTML = `<div class="infobar"><span class="ic">${icon('clock')}</span><div><b>${esc(paper.title)}</b><div class="muted">作答到一半，已填 ${Object.values(p.answers).filter(Boolean).length} 題。</div></div><span class="spacer"></span><button class="btn accent" data-resume="${esc(id)}">繼續作答</button></div>`;
  } else $('#resume').innerHTML = '';

  const shown = papers.filter((p) => state.level === 'all' || tabOf(p) === state.level);
  if (!shown.length) {
    $('#shelves').innerHTML = `<div class="empty"><b>${papers.length ? '這個分類還沒有試題' : '題庫還是空的'}</b>按「上網更新題庫」，程式會到官方網站找歷屆英文試題，大約 1～3 分鐘。</div>`;
    return;
  }
  const groups = [
    { title: '自行匯入', src: '', list: shown.filter((p) => p.custom) },
    ...EXAM_ORDER.map((e) => ({ title: EXAMS[e].name, src: `${EXAMS[e].src}`, list: shown.filter((p) => !p.custom && p.exam === e) })),
  ];
  $('#shelves').innerHTML = groups
    .filter((g) => g.list.length)
    .map((g) => `<section class="shelf"><h2>${esc(g.title)}</h2><span class="src">${g.list.length} 份${g.src ? '　來源：' + esc(g.src) : ''}</span><div class="grid">${g.list.map(cardHtml).join('')}</div></section>`)
    .join('');
}

function cardHtml(p) {
  const ex = EXAMS[p.exam];
  const last = state.history.find((h) => h.paperId === p.id);
  const prog = state.allProgress?.[p.id];
  const answered = prog ? Object.values(prog.answers || {}).filter(Boolean).length : 0;
  const more = p.custom
    ? `<button class="icon-btn more" data-del="${esc(p.id)}" title="刪除這份試題" aria-label="刪除">${icon('trash')}</button>`
    : answered
      ? `<button class="icon-btn more" data-clearprog="${esc(p.id)}" title="清除作答進度" aria-label="清除作答進度">${icon('x')}</button>`
      : '';
  return `<div class="paper${last && !answered ? ' done' : ''}" role="button" tabindex="0" data-id="${esc(p.id)}" data-exam="${p.custom ? 'other' : p.exam}" aria-label="${esc(p.title)}">
    ${more}
    <span class="tag"><i></i>${esc(p.custom ? '自行匯入' : ex.short)}</span>
    <span class="year">${p.custom ? esc(p.title) : `${esc(p.label || p.year)}${ex.unit ? `<small>${ex.unit}</small>` : ''}`}</span>
    ${!p.custom && p.round ? `<span class="unit">${esc(p.round)}</span>` : ''}
    <span class="foot">${answered ? `<span class="progress-pill">作答中，已填 ${answered} 題</span>` : last ? `<span class="done-pill">✓ 已完成</span> ${new Date(last.date).toLocaleDateString('zh-TW')}` : ''}
      ${last && !answered ? `<span class="score-pill ${last.percent >= 80 ? 'good' : ''}">${last.percent}%</span>` : ''}</span>
  </div>`;
}

$('#view-library').addEventListener('click', async (e) => {
  const lv = e.target.closest('[data-level]');
  if (lv) return (state.level = lv.dataset.level), renderLibrary();
  const ex = e.target.closest('#exam-filters [data-exam]');
  if (ex) return (state.exam = ex.dataset.exam), renderLibrary();
  const del = e.target.closest('[data-del]');
  if (del) {
    e.stopPropagation();
    if (!confirm('確定刪除這份匯入的試題？')) return;
    await api.deletePaper(del.dataset.del);
    state.catalog = await api.getCatalog();
    return renderLibrary();
  }
  const cp = e.target.closest('[data-clearprog]');
  if (cp) {
    e.stopPropagation();
    if (!confirm('確定清除這份試卷的作答進度？')) return;
    await api.clearProgress(cp.dataset.clearprog);
    delete state.allProgress[cp.dataset.clearprog];
    return renderLibrary();
  }
  const res = e.target.closest('[data-resume]');
  if (res) return openPaper(res.dataset.resume);
  const card = e.target.closest('.paper');
  if (card) openPaper(card.dataset.id);
});
// ---------- 左邊選單：可以上下拖動調整順序（記在這台電腦） ----------
(function navOrder() {
  const box = $('#nav');
  try {
    const order = JSON.parse(localStorage.getItem('nav-order') || '[]');
    for (const t of order) {
      const b = box.querySelector(`[data-tab="${t}"]`);
      if (b) box.appendChild(b);
    }
  } catch {}
  if (matchMedia('(pointer: coarse)').matches) return; // 手機的選單要左右滑，不能拖動
  let drag = null;
  for (const b of box.querySelectorAll('button[data-tab]')) {
    b.draggable = true;
    b.title = '可以按住上下拖動，調整順序';
    b.addEventListener('dragstart', (e) => {
      drag = b;
      b.classList.add('dragging');
      e.dataTransfer.effectAllowed = 'move';
      e.dataTransfer.setData('text/plain', b.dataset.tab);
    });
    b.addEventListener('dragend', () => {
      b.classList.remove('dragging');
      drag = null;
      try {
        localStorage.setItem('nav-order', JSON.stringify([...box.querySelectorAll('button[data-tab]')].map((x) => x.dataset.tab)));
      } catch {}
    });
  }
  box.addEventListener('dragover', (e) => {
    if (!drag) return;
    e.preventDefault();
    const after = [...box.querySelectorAll('button[data-tab]:not(.dragging)')].find((x) => e.clientY < x.getBoundingClientRect().top + x.offsetHeight / 2);
    if (after) box.insertBefore(drag, after);
    else box.appendChild(drag);
  });
})();

// ---------- 空白鍵：播放／暫停（Podcast 或聽力測驗的語音），打字的時候不算 ----------
document.addEventListener('keydown', (e) => {
  if (e.code !== 'Space' && e.key !== ' ') return;
  if (e.ctrlKey || e.altKey || e.metaKey || e.isComposing) return;
  const t = e.target;
  if (t.closest?.('input, textarea, select, [contenteditable="true"]')) return;
  const inExam = state.cur && !$('#view-exam')?.classList.contains('hidden');
  const au = inExam ? $('#au') : !$('#view-listen').classList.contains('hidden') ? $('#pod-audio') : null;
  if (!au) return;
  e.preventDefault();
  if (au.paused) au.play().catch(() => {});
  else au.pause();
});

// ---------- 側邊欄「聽力」：點一下展開分類（測驗、英語 Podcast、澳洲 Podcast、BBC、VOA） ----------
function placeListenSub() {
  const b = $('#nav [data-tab="listen"]');
  const sub = $('#listen-sub');
  if (b && sub && b.nextElementSibling !== sub) b.after(sub);
}
function toggleListenSub(open) {
  const sub = $('#listen-sub');
  const show = open ?? sub.classList.contains('hidden');
  sub.classList.toggle('hidden', !show);
  $('#nav [data-tab="listen"]').setAttribute('aria-expanded', show);
  try {
    localStorage.setItem('listen-sub-open', show ? '1' : '');
  } catch {}
}
placeListenSub();
if (localStorage.getItem('listen-sub-open')) toggleListenSub(true);
$('#nav').addEventListener('dragend', () => setTimeout(placeListenSub));
$('#listen-sub').addEventListener('click', (e) => {
  const b = e.target.closest('[data-lsub]');
  if (!b || !confirmLeave()) return;
  leaveExam();
  const g = b.dataset.lsub;
  L.tab = g === 'exam' ? 'exam' : 'pod';
  if (g !== 'exam' && L.group !== g) {
    L.group = g;
    L.feed = null;
  }
  showTab('listen');
});
const LISTEN_DESC = {
  exam: '國中教育會考英語聽力、大考中心高中英聽試題示例、托福官方練習卷聽力（試題、語音檔和答案）。打開後上方有播放器，可以調整速度、重聽每一段。',
  general: '英語學習 Podcast。可以看逐字稿和中文翻譯、一字一字跟著反白；「全部下載這個節目」之後點開就能直接用。',
  au: '澳洲各方面：生活（醫療、租屋、工作、法律）、新聞、文化、原住民、澳洲口音和俚語。沒有逐字稿的集數可以用語音辨識產生。',
  native: '英語母語人士平常在聽的節目：新聞、經濟、心理學、演講，語速是正常速度、沒有特別放慢，適合中高級。沒有逐字稿的集數可以用語音辨識產生。',
  night: '18 歲以上：母語人士聊兩性、感情、性的節目，內容直接、常有粗話和性相關用語，正常語速。聽到不懂的俚語可以反白查字典，粗話會有紅框提醒。',
  whv: '澳洲打工度假：簽證、找工作、88 天農場二簽、租屋、背包客和移居澳洲的真實經驗。沒有逐字稿的集數可以用語音辨識產生。',
  bbc: 'BBC Learning English 的節目，大部分有官方逐字稿。',
  voa: 'VOA Learning English（美國之音）：用較慢的語速和基本單字，內容屬於公共領域，大部分有官方逐字稿。',
};
const LISTEN_TITLE = { exam: '聽力測驗', general: '英語 Podcast', native: '母語人士節目', night: '深夜節目（18+）', au: '澳洲 Podcast', whv: '澳洲打工度假', bbc: 'BBC Learning English', voa: 'VOA Learning English' };

// ---------- 回到最上面（任何可以捲動的地方捲下去後，右下角出現按鈕） ----------
let scrolled = null;
document.addEventListener(
  'scroll',
  (e) => {
    const el = e.target;
    if (!(el instanceof HTMLElement) || el.closest('#pop')) return;
    if (el.scrollTop > 400) {
      scrolled = el;
      $('#to-top').classList.remove('hidden');
    } else if (el === scrolled) {
      $('#to-top').classList.add('hidden');
    }
  },
  true
);
$('#to-top').addEventListener('click', () => {
  scrolled?.scrollTo({ top: 0, behavior: 'smooth' });
  $('#to-top').classList.add('hidden');
});

// ---------- 聽力練習 ----------
const L = { tab: 'exam', feeds: null, feed: null, data: {}, playing: null, rate: 1 };
function renderListen() {
  if (L.tab !== 'pod') $('#view-listen').classList.remove('ep-mode');
  const g = L.tab === 'pod' ? L.group || 'general' : 'exam';
  $('#listen-title').textContent = LISTEN_TITLE[g];
  $('#listen-sub-desc').textContent = LISTEN_DESC[g];
  $$('#listen-sub [data-lsub]').forEach((b) => b.setAttribute('aria-current', b.dataset.lsub === g && !$('#view-listen').classList.contains('hidden') ? 'page' : 'false'));
  if (!$('#listen-sub').classList.contains('hidden')) placeListenSub();
  else toggleListenSub(true);
  if (!LPOS.d) lposLoad().then(() => L.tab === 'pod' && !$('#view-listen').classList.contains('hidden') && renderPodcasts());
  if (L.tab === 'pod') return renderPodcasts();
  const list = (state.catalog?.papers || []).filter((p) => p.listen);
  const pa = $('#pod-audio');
  if (pa && pa.readyState > 0 && isFinite(pa.currentTime)) L.playPos = pa.currentTime;
  if (pa) $('#media-park').append(pa); // 切到「測驗」也不要中斷
  $('#listen-body').innerHTML = list.length
    ? ['listen', 'listen_hs', 'listen_toefl']
        .map((ex) => [ex, list.filter((p) => p.exam === ex)])
        .filter(([, l]) => l.length)
        .map(([ex, l]) => `<section class="shelf"><h2>${esc(EXAMS[ex].name)}</h2><span class="src">${l.length} 份　來源：${esc(EXAMS[ex].src)}</span><div class="grid">${l.map(cardHtml).join('')}</div></section>`)
        .join('')
    : `<div class="empty"><b>還沒有聽力試題</b>按下面的按鈕，程式會到心測中心、大考中心、ETS 下載會考聽力、高中英聽和托福聽力練習卷（含語音檔）。<p style="margin-top:12px"><button class="btn accent" data-act="listen-refresh">上網更新題庫</button></p></div>`;
}
// ---------- 英語影片：官方免費平台的連結（依地區分類） ----------
let VIDEOS = null;
// ---------- 影片頁（獨立的選單項目）：VOA 影片（AI 雙語字幕）＋各地區官方 YouTube 頻道 ----------
const VIDEO_FEEDS = ['voa-minute', 'voa-movies', 'voa-grammar-tv', 'voa-pron'];
const V = { feed: null, data: {}, playing: null, tr: null, n: 12 };
// 手機版：VOA 影片也可以下載到手機，沒網路也能看
function vOffBtn(ep, i) {
  if (!window.EP_OFFLINE || !ep.audio) return '';
  const k = offKey(ep.audio);
  if (V.offDl?.audio === k) return `<span class="pod-off vid-off muted">下載中 ${Math.round((V.offDl.pct || 0) * 100)}%</span>`;
  return L.offSet?.has(k) ? `<span class="btn subtle sm pod-off vid-off" role="button" tabindex="0" data-voff="${i}" data-voff-act="del">✓ 已存手機（按這裡刪除）</span>` : `<span class="btn subtle sm pod-off vid-off" role="button" tabindex="0" data-voff="${i}" data-voff-act="get">⬇ 下載離線看</span>`;
}
// 這個節目哪些集數存在手機：先顯示清單，看完再補上「已存手機」
const offAsk = new Set();
function offLoad(id, eps) {
  if (!window.EP_OFFLINE || !eps?.length || offAsk.has(id)) return;
  offAsk.add(id);
  window.EP_OFFLINE.list(id, eps.map((e) => offKey(e.audio)).filter(Boolean)).then((s) => {
    L.offSet = new Set([...(L.offSet || []), ...s]);
    relist((list) => list.some((e) => e.audio && s.has(offKey(e.audio))));
  }).catch(() => {});
}
// 重畫現在看得到的清單（正在看某一集的逐字稿、正在反白時不動）
function relist(need = () => true) {
  const on = (v) => !$(v).classList.contains('hidden');
  if (String(getSelection())) return;
  if (on('#view-video')) { if (!V.feed || need(V.data[V.feed]?.episodes || [])) renderVideos(); }
  else if (on('#view-listen') && L.tab === 'pod' && !L.tr && need(L.data[L.feed]?.episodes || [])) renderPodcasts();
}
// 網站上的清單比手機裡的新：在背景讀好再換上去，畫面不會先變空白
addEventListener('ep-data', async (e) => {
  const p = e.detail;
  if (/^videos-/.test(p)) { ytFetching = null; if (await ytLoad()) ytZh(), $('#view-video').classList.contains('hidden') || renderVideos(); return; }
  if (p === 'books/index.json') {
    const d = await bookJSON('index.json').catch(() => null);
    if (d && BK.idx) BK.idx = d; // 正在看的那本、那一章不動，回到書單才換
    if (d && R.feed === 'books' && !BK.book && !BK.qOpen && !BK.q && !String(getSelection()) && !$('#view-read').classList.contains('hidden')) renderRead();
    return;
  }
  const id = /^podcast\/(?:titles\/)?([\w-]+)\.json$/.exec(p)?.[1], f = (L.feeds || []).find((x) => x.id === id);
  if (!f) return;
  if (p.includes('titles/')) { delete TZ.got[id]; await titlesLoad(id); }
  else {
    const d = await api.getPodcast(f.url).catch(() => null);
    if (!d) return;
    if (L.data[id]) L.data[id] = d;
    if (V.data[id]) V.data[id] = d;
    if (R.data[id]) { R.data[id] = d; if (R.feed === id && !R.ep && !String(getSelection()) && !$('#view-read').classList.contains('hidden')) renderRead(); }
  }
  if (id === L.feed || id === V.feed) relist();
});
async function vOffClick(btn) {
  const ep = V.data[V.feed].episodes[+btn.dataset.voff];
  const k = offKey(ep.audio);
  if (btn.dataset.voffAct === 'del') {
    if (!confirm('要把這支影片從手機刪掉嗎？')) return;
    await window.EP_OFFLINE.remove(k);
    L.offSet?.delete(k);
    return renderVideos();
  }
  if (V.offDl) return setStatus('一次下載一支，請等上一支下載完');
  V.offDl = { audio: k, pct: 0 };
  renderVideos();
  try {
    const f = L.feeds.find((x) => x.id === V.feed);
    // 字幕也先讀一次，會順便存進手機
    api.getTranscript(ep.link, false, { link: ep.link, audio: ep.audio, title: ep.title, date: ep.date, pages: ep.pages || [], feed: f?.url }).catch(() => {});
    let last = 0;
    await window.EP_OFFLINE.save(k, (pct) => {
      V.offDl.pct = pct;
      if (pct - last > 0.05) (last = pct), ($$('.vid-off.muted')[0] || {}).textContent = `下載中 ${Math.round(pct * 100)}%`;
    });
    (L.offSet ||= new Set()).add(k);
    setStatus('已經存到手機，沒有網路也能看');
  } catch (e) {
    toastError(e);
  }
  V.offDl = null;
  renderVideos();
}
// 影片來源：VOA 影片節目＋官方 YouTube 頻道，上面一排左右滑動選一個
const VSRC_KEY = 'ep-vsrc';
const DATA_BASE = window.EP_WEB ? 'data/' : 'https://kent70188-oss.github.io/english-practice/data/';
let VTHUMB = null; // VOA 影片網址 → 預覽圖檔名（每 2 小時的自動更新用 ffmpeg 截圖）
function vThumbsLoad() {
  if (VTHUMB) return;
  try { VTHUMB = JSON.parse(localStorage.getItem('ep-vthumb') || 'null'); } catch {}
  VTHUMB ||= {};
  fetch(DATA_BASE + 'podcast/thumbs.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((d) => {
    if (!d || JSON.stringify(d) === JSON.stringify(VTHUMB)) return;
    VTHUMB = d;
    try { localStorage.setItem('ep-vthumb', JSON.stringify(d)); } catch {}
    if (!$('#view-video').classList.contains('hidden') && V.src?.startsWith('voa:')) renderVideos();
  }).catch(() => {});
}
const vThumb = (ep) => (VTHUMB?.[ep.audio] ? `<img loading="lazy" alt="" src="${DATA_BASE}podcast/thumbs/${esc(VTHUMB[ep.audio])}">` : '<span class="vid-noimg" aria-hidden="true">▶</span>');
function vSources() {
  const app = VIDEOS?.groups.find((g) => g.id === 'app');
  const voa = (app?.items || []).filter((v) => (L.feeds || []).some((f) => f.id === v.feed))
    .map((v) => ({ key: 'voa:' + v.feed, feed: v.feed, name: v.name.replace(/^VOA /, ''), sub: `VOA・${v.level}`, level: v.level, desc: v.desc, len: v.len }));
  const order = (VIDEOS?.groups || []).map((g) => g.id);
  const gi = (g) => (order.includes(g) ? order.indexOf(g) : g === 'night' ? 999 : 500); // 成人（18+）頻道排最後
  const bad = ytBad();
  const yt = (YT?.channels || []).map((c) => (bad.size ? { ...c, videos: c.videos.filter((v) => !bad.has(v.id)) } : c)).filter((c) => c.videos.length).sort((x, y) => gi(x.group) - gi(y.group))
    .map((c) => ({ key: 'yt:' + c.id, ch: c, name: c.name, sub: `YouTube・${c.level}`, level: c.level, desc: c.desc }));
  return [...yt, ...voa];
}
async function renderVideos() {
  const box = $('#video-body');
  const strip0 = box.querySelector('.vid-strip')?.scrollLeft;
  if (!VIDEOS) {
    box.innerHTML = '<div class="vid-skel"><span></span><span></span><span></span></div>';
    try { VIDEOS = await (await fetch('videos.json')).json(); } catch { box.innerHTML = '<p class="muted">讀不到影片清單，請檢查網路後重新整理。</p>'; return; }
  }
  ytCached();
  vThumbsLoad();
  if (!LPOS.d) await lposLoad();
  if (!V.ytWait) { V.ytWait = true; ytLoad().then((changed) => { ytZh(); changed && !$('#view-video').classList.contains('hidden') && renderVideos(); }); }
  if (!L.feeds) { try { L.feeds = await api.podcastFeeds(); } catch { L.feeds = []; } }
  const srcs = vSources();
  if (!V.src || !srcs.some((x) => x.key === V.src)) {
    let saved = null;
    try { saved = localStorage.getItem(VSRC_KEY); } catch {}
    V.src = srcs.some((x) => x.key === saved) ? saved : srcs[0]?.key;
  }
  const cur = srcs.find((x) => x.key === V.src);
  V.feed = cur?.feed || null;
  offLoad(V.feed, V.data[V.feed]?.episodes);
  const strip = `<div class="vid-strip" role="tablist" aria-label="選擇影片來源（可以左右滑）">${srcs.map((x) => `<button class="vid-src" role="tab" data-vsrc="${esc(x.key)}" aria-selected="${x.key === V.src}"><b>${esc(x.name)}</b><small>${esc(x.sub)}</small></button>`).join('')}</div>`;
  let body = '';
  if (!cur) body = '<div class="vid-skel"><span></span><span></span><span></span></div>';
  else if (cur.ch) {
    const c = cur.ch;
    const n = ytOpen[c.id] || 10;
    body = `<article class="vid-card yt-card" data-ytc="${esc(c.id)}"><div class="vid-head"><h2>${esc(c.name)}</h2><span class="yt-badge">在 App 裡播放</span></div>
      <p class="vid-meta"><span>YouTube 官方頻道</span><span>${esc(c.level)}</span><span>${c.id === 'yt-ted2' ? '中英雙字幕' : '英文字幕（CC）'}</span></p><p class="vid-desc">${esc(c.desc)}</p>
      <div class="vid-list">${c.videos.slice(0, n).map((v) => `<button class="vid-item yt-item${isSeen('yt:' + v.id) ? ' seen' : ''}" data-yt="${esc(v.id)}"><span class="vid-thumb"><img loading="lazy" alt="" src="https://i.ytimg.com/vi/${esc(v.id)}/mqdefault.jpg">${v.len ? `<i class="vid-dur">${mmss(v.len)}</i>` : ''}${isSeen('yt:' + v.id) ? '<i class="vid-seen">✓ 看過</i>' : ''}</span><span class="vid-txt"><b>${esc(ytT(v) || v.title)}</b>${ytT(v) ? `<span class="t-en">${esc(v.title)}</span>` : ''}<small>${esc(v.sp || v.date)}${vPosBadge('yt:' + v.id)}</small></span></button>`).join('')}</div>
      ${c.videos.length > n ? `<button class="btn subtle sm vid-more" data-ytmore="${esc(c.id)}">再看 ${Math.min(10, c.videos.length - n)} 支</button>` : ''}</article>`;
  } else {
    const f = L.feeds.find((x) => x.id === cur.feed);
    const d = V.data[cur.feed];
    body = `<article class="vid-card"><div class="vid-head"><h2>${esc(cur.name)}</h2><span class="yt-badge">AI 雙語字幕</span></div>
      <p class="vid-meta"><span>VOA Learning English</span><span>${esc(cur.level)}</span><span>${esc(cur.len || '')}</span></p><p class="vid-desc">${esc(cur.desc)}</p>
      ${!f ? '' : d?.error ? `<p class="muted">${esc(d.error)}</p>` : d ? `<div class="vid-list">${d.episodes.slice(0, V.n).map((ep, i) => `<button class="vid-item vid-ep${V.playing?.audio === ep.audio ? ' on' : ''}${isSeen('v:' + ep.audio) ? ' seen' : ''}" data-vep="${i}"><span class="vid-thumb">${vThumb(ep)}${ep.duration ? `<i class="vid-dur">${esc(fmtDur(ep.duration))}</i>` : ''}${isSeen('v:' + ep.audio) ? '<i class="vid-seen">✓ 看過</i>' : ''}</span><span class="vid-txt"><b>${esc(tMain(ep.title).replace(/^[^:：]+[:：]\s*/, ''))}</b>${tZh(ep.title) ? `<span class="t-en">${esc(rTitle(ep).replace(/^[^:]+:\s*/, ''))}</span>` : ''}<small>${esc(fmtDate(ep.date))}${badges(ep)}${vPosBadge(ep.audio)}</small>${vOffBtn(ep, i)}</span></button>`).join('')}</div>
        ${d.episodes.length > V.n ? '<button class="btn subtle sm vid-more" data-vmore>看更多集</button>' : ''}` : '<div class="vid-skel"><span></span><span></span><span></span></div>'}
    </article>`;
  }
  box.innerHTML = strip + lresumeHtml(cur && (cur.ch ? cur.ch.id : cur.feed), true) + body;
  const st = box.querySelector('.vid-strip');
  if (st) {
    if (strip0 != null) st.scrollLeft = strip0;
    const on = st.querySelector('[aria-selected="true"]');
    // 選到的來源在畫面外才捲過去（不要把第一個擠出畫面）
    if (on && (on.offsetLeft < st.scrollLeft || on.offsetLeft + on.offsetWidth > st.scrollLeft + st.clientWidth)) st.scrollLeft = Math.max(0, on.offsetLeft - 12);
  }
  box.onclick = vidClick;
  const f = cur?.feed && L.feeds.find((x) => x.id === cur.feed);
  if (f && !V.data[f.id]) {
    try { [V.data[f.id]] = await Promise.all([api.getPodcast(f.url), titlesLoad(f.id)]); } catch (e) { V.data[f.id] = { error: `讀不到「${f.name}」：${errMsg(e)}`, episodes: [] }; }
    if (V.src === 'voa:' + f.id && !$('#view-video').classList.contains('hidden')) renderVideos();
  }
}
// 開 App 後有空檔就先把影片清單載好，點進影片頁不用等
function prefetchVideos() {
  const go = async () => {
    try { if (!VIDEOS) VIDEOS = await (await fetch('videos.json')).json(); } catch {}
    ytCached();
    ytLoad();
    vThumbsLoad();
    try { if (!L.feeds) L.feeds = await api.podcastFeeds(); } catch {}
    podCoversLoad();
    // 聽力預設的節目也先載好
    try {
      const g = 'general';
      let sv = null; try { sv = localStorage.getItem('ep-podf-' + g); } catch {}
      const f = (L.feeds || []).find((x) => x.id === sv) || (L.feeds || []).find((x) => (x.group || 'general') === g && !VIDEO_FEEDS.includes(x.id));
      if (f && !L.data[f.id]) [L.data[f.id]] = await Promise.all([api.getPodcast(f.url), titlesLoad(f.id)]);
    } catch {}
  };
  (window.requestIdleCallback || ((fn) => setTimeout(fn, 1500)))(go);
}
function vidSubs() {
  const v = $('#vid-player');
  if (v && V.tr?.lines && V.tr.audio === v.dataset.key) subsFor(v, V.tr);
}
async function vidClick(e) {
  const vo = e.target.closest('[data-voff]');
  if (vo) { e.stopPropagation(); vOffClick(vo); return; }
  const src = e.target.closest('[data-vsrc]');
  if (src) {
    V.src = src.dataset.vsrc;
    V.n = 12;
    try { localStorage.setItem(VSRC_KEY, V.src); } catch {}
    return renderVideos();
  }
  if (e.target.closest('[data-vmore]')) return (V.n += 12), renderVideos();
  const epb = e.target.closest('[data-vep]');
  if (epb) {
    return playVoa(V.data[V.feed].episodes[+epb.dataset.vep], V.feed);
  }
  ytClick(e);
}
// 播放器放在清單外面的 #vid-live：換來源、重畫清單都不會中斷；換到別的頁面時縮到最上面的播放列裡繼續播（見 nowplaying.js）
function drawStage(inner, ctl) {
  $('#vid-live').innerHTML = `<div class="vid-stage"><div class="vid-now-row"><b class="vid-now">${esc(V.playing.zh || tMain(V.playing.title))}</b><button class="btn subtle sm" data-vclose>關閉</button></div>${inner}${ctl}</div>`;
  $('#view-video').scrollTop = 0;
}
function closeStage() {
  const v = $('#vid-player');
  if (v) v.pause();
  $('#vid-live').innerHTML = '';
  V.playing = null;
  V.yt = null;
  if (NOW.kind !== 'pod') NOW.kind = null;
  if (curTab === 'video') renderVideos();
}
$('#vid-live').addEventListener('click', (e) => e.target.closest('[data-vclose]') && closeStage());
async function playVoa(ep, feedId) {
  document.querySelectorAll('audio, video').forEach((m) => !m.paused && m.pause());
  await lposLoad();
  const f = (L.feeds || []).find((x) => x.id === feedId);
  V.playing = { ...ep, kind: 'video', feedId, feed: (f?.name || 'VOA').replace(/（.*?）/g, '') };
  V.yt = null;
  V.tr = { audio: ep.audio, loading: true };
  drawStage(`<div class="vid-frame"><video id="vid-player" class="pod-video" controls playsinline preload="metadata" data-key="${esc(ep.audio)}" src="${esc(ep.audio)}"></video></div>`,
    `<div class="vid-ctl"><label class="au-rate">字幕<select class="pick" id="vid-submode">${SUB_MODES.map(([k, nm]) => `<option value="${k}" ${k === subMode() ? 'selected' : ''}>${nm}</option>`).join('')}</select></label><span class="muted" id="vid-subnote">載入字幕中…</span></div>`);
  const v = $('#vid-player'), pos = resumeAt(LPOS.d.eps[ep.audio]);
  if (pos) resumeSeek(v, pos);
  v.addEventListener('loadedmetadata', () => vidSubs());
  trackDone(v, 'v:' + ep.audio);
  bindEpPos(v, () => V.playing);
  $('#vid-submode').onchange = (e) => { try { localStorage.setItem('ep-submode', e.target.value); } catch {} vidSubs(); };
  v.play().catch(() => {});
  if (curTab === 'video') renderVideos();
  const tr = V.tr;
  try {
    const res = await api.getTranscript(ep.link, false, { link: ep.link, audio: ep.audio, title: ep.title, date: ep.date, pages: ep.pages || [], feed: f?.url });
    Object.assign(tr, { loading: false, lines: res.lines, timing: res.timing });
  } catch (err) { Object.assign(tr, { loading: false, error: `這一集還沒有字幕（${errMsg(err)}）` }); }
  if (tr.lines?.some((l) => l.en && !l.zh)) {
    try { const z = await api.translateMany(tr.lines.filter((l) => !l.zh).map((l) => l.en)); tr.lines.forEach((l) => (l.zh ||= z?.[l.en] || '')); } catch {}
  }
  if (V.tr !== tr) return; // 等字幕時已經換了一支
  const note = $('#vid-subnote');
  if (note) note.textContent = tr.lines ? (timingOf(tr) ? '' : '這一集的時間軸還沒對好，字幕時間可能不準。') : tr.error || '';
  vidSubs();
}
// YouTube：用官方嵌入播放器的訊息知道播到哪、暫停和繼續（不用另外載入程式）
async function playYt(v, ch) {
  document.querySelectorAll('audio, video').forEach((m) => !m.paused && m.pause());
  await lposLoad();
  const key = 'yt:' + v.id, pos = resumeAt(LPOS.d.eps[key]);
  V.playing = { audio: key, id: v.id, kind: 'yt', title: v.title, zh: ytT(v), feedId: ch.id, feed: ch.name };
  V.yt = { t: pos, at: 0, rate: 1, dur: 0, paused: false, got: false, ted: v.m ? v : null };
  NOW.kind = 'yt'; NOW.closed = false;
  const origin = /^http/.test(location.origin) ? `&origin=${encodeURIComponent(location.origin)}` : '';
  drawStage(`<div class="vid-frame yt-frame"><iframe id="yt-if" src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(v.id)}?playsinline=1&rel=0&${v.m || ytSub() === 'off' ? '' : 'cc_load_policy=1&'}cc_lang_pref=${ytSub() === 'zh' ? 'zh-Hant' : 'en'}&hl=zh-TW&autoplay=1&enablejsapi=1${origin}${pos ? `&start=${Math.floor(pos)}` : ''}" title="YouTube 影片" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>`,
    `${v.m ? '<div class="ted-sub" id="ted-sub" aria-live="off"><p class="ts-en" lang="en"></p><p class="ts-zh"></p></div>' : ''}<div class="yt-ctl"><div class="seg" role="group" aria-label="字幕">${(v.m ? TED_SUBS : YT_SUBS).map(([k, nm]) => `<button data-ytsub="${k}" aria-pressed="${k === (v.m ? tedMode() : ytSub())}">${nm}</button>`).join('')}</div><label class="au-rate">速度<select class="pick" id="yt-rate">${[0.5, 0.75, 1, 1.25, 1.5].map((r) => `<option value="${r}" ${r === 1 ? 'selected' : ''}>${r}×</option>`).join('')}</select></label></div>
    ${v.m ? tedTip(v) : ''}<details class="yt-tip" ${v.m ? 'hidden' : ''}><summary>字幕沒出來？</summary><p class="muted">有些影片沒有附字幕，或 YouTube 沒有回應。先按一次影片裡的「CC」，再按上面的「中文字幕」。還是不行就<a href="#" data-open="https://www.youtube.com/watch?v=${esc(v.id)}">到 YouTube 看</a>。</p></details>`);
  markSeen(key);
  if (v.m) tedLoad(v);
  const my = V.yt;
  let n = 0;
  const hello = () => { if (V.yt !== my || my.got || n++ > 40) return; ytSend({ event: 'listening', id: 1, channel: 'widget' }); setTimeout(hello, 500); };
  $('#yt-if').addEventListener('load', hello, { once: true });
  $('#yt-rate').onchange = (e) => ytCmd('setPlaybackRate', [+e.target.value]);
  if (curTab === 'video') renderVideos();
}
// YouTube 不讓在 App 裡播的影片（成人頻道常有年齡限制）：記在手機裡，清單不再顯示，並提供到 YouTube 看的連結
const ytBad = () => { try { return new Set(JSON.parse(localStorage.getItem('ep-ytbad') || '[]')); } catch { return new Set(); } };
function ytBlocked(p) {
  if (!p?.id) return;
  const s = ytBad();
  s.add(p.id);
  try { localStorage.setItem('ep-ytbad', JSON.stringify([...s].slice(-500))); } catch {}
  const f = document.querySelector('.yt-frame');
  if (f) f.innerHTML = `<div class="yt-blocked"><p>這支影片 YouTube 不允許在 App 裡播放（可能有年齡限制），之後清單裡不會再出現。</p><a href="#" class="btn" data-open="https://www.youtube.com/watch?v=${encodeURIComponent(p.id)}">到 YouTube 看</a></div>`;
}
const ytSend = (m) => $('#yt-if')?.contentWindow?.postMessage(JSON.stringify(m), '*');
const ytCmd = (func, args = []) => ytSend({ event: 'command', func, args });
// ---------- TED 雙字幕：TED 官方的中英字幕（手機直接向 hls.ted.com 讀，不存在我們這裡），固定顯示在影片下面 ----------
const TED_SUBS = [['both', '雙字幕'], ['zh', '中文'], ['en', '英文'], ['off', '關閉']];
const tedMode = () => { try { return localStorage.getItem('ep-tedsub') || 'both'; } catch { return 'both'; } };
// YouTube 版前面多一段固定片頭：依多出來的秒數分三種。使用者調過一次，同一種片頭的演講都跟著改
const tedKind = (v) => (v.d < 16 ? 'a' : v.d < 19.3 ? 'b' : 'c');
const TED_INTRO = { a: 12, b: 12, c: 15 };
const tedFix = () => { try { return JSON.parse(localStorage.getItem('ep-tedfix') || '{}'); } catch { return {}; } };
const tedOff = (v) => TED_INTRO[tedKind(v)] + (tedFix()[tedKind(v)] || 0);
const tedFixTxt = (v) => { const x = tedFix()[tedKind(v)] || 0; return x ? `已調${x > 0 ? '晚' : '早'} ${Math.abs(x)} 秒` : '還沒調過'; };
const tedTip = (v) => `<details class="yt-tip"><summary>字幕跟聲音對不上？</summary><div class="ted-fix"><button class="btn" data-tedoff="0.5">字幕太快，晚一點</button><button class="btn" data-tedoff="-0.5">字幕太慢，早一點</button><span class="muted" id="ted-fix">${tedFixTxt(v)}</span></div></details>
  <p class="muted ted-src">影片與字幕：TED（CC BY-NC-ND）　<a href="#" data-open="https://www.ted.com/talks/${esc(v.k)}?language=zh-tw">到 TED 看</a></p>`;
function tedNudge(s) {
  const v = V.yt?.ted;
  if (!v) return;
  const f = tedFix(), k = tedKind(v);
  f[k] = Math.round(((f[k] || 0) + s) * 10) / 10;
  try { localStorage.setItem('ep-tedfix', JSON.stringify(f)); } catch {}
  $('#ted-fix').textContent = tedFixTxt(v);
  tedDraw(true);
}
function vttCues(txt) {
  const sec = (s) => s.split(':').reduce((a, x) => a * 60 + +x, 0), out = [];
  for (const b of txt.replace(/\r/g, '').split(/\n{2,}/)) {
    const m = b.match(/([\d:.]+) --> ([\d:.]+)[^\n]*\n([\s\S]+)/);
    if (m) out.push({ s: sec(m[1]), e: sec(m[2]), t: m[3].replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').trim() });
  }
  return out;
}
async function tedLoad(v) {
  const my = V.yt, get = (l) => fetch(`https://hls.ted.com/project_masters/${v.m}/subtitles/${l}/full.vtt`).then((r) => { if (!r.ok) throw new Error(r.status); return r.text(); }).then(vttCues);
  $('#ted-sub .ts-zh').textContent = '載入字幕中…';
  try {
    const [en, zh] = await Promise.all([get('en'), get('zh-tw')]);
    if (!en.length || !zh.length) throw new Error('空的');
    if (V.yt !== my) return;
    my.subs = { en, zh };
    tedDraw(true);
  } catch {
    if (V.yt !== my) return;
    $('#ted-sub .ts-zh').textContent = '讀不到字幕，請檢查網路，再重新打開這支影片。';
  }
}
// 現在該顯示哪一句：講完後多留一下，兩句中間不會一直閃
const cueAt = (list, t) => { let r = ''; for (const c of list) { if (c.s > t) break; r = t < c.e + 1.5 ? c.t : ''; } return r; };
function tedDraw(force) {
  const y = V.yt, box = $('#ted-sub');
  if (!y?.ted || !box) return;
  const m = tedMode();
  TED_SUBS.forEach(([k]) => box.classList.toggle('m-' + k, k === m));
  if (!y.subs || (!force && y.paused)) return;
  const t = y.t + (y.paused || !y.at ? 0 : Math.min(3, ((performance.now() - y.at) / 1000) * y.rate)) - tedOff(y.ted);
  const wait = t < Math.min(y.subs.en[0].s, y.subs.zh[0].s);
  const put = (sel, s) => { const el = box.querySelector(sel); if (el.textContent === s) return; el.textContent = s; box.classList.remove('tight'); };
  put('.ts-en', cueAt(y.subs.en, t).replace(/\s*\n\s*/g, ' '));
  put('.ts-zh', wait ? '片頭播完，字幕就會出現' : cueAt(y.subs.zh, t).replace(/\s*\n\s*/g, ''));
  if (box.scrollHeight > box.clientHeight + 1) box.classList.add('tight'); // 特別長的句子：字縮小，不要被切掉
}
setInterval(() => V.yt?.ted && curTab === 'video' && tedDraw(), 150);
// 字幕：YouTube 的齒輪選單在手機上很難按，改用影片下面的按鈕（中文＝影片有附中文就用，沒有就叫 YouTube 自動翻譯）
const YT_SUBS = [['zh', '中文字幕'], ['en', '英文字幕'], ['off', '不要字幕']];
const ytSub = () => { try { return localStorage.getItem('ep-ytsub') || 'en'; } catch { return 'en'; } };
function ytSubApply() {
  const m = V.yt?.ted ? 'off' : ytSub(), list = V.yt?.tracks || [], find = (re) => list.find((x) => re.test(x.languageCode || ''));
  if (m === 'off') return ytCmd('setOption', ['captions', 'track', {}]), ytCmd('unloadModule', ['captions']);
  ytCmd('loadModule', ['captions']);
  const en = find(/^en/i)?.languageCode || 'en', zh = m === 'zh' && find(/^zh-(Hant|TW|HK)/i);
  const track = zh ? { languageCode: zh.languageCode } : { languageCode: en, ...(m === 'zh' ? { translationLanguage: { languageCode: 'zh-Hant', languageName: '中文（繁體）' } } : {}) };
  ytCmd('setOption', ['captions', 'track', track]);
}
$('#vid-live').addEventListener('click', (e) => {
  const nudge = e.target.closest('[data-tedoff]');
  if (nudge) return tedNudge(+nudge.dataset.tedoff);
  const b = e.target.closest('[data-ytsub]');
  if (!b) return;
  try { localStorage.setItem(V.yt?.ted ? 'ep-tedsub' : 'ep-ytsub', b.dataset.ytsub); } catch {}
  $$('#vid-live [data-ytsub]').forEach((x) => x.setAttribute('aria-pressed', x === b));
  if (V.yt?.ted) return tedDraw(true);
  ytSubApply();
  if (b.dataset.ytsub !== 'off') { const my = V.yt; setTimeout(() => V.yt === my && ytSub() === b.dataset.ytsub && ytSubApply(), 900); } // 字幕功能剛載入時第一次會被忽略，再送一次
});
addEventListener('message', (e) => {
  if (!V.yt || !/^https:\/\/www\.youtube(-nocookie)?\.com$/.test(e.origin) || e.source !== $('#yt-if')?.contentWindow) return;
  let m;
  try { m = typeof e.data === 'string' ? JSON.parse(e.data) : e.data; } catch { return; }
  if (m?.event === 'onError') return void ytBlocked(V.playing); // 例如有年齡限制、頻道不允許嵌入：YouTube 不讓它在 App 裡播
  const i = m?.info;
  if (!i || typeof i !== 'object') return;
  const y = V.yt;
  if (!y.got) ytCmd('addEventListener', ['onError']);
  y.got = true;
  if (Array.isArray(i.captions?.tracklist) && i.captions.tracklist.length) y.tracks = i.captions.tracklist; // 這支影片有哪些字幕
  if (i.duration > 0) y.dur = i.duration;
  if (typeof i.currentTime === 'number') (y.t = i.currentTime), (y.at = performance.now());
  if (i.playbackRate > 0) y.rate = i.playbackRate;
  if (typeof i.playerState === 'number') {
    const was = y.paused;
    y.paused = i.playerState !== 1 && i.playerState !== 3;
    if (i.playerState === 1) {
      if (!y.sub) (y.sub = true), ytCmd('addEventListener', ['onApiChange']), [600, 2000].forEach((ms) => setTimeout(() => V.yt === y && ytSubApply(), ms)); // 開始播就套用上次選的字幕
      NOW.kind = 'yt'; NOW.closed = false;
      document.querySelectorAll('audio, video').forEach((x) => !x.paused && x.pause());
    }
    if (y.paused && !was) tedDraw(true), posRec(V.playing, y.t, y.dur, true);
  }
  if (!y.paused) posRec(V.playing, y.t, y.dur, false);
});
const vPosBadge = (key) => { const b = epPosBadge({ audio: key }); return b ? '　' + b.replace('聽到', '看到').replace('已聽完', '看完') : ''; };
// ---------- 邊聽邊讀：VOA 慢速英語短文，朗讀時反白正在唸的句子，點句子看中文 ----------
const READ_FEEDS = ['voa-asitis', 'voa-science', 'voa-words', 'voa-teacher'];
// 閱讀文章的預覽圖：GitHub 自動更新從文章網頁讀 og:image（data/podcast/read-thumbs.json），沒有就用節目封面
let RTHUMB = null;
function rThumbsLoad() {
  if (RTHUMB) return;
  try { RTHUMB = JSON.parse(localStorage.getItem('ep-rthumb') || 'null'); } catch {}
  RTHUMB ||= {};
  fetch(DATA_BASE + 'podcast/read-thumbs.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((d) => {
    if (!d || JSON.stringify(d) === JSON.stringify(RTHUMB)) return;
    RTHUMB = d;
    try { localStorage.setItem('ep-rthumb', JSON.stringify(d)); } catch {}
    if (!$('#view-read').classList.contains('hidden') && R.feed !== 'books' && !R.ep) renderRead();
  }).catch(() => {});
}
// VOA 很多文章共用同一張節目圖：同一張圖被 3 篇以上用到就當作沒有，改用依標題產生的文字預覽圖
let RTH_DUP = null;
function rThumbUrl(ep) {
  const u = RTHUMB?.[ep.audio];
  if (!u) return '';
  if (!RTH_DUP || RTH_DUP.src !== RTHUMB) {
    const n = {};
    for (const v of Object.values(RTHUMB)) if (v) n[v] = (n[v] || 0) + 1;
    RTH_DUP = { src: RTHUMB, n };
  }
  return RTH_DUP.n[u] >= 3 ? '' : u;
}
const STOP = new Set('a an the of to in on at for and or but is are was were be with from by as how why what who when where this that these those its it his her their our your my can will do does new'.split(' '));
function rTextThumb(ep) {
  const t = rTitle(ep);
  const words = t.replace(/[’']s\b/g, '').replace(/[^\w\s.-]/g, ' ').split(/\s+/).filter(Boolean);
  const key = words.filter((w) => !STOP.has(w.toLowerCase())).slice(0, 2).join(' ') || 'Read';
  const h = [...(ep.title || '')].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);
  return `<span class="rd-txt" style="--bh:${h}" aria-hidden="true"><b>${esc(key)}</b></span>`;
}
const rThumb = (ep) => { const u = rThumbUrl(ep); return u ? `<img loading="lazy" alt="" src="${esc(u)}" onerror="this.replaceWith(Object.assign(document.createElement('span'),{className:'vid-noimg',textContent:'📖'}))">` : rTextThumb(ep); };
// 經典好書的封面：沒有版權問題的做法——依分類配色、用書名第一個字做成書封
const BK_HUE = { '經典小說': 210, '愛情與婚姻小說': 330, '社會寫實與成長小說': 215, '冒險與歷史小說': 15, '推理、懸疑與恐怖': 250, '科幻、奇幻與諷刺': 185, '中國古典小說': 5, '莎士比亞': 345, '中文詩詞與戲曲': 290, '古希臘羅馬哲學': 220, '近代西方哲學': 235, '心理學': 270, '短篇小說': 195, '兒童文學與童話': 45, '經典詩歌': 280, '戲劇': 340, '散文與隨筆': 160, '神話與史詩': 20, '民間故事與奇譚': 30, '東方經典與思想': 0, '西方哲學': 230, '宗教經典': 50, '政治、經濟與社會': 260, '科學經典': 175, '歷史經典': 25, '傳記與自傳': 140, '名言與名篇': 300, '成人文學（18+）': 350 };
function bkCover(b) {
  const h = BK_HUE[bkKind(b)] ?? ([...(b.id || '')].reduce((a, c) => a + c.charCodeAt(0), 0) % 360);
  const ch = [...(b.zh || b.title || '書').replace(/^[《〈「（(]/, '')][0];
  return `<span class="bk-cover" style="--bh:${h}" aria-hidden="true"><i>${esc(ch)}</i><small>${esc(bkKind(b))}</small></span>`;
}
// 文章標題的中文（自動更新翻好的 titles-zh.json）；標題後面的日期跟下面的日期重複，拿掉
let RZH = null;
const rTitle = (ep) => (ep.title || '').replace(/\s+-\s+\w+ \d{1,2},? \d{4}\s*$/, '').trim();
const rTitleZh = (ep) => RZH?.[rTitle(ep)] || '';
async function rTitlesLoad() {
  if (RZH) return;
  try { const r = await fetch(BOOK_BASE.replace('books/', 'podcast/titles-zh.json'), { cache: 'no-cache' }); if (r.ok) RZH = await r.json(); } catch {}
}
// 聽力、影片的標題：每個節目一個檔 podcast/titles/<節目>.json（自動更新翻好的）。有中文就用中文當大標題，英文放下面
const TZ = { map: {}, got: {} };
const tZh = (title) => TZ.map[rTitle({ title })] || L.zh.get((title || '').trim()) || '';
const tMain = (title) => tZh(title) || title || '';
function titlesLoad(id) {
  return (TZ.got[id] ||= (async () => {
    try { const r = await fetch(BOOK_BASE.replace('books/', `podcast/titles/${id}.json`), { cache: 'no-cache' }); if (r.ok) Object.assign(TZ.map, await r.json()); } catch { delete TZ.got[id]; }
  })());
}
const R = { feed: null, data: {}, ep: null, tr: null, n: 15, open: {} };
async function renderRead() {
  await renderRead0();
  rdFull(rdFullPref() && (R.ep || BK.ch) && !$('#view-read').classList.contains('hidden'));
  const on = $('#read-body .rd-strip [aria-pressed="true"]');
  // 選到的在畫面外才捲過去，不然保持從最左邊（經典好書）開始
  if (on) { const st = on.parentElement; if (on.offsetLeft + on.offsetWidth > st.clientWidth) st.scrollLeft = Math.max(0, on.offsetLeft - 12); else st.scrollLeft = 0; }
}
async function renderRead0() {
  const box = $('#read-body');
  if (!L.feeds) { try { L.feeds = await api.podcastFeeds(); } catch { L.feeds = []; } }
  const feeds = READ_FEEDS.map((id) => L.feeds.find((f) => f.id === id)).filter(Boolean);
  rThumbsLoad(); podCoversLoad();
  R.feed ||= 'books'; // 預設先看經典好書（排在最前面，不會被擠出畫面）
  const f = feeds.find((x) => x.id === R.feed);
  $('#view-read').classList.toggle('in-book', !!R.ep);
  if (R.feed !== 'books') await rTitlesLoad();
  if (R.ep) return renderArticle(box, f);
  const d = R.data[R.feed];
  // 上面只有「好書／VOA 短文」兩格；VOA 的節目選了 VOA 才出現
  if (f) R.voa = f.id;
  const voa = R.voa || feeds[0]?.id;
  const chips = `<div class="seg rd-seg"><button data-rf="books" aria-pressed="${R.feed === 'books'}">經典好書</button>${voa ? `<button data-rf="${esc(voa)}" aria-pressed="${R.feed !== 'books'}">VOA 短文</button>` : ''}</div>
    ${R.feed === 'books' ? '' : `<div class="vid-chips rd-strip">${feeds.map((x) => `<button class="vid-chip" data-rf="${esc(x.id)}" aria-pressed="${x.id === R.feed}"><b>${esc(x.name.replace(/^VOA /, '').replace(/（.*）/, ''))}</b></button>`).join('')}</div>`}`;
  if (R.feed === 'books') return renderBooks(box, chips);
  box.innerHTML = `${chips}
    ${!f ? '<p class="muted">讀不到節目清單。</p>' : d?.error ? `<p class="muted">${esc(d.error)}</p>` : d ? `<div class="vid-list rd-list">${d.episodes.slice(0, R.n).map((ep, i) => `<button class="vid-item${isSeen('r:' + ep.audio) ? ' seen' : ''}" data-rep="${i}"><span class="vid-thumb">${rThumb(ep, f)}${ep.duration ? `<i class="vid-dur">${esc(fmtDur(ep.duration))}</i>` : ''}${isSeen('r:' + ep.audio) ? '<i class="vid-seen">✓ 讀過</i>' : ''}</span><span class="vid-txt"><b>${esc(rTitleZh(ep) || rTitle(ep))}</b>${rTitleZh(ep) ? `<span class="t-en">${esc(rTitle(ep))}</span>` : ''}<small>${esc(fmtDate(ep.date))}${badges(ep)}</small></span></button>`).join('')}</div>${d.episodes.length > R.n ? '<button class="btn subtle" data-rmore>看更多篇</button>' : ''}` : '<p class="muted">讀取文章中…</p>'}`;
  box.onclick = readClick;
  if (f && !d) {
    try { R.data[f.id] = await api.getPodcast(f.url); } catch (e) { R.data[f.id] = { error: `讀不到「${f.name}」：${errMsg(e)}`, episodes: [] }; }
    if (R.feed === f.id && !R.ep && !$('#view-read').classList.contains('hidden')) renderRead();
  }
}
function renderArticle(box, f) {
  const ep = R.ep;
  const t = R.tr;
  const body = !t ? '<p class="muted">載入文章中…</p>' : t.error ? `<p class="muted">${esc(t.error)}</p>`
    : t.lines.map((l, i) => l.ad ? '' : `<span class="rd-s" data-rs="${i}">${esc(l.en)} </span>${R.open[i] ? `<span class="rd-zh">${sayBtn(l.en)} ${esc(l.zh || '（還沒有翻譯）')}</span>` : ''}${l.para || (i + 1) % 4 === 0 ? '<span class="rd-pb"></span>' : ''}`).join('');
  const eps = R.data[R.feed]?.episodes || [];
  const cur = eps.findIndex((x) => x.audio === ep.audio);
  box.innerHTML = `<div class="ls-top"><button class="btn subtle bk-back" data-rback>← 回到文章列表</button></div>
    ${eps.length > 1 ? `<label class="rd-pick">${esc(f?.name || '文章')}<select class="pick" id="rd-pick" aria-label="換一篇文章">${eps.slice(0, Math.max(R.n || 15, cur + 1)).map((x, i) => `<option value="${i}" ${i === cur ? 'selected' : ''}>${esc(rTitleZh(x) || rTitle(x))}</option>`).join('')}</select></label>` : ''}
    <article class="rd-art"><h2>${esc(rTitle(ep))}</h2>${rTitleZh(ep) ? `<p class="muted">${esc(rTitleZh(ep))}</p>` : ''}
    <div class="rd-bar"><audio id="rd-audio" controls preload="auto" data-key="${esc(ep.audio)}" src="${esc(ep.audio)}"></audio>
    <div class="vid-ctl">${rdFullBtns('data-rback')}${typeBtn()}${rdZhBtn('data-rzh', R.allZh)}<label class="au-rate">速度<select class="pick" id="rd-rate">${[0.75, 0.9, 1].map((r) => `<option value="${r}" ${r === (R.rate || 1) ? 'selected' : ''}>${r}×</option>`).join('')}</select></label></div></div>
    <div class="rd-text">${body}</div></article>`;
  const au = $('#rd-audio');
  if (R.pos) { const p = R.pos; au.addEventListener('loadedmetadata', () => (au.currentTime = p), { once: true }); }
  au.playbackRate = R.rate || 1;
  au.addEventListener('ratechange', () => {});
  $('#rd-rate').onchange = (e) => ((R.rate = +e.target.value), (au.playbackRate = R.rate));
  au.ontimeupdate = () => readSync();
  $('#rd-pick') && ($('#rd-pick').onchange = (e) => { const b = document.createElement('button'); b.dataset.rep = e.target.value; box.appendChild(b); b.click(); b.remove(); });
  trackDone(au, 'r:' + ep.audio);
  box.onclick = readClick;
}
function readSync() {
  const au = $('#rd-audio');
  const t = R.tr;
  if (!au || !t?.lines || !timingOf(t) || !isFinite(au.duration)) return;
  let times;
  try { times = timesOf(t, au.duration); } catch { return; }
  const now = au.currentTime;
  let cur = -1;
  for (let i = 0; i < times.length; i++) if (times[i] != null && times[i] <= now + 0.05) cur = i;
  if (cur === R.cur) return;
  R.cur = cur;
  $$('#read-body .rd-s.on').forEach((x) => x.classList.remove('on'));
  const el = $(`#read-body [data-rs="${cur}"]`);
  if (el) {
    el.classList.add('on');
    const r = el.getBoundingClientRect();
    if (r.top < 120 || r.bottom > innerHeight - 80) el.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }
}
async function readClick(e) {
  const chip = e.target.closest('[data-rf]');
  if (chip) return bookStop(), (R.feed = chip.dataset.rf), (R.n = 15), renderRead();
  if (R.feed === 'books') return bookClick(e);
  if (e.target.closest('[data-rmore]')) return (R.n += 15), renderRead();
  if (e.target.closest('[data-rback]')) { R.pos = 0; R.ep = null; R.tr = null; R.open = {}; R.cur = null; return renderRead(); }
  if (e.target.closest('[data-rzh]')) {
    R.allZh = !R.allZh;
    R.open = {};
    if (R.allZh) R.tr?.lines?.forEach((_, i) => (R.open[i] = true));
    R.pos = $('#rd-audio')?.currentTime || 0; R.cur = null;
    const playing = !$('#rd-audio')?.paused;
    renderRead();
    if (playing) $('#rd-audio')?.play().catch(() => {});
    return;
  }
  const s = e.target.closest('[data-rs]');
  if (s) {
    if (getSelection().toString().trim()) return; // 正在反白查字，不要切換中文
    const i = +s.dataset.rs;
    R.open[i] = !R.open[i];
    const zh = s.nextElementSibling?.classList.contains('rd-zh') ? s.nextElementSibling : null;
    if (zh) zh.remove();
    else s.insertAdjacentHTML('afterend', `<span class="rd-zh">${sayBtn(R.tr.lines[i].en)} ${esc(R.tr.lines[i].zh || '（還沒有翻譯）')}</span>`);
    return;
  }
  const epb = e.target.closest('[data-rep]');
  if (epb) {
    const f = L.feeds.find((x) => x.id === R.feed);
    const ep = R.data[R.feed].episodes[+epb.dataset.rep];
    document.querySelectorAll('audio, video').forEach((m) => !m.paused && m.pause());
    R.ep = ep; R.tr = null; R.open = {}; R.pos = 0; R.cur = null; R.allZh = false;
    renderRead();
    window.scrollTo(0, 0);
    try {
      const res = await api.getTranscript(ep.link, false, { link: ep.link, audio: ep.audio, title: ep.title, date: ep.date, pages: ep.pages || [], feed: f.url });
      R.tr = { audio: ep.audio, lines: res.lines, timing: res.timing };
      if (R.tr.lines.some((l) => l.en && !l.zh)) {
        try { const z = await api.translateMany(R.tr.lines.filter((l) => !l.zh).map((l) => l.en)); R.tr.lines.forEach((l) => (l.zh ||= z?.[l.en] || '')); } catch {}
      }
    } catch (err) { R.tr = { error: `這篇還沒有文字稿（${errMsg(err)}）` }; }
    if (R.ep === ep) { R.pos = $('#rd-audio')?.currentTime || 0; renderRead(); }
  }
}
// ---------- 經典小說：公共領域的英文小說（古騰堡計畫），原文＋中文，點句子看中文、可以朗讀；自動更新每次翻一部分 ----------
const BOOK_BASE = window.EP_WEB ? 'data/books/' : 'https://kent70188-oss.github.io/english-practice/data/books/';
const bkTop = () => { const v = $('#view-read'); if (v) v.scrollTop = 0; window.scrollTo(0, 0); };
const BK = { idx: null, err: '', book: null, ch: null, data: null, open: {}, allZh: false, reading: false, q: '' };
// 我的書架：收藏想讀的書，書單最上面一排
const bkFavs = () => { try { return JSON.parse(localStorage.getItem('ep-bk-fav') || '[]'); } catch { return []; } };
function bkFavToggle(id) { const f = bkFavs(); const i = f.indexOf(id); if (i >= 0) f.splice(i, 1); else f.unshift(id); try { localStorage.setItem('ep-bk-fav', JSON.stringify(f)); } catch {} }
const bookPos = () => { try { return JSON.parse(localStorage.getItem('ep-books') || '{}'); } catch { return {}; } };
const bookSave = (id, v) => {
  try {
    if (v.line != null && BK.data?.lines && BK.ch?.n === v.ch) {
      const ls = BK.data.lines;
      let para = 0;
      for (let k = 0; k < v.line && k < ls.length; k++) if (ls[k].para) para++;
      Object.assign(v, { para, pct: Math.round((100 * v.line) / Math.max(1, ls.length - 1)), text: (ls[v.line]?.en || '').slice(0, 70) });
    }
    const a = bookPos();
    a[id] = { ...(a[id] || {}), ...v, t: Date.now() };
    localStorage.setItem('ep-books', JSON.stringify(a));
  } catch {}
};
// 捲動時自動記住畫面最上面那一句（每本書分開記）
let bkScrollT = 0;
document.addEventListener('scroll', (ev) => {
  if (ev.target !== $('#view-read') && ev.target !== document) return;
  if (R.feed !== 'books' || !BK.ch || !BK.data?.lines || BK.restoring) return;
  if ($('#view-read')?.classList.contains('hidden')) return;
  clearTimeout(bkScrollT);
  bkScrollT = setTimeout(() => {
    const first = [...$$('#read-body [data-bs]')].find((x) => x.getBoundingClientRect().top > 70);
    if (first) bookSave(BK.book.id, { ch: BK.ch.n, line: +first.dataset.bs });
  }, 600);
}, { passive: true, capture: true });
// 以前翻好的中文裡有幾個沒轉乾淨的字，讀進來時順手換掉
const bookJSON = async (p, gz) => {
  let r = gz ? await bookGz(BOOK_BASE + p) : await fetch(BOOK_BASE + p, { cache: 'no-cache' });
  if (!r.ok && !gz) r = await bookGz(BOOK_BASE + p); // 目錄還是舊的，但這一章剛壓縮好
  if (!r.ok) throw new Error(String(r.status));
  return JSON.parse((await r.text()).replace(/要么/g, '要嘛').replace(/答复/g, '答覆').replace(/反复/g, '反覆'));
};
// 翻好的章存成壓縮檔（.json.gz）；讀不到就讀沒壓縮的
async function bookGz(u) {
  if (window.EP_GZ) return window.EP_GZ(u);
  const r = await fetch(u + '.gz', { cache: 'no-cache' }).catch(() => null);
  if (!r?.ok) return fetch(u, { cache: 'no-cache' });
  const b = new Uint8Array(await r.arrayBuffer());
  return new Response(b[0] === 0x1f && b[1] === 0x8b ? new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip')) : b);
}
// 整本書中文翻好幾 %（照每章句數加權）
function bookZh(b) {
  if (b.chapters.some((c) => c.orig)) return Math.round(100 * b.chapters.filter((c) => !c.orig).length / Math.max(1, b.chapters.length));  // 中文原文書：算英譯了幾回
  return Math.round(100 * b.chapters.reduce((a, c) => a + (c.done || 0) * c.lines, 0) / Math.max(1, b.chapters.reduce((a, c) => a + c.lines, 0)));
}
// 書的頁面上方：這本書翻譯完成幾 %（使用者 12/25 要求）
function bkZhSum(b) {
  const n = b.chapters.length, zh = bookZh(b);
  if (!n) return '';
  if (b.chapters.some((c) => c.orig)) {
    const k = b.chapters.filter((c) => !c.orig).length;
    return `<p class="bk-zhsum">${zh >= 100 ? '英譯：全書都翻好了' : `英譯：完成約 ${zh}%（${k}／${n} 回）`}</p>`;
  }
  const k = b.chapters.filter((c) => (c.done || 0) >= 1).length;
  return `<p class="bk-zhsum">${k === n ? '中文翻譯：全書都翻好了' : `中文翻譯：完成約 ${Math.min(zh, 99)}%（${k}／${n} 章已翻完${k < n ? '，其餘會陸續補上' : ''}）`}</p>`;
}
// 全書讀了幾 %：讀完的章＋目前這一章讀到的位置（照字數算）
function bookRead(b, at = bookPos()[b.id]) {
  const total = b.chapters.reduce((a, c) => a + (c.words || 0), 0) || 1;
  let got = 0;
  for (const c of b.chapters) {
    if (isSeen(`bk:${b.id}:${c.n}`)) got += c.words || 0;
    else if (at?.ch === c.n) got += ((c.words || 0) * (at.pct || 0)) / 100;
  }
  return Math.min(100, Math.round((100 * got) / total));
}
// 經典好書的分類：大類 → 小分類（沒有書的分類不會顯示）
const BK_GROUPS = [
  ['自己上傳', ['我上傳的書']],
  ['小說', ['愛情與婚姻小說', '社會寫實與成長小說', '冒險與歷史小說', '推理、懸疑與恐怖', '科幻、奇幻與諷刺', '中國古典小說', '短篇小說', '經典小說']],
  ['詩歌與戲劇', ['經典詩歌', '中文詩詞與戲曲', '莎士比亞', '戲劇']],
  ['兒童與散文', ['兒童文學與童話', '散文與隨筆']],
  ['神話與民間故事', ['神話與史詩', '民間故事與奇譚']],
  ['哲學與思想', ['東方經典與思想', '古希臘羅馬哲學', '近代西方哲學', '西方哲學', '宗教經典']],
  ['心理學與社會科學', ['心理學', '政治、經濟與社會']],
  ['科學', ['科學經典']],
  ['歷史與人物', ['歷史經典', '傳記與自傳', '名言與名篇']],
  ['成人讀物（18+）', ['成人文學（18+）']],
];
const BK_KINDS = BK_GROUPS.flatMap(([, ks]) => ks);
const BK_REGIONS = ['中國', '日本・印度・亞洲', '歐洲', '美洲', '澳洲', '非洲與中東'];
const BK_LEVELS = ['初級', '初中級', '中級', '中高級', '高級'];
const bkKind = (b) => (BK_KINDS.includes(b.kind) ? b.kind : '經典小說');
function bkGroupOf(kind) { return (BK_GROUPS.find(([, ks]) => ks.includes(kind)) || BK_GROUPS[1])[0]; }
// 篩選只在這次打開 App 時有效：以前會記住，下次打開只看到一部分的書，像是書不見了
let bkF = {};
const bkFilt = () => bkF;
const bkSetFilt = (o) => (bkF = { ...bkF, ...o });
function bkMatch(b, f, q) {
  if (f.group && bkGroupOf(bkKind(b)) !== f.group) return false;
  if (f.kind && bkKind(b) !== f.kind) return false;
  if (f.region && b.region !== f.region) return false;
  if (f.level && b.level !== f.level) return false;
  if (q) { const t = `${b.zh} ${b.title} ${b.author} ${b.desc} ${b.kind} ${b.region || ''}`.toLowerCase(); if (!q.toLowerCase().split(/\s+/).filter(Boolean).every((w) => t.includes(w))) return false; }
  return true;
}
function bkCard(b) {
  const done = bookRead(b), zh = bookZh(b);
  const orig = b.chapters.some((c) => c.orig);
  const info = [b.level, `${b.chapters.length} 章`, zh >= 100 ? '' : `${orig ? '英譯' : '中文'} ${zh}%`].filter(Boolean).join('・');
  return `<button class="bk-card" data-bk="${esc(b.id)}">${bkCover(b)}<b>${esc(b.zh)}</b><span class="bk-en">${esc(b.title)}｜${esc(b.author)}</span><span class="bk-tags">${esc(info)}${done ? `・<span class="bk-tag on">讀了 ${done}%</span>` : ''}</span><span class="bk-desc">${esc(b.desc)}</span></button>`;
}
const BK_SHORT = 4;
function bkResults(books) {
  const f = bkFilt(), q = (BK.q || '').trim();
  const hit = books.filter((b) => bkMatch(b, f, q));
  if (!hit.length) return `<p class="muted bk-empty">找不到符合的書。${q || f.region || f.level ? '<button class="btn subtle sm" data-bkclear>清除篩選</button>' : ''}</p>`;
  const sortZh = bkSortZh();
  const kinds = BK_KINDS.map((k) => [k, hit.filter((b) => bkKind(b) === k)]).filter(([, bs]) => bs.length);
  const short = !q && !f.kind && kinds.length > 1; // 好幾類一起列時，每類先放幾本
  return `${q || f.region || f.level ? `<p class="muted bk-count">找到 ${hit.length} 本</p>` : ''}` + kinds.map(([k, bs]) => {
    const list = sortZh ? [...bs].sort((a, b) => bookZh(b) - bookZh(a)) : bs;
    return `<h3 class="bk-kind">${k}<small>${bs.length} 本</small></h3><div class="bk-list">${(short ? list.slice(0, BK_SHORT) : list).map(bkCard).join('')}</div>${short && list.length > BK_SHORT ? `<button class="btn subtle bk-all" data-bkallkind="${esc(k)}">看全部 ${list.length} 本</button>` : ''}`;
  }).join('');
}
function bkListHtml(books) {
  const f = bkFilt(), pos = bookPos();
  const groups = BK_GROUPS.filter(([, ks]) => books.some((b) => ks.includes(bkKind(b))));
  const subs = f.group ? (BK_GROUPS.find(([g]) => g === f.group)?.[1] || []).filter((k) => books.some((b) => bkKind(b) === k)) : [];
  const recent = books.filter((b) => pos[b.id]?.ch).sort((a, b) => (pos[b.id].t || 0) - (pos[a.id].t || 0)).slice(0, 8);
  const regions = BK_REGIONS.filter((r) => books.some((b) => b.region === r));
  const chip = (attr, val, on, label) => `<button class="vid-chip" ${attr}="${esc(val)}" aria-pressed="${on}"><b>${label}</b></button>`;
  const favs = bkFavs().map((id) => books.find((b) => b.id === id)).filter(Boolean);
  const row = (b) => `<button class="bk-row" data-bk="${esc(b.id)}"><b>${esc(b.zh)}</b><small>${pos[b.id]?.ch ? `讀了 ${bookRead(b, pos[b.id])}%` : '還沒開始'}</small></button>`;
  const [last, ...others] = recent;
  const lastCh = last?.chapters.find((c) => c.n === pos[last.id].ch);
  const onShelf = favs, other = others.filter((b) => !favs.includes(b));
  const nf = [f.region, f.level, bkSortZh()].filter(Boolean).length;
  return `${last ? `<button class="bk-last" data-bk="${esc(last.id)}">${bkCover(last)}<span><small class="hm-accent">繼續閱讀</small><b>${esc(last.zh)}</b><small>${esc(lastCh?.zh_title || lastCh?.title || '')}・讀了 ${bookRead(last, pos[last.id])}%</small></span></button>` : ''}
    ${onShelf.length || other.length ? `<details class="bk-mine"${BK.mineOpen ? ' open' : ''}><summary>我的書架和讀過的書<small>${onShelf.length + other.length} 本</small></summary>
      ${onShelf.length ? `<div class="bk-shelf">${onShelf.map(row).join('')}</div>` : ''}${other.length ? `<div class="bk-recent">${other.map(row).join('')}</div>` : ''}</details>` : ''}
    <div class="bk-search">${BK.qOpen || BK.q ? `<input id="bk-q" type="search" placeholder="搜尋書名、作者" aria-label="搜尋書名或作者（中英文都可以）" value="${esc(BK.q || '')}" autocomplete="off"><button class="btn subtle bk-qbtn" data-bkqx aria-label="關閉搜尋">✕</button>` : `<button class="btn subtle bk-qbtn" data-bkq aria-label="搜尋書名或作者">🔍</button>`}<button class="btn subtle bk-filt${nf ? ' on' : ''}" data-bkfilt aria-expanded="${!!BK.filtOpen}">篩選${nf ? ` ${nf}` : ''}</button></div>
    <div class="bk-sort${BK.filtOpen ? '' : ' hidden'}">
      <label class="rd-pick">地區<select class="pick" id="bk-region" aria-label="地區"><option value="">全部地區</option>${regions.map((r) => `<option ${f.region === r ? 'selected' : ''}>${r}</option>`).join('')}</select></label>
      <label class="rd-pick">程度<select class="pick" id="bk-level" aria-label="程度"><option value="">全部程度</option>${BK_LEVELS.filter((l) => books.some((b) => b.level === l)).map((l) => `<option ${f.level === l ? 'selected' : ''}>${l}</option>`).join('')}</select></label>
      <button class="btn subtle sm${bkSortZh() ? ' on' : ''}" data-bksort aria-pressed="${bkSortZh()}">${bkSortZh() ? '✓ ' : ''}中文翻得多的排前面</button></div>
    <div class="vid-chips rd-strip bk-groups">${chip('data-bkgroup', '', !f.group, '全部')}${groups.map(([g]) => chip('data-bkgroup', g, f.group === g, g)).join('')}</div>
    ${subs.length > 1 ? `<div class="vid-chips rd-strip bk-subs">${chip('data-bkkind', '', !f.kind, '全部')}${subs.map((k) => chip('data-bkkind', k, f.kind === k, k)).join('')}</div>` : ''}
    <div id="bk-results">${bkResults(books)}</div>
    <p class="muted bk-note">書庫裡的書都是版權已經過期（公共領域）的經典作品，可以合法免費閱讀；「自己上傳」的書只存在你的裝置裡，請只匯入你有權使用的檔案。點句子看中文，反白單字查字典。</p>`;
}
function bkChapterPick(b, n) {
  const at = bookPos()[b.id];
  return `<label class="rd-pick">跳到章節<select class="pick" id="bk-chpick" aria-label="跳到章節">${n ? '' : '<option value="">選一章…</option>'}${b.chapters.map((c) => `<option value="${c.n}" ${c.n === n ? 'selected' : ''}>${c.n}. ${esc(c.zh_title || c.title)}${isSeen(`bk:${b.id}:${c.n}`) ? '　✓' : at?.ch === c.n && at.pct ? `　讀到 ${at.pct}%` : ''}</option>`).join('')}</select></label>`;
}
// 閱讀的大按鈕：圖示在上、字在下，平均分滿一行
const rdText = (s, cn) => pieces(s, cn).map(esc).join('<span class="rd-pb"></span><span class="rd-in"></span>');
const rdBtn = (attr, ic, text, cls = '') => `<button class="rd-tool ${cls}" ${attr}><span class="ic">${icon(ic)}</span><span>${text}</span></button>`;
const rdZhBtn = (attr, on) => rdBtn(`${attr} aria-pressed="${on}"`, 'words', on ? '收起中文' : '全部中文', on ? 'on' : '');
const rdSay = (on) => `<span class="ic">${icon(on ? 'x' : 'speaker')}</span><span>${on ? '停止' : '朗讀'}</span>`;
// 閱讀全螢幕：打開文章或章節時預設放大到整個頁面（藏起選單、上面的選項），可以縮小
function rdFullPref() { try { return localStorage.getItem('ep-rd-full') !== '0'; } catch { return true; } }
function rdFull(on) { if (!(R.ep || BK.ch)) closeType(); document.body.classList.toggle('rd-full', !!on); }
function rdFullBtns(back) {
  return rdBtn(back, 'back', '返回', 'rd-fullonly') + rdBtn(`data-rdfull aria-pressed="${rdFullPref()}"`, rdFullPref() ? 'shrink' : 'expand', rdFullPref() ? '縮小' : '全螢幕');
}
function bkSortZh() { try { return localStorage.getItem('ep-bk-sort') === 'zh'; } catch { return false; } }

// 自己上傳的書：翻譯進度（邊翻邊更新這一塊，不重畫整頁）
function bkProgHtml(b) {
  const p = bookZh(b), left = b.chapters.some((c) => c.done < 1);
  if (!left) return '<div class="infobar"><span class="ic">✓</span>整本翻好了。中文是機器翻譯，點句子打開中文後，可以按「修改翻譯」自己校正。</div>';
  const s = myState(b), c = s.n && b.chapters.find((x) => x.n === s.n);
  const msg = !navigator.onLine ? '沒有網路，連上後會繼續翻。'
    : s.wait ? `Google 翻譯暫時不讓連（短時間翻太多），約 ${s.wait} 分鐘後自動再試。`
    : c ? `正在翻「${esc(c.title)}」${s.mins ? `，大約還要 ${s.mins} 分鐘` : ''}。${s.focus ? '螢幕會保持亮著，請留在這個 App。' : ''}`
    : s.other ? '正在翻別本書，按下面的按鈕可以先翻這本。' : '準備翻譯中…';
  return `<div class="bk-prog"><div class="bk-prog-h"><b>中文翻譯 ${p}%</b></div><div class="bk-bar"><i style="width:${Math.max(p, 1)}%"></i></div><p>${msg}</p>
    <button class="btn ${s.focus ? 'subtle' : 'primary'}" data-bkfocus="${s.focus ? 0 : 1}">${s.focus ? '停止一次翻完' : '一次翻完這本'}</button>${s.wait ? '<button class="btn subtle" data-bkretry>現在再試一次</button>' : ''}
    <small>手機鎖起來或切到別的 App 時，翻譯會暫停。</small></div>`;
}
// 重複匯入的書：書單和那本書的頁面上提醒，按一下合併
function bkDupeHtml(id) {
  const g = dupeBooks().filter((x) => !id || x.some((b) => b.id === id));
  if (!g.length) return '';
  return `<div class="bk-prog"><p>${g.map((x) => `「${esc(x[0].zh)}」匯入了 ${x.length} 次，內容一樣。`).join('<br>')}</p><button class="btn primary" data-bkmerge>合併，只留一本</button><small>翻好的中文、你改過的句子和讀到的位置都會保留。</small></div>`;
}
async function renderBooks(box, chips) {
  if (!BK.idx && !BK.err) {
    box.innerHTML = `${chips}<p class="muted">讀取書單中…</p>`;
    box.onclick = readClick;
    try { BK.idx = await bookJSON('index.json'); } catch { BK.err = '小說還在準備中：自動更新會從古騰堡計畫下載原文、慢慢翻成中文，第一次大約半天內會出現。'; }
    if (R.feed === 'books' && !$('#view-read').classList.contains('hidden')) renderRead();
    return;
  }
  const books = [...myCached(), ...(BK.idx?.books || [])];
  const pos = bookPos();
  let html;
  if (!BK.book) {
    html = BK.err ? `<p class="muted">${esc(BK.err)}</p>` : (myFailed() ? '<div class="bk-prog"><p>你自己上傳的書暫時讀不到，書還在這支手機裡，沒有被刪掉。</p><button class="btn primary" data-bkagain>再讀一次</button></div>' : '') + bkDupeHtml() + bkListHtml(books);
  } else if (!BK.ch) {
    const b = BK.book;
    html = `<div class="ls-top"><button class="btn subtle bk-back" data-bkback>← 書目</button></div>
      <h2 class="bk-h">${esc(b.zh)}<small>${b.my && b.title === b.zh ? '' : `${esc(b.title)}｜`}${esc(b.author)}</small></h2><p class="muted">${esc(b.desc)}</p>${b.my ? '' : bkZhSum(b)}
      ${b.my ? `${bkDupeHtml(b.id)}<div id="bk-prog">${bkProgHtml(b)}</div><div class="bk-acts"><button class="btn subtle" data-bkrename>✏️ 改書名</button><button class="btn subtle" data-bknames>👤 人名對照</button>${window.EP_WEB ? '<button class="btn subtle" data-bkexport>⬇️ 匯出這本書</button>' : ''}<button class="btn subtle" data-bkdel>🗑️ 刪除這本書</button></div><div id="bk-names"></div>` : ''}
      <button class="btn subtle sm bk-fav${bkFavs().includes(b.id) ? ' on' : ''}" data-bkfav aria-pressed="${bkFavs().includes(b.id)}">${bkFavs().includes(b.id) ? '★ 已放進我的書架' : '☆ 放進我的書架'}</button>
      ${(() => {
        const at = pos[b.id], c = at?.ch && b.chapters.find((x) => x.n === at.ch);
        if (!c) return '';
        const when = at.t ? new Date(at.t).toLocaleDateString('zh-TW', { month: 'numeric', day: 'numeric' }) : '';
        return `<div class="bk-resume"><div><b>上次讀到這裡</b><small>${esc(c.title)}${c.zh_title ? `（${esc(c.zh_title)}）` : ''}</small><small>全書讀了約 ${bookRead(b, at)}%${at.pct != null ? `，這一章讀到 ${at.pct}%` : ''}${when ? `　${when}` : ''}</small>${at.text ? `<span class="bk-snip">${esc(at.text)}</span>` : ''}</div><button class="btn primary" data-bkjump="${c.n}">跳到這裡</button></div>`;
      })()}
      ${b.chapters.length > 15 ? bkChapterPick(b) : ''}
      <div class="vid-eps">${b.chapters.map((c) => `<button class="vid-ep${isSeen(`bk:${b.id}:${c.n}`) ? ' seen' : ''}" data-bkch="${c.n}"><span class="vid-play">${isSeen(`bk:${b.id}:${c.n}`) ? '✓' : c.n}</span><span><b>${esc(c.title)}</b>${c.zh_title ? `<small>${esc(c.zh_title)}</small>` : ''}<small>${c.orig ? `中文原文 ${c.lines} 句　英譯準備中` : `約 ${c.words} 字　<span data-zhst>${chZhTxt(c)}</span>`}</small></span></button>`).join('')}</div>`;
  } else {
    const b = BK.book, c = BK.ch, d = BK.data;
    const cuts = d?.lines ? extraBreaks(d.lines) : null;
    const body = !d ? '<p class="muted">載入章節中…</p>' : d.error ? `<p class="muted">${esc(d.error)}</p>`
      : d.lines.map((l, i) => !l.en ? `<span class="rd-s rd-cn" data-bs="${i}">${rdText(cnQuotes(l.zh), 1)}</span>${l.para || cuts.has(i) ? '<span class="rd-pb"></span>' : ''}` : `<span class="rd-s" data-bs="${i}">${rdText(l.en)} </span>${BK.open[i] ? bkZhHtml(l, i) : ''}${l.para || cuts.has(i) ? '<span class="rd-pb"></span>' : ''}`).join('');
    const prev = b.chapters.find((x) => x.n === c.n - 1), next = b.chapters.find((x) => x.n === c.n + 1);
    html = `<div class="ls-top"><button class="btn subtle bk-back" data-bkhome>← 書目</button><button class="btn subtle bk-back" data-bkback>章節目錄</button></div>
      ${bkChapterPick(b, c.n)}
      <article class="rd-art"><h2>${esc(c.title)}</h2>${c.zh_title ? `<p class="muted">${esc(c.zh_title)}</p>` : ''}
      <div class="rd-bar"><div class="vid-ctl">${rdFullBtns('data-bkback')}${typeBtn()}${d?.orig ? '' : rdZhBtn('data-bkzh', BK.allZh)}${b.my ? rdBtn('data-bkredo', 'refresh', '重翻這章') : ''}${d?.orig ? '' : `<button class="rd-tool play" data-bkread>${rdSay(BK.reading)}</button>`}</div></div>
      ${d?.cast?.length ? `<details class="rd-cast" open><summary>本段人物</summary><ul>${d.cast.map((p) => `<li><b>${esc(p.zh)}</b><span lang="en">${esc(p.en)}</span>${p.note ? `<small>${esc(p.note)}</small>` : ''}</li>`).join('')}</ul></details>` : ''}
      ${d?.orig ? '<div class="infobar"><span class="ic">ℹ️</span>這一回還沒英譯，先放中文原文；App 自譯翻好這一回，就會自動換成中英對照。</div>' : ''}
      <div class="rd-text">${body}</div>
      <div class="bk-nav">${prev ? `<button class="btn subtle" data-bkch="${prev.n}">← 上一章</button>` : '<span></span>'}<button class="btn primary" data-bkdone>${next ? '讀完了，下一章 →' : '讀完了 ✓'}</button></div></article>`;
  }
  $('#view-read').classList.toggle('in-book', !!BK.book); // 打開一本書後，不再顯示上面的來源和說明
  box.innerHTML = (BK.book ? '' : chips) + html;
  box.onclick = readClick;
  $('#bk-region') && ($('#bk-region').onchange = (e) => (bkSetFilt({ region: e.target.value }), renderRead()));
  $('#bk-level') && ($('#bk-level').onchange = (e) => (bkSetFilt({ level: e.target.value }), renderRead()));
  ['.bk-groups', '.bk-subs'].forEach((sel) => { const on = $(`${sel} [aria-pressed="true"]`); if (on && on.offsetLeft + on.offsetWidth > on.parentElement.clientWidth) on.scrollIntoView({ block: 'nearest', inline: 'center' }); });
  $('#bk-q') && ($('#bk-q').oninput = (e) => { BK.q = e.target.value; const r = $('#bk-results'); if (r) r.innerHTML = bkResults(books); });
  $('#bk-chpick') && ($('#bk-chpick').onchange = (e) => e.target.value && bookOpen(+e.target.value));
  if (BK.ch && BK.data?.lines && !BK.reading) {
    const at = bookPos()[BK.book.id];
    if (at?.ch === BK.ch.n && at.line > 0) $(`#read-body [data-bs="${at.line}"]`)?.classList.add('bk-mark');
  }
}
// 設定頁「匯入書籍」：匯入後放進經典好書的「自己上傳」
document.addEventListener('click', (e) => { if (e.target.closest('[data-setimport]')) $('#set-bkfile')?.click(); if (e.target.closest('[data-setopen]')) { const id = e.target.closest('[data-setopen]').dataset.setopen; showTab('read'); $('[data-rf="books"]')?.click(); BK.ch = null; BK.book = myCached().find((b) => b.id === id) || null; bkSetFilt({ group: '自己上傳', kind: '' }); renderRead(); bkTop(); } });
document.addEventListener('change', async (e) => {
  if (e.target.id !== 'set-bkfile') return;
  const fs = [...(e.target.files || [])];
  e.target.value = '';
  if (!fs.length) return;
  const btn = $('[data-setimport]'), msg = $('#set-imp-msg'), many = fs.length > 1, rows = [];
  btn.disabled = BK.importing = true;
  msg.textContent = '';
  // 一本一本來：有一本讀不了，其他的照樣匯入
  for (const [i, f] of fs.entries()) {
    try {
      const id = await importFile(f, (t) => { btn.textContent = many ? `第 ${i + 1}/${fs.length} 本　${t}` : t; });
      const b = myCached().find((x) => x.id === id), name = esc(b?.zh || f.name);
      rows.push(`<div class="set-imp-row"><span>${wasDup() ? `「${name}」已經匯入過了，沒有重複加入。` : `已匯入「${name}」，${b?.chapters.every((c) => c.done === 1) ? '中文已經翻好。' : '正在背景翻成中文。'}`}</span><button class="btn subtle" data-setopen="${esc(id)}">去讀這本書</button></div>`);
    } catch (err) { rows.push(`<div class="set-imp-row"><span>${many ? `「${esc(f.name)}」` : ''}匯入失敗：${esc(errMsg(err))}</span></div>`); }
    msg.innerHTML = rows.join('');
  }
  btn.disabled = BK.importing = false; btn.textContent = '＋ 匯入書籍';
});
// 自己上傳的書翻譯有進度：書單或書的頁面上就更新（讀章節時不重畫，免得跳掉）
let myTimer = 0;
const chZhTxt = (c) => (c.done >= 0.99 ? '中文翻好了' : c.done > 0 ? `中文翻好 ${Math.round(c.done * 100)}%` : '還沒翻');
window.addEventListener('ep-mybooks', (e) => {
  if (e.detail?.n && BK.ch?.n === e.detail.n && BK.book?.id === e.detail.id) bkLive(e.detail.id, e.detail.n);
  const had = BK.book?.titled;
  if (BK.book?.my) BK.book = myCached().find((b) => b.id === BK.book.id) || BK.book;
  if ($('#bk-prog') && BK.book?.my && (had || !BK.book.titled)) { // 章名剛翻好時才整頁重畫
    $('#bk-prog').innerHTML = bkProgHtml(BK.book);
    for (const c of BK.book.chapters) { const el = $(`#read-body [data-bkch="${c.n}"] [data-zhst]`); if (el) el.textContent = chZhTxt(c); }
    return;
  }
  if (myTimer) return;
  myTimer = setTimeout(() => {
    myTimer = 0;
    if (BK.book?.my) BK.book = myCached().find((b) => b.id === BK.book.id) || BK.book;
    if (R.feed === 'books' && !BK.ch && !$('#bk-names')?.childElementCount && !$('#view-read').classList.contains('hidden')) renderRead();
  }, 1500);
});
// 正在讀的這一章翻好了幾句：只換掉已經打開的中文，不重畫整頁（正在修改的那句不動）
async function bkLive(id, n) {
  const d = await getMyChapter(id, n).catch(() => null);
  if (!d || BK.ch?.n !== n || BK.book?.id !== id) return;
  BK.data = d;
  document.querySelectorAll('#read-body [data-bs]').forEach((s) => {
    const z = s.nextElementSibling, i = +s.dataset.bs;
    if (z?.classList.contains('rd-zh') && z.dataset.wait && d.lines[i]?.zh && !z.querySelector('textarea')) z.outerHTML = bkZhHtml(d.lines[i], i);
  });
}
// 人名對照表：找出書裡常出現的名字，填上要用的譯名，整本書一起換
function bkNamesHtml(list) {
  return `<div class="bk-names"><b>人名、專有名詞對照</b><p class="muted">在「統一用」填上你要的譯名，按儲存後，整本書（包括還沒翻的）都會用這個譯名。「要換掉的寫法」是翻譯裡會出現的其他寫法，可以自己加，用「、」分開。你自己校正過的句子不會動。</p>
    ${list.length ? list.map((x) => `<div class="bk-name" data-n="${x.n || 0}"><b lang="en">${esc(x.en)}</b><small>${x.n ? `約 ${x.n} 次` : ''}</small><label>統一用<input data-nzh value="${esc(x.zh || '')}" placeholder="${esc(x.alt?.[0] || '')}" autocomplete="off"></label><label>要換掉的寫法<input data-nalt value="${esc((x.alt || []).join('、'))}" autocomplete="off"></label></div>`).join('') : '<p class="muted">這本書沒有找到常出現的名字。</p>'}
    <div class="bk-edit-row">${list.length ? '<button class="btn accent sm" data-bknamesave>儲存並套用到整本書</button>' : ''}<button class="btn subtle sm" data-bknameclose>關閉</button></div></div>`;
}
// 今日名言「讀全文」：打開經典好書裡的那本書
window.addEventListener('ep-open-book', async (e) => {
  showTab('read');
  R.feed = 'books';
  BK.ch = null;
  if (!BK.idx) { try { BK.idx = await bookJSON('index.json'); } catch { BK.err = '讀不到書單，請確認有網路。'; } }
  BK.book = [...myCached(), ...(BK.idx?.books || [])].find((b) => b.id === e.detail) || null;
  renderRead();
  bkTop();
});
// 中文翻譯（可以自己改）：內建書的校正存在 kv bkfix，自己上傳的書直接改在書裡
function bkZhHtml(l, i) {
  const fx = fixOf(BK.book.id, BK.ch.n, i);
  const zh = fx || l.zh;
  return `<span class="rd-zh"${zh ? '' : ' data-wait="1"'}>${l.en ? sayBtn(l.en) + ' ' : ''}${esc(zh || '（這句還沒翻譯）')}${l.bh ? `<span class="rd-bh">白話：${esc(l.bh)}</span>` : ''}${fx || l.fixed ? '<small class="bk-fixed">（你校正過）</small>' : ''}<span class="bk-edit-row"><button class="btn subtle sm" data-bkedit="${i}">✏️ 修改翻譯</button></span></span>`;
}
function bookStop() {
  BK.reading = false;
  try { speechSynthesis.cancel(); } catch {}
  document.querySelectorAll('audio').forEach((a) => { if (!a.closest('#read-body') && a.dataset.bk) a.pause(); });
}
async function bookOpen(n) {
  bookStop();
  const b = BK.book;
  BK.ch = b.chapters.find((x) => x.n === n);
  BK.data = null; BK.open = {}; BK.allZh = false;
  if (isMy(b.id)) translateFirst(b.id, n);
  const prevAt = bookPos()[b.id];
  if (prevAt?.ch !== n) bookSave(b.id, { ch: n, line: 0, para: 0, pct: 0, text: '' });
  renderRead();
  bkTop();
  try { BK.data = isMy(b.id) ? await getMyChapter(b.id, n) : await bookJSON(`${b.id}/${n}.json`, b.chapters.find((c) => c.n === n)?.gz); } catch (e) { BK.data = { error: `讀不到這一章（${errMsg(e)}），請確認有網路，或先在「設定 → 離線使用」下載經典小說。` }; }
  if (BK.ch?.n === n) renderRead();
  const at = bookPos()[b.id];
  if (at?.ch === n && at.line > 0) {
    BK.restoring = true;
    const el = $(`#read-body [data-bs="${at.line}"]`);
    el?.classList.add('bk-mark');
    el?.scrollIntoView({ block: 'start' });
    $('#view-read').scrollTop -= 90;
    setTimeout(() => (BK.restoring = false), 1200);
  }
}
async function bookReadFrom(i) {
  const lines = BK.data?.lines || [];
  BK.reading = true;
  renderRead();
  const ch = BK.ch;
  for (let k = i; k < lines.length && BK.reading && BK.ch === ch; k++) {
    $$('#read-body .rd-s.on').forEach((x) => x.classList.remove('on'));
    const el = $(`#read-body [data-bs="${k}"]`);
    el?.classList.add('on');
    const r = el?.getBoundingClientRect();
    if (r && (r.top < 120 || r.bottom > innerHeight - 80)) el.scrollIntoView({ block: 'center', behavior: 'smooth' });
    bookSave(BK.book.id, { ch: ch.n, line: k });
    if (!lines[k].en) { BK.reading = false; return; }
    speak(lines[k].en);
    await new Promise((res) => setTimeout(res, 400));
    for (let w = 0; w < 600 && BK.reading && (speechSynthesis.speaking || document.querySelector('audio[data-ex-playing]')); w++) await new Promise((res) => setTimeout(res, 200));
  }
  if (BK.ch === ch) { BK.reading = false; const b = $('[data-bkread]'); if (b) b.innerHTML = rdSay(false); }
}
async function bookClick(e) {
  const card = e.target.closest('[data-bk]');
  if (card) { BK.book = [...myCached(), ...(BK.idx?.books || [])].find((b) => b.id === card.dataset.bk); BK.ch = null; renderRead(); return bkTop(); }
  if (e.target.closest('[data-rdfull]')) { try { localStorage.setItem('ep-rd-full', rdFullPref() ? '0' : '1'); } catch {} renderRead(); return; }
  if (e.target.closest('[data-bkagain]')) { await syncMy(); renderRead(); return; }
  if (e.target.closest('[data-bkfav]')) { bkFavToggle(BK.book.id); renderRead(); return; }
  const gb = e.target.closest('[data-bkgroup]');
  if (gb) { bkSetFilt({ group: gb.dataset.bkgroup, kind: '' }); renderRead(); return; }
  const kb = e.target.closest('[data-bkkind]');
  if (kb) { bkSetFilt({ kind: kb.dataset.bkkind }); renderRead(); return; }
  const ab = e.target.closest('[data-bkallkind]');
  if (ab) { bkSetFilt({ group: bkGroupOf(ab.dataset.bkallkind), kind: ab.dataset.bkallkind }); await renderRead(); $('.bk-search')?.scrollIntoView({ block: 'start' }); return; }
  if (e.target.closest('[data-bkqx]')) { BK.q = ''; BK.qOpen = false; renderRead(); return; }
  if (e.target.closest('[data-bkq]')) { BK.qOpen = true; await renderRead(); $('#bk-q')?.focus(); return; }
  if (e.target.closest('[data-bkfilt]')) { BK.filtOpen = !BK.filtOpen; renderRead(); return; }
  if (e.target.closest('.bk-mine > summary')) { BK.mineOpen = !BK.mineOpen; return; }
  if (e.target.closest('[data-bkclear]')) { BK.q = ''; bkSetFilt({ group: '', kind: '', region: '', level: '' }); renderRead(); return; }
  if (e.target.closest('[data-bksort]')) { try { localStorage.setItem('ep-bk-sort', bkSortZh() ? '' : 'zh'); } catch {} renderRead(); return; }
  if (e.target.closest('[data-bkhome]')) { bookStop(); BK.ch = null; BK.book = null; renderRead(); return bkTop(); }
  if (e.target.closest('[data-bkback]')) { bookStop(); if (BK.ch) BK.ch = null; else BK.book = null; renderRead(); return bkTop(); }
  const ed = e.target.closest('[data-bkedit]');
  if (ed) {
    const i = +ed.dataset.bkedit, l = BK.data.lines[i], box = ed.closest('.rd-zh');
    const cur = fixOf(BK.book.id, BK.ch.n, i) || l.zh || '';
    box.innerHTML = `<span class="bk-editor"><small class="muted">${esc(l.en)}</small><textarea rows="3" data-bkta="${i}" aria-label="修改中文翻譯">${esc(cur)}</textarea><span class="bk-edit-row"><button class="btn accent sm" data-bksave="${i}">儲存</button><button class="btn subtle sm" data-bkretr="${i}">重新自動翻譯</button><button class="btn subtle sm" data-bkcancel="${i}">取消</button></span></span>`;
    box.querySelector('textarea').focus();
    return;
  }
  const sv = e.target.closest('[data-bksave]');
  if (sv) {
    const i = +sv.dataset.bksave, ta = $(`[data-bkta="${i}"]`);
    const d = await saveLine(BK.book.id, BK.ch.n, i, ta.value);
    if (d) BK.data = d;
    else if (!ta.value.trim()) { /* 清空＝還原成原本的翻譯 */ }
    sv.closest('.rd-zh').outerHTML = bkZhHtml(BK.data.lines[i], i);
    return;
  }
  const rt = e.target.closest('[data-bkretr]');
  if (rt) {
    const i = +rt.dataset.bkretr, ta = $(`[data-bkta="${i}"]`);
    rt.disabled = true; rt.textContent = '翻譯中…';
    try { ta.value = (await retranslate(BK.data.lines[i].en, BK.book.id)) || ta.value; } catch { toastError('翻譯失敗，請確認有網路'); }
    rt.disabled = false; rt.textContent = '重新自動翻譯';
    return;
  }
  const cc = e.target.closest('[data-bkcancel]');
  if (cc) { const i = +cc.dataset.bkcancel; cc.closest('.rd-zh').outerHTML = bkZhHtml(BK.data.lines[i], i); return; }
  if (e.target.closest('[data-bkexport]')) {
    try { await window.EP_SAVE_FILE(await exportBook(BK.book.id)); } catch (err) { toastError('匯出失敗：' + errMsg(err)); }
    return;
  }
  const fo = e.target.closest('[data-bkfocus]');
  if (fo) return focusBook(fo.dataset.bkfocus === '1' ? BK.book.id : null);
  if (e.target.closest('[data-bkretry]')) return retryNow();
  const mg = e.target.closest('[data-bkmerge]');
  if (mg) {
    mg.disabled = true; mg.textContent = '合併中…';
    const twin = BK.book && dupeBooks().find((g) => g.some((b) => b.id === BK.book.id))?.[0].id;
    try { await mergeDupes(); } catch (err) { mg.disabled = false; mg.textContent = '合併，只留一本'; return toastError?.('合併失敗：' + errMsg(err)); }
    if (BK.book) BK.book = myCached().find((b) => b.id === (twin || BK.book.id)) || null;
    renderRead(); return bkTop();
  }
  if (e.target.closest('[data-bkrename]')) {
    const box = $('#bk-names'), b = BK.book;
    if ($('#bk-newname')) { box.innerHTML = ''; return; }
    box.innerHTML = `<form class="bk-rename"><label>書名<input id="bk-newname" maxlength="120" autocomplete="off" value="${esc(b.zh)}"></label><label>作者（可以不填）<input id="bk-newauthor" maxlength="80" autocomplete="off" value="${b.author === '自己上傳' ? '' : esc(b.author)}"></label><div class="bk-rename-act"><button class="btn primary">儲存</button><button class="btn subtle" type="button" data-bkrenamex>取消</button></div></form>`;
    box.firstChild.onsubmit = async (ev) => {
      ev.preventDefault();
      try { await renameMy(b.id, $('#bk-newname').value, $('#bk-newauthor').value); } catch (err) { toastError('改名失敗：' + errMsg(err)); return; }
      if (BK.book?.id === b.id) BK.book = myCached().find((x) => x.id === b.id) || BK.book;
      if (!$('#view-read').classList.contains('hidden')) renderRead();
      setStatus('書名改好了');
    };
    $('#bk-newname').focus();
    $('#bk-newname').select();
    return;
  }
  if (e.target.closest('[data-bkrenamex]')) { $('#bk-names').innerHTML = ''; return; }
  const nb = e.target.closest('[data-bknames]');
  if (nb) {
    const box = $('#bk-names'), id = BK.book.id;
    if (box.childElementCount && !$('#bk-newname')) { box.innerHTML = ''; return; }
    box.innerHTML = '<p class="muted">找書裡的人名中…</p>';
    const list = await bookNames(id).catch(() => []);
    if (BK.book?.id === id && $('#bk-names')) $('#bk-names').innerHTML = bkNamesHtml(list);
    return;
  }
  if (e.target.closest('[data-bknameclose]')) { $('#bk-names').innerHTML = ''; renderRead(); return; }
  const ns = e.target.closest('[data-bknamesave]');
  if (ns) {
    const list = [...document.querySelectorAll('#bk-names .bk-name')].map((r) => ({ en: r.querySelector('b').textContent, n: +r.dataset.n, zh: r.querySelector('[data-nzh]').value.trim(), alt: r.querySelector('[data-nalt]').value.split(/[、,，]/).map((x) => x.trim()).filter(Boolean) }));
    ns.disabled = true; ns.textContent = '套用中…';
    try {
      const k = await saveNames(BK.book.id, list);
      $('#bk-names').innerHTML = `<p class="muted">存好了，改了 ${k} 句。之後翻的句子也會用這些譯名。</p>`;
    } catch (err) { toastError('儲存失敗：' + errMsg(err)); ns.disabled = false; ns.textContent = '儲存並套用到整本書'; }
    return;
  }
  if (e.target.closest('[data-bkredo]')) {
    if (!navigator.onLine) { toastError('沒有網路，現在沒辦法重翻'); return; }
    if (!confirm('要把這一章的中文清掉、重新翻譯嗎？你自己校正過的句子會保留。')) return;
    const id = BK.book.id, n = BK.ch.n, d = await redoChapter(id, n);
    if (d && BK.ch?.n === n && BK.book?.id === id) { BK.data = d; const v = $('#view-read'), y = v.scrollTop; renderRead(); v.scrollTop = y; }
    return;
  }
  const del = e.target.closest('[data-bkdel]');
  if (del) {
    if (!confirm(`要刪掉「${BK.book.zh}」嗎？這台裝置裡的原文和翻譯都會刪除。`)) return;
    await deleteMy(BK.book.id); BK.book = null; renderRead(); return bkTop();
  }
  const jb = e.target.closest('[data-bkjump]');
  if (jb) return bookOpen(+jb.dataset.bkjump);
  const chb = e.target.closest('[data-bkch]');
  if (chb) return bookOpen(+chb.dataset.bkch);
  if (e.target.closest('[data-bkdone]')) {
    markSeen(`bk:${BK.book.id}:${BK.ch.n}`);
    const next = BK.book.chapters.find((x) => x.n === BK.ch.n + 1);
    if (next) return bookOpen(next.n);
    bookStop(); BK.ch = null; renderRead(); return bkTop();
  }
  if (e.target.closest('[data-bkzh]')) {
    BK.allZh = !BK.allZh;
    BK.open = {};
    if (BK.allZh) BK.data?.lines?.forEach((_, i) => (BK.open[i] = true));
    const v = $('#view-read'), y = v.scrollTop; renderRead(); v.scrollTop = y;
    return;
  }
  if (e.target.closest('[data-bkread]')) {
    if (BK.reading) { bookStop(); const b = $('[data-bkread]'); if (b) b.innerHTML = rdSay(false); return; }
    // 從畫面上看得到的第一句開始唸
    const first = [...$$('#read-body [data-bs]')].find((x) => x.getBoundingClientRect().bottom > 100);
    return bookReadFrom(first ? +first.dataset.bs : 0);
  }
  const s = e.target.closest('[data-bs]');
  if (s) {
    if (getSelection().toString().trim()) return;
    const i = +s.dataset.bs;
    bookSave(BK.book.id, { ch: BK.ch.n, line: i });
    BK.open[i] = !BK.open[i];
    const zh = s.nextElementSibling?.classList.contains('rd-zh') ? s.nextElementSibling : null;
    if (zh) zh.remove();
    else s.insertAdjacentHTML('afterend', bkZhHtml(BK.data.lines[i], i));
  }
}
// YouTube 官方頻道：用 YouTube 官方嵌入播放器在 App 裡播放（清單由自動更新從頻道的官方 RSS 抓）
let YT = null;
const YT_URL = window.EP_WEB ? 'data/videos-yt.json' : 'https://kent70188-oss.github.io/english-practice/data/videos-yt.json';
const TED_URL = YT_URL.replace('videos-yt', 'videos-ted'); // TED 雙字幕清單（tools/web_ted.py）
const ytOpen = {}; // 每個頻道顯示幾支
// YouTube 清單：先用上次存在手機的那份立刻顯示，再到網路上拿新的（有變才重畫）
function ytCached() {
  if (YT) return;
  try { const c = JSON.parse(localStorage.getItem('ep-ytcache') || 'null'); if (c?.channels) YT = c; } catch {}
}
let ytFetching = null;
function ytLoad() {
  if (ytFetching) return ytFetching;
  ytFetching = (async () => {
    const get = (u) => fetch(u, { cache: 'no-cache' }).then((r) => r.json()).catch(() => null);
    const [fresh, ted] = await Promise.all([get(YT_URL), get(TED_URL)]);
    if (fresh?.channels) {
      const ch = ted?.channel || YT?.channels?.find((c) => c.id === 'yt-ted2');
      if (ch) fresh.channels.unshift(ch), (fresh.updated += '｜' + (ted?.updated || YT.updated?.split('｜')[1] || ''));
    }
    let changed = false;
    if (fresh?.channels && (!YT?.channels?.length || !fresh.updated || fresh.updated !== YT.updated)) {
      const zh = YT?.zh;
      YT = fresh;
      YT.zh = zh;
      changed = true;
      try { localStorage.setItem('ep-ytcache', JSON.stringify({ updated: fresh.updated, channels: fresh.channels, zh: zh || {} })); } catch {}
    }
    YT ||= { channels: [] };
    return changed;
  })();
  return ytFetching;
}
const ytT = (v) => v.zh || YT.zh?.[v.title] || '';
// 標題中文：自動更新已經先翻好（v.zh）；少數還沒翻的，打開影片頁時才補翻
let ytZhAsked = false;
function ytZh() {
  if (ytZhAsked || !YT?.channels?.length || !api.translateMany) return;
  const titles = YT.channels.flatMap((c) => c.videos.filter((v) => !v.zh).map((v) => v.title)).filter((t) => !YT.zh?.[t]);
  if (!titles.length) return;
  ytZhAsked = true;
  api.translateMany(titles).then((z) => {
    YT.zh = { ...(YT.zh || {}), ...(z || {}) };
    try { localStorage.setItem('ep-ytcache', JSON.stringify({ updated: YT.updated, channels: YT.channels, zh: YT.zh })); } catch {}
    if (!$('#view-video').classList.contains('hidden') && V.src?.startsWith('yt:')) renderVideos();
  }).catch(() => {});
}
function ytClick(e) {
  const more = e.target.closest('[data-ytmore]');
  if (more) return (ytOpen[more.dataset.ytmore] = (ytOpen[more.dataset.ytmore] || 10) + 10), renderVideos();
  const it = e.target.closest('[data-yt]');
  if (!it) return;
  const ch = YT?.channels.find((c) => c.id === it.closest('.yt-card')?.dataset.ytc), v = ch?.videos.find((x) => x.id === it.dataset.yt);
  if (v) playYt(v, ch);
}
// ---------- 聽到哪裡：每一集、每份聽力考卷都記住，下次接著聽（存在 kv-listen，會一起備份） ----------
const LPOS = { d: null, t: 0, rec: 0 };
let lposWait = null; // 同時有好幾個地方要讀時只讀一次，免得後讀到的蓋掉剛記下的位置
function lposLoad() {
  return (lposWait ||= (async () => {
    let d = null;
    try { d = await api.kvGet?.('listen'); } catch {}
    d ||= {};
    d.eps ||= {};
    d.exams ||= {};
    return (LPOS.d = d);
  })());
}
function lposSave(now) {
  clearTimeout(LPOS.t);
  const go = () => api.kvSet?.('listen', LPOS.d).catch(() => {});
  if (now) go();
  else LPOS.t = setTimeout(go, 1500);
}
addEventListener('pagehide', () => LPOS.d && lposSave(true));
document.addEventListener('visibilitychange', () => document.hidden && LPOS.d && lposSave(true));
const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
// 每 5 秒、暫停、播完時記下來（Podcast、VOA 影片、YouTube 共用；kind：沒有＝Podcast、video、yt）
function posRec(p, t, dur, force) {
  if (!LPOS.d || !p || !isFinite(dur) || !dur) return;
  if (!force && Date.now() - LPOS.rec < 5000) return;
  LPOS.rec = Date.now();
  const done = dur - t < (p.kind ? 5 : 20);
  LPOS.d.eps[p.audio] = { t: done ? 0 : Math.round(t), dur: Math.round(dur), done, at: Date.now(), title: p.title, zh: p.zh || tZh(p.title), feed: p.feed, feedId: p.feedId, link: p.link, ...(p.kind ? { kind: p.kind } : {}) };
  if (!done && t > 5) LPOS.d.last = p.audio;
  else if (done && LPOS.d.last === p.audio) delete LPOS.d.last;
  const ks = Object.keys(LPOS.d.eps);
  if (ks.length > 300) ks.sort((x, y) => LPOS.d.eps[x].at - LPOS.d.eps[y].at).slice(0, ks.length - 300).forEach((k) => delete LPOS.d.eps[k]);
  lposSave(force);
}
function bindEpPos(au, getP = () => L.playing) {
  if (!au || au.dataset.pos) return;
  au.dataset.pos = '1';
  const rec = (force) => { const p = getP(); if (p && au.dataset.key === p.audio) posRec(p, au.currentTime, au.duration, force); };
  au.addEventListener('timeupdate', () => !au.paused && rec(false));
  au.addEventListener('pause', () => rec(true));
  au.addEventListener('ended', () => rec(true));
}
// 接著聽的位置：聽超過 9 成（或剩不到 1 分鐘）就當作聽完，從頭開始
function resumeAt(p) {
  if (!p || p.done || !(p.t > 10)) return 0;
  if (p.dur && (p.t >= p.dur * 0.9 || p.dur - p.t < 60)) return 0;
  return p.t;
}
// 跳到上次的位置；iPhone 有些長音檔跳到後段會卡住不播，按播放後 10 秒都沒前進就改從頭播
function resumeSeek(au, pos) {
  au.addEventListener('loadedmetadata', () => {
    if (isFinite(au.duration) && au.duration && pos >= au.duration - 5) return;
    au.currentTime = pos;
  }, { once: true });
  au.addEventListener('play', () => {
    let t1 = -1;
    setTimeout(() => (t1 = au.currentTime), 2000);
    setTimeout(() => {
      if (au.paused || !au.isConnected || t1 < 0 || au.currentTime > t1 + 0.5) return;
      au.currentTime = 0;
      au.play().catch(() => {});
      setStatus('從上次的位置接不上，改從頭播放');
    }, 12000);
  }, { once: true });
}
// 手機版：一集一集下載到手機（沒網路也能聽）
const offKey = (a) => (a || '').replace('/proto/http/', '/proto/https/').replace(/^http:\/\//, 'https://');
function offBtn(ep, i) {
  if (!window.EP_OFFLINE || !ep.audio) return '';
  const k = offKey(ep.audio);
  if (L.offDl?.audio === k) return `<span class="pod-off muted">下載中 ${Math.round((L.offDl.pct || 0) * 100)}%</span>`;
  return L.offSet?.has(k) ? `<button class="btn subtle sm pod-off" data-off-ep="${i}" data-off-act="del">✓ 已存手機（刪除）</button>` : `<button class="btn subtle sm pod-off" data-off-ep="${i}" data-off-act="get">下載離線聽</button>`;
}
async function offClick(btn) {
  const f = L.feeds.find((x) => x.id === L.feed) || L.feeds[0];
  const ep = L.data[f.id].episodes[+btn.dataset.offEp];
  const k = offKey(ep.audio);
  if (btn.dataset.offAct === 'del') {
    if (!confirm('要把這一集從手機刪掉嗎？')) return;
    await window.EP_OFFLINE.remove(k);
    L.offSet?.delete(k);
    return renderPodcasts();
  }
  if (L.offDl) return setStatus('一次下載一集，請等上一集下載完');
  L.offDl = { audio: k, pct: 0 };
  renderPodcasts();
  try {
    // 逐字稿和翻譯也先讀一次，會順便存進手機
    api.getTranscript(ep.link, false, { link: ep.link, audio: ep.audio, title: ep.title, date: ep.date, pages: ep.pages || [], feed: f.url }).catch(() => {});
    let last = 0;
    await window.EP_OFFLINE.save(k, (pct) => {
      L.offDl.pct = pct;
      if (pct - last > 0.05) (last = pct), ($$('.pod-off.muted')[0] || {}).textContent = `下載中 ${Math.round(pct * 100)}%`;
    });
    (L.offSet ||= new Set()).add(k);
    setStatus('已經存到手機，沒有網路也能聽');
  } catch (e) {
    toastError(e);
  }
  L.offDl = null;
  renderPodcasts();
}
// 集數清單上的進度
function epPosBadge(ep) {
  const p = LPOS.d?.eps?.[ep.audio];
  if (!p) return '';
  return p.done || !resumeAt(p) && p.t > 10 ? '<span class="done-pill">✓ 已聽完</span>' : p.t > 5 ? `<span class="pod-badge">聽到 ${mmss(p.t)}${p.dur ? '／' + mmss(p.dur) : ''}</span>` : '';
}
// 「上次聽到哪」卡片：先放這個節目最近沒聽完的那一集，沒有的話放整個 App 最近的那一個
const isVid = (p) => p.kind === 'video' || p.kind === 'yt';
const posLoaded = (k) => (L.playing?.audio === k && !!$('#pod-audio')) || V.playing?.audio === k; // 已經在播放列或播放器裡
function lresumeHtml(feedId, video) {
  const eps = LPOS.d?.eps || {};
  const best = Object.keys(eps).filter((k) => eps[k].feedId === feedId && resumeAt(eps[k])).sort((a, b) => eps[b].at - eps[a].at)[0];
  const k = best || LPOS.d?.last;
  const p = k && eps[k];
  if (!p || !resumeAt(p) || posLoaded(k) || (!best && video != null && isVid(p) !== video)) return '';
  return `<button class="lp-card lresume" data-lresume="${esc(k)}"><span class="ic">${icon(isVid(p) ? 'video' : 'headphones')}</span><span><small>${best ? '這個節目上次' : '上次'}${isVid(p) ? '看' : '聽'}到 ${mmss(p.t)}${p.dur ? '／' + mmss(p.dur) : ''}</small><b>${esc(p.zh || tMain(p.title))}</b>${best ? '' : `<small class="lp-f">${esc(p.feed || '')}</small>`}</span><i>${isVid(p) ? '繼續看' : '繼續聽'}</i></button>`;
}
async function resumeListening(key) {
  await lposLoad();
  const k = key || LPOS.d.last;
  const p = k && LPOS.d.eps[k];
  if (!p) return;
  if (!L.feeds) { try { L.feeds = await api.podcastFeeds(); } catch {} }
  if (p.kind === 'yt') {
    V.src = 'yt:' + p.feedId;
    const go = playYt({ id: k.slice(3), title: p.title, zh: p.zh }, { id: p.feedId, name: p.feed });
    return showTab('video'), go;
  }
  if (p.kind === 'video') {
    V.src = 'voa:' + p.feedId;
    const go = playVoa({ audio: k, title: p.title, zh: p.zh, link: p.link }, p.feedId);
    return showTab('video'), go;
  }
  L.playing = { audio: k, title: p.title, zh: p.zh, feed: p.feed, feedId: p.feedId, link: p.link };
  L.playPos = resumeAt(p);
  return openPlaying(true);
}
// 回到正在聽的那一集（節目、逐字稿都打開）
async function openPlaying(play) {
  const p = L.playing;
  if (!p) return;
  const f = (L.feeds || []).find((x) => x.id === p.feedId);
  L.tab = 'pod';
  if (f) (L.group = f.group || 'general'), (L.feed = f.id);
  if (L.tr?.audio !== p.audio) L.tr = null;
  showTab('listen');
  const go = () => { const au = $('#pod-audio'); if (play && au?.paused) au.play().catch(() => {}); };
  go();
  if (!f) return;
  if (!L.data[f.id]) { try { [L.data[f.id]] = await Promise.all([api.getPodcast(f.url), titlesLoad(f.id)]); } catch { return; } }
  const i = L.data[f.id].episodes?.findIndex((x) => x.audio === p.audio) ?? -1;
  if (i >= 0 && L.tr?.audio !== p.audio && L.feed === f.id) openTr(i);
  go();
}
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-lresume]');
  if (b) resumeListening(b.dataset.lresume);
  if (e.target.closest('[data-podnow]') && !$('#view-listen').classList.contains('ep-mode')) openPlaying();
});
// 正在播什麼：給最上面的播放列用
const NOW = { kind: null, closed: false };
document.addEventListener('play', (e) => {
  const id = e.target.id;
  if (V.yt && !V.yt.paused) ytCmd('pauseVideo');
  if (id === 'pod-audio' || id === 'vid-player') (NOW.kind = id === 'pod-audio' ? 'pod' : 'video'), (NOW.closed = false);
}, true);
initNowPlaying({
  name: (p) => p.zh || tMain(p.title),
  info() {
    const pod = NOW.kind === 'pod';
    const p = pod ? L.playing : V.playing;
    if (!NOW.kind || NOW.closed || !p) return null;
    if (NOW.kind === 'yt') return { p, video: true, t: V.yt.t, dur: V.yt.dur, paused: V.yt.paused, here: curTab === 'video' };
    const m = $(pod ? '#pod-audio' : '#vid-player');
    if (!m || m.ended || (m.paused && !m.currentTime)) return null;
    return { p, video: !pod, t: m.currentTime, dur: m.duration, paused: m.paused, here: pod ? curTab === 'listen' && L.tab === 'pod' : curTab === 'video' };
  },
  toggle() {
    if (NOW.kind === 'yt') return ytCmd(V.yt.paused ? 'playVideo' : 'pauseVideo');
    const m = $(NOW.kind === 'pod' ? '#pod-audio' : '#vid-player');
    if (m) m.paused ? m.play().catch(() => {}) : m.pause();
  },
  close() {
    if (NOW.kind === 'yt') posRec(V.playing, V.yt.t, V.yt.dur, true);
    if (NOW.kind === 'pod') $('#pod-audio')?.pause();
    else closeStage();
    NOW.closed = true;
  },
  back() { if (NOW.kind === 'pod') openPlaying(); else showTab('video'), ($('#view-video').scrollTop = 0); },
});

// 英語 Podcast：讀公開的 RSS，直接串流播放
// 節目封面小圖（自動更新縮好的 160 寬圖；沒有就顯示耳機圖示）
let PCOV = null;
function podCoversLoad() {
  if (PCOV) return;
  try { PCOV = JSON.parse(localStorage.getItem('ep-pcov') || 'null'); } catch {}
  PCOV ||= {};
  fetch(DATA_BASE + 'podcast/covers.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((d) => {
    if (!d || JSON.stringify(d) === JSON.stringify(PCOV)) return;
    PCOV = d;
    try { localStorage.setItem('ep-pcov', JSON.stringify(d)); } catch {}
    if (L.tab === 'pod' && !$('#view-listen').classList.contains('hidden') && !L.tr) renderPodcasts();
  }).catch(() => {});
}
const podCover = (id, cls) => (PCOV?.[id]?.f ? `<img class="${cls}" loading="lazy" alt="" src="${DATA_BASE}podcast/covers/${esc(PCOV[id].f)}">` : `<span class="${cls} pod-noimg" aria-hidden="true">🎧</span>`);
async function renderPodcasts() {
  const body = $('#listen-body');
  podCoversLoad();
  if (!L.feeds) {
    body.innerHTML = '<div class="vid-skel"><span></span><span></span><span></span></div>';
    try {
      L.feeds = await api.podcastFeeds();
    } catch (e) {
      body.innerHTML = `<p class="muted">${esc(errMsg(e))}</p>`;
      return;
    }
  }
  const feeds = L.feeds.filter((x) => (x.group || 'general') === (L.group || 'general') && !VIDEO_FEEDS.includes(x.id)); // 影片節目放在「影片」頁
  if (!feeds.find((x) => x.id === L.feed)) { let sv = null; try { sv = localStorage.getItem('ep-podf-' + (L.group || 'general')); } catch {} L.feed = feeds.find((x) => x.id === sv)?.id || feeds[0]?.id; }
  const f = feeds.find((x) => x.id === L.feed);
  if (!f) {
    body.innerHTML = '<p class="muted">這個分類還沒有節目，可以按「加入其他 Podcast」加入。</p><button class="btn subtle sm" data-pod="add">加入其他 Podcast（RSS 網址）</button>';
    return;
  }
  const d = L.data[f.id];
  offLoad(f.id, d?.episodes);
  const oldAu = $('#pod-audio');
  if (oldAu && oldAu.readyState > 0 && isFinite(oldAu.currentTime)) L.playPos = oldAu.currentTime; // 還沒載入的播放器時間是 0，不要蓋掉要接著聽的位置
  // 打開某一集：整頁顯示這一集（返回、標題、逐字稿、底下固定的播放器），跟日文練習一樣
  const epi = L.tr && d && !d.error ? d.episodes.findIndex((x) => x.audio === L.tr.audio) : -1;
  $('#view-listen').classList.toggle('ep-mode', epi >= 0);
  if (epi >= 0) {
    const ep = d.episodes[epi];
    const on = L.playing?.audio === ep.audio;
    body.innerHTML = `<button class="btn subtle ep-back" data-epback>← <span>${esc(f.name.replace(/（.*?）/g, ''))}</span></button>
      <h2 class="ep-title">${esc(tMain(ep.title))}</h2>${tZh(ep.title) ? `<p class="ep-title-en">${esc(ep.title)}</p>` : zhHtmlP(ep.title, 'pod-zh-t ep-title-zh')}
      <p class="muted ep-meta">${esc(fmtDate(ep.date))}${ep.duration ? '　' + esc(fmtDur(ep.duration)) : ''}${badges(ep)}${epPosBadge(ep)}</p>
      ${ep.desc ? `<details class="ep-desc"><summary>節目介紹</summary><p>${esc(ep.desc)}</p>${zhHtmlP(ep.desc)}</details>` : ''}
      <div class="ep-actions">${on ? '' : `<button class="btn accent ep-play" data-ep="${epi}"><span class="ic">${icon('speaker')}</span>播放這一集</button>`}${offBtn(ep, epi)}</div>
      ${transcriptHtml(L.tr)}
      <div class="pod-player ep-sticky ${L.playing ? '' : 'hidden'}" id="pod-player">${L.playing ? playerHtml() : ''}</div>`;
    trToolsKeep();
  } else body.innerHTML = `${lresumeHtml(f.id, false)}<div class="vid-strip pod-strip" role="tablist" aria-label="選擇節目（可以左右滑）">${feeds.map((x) => `<button class="vid-src pod-src" role="tab" data-podf="${esc(x.id)}" aria-selected="${x.id === f.id}">${podCover(x.id, 'pod-src-img')}<span><b>${esc(x.name.replace(/（.*?）/g, ''))}</b><small>${esc(x.level)}</small></span></button>`).join('')}</div>
    <section class="pod-head">${podCover(f.id, 'pod-head-img')}<div class="pod-head-txt"><h2>${esc(f.name)}</h2><p class="vid-meta"><span>${esc(f.level)}</span>${d && !d.error ? `<span>${d.episodes.length} 集</span>` : ''}</p></div>
      <div class="pod-head-act"><button class="btn subtle sm" data-pod="refresh">重新整理</button><button class="btn subtle sm" data-pod="add">加入其他 Podcast</button></div></section>
    <details class="pod-dlbox"><summary>下載整個節目、語音辨識對時</summary><div class="pod-dl">${L.dl ? `<span class="spin"></span><span id="pod-dl-msg">${L.dl.done}/${L.dl.total}　${esc(L.dl.msg)}</span><button class="btn subtle sm" data-pod="dlstop">停止</button>`
      : `<button class="btn sm" data-pod="dlall">全部下載這個節目</button><label class="muted"><input type="checkbox" id="pod-dl-asr" ${L.dlAsr === false ? '' : 'checked'}> 同時用語音辨識對時；沒有逐字稿的集數用語音辨識產生（每集要幾分鐘）</label>`}</div></details>
    <div class="pod-player ${L.playing ? '' : 'hidden'}" id="pod-player">${L.playing ? playerHtml() : ''}</div>
    ${d?.error ? `<div class="infobar warn"><span class="ic">${icon('info')}</span>${esc(d.error)}</div>` : ''}
    ${d && !d.error ? `${d.desc ? `<p class="muted" style="font-size:13px">${esc(d.desc)}</p>${zhHtmlP(d.desc)}` : ''}<div class="pod-list">${d.episodes
      .map((ep, i) => `<div class="pod-ep ${L.playing?.audio === ep.audio ? 'on' : ''}"><button class="pod-play" data-ep="${i}" aria-label="播放">${podCover(f.id, 'pod-ep-img')}<i aria-hidden="true">▶</i></button>
        <div class="pod-info" data-tr="${i}" role="button" title="點一下打開逐字稿和中文翻譯"><b>${esc(tMain(ep.title))}</b>${tZh(ep.title) ? `<span class="t-en">${esc(ep.title)}</span>` : zhHtmlP(ep.title, 'pod-zh-t')}<span class="muted">${esc(fmtDate(ep.date))}${ep.duration ? '　' + esc(fmtDur(ep.duration)) : ''}${badges(ep)}${epPosBadge(ep)}</span>${ep.desc ? `<p>${esc(ep.desc)}</p>${zhHtmlP(ep.desc)}` : ''}<span class="pod-open">${L.tr?.audio === ep.audio ? '▲ 收起逐字稿' : '▼ 點標題看逐字稿和中文'}</span>${offBtn(ep, i)}</div></div>
        ${L.tr?.audio === ep.audio ? transcriptHtml(L.tr) : ''}`)
      .join('')}</div>` : d ? '' : '<p class="muted">讀取節目中…</p>'}
    <p class="muted" style="font-size:12px;margin-top:14px">Podcast 由各節目官方的公開 RSS 提供，直接從節目網站串流播放，版權屬於原作者。播放時可以反白或按住英文字查意思。</p>`;
  // 重畫畫面時沿用同一個播放器，播放不會中斷、不會從頭開始
  const nu = $('#pod-audio');
  bindEpPos(nu);
  if (oldAu && nu && oldAu.dataset.key === nu.dataset.key) nu.replaceWith(oldAu);
  else if (oldAu && oldAu !== nu) oldAu.remove();
  else if (nu && L.playPos) resumeSeek(nu, L.playPos); // 回到上次聽到的地方，但不自動播放
  const pst = body.querySelector('.pod-strip');
  if (pst) {
    if (L.stripX != null) pst.scrollLeft = L.stripX;
    const on = pst.querySelector('[aria-selected="true"]');
    if (on && (on.offsetLeft < pst.scrollLeft || on.offsetLeft + on.offsetWidth > pst.scrollLeft + pst.clientWidth)) pst.scrollLeft = Math.max(0, on.offsetLeft - 12);
    pst.onscroll = () => (L.stripX = pst.scrollLeft);
    pst.onclick = (e) => { const b = e.target.closest('[data-podf]'); if (b && b.dataset.podf !== L.feed) { L.feed = b.dataset.podf; try { localStorage.setItem('ep-podf-' + (L.group || 'general'), L.feed); } catch {} renderPodcasts(); } };
  }
  if (d && !d.error) fillPodZh(d);
  bindPlayer();
  syncTranscript(true);
  if (!d) {
    try {
      [L.data[f.id]] = await Promise.all([api.getPodcast(f.url), titlesLoad(f.id)]);
    } catch (e) {
      L.data[f.id] = { error: `讀不到「${f.name}」：${errMsg(e)}`, episodes: [] };
    }
    await refreshCacheInfo(f);
    if (L.tab === 'pod' && !$('#view-listen').classList.contains('hidden')) renderPodcasts();
  } else if (!L.cacheLoaded?.[f.id]) {
    (L.cacheLoaded ||= {})[f.id] = true;
    await refreshCacheInfo(f);
    renderPodcasts();
  }
}
// 節目介紹、每一集的標題和說明的中文翻譯（一次整批翻、記住）
L.zh = new Map();
L.zhId = new Map();
function zhHtmlP(text, cls = 'pod-zh') {
  const t = (text || '').trim();
  if (!t) return '';
  if (!L.zhId.has(t)) L.zhId.set(t, L.zhId.size + 1);
  const z = L.zh.get(t);
  return `<p class="${cls}" data-zhid="${L.zhId.get(t)}">${z ? esc(z) : ''}</p>`;
}
async function fillPodZh(d) {
  const texts = [...d.episodes.filter((e) => !tZh(e.title)).map((e) => e.title), d.desc, ...d.episodes.map((e) => e.desc)].map((x) => (x || '').trim()).filter((x) => x && !L.zh.has(x));
  if (L.zhBusy) return void (L.zhNext = d); // 上一個節目還沒翻完：等一下接著翻這個
  if (!texts.length) return;
  L.zhBusy = true;
  try {
    for (let i = 0; i < texts.length; i += 40) {
      const res = await api.translateMany(texts.slice(i, i + 40));
      for (const t of texts.slice(i, i + 40)) {
        const z = res?.[t.replace(/\s+/g, ' ').slice(0, 600)] || res?.[t];
        if (z) L.zh.set(t, z);
      }
      for (const [t, id] of L.zhId) {
        const z = L.zh.get(t);
        if (z) $$(`[data-zhid="${id}"]`).forEach((el) => (el.textContent = z));
      }
    }
  } catch {}
  L.zhBusy = false;
  const next = L.zhNext;
  L.zhNext = null;
  if (next && next !== d) fillPodZh(next);
}
function badges(ep) {
  const c = L.cache?.[ep.audio];
  if (!c) return '';
  const b = [];
  if (c.local) b.push('<span class="pod-badge">已下載</span>');
  if (c.tr) b.push(`<span class="pod-badge${c.tr === 'ai' || c.tr === 'sync' ? ' ok' : ''}">${{ asr: '語音辨識逐字稿', ai: 'AI 逐字稿＋對時', sync: '逐字稿＋AI 對時' }[c.tr] || '逐字稿'}</span>`);
  if (localStorage.getItem('tr-timing:' + ep.audio)) b.push('<span class="pod-badge">已對時</span>');
  return b.length ? '　' + b.join('') : '';
}
const fmtDate = (s) => {
  const d = new Date(s);
  return isNaN(d) ? s : d.toLocaleDateString('zh-TW');
};
const fmtDur = (s) => (/^\d+$/.test(s) ? `${Math.floor(+s / 60)} 分鐘` : s);
// 逐字稿：英文一句、中文一句；可以只看英文或只看中文翻譯。播放時目前唸到的句子會反白並自動捲動
L.trSize = +localStorage.getItem('tr-size') || 16;
// 逐字稿的大按鈕：一排、可以左右滑；重畫時停在原來滑到的位置
const trTool = (attr, ic, text, cls = '') => `<button class="rd-tool ${cls}" ${attr}><span class="ic">${ic}</span><span>${text}</span></button>`;
document.addEventListener('scroll', (e) => { if (e.target.classList?.contains('tr-tools')) L.trToolX = e.target.scrollLeft; }, { passive: true, capture: true });
const trToolsKeep = () => { const el = $('.tr-tools'); if (el && L.trToolX) el.scrollLeft = L.trToolX; };
function transcriptHtml(t) {
  if (t.loading) return '<div class="tr-box" id="tr-box"><p class="muted">讀取逐字稿並翻譯成中文…（第一次要等一下）</p></div>';
  if (t._gen) return `<div class="tr-box" id="tr-box"><p class="muted">用語音辨識產生逐字稿中…</p><p class="muted" id="tr-status">${esc(t._asrMsg || '')}</p></div>`;
  if (t.error) {
    const none = /NO_TRANSCRIPT|沒有這一集公開的逐字稿|找不到/.test(t.error);
    return `<div class="tr-box" id="tr-box"><p class="muted">${esc(t.error.replace('NO_TRANSCRIPT:', ''))}</p>
      ${t.ep ? `<p><button class="btn sm accent" data-trgen>用語音辨識產生逐字稿＋中文翻譯</button></p><p class="muted" style="font-size:12px">${none ? '這個節目網路上沒有免費的逐字稿。' : ''}軟體會把這一集聽一遍，寫出聽到的英文（一般會有一些錯字，沒有標點），再翻成中文；每個字的時間也會一起對好。大約要等音檔長度的 1/5 時間。</p>` : ''}
      ${t.link ? `<a href="#" data-open="${esc(t.link)}">到節目網頁看</a>` : ''}</div>`;
  }
  const mode = L.trMode || 'both';
  const missing = t.lines.some((l) => l.en && !l.zh);
  const live = L.playing?.audio === t.audio;
  return `<div class="tr-box ${L.trBig ? 'big' : ''}" id="tr-box" style="--tr-size:${L.trSize}px">
    <div class="tr-tools"><b>${t.engine === 'whisper' ? 'AI 語音辨識逐字稿（可能有少數錯字）' : t.source === 'asr' ? '逐字稿（語音辨識產生，可能有錯字）' : '逐字稿'}</b>
      ${L.trBig && live ? trTool('data-trp="toggle"', icon('speaker'), '播放／暫停', 'play') + trTool('data-trp="back10"', icon('back'), '倒退 10 秒') : ''}
      <span class="spacer"></span>
      ${[['both', '中英對照', 'A中'], ['en', '只看英文', 'A'], ['zh', '中文翻譯', '中'], ['hide', '遮住英文', '•••']].map(([k, n, g]) => trTool(`data-trmode="${k}" aria-pressed="${mode === k}"`, `<i>${g}</i>`, n, mode === k ? 'on' : '')).join('')}
      ${trTool('data-trbig', icon(L.trBig ? 'shrink' : 'expand'), L.trBig ? '縮小' : '全螢幕')}
      ${trTool('data-trsize="1" aria-label="字變大"', '<i>A＋</i>', '字放大')}${trTool('data-trsize="-1" aria-label="字變小"', '<i>A−</i>', '字縮小')}
</div>
    ${live ? `<div class="tr-seek"><span id="trs-cur">0:00</span><input type="range" id="trs-range" min="0" max="1" step="0.1" value="0" aria-label="播放進度（可以拖動）"><span id="trs-dur">--:--</span></div>` : ''}
    ${live ? '<button class="tr-now-fab hidden" data-trnow title="回到正在唸的句子">回到正在唸的句子</button>' : ''}
    ${live && t.lines.some((l) => l.ad) ? '<button class="tr-skip-fab hidden" data-skipad="now">跳過廣告 ⏭</button>' : ''}
    ${missing ? `<div class="infobar"><span class="ic">${icon('info')}</span>有 ${t.lines.filter((l) => l.en && !l.zh).length} 句還沒翻成中文。<a href="#" data-trzh>重新翻譯</a></div>` : ''}
    <div class="tr-lines">${t.lines
      .map((l, i) => `<div class="tr-line${l.intro || l.outro ? ' tr-extra' : ''}${l.ad ? ' tr-ad' : ''}" data-tl="${i}">${l.ad ? (i && t.lines[i - 1].ad ? '' : `<span class="tr-tag ad">廣告</span>${live ? `<button class="btn subtle sm tr-skipad" data-skipad="${i}">跳過廣告</button>` : ''}`) : l.intro || l.outro ? `<span class="tr-tag">${l.intro ? '片頭' : '片尾'}（逐字稿沒寫，語音辨識聽寫）</span>` : ''}${live ? `<span class="tr-btns"><button class="tr-go" data-tlgo="${i}" title="從這一句開始聽" aria-label="從這一句開始聽">▶</button></span>` : ''}${mode !== 'zh' ? `<div class="tr-en${mode === 'hide' ? ' tr-hide' : ''}" ${mode === 'hide' ? 'data-reveal' : ''}>${wordsOf(l.en).map((w, k) => `<span class="tw${w.speak ? '' : ' spk'}" data-w="${k}">${esc(w.t)}</span>`).join(' ')}</div>` : ''}${mode !== 'en' && mode !== 'hide' ? (l.zh ? `<div class="tr-zh">${esc(l.zh)}</div>` : mode === 'zh' ? `<div class="tr-zh muted">（${esc(l.en.slice(0, 40))}… 還沒翻譯）</div>` : '') : ''}</div>`)
      .join('')}</div>
    <p class="muted" style="font-size:12px;margin:8px 0 0" id="tr-status">${live ? alignStatus(t) : '按左邊的喇叭播放這一集，逐字稿會一字一字跟著反白。'}${t.engine === 'whisper' ? '這一集沒有官方逐字稿，英文是 AI 聽音檔寫出來的' : '英文逐字稿來自節目網頁'}，中文是機器翻譯，僅供參考。${t.lines.some((l) => l.ad) ? '標「廣告」的段落是 AI 聽到的廣告（每個人聽到的廣告可能不同），可以按「跳過廣告」。' : ''}</p></div>`;
}
// 只重畫逐字稿那一塊（不動播放器）
function renderTranscript() {
  const box = $('#tr-box');
  if (!box || !L.tr) return renderPodcasts();
  const x = L.trToolX;
  box.outerHTML = transcriptHtml(L.tr);
  L.trToolX = x;
  trToolsKeep();
  syncTranscript(true);
}
function alignStatus(t) {
  if (t._asrMsg) return t._asrMsg + '　';
  const how = t.engine === 'whisper' && t._align === 'asr' ? 'AI 語音辨識時已經對好每個字的時間' : t._align === 'asr' ? `已用語音辨識自動校正（${t._asrRate || ''}的字直接對到聲音，其餘依前後推算）` : t._align === 'audio' ? '已依音檔裡的停頓對時（會略過片頭）' : t._align === 'busy' ? '正在分析音檔對時…（先用估算的）' : '依句子長短估算（可能差幾秒）';
  const n = Object.keys(anchorsOf(t)).length;
  return `播放時一字一字反白：${how}${n ? `，另有 ${n} 個手動對齊點 <a href="#" data-tralign-clear>清除</a>` : ''}。對不上時按「對齊」，再點正在唸的句子。按句子前面的 ▶ 可以從那一句開始聽。`;
}
const anchorKey = (t) => 'tr-anchor:' + t.audio;
function anchorsOf(t) {
  try {
    return JSON.parse(localStorage.getItem(anchorKey(t)) || '{}');
  } catch {
    return {};
  }
}
// 每一句的開始時間：音檔分析（或估算）＋手動對齊點
function timingOf(t) {
  if (t._timing === undefined) {
    try {
      t._timing = JSON.parse(localStorage.getItem('tr-timing:' + t.audio) || 'null') || t.timing || null; // 手機版：事先用語音辨識對好的時間
    } catch {
      t._timing = null;
    }
    if (t._timing && t._timing.lines?.length !== t.lines.length) t._timing = null;
    if (t._timing) (t._align = 'asr'), (t._asrRate = t._timing.rate);
  }
  return t._timing;
}
function timesOf(t, dur) {
  const tm = timingOf(t);
  if (tm) {
    // 音檔前面插的廣告長度每個人可能不一樣：跟 AI 聽的那份音檔比長度，差多少就整段一起移動
    t._off = tm.dur && isFinite(dur) && Math.abs(dur - tm.dur) > 1.5 && Math.abs(dur - tm.dur) < 240 ? dur - tm.dur : 0;
    t._auto = tm.lines.map((ws) => (ws[0] ?? 0) + t._off);
    t._end = (tm.end || dur) + t._off;
    t._t = applyAnchors(t._auto, t._end, anchorsOf(t));
    return t._t;
  }
  if (!t._auto || t._autoDur !== dur) {
    const cached = (() => {
      try {
        return JSON.parse(localStorage.getItem('tr-pauses:' + t.audio) || 'null');
      } catch {
        return null;
      }
    })();
    const w = t.lines.map((l) => lineWeight(l.en));
    if (cached?.p && Math.abs(cached.dur - dur) < 2) {
      const r = alignLines(w, cached.p.map(([s, e]) => ({ s, e, t: (s + e) / 2, d: e - s })), dur);
      Object.assign(t, { _auto: r.starts, _end: r.end, _align: 'audio' });
    } else {
      const r = alignLines(w, [], dur);
      Object.assign(t, { _auto: r.starts, _end: dur * 0.98, _align: t._align === 'busy' ? 'busy' : 'guess' });
      analyzeAudio(t);
    }
    t._autoDur = dur;
  }
  t._t = applyAnchors(t._auto, t._end, anchorsOf(t));
  return t._t;
}
// 下載音檔、找出停頓（結果記下來，下次不用再分析）
async function analyzeAudio(t) {
  if (t._align === 'busy' || t._analyzed) return;
  t._align = 'busy';
  t._analyzed = true;
  try {
    const url = await api.podcastAudio(t.audio);
    const buf = await (await fetch(url)).arrayBuffer();
    const ctxA = new OfflineAudioContext(1, 1, 8000);
    const audio = await ctxA.decodeAudioData(buf);
    const ch = audio.getChannelData(0);
    const pauses = findPauses(envelope(ch, audio.sampleRate));
    localStorage.setItem('tr-pauses:' + t.audio, JSON.stringify({ dur: audio.duration, p: pauses.map((p) => [+p.s.toFixed(2), +p.e.toFixed(2)]) }));
    t._autoDur = null;
    t._align = 'audio';
  } catch (e) {
    console.warn('analyze audio', e);
    t._align = 'guess';
  }
  if (L.tr === t) {
    const st = $('#tr-status');
    if (st) st.innerHTML = alignStatus(t) + '英文逐字稿來自節目網頁，中文是機器翻譯，僅供參考。';
    syncTranscript(true);
  }
}
// 跟讀：用裝置的語音辨識（iPhone 的 Safari、Chrome 有）聽你唸這一句，標出唸對、沒唸到的字
function shadowLine(i, btn) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const line = L.tr?.lines?.[i];
  if (!line) return;
  const box = btn.closest('.tr-line');
  let out = box.querySelector('.tr-shadow');
  if (!out) (out = document.createElement('div')), (out.className = 'tr-shadow'), box.append(out);
  if (!SR) return (out.textContent = '這個瀏覽器沒有語音辨識，沒辦法跟讀評分（iPhone 請用 Safari）。');
  const au = $('#pod-audio');
  au?.pause();
  const rec = new SR();
  rec.lang = 'en-US';
  rec.interimResults = false;
  rec.maxAlternatives = 1;
  out.innerHTML = '🎤 請唸這一句…（唸完停一下就會評分）';
  btn.classList.add('on');
  rec.onresult = (ev) => {
    const said = ev.results[0][0].transcript;
    const norm = (w) => w.toLowerCase().replace(/[^a-z0-9']/g, '');
    const heard = new Set(said.split(/\s+/).map(norm).filter(Boolean));
    const words = wordsOf(line.en).filter((w) => w.speak);
    const ok = words.filter((w) => heard.has(norm(w.t)));
    const pct = words.length ? Math.round((ok.length / words.length) * 100) : 0;
    out.innerHTML = `<b class="${pct >= 80 ? 'good' : pct >= 50 ? 'mid' : 'low'}">${pct} 分</b> ${pct >= 80 ? '唸得很好！' : pct >= 50 ? '還不錯，紅色的字再練練。' : '再聽一次原音，跟著唸看看。'}<div class="tr-sw">${words.map((w) => `<span class="${heard.has(norm(w.t)) ? 'ok' : 'miss'}">${esc(w.t)}</span>`).join(' ')}</div><small>聽到你唸：${esc(said)}</small>`;
  };
  rec.onerror = (ev) => (out.textContent = ev.error === 'not-allowed' ? '請允許使用麥克風（設定 → Safari → 麥克風）。' : '沒聽清楚，再按一次 🎤 試試看。');
  rec.onend = () => btn.classList.remove('on');
  try { rec.start(); } catch { out.textContent = '沒辦法開始錄音，請再試一次。'; }
}
// 逐字稿上方的進度條：顯示目前時間，可以拖動跳到任何地方
const fmtT = (x) => { x = Math.max(0, Math.floor(x || 0)); const h = Math.floor(x / 3600), m = Math.floor((x % 3600) / 60), ss = String(x % 60).padStart(2, '0'); return h ? `${h}:${String(m).padStart(2, '0')}:${ss}` : `${m}:${ss}`; };
function syncSeek() {
  const au = $('#pod-audio');
  const r = $('#trs-range');
  if (!au || !r || r._drag) return;
  const d = isFinite(au.duration) ? au.duration : 0;
  if (d && +r.max !== d) r.max = d;
  r.value = au.currentTime || 0;
  r.style.setProperty('--p', d ? `${(100 * au.currentTime) / d}%` : '0%');
  $('#trs-cur').textContent = fmtT(au.currentTime);
  $('#trs-dur').textContent = d ? fmtT(d) : '--:--';
}
document.addEventListener('input', (e) => {
  if (e.target.id !== 'trs-range') return;
  const r = e.target;
  r._drag = true;
  r.style.setProperty('--p', `${(100 * r.value) / (r.max || 1)}%`);
  $('#trs-cur').textContent = fmtT(+r.value);
});
document.addEventListener('change', (e) => {
  if (e.target.id !== 'trs-range') return;
  const au = $('#pod-audio');
  if (au) au.currentTime = +e.target.value;
  e.target._drag = false;
  syncTranscript(true);
});
function syncTranscript(force) {
  syncSeek();
  if (force) buildSubs();
  const au = $('#pod-audio');
  const box = $('#tr-box');
  const t = L.tr;
  if (!au || !box || !t?.lines || L.playing?.audio !== t.audio || !isFinite(au.duration) || !au.duration) return;
  const times = timesOf(t, au.duration);
  if (L.loop != null && times[L.loop] != null) { // 重複這一句：唸到下一句的開頭就跳回這一句
    const ls = times[L.loop], le = L.loop + 1 < times.length ? times[L.loop + 1] : t._end;
    if (au.currentTime >= le - 0.05 || au.currentTime < ls - 0.5) au.currentTime = ls;
  }
  const now = au.currentTime;
  let i = 0;
  while (i + 1 < times.length && times[i + 1] <= now) i++;
  const end = i + 1 < times.length ? times[i + 1] : t._end;
  const tm = timingOf(t);
  const shift = tm ? times[i] - t._auto[i] : 0; // 有手動對齊點時整句一起移動
  const wt = tm ? tm.lines[i].map((x) => x + shift + (t._off || 0)) : wordTimes(t.lines[i].en, times[i], Math.max(times[i] + 0.5, end - 0.25));
  let k = 0;
  while (k + 1 < wt.length && wt[k + 1] <= now) k++;
  if (now < times[0]) k = -1;
  const lineChanged = i !== t._cur;
  if (!force && !lineChanged && k === t._curW) return;
  t._cur = i;
  t._curW = k;
  const el = box.querySelector(`[data-tl="${i}"]`);
  if (lineChanged || force) {
    box.querySelectorAll('.tr-line.now').forEach((x) => x.classList.remove('now'));
    el?.classList.add('now');
  }
  box.querySelectorAll('.tw.on').forEach((x) => x.classList.remove('on'));
  if (k >= 0) el?.querySelector(`.tw[data-w="${k}"]`)?.classList.add('on');
  box.querySelector('.tr-skip-fab')?.classList.toggle('hidden', !(t.lines[i]?.ad && now >= times[i]));
  const list = box.querySelector('.tr-lines');
  if (el && list && (lineChanged || force) && !L.trHold) list.scrollTo({ top: el.offsetTop - list.offsetTop - list.clientHeight / 3, behavior: force ? 'auto' : 'smooth' });
  updateNowFab();
}
// 跳過廣告：跳到這段廣告之後第一句節目內容
function skipAd(i) {
  const t = L.tr;
  const au = $('#pod-audio');
  if (!t?.lines || i == null || !au) return;
  let j = i;
  while (j < t.lines.length && t.lines[j].ad) j++;
  const times = timesOf(t, au.duration);
  au.currentTime = j < t.lines.length ? Math.max(0, times[j] + 0.02) : t._end || au.duration;
  if (au.paused) au.play().catch(() => {});
  syncTranscript(true);
}
// 正在唸的句子不在畫面上時，逐字稿右下角出現「回到正在唸的句子」
function updateNowFab() {
  const box = $('#tr-box');
  const fab = box?.querySelector('.tr-now-fab');
  const list = box?.querySelector('.tr-lines');
  const el = box?.querySelector('.tr-line.now');
  if (!fab || !list) return;
  let away = false;
  if (el) {
    const a = el.getBoundingClientRect();
    const b = list.getBoundingClientRect();
    const v = { top: Math.max(b.top, 0), bottom: Math.min(b.bottom, innerHeight) };
    away = a.bottom < v.top || a.top > v.bottom;
  }
  fab.classList.toggle('hidden', !away);
}
function jumpToNow() {
  clearTimeout(L.trHoldT);
  L.trHold = false;
  const box = $('#tr-box');
  const el = box?.querySelector('.tr-line.now');
  if (!el) return syncTranscript(true);
  el.scrollIntoView({ block: 'center', behavior: 'smooth' });
  updateNowFab();
}
document.addEventListener('scroll', () => updateNowFab(), true);
// 自動校正：下載音檔 → 解碼成 16kHz → 分段送去離線語音辨識 → 把辨識出的字對到逐字稿
// ---------- 語音辨識（離線 Vosk） ----------
async function ensureAsr(say) {
  let stt = await api.asrStatus();
  if (!stt.pkg || !stt.model) {
    say('第一次使用：正在安裝語音辨識（套件約 7MB＋英文模型約 40MB，只要一次，請稍等 1～3 分鐘）…');
    stt = await api.asrPrepare();
  }
}
// 下載音檔 → 解碼成 16kHz → 分段送去辨識，回傳 {words: [{w,s,e}], duration}
async function asrWords(audio, say) {
  await ensureAsr(say);
  say('讀取音檔…');
  const url = await api.podcastAudio(audio);
  const buf = await (await fetch(url)).arrayBuffer();
  const dec = await new OfflineAudioContext(1, 1, 16000).decodeAudioData(buf);
  const f = dec.getChannelData(0);
  const sid = await api.asrBegin(dec.sampleRate);
  const step = dec.sampleRate * 15;
  for (let i = 0; i < f.length; i += step) {
    if (L.dl?.stop) throw new Error('已停止');
    say(`語音辨識中… ${Math.round((i / f.length) * 100)}%（約需音檔長度的 1/5 時間）`);
    const part = f.subarray(i, i + step);
    const pcm = new Int16Array(part.length);
    for (let k = 0; k < part.length; k++) pcm[k] = Math.max(-32768, Math.min(32767, part[k] * 32767));
    const bytes = new Uint8Array(pcm.buffer);
    let bin = '';
    for (let k = 0; k < bytes.length; k += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(k, k + 0x8000));
    await api.asrFeed(sid, btoa(bin));
  }
  return { words: await api.asrEnd(sid), duration: dec.duration };
}
// 辨識出來的字 → 一句一句（依停頓分句），同時得到每個字的時間
function wordsToLines(words) {
  const lines = [];
  const times = [];
  let cur = [];
  const flush = () => {
    if (!cur.length) return;
    let t = cur.map((w) => w.w).join(' ').replace(/\bi\b/g, 'I').replace(/\bi'(m|ll|ve|d)\b/g, "I'$1");
    t = t[0].toUpperCase() + t.slice(1) + '.';
    lines.push(t);
    times.push(cur.map((w) => +w.s.toFixed(2)));
    cur = [];
  };
  words.forEach((w, i) => {
    const gap = i ? w.s - words[i - 1].e : 0;
    if (cur.length && (gap > 0.7 || (cur.length >= 22 && gap > 0.25) || cur.length >= 36)) flush();
    cur.push(w);
  });
  flush();
  return { lines, times };
}
function saveTiming(audio, tm) {
  try {
    localStorage.setItem('tr-timing:' + audio, JSON.stringify(tm));
  } catch {}
}
// 沒有逐字稿的節目：用語音辨識產生逐字稿＋中文翻譯，時間也直接對好
async function generateTranscript(ep, say, got) {
  const { words, duration } = got || (await asrWords(ep.audio, say));
  if (words.length < 20) throw new Error('這一集辨識不出英文（可能是音樂或其他語言）');
  const { lines, times } = wordsToLines(words);
  say('翻譯逐字稿…');
  const res = await api.saveTranscript(ep.audio, lines, ep.link || '');
  const tm = { lines: times, end: words.at(-1).e || duration, rate: '100%' };
  saveTiming(ep.audio, tm);
  localStorage.removeItem('tr-anchor:' + ep.audio);
  return res;
}
// 有逐字稿：用語音辨識找出每個字的時間；對不起來時改用辨識結果當逐字稿
async function correctTiming(ep, lines, say, ask) {
  const got = await asrWords(ep.audio, say);
  const r = alignWords(lines.map((l) => l.en), got.words);
  if (!r.matched || r.matched < r.total * 0.3) {
    if (!ask || confirm(`網頁上的逐字稿和聲音只對到 ${r.matched}/${r.total} 個字，可能不是這一集的內容。\n要改用語音辨識產生的逐字稿嗎？（會有一些錯字）`)) return { replaced: await generateTranscript(ep, say, got) };
    throw new Error(`辨識出的字和逐字稿對不起來（只對到 ${r.matched}/${r.total} 個字）`);
  }
  const rate = `${Math.round((r.matched / r.total) * 100)}%`;
  // 逐字稿沒寫到的片頭、片尾：把聽到的話補進逐字稿（含中文翻譯），時間也一起對好
  const ex = extraLines(r);
  let extended = null;
  if (ex.pre.length || ex.post.length) {
    say('把逐字稿沒寫的片頭／片尾補進去…');
    try {
      extended = await api.extendTranscript(ep.audio, ex.pre.map((x) => x.en), ex.post.map((x) => x.en));
    } catch {}
  }
  const body = r.lines.map((ws) => ws.map((x) => +x.toFixed(2)));
  const tm = { lines: extended ? [...ex.pre.map((x) => x.times), ...body, ...ex.post.map((x) => x.times)] : body, end: r.end || got.duration, rate };
  saveTiming(ep.audio, tm);
  localStorage.removeItem('tr-anchor:' + ep.audio);
  return { tm, rate, extended };
}
function trSay(t) {
  return (msg) => {
    t._asrMsg = msg;
    const st = $('#tr-status');
    if (st && L.tr === t) st.innerHTML = esc(msg);
  };
}
async function autoCorrect(t) {
  try {
    const r = await correctTiming(t.ep || { audio: t.audio, link: t.link }, t.lines, trSay(t), true);
    if (r.replaced) Object.assign(t, { lines: r.replaced.lines, source: 'asr', _timing: undefined, _auto: null, _asrMsg: '' });
    else Object.assign(t, { _timing: r.tm, _align: 'asr', _asrRate: r.rate, _asrMsg: '' }, r.extended ? { lines: r.extended.lines } : {});
    markCached(t.audio, r.replaced ? 'asr' : null);
  } catch (e) {
    t._asrMsg = '';
    toastError(e);
  }
  t._asrBusy = false;
  if (L.tr === t) renderTranscript();
}
async function genForCurrent(t) {
  t._asrBusy = true;
  t.error = null;
  t.lines = null;
  t._gen = true;
  renderTranscript();
  try {
    const res = await generateTranscript(t.ep, trSay(t));
    Object.assign(t, { lines: res.lines, source: 'asr', link: t.ep.link, _timing: undefined, _auto: null, _asrMsg: '', _gen: false });
    markCached(t.audio, 'asr');
  } catch (e) {
    Object.assign(t, { error: `產生逐字稿失敗：${errMsg(e)}`, _asrMsg: '', _gen: false });
  }
  t._asrBusy = false;
  if (L.tr === t) renderTranscript();
}
function markCached(audio, tr) {
  L.cache ||= {};
  const c = (L.cache[audio] ||= { tr: '', local: '' });
  if (tr) c.tr = tr;
}

// ---------- 全部下載：音檔＋逐字稿＋中文翻譯（＋語音辨識對時），之後點開就能直接用 ----------
async function refreshCacheInfo(f) {
  const d = L.data[f.id];
  if (!d?.episodes?.length) return;
  try {
    L.cache = { ...(L.cache || {}), ...(await api.podcastCacheInfo(d.episodes.map((e) => e.audio))) };
  } catch {}
}
// 下載一個節目的每一集：音檔、逐字稿＋中文翻譯，勾選語音辨識時也對好時間（沒有逐字稿的用辨識產生）
async function downloadFeed(f, eps, useAsr, show, stopped) {
  const fails = [];
  L.cache ||= {};
  for (const ep of eps) {
    if (stopped()) break;
    const name = ep.title.slice(0, 40);
    const info = { link: ep.link || '', audio: ep.audio, title: ep.title, date: ep.date, pages: ep.pages || [], feed: f.url };
    try {
      show(`${name}：下載音檔…`);
      const local = await api.podcastAudio(ep.audio);
      (L.cache[ep.audio] ||= { tr: '', local: '' }).local = local;
      let tr = null;
      show(`${name}：找逐字稿並翻譯…`);
      try {
        tr = await api.getTranscript(info.link, false, info);
        markCached(ep.audio, tr.source || 'page');
      } catch (e) {
        if (!useAsr) throw e;
      }
      if (useAsr && !localStorage.getItem('tr-timing:' + ep.audio)) {
        const say = (m) => show(`${name}：${m}`);
        if (tr) {
          const r = await correctTiming(info, tr.lines, say, false);
          if (r.replaced) markCached(ep.audio, 'asr');
        } else {
          await generateTranscript(info, say);
          markCached(ep.audio, 'asr');
        }
      }
    } catch (e) {
      if (stopped()) break;
      fails.push(`${name}（${errMsg(e).replace(/^NO_TRANSCRIPT:/, '')}）`);
    }
    show.done?.();
  }
  return fails;
}
async function downloadAll() {
  const f = L.feeds.find((x) => x.id === L.feed) || L.feeds[0];
  const eps = L.data[f.id]?.episodes || [];
  const useAsr = $('#pod-dl-asr')?.checked ?? true;
  L.dl = { stop: false, done: 0, total: eps.length, msg: '', feed: f.id };
  const show = (msg) => {
    L.dl.msg = msg;
    const el = $('#pod-dl-msg');
    if (el) el.textContent = `${L.dl.done}/${L.dl.total}　${msg}`;
  };
  show.done = () => {
    L.dl.done++;
    if (L.tab === 'pod' && $('#listen-body .pod-list')) renderPodcasts();
  };
  renderPodcasts();
  const fails = await downloadFeed(f, eps, useAsr, show, () => L.dl?.stop);
  const stopped = L.dl.stop;
  L.dl = null;
  renderPodcasts();
  alert(`${stopped ? '已停止。' : '全部下載完成。'}${fails.length ? `\n\n這幾集沒有完成：\n${fails.slice(0, 8).join('\n')}${fails.length > 8 ? `\n…等 ${fails.length} 集` : ''}` : ''}`);
}

// ---------- 設定：全部資料下載（考卷、聽力語音檔、考卷翻譯、所有 Podcast） ----------
const BIG = { stop: false, running: false };
function bigSay(msg) {
  const el = $('#big-dl-msg');
  if (el) el.textContent = msg;
}
async function downloadEverything() {
  const want = Object.fromEntries($$('#big-dl [data-big]').map((c) => [c.dataset.big, c.checked]));
  Object.assign(BIG, { stop: false, running: true });
  const btn = $('#big-dl-go');
  btn.textContent = '停止';
  const fails = [];
  const stopped = () => BIG.stop;
  try {
    if (want.papers) {
      const papers = state.catalog.papers.filter((p) => p.exam !== 'cert');
      for (const [i, p] of papers.entries()) {
        if (stopped()) break;
        bigSay(`考卷和聽力語音檔 ${i + 1}/${papers.length}：${p.title || p.id}`);
        try {
          await api.loadPaper(p.id);
        } catch (e) {
          fails.push(`${p.title || p.id}（${errMsg(e)}）`);
        }
      }
      if (!stopped()) {
        bigSay('整理題庫文字（給單字索引和翻譯用）…');
        await loadCorpus().catch(() => {});
        await scanAll().catch(() => {});
      }
    }
    if (want.zh && !stopped()) {
      const ids = Object.keys(state.corpus || {}).filter((id) => Object.keys(state.corpus[id]?.questions || {}).length);
      for (const [i, id] of ids.entries()) {
        if (stopped()) break;
        bigSay(`考卷中文翻譯 ${i + 1}/${ids.length}`);
        try {
          await api.paperZh(id, zhUnits(state.corpus[id]));
        } catch (e) {
          fails.push(`翻譯 ${id}（${errMsg(e)}）`);
        }
      }
    }
    if (want.pod && !stopped()) {
      L.feeds ||= await api.podcastFeeds();
      for (const [fi, f] of L.feeds.entries()) {
        if (stopped()) break;
        bigSay(`Podcast ${fi + 1}/${L.feeds.length}：${f.name}（讀取節目清單）`);
        let d;
        try {
          d = L.data[f.id] = await api.getPodcast(f.url);
        } catch (e) {
          fails.push(`${f.name}（${errMsg(e)}）`);
          continue;
        }
        const eps = d.episodes || [];
        let k = 0;
        const show = (m) => bigSay(`Podcast ${fi + 1}/${L.feeds.length}：${f.name}　第 ${k + 1}/${eps.length} 集　${m}`);
        show.done = () => k++;
        fails.push(...(await downloadFeed(f, eps, want.asr, show, stopped)).map((x) => `${f.name}：${x}`));
      }
    }
  } finally {
    BIG.running = false;
    btn.textContent = '開始全部下載';
  }
  bigSay(`${stopped() ? '已停止' : '全部下載完成'}${fails.length ? `，有 ${fails.length} 項沒有完成` : ''}。`);
  if (fails.length) alert(`這些沒有完成（可以再按一次補下載，已經下載的會跳過）：\n${fails.slice(0, 12).join('\n')}${fails.length > 12 ? `\n…等 ${fails.length} 項` : ''}`);
}
$('#big-dl-go')?.addEventListener('click', () => {
  if (BIG.running) {
    BIG.stop = true;
    L.dl && (L.dl.stop = true);
    bigSay('停止中…（等目前這一步完成）');
    return;
  }
  if (!confirm('要開始全部下載嗎？\n會花比較久（有勾語音辨識的話可能要好幾個小時），下載中可以繼續使用軟體，也可以隨時停止。已經下載過的會跳過。')) return;
  downloadEverything();
});
function playerHtml() {
  const p = L.playing;
  return `<div class="pod-now" data-podnow><b>${esc(p.zh || tMain(p.title))}</b><span class="muted">${esc(p.feed)}</span></div>
    ${isVideo(p.audio)
      ? `<video id="pod-audio" class="pod-video" controls playsinline preload="metadata" data-key="${esc(p.audio)}" data-title="${esc(p.title)}" src="${esc(L.cache?.[p.audio]?.local || p.audio.replace('/proto/http/', '/proto/https/'))}"></video>`
      : `<audio id="pod-audio" controls preload="auto" data-key="${esc(p.audio)}" data-title="${esc(p.title)}" src="${esc(L.cache?.[p.audio]?.local || p.audio.replace('/proto/http/', '/proto/https/'))}"></audio>`}
    <button class="btn subtle sm" data-pod="back10">倒退 10 秒</button>
    <label class="au-rate">速度<select class="pick" id="pod-rate" style="min-width:80px">${[0.75, 0.9, 1, 1.1, 1.25].map((r) => `<option value="${r}" ${r === L.rate ? 'selected' : ''}>${r}×</option>`).join('')}</select></label>
    ${isVideo(p.audio) ? `<label class="au-rate">字幕<select class="pick" id="pod-submode" style="min-width:96px">${SUB_MODES.map(([k, n]) => `<option value="${k}" ${k === subMode() ? 'selected' : ''}>${n}</option>`).join('')}</select></label><p class="muted pod-subnote">字幕用 AI 語音辨識的時間軸和中文翻譯做成，全螢幕也看得到。還沒辨識好的集數會先沒有字幕。</p>` : ''}`;
}
// ---------- 影片字幕：用逐字稿的時間軸和中文翻譯做成字幕（雙語／英文／中文／關閉） ----------
const isVideo = (u) => /\.(mp4|m4v|mov|webm)(\?|$)/i.test(u || '');
const SUB_MODES = [['both', '雙語'], ['en', '英文'], ['zh', '中文'], ['off', '關閉']];
function subMode() {
  try { return localStorage.getItem('ep-submode') || 'both'; } catch { return 'both'; }
}
function buildSubs() {
  const v = $('#pod-audio');
  const t = L.tr;
  if (!v || v.tagName !== 'VIDEO' || !t?.lines || t.audio !== v.dataset.key) return;
  subsFor(v, t);
}
function subsFor(v, t) {
  if (!isFinite(v.duration) || !v.duration) return;
  const mode = subMode();
  const tr = (v._subTrack ||= v.addTextTrack('subtitles', '字幕', 'en'));
  for (const c of [...(tr.cues || [])]) tr.removeCue(c);
  tr.mode = mode === 'off' ? 'hidden' : 'showing';
  if (mode === 'off') return;
  let times;
  try { times = timesOf(t, v.duration); } catch { return; }
  t.lines.forEach((l, i) => {
    const st = times[i];
    const en = i + 1 < times.length ? times[i + 1] : t._end || v.duration;
    if (st == null || !(en > st)) return;
    const txt = mode === 'en' ? l.en : mode === 'zh' ? l.zh || l.en : [l.en, l.zh].filter(Boolean).join('\n');
    if (!txt) return;
    try { tr.addCue(new VTTCue(st, Math.min(en, st + 12), (l.ad ? '［廣告］' : '') + txt)); } catch {}
  });
}
function bindPlayer() {
  const au = $('#pod-audio');
  if (!au) return;
  au.playbackRate = L.rate;
  $('#pod-rate').onchange = (e) => ((L.rate = +e.target.value), (au.playbackRate = L.rate));
  const sm = $('#pod-submode');
  if (sm) sm.onchange = (e) => { try { localStorage.setItem('ep-submode', e.target.value); } catch {} buildSubs(); };
  if (!au._trBound) {
    au._trBound = true;
    au.addEventListener('timeupdate', () => syncTranscript(false));
    au.addEventListener('loadedmetadata', () => syncTranscript(true));
    au.addEventListener('seeked', () => syncTranscript(true));
  }
}
// 同一時間只播一個音檔：開始播考卷聽力就停掉 Podcast，反過來也一樣（不然會聽到兩個聲音、內容跟標題對不上）
document.addEventListener('play', (e) => {
  for (const m of document.querySelectorAll('audio, video')) if (m !== e.target && !m.paused) m.pause();
}, true);
// 使用者自己捲動逐字稿時，暫停自動捲動 6 秒
document.addEventListener('wheel', (e) => {
  if (!e.target.closest?.('.tr-lines')) return;
  clearTimeout(L.trHoldT);
  L.trHold = true;
  L.trHoldT = setTimeout(() => (L.trHold = false), 6000);
}, { passive: true });
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && L.trBig) (L.trBig = false), renderTranscript();
});

// 打開（或收起）這個節目第 i 集的逐字稿
async function openTr(i) {
  const f = L.feeds.find((x) => x.id === L.feed) || L.feeds[0];
  const it = L.data[f.id].episodes[i];
  if (L.tr?.audio === it.audio && !L.tr.loading) return (L.tr = null), renderPodcasts();
  const epInfo = { link: it.link, audio: it.audio, title: it.title, date: it.date, pages: it.pages || [], feed: f.url };
  L.tr = { audio: it.audio, link: it.link, loading: true };
  renderPodcasts();
  ($('.main') || document.scrollingElement)?.scrollTo?.({ top: 0 });
  window.scrollTo?.(0, 0);
  try {
    const res = await api.getTranscript(it.link, false, epInfo);
    if (L.tr?.audio === it.audio) L.tr = { audio: it.audio, link: res.url || it.link, lines: res.lines, ep: epInfo, source: res.source, engine: res.engine, timing: res.timing };
  } catch (err) {
    if (L.tr?.audio === it.audio) L.tr = { audio: it.audio, link: it.link, ep: epInfo, error: `讀不到逐字稿：${errMsg(err)}` };
  }
  return renderPodcasts();
}
$('#view-listen').addEventListener('change', (e) => {
  if (e.target.id === 'pod-dl-asr') L.dlAsr = e.target.checked;
});
$('#view-listen').addEventListener('click', async (e) => {
  const lt = e.target.closest('[data-ltab]');
  if (lt) return (L.tab = lt.dataset.ltab), renderListen();
  const ep = e.target.closest('[data-ep]');
  if (ep) {
    const f = L.feeds.find((x) => x.id === L.feed) || L.feeds[0];
    const it = L.data[f.id].episodes[+ep.dataset.ep];
    L.playing = { ...it, feed: f.name, feedId: f.id };
    const saved = LPOS.d?.eps?.[it.audio];
    L.playPos = resumeAt(saved); // 上次聽到一半：從那裡接著聽（快聽完的就從頭開始）
    renderPodcasts();
    $('#pod-audio')?.play().catch(() => {}); // 只有按播放鍵的時候才開始播
    // 按播放就自動打開這一集的逐字稿和中文
    if (L.tr?.audio !== it.audio) $(`.pod-info[data-tr="${ep.dataset.ep}"]`)?.click();
    return;
  }
  const trm = e.target.closest('[data-trmode]');
  if (trm) return (L.trMode = trm.dataset.trmode), renderTranscript();
  const tsz = e.target.closest('[data-trsize]');
  if (tsz) {
    L.trSize = Math.min(34, Math.max(13, L.trSize + 2 * +tsz.dataset.trsize));
    localStorage.setItem('tr-size', L.trSize);
    return renderTranscript();
  }
  if (e.target.closest('[data-trbig]')) return (L.trBig = !L.trBig, L.trToolX = 0), renderTranscript();
  if (e.target.closest('[data-trnow]')) return jumpToNow();
  const sk = e.target.closest('[data-skipad]');
  if (sk) return skipAd(sk.dataset.skipad === 'now' ? L.tr?._cur : +sk.dataset.skipad);
  if (e.target.closest('[data-trgen]')) {
    if (L.tr?.ep && !L.tr._asrBusy) genForCurrent(L.tr);
    return;
  }
  if (e.target.closest('[data-trauto]')) {
    if (!L.tr || L.tr._asrBusy) return;
    L.tr._asrBusy = true;
    return autoCorrect(L.tr);
  }
  if (e.target.closest('[data-tralign]')) return (L.trAlign = !L.trAlign), renderTranscript();
  if (e.target.closest('[data-tralign-clear]')) {
    e.preventDefault();
    localStorage.removeItem(anchorKey(L.tr));
    return renderTranscript();
  }
  const aln = L.trAlign && !e.target.closest('[data-tlgo]') && e.target.closest('.tr-line');
  if (aln && L.tr) {
    const au = $('#pod-audio');
    if (!au) return;
    const a = anchorsOf(L.tr);
    a[+aln.dataset.tl] = Math.max(0, au.currentTime - 0.4); // 聽到再點，大約慢 0.4 秒
    localStorage.setItem(anchorKey(L.tr), JSON.stringify(a));
    aln.classList.add('flash');
    setTimeout(() => aln.classList.remove('flash'), 400);
    const st = $('#tr-status');
    if (st) st.innerHTML = alignStatus(L.tr) + '英文逐字稿來自節目網頁，中文是機器翻譯，僅供參考。';
    return syncTranscript(true);
  }
  const rv = e.target.closest('[data-reveal]');
  if (rv && !e.target.closest('button')) return rv.classList.toggle('tr-hide');
  const rp = e.target.closest('[data-tlrep]');
  if (rp) {
    const i = +rp.dataset.tlrep;
    L.loop = L.loop === i ? null : i;
    const au = $('#pod-audio');
    if (L.loop != null && au && L.tr?.lines && isFinite(au.duration)) (au.currentTime = timesOf(L.tr, au.duration)[i] || 0), au.play();
    return renderTranscript();
  }
  const sh = e.target.closest('[data-tlsay]');
  if (sh) return shadowLine(+sh.dataset.tlsay, sh);
  const go = e.target.closest('[data-tlgo]');
  if (go) {
    const au = $('#pod-audio');
    if (au && L.tr?.lines && isFinite(au.duration)) (au.currentTime = timesOf(L.tr, au.duration)[+go.dataset.tlgo] || 0), au.play();
    return;
  }
  const trp = e.target.closest('[data-trp]')?.dataset.trp;
  if (trp) {
    const au = $('#pod-audio');
    if (!au) return;
    if (trp === 'toggle') au.paused ? au.play() : au.pause();
    else au.currentTime = Math.max(0, au.currentTime - 10);
    return;
  }
  if (e.target.closest('[data-trzh]')) {
    e.preventDefault();
    const t = L.tr;
    if (!t?.ep) return;
    const box = $('#tr-box .infobar');
    if (box) box.innerHTML = '翻譯中…';
    try {
      const res = await api.getTranscript(t.ep.link, false, t.ep);
      if (L.tr === t) Object.assign(L.tr, { lines: res.lines });
    } catch (err) {
      toastError(err);
    }
    return renderTranscript();
  }
  const ob = e.target.closest('[data-off-ep]');
  if (ob) return void offClick(ob);
  if (e.target.closest('[data-epback]')) {
    const a = L.tr?.audio;
    L.tr = null;
    await renderPodcasts();
    const i = L.data[L.feed]?.episodes.findIndex((x) => x.audio === a);
    $(`.pod-info[data-tr="${i}"]`)?.scrollIntoView({ block: 'center' });
    return;
  }
  const trb = e.target.closest('[data-tr]');
  if (trb && trb.classList.contains('pod-info') && getSelection().toString().trim()) return; // 正在反白查字，不要開關逐字稿
  if (trb) return openTr(+trb.dataset.tr);
  const pod = e.target.closest('[data-pod]')?.dataset.pod;
  if (pod === 'back10') {
    const au = $('#pod-audio');
    if (au) au.currentTime = Math.max(0, au.currentTime - 10);
    return;
  }
  if (pod === 'dlall') {
    if (!L.dl) downloadAll();
    return;
  }
  if (pod === 'dlstop') {
    if (L.dl) (L.dl.stop = true), (L.dl.msg = '停止中…（等目前這一步完成）');
    const el = $('#pod-dl-msg');
    if (el) el.textContent = '停止中…（等目前這一步完成）';
    return;
  }
  if (pod === 'refresh') {
    const f = L.feeds.find((x) => x.id === L.feed);
    delete L.data[f.id];
    try {
      L.data[f.id] = await api.getPodcast(f.url, true);
    } catch (err) {
      L.data[f.id] = { error: errMsg(err), episodes: [] };
    }
    return renderPodcasts();
  }
  if (pod === 'add') {
    const url = prompt('貼上 Podcast 的 RSS 網址（在 Apple Podcasts、Spotify 以外的節目網站通常找得到）：');
    if (!url || !/^https?:\/\//.test(url.trim())) return;
    try {
      const f = await api.addPodcastFeed(url.trim());
      L.feeds.push(f);
      L.feed = f.id;
    } catch (err) {
      toastError(err);
    }
    return renderPodcasts();
  }
  if (e.target.closest('[data-act="listen-refresh"]')) {
    setStatus('更新題庫中…');
    try {
      state.catalog = await api.refreshCatalog();
    } catch (err) {
      toastError(err);
    }
    return renderListen();
  }
  const card = e.target.closest('.paper');
  if (card) openPaper(card.dataset.id);
});

// 段落名稱：會考的語音檔名是「序號_序號_題號_」（例如 04_04_1_ 是第 1 題），沒有題號的是考試說明
function trackLabel(tracks, i) {
  if (tracks.length <= 1) return '完整語音';
  const name = decodeURIComponent(String(tracks[i]).split('/').pop());
  const q = name.match(/^\d+_\d+_(\d+)_?\.\w+$/) || name.match(/(?:^|[_\s-])(?:q|第)?(\d{1,2})(?:題)?\.\w+$/i);
  const anyQ = tracks.some((t) => /^\d+_\d+_\d+_?\.\w+$/.test(decodeURIComponent(String(t).split('/').pop())));
  if (anyQ) {
    const m = name.match(/^\d+_\d+_(\d+)_?\.\w+$/);
    if (m) return `第 ${+m[1]} 題`;
    const firstQ = tracks.findIndex((t) => /^\d+_\d+_\d+_?\.\w+$/.test(decodeURIComponent(String(t).split('/').pop())));
    if (i < firstQ) return `開場說明 ${i + 1}`;
    if (i === tracks.length - 1) return '結束';
    return '大題說明';
  }
  return q ? `第 ${i + 1} 段` : `第 ${i + 1} 段`;
}
// 聽力播放器：分段播放、調整速度
function renderAudio() {
  const c = state.cur;
  const bar = $('#audio-bar');
  const tracks = c?.exam?.meta?.audio || [];
  const meta = c?.exam?.meta || {};
  if (!tracks.length && (meta.audioError || meta.listen)) {
    bar.classList.remove('hidden');
    bar.innerHTML = `<span class="ic">${icon('headphones')}</span><span>聽力語音檔沒有載入：${esc(meta.audioError || '找不到語音檔')}</span>
      <button class="btn subtle sm" data-au="retry">重新下載語音檔</button>${meta.audioUrl ? `<a href="#" class="btn subtle sm" data-open="${esc(meta.audioUrl)}">用瀏覽器下載</a>` : ''}`;
    return;
  }
  if (!tracks.length) {
    bar.classList.add('hidden');
    bar.innerHTML = '';
    return;
  }
  // 上次聽到第幾段、幾秒（第一次打開這份考卷時接著聽）
  if (c.track == null) {
    const ex = LPOS.d?.exams?.[c.id];
    c.track = ex && ex.track < tracks.length ? ex.track : 0;
    c.auResume = ex?.t > 3 ? ex.t : 0;
  }
  bar.classList.remove('hidden');
  bar.innerHTML = `<span class="ic">${icon('headphones')}</span>
    <button class="btn subtle sm" data-au="prev" ${c.track ? '' : 'disabled'}>上一段</button>
    <select class="pick" id="au-track" aria-label="選擇段落" style="min-width:120px">${tracks.map((t, i) => `<option value="${i}" ${i === c.track ? 'selected' : ''}>${trackLabel(tracks, i)}</option>`).join('')}</select>
    <button class="btn subtle sm" data-au="next" ${c.track < tracks.length - 1 ? '' : 'disabled'}>下一段</button>
    <audio id="au" controls preload="auto" src="${esc(tracks[c.track])}"></audio>
    <label class="au-rate">速度<select class="pick" id="au-rate" style="min-width:80px">${[0.75, 0.9, 1, 1.1, 1.25].map((r) => `<option value="${r}" ${r === (c.rate || 1) ? 'selected' : ''}>${r}×</option>`).join('')}</select></label>
    <span class="muted au-tip">${tracks.length > 1 ? '播完會自動接下一段。' : '語音第 1 分鐘是安靜的（正式考試的檢查時間）。'}</span>
    ${scriptHtml(c, tracks)}`;
  const au = $('#au');
  au.playbackRate = c.rate || 1;
  bindScript(c, au);
  if (c.auResume) {
    const t = c.auResume;
    c.auResume = 0;
    au.addEventListener('loadedmetadata', () => (au.currentTime = Math.min(t, (au.duration || t) - 1)), { once: true });
  }
  let last = 0;
  const rec = (force) => {
    if (!LPOS.d || (!force && Date.now() - last < 4000)) return;
    last = Date.now();
    LPOS.d.exams[c.id] = { track: c.track, t: Math.round(au.currentTime), at: Date.now() };
    lposSave(force);
  };
  au.addEventListener('timeupdate', () => rec(false));
  au.addEventListener('pause', () => rec(true));
  au.onended = () => {
    if (c.track < tracks.length - 1) {
      c.track++;
      renderAudio();
      $('#au')?.play().catch(() => {});
    }
  };
  $('#au-track').onchange = (ev) => ((c.track = +ev.target.value), renderAudio(), $('#au')?.play().catch(() => {}));
  $('#au-rate').onchange = (ev) => ((c.rate = +ev.target.value), (au.playbackRate = c.rate));
}
// ---------- 聽力原文：AI 聽寫的英文＋中文，跟著播放反白，點句子跳到那裡 ----------
function scriptOf(c, tracks) {
  const name = decodeURIComponent(String(tracks[c.track] || '').split('/').pop());
  return c.script?.tracks?.[name] || null;
}
function scriptHtml(c, tracks) {
  if (c.script === undefined) {
    c.script = null;
    api.getListenScript?.(c.id).then((d) => {
      if (state.cur !== c || !d?.tracks || !Object.keys(d.tracks).length) return;
      c.script = d;
      renderAudio();
    }).catch(() => {});
    return '';
  }
  if (!c.script) return '';
  const t = scriptOf(c, tracks);
  const btn = `<button class="btn subtle sm" data-au="script" aria-pressed="${!!c.showScript}">${c.showScript ? '收起原文' : '原文'}</button>`;
  if (!c.showScript) return btn;
  const body = !t ? '<p class="muted">這一段還沒有原文（AI 每 2 小時自動聽寫一批）。</p>'
    : !t.lines.length ? '<p class="muted">這一段沒有人說話（音樂或安靜時間）。</p>'
    : t.lines.map((l, i) => `<div class="au-line" data-auline="${i}"><div class="en">${esc(l.en)}</div>${l.zh ? `<div class="zh">${esc(l.zh)}</div>` : ''}</div>`).join('');
  return `${btn}<div class="au-script" id="au-script"><p class="muted au-note">英文是 AI 聽寫的，可能有少數錯字；中文是機器翻譯。點句子可以從那裡播。</p>${body}</div>`;
}
function bindScript(c, au) {
  const box = $('#au-script');
  if (!box) return;
  const t = scriptOf(c, c.exam.meta.audio || []);
  const starts = t?.timing?.lines?.map((ws) => ws[0]) || [];
  let cur = -1;
  au.addEventListener('timeupdate', () => {
    if (!starts.length) return;
    let i = starts.findIndex((x, k) => au.currentTime >= x && (k === starts.length - 1 || au.currentTime < starts[k + 1]));
    if (i === cur) return;
    box.querySelector('.au-line.on')?.classList.remove('on');
    cur = i;
    const el = i >= 0 && box.querySelector(`[data-auline="${i}"]`);
    if (el) el.classList.add('on'), el.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  });
  box.addEventListener('click', (e) => {
    const l = e.target.closest('[data-auline]');
    if (!l || !starts.length) return;
    au.currentTime = Math.max(0, starts[+l.dataset.auline] - 0.2);
    au.play().catch(() => {});
  });
}

$('#audio-bar').addEventListener('click', (e) => {
  const b = e.target.closest('[data-au]');
  const c = state.cur;
  if (!b || !c) return;
  if (b.dataset.au === 'script') {
    if (!c.showScript && !c.submitted && !confirm('原文會直接看到這一段唸的內容，作答前看等於先看答案。\n確定要打開嗎？（交卷後再看就不會影響成績）')) return;
    c.showScript = !c.showScript;
    const t = $('#au')?.currentTime || 0;
    const playing = $('#au') && !$('#au').paused;
    renderAudio();
    const au2 = $('#au');
    if (au2) { au2.currentTime = t; if (playing) au2.play().catch(() => {}); }
    return;
  }
  if (b.dataset.au === 'retry') return openPaper(c.id);
  c.track += b.dataset.au === 'next' ? 1 : -1;
  renderAudio();
  $('#au')?.play().catch(() => {});
});

$('#view-library').addEventListener('keydown', (e) => {
  const card = e.target.closest('.paper');
  if (card && (e.key === 'Enter' || e.key === ' ')) {
    e.preventDefault();
    openPaper(card.dataset.id);
  }
});
// 全部考卷翻成中文：用背景掃描好的題庫文字，一份一份翻好存起來
$('#btn-zh-all').addEventListener('click', async () => {
  const b = $('#btn-zh-all');
  if (b.dataset.busy) return (b.dataset.stop = '1'), (b.textContent = '停止中…');
  const ids = Object.keys(state.corpus || {}).filter((id) => Object.keys(state.corpus[id]?.questions || {}).length);
  if (!ids.length) return alert('考卷還在背景掃描中，等一下再按。');
  if (!confirm(`要把 ${ids.length} 份考卷的文章和題目翻成中文嗎？\n大約要幾分鐘到十幾分鐘，翻過的會跳過。翻譯中可以繼續使用，再按一次按鈕可以停止。`)) return;
  b.dataset.busy = '1';
  let done = 0;
  let fail = 0;
  for (const id of ids) {
    if (b.dataset.stop) break;
    b.textContent = `翻譯中 ${done}/${ids.length}（按這裡停止）`;
    try {
      await api.paperZh(id, zhUnits(state.corpus[id]));
    } catch {
      fail++;
    }
    done++;
  }
  delete b.dataset.busy;
  delete b.dataset.stop;
  b.textContent = '全部考卷翻成中文';
  alert(`翻好了 ${done - fail} 份${fail ? `，${fail} 份沒有成功（可以再按一次補翻）` : ''}。交卷後按「全卷中文翻譯」就能看。`);
});

$('#btn-refresh').addEventListener('click', async () => {
  const b = $('#btn-refresh');
  b.disabled = true;
  try {
    state.catalog = await api.refreshCatalog();
    scanAll().catch(() => {});
    renderLibrary();
  } catch (e) {
    toastError(e);
  } finally {
    b.disabled = false;
  }
});
$('#btn-import').addEventListener('click', () => $('#dlg-import').showModal());
$('#dlg-import').addEventListener('close', async () => {
  if ($('#dlg-import').returnValue !== 'ok') return;
  try {
    const meta = await api.importPaper({ title: $('#imp-title').value.trim(), exam: $('#imp-exam').value, keyText: $('#imp-key').value.trim() });
    if (meta) {
      state.catalog = await api.getCatalog();
      renderLibrary();
    }
  } catch (e) {
    toastError(e);
  }
});

// ---------- 開啟試卷 ----------
async function loadPdf(bytes) {
  await needPdf();
  const task = pdfjsLib.getDocument({ data: bytes, ...PDF_OPTS });
  return { task, doc: await task.promise };
}

export async function openPaper(id, { jump, fromBack = false } = {}) {
  if (state.cur) leaveExam();
  try {
    setStatus('準備試題中');
    const data = await api.loadPaper(id);
    const { task: pdfTask, doc: pdfDoc } = await loadPdf(data.paper);
    setStatus('分析試題中');
    const pages = await extractPages(pdfDoc);
    const paperInfo = parsePaper(pages);
    const meta = data.meta;
    let key = {};
    let masks = {};
    const fixed = data.meta.custom ? null : keyOf(id);
    if (data.manualKey) key = parseManualKey(data.manualKey);
    if (fixed) key = { ...key, ...fixed };
    else if (meta.inlineKey) ({ key, masks } = parseInlineKey(pages));
    // 托福練習卷：錄音稿印在題目旁邊，作答時先遮住
    if (meta.exam === 'listen_toefl') masks = parseScriptMasks(pages);
    else if (data.answer && !fixed) {
      const a = await loadPdf(data.answer);
      const ansPages = await extractPages(a.doc);
      key = meta.exam === 'cap' ? parseCapAnswerKey(ansPages) : meta.exam === 'listen' ? parseCapAnswerKey(ansPages, '聽') : parseGenericAnswerKey(ansPages);
      a.task.destroy();
    }
    if (SECTIONS[id]) paperInfo.sections = SECTIONS[id].map(([title, from, to, pt, maxLetter]) => ({ title, points: pt * (to - from + 1), questions: Array.from({ length: to - from + 1 }, (_, i) => from + i), maxLetter, perQuestion: pt, multi: /多/.test(title) }));
    const exam = buildExam({ meta, paperInfo, key });
    if (!exam.questions.length) throw new Error('讀不出這份試題的選擇題答案。可以用「匯入 PDF」自己輸入答案。');
    const saved = await api.getProgress(id);
    // 卷子上每題的選項在哪裡；掃描圖的考卷用事先量好的位置
    const nums = exam.questions.map((q) => q.q);
    const optionPos = { ...parseOptionPositions(pages, nums), ...scanPos(id, pages) };
    const maxQ = Math.max(0, ...nums);
    const free = paperInfo.mixed ? Array.from({ length: maxQ + 12 }, (_, i) => i + 1).filter((n) => !nums.includes(n) && n > maxQ - 15) : [];
    const blankPos = parseBlankPositions(pages, nums.filter((n) => !optionPos[n]), free);
    for (const [q, p] of Object.entries(blankPos)) if (p.opts) (optionPos[q] = p.opts), delete blankPos[q];
    // 選項數以卷子上印的為準
    for (const q of exam.questions) {
      const L = Object.keys(optionPos[q.q] || {}).sort();
      if (L.length && [...q.answer].every((c) => !/[A-O]/.test(c) || L.includes(c))) q.options = L;
      if (optionPos[q.q]?.A && q.pos?.page !== optionPos[q.q].A.page) q.pos = { page: optionPos[q.q].A.page, top: 1 - optionPos[q.q].A.y / pages[optionPos[q.q].A.page].height - 0.09 };
    }
    const freeSections = freeSectionsOf(pages, meta);
    if (freeSections.some((x) => /作文/.test(x))) {
      const last = pages.findLastIndex((p) => p.items.some((it) => it.str.trim().length > 6));
      if (last >= 0) pages[last].pics = await pictureBottoms(await pdfDoc.getPage(last + 1));
    }
    const gaps = planAnswerRows(pages, exam, optionPos, blankPos, freeSections);
    state.cur = {
      id,
      exam,
      pdfDoc,
      pdfTask,
      masks,
      optionPos,
      gaps,
      inRows: new Set(gaps.flatMap((g) => g.rows.map((r) => r.q)).filter(Boolean)),
      crop: contentCrop(pages),
      corpus: (() => {
        try {
          return parseCorpus(pages);
        } catch {
          return null;
        }
      })(),
      freeSections,
      blankPos,
      texts: parseQuestionTexts(pages),
      answers: saved?.answers || {},
      remaining: saved?.remaining ?? meta.minutes * 60,
      elapsed: saved?.elapsed || 0,
      submitted: false,
      youtube: data.youtube || null,
      web: data.web || null,
      open: new Set(),
      zoom: 1,
      onlyWrong: false,
    };
    setStatus('');
    showTab('exam', { fromBack });
    $('#result-pane').classList.add('hidden');
    renderCmdbar();
    renderAudio();
    await renderPdf();
    if (jump) setTimeout(() => jumpTo(jump), 200);
    showCoach();
    startTimer();
  } catch (e) {
    toastError(e);
  }
}

export function leaveExam() {
  const c = state.cur;
  $('#coach')?.classList.add('hidden');
  try {
    $('#au')?.pause();
  } catch {}
  $('#audio-bar').classList.add('hidden');
  $('#audio-bar').innerHTML = '';
  if (!c) return;
  stopTimer();
  if (!c.submitted) saveProgress();
  c.observer?.disconnect();
  c.pdfTask?.destroy();
  state.cur = null;
  $('#pdf-pages').innerHTML = '';
  $('#flyout').classList.add('hidden');
}

const unplaced = () => state.cur.exam.questions.filter((q) => !state.cur.optionPos[q.q] && !state.cur.inRows.has(q.q));

function renderCmdbar() {
  const c = state.cur;
  const qs = c.exam.questions;
  const answered = qs.filter((q) => c.answers[q.q]).length;
  const meta = c.exam.meta;
  let sub = c.submitted ? `${EXAMS[meta.exam]?.name || '自行匯入'}　綠色是正確答案，紅色是選錯的` : c.exam.warnings[0] || (c.exam.questions.some((q) => q.multi) ? '直接點卷子上的選項作答，再點一次取消；多重選擇題可以選好幾個' : '直接點卷子上的 (A)(B)(C)(D) 作答，再點一次可以取消');
  const others = unplaced().length;
  if (!c.submitted && !c.exam.warnings[0]) {
    if (others) sub = `第 ${unplaced().slice(0, 6).map((q) => q.q).join('、')}${others > 6 ? '…' : ''} 題沒辦法直接點卷子，請按「其他 ${others} 題」作答`;
    else if (c.gaps.length) sub = '點卷子上的選項作答，沒印選項的在題目下面作答';
  }
  if (!c.submitted && keyNote(c.id)) sub = keyNote(c.id);
  let right;
  if (!c.submitted) {
    right = `<span class="pill ${c.remaining < 300 ? 'low' : ''}" id="timer-pill"><span class="ic">${icon('clock')}</span><span id="timer">${fmtTime(Math.max(0, c.remaining))}</span></span>
      <span class="pill">已作答 <b id="answered">${answered}</b>/${qs.length}</span>
      ${others ? `<button class="btn subtle" id="btn-others"><span class="ic">${icon('list')}</span>其他 ${others} 題</button>` : ''}
      ${freeLeft().length || hasEssay() ? `<button class="btn subtle" id="btn-free">${freeLeft().length ? '非選擇題作答' : '作文範文'}</button>` : ''}
      <span class="sep"></span>
      <span class="zoom"><button class="icon-btn" id="zoom-out" aria-label="縮小">${icon('minus')}</button><span id="zoom-label">${Math.round(c.zoom * 100)}%</span><button class="icon-btn" id="zoom-in" aria-label="放大">${icon('plus')}</button></span>
      ${c.crop ? `<button class="btn subtle" id="btn-crop" title="卷面左右空白很多時，裁掉白邊讓字變大">${c.noCrop ? '裁掉白邊' : '顯示整頁'}</button>` : ''}
      <span class="sep"></span>
      <button class="btn subtle" id="btn-full" title="全螢幕（F11）"><span class="ic">${icon(full ? 'shrink' : 'expand')}</span>${full ? '離開全螢幕' : '全螢幕'}</button>
      <button class="btn subtle" id="btn-clear">清除作答</button>
      <button class="btn accent" id="btn-submit">交卷</button>`;
  } else {
    const r = c.result;
    const high = isHigh(meta.exam);
    right = `<span class="pill score">${high ? `${r.score} / ${r.maxScore} 分` : `答對 ${r.correct} / ${r.total}`}</span>
      ${others ? `<button class="btn subtle" id="btn-others"><span class="ic">${icon('list')}</span>其他 ${others} 題</button>` : ''}
      ${freeLeft().length || hasEssay() ? `<button class="btn subtle" id="btn-free">${freeLeft().length ? '非選擇題作答' : '作文範文'}</button>` : ''}
      <button class="btn subtle" id="btn-zh">全卷中文翻譯</button>
      <span class="sep"></span>
      <span class="zoom"><button class="icon-btn" id="zoom-out" aria-label="縮小">${icon('minus')}</button><span id="zoom-label">${Math.round(c.zoom * 100)}%</span><button class="icon-btn" id="zoom-in" aria-label="放大">${icon('plus')}</button></span>
      <span class="sep"></span>
      <button class="btn subtle" id="btn-full" title="全螢幕（F11）"><span class="ic">${icon(full ? 'shrink' : 'expand')}</span>${full ? '離開全螢幕' : '全螢幕'}</button>
      <button class="btn" id="btn-toggle-res">${$('#result-pane').classList.contains('hidden') ? '顯示成績' : '隱藏成績'}</button>
      <button class="btn accent" id="btn-retry">重新作答</button>`;
  }
  $('#cmdbar').innerHTML = `<button class="btn subtle" id="btn-back"><span class="ic">${icon('back')}</span>回上一頁</button>
    <div class="title"><b>${esc(meta.title)}</b><span>${esc(sub)}</span></div><span class="spacer"></span>${right}`;
}

$('#cmdbar').addEventListener('click', async (e) => {
  const c = state.cur;
  if (!c) return;
  const id = e.target.closest('button')?.id;
  if (id === 'btn-back') {
    if (!confirmLeave()) return;
    if (nav.stack.length) return navBack();
    leaveExam();
    return showTab('library', { fromBack: true });
  }
  if (id === 'zoom-in' || id === 'zoom-out') return zoom(id === 'zoom-in' ? 0.15 : -0.15);
  if (id === 'btn-crop') return (state.cur.noCrop = !state.cur.noCrop), zoom(0);
  if (id === 'btn-others') return (state.cur.flyMode = 'others'), toggleFlyout(true);
  if (id === 'btn-zh') return (state.cur.flyMode = 'zh'), toggleFlyout(true);
  if (id === 'btn-free') return (state.cur.flyMode = 'free'), toggleFlyout(true);
  if (id === 'btn-full') return setFull(!full);
  if (id === 'btn-clear') {
    if (!confirm('確定清除這份試卷的所有作答？')) return;
    c.answers = {};
    saveProgress();
    refreshBubbles();
    renderFlyout();
    return renderCmdbar();
  }
  if (id === 'btn-submit') return submit();
  if (id === 'btn-toggle-res') {
    $('#result-pane').classList.toggle('hidden');
    return renderCmdbar();
  }
  if (id === 'btn-retry') {
    Object.assign(c, { answers: {}, submitted: false, remaining: c.exam.meta.minutes * 60, elapsed: 0, result: null, open: new Set() });
    $('#result-pane').classList.add('hidden');
    renderCmdbar();
    await renderPdf();
    renderFlyout();
    startTimer();
  }
});

// 第一次作答時的說明
function showCoach() {
  let seen = false;
  try {
    seen = localStorage.getItem('coach-exam') === '1';
  } catch {}
  if (seen) return;
  const box = $('#coach');
  box.innerHTML = `<h3>怎麼寫這份考卷？</h3><ol>
    <li>直接用滑鼠點卷子上的選項，例如 (B)，它會變成 <span class="demo">B</span>。</li>
    <li>點錯了？點別的選項就會換掉，再點一次同一個可以取消。</li>
    <li>寫完按右上角藍色的「交卷」。</li>
    <li>交卷後，<span class="demo ok">D</span> 綠色是正確答案，<span class="demo bad">A</span> 紅色是選錯的。</li>
    <li>寫考卷時不會有翻譯和查字提示，就跟真的考試一樣。交卷後，用滑鼠反白句子就能看翻譯、按住英文字可以查意思。</li></ol>
    <button class="btn accent big" id="coach-ok">我知道了，開始寫</button>`;
  box.classList.remove('hidden');
  $('#coach-ok').onclick = () => {
    box.classList.add('hidden');
    try {
      localStorage.setItem('coach-exam', '1');
    } catch {}
  };
}

// 非選擇題（中譯英、作文、句子重組…）的大題名稱：在「非選擇題」之後的「I. 填充」「二、英文作文」等標題
// 這一頁的圖片底部在哪個高度（PDF 座標）
async function pictureBottoms(page) {
  const { OPS, Util } = pdfjsLib;
  const out = [];
  try {
    const { fnArray, argsArray } = await page.getOperatorList();
    let m = [1, 0, 0, 1, 0, 0];
    const stack = [];
    fnArray.forEach((fn, i) => {
      const a = argsArray[i];
      if (fn === OPS.save) stack.push(m);
      else if (fn === OPS.restore || fn === OPS.paintFormXObjectEnd) m = stack.pop() || m;
      else if (fn === OPS.transform) m = Util.transform(m, a);
      else if (fn === OPS.paintFormXObjectBegin) stack.push(m), a[0] && (m = Util.transform(m, a[0]));
      else if ([OPS.paintImageXObject, OPS.paintInlineImageXObject, OPS.paintImageMaskXObject].includes(fn)) {
        const ys = [m[5], m[5] + m[1], m[5] + m[3], m[5] + m[1] + m[3]];
        if (Math.max(...ys) - Math.min(...ys) > 30) out.push(Math.min(...ys));
      }
    });
  } catch {}
  return out.filter((y) => y > 20);
}

function freeSectionsOf(pages, meta) {
  const lines = pages.flatMap((p) => buildLines(p.items).map((l) => l.text.trim()));
  const start = lines.findIndex((t) => /非選擇題/.test(t));
  const out = [];
  if (start >= 0) {
    for (const t of lines.slice(start)) {
      const m = t.match(/^(?:[IVX]{1,4}|[一二三四五])\s*[.、．]\s*([^（(，,]{2,12})/);
      if (m && /翻譯|中譯英|作文|重組|填充|寫作|簡答|問答|配合/.test(m[1]) && !out.includes(m[1].trim())) out.push(m[1].trim());
    }
  }
  if (!out.length && ['gsat', 'ast'].includes(meta.exam)) out.push('中譯英', '英文作文');
  return out;
}

// 卷面左右空白很多（例如托福練習卷文字只占中間一半）→ 裁掉白邊，讓文字放大到整個畫面寬度
function contentCrop(pages) {
  const L = [];
  const R = [];
  for (const p of pages) {
    if (!p.width) continue;
    for (const it of p.items) {
      if (!it.str?.trim()) continue;
      L.push(it.x / p.width);
      R.push((it.x + (it.w || 0)) / p.width);
    }
  }
  if (L.length < 30) return null;
  L.sort((a, b) => a - b);
  R.sort((a, b) => a - b);
  const x0 = Math.max(0, L[Math.floor(L.length * 0.01)] - 0.035);
  const x1 = Math.min(1, R[Math.floor(R.length * 0.99)] + 0.035);
  return x1 - x0 < 0.78 ? { x0, x1 } : null;
}

// ---------- 試卷 ----------
async function renderPdf() {
  const c = state.cur;
  const wrap = $('#pdf-pages');
  wrap.innerHTML = '';
  c.observer?.disconnect();
  const pane = $('#pdf-scroll');
  const avail = Math.min(pane.clientWidth - 48, 1200);
  c.pageEls = [];
  for (let i = 1; i <= c.pdfDoc.numPages; i++) {
    const page = await c.pdfDoc.getPage(i);
    const vp = page.getViewport({ scale: 1 });
    const crop = c.crop && !c.noCrop ? c.crop : { x0: 0, x1: 1 };
    const scale = (avail / (vp.width * (crop.x1 - crop.x0))) * c.zoom;
    const div = document.createElement('div');
    div.className = 'pdf-page';
    div.style.width = `${vp.width * scale}px`;
    const extra = c.gaps.reduce((a, g) => (g.page === i - 1 ? a + g.h : a), 0); // 作答列把下面的內容往下推了多少
    div.style.height = `${(vp.height + extra) * scale}px`;
    div.innerHTML = '<div class="overlay"></div>';
    Object.assign(div, { _page: page, _scale: scale, _index: i - 1, _h: vp.height, _w: vp.width });
    if (crop.x0 > 0 || crop.x1 < 1) {
      // 外面包一層只露出中間有文字的部分
      const clip = document.createElement('div');
      clip.className = 'pdf-clip';
      clip.style.width = `${vp.width * (crop.x1 - crop.x0) * scale}px`;
      div.style.marginLeft = `${-vp.width * crop.x0 * scale}px`;
      clip.appendChild(div);
      wrap.appendChild(clip);
    } else wrap.appendChild(div);
    c.pageEls.push(div);
    buildOverlay(div);
  }
  c.observer = new IntersectionObserver((entries) => entries.forEach((en) => en.isIntersecting && !en.target._rendered && drawPage(en.target)), { root: pane, rootMargin: '800px' });
  c.pageEls.forEach((el) => c.observer.observe(el));
}

function buildOverlay(div) {
  const c = state.cur;
  const s = div._scale;
  const html = [];
  for (const [q, slot] of Object.entries(c.optionPos)) {
    for (const [L, p] of Object.entries(slot)) {
      if (p.page !== div._index) continue;
      const d = p.h * 1.5 * s;
      const cx = (p.x + p.w / 2) * s;
      const cy = (div._h - p.y - p.h * 0.32 + shiftOf(c.gaps, p.page, p.y)) * s;
      html.push(`<button class="bub" data-q="${q}" data-l="${L}" aria-label="第 ${q} 題選 ${L}" style="left:${cx - d / 2}px;top:${cy - d / 2}px;width:${d}px;height:${d}px;font-size:${Math.max(9, d * 0.5)}px">${L}</button>`);
    }
  }
  // 文章裡的空格：不蓋任何東西，只在底線上寫出選好的字母；點一下也可以選
  for (const [q, p] of Object.entries(c.blankPos || {})) {
    if (p.page !== div._index || p.text) continue;
    const top = (div._h - p.y - p.h + shiftOf(c.gaps, p.page, p.y)) * s;
    html.push(`<button class="blank-bub" data-bq="${q}" ${p.tight ? 'data-tight' : ''} aria-label="第 ${q} 題作答" style="left:${(p.x - p.h * 0.4) * s}px;top:${top}px;width:${(p.nx - p.x + p.h * 1.3) * s}px;height:${p.h * 1.3 * s}px;font-size:${p.h * 0.85 * s}px"></button>`);
  }
  // 作答列：跟考卷同字體、同大小
  for (const g of c.gaps) {
    if (g.page !== div._index) continue;
    const before = c.gaps.reduce((a, x) => (x.page === g.page && x.y > g.y ? a + x.h : a), 0);
    html.push(`<div class="ans-gap" style="left:${g.x * s}px;top:${(div._h - g.y + before) * s}px;width:${g.w * s}px;height:${g.need * s}px;font-size:${g.fs * s}px">${g.rows
      .map((r) =>
        r.type === 'opt'
          ? `<div class="ans-row"><span class="ans-no">${esc(r.label)}.</span>${r.options.map((L) => `<button class="bub ro" data-q="${r.q}" data-l="${L}" aria-label="第 ${r.q} 題選 ${L}">(${L})</button>`).join('')}</div>`
          : `<div class="ans-row line" style="height:${r.lines * 1.75}em"><span class="ans-no">${esc(r.label)}${r.essay ? '<small></small>' : ''}</span><textarea class="ans-in" data-key="${esc(r.key)}" rows="${r.lines}" aria-label="第 ${esc(r.label)} 題作答" spellcheck="false" autocapitalize="off" autocomplete="off"></textarea></div>`
      )
      .join('')}</div>`);
  }
  div.querySelector('.overlay').innerHTML = html.join('');
  refreshBubbles(div);
}

// 多選題的作答是像 "ACD" 的字串
const picked = (q, L) => {
  const a = state.cur?.answers[q] || '';
  return a === L || (a.length > 1 && a.includes(L));
};
function refreshBubbles(root = $('#pdf-pages')) {
  const c = state.cur;
  for (const b of $$('.bub', root)) {
    const q = Number(b.dataset.q);
    const L = b.dataset.l;
    b.className = b.classList.contains('ro') ? 'bub ro' : 'bub';
    if (c.submitted) {
      b.classList.add('done');
      const ans = c.exam.questions.find((x) => x.q === q)?.answer || '';
      if (ans.includes(L) || (ans === '*' && picked(q, L))) b.classList.add('ok');
      else if (picked(q, L)) b.classList.add('bad');
    } else if (picked(q, L)) b.classList.add('sel');
  }
  for (const b of $$('.ans-in', root)) {
    if (document.activeElement !== b) b.value = c.answers[b.dataset.key] || '';
    essayCount(b);
    b.disabled = !!c.submitted;
    if (c.submitted) b.title = '沒有自動批改：參考答案請看大考中心公布的「非選擇題評分原則」或右邊的網路詳解';
  }
  for (const b of $$('.blank-bub', root)) {
    const q = Number(b.dataset.bq);
    const mine = c.answers[q] || '';
    const ans = c.exam.questions.find((x) => x.q === q)?.answer || '';
    const ok = accepts(ans, mine);
    b.className = 'blank-bub' + (c.submitted ? (ok ? ' ok' : ' bad') : mine ? ' sel' : '');
    b.textContent = 'tight' in b.dataset ? '' : c.submitted ? ans[0] : mine;
  }
}
$('#pdf-pages').addEventListener('input', (e) => {
  const i = e.target.closest('.ans-in');
  const c = state.cur;
  if (!i || !c || c.submitted) return;
  c.answers[i.dataset.key] = i.value;
  essayCount(i);
  saveProgress();
});
// 點文章裡的空格 → 跳出選項
function openBlankPop(btn) {
  const c = state.cur;
  const q = Number(btn.dataset.bq);
  const qq = c.exam.questions.find((x) => x.q === q);
  if (!qq || c.submitted) return;
  $('#blank-pop')?.remove();
  const pop = document.createElement('div');
  pop.id = 'blank-pop';
  pop.innerHTML = `<div class="bp-title">第 ${q} 題</div><div class="bp-opts">${qq.options.map((o) => `<button class="fopt ${picked(q, o) ? 'sel' : ''}" data-bpo="${o}">${o}</button>`).join('')}</div>`;
  btn.parentElement.appendChild(pop);
  pop.style.left = `${btn.offsetLeft}px`;
  pop.style.top = `${btn.offsetTop + btn.offsetHeight + 4}px`;
  pop.dataset.q = q;
}

$('#pdf-pages').addEventListener('click', (e) => {
  const bo = e.target.closest('[data-bpo]');
  if (bo) {
    const q = Number(bo.closest('#blank-pop').dataset.q);
    setAnswer(q, bo.dataset.bpo);
    $('#blank-pop')?.remove();
    refreshBubbles();
    return;
  }
  if (e.target.closest('.ans-in')) return;
  const bb = e.target.closest('.blank-bub');
  if (bb) return openBlankPop(bb);
  if (!e.target.closest('#blank-pop')) $('#blank-pop')?.remove();
  const b = e.target.closest('.bub');
  if (b && !state.cur?.submitted) setAnswer(Number(b.dataset.q), b.dataset.l);
});

async function drawPage(div) {
  div._rendered = true;
  const c = state.cur;
  div.querySelectorAll('canvas, .textLayer').forEach((n) => n.remove());
  const dpr = window.devicePixelRatio || 1;
  const vp = div._page.getViewport({ scale: div._scale * dpr });
  const canvas = document.createElement('canvas');
  canvas.width = vp.width;
  canvas.height = vp.height;
  const gaps = (c?.gaps || []).filter((g) => g.page === div._index && g.h);
  if (!gaps.length) div.prepend(canvas);
  await div._page.render({ canvasContext: canvas.getContext('2d'), viewport: vp, canvas }).promise.catch(() => {});
  await addTextLayer(div);
  const rects = c?.masks?.[div._index];
  if (rects && !c.submitted) {
    const g = canvas.getContext('2d');
    const [a, b, cc, d, e, f] = vp.transform;
    const pt = (x, y) => [a * x + cc * y + e, b * x + d * y + f];
    g.fillStyle = '#fff';
    for (const r of rects) {
      const [x1, y1] = pt(r[0], r[1]);
      const [x2, y2] = pt(r[2], r[3]);
      g.fillRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1));
    }
  }
  if (gaps.length) div.prepend(splitCanvas(canvas, gaps, div._h, div._scale * dpr));
}
// 在作答列的位置把卷面切開，下面的內容往下移，中間留白
function splitCanvas(src, gaps, pageH, k) {
  const out = document.createElement('canvas');
  out.width = src.width;
  out.height = src.height + Math.round(gaps.reduce((a, g) => a + g.h, 0) * k);
  const g2 = out.getContext('2d');
  g2.fillStyle = '#fff';
  g2.fillRect(0, 0, out.width, out.height);
  let from = 0;
  let add = 0;
  for (const g of [...gaps, null]) {
    const to = g ? Math.round((pageH - g.y) * k) : src.height;
    if (to > from) g2.drawImage(src, 0, from, src.width, to - from, 0, from + Math.round(add * k), src.width, to - from);
    from = to;
    add += g?.h || 0;
  }
  return out;
}

// 透明文字層：讓卷子上的字可以反白翻譯、按住查單字
async function addTextLayer(div) {
  const c = state.cur;
  try {
    const tl = document.createElement('div');
    tl.className = 'textLayer selectable';
    tl.style.setProperty('--total-scale-factor', div._scale);
    tl.style.setProperty('--scale-factor', div._scale);
    div.insertBefore(tl, div.querySelector('.overlay'));
    const layer = new pdfjsLib.TextLayer({ textContentSource: await div._page.getTextContent(), container: tl, viewport: div._page.getViewport({ scale: div._scale }) });
    await layer.render();
    if (c?.gaps?.some((g) => g.page === div._index && g.h)) {
      tl.style.height = `${div._h * div._scale}px`;
      for (const sp of tl.querySelectorAll('span')) {
        const top = parseFloat(sp.style.top);
        if (!sp.style.top.endsWith('%') || !top) continue;
        const d = shiftOf(c.gaps, div._index, div._h * (1 - top / 100) - (parseFloat(sp.style.getPropertyValue('--font-height')) || 10) * 0.9);
        if (d) sp.style.marginTop = `${d * div._scale}px`;
      }
    }
    // 基測解答卷：交卷前把印好的答案從文字層拿掉，避免反白時看到
    if (c?.masks?.[div._index] && !c.submitted) {
      for (const sp of tl.querySelectorAll('span')) {
        if (/^\s*[（(]\s*[A-DＡ-Ｄ]\s*[）)]/.test(sp.textContent)) sp.textContent = sp.textContent.replace(/^\s*[（(]\s*[A-DＡ-Ｄ]\s*[）)]/, '');
      }
    }
  } catch (e) {
    console.warn('text layer', e);
  }
}

function jumpTo(q) {
  const c = state.cur;
  const pos = c.exam.questions.find((x) => x.q === q)?.pos;
  const b = c.blankPos[q];
  const g = c.gaps.find((x) => x.rows.some((r) => r.q === q));
  const page = b?.page ?? pos?.page ?? g?.page;
  if (page === undefined) return;
  const el = c.pageEls[page];
  const y = b?.y ?? (pos ? el._h * (1 - pos.top) : g.y);
  $('#pdf-scroll').scrollTo({ top: el.offsetTop - 24 + (el._h - y + shiftOf(c.gaps, page, y)) * el._scale - (b ? 60 : 0), behavior: 'smooth' });
}

// 視窗大小改變（放大、全螢幕）時，考卷跟著重新排版填滿畫面
let resizeT, lastW = 0;
window.addEventListener('resize', () => {
  clearTimeout(resizeT);
  resizeT = setTimeout(() => {
    const w = $('#pdf-scroll')?.clientWidth || 0;
    if (state.cur?.pdfDoc && Math.abs(w - lastW) > 40) { lastW = w; zoom(0); }
  }, 250);
});
async function rerenderKeepScroll() {
  await new Promise((r) => setTimeout(r, 300)); // 等視窗大小改變完成
  if (state.cur) await zoom(0);
}
async function zoom(d) {
  const c = state.cur;
  const sc = $('#pdf-scroll');
  const ratio = sc.scrollTop / (sc.scrollHeight || 1);
  c.zoom = Math.min(2.5, Math.max(0.5, c.zoom + d));
  renderCmdbar();
  await renderPdf();
  sc.scrollTop = ratio * sc.scrollHeight;
}

// 卷面上找不到選項位置的題目（例如文意選填），用小面板作答
function toggleFlyout(keepOpenIfModeChanged) {
  const f = $('#flyout');
  if (keepOpenIfModeChanged && !f.classList.contains('hidden') && f.dataset.mode !== state.cur.flyMode) f.classList.add('hidden');
  f.classList.toggle('hidden');
  if (!f.classList.contains('hidden')) renderFlyout();
}
function renderFlyout() {
  const c = state.cur;
  const f = $('#flyout');
  if (!c || f.classList.contains('hidden')) return;
  f.dataset.mode = c.flyMode || 'others';
  f.classList.toggle('wide', c.flyMode === 'zh');
  if (c.flyMode === 'zh') return renderZhPanel(f);
  if (c.flyMode === 'free') return renderFreePanel(f);
  f.innerHTML = `<h3>其他題目</h3><p>這些題目在卷子上沒有獨立的選項（例如文意選填），請在這裡作答。點題號可以跳到卷子上的位置。</p>
    ${unplaced()
      .map(
        (q) => `<div class="frow"><button class="btn subtle sm n" data-jump="${q.q}">${q.q}</button><div class="fopts">${q.options
          .map((o) => {
            let cls = '';
            if (c.submitted) cls = q.answer.includes(o) ? 'ok' : picked(q.q, o) ? 'bad' : '';
            else if (picked(q.q, o)) cls = 'sel';
            return `<button class="fopt ${cls}" data-fq="${q.q}" data-fo="${o}" ${c.submitted ? 'disabled' : ''}>${o}</button>`;
          })
          .join('')}</div></div>`
      )
      .join('')}`;
}
// ---------- 全卷中文翻譯（交卷後）：文章和每一題的中文 ----------
function zhUnits(corpus) {
  if (!corpus) return [];
  const u = (corpus.passages || []).map((p, i) => [`p${i}`, p.text]);
  for (const [n, t] of Object.entries(corpus.questions || {})) u.push([`q${n}`, t]);
  return u;
}
async function renderZhPanel(f) {
  const c = state.cur;
  const corpus = c.corpus || state.corpus?.[c.id];
  if (!corpus || !Object.keys(corpus.questions || {}).length) {
    f.innerHTML = '<h3>全卷中文翻譯</h3><p>這份考卷讀不出文字（可能是掃描的圖片），沒辦法翻譯。</p>';
    return;
  }
  if (!c.zh) {
    f.innerHTML = '<h3>全卷中文翻譯</h3><p>翻譯中…（第一次要等一下，翻好會存起來）</p>';
    try {
      c.zh = await api.paperZh(c.id, zhUnits(corpus));
    } catch (e) {
      f.innerHTML = `<h3>全卷中文翻譯</h3><p>${esc(errMsg(e))}</p>`;
      return;
    }
    if (f.dataset.mode !== 'zh' || f.classList.contains('hidden')) return;
  }
  const shown = new Set();
  const rows = [];
  const qs = Object.keys(corpus.questions).map(Number).sort((a, b) => a - b);
  for (const n of qs) {
    (corpus.passages || []).forEach((p, i) => {
      if (shown.has(i) || !p.qs?.includes(n)) return;
      shown.add(i);
      rows.push(`<div class="zh-pass"><div class="zh-h">文章（第 ${p.qs[0]}～${p.qs.at(-1)} 題）<button class="btn subtle sm" data-zh-en="p${i}">看英文</button></div>
        <div class="zh-zh">${esc(c.zh[`p${i}`] || '（沒有翻譯）')}</div><div class="zh-en hidden" id="zh-en-p${i}">${esc(p.text)}</div></div>`);
    });
    rows.push(`<div class="zh-q"><button class="btn subtle sm n" data-jump="${n}">${n}</button><div><div class="zh-zh">${esc(c.zh[`q${n}`] || '（沒有翻譯）')}</div>
      <div class="zh-en muted">${esc(corpus.questions[n])}</div></div></div>`);
  }
  f.innerHTML = `<h3>全卷中文翻譯</h3><p>機器翻譯，僅供參考。點題號可以跳到卷子上的位置。</p>${rows.join('')}`;
}

// 非選擇題（填充、句子重組、中譯英、作文）：寫在這裡，交卷後看參考範文
// 卷子上已經有作答列的就不重複放；只留卷子上放不下的，和以前寫在這裡的內容
const freeLeft = () => (state.cur.freeSections || []).filter((sec) => {
  const rows = state.cur.gaps.flatMap((g) => g.rows).filter((r) => r.key);
  return !rows.some((r) => r.key === `n:${sec}`) && (!rows.some((r) => !r.essay) || state.cur.answers['n:' + sec]);
});
const hasEssay = () => (state.cur.freeSections || []).some((x) => /作文|寫作/.test(x));
function renderFreePanel(f) {
  const c = state.cur;
  const left = freeLeft();
  f.innerHTML = `<h3>${left.length ? '非選擇題作答' : '作文範文'}</h3><p>非選擇題沒有自動批改，寫的內容會自動保存。</p>
    ${left.map((sec) => `<label class="free-sec"><b>${esc(sec)}</b><textarea data-free="${esc(sec)}" rows="${/作文|寫作/.test(sec) ? 10 : 3}" ${c.submitted ? 'disabled' : ''} placeholder="${/作文/.test(sec) ? '英文作文（約 120 字以上）' : '在這裡作答'}">${esc(c.answers['n:' + sec] || '')}</textarea>
      ${/作文|寫作/.test(sec) ? `<span class="muted wc" data-wc="${esc(sec)}">${essayWords(c.answers['n:' + sec])} 字</span>` : ''}</label>`).join('')}
    ${hasEssay() ? `<div class="essay-ref"><button class="btn sm" data-essays>看網路上的高分範文</button>
      <span class="muted">${c.submitted ? '' : '建議先自己寫完再看'}</span><div id="essay-list">${c.essays ? essayListHtml(c.essays) : ''}</div></div>` : ''}`;
}
const essayCount = (b) => {
  const s = b.previousElementSibling?.querySelector('small');
  if (s) s.textContent = `${essayWords(b.value)} 字`;
};
const essayWords = (t) => ((t || '').match(/[A-Za-z]+(?:'[A-Za-z]+)?/g) || []).length;
function essayListHtml(list) {
  if (!list.length) return '<p class="muted">網路上找不到這一年的作文範文。</p>';
  return list
    .map((e, i) => `<div class="essay-card"><div class="essay-src">${e.official ? '<span class="pod-badge">大考中心官方</span>' : ''}${e.score >= 2 && !e.official ? '<span class="pod-badge">標示為範文／高分</span>' : ''}
      <a href="#" data-open="${esc(e.url)}">${esc(e.domain)}</a>　${e.words} 字</div>
      <div class="essay-text">${esc(e.text)}</div>
      <button class="btn subtle sm" data-essay-zh="${i}">中文翻譯</button><div class="essay-zh" id="essay-zh-${i}"></div></div>`)
    .join('');
}
$('#flyout').addEventListener('input', (e) => {
  const t = e.target.closest('[data-free]');
  const c = state.cur;
  if (!t || !c || c.submitted) return;
  c.answers['n:' + t.dataset.free] = t.value;
  const wc = $(`[data-wc="${CSS.escape(t.dataset.free)}"]`);
  if (wc) wc.textContent = `${essayWords(t.value)} 字`;
  saveProgress();
});
$('#flyout').addEventListener('click', async (e) => {
  const c = state.cur;
  const zen = e.target.closest('[data-zh-en]');
  if (zen) {
    const el = $(`#zh-en-${zen.dataset.zhEn}`);
    el?.classList.toggle('hidden');
    zen.textContent = el?.classList.contains('hidden') ? '看英文' : '收起英文';
    return;
  }
  if (e.target.closest('[data-essays]')) {
    const box = $('#essay-list');
    box.innerHTML = '<p class="muted">上網找範文中…（大考中心樣卷、老師和補習班公布的範文）</p>';
    try {
      c.essays = await api.findEssays(c.id);
    } catch (err) {
      box.innerHTML = `<p class="muted">${esc(errMsg(err))}</p>`;
      return;
    }
    box.innerHTML = essayListHtml(c.essays);
    return;
  }
  const z = e.target.closest('[data-essay-zh]');
  if (z) {
    const i = +z.dataset.essayZh;
    const out = $(`#essay-zh-${i}`);
    out.textContent = '翻譯中…';
    try {
      out.textContent = await api.translateText(c.essays[i].text);
    } catch (err) {
      out.textContent = errMsg(err);
    }
  }
});
$('#flyout').addEventListener('click', (e) => {
  const o = e.target.closest('[data-fo]');
  if (o) return setAnswer(Number(o.dataset.fq), o.dataset.fo);
  const j = e.target.closest('[data-jump]');
  if (j) jumpTo(Number(j.dataset.jump));
});

// ---------- 計時與進度 ----------
function startTimer() {
  stopTimer();
  const c = state.cur;
  c.timer = setInterval(() => {
    if (c.submitted) return;
    c.remaining--;
    c.elapsed++;
    const t = $('#timer');
    if (t) {
      t.textContent = c.remaining >= 0 ? fmtTime(c.remaining) : '超時 ' + fmtTime(-c.remaining);
      $('#timer-pill')?.classList.toggle('low', c.remaining < 300);
    }
    if (c.elapsed % 15 === 0) saveProgress();
  }, 1000);
}
function stopTimer() {
  if (state.cur?.timer) clearInterval(state.cur.timer);
}
function saveProgress() {
  const c = state.cur;
  if (!c || c.submitted) return;
  const st = { answers: c.answers, remaining: c.remaining, elapsed: c.elapsed, savedAt: new Date().toISOString() };
  state.allProgress[c.id] = st;
  api.saveProgress(c.id, st);
}
function setAnswer(q, o) {
  const c = state.cur;
  const qq = c.exam.questions.find((x) => x.q === q);
  if (qq?.multi) {
    // 多選題：點一下加入、再點一下取消，可以選好幾個
    const cur = new Set((c.answers[q] || '').split('').filter(Boolean));
    cur.has(o) ? cur.delete(o) : cur.add(o);
    c.answers[q] = [...cur].sort().join('');
  } else c.answers[q] = c.answers[q] === o ? '' : o;
  $$(`.bub[data-q="${q}"]`).forEach((b) => b.classList.toggle('sel', picked(q, b.dataset.l)));
  if (c.blankPos?.[q]) refreshBubbles();
  const n = c.exam.questions.filter((x) => c.answers[x.q]).length;
  if ($('#answered')) $('#answered').textContent = n;
  renderFlyout();
  saveProgress();
}

// ---------- 交卷 ----------
async function submit() {
  const c = state.cur;
  const blank = c.exam.questions.filter((q) => !c.answers[q.q]).length;
  if (blank && !confirm(`還有 ${blank} 題沒有作答，確定要交卷嗎？`)) return;
  c.submitted = true;
  stopTimer();
  c.result = grade(c.exam, c.answers);
  const r = c.result;
  const high = isHigh(c.exam.meta.exam);
  const rec = {
    paperId: c.id,
    title: c.exam.meta.title,
    date: new Date().toISOString(),
    correct: r.correct,
    total: r.total,
    score: r.score,
    maxScore: r.maxScore,
    percent: r.percent,
    scoreText: high ? `${r.score} / ${r.maxScore} 分` : `答對 ${r.correct} / ${r.total} 題`,
    seconds: c.elapsed,
  };
  await api.addHistory(rec);
  state.history.unshift(rec);
  await api.saveProgress(c.id, null);
  delete state.allProgress[c.id];
  const now = new Date().toISOString();
  const items = r.rows.filter((x) => !x.multi && x.answer !== '*').map((r0) => {
    const x = { ...r0, answer: r0.answer[0] };
    const t = c.texts[x.q] || { stem: '', options: {} };
    const cls = classifyQuestion({ stem: t.stem, options: t.options, answer: x.answer, section: x.section });
    return {
      correct: x.ok, paperId: c.id, title: c.exam.meta.title, exam: c.exam.meta.exam, year: c.exam.meta.year, q: x.q, section: x.section,
      stem: t.stem, options: t.options, answer: x.answer, mine: x.mine || '', category: cls.category,
      detail: detailOf(cls.category, t.options[x.answer[0]] || ''), words: cls.words, lastWrong: now, addedAt: now,
    };
  });
  try {
    state.book = await api.addWrong(items);
  } catch (e) {
    console.error(e);
  }
  // 卷面：顯示原本遮住的答案，正確答案變綠色，選錯的變紅色
  c.pageEls.forEach((el) => {
    if (Object.keys(c.masks || {}).length) {
      el._rendered = false;
      el.querySelectorAll('canvas, .textLayer').forEach((n) => n.remove());
      c.observer.unobserve(el);
      c.observer.observe(el);
    }
  });
  refreshBubbles();
  renderFlyout();
  $('#result-pane').classList.remove('hidden');
  renderCmdbar();
  renderResult();
  updateBadges();
  loadSources();
}

// ---------- 成績與講解 ----------
async function loadSources(refresh = '') {
  const c = state.cur;
  const jobs = [];
  if (!c.web || refresh === 'web') {
    c.webLoading = true;
    jobs.push(api.findWebExplanations(c.id, refresh === 'web').then((w) => (c.web = w)).catch(() => {}).finally(() => (c.webLoading = false)));
  }
  if (!c.youtube || refresh === 'yt') {
    c.ytLoading = true;
    jobs.push(api.findYoutube(c.id, refresh === 'yt').then((y) => (c.youtube = y)).catch(() => {}).finally(() => (c.ytLoading = false)));
  }
  if (!jobs.length) return;
  renderResult();
  await Promise.all(jobs);
  if (state.cur === c) renderResult();
}
const webFor = (q) => state.cur.web?.perQuestion?.[q] || [];
const ytFor = (q) => state.cur.youtube?.perQuestion?.[q] || [];
const ytUrl = (id, s) => `https://www.youtube.com/watch?v=${id}${s ? `&t=${s}s` : ''}`;

function explainHtml(x) {
  const c = state.cur;
  const parts = [];
  const web = webFor(x.q)[0];
  if (web) parts.push(`<h4>詳解</h4><div class="ex-text">${esc(web.text)}</div><div class="ex-src">來源：<a href="#" data-open="${esc(web.url)}">${esc(web.domain)}</a></div>`);
  const vids = ytFor(x.q).slice(0, 2);
  if (vids.length)
    parts.push(
      `<h4>影片</h4>${vids
        .map((v) => `<button class="yt" data-open="${esc(ytUrl(v.videoId, v.seconds))}"><span class="yt-time">${v.seconds ? fmtTime(v.seconds) : '播放'}</span><span class="yt-title">${esc(v.title)}<small>${esc(v.channel || '')}</small></span></button>`)
        .join('')}`
    );
  const t = c.texts[x.q] || { options: {} };
  const cls = classifyQuestion({ stem: t.stem, options: t.options, answer: x.answer[0], section: x.section });
  const g = GRAMMAR[cls.category] || GRAMMAR['其他'];
  const detail = detailOf(cls.category, t.options[x.answer[0]] || '');
  const hasSrc = parts.length > 0;
  if (!hasSrc) parts.push(`<p class="muted">${c.webLoading || c.ytLoading ? '正在網路上找這題的詳解…' : '網路上沒有找到這一題的詳解或影片。'}</p>`);
  parts.push(`<details class="point" ${hasSrc ? '' : 'open'}><summary>考點：${esc(cls.category)}${detail ? '（' + esc(detail) + '）' : ''}</summary><p>${esc(g.tip)}</p>${g.points.length ? `<dl>${g.points.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>` : ''}</details>`);
  return `<div class="ex"><a href="#" data-goto="${x.q}">在卷子上看這題</a>${parts.join('')}</div>`;
}

function renderResult() {
  const c = state.cur;
  if (!c?.result) return;
  const r = c.result;
  const high = isHigh(c.exam.meta.exam);
  const rows = c.onlyWrong ? r.rows.filter((x) => !x.ok) : r.rows;
  const list = $('#result-pane .res-list');
  const keep = list ? list.scrollTop : 0;
  const nWeb = Object.keys(c.web?.perQuestion || {}).length;
  const nYt = Object.keys(c.youtube?.perQuestion || {}).length;
  const srcLine = c.webLoading || c.ytLoading ? '正在網路上找詳解和影片…' : `網路詳解 ${nWeb} 題，影片 ${nYt} 題。${c.web?.sources?.length ? '來源：' + c.web.sources.map((s) => `<a href="#" data-open="${esc(s.url)}">${esc(s.domain)}</a>`).join('、') + '。' : ''} <a href="#" data-retry>重新搜尋</a>`;
  $('#result-pane').innerHTML = `
    <div class="res-head">
      <div class="res-score"><span class="big num">${high ? r.score : r.correct}</span><span class="of">/ ${high ? r.maxScore : r.total}${high ? ' 分' : ' 題'}</span></div>
      <div class="res-sum">答對 ${r.correct} 題，答錯 ${r.total - r.correct} 題，得分率 ${r.percent}%，用時 ${fmtTime(c.elapsed)}</div>
      <div class="res-secs">${r.bySection.map((s) => `<div class="res-sec"><span>${esc(s.title)}</span><span>${s.correct}/${s.total}</span><div class="bar"><i style="width:${pct(s.correct, s.total)}%"></i></div></div>`).join('')}</div>
    </div>
    <div class="res-src">${srcLine}</div>
    <div class="res-tools"><div class="pivot" style="margin:0;border:0"><button data-f="all" aria-selected="${!c.onlyWrong}">全部</button><button data-f="wrong" aria-selected="${c.onlyWrong}">只看錯題</button></div></div>
    <div class="res-list">${
      rows
        .map((x) => {
          const srcs = [webFor(x.q).length ? '<span class="src-dot">詳解</span>' : '', ytFor(x.q).length ? '<span class="src-dot">影片</span>' : ''].join('');
          return `<div class="ritem"><button class="rh" data-q="${x.q}" aria-expanded="${c.open.has(x.q)}">
            <span class="mark ${x.ok ? 'ok' : 'bad'}">${icon(x.ok ? 'check' : 'x')}</span><span class="q num">${x.q}</span>
            <span class="ans">${x.ok ? `答案 <b>${esc(answerText(x.answer))}</b>` : `你選 <s>${esc(x.mine || '未答')}</s>　答案 <b>${esc(answerText(x.answer))}</b>`}</span>
            <span class="srcs">${srcs}</span></button>${c.open.has(x.q) ? explainHtml(x) : ''}</div>`;
        })
        .join('') || '<div class="empty"><b>全部答對</b></div>'
    }</div>`;
  $('#result-pane .res-list').scrollTop = keep;
}

$('#result-pane').addEventListener('click', (e) => {
  const c = state.cur;
  if (!c?.result) return;
  const f = e.target.closest('[data-f]');
  if (f) return (c.onlyWrong = f.dataset.f === 'wrong'), renderResult();
  if (e.target.closest('[data-retry]')) {
    e.preventDefault();
    return loadSources('web'), loadSources('yt');
  }
  const go = e.target.closest('[data-goto]');
  if (go) {
    e.preventDefault();
    return jumpTo(Number(go.dataset.goto));
  }
  const rh = e.target.closest('.rh');
  if (rh) {
    const q = Number(rh.dataset.q);
    c.open.has(q) ? c.open.delete(q) : (c.open.add(q), jumpTo(q));
    renderResult();
  }
});

// ---------- 成績：每份試卷一張長條圖，比較每次有沒有進步 ----------
function examOf(rec) {
  const p = state.catalog.papers.find((x) => x.id === rec.paperId);
  return p?.custom ? 'custom' : p?.exam || rec.paperId?.split('-')[0] || 'custom';
}
function renderHistory() {
  const h = state.history;
  $('#btn-clear-history').disabled = !h.length;
  if (!h.length) {
    $('#hist-sub').textContent = '';
    $('#history-list').innerHTML = '<div class="empty"><b>還沒有成績</b>寫完一份考卷並交卷後，分數會記錄在這裡。同一份考卷寫好幾次，就能看到有沒有進步。</div>';
    return;
  }
  const names = { cap: '會考', bctest: '基測', saa: '學力檢測', gsat: '學測', ast: '指考', tvet: '統測', police: '警專', cert: '檢定', custom: '自行匯入' };
  const exams = ['cap', 'bctest', 'saa', 'gsat', 'ast', 'tvet', 'police', 'cert', 'custom'].filter((e) => h.some((r) => examOf(r) === e));
  if (!exams.includes(state.hist.exam)) state.hist.exam = exams[0];
  const recs = h.filter((r) => examOf(r) === state.hist.exam);
  const byPaper = new Map();
  for (const r of [...recs].reverse()) {
    if (!byPaper.has(r.paperId)) byPaper.set(r.paperId, []);
    byPaper.get(r.paperId).push(r);
  }
  const groups = [...byPaper.entries()].sort((a, b) => b[1].at(-1).date.localeCompare(a[1].at(-1).date));
  $('#hist-sub').textContent = '每一份考卷一張圖，長條越高代表分數越好。最右邊深色的是最近一次。';
  const md = (d) => new Date(d).toLocaleDateString('zh-TW', { month: 'numeric', day: 'numeric' });
  $('#history-list').innerHTML = `
    <div class="pivot" role="tablist">${exams.map((e) => `<button role="tab" data-hexam="${e}" aria-selected="${state.hist.exam === e}">${names[e]}<span class="count">${h.filter((r) => examOf(r) === e).length}</span></button>`).join('')}</div>
    ${groups
      .map(([pid, list]) => {
        const shown = list.slice(-10);
        const lastR = list.at(-1);
        const prev = list.at(-2);
        const diff = prev ? Math.round((lastR.percent - prev.percent) * 10) / 10 : null;
        const trend = diff == null ? '<span class="trend same">再寫一次就能比較</span>' : diff > 0 ? `<span class="trend up">比上次進步 ${diff}%</span>` : diff < 0 ? `<span class="trend down">比上次退步 ${-diff}%</span>` : '<span class="trend same">和上次一樣</span>';
        return `<div class="pcard"><header><h3>${esc(lastR.title)}</h3><span class="muted">寫了 ${list.length} 次</span>${trend}</header>
          <div class="bars" role="img" aria-label="${esc(lastR.title)} 每次的得分率">${shown.map((r, i) => `<div class="bar ${i === shown.length - 1 ? 'last' : ''}"><span class="v">${Math.round(r.percent)}%</span><i style="height:${Math.max(2, r.percent)}%"></i></div>`).join('')}</div>
          <div class="bar-labels">${shown.map((r, i) => `<span>第 ${list.length - shown.length + i + 1} 次<br>${md(r.date)}</span>`).join('')}</div>
          <details class="attempts"><summary>每次的詳細成績</summary>${[...list].reverse().map((r) => `<div class="att"><span class="num">${new Date(r.date).toLocaleString('zh-TW', { dateStyle: 'short', timeStyle: 'short' })}</span><b>${esc(r.scoreText)}</b><span>${r.percent}%</span><span class="muted">用時 ${fmtTime(r.seconds || 0)}</span><span class="spacer"></span><button class="icon-btn" data-delhist="${esc(r.date)}" title="刪除這筆成績" aria-label="刪除這筆成績">${icon('trash')}</button></div>`).join('')}</details>
        </div>`;
      })
      .join('')}`;
}
$('#view-history').addEventListener('click', async (e) => {
  const t = e.target.closest('[data-hexam]');
  if (t) return (state.hist.exam = t.dataset.hexam), renderHistory();
  const d = e.target.closest('[data-delhist]');
  if (d) {
    if (!confirm('確定刪除這一筆成績？')) return;
    await api.deleteHistory(d.dataset.delhist);
    state.history = state.history.filter((h) => h.date !== d.dataset.delhist);
    return renderHistory();
  }
  if (e.target.closest('#btn-clear-history') && confirm('確定清除所有成績紀錄？這個動作無法復原。')) {
    await api.clearHistory();
    state.history = [];
    renderHistory();
  }
});

// ---------- 設定 ----------
function rateLabel(r) {
  return r <= 0.6 ? '很慢' : r <= 0.8 ? '慢一點' : r <= 1.0 ? '正常' : '快';
}
function renderSettings() {
  $('#free-links').innerHTML = FREE_LINKS.map((l) => `<a class="link-card" href="#" data-open="${esc(l.url)}"><b>${esc(l.name)}</b><span>${esc(l.desc)}</span></a>`).join('');
  const t = state.settings?.theme || 'system';
  $$('[data-theme-opt]').forEach((b) => b.setAttribute('aria-checked', b.dataset.themeOpt === t));
  $$('[data-color]').forEach((b) => b.setAttribute('aria-checked', b.dataset.color === (state.settings?.color || 'blue')));
  const r = Number(state.settings?.speechRate) || 0.8;
  $('#speech-rate').value = r;
  $('#speech-rate-val').textContent = rateLabel(r);
  renderVoices();
  renderUpdStatus();
}
// 網站版：內容自動更新（GitHub）最後一次是什麼時候；一輪要跑快 3 小時，超過 6 小時沒存進新資料才提醒
async function renderUpdStatus() {
  const box = $('#upd-status');
  if (!box) return;
  if (!/^https?:/.test(location.protocol) || !navigator.onLine) { box.className = 'upd-status hidden'; return; }  // 電腦版、沒網路時不顯示（沒網路只會拿到舊的紀錄）
  try {
    const r = await fetch(`data/status.json?t=${Date.now()}`, { cache: 'no-store' });
    if (!r.ok) throw new Error(r.status);
    const st = await r.json();
    const t = new Date(st.updated);
    if (isNaN(t)) throw new Error('bad');
    const h = (Date.now() - t) / 3600000;
    const when = `${t.toLocaleDateString('zh-TW', { month: 'numeric', day: 'numeric' })} ${t.toLocaleTimeString('zh-TW', { hour: '2-digit', minute: '2-digit', hour12: false })}`;
    const ago = h < 1 ? `${Math.max(1, Math.round(h * 60))} 分鐘前` : `${Math.floor(h)} 小時前`;
    const late = h > 6;
    box.className = late ? 'upd-status late' : 'upd-status hidden';  // 正常就不顯示，只有太久沒更新才提醒
    box.innerHTML = late
      ? `<b>⚠️ 內容自動更新已經 ${Math.floor(h)} 小時沒有新資料</b><span>最後一次是 ${when}。平常幾小時內就會有新的 Podcast、逐字稿和翻譯；可能是 GitHub 太忙或存檔失敗。App 照常可以用。下一次例行檢查會處理，急的話可以跟 Claude 說「自動更新停了」。</span>`
      : `<b>✓ 內容自動更新正常</b><span>最後一次是 ${when}（${ago}），每 2 小時更新一次。</span>`;
  } catch {
    box.className = 'upd-status hidden';
  }
}
const SAMPLE = 'Jane started as an amateur art designer, but now she has a professional studio of her own.';
function renderVoices() {
  const list = englishVoices();
  const cur = state.settings?.voice && list.some((v) => v.id === state.settings.voice) ? state.settings.voice : list[0]?.id;
  $('#voice-list').innerHTML = list.length
    ? list.map((v) => `<div class="voice" role="radio" tabindex="0" data-voice="${esc(v.id)}" aria-checked="${v.id === cur}">
        <span class="vname">${esc(v.name)}${v.natural ? '<span class="vtag">自然</span>' : ''}</span>
        <span class="vmeta">${esc([v.accent, v.gender].filter(Boolean).join('・'))}</span>
        <button class="icon-btn" data-try="${esc(v.id)}" aria-label="試聽 ${esc(v.name)}">${icon('speaker')}</button></div>`).join('')
    : '<p class="muted">這台電腦沒有英文語音，唸出來可能會有中文口音。請按右邊「新增英文語音」，在 Windows 設定裡加入「English (United States)」。</p>';
  $('#voice-note').textContent = list.length ? `這台電腦有 ${list.length} 個英文聲音。想要更多，可以到 Windows 設定新增。` : '';
}
window.addEventListener('voices-changed', () => !$('#view-settings').classList.contains('hidden') && renderVoices());
$('#voice-list').addEventListener('click', async (e) => {
  const t = e.target.closest('[data-try]');
  if (t) return speak(SAMPLE, { voice: t.dataset.try });
  const v = e.target.closest('[data-voice]');
  if (!v) return;
  state.settings.voice = v.dataset.voice;
  renderVoices();
  speak(SAMPLE);
  await api.setSettings({ voice: state.settings.voice });
});
$('#voice-list').addEventListener('keydown', (e) => {
  if ((e.key === 'Enter' || e.key === ' ') && e.target.dataset.voice) (e.preventDefault(), e.target.click());
});
$('#voice-add').addEventListener('click', () => api.openExternal('ms-settings:speech'));
$('#speech-rate').addEventListener('input', (e) => {
  const r = Number(e.target.value);
  state.settings.speechRate = r;
  $('#speech-rate-val').textContent = rateLabel(r);
});
$('#speech-rate').addEventListener('change', () => api.setSettings({ speechRate: state.settings.speechRate }));
$('#speech-test-word').addEventListener('click', () => speak('famous'));
$('#speech-test').addEventListener('click', () => speak('The teaching vacancy at the famous high school soon attracted more than a dozen applicants.'));
$('#theme-pick').addEventListener('click', async (e) => {
  const b = e.target.closest('[data-theme-opt]');
  if (!b) return;
  state.settings.theme = b.dataset.themeOpt;
  applyTheme(state.settings.theme);
  renderSettings();
  await api.setSettings({ theme: state.settings.theme });
});
$('#color-pick').addEventListener('click', async (e) => {
  const b = e.target.closest('[data-color]');
  if (!b) return;
  state.settings.color = b.dataset.color;
  applyColor(state.settings.color);
  renderSettings();
  await api.setSettings({ color: state.settings.color });
});
$('#view-settings').addEventListener('click', async (e) => {
  const b = e.target.closest('[data-clear]');
  if (!b) return;
  const what = { history: '所有成績紀錄', progress: '所有作答進度', wrong: '錯題與單字本', cache: '下載的試卷、詳解與字典資料' }[b.dataset.clear];
  if (!confirm(`確定清除${what}？這個動作無法復原。`)) return;
  if (b.dataset.clear === 'history') await api.clearHistory(), (state.history = []);
  if (b.dataset.clear === 'progress') await api.clearProgress(), (state.allProgress = {});
  if (b.dataset.clear === 'wrong') await api.clearWrongbook(), (state.book = {}), (state.vocab = {});
  if (b.dataset.clear === 'cache') await api.clearCache(), (state.words.dict = {});
  updateBadges();
  b.textContent = '已清除';
  setTimeout(() => (b.textContent = '清除'), 2000);
});

// ---------- 返回上一筆 ----------
nav.snapshot = () => ({
  tab: curTab,
  paper: curTab === 'exam' ? state.cur?.id || null : null,
  w: { tab: state.words.tab, selected: state.words.selected, adhoc: !!state.words.adhoc, query: state.words.query || '', paper: state.words.paper || 'all' },
  wr: { cat: state.wrong.cat, paper: state.wrong.paper },
});
nav.restore = async (s) => {
  Object.assign(state.words, s.w, { flash: null, dictHits: [], showAll: false });
  Object.assign(state.wrong, s.wr, { practice: null });
  if (state.cur && !(s.tab === 'exam' && s.paper === state.cur.id)) leaveExam();
  if (s.tab === 'exam' && s.paper) {
    if (state.cur?.id !== s.paper) return openPaper(s.paper, { fromBack: true });
    return showTab('exam', { fromBack: true });
  }
  showTab(s.tab, { fromBack: true });
  if (s.w.query && (s.tab === 'words' || s.tab === 'dict')) document.querySelector('#word-q')?.dispatchEvent(new Event('input'));
};
nav.onChange = () => {
  const b = $('#nav-back');
  if (b) b.disabled = !nav.stack.length;
};
function goBack() {
  if (!nav.stack.length) return;
  if (state.cur && curTab === 'exam' && !confirmLeave()) return;
  navBack();
}
$('#nav-back').addEventListener('click', goBack);
// 滑鼠側邊的「上一頁」鍵、Alt＋←
document.addEventListener('mouseup', (e) => {
  if (e.button === 3) (e.preventDefault(), goBack());
});
document.addEventListener('keydown', (e) => {
  if (e.altKey && e.key === 'ArrowLeft') (e.preventDefault(), goBack());
});

// ---------- 啟動 ----------
(async function init() {
  window.epUp?.(); // 手機版：程式都載入了（tools/web_swreg.js）
  fillIcons();
  api = ctx.api = await ready;
  initMyBooks(api, needPdf);
  syncMy().then(() => { loadFixes(); setTimeout(translateLoop, 8000); }).catch(() => {});
  initDeskCloud();
  api.onProgress(setStatus);
  [state.catalog, state.history, state.settings, state.allProgress, state.book, state.vocab] = await Promise.all([
    api.getCatalog(),
    api.getHistory(),
    api.getSettings(),
    api.getAllProgress().catch(() => ({})),
    api.getWrongbook().catch(() => ({})),
    api.getVocabState().catch(() => ({})),
  ]);
  applyTheme(state.settings?.theme || 'system');
  applyColor(state.settings?.color || 'blue');
  try {
    const info = await api.getAppInfo();
    $('#about-ver').textContent = `${info.name}　版本 ${info.version}`;
    document.title = `${info.name} v${info.version}`;
  } catch {}
  initWrong({ openPaper, updateBadges });
  showTab(tabbed ? curTab : 'home');
  const bootMs = performance.now();
  if (window.EP_WEB) {
    const v = String((await api.getAppInfo()).version || '').split('（');
    $('#upd-box').hidden = false;
    $('#upd-now').textContent = `目前版本 v${v[0]}${v[1] ? `（${v[1].replace(/^手機版 |）$/g, '')}）` : ''}`;
    // 打開花了多久：使用者的手機很慢時，看這個就知道慢在哪一段（tests/_boot.mjs）
    setTimeout(() => {
      const nv = performance.getEntriesByType('navigation')[0], fp = performance.getEntriesByName('first-contentful-paint')[0], s = (x) => (x / 1000).toFixed(1);
      $('#upd-boot').textContent = `這次打開花了 ${s(bootMs)} 秒（讀到程式 ${s(nv?.responseEnd || 0)}、出現畫面 ${s(fp?.startTime || 0)}）`;
      let cr = []; try { cr = JSON.parse(localStorage.getItem('run-crash')) || []; } catch {}
      if (cr[0]) $('#upd-boot').textContent += `　上次不正常關閉：${new Date(cr[0].t).toLocaleString('zh-TW', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })}，在「${$(`.nav button[data-tab="${cr[0].tab}"]`)?.textContent.trim() || '？'}」${cr[0].at ? `（${cr[0].at}）` : ''}，開了 ${Math.max(1, Math.round(cr[0].up / 60))} 分鐘${cr[0].off ? '，正在下載離線資料' : ''}`;
    }, 1500);
    initWebUpdate(v[0], {
      where: () => ({ tab: curTab, ...(curTab === 'read' && R.feed === 'books' && BK.book ? { book: BK.book.id, ch: BK.ch?.n } : {}) }),
      // 作答、播放、朗讀、匯入、「一次翻完」時不要重新整理；其他頁（單字練習、教學…）只給按鈕
      safe: () => ['home', 'library', 'settings', 'read'].includes(curTab) && !state.cur && !BK.importing && !BK.reading && !window.speechSynthesis?.speaking
        && !document.querySelector('dialog[open], .bk-rename, .bk-name, #mini-player:not(.hidden)') && ![...document.querySelectorAll('audio,video')].some((m) => !m.paused) && !myCached().some((b) => myState(b).focus),
      go: async (at) => {
        if (tabbed && curTab !== 'home') return;
        if (at.tab !== 'home' && PAGES.includes(at.tab)) showTab(at.tab, { fromBack: true });
        if (!at.book) return;
        R.feed = 'books';
        try { if (!BK.idx) BK.idx = await bookJSON('index.json'); } catch {}
        const b = [...(await listMy()), ...(BK.idx?.books || [])].find((x) => x.id === at.book);
        if (!b || curTab !== 'read') return;
        BK.book = b; BK.ch = null;
        if (b.chapters.some((c) => c.n === at.ch)) bookOpen(at.ch); else renderRead();
      },
    }).catch(() => {});
  }
  // 題庫索引：背景掃描所有考卷，找單字出現在哪一題（已掃描過的會跳過）
  loadCorpus().then(() => setTimeout(() => scanAll().catch(() => {}), 4000));
  // 新版加了新的考試（統測、警專、英文檢定）：舊的題庫清單沒有，就在背景自動更新一次
  if (state.catalog?.updatedAt && !(state.catalog.sources || []).includes('listen_toefl')) {
    api.refreshCatalog().then((c) => {
      state.catalog = c;
      scanAll().catch(() => {});
      if (!$('#view-library').classList.contains('hidden')) renderLibrary();
    }).catch(() => {});
  }
})();

// ---------- 電腦版：雲端備份（GitHub 私人倉庫），設定存在 kv-cloud（不會放進備份檔） ----------
let deskCloud = null;
function initDeskCloud() {
  if (!api.backupData) return;
  deskCloud = makeCloud({
    device: 'pc',
    loadCfg: async () => { try { return await api.kvGet('cloud'); } catch { return null; } },
    saveCfg: (c) => api.kvSet('cloud', c),
    getData: () => api.backupData(),
    restore: async (d) => {
      const r = await api.importBackupData(d);
      alert(`還原好了（${r.items} 項紀錄）。畫面會重新整理。\n原本的紀錄另存在：${r.saved}`);
      location.reload();
    },
  });
  setTimeout(() => deskCloud.auto(), 8000);
}

// ---------- 電腦版：備份（跟手機版同一種格式） ----------
document.addEventListener('click', async (e) => {
  const b = e.target.closest('#bk-desk [data-bk]');
  if (!b || !api.exportBackup) return;
  try {
    if (b.dataset.bk === 'out') {
      const p = await api.exportBackup();
      if (p) alert('備份好了：\n' + p + '\n\n把這個檔案傳到手機（LINE、AirDrop、雲端硬碟），在手機版「設定 → 備份 → 匯入備份」選它。');
    } else {
      if (!confirm('匯入備份會取代這台電腦的成績、錯題和單字進度。\n（匯入前會先自動另存一份目前的紀錄）\n確定要匯入嗎？')) return;
      const r = await api.importBackup();
      if (!r) return;
      alert(`匯入好了（${r.items} 項紀錄）。畫面會重新整理。\n原本的紀錄另存在：${r.saved}`);
      location.reload();
    }
  } catch (err) {
    alert((b.dataset.bk === 'out' ? '匯出' : '匯入') + '失敗：' + (err?.message || err));
  }
});

// 手機儲存空間滿了、清過快取還是存不進去：告訴使用者（不然進度會像不見了）
window.addEventListener('ep-save-fail', () => toastError?.('手機的儲存空間滿了，剛剛的進度可能沒存到。請到「設定」備份，或清掉 Safari 的網站資料後再試。'));

// 開 App 後有空檔就先載影片清單
prefetchVideos();

// 手機最上面的 App 名稱列：版本、能不能離線用
(async () => {
  const st = $('#appbar-st');
  const paint = () => {
    if (!st) return;
    const on = navigator.onLine;
    const sw = !!navigator.serviceWorker?.controller;
    st.className = 'appbar-st ' + (!on ? 'off' : sw || !window.EP_WEB ? 'ok' : 'wait');
    st.lastElementChild.textContent = !on ? '離線中（用已存的資料）' : sw || !window.EP_WEB ? '可離線使用' : '準備離線資料中';
  };
  paint();
  addEventListener('online', paint);
  addEventListener('offline', paint);
  navigator.serviceWorker?.addEventListener?.('controllerchange', paint);
})();
