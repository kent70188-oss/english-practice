// 句子／作文批改：打英文句子或短文，用 LanguageTool 免費服務檢查文法、拼字、時態、標點，
// 錯的地方標出來，給建議改法和中文說明，可以一鍵套用。要有網路；草稿存在手機（localStorage）。
import { ctx, $, esc, speak, todayKey } from './ui.js';
import { PROMPTS } from './writing_prompts.js';

const KEY = 'ep-writing';
const MAX = 3000;
const CAT = {
  GRAMMAR: '文法', TYPOS: '拼字', PUNCTUATION: '標點', CASING: '大小寫', TYPOGRAPHY: '格式', STYLE: '寫法',
  CONFUSED_WORDS: '易混淆字', REDUNDANCY: '重複多餘', COLLOCATIONS: '搭配', SEMANTICS: '語意', NONSTANDARD_PHRASES: '不自然的說法',
  COMPOUNDING: '連字號／複合字', MISC: '其他', PLAIN_ENGLISH: '寫法', REPETITIONS_STYLE: '重複用字', AMERICAN_ENGLISH_STYLE: '美式寫法', BRITISH_ENGLISH: '英式寫法',
};
const EXAMPLES = [
  'Yesterday I go to the supermarket and buy some apple.',
  'She don\'t like coffee, so she drink tea every morning.',
  'I have been to Sydney last year. It was a amazing trip.',
];

const W = { open: false, text: '', lang: 'en-US', res: null, busy: false, err: '', zh: {}, done: {}, skip: 0, ans: false };
try {
  const s = JSON.parse(localStorage.getItem(KEY) || '{}');
  W.text = s.draft || '';
  W.lang = s.lang || 'en-US';
} catch {}
// 每日寫作題目：照日期輪流，「換一題」往下一題
const dayNo = () => Math.floor(Date.parse(todayKey() + 'T00:00:00Z') / 864e5);
const prompt = () => PROMPTS[(((dayNo() + W.skip) % PROMPTS.length) + PROMPTS.length) % PROMPTS.length];
function promptHtml() {
  const p = prompt();
  return `<section class="wr-prompt"><p class="wr-ptitle"><b>${W.skip ? '換一題' : '今日題目'}</b>　${esc(p.t)}</p>
    <p class="wr-words">可以用：${p.w.map((w) => `<span class="wr-w">${esc(w)}</span>`).join('')}</p>
    <div class="wr-btns"><button class="btn subtle sm" data-wrnext>換一題</button><button class="btn subtle sm" data-wrans>${W.ans ? '收起參考寫法' : '看參考寫法'}</button></div>
    ${W.ans ? `<div class="wr-ans"><p lang="en">${esc(p.a)}</p><button class="btn subtle sm" data-wrsayans>🔊 聽參考寫法</button><p class="muted">參考寫法只是其中一種寫法，先自己寫寫看再對照。</p></div>` : ''}</section>`;
}
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify({ draft: W.text, lang: W.lang })); } catch {} };
let rerender = () => {};
export const setWriteRender = (fn) => (rerender = fn);
export const writeOpen = () => W.open;

export function writeShelf() {
  return `<section class="shelf ls-cat"><h2>✍️ 句子／作文批改</h2><p class="muted ls-cdesc">自己用英文寫句子或短文，幫你抓出文法、時態、拼字、標點的錯誤，附建議改法和中文說明。</p>
    <div class="ls-list"><button class="ls-item" data-wropen><span class="ls-icon">✍️</span><span><b>開始寫</b><small>${W.text.trim() ? '有上次寫到一半的草稿' : '寫完按「檢查」'}</small></span></button></div></section>`;
}

const label = (m) => CAT[m.rule?.category?.id] || (m.rule?.issueType === 'misspelling' ? '拼字' : '其他');
const kind = (m) => (m.rule?.issueType === 'misspelling' ? 'typo' : /GRAMMAR|CONFUSED|TENSE/.test(m.rule?.category?.id || '') ? 'gram' : 'style');

function marked() {
  // 把原文切成一段段，錯的地方包 <mark>
  const t = W.res.text;
  let out = '', at = 0;
  W.res.matches.forEach((m, i) => {
    if (W.done[i] || m.offset < at) return;
    out += esc(t.slice(at, m.offset)) + `<mark class="wr-mk wr-${kind(m)}" data-wrgo="${i}">${esc(t.slice(m.offset, m.offset + m.length)) || '＿'}</mark>`;
    at = m.offset + m.length;
  });
  return (out + esc(t.slice(at))).replace(/\n/g, '<br>');
}

export function writeHtml() {
  const n = W.text.length;
  const ms = W.res?.matches || [];
  const left = ms.filter((_, i) => !W.done[i]);
  return `<div class="ls-top"><button class="btn subtle sm" data-wrback>← 回到課程列表</button><span class="muted">✍️ 句子／作文批改</span></div>
  <article class="ls-lesson wr">
    ${promptHtml()}
    <p class="muted wr-note">照題目寫，或寫任何你想說的話，按「檢查」。抓得到拼字、主詞動詞不一致、時態、冠詞、標點這類錯誤；用字自不自然、文章結構這些它不會評。檢查時你打的文字會傳到 LanguageTool（免費英文檢查服務）。</p>
    <textarea id="wr-text" class="wr-text" lang="en" spellcheck="false" autocapitalize="sentences" autocomplete="off" maxlength="${MAX}" rows="7" placeholder="在這裡用英文寫……">${esc(W.text)}</textarea>
    <div class="wr-bar"><small class="muted" id="wr-count">${n}／${MAX} 字元</small>
      <label class="wr-lang">拼字<select id="wr-lang"><option value="en-US"${W.lang === 'en-US' ? ' selected' : ''}>美式（學校教的）</option><option value="en-AU"${W.lang === 'en-AU' ? ' selected' : ''}>澳洲</option></select></label></div>
    <div class="wr-btns"><button class="btn accent" data-wrcheck ${W.busy ? 'disabled' : ''}>${W.busy ? '檢查中…' : '檢查'}</button>
      ${n ? '<button class="btn subtle sm" data-wrsay>🔊 聽一遍</button><button class="btn subtle sm" data-wrclear>清除</button>' : `<button class="btn subtle sm" data-wrdemo>放一個例子試試</button>`}</div>
    ${W.err ? `<p class="wr-err-msg">${esc(W.err)}</p>` : ''}
    ${W.res ? `<section class="wr-res">
      ${left.length ? `<h3>找到 ${left.length} 個地方可以改</h3><div class="wr-marked">${marked()}</div>
        <div class="wr-btns"><button class="btn sm" data-wrall>全部套用第一個建議</button></div>
        <ol class="wr-list">${ms.map((m, i) => W.done[i] ? '' : `<li class="wr-item" id="wr-i${i}">
          <span class="wr-cat wr-${kind(m)}">${esc(label(m))}</span>
          <p class="wr-fix"><s>${esc(W.res.text.slice(m.offset, m.offset + m.length)) || '（這裡）'}</s>${m.replacements?.length ? ' → ' + m.replacements.slice(0, 3).map((r, j) => `<button class="btn subtle sm wr-rep" data-wrfix="${i}" data-wrrep="${j}">${esc(r.value) || '（刪掉）'}</button>`).join(' ') : ''}</p>
          <p class="wr-why">${esc(W.zh[m.message] || '')}</p><p class="wr-en muted">${esc(m.message)}</p></li>`).join('')}</ol>`
      : `<h3>${ms.length ? '全部改好了 👍' : '沒有找到錯誤 👍'}</h3><p class="muted">${ms.length ? '可以再按一次「檢查」確認。' : '文法、拼字、時態看起來都沒問題。'}</p>`}
    </section>` : ''}
  </article>`;
}

async function check() {
  W.text = ($('#wr-text')?.value || W.text).slice(0, MAX);
  keep();
  if (!W.text.trim()) return;
  Object.assign(W, { busy: true, err: '', res: null, done: {} });
  rerender();
  try {
    const r = await ctx.api.grammarCheck(W.text, W.lang);
    W.res = { text: W.text, matches: (r?.matches || []).sort((a, b) => a.offset - b.offset) };
    const todo = [...new Set(W.res.matches.map((m) => m.message))].filter((m) => !W.zh[m]);
    if (todo.length) ctx.api.translateMany(todo).then((zs) => { todo.forEach((m, i) => zs?.[i] && (W.zh[m] = zs[i])); if (W.open) rerender(); }).catch(() => {});
  } catch (e) {
    W.err = navigator.onLine === false ? '現在沒有網路，連上網路後才能檢查。' : (e?.message || String(e)).replace(/^Error:\s*/, '');
  }
  W.busy = false;
  rerender();
}

// 套用建議：改掉原文那一段，後面的錯誤位置跟著移動
function apply(i, j) {
  const m = W.res.matches[i];
  const rep = m.replacements?.[j]?.value ?? '';
  const t = W.res.text;
  W.res.text = t.slice(0, m.offset) + rep + t.slice(m.offset + m.length);
  const d = rep.length - m.length;
  W.done[i] = true;
  W.res.matches.forEach((x, k) => {
    if (W.done[k]) return;
    if (x.offset >= m.offset + m.length) x.offset += d;
    else if (x.offset + x.length > m.offset) W.done[k] = true; // 跟這次改的地方重疊，已經不準了
  });
  W.text = W.res.text;
  keep();
}

document.addEventListener('click', (e) => {
  if (!e.target.closest('#lessons-body')) return;
  if (e.target.closest('[data-wropen]')) return (W.open = true), rerender();
  if (!W.open) return;
  if (e.target.closest('[data-wrback]')) return (W.text = $('#wr-text')?.value ?? W.text), keep(), (W.open = false), rerender();
  if (e.target.closest('[data-wrcheck]')) return void check();
  if (e.target.closest('[data-wrdemo]')) return (W.text = EXAMPLES[Math.floor(Math.random() * EXAMPLES.length)]), (W.res = null), keep(), rerender();
  if (e.target.closest('[data-wrclear]')) {
    if (!confirm('要清除你寫的內容嗎？')) return;
    return Object.assign(W, { text: '', res: null, err: '', done: {} }), keep(), rerender();
  }
  if (e.target.closest('[data-wrnext]')) return (W.skip++), (W.ans = false), rerender();
  if (e.target.closest('[data-wrans]')) return (W.text = $('#wr-text')?.value ?? W.text), (W.ans = !W.ans), rerender();
  if (e.target.closest('[data-wrsayans]')) return speak(prompt().a);
  if (e.target.closest('[data-wrsay]')) return speak(($('#wr-text')?.value || W.text).trim());
  const f = e.target.closest('[data-wrfix]');
  if (f) return apply(+f.dataset.wrfix, +f.dataset.wrrep), rerender();
  if (e.target.closest('[data-wrall]')) {
    // 從後面改回前面，前面的位置才不會亂掉
    W.res.matches.map((m, i) => i).reverse().forEach((i) => !W.done[i] && W.res.matches[i].replacements?.length && apply(i, 0));
    return rerender();
  }
  const go = e.target.closest('[data-wrgo]');
  if (go) $('#wr-i' + go.dataset.wrgo)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
});
document.addEventListener('input', (e) => {
  if (e.target.id === 'wr-text') {
    W.text = e.target.value;
    const c = $('#wr-count');
    if (c) c.textContent = `${W.text.length}／${MAX} 字元`;
    keep();
  }
});
document.addEventListener('change', (e) => {
  if (e.target.id === 'wr-lang') (W.lang = e.target.value), keep();
});
