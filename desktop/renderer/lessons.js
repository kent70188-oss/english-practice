// 教學：日常會話句型、基礎文法、片語動詞、易混淆字、學習方法（內容在 lessons.json，原始檔在 tools/lessons_src）
import { ctx, $, esc, speak } from './ui.js';

let DATA = null;
let P = null; // 進度 { done: { 課代號: { score, total, at } } }
let open = null; // 正在看的課
const quiz = {}; // 這次作答 { 題號: 選的選項 }
let order = {}; // 每題選項的順序（打亂一次）

async function load() {
  if (!DATA) DATA = await (await fetch('lessons.json')).json();
  if (!P) {
    try { P = (await ctx.api.kvGet?.('lessons')) || {}; } catch { P = {}; }
    P.done ||= {};
  }
}
const save = () => ctx.api.kvSet?.('lessons', P).catch(() => {});
const allLessons = () => DATA.cats.flatMap((c) => c.lessons.map((l) => ({ ...l, cat: c })));
const shuffle = (a) => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

export async function renderLessons() {
  const box = $('#lessons-body');
  try { await load(); } catch { box.innerHTML = '<p class="muted">讀不到教學內容，請檢查網路後重新整理。</p>'; return; }
  if (open) return renderLesson(box);
  const all = allLessons();
  const doneN = all.filter((l) => P.done[l.id]).length;
  const next = all.find((l) => !P.done[l.id]);
  box.innerHTML = `<div class="ls-sum"><b>已經學完 ${doneN}／${all.length} 課</b>${next ? `<button class="btn accent sm" data-ls="${esc(next.id)}">繼續下一課：${esc(next.title)}</button>` : '<span>全部學完了！可以隨時回來複習。</span>'}</div>
    ${DATA.cats.map((c) => `<section class="shelf ls-cat"><h2>${c.icon} ${esc(c.name)}</h2><p class="muted ls-cdesc">${esc(c.desc)}</p>
      <div class="ls-list">${c.lessons.map((l) => { const d = P.done[l.id]; return `<button class="ls-item${d ? ' done' : ''}" data-ls="${esc(l.id)}"><span class="ls-icon">${l.icon}</span><span><b>${esc(l.title)}</b><small>${esc(l.level)}${d ? `　✓ 測驗 ${d.score}／${d.total}` : ''}</small></span></button>`; }).join('')}</div></section>`).join('')}`;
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
    ${l.points.map((p) => `<section class="ls-point"><h3>${esc(p.h)}</h3>${p.text.map((t) => `<p>${esc(t)}</p>`).join('')}${p.list.length ? `<ul>${p.list.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>` : ''}${p.ex.map(ex).join('')}</section>`).join('')}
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
      save();
    }
    renderLessons();
    window.scrollTo(0, y);
  }
});
