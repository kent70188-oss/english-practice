// 錯題：一個列表＋練習。連續答對 2 次就算學會。
import { GRAMMAR } from './grammar.js';
import { CATEGORIES } from './parser.js';
import { sayBtn, ctx, state, $, esc, icon, paperLabel } from './ui.js';

let deps = { openPaper: () => {}, updateBadges: () => {} };
export function initWrong(d) {
  deps = d;
}

// 遺忘曲線：答對後隔 1、2、4、7、15、30 天再練；連續答對 4 次（撐過 7 天的間隔）算學會；答錯明天再練
const GAPS = [1, 2, 4, 7, 15, 30];
const MASTER = 4;
const dayStr = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const addDays = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return dayStr(d); };
const dueDay = (i) => (i.due ? (i.due.length > 10 ? dayStr(new Date(i.due)) : i.due) : '0000-00-00');
const isDue = (i) => dueDay(i) <= dayStr();
const all = () => Object.values(state.book || {}).sort((a, b) => (b.wrongCount || 1) - (a.wrongCount || 1) || (b.lastWrong || '').localeCompare(a.lastWrong || ''));
const source = (i) => (i.paperId === 'v7000' ? '7000 單字測驗' : `${paperLabel(i)} 第 ${i.q} 題`);

// 題目文字：錯題本裡有就用；沒有（例如閱讀題）就從題庫索引補上
function textOf(it) {
  let stem = it.stem || '';
  let options = it.options && Object.keys(it.options).length ? it.options : null;
  const raw = state.corpus?.[it.paperId]?.questions?.[it.q];
  if (raw && (!stem || !options)) {
    const i = raw.search(/\(A\)/);
    if (!stem) stem = (i >= 0 ? raw.slice(0, i) : raw).trim();
    if (!options && i >= 0) {
      options = {};
      const parts = raw.slice(i).split(/\(([A-L])\)/);
      for (let k = 1; k < parts.length; k += 2) options[parts[k]] ||= parts[k + 1].trim().replace(/[.。]$/, '');
    }
  }
  return { stem, options: options || {} };
}

function optionsHtml(it) {
  const opts = Object.entries(textOf(it).options);
  if (!opts.length) return '';
  return `<ul class="wopts">${opts
    .map(([L, t]) => `<li class="${L === it.answer ? 'ans' : L === it.mine ? 'mine' : ''}"><span class="L">${L}</span><span>${esc(t)}</span></li>`)
    .join('')}</ul>`;
}
// 把正確答案填進空格，翻成中文（翻過的會記住）
const zhCache = new Map();
export function filledSentence(it) {
  const { stem, options } = textOf(it);
  if (!stem) return '';
  const ans = (it.answer || '').split('').map((L) => options[L]).filter(Boolean).join(' / ');
  if (/_{2,}|＿+/.test(stem) && ans) return stem.replace(/_{2,}|＿+/, ans);
  return ans && /\?\s*$/.test(stem) ? `${stem} ${ans}` : stem;
}
function zhHtml(it) {
  const s = filledSentence(it);
  if (!s) return '';
  const zh = zhCache.get(s);
  return `<p class="wzh" data-zh="${esc(it.key)}"><span class="zl">中譯</span>${zh ? esc(zh) : zhLine(s)}</p>`;
}
// 一次把畫面上還沒翻的句子送去翻譯；失敗的不記住，下次打開或按「重試」會再翻
const zhFail = new Map();
let zhBusy = null;
function zhLine(s) {
  if (zhCache.has(s)) return esc(zhCache.get(s));
  if (zhFail.has(s)) return `<span class="muted">翻譯失敗（${esc(zhFail.get(s))}）</span> <a href="#" data-zh-retry>重試</a>`;
  return '<span class="muted">翻譯中…</span>';
}
async function fillTranslations(root) {
  if (zhBusy) await zhBusy.catch(() => {});
  const want = [...new Set([...root.querySelectorAll('[data-zh]')].map((el) => filledSentence(state.book[el.dataset.zh] || {})).filter((s) => s && !zhCache.has(s)))];
  if (want.length) {
    zhBusy = (async () => {
      try {
        const api = ctx.api;
        if (!api) throw new Error('軟體還在啟動');
        const res = api.translateMany ? await api.translateMany(want) : Object.fromEntries(await Promise.all(want.map(async (s) => [s, await api.translateText(s)])));
        const norm = (s) => s.replace(/\s+/g, ' ').trim();
        for (const s of want) {
          const zh = res?.[norm(s).slice(0, 600)] || res?.[s];
          if (zh) zhCache.set(s, zh), zhFail.delete(s);
          else zhFail.set(s, '沒有翻譯結果');
        }
      } catch (e) {
        const msg = String(e?.message || e || '').replace(/^Error:\s*/, '').slice(0, 80) || '連不上翻譯網站';
        for (const s of want) zhFail.set(s, msg);
      }
    })();
    await zhBusy;
    zhBusy = null;
  }
  for (const el of document.querySelectorAll('[data-zh]')) {
    const s = filledSentence(state.book[el.dataset.zh] || {});
    if (s) el.innerHTML = `<span class="zl">中譯</span>${zhLine(s)}`;
  }
}
document.addEventListener('click', (e) => {
  if (!e.target.closest('[data-zh-retry]')) return;
  e.preventDefault();
  zhFail.clear();
  for (const el of document.querySelectorAll('[data-zh]')) el.innerHTML = '<span class="zl">中譯</span><span class="muted">翻譯中…</span>';
  fillTranslations(document);
});

function stemHtml(it) {
  const { stem } = textOf(it);
  if (!stem) return `<p class="wstem muted">這題是文章裡的填空題，沒有獨立的題目句子。</p>`;
  return `<p class="wstem">${esc(stem)} ${sayBtn(stem)}</p>`;
}

export function renderWrong() {
  const w = state.wrong;
  if (w.practice) return renderPractice();
  const items = all();
  const todo = items.filter((i) => !i.mastered);
  const learned = items.length - todo.length;
  const dueN = todo.filter(isDue).length;
  $('#wrong-sub').textContent = items.length ? `今天要複習 ${dueN} 題，${todo.length} 題還沒背熟${learned ? `，${learned} 題背熟了（收起來，紀錄還在）` : ''}。照遺忘曲線，答對後隔 1、2、4、7… 天再練，連續答對 ${MASTER} 次就算背熟（會自動收起來，紀錄還在）；答錯明天再練。` : '';
  $('#btn-practice').textContent = dueN ? `開始今天的複習（${Math.min(dueN, 20)} 題）` : todo.length ? '提前練習' : '開始練習';
  $('#btn-practice').disabled = !todo.length;
  if (!items.length) {
    $('#wrong-body').innerHTML = '<div class="empty"><b>還沒有錯題</b>交卷後，答錯的題目會自動收到這裡，並依時態、介係詞、單字等考點分類。</div>';
    return;
  }
  const base = w.showLearned ? items : todo;
  // 哪一回：依考卷分類
  const papers = new Map();
  for (const i of base) papers.set(i.paperId, { label: paperLabel(i), n: (papers.get(i.paperId)?.n || 0) + 1, year: i.year || 0 });
  if (w.paper !== 'all' && !papers.has(w.paper)) w.paper = 'all';
  const paperList = [...papers.entries()].sort((a, b) => a[1].label.localeCompare(b[1].label, 'zh-Hant') || b[1].year - a[1].year);
  const shown = base.filter((i) => w.paper === 'all' || i.paperId === w.paper);
  const counts = {};
  for (const i of shown) counts[i.category] = (counts[i.category] || 0) + 1;
  const cats = [...CATEGORIES, '7000 單字'].filter((c) => counts[c]).sort((a, b) => counts[b] - counts[a]);
  if (w.cat !== 'all' && !counts[w.cat]) w.cat = 'all';
  const list = shown.filter((i) => w.cat === 'all' || i.category === w.cat);
  const g = w.cat !== 'all' ? GRAMMAR[w.cat] : null;
  $('#wrong-body').innerHTML = `<div class="sticky-filters">
    ${paperList.length ? `<div class="filter-row"><span class="filter-label">哪一回</span><select class="pick" id="wrong-paper" aria-label="哪一回考卷"><option value="all">全部考卷</option>${paperList
      .map(([id, v]) => `<option value="${esc(id)}" ${w.paper === id ? 'selected' : ''}>${esc(v.label)}（${v.n} 題）</option>`)
      .join('')}</select></div>` : ''}
    <div class="filter-row"><span class="filter-label">考點</span><div class="chips">${[`<button class="chip" data-cat="all" aria-pressed="${w.cat === 'all'}">全部<span class="count">${shown.length}</span></button>`]
      .concat(cats.map((c) => `<button class="chip" data-cat="${esc(c)}" aria-pressed="${w.cat === c}">${esc(c)}<span class="count">${counts[c]}</span></button>`))
      .join('')}</div></div>
    ${learned ? `<div class="filter-row"><span class="filter-label">背熟的</span><div class="chips"><button class="chip" data-act="toggle-learned" aria-pressed="${!!w.showLearned}">${w.showLearned ? `一起顯示（${learned} 題）` : `已收起 ${learned} 題，點這裡顯示`}</button></div></div>` : ''}
    <div class="hint-line"><span class="ic">${icon('info')}</span>看不懂的英文字，用滑鼠按住不放就會出現中文意思；反白一整句可以看翻譯。</div></div>
    ${g ? `<div class="infobar"><span class="ic">${icon('info')}</span><div><b>${esc(w.cat)}</b>　${esc(g.tip)}</div></div>` : ''}
    <div class="wlist">${list
      .map(
        (it) => `<article class="wcard" data-key="${esc(it.key)}">
        <header><span class="wtag">${esc(it.category)}</span>${it.detail ? `<span>${esc(it.detail)}</span>` : ''}<span class="spacer"></span><span>${esc(source(it))}</span></header>
        ${stemHtml(it)}${optionsHtml(it)}${zhHtml(it)}
        <footer><span>${it.mastered ? `<span class="done-pill">✓ 背熟了</span> 之前錯過 ${it.wrongCount || 1} 次${it.lastWrong ? `（最後一次 ${+it.lastWrong.slice(5, 7)}/${+it.lastWrong.slice(8, 10)}）` : ''}` : `錯了 ${it.wrongCount || 1} 次`}</span><span class="spacer"></span>
          <button class="btn subtle sm" data-act="learn">${it.mastered ? '改成還沒背熟' : '背熟了'}</button>
          <button class="btn subtle sm" data-act="del">移除</button></footer>
      </article>`
      )
      .join('')}</div>
    ${!list.length && learned && !w.showLearned ? `<div class="empty"><b>這裡的題目都背熟了</b>按上面的「已收起 ${learned} 題」可以看之前錯過的題目。</div>` : ''}`;
  bindWrongPaper();
  fillTranslations($('#wrong-body'));
}

function bindWrongPaper() {
  const sel = $('#wrong-paper');
  if (sel) sel.onchange = () => ((state.wrong.paper = sel.value), renderWrong());
}

// ---------- 練習 ----------
function startPractice() {
  const w = state.wrong;
  const cand = all().filter((i) => !i.mastered && (w.cat === 'all' || i.category === w.cat) && (w.paper === 'all' || i.paperId === w.paper));
  const due = cand.filter(isDue);
  const pool = due.length ? due : cand.sort((a, b) => dueDay(a).localeCompare(dueDay(b))); // 今天沒有到期的就提前練
  if (!pool.length) return;
  w.practice = { queue: pool.slice(0, 20).map((i) => i.key), i: 0, picked: null, right: 0 };
  renderWrong();
}

function renderPractice() {
  const p = state.wrong.practice;
  $('#wrong-sub').textContent = '';
  if (p.i >= p.queue.length) {
    $('#wrong-body').innerHTML = `<div class="practice"><h2 style="margin:0 0 6px">練習完成</h2><p class="muted">這一輪答對 ${p.right} / ${p.queue.length} 題。</p><button class="btn accent" data-act="end">回錯題列表</button></div>`;
    return;
  }
  const it = state.book[p.queue[p.i]];
  const opts = Object.entries(textOf(it).options);
  const letters = opts.length ? opts : ['A', 'B', 'C', 'D'].map((L) => [L, '']);
  const picked = p.picked;
  const g = GRAMMAR[it.category] || GRAMMAR['其他'];
  $('#wrong-body').innerHTML = `<div class="practice" data-key="${esc(it.key)}">
    <div class="top"><span>第 ${p.i + 1} / ${p.queue.length} 題</span><span class="wtag">${esc(it.category)}</span><span class="spacer"></span><span>${esc(source(it))}</span><button class="btn subtle sm" data-act="end">結束練習</button></div>
    ${stemHtml(it)}
    <div class="popts">${letters
      .map(([L, t]) => {
        const cls = picked ? (L === it.answer ? 'ans' : L === picked ? 'mine' : '') : '';
        return `<button class="popt ${cls}" data-pick="${L}" ${picked ? 'disabled' : ''}><span class="L">${L}</span><span>${esc(t) || '（選項在文章裡）'}</span></button>`;
      })
      .join('')}</div>
    ${
      picked
        ? `<div class="feedback"><div class="verdict ${picked === it.answer ? 'ok' : 'bad'}">${picked === it.answer ? '答對了' : `答錯了，答案是 ${esc(it.answer)}`}</div>
          <p class="muted">${esc(g.tip)}${it.detail ? `正確答案是${esc(it.detail)}。` : ''}</p>
          ${zhHtml(it)}
          <div id="practice-web"></div>
          <p class="muted" style="font-size:13px;margin:8px 0 0">${it.mastered ? '這一題已經學會了！' : `下次在 ${dueDay(it).slice(5).replace('-', '/')} 再練（已連續答對 ${it.streak || 0} 次）`}</p>
          <div style="display:flex;gap:8px;margin-top:12px"><span class="spacer"></span><button class="btn accent" data-act="next">下一題</button></div></div>`
        : ''
    }</div>`;
  if (picked) (loadExplanation(it), fillTranslations($('#wrong-body')));
}

async function loadExplanation(it) {
  const box = $('#practice-web');
  try {
    const web = await ctx.api.findWebExplanations(it.paperId);
    const e = web?.perQuestion?.[it.q]?.[0];
    if (e && $('#practice-web') === box) box.innerHTML = `<div class="ex-text">${esc(e.text)}</div><div class="ex-src">來源：<a href="#" data-open="${esc(e.url)}">${esc(e.domain)}</a></div>`;
  } catch {}
}

async function pick(L) {
  const p = state.wrong.practice;
  const it = state.book[p.queue[p.i]];
  p.picked = L;
  const patch = L === it.answer ? { streak: (it.streak || 0) + 1 } : { streak: 0, wrongCount: (it.wrongCount || 1) + 1, mine: L };
  if (L === it.answer) {
    p.right++;
    patch.mastered = patch.streak >= MASTER;
    patch.due = addDays(GAPS[Math.min(patch.streak - 1, GAPS.length - 1)]);
  } else (patch.mastered = false), (patch.due = addDays(1));
  Object.assign(it, patch);
  ctx.api.updateWrong(it.key, patch).catch(() => {});
  renderPractice();
  deps.updateBadges();
}

$('#btn-practice').addEventListener('click', startPractice);
$('#view-wrong').addEventListener('click', async (e) => {
  const w = state.wrong;
  const cat = e.target.closest('[data-cat]');
  if (cat) return (w.cat = cat.dataset.cat), renderWrong();
  const pp = e.target.closest('[data-paper]');
  if (pp && pp.classList.contains('chip')) return (w.paper = pp.dataset.paper), renderWrong();
  const pk = e.target.closest('[data-pick]');
  if (pk) return pick(pk.dataset.pick);
  const act = e.target.closest('[data-act]')?.dataset.act;
  if (!act) return;
  if (act === 'end') return (w.practice = null), renderWrong();
  if (act === 'next') return w.practice.i++, (w.practice.picked = null), renderPractice();
  if (act === 'toggle-learned') return (w.showLearned = !w.showLearned), renderWrong();
  const key = e.target.closest('[data-key]')?.dataset.key;
  const it = state.book[key];
  if (!it) return;
  if (act === 'paper') {
    w.practice = null;
    return deps.openPaper(it.paperId, { jump: it.q });
  }
  if (act === 'learn') {
    const patch = { mastered: !it.mastered, streak: it.mastered ? 0 : MASTER, due: it.mastered ? addDays(0) : addDays(30) };
    Object.assign(it, patch);
    await ctx.api.updateWrong(key, patch);
  }
  if (act === 'del') {
    if (!confirm('移除後，這一題做錯過的紀錄就會刪掉、找不回來。\n只是會了的話，按「背熟了」就好（會收起來，紀錄還在）。\n\n確定要移除嗎？')) return;
    delete state.book[key];
    await ctx.api.deleteWrong(key);
  }
  deps.updateBadges();
  renderWrong();
});
