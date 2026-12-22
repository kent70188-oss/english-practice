// 教學：日常會話句型、基礎文法、片語動詞、易混淆字、學習方法（內容在 lessons.json，原始檔在 tools/lessons_src）
import { statAdd, ctx, $, esc, speak, markDaily, todayKey } from './ui.js';
import { writeShelf, writeHtml, writeOpen, setWriteRender } from './writing.js';

let DATA = null;
let P = null; // 進度 { done: { 課代號: { score, total, at } } }
let open = null; // 正在看的課
const quiz = {}; // 這次作答 { 題號: 選的選項 }
let order = {}; // 每題選項的順序（打亂一次）
// ---------- 句子複習：學完的課，重點句子照遺忘曲線回來考（看中文選英文） ----------
const GAP = [1, 2, 4, 7, 15, 30];
const addDays = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
const dueCards = () => Object.entries(P.cards).filter(([, c]) => c.due <= todayKey()).map(([en, c]) => ({ en, ...c }));
let rv = null; // 這次複習 { queue, i, ok, bad, ans }
const NO_CARDS = new Set(['resume', 'cover-letter', 'forms', 'brands']); // 範本類的課（履歷、求職信）不放進句子複習
function addCards(l) {
  if (NO_CARDS.has(l.id)) return;
  for (const p of l.points) for (const [en, zh] of p.ex) if (!P.cards[en] && /\s/.test(en)) P.cards[en] = { zh, lesson: l.id, stage: 0, due: addDays(1) };
}
function startReview() {
  const due = shuffle(dueCards()).slice(0, 20);
  if (!due.length) return;
  rv = { queue: due, i: 0, ok: 0, bad: 0, ans: null, total: due.length };
  renderLessons();
}
function reviewHtml() {
  if (rv.i >= rv.queue.length) {
    return `<div class="ls-top"><button class="btn subtle sm" data-rvend>← 回到課程列表</button></div><article class="ls-lesson"><h2>句子複習完成！</h2><p>這次複習 ${rv.total} 句，第一次就答對 ${rv.ok} 句。答錯的句子明天會再出現。</p><button class="btn accent" data-rvend>回到課程列表</button></article>`;
  }
  const c = rv.queue[rv.i];
  rv.opts ||= shuffle([c.en, ...shuffle(Object.keys(P.cards).filter((e) => e !== c.en)).slice(0, 3)]);
  return `<div class="ls-top"><button class="btn subtle sm" data-rvend>← 結束複習</button><span class="muted">第 ${rv.i + 1}／${rv.queue.length} 句</span></div>
    <article class="ls-lesson"><p class="muted">這句中文的英文是？</p><h2 class="rv-zh">${esc(c.zh)}</h2>
    <div class="ls-opts">${rv.opts.map((o) => `<button class="ls-opt${rv.ans == null ? '' : o === c.en ? ' right' : o === rv.ans ? ' wrong' : ''}" data-rv="${esc(o)}" ${rv.ans == null ? '' : 'disabled'}>${esc(o)}</button>`).join('')}</div>
    ${rv.ans == null ? '' : `<p class="ls-why ${rv.ans === c.en ? 'ok' : 'bad'}">${rv.ans === c.en ? '答對了！' : '答錯了，正確的是上面綠色那句。'}<button class="btn subtle sm" data-say="${esc(c.en)}">🔊 再聽一次</button></p><button class="btn accent" data-rvnext>下一句</button>`}</article>`;
}

// ---------- 情境對話練習（內容在 dialogs.json，原始檔 tools/dialogs_src.txt）----------
let DLG = null;
let dlg = null; // 正在練的對話 { d, i（目前要回答的那一句）, ans: { 句: 選的 }, ord: { 句: 選項順序 }, ok }
const nextR = (d, from) => { let k = from; while (k < d.steps.length && d.steps[k].t !== 'r') k++; return k; };
function startDialog(id) {
  const d = DLG.dialogs.find((x) => x.id === id);
  if (!d) return;
  dlg = { d, i: nextR(d, 0), ans: {}, ord: {}, rev: {}, ok: 0 };
  renderLessons();
  window.scrollTo(0, 0);
  const first = d.steps.find((s) => s.t === 'o');
  if (first) speak(first.en);
}
// 「先自己想」模式：先遮住選項，按「看選項」才出現（預設開啟）
const THINK_KEY = 'ep-dlg-think';
function dlgThink() { try { return localStorage.getItem(THINK_KEY) !== '0'; } catch { return true; } }
function dialogHtml() {
  const { d } = dlg;
  const bub = (s, me) => `<div class="dg-row ${me ? 'me' : ''}"><div class="dg-bub"><small>${me ? '你' : esc(d.who)}</small><p class="dg-en">${esc(s.en)}</p><span class="dg-zh">${esc(s.zh)}</span><button class="btn subtle sm dg-say" data-say="${esc(s.en)}" aria-label="聽這句">🔊</button></div></div>`;
  const out = [];
  for (let k = 0; k < Math.min(dlg.i + 1, d.steps.length); k++) {
    const s = d.steps[k];
    if (s.t === 'o') { out.push(bub(s, false)); continue; }
    if (dlg.ans[k] == null) {
      const ord = (dlg.ord[k] ||= shuffle([0, 1, 2]));
      const texts = [s.en, ...s.wrong];
      if (dlgThink() && !dlg.rev[k]) {
        out.push(`<div class="dg-ask dg-think"><p><b>先想想你會怎麼回答？</b></p><p class="muted">可以先小聲講出來，想好再看選項和建議說法。</p><button class="btn accent" data-dreveal="${k}">看選項</button></div>`);
        continue;
      }
      out.push(`<div class="dg-ask"><p class="muted">你要怎麼回答？</p>${ord.map((o) => `<button class="dg-opt" data-dpick="${k}" data-dopt="${o}">${esc(texts[o])}</button>`).join('')}</div>`);
    } else {
      out.push(bub(s, true));
      const right = dlg.ans[k] === 0;
      out.push(`<div class="dg-fb ${right ? 'ok' : 'bad'}"><b>${right ? '✓ 很好的回答！' : `✗ 你選了「${esc(s.wrong[dlg.ans[k] - 1])}」`}</b><span>${esc(s.why)}</span></div>`);
    }
  }
  const total = d.steps.filter((s) => s.t === 'r').length;
  const end = dlg.i >= d.steps.length;
  return `<div class="ls-top"><button class="btn subtle sm" data-dend>← 回到課程列表</button><span class="muted">${esc(d.icon)} ${esc(d.title)}</span></div>
    <label class="dg-mode"><input type="checkbox" data-dthink ${dlgThink() ? 'checked' : ''}> 先自己想再看選項</label>
    <article class="ls-lesson dg"><p class="muted dg-intro">${esc(d.intro)}</p>${out.join('')}
    ${end ? `<div class="dg-done"><h2>對話完成！</h2><p>${total} 個回答，選對 ${dlg.ok} 個。這個對話裡你說的句子，之後會在「句子複習」照遺忘曲線回來考你。</p><div class="row"><button class="btn" data-dlg="${esc(d.id)}">再練一次</button><button class="btn accent" data-dend>回到課程列表</button></div></div>` : ''}</article>`;
}
function pickDialog(k, o) {
  if (dlg.ans[k] != null) return;
  dlg.ans[k] = o;
  if (o === 0) dlg.ok++;
  const s = dlg.d.steps[k];
  speak(s.en); // 唸出正確的回答
  dlg.i = nextR(dlg.d, k + 1);
  const nextO = dlg.d.steps[k + 1];
  if (nextO?.t === 'o') setTimeout(() => speak(nextO.en), 2600);
  if (dlg.i >= dlg.d.steps.length) {
    const total = dlg.d.steps.filter((x) => x.t === 'r').length;
    const old = P.done['dlg:' + dlg.d.id];
    P.done['dlg:' + dlg.d.id] = { score: Math.max(dlg.ok, old?.score || 0), total, at: Date.now() };
    for (const x of dlg.d.steps) if (x.t === 'r' && !P.cards[x.en]) P.cards[x.en] = { zh: x.zh, lesson: 'dlg:' + dlg.d.id, stage: 0, due: addDays(1) };
    markDaily('lesson');
    statAdd('lessons');
    save();
  }
  const y = window.scrollY;
  renderLessons();
  window.scrollTo(0, y);
  setTimeout(() => document.querySelector('.dg-ask, .dg-done')?.scrollIntoView({ behavior: 'smooth', block: 'end' }), 50);
}
function dialogShelf() {
  if (!DLG?.dialogs.length) return '';
  const nd = DLG.dialogs.filter((d) => P.done['dlg:' + d.id]).length;
  return fold('dialogs', '💬 情境對話練習', `${nd}／${DLG.dialogs.length} 個`, `<p class="muted ls-cdesc">一句一句聽對方說什麼，選出最合適的回答，選完會解釋為什麼。練習打電話、面試、請假這些真的會遇到的對話。</p>
    <div class="ls-list">${DLG.dialogs.map((d) => { const r = P.done['dlg:' + d.id]; return `<button class="ls-item${r ? ' done' : ''}" data-dlg="${esc(d.id)}"><span class="ls-icon">${r ? '✅' : d.icon}</span><span><b>${esc(d.title)}</b><small>${r ? `<span class="done-pill">✓ 已完成</span> 選對 ${r.score}／${r.total}　` : ''}對象：${esc(d.who)}</small></span></button>`; }).join('')}</div>`);
}

// ---------- 聽力小練習：數字聽力、發音分辨（內容在 drills.json，tools/build_drills.py 產生）----------
let DRL = null;
let drill = null; // { type: 'num'|'pair', cat, queue, i, ok, ans }
function startDrill(type, cat) {
  let queue;
  if (type === 'num') queue = shuffle(DRL.num.items.filter((x) => !cat || x.k === cat)).slice(0, 10).map((x) => ({ ...x, opts: shuffle(x.opts) }));
  else queue = shuffle(DRL.pairs).slice(0, 10).map((p) => { const ans = Math.random() < 0.5 ? p.a : p.b; return { say: ans, ans, opts: shuffle([p.a, p.b]), tip: p.tip }; });
  drill = { type, cat, queue, i: 0, ok: 0, ans: null };
  renderLessons();
  window.scrollTo(0, 0);
  setTimeout(() => speak(queue[0].say), 300);
}
function drillHtml() {
  const name = drill.type === 'num' ? `數字聽力${drill.cat ? '：' + DRL.num.cats.find((c) => c.k === drill.cat).name : ''}` : '發音分辨';
  if (drill.i >= drill.queue.length) {
    return `<div class="ls-top"><button class="btn subtle sm" data-drend>← 回到課程列表</button></div><article class="ls-lesson"><h2>${name}完成！</h2><p>10 題答對 ${drill.ok} 題。${drill.ok >= 9 ? '耳朵很厲害！' : drill.ok >= 6 ? '不錯，多練幾次會更準。' : '多聽幾次，慢慢就聽得出差別。'}</p><div class="row dg-done"><div class="row"><button class="btn" data-drill="${drill.type}" data-drcat="${drill.cat || ''}">再練 10 題</button><button class="btn accent" data-drend>回到課程列表</button></div></div></article>`;
  }
  const q = drill.queue[drill.i];
  const done = drill.ans != null;
  return `<div class="ls-top"><button class="btn subtle sm" data-drend>← 結束</button><span class="muted">${name}　第 ${drill.i + 1}／${drill.queue.length} 題</span></div>
    <article class="ls-lesson dr"><button class="dr-play" data-say="${esc(q.say)}" aria-label="再聽一次">🔊</button>
      <p class="muted dr-hint">${drill.type === 'num' ? '聽一段話，選出你聽到的數字（可以重複聽）' : '聽一個字，選出你聽到的是哪一個（可以重複聽）'}</p>
      <div class="dr-opts">${q.opts.map((o) => `<button class="dr-opt ${done ? (o === q.ans ? 'right' : o === drill.ans ? 'wrong' : 'dim') : ''}" data-drpick="${esc(o)}" ${done ? 'disabled' : ''}>${esc(o)}</button>`).join('')}</div>
      ${done ? `<div class="dg-fb ${drill.ans === q.ans ? 'ok' : 'bad'}"><b>${drill.ans === q.ans ? '✓ 答對了！' : `✗ 正確答案是「${esc(q.ans)}」`}</b><span>${drill.type === 'num' ? `剛剛說的是：${esc(q.say)}` : `${esc(q.tip)}。可以按下面兩個字比較看看。`}</span>
        ${drill.type === 'pair' ? `<span class="dr-cmp">${q.opts.map((o) => `<button class="btn subtle sm" data-say="${esc(o)}">🔊 ${esc(o)}</button>`).join('')}</span>` : ''}</div>
        <button class="btn accent" data-drnext>${drill.i + 1 < drill.queue.length ? '下一題' : '看結果'}</button>` : ''}
    </article>`;
}
function drillShelf() {
  if (!DRL) return '';
  const r1 = P.done['drill:num'], r2 = P.done['drill:pair'];
  return fold('drills', '🎧 聽力小練習', '數字、發音分辨', `<p class="muted ls-cdesc">到超市、看房子、約時間最常聽錯的就是數字；台灣人也常分不出 ship 和 sheep 這類字。每次 10 題，聽完選答案。</p>
    <div class="ls-list"><button class="ls-item${r1 ? ' done' : ''}" data-drill="num"><span class="ls-icon">🔢</span><span><b>數字聽力（全部）</b><small>${r1 ? `<span class="done-pill">✓ 練過</span> 最好 ${r1.score}／10　` : ''}價錢、電話、時間、日期、地址</small></span></button>
    ${DRL.num.cats.map((c) => `<button class="ls-item" data-drill="num" data-drcat="${c.k}"><span class="ls-icon">🔢</span><span><b>只練${esc(c.name)}</b><small>10 題</small></span></button>`).join('')}
    <button class="ls-item${r2 ? ' done' : ''}" data-drill="pair"><span class="ls-icon">👂</span><span><b>發音分辨</b><small>${r2 ? `<span class="done-pill">✓ 練過</span> 最好 ${r2.score}／10　` : ''}ship／sheep、light／right、think／sink…</small></span></button></div>`);
}

async function load() {
  if (!DRL) DRL = await (await fetch('drills.json')).json().catch(() => null);
  if (!DLG) DLG = await (await fetch('dialogs.json')).json().catch(() => ({ dialogs: [] }));
  if (!DATA) DATA = await (await fetch('lessons.json')).json();
  if (!P) {
    try { P = (await ctx.api.kvGet?.('lessons')) || {}; } catch { P = {}; }
    P.done ||= {};
    P.cards ||= {}; // 句子複習 { 英文: { zh, lesson, stage, due } }
  }
}
const save = () => ctx.api.kvSet?.('lessons', P).catch(() => {});
const allLessons = () => DATA.cats.flatMap((c) => c.lessons.map((l) => ({ ...l, cat: c })));
const shuffle = (a) => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

// 從別的頁面（首頁「你的弱點」）直接打開某一課
export function openLesson(id) {
  open = id;
  dlg = null;
  drill = null;
  rv = null;
  for (const k of Object.keys(quiz)) delete quiz[k];
}
export async function lessonTitles() {
  await load();
  return Object.fromEntries([...allLessons().map((l) => [l.id, { title: l.title, done: !!P.done[l.id] }]), ...DLG.dialogs.map((d) => ['dlg:' + d.id, { title: d.title, done: !!P.done['dlg:' + d.id] }])]);
}
// 教學分類卡片（首頁、教學頁最上面）：每類一張，上面一條顏色、進度條
const CAT_COLORS = ['#4cc2ff', '#3ccf6e', '#f5a524', '#ff5c7a', '#b57cff', '#2fd0b8', '#f5d03b', '#ff8a4c'];
export async function lessonCats() {
  await load();
  return DATA.cats.map((c, i) => ({ id: c.id, name: c.name, icon: c.icon, total: c.lessons.length, done: c.lessons.filter((l) => P.done[l.id]).length, color: CAT_COLORS[i % CAT_COLORS.length] }));
}
export function catGridHtml(cats) {
  return `<div class="cat-grid">${cats.map((c, i) => `<button class="cat-card" style="--cc:${c.color}" data-lscat="${esc(c.id)}"><span class="cat-no">第 ${i + 1} 類</span><b class="cat-name">${esc(c.name)}</b><span class="cat-bar"><i style="width:${c.total ? (c.done / c.total) * 100 : 0}%"></i></span><span class="cat-n">${c.done} / ${c.total} 課</span></button>`).join('')}</div>`;
}
let catJump = null;
// 教學頁各區塊做成下拉式（預設收起，記住打開的區塊）
const FOLD = new Set();
try { for (const k of JSON.parse(localStorage.getItem('ep-lsfold') || '[]')) FOLD.add(k); } catch {}
function fold(key, head, sub, body) {
  return `<details class="shelf ls-cat ls-fold" id="ls-cat-${esc(key)}" data-fold="${esc(key)}"${FOLD.has(key) ? ' open' : ''}><summary><span class="ls-fh">${head}</span><span class="ls-fsub">${sub}</span><span class="ls-fcaret" aria-hidden="true">▾</span></summary><div class="ls-fbody">${body}</div></details>`;
}
document.addEventListener('toggle', (e) => {
  const d = e.target;
  if (!d.matches?.('details[data-fold]')) return;
  d.open ? FOLD.add(d.dataset.fold) : FOLD.delete(d.dataset.fold);
  try { localStorage.setItem('ep-lsfold', JSON.stringify([...FOLD])); } catch {}
}, true);
export function openCat(id) { open = null; dlg = null; drill = null; rv = null; catJump = id; }
document.addEventListener('click', (e) => {
  const b = e.target.closest('#lessons-body [data-lscat]');
  if (!b) return;
  const el = document.getElementById('ls-cat-' + b.dataset.lscat);
  if (el) { el.open = true; el.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
});
setWriteRender(() => renderLessons());
export async function renderLessons() {
  const box = $('#lessons-body');
  try { await load(); } catch { box.innerHTML = '<p class="muted">讀不到教學內容，請檢查網路後重新整理。</p>'; return; }
  if (writeOpen()) return (box.innerHTML = writeHtml());
  if (dlg) return (box.innerHTML = dialogHtml());
  if (drill) return (box.innerHTML = drillHtml());
  if (open) return renderLesson(box);
  const all = allLessons();
  const doneN = all.filter((l) => P.done[l.id]).length;
  const next = all.find((l) => !P.done[l.id]);
  if (rv) return (box.innerHTML = reviewHtml());
  const nDue = dueCards().length;
  const nCards = Object.keys(P.cards).length;
  box.innerHTML = `<div class="ls-sum ls-rv"><b>句子複習</b>${nDue ? `<span>今天有 ${nDue} 句要複習</span><button class="btn accent big ls-go" data-rvstart>開始複習</button>` : nCards ? `<span>今天的句子都複習完了，學過 ${nCards} 句。</span>` : '<span>學完一課（做完小測驗）後，那課的重點句子會照遺忘曲線回來考你。</span>'}</div><div class="ls-sum"><b>已經學完 ${doneN}／${all.length} 課</b>${next ? `<span>下一課：${esc(next.title)}</span><button class="btn accent big ls-go" data-ls="${esc(next.id)}">繼續上課</button>` : '<span>全部學完了！可以隨時回來複習。</span>'}</div>
    <section class="shelf"><h2>教學分類</h2>${catGridHtml(DATA.cats.map((c, i) => ({ id: c.id, name: c.name, total: c.lessons.length, done: c.lessons.filter((l) => P.done[l.id]).length, color: CAT_COLORS[i % CAT_COLORS.length] })))}</section>
    ${writeShelf()}
    ${dialogShelf()}
    ${drillShelf()}
    ${DATA.cats.map((c) => fold(c.id, `${c.icon} ${esc(c.name)}`, `${c.lessons.filter((l) => P.done[l.id]).length}／${c.lessons.length} 課`, `<p class="muted ls-cdesc">${esc(c.desc)}</p>
      <div class="ls-list">${c.lessons.map((l) => { const d = P.done[l.id]; return `<button class="ls-item${d ? ' done' : ''}" data-ls="${esc(l.id)}"><span class="ls-icon">${d ? '✅' : l.icon}</span><span><b>${esc(l.title)}</b><small>${d ? `<span class="done-pill">✓ 已完成</span> 測驗 ${d.score}／${d.total}　` : ''}${esc(l.level)}</small></span></button>`; }).join('')}</div>`)).join('')}`;
  if (catJump) { const id = catJump; catJump = null; setTimeout(() => { const el = document.getElementById('ls-cat-' + id); if (el) { el.open = true; el.scrollIntoView({ block: 'start' }); } }, 30); }
}

function renderLesson(box) {
  const l = allLessons().find((x) => x.id === open);
  if (!l) return (open = null), renderLessons();
  order[l.id] ||= l.quiz.map((q) => shuffle(q.opts.map((_, i) => i)));
  const ex = (e) => `<button class="ls-ex" data-say="${esc(e[0])}"><span class="ls-en">${esc(e[0])}</span><span class="ls-zh">${esc(e[1])}</span><span class="ls-spk" aria-hidden="true">🔊</span></button>`;
  const answered = Object.keys(quiz).length;
  const right = l.quiz.filter((q, i) => quiz[i] === q.ans).length;
  const all = allLessons();
  const idx = all.findIndex((x) => x.id === l.id);
  box.innerHTML = `<div class="ls-top"><button class="btn subtle sm" data-lsback>← 回到課程列表</button><span class="muted">${l.cat.icon} ${esc(l.cat.name)}</span></div>
    <article class="ls-lesson"><h2>${l.icon} ${esc(l.title)}</h2><p class="ls-intro">${esc(l.intro)}</p>
    ${(l.intro_ex || []).map(ex).join('')}
    ${l.points.map((p) => `<section class="ls-point"><h3>${esc(p.h)}</h3>${p.text.map((t) => `<p>${esc(t)}</p>`).join('')}${p.list.length ? `<ul>${p.list.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>` : ''}${p.ex.map(ex).join('')}${(p.warn || []).map((t) => `<p class="ls-warn"><b>⚠️ 小心歧義</b>${esc(t)}</p>`).join('')}</section>`).join('')}
    ${l.tip ? `<p class="ls-tip">💡 ${esc(l.tip)}</p>` : ''}
    <section class="ls-quiz"><h3>小測驗</h3>${l.quiz.map((q, i) => {
      const a = quiz[i];
      return `<div class="ls-q"><p><b>${i + 1}.</b> ${esc(q.q)}</p><div class="ls-opts">${order[l.id][i].map((k) => `<button class="ls-opt${a == null ? '' : k === q.ans ? ' right' : k === a ? ' wrong' : ''}" data-q="${i}" data-o="${k}" ${a == null ? '' : 'disabled'}>${esc(q.opts[k])}</button>`).join('')}</div>${a == null ? '' : `<p class="ls-why ${a === q.ans ? 'ok' : 'bad'}">${a === q.ans ? '答對了！' : '答錯了。'}${esc(q.why)}</p>`}</div>`;
    }).join('')}
    ${answered === l.quiz.length ? `<p class="ls-result">這課答對 ${right}／${l.quiz.length} 題。${right === l.quiz.length ? '全部答對，太棒了！' : '答錯的地方可以回去看說明再練一次。'}</p><div class="ls-nav"><button class="btn sm" data-lsretry>再練一次</button>${all[idx + 1] ? `<button class="btn accent sm" data-ls="${esc(all[idx + 1].id)}">下一課：${esc(all[idx + 1].title)}</button>` : ''}</div>` : ''}
    </section></article>`;
}

document.addEventListener('click', (e) => {
  if (!e.target.closest('#lessons-body')) return;
  const s = e.target.closest('[data-say]');
  if (s) return speak(s.dataset.say);
  const dr = e.target.closest('[data-drill]');
  if (dr) return startDrill(dr.dataset.drill, dr.dataset.drcat || '');
  if (e.target.closest('[data-drend]')) return (drill = null), renderLessons();
  const dp2 = e.target.closest('[data-drpick]');
  if (dp2 && drill && drill.ans == null) {
    const q = drill.queue[drill.i];
    drill.ans = dp2.dataset.drpick;
    if (drill.ans === q.ans) drill.ok++;
    if (drill.i + 1 >= drill.queue.length) {
      const k = 'drill:' + drill.type, old = P.done[k];
      P.done[k] = { score: Math.max(drill.ok, old?.score || 0), total: 10, at: Date.now() };
      save();
    }
    return renderLessons();
  }
  if (e.target.closest('[data-drnext]') && drill) {
    drill.i++;
    drill.ans = null;
    renderLessons();
    if (drill.i < drill.queue.length) setTimeout(() => speak(drill.queue[drill.i].say), 200);
    return;
  }
  const dg = e.target.closest('[data-dlg]');
  if (dg) return startDialog(dg.dataset.dlg);
  if (e.target.closest('[data-dend]')) return (dlg = null), renderLessons();
  const dRev = e.target.closest('[data-dreveal]');
  if (dRev && dlg) return (dlg.rev[+dRev.dataset.dreveal] = true), renderLessons();
  const dt = e.target.closest('[data-dthink]');
  if (dt && dlg) { try { localStorage.setItem(THINK_KEY, dt.checked ? '1' : '0'); } catch {} return renderLessons(); }
  const dp = e.target.closest('[data-dpick]');
  if (dp && dlg) return pickDialog(+dp.dataset.dpick, +dp.dataset.dopt);
  if (e.target.closest('[data-rvstart]')) return startReview();
  if (e.target.closest('[data-rvend]')) return (rv = null), renderLessons();
  const pick = e.target.closest('[data-rv]');
  if (pick && rv && rv.ans == null) {
    const c = rv.queue[rv.i];
    rv.ans = pick.dataset.rv;
    const card = P.cards[c.en];
    if (rv.ans === c.en) {
      if (!c.retry) { rv.ok++; card.stage = Math.min(card.stage + 1, GAP.length - 1); card.due = addDays(GAP[card.stage]); }
    } else {
      rv.bad++; card.stage = 0; card.due = addDays(1);
      if (!c.retry) rv.queue.push({ ...c, retry: true }); // 這次最後再考一次
    }
    save();
    speak(c.en);
    return renderLessons();
  }
  if (e.target.closest('[data-rvnext]')) {
    rv.i++; rv.ans = null; rv.opts = null;
    if (rv.i >= rv.queue.length) markDaily('lesson');
    return renderLessons();
  }
  const go = e.target.closest('[data-ls]');
  if (go) {
    open = go.dataset.ls;
    for (const k of Object.keys(quiz)) delete quiz[k];
    delete order[open];
    renderLessons();
    $('#view-lessons')?.scrollTo?.(0, 0);
    document.scrollingElement?.scrollTo(0, 0);
    $('#lessons-body')?.scrollIntoView({ block: 'start' });
    return;
  }
  if (e.target.closest('[data-lsback]')) return (open = null), renderLessons();
  if (e.target.closest('[data-lsretry]')) {
    for (const k of Object.keys(quiz)) delete quiz[k];
    delete order[open];
    return renderLessons();
  }
  const o = e.target.closest('[data-o]');
  if (o) {
    const l = allLessons().find((x) => x.id === open);
    const y = window.scrollY;
    quiz[+o.dataset.q] = +o.dataset.o;
    if (Object.keys(quiz).length === l.quiz.length) {
      const score = l.quiz.filter((q, i) => quiz[i] === q.ans).length;
      const old = P.done[l.id];
      P.done[l.id] = { score: Math.max(score, old?.score || 0), total: l.quiz.length, at: Date.now() };
      addCards(l);
      markDaily('lesson');
      statAdd('lessons');
      save();
    }
    renderLessons();
    window.scrollTo(0, y);
  }
});
