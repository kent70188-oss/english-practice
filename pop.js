// 按住英文字不放 → 單字卡（中文、用法、例句）；用手指反白一段話 → 整段翻譯
import { ctx, state, $, esc, icon, sayBtn, speak, errMsg, navPush, navBack } from './ui.js';
import { slangHtml } from './slang_warn.js';

const AREAS = '#view-wrong, #view-words .entry, #result-pane, #wrong-body, #pdf-pages .textLayer, #view-listen .tr-lines, #view-listen .pod-info, #flyout .zh-pass, #flyout .zh-q, #flyout .essay-card, #view-home, #view-space, #view-lessons, #view-read, #v7-run, #ws-run, #ws-drawer, #quote-sheet';
// 蓋在頁面上面的畫面（背單字、完整詞條、名言由來）：跳去看完整解釋時要先收起來
const OVERLAYS = '#v7-run, #ws-run:not(.hidden), #ws-drawer.open, #quote-sheet';
const pop = () => $('#pop');
let timer = null;
let start = null;
let suppressClick = false;
let pressedWord = null;

// 寫考卷時（還沒交卷）不給任何翻譯或查字提示，跟真的考試一樣；交卷後才開放
function examLocked(el) {
  if (el.closest('#view-exam') && state.cur && !state.cur.submitted) return true;
  // 單字測驗、背單字：還沒作答前不給翻譯（不然等於直接看答案），答完才開放
  if (el.closest('#ws-run')?.querySelector('.ws-run-foot [data-wsr="reveal"]')) return true;
  const ov = el.closest('#v7-run');
  return !!(ov && ov.querySelector('.v7-q') && !ov.querySelector('[data-v7="next"]'));
}
function inArea(el) {
  return el && el.closest && el.closest(AREAS) && !el.closest('#pop, button, input, textarea, select') && !examLocked(el);
}
// 反白翻譯：App 裡每個地方都可以（輸入框、選單除外）
function inSelectArea(el) {
  return el && el.closest && !el.closest('#pop, input, textarea, select, .nav') && !examLocked(el);
}

function wordAt(x, y) {
  const r = document.caretRangeFromPoint?.(x, y);
  if (!r || r.startContainer.nodeType !== 3) return null;
  const node = r.startContainer;
  const t = node.textContent;
  const isW = (c) => /[A-Za-z'’-]/.test(c || '');
  let a = r.startOffset;
  let b = r.startOffset;
  while (a > 0 && isW(t[a - 1])) a--;
  while (b < t.length && isW(t[b])) b++;
  const w = t.slice(a, b).replace(/^['’-]+|['’-]+$/g, '');
  if (w.length < 2) return null;
  // 讓使用者看到選到哪個字
  try {
    const range = document.createRange();
    range.setStart(node, a);
    range.setEnd(node, b);
    const sel = getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
  } catch {}
  return w;
}

// 手機、平板：翻譯框不跟著文字，固定貼在螢幕上緣或下緣（離反白的地方遠的那一邊），
// 才不會蓋住反白的字和拖曳的把手；框開著時再調整反白，框留在原地只更新內容
const COARSE = matchMedia('(pointer: coarse)').matches;
let selRect = null;
let dockSide = null;
function place(x, y) {
  const p = pop();
  if (COARSE) {
    if (p.classList.contains('hidden') || !dockSide) {
      const mid = selRect ? (selRect.top + selRect.bottom) / 2 : y;
      dockSide = mid > innerHeight * 0.5 ? 'top' : 'bottom';
    }
    p.classList.remove('hidden');
    p.classList.add('docked');
    p.dataset.dock = dockSide;
    p.style.left = '';
    p.style.top = '';
    return;
  }
  p.classList.remove('hidden');
  const W = p.offsetWidth;
  const H = p.offsetHeight;
  const left = Math.min(Math.max(8, x - W / 2), innerWidth - W - 8);
  const top = y + 18 + H > innerHeight ? Math.max(8, y - H - 14) : y + 18;
  p.style.left = `${left}px`;
  p.style.top = `${top}px`;
}

function close() {
  pop().classList.add('hidden');
  dockSide = null;
}

function zhLines(d) {
  const g = d?.zh?.google || [];
  if (g.length) return g.slice(0, 3).map((x) => `<div class="pzh"><span class="ppos">${esc(x.pos)}</span>${esc(x.terms.slice(0, 5).join('、'))}</div>`).join('');
  const y = d?.zh?.yahoo || [];
  if (y.length) return y.slice(0, 3).map((x) => `<div class="pzh"><span class="ppos">${esc(x.pos)}</span>${esc(x.meanings.slice(0, 3).join('；'))}</div>`).join('');
  const c = d?.cambridge?.[0]?.senses?.[0]?.zh;
  if (c) return `<div class="pzh">${esc(c)}</div>`;
  return d?.zh?.short ? `<div class="pzh">${esc(d.zh.short)}</div>` : '';
}

function offLines(o) {
  if (!o?.zh?.length) return '';
  return o.zh.slice(0, 3).map((x) => `<div class="pzh">${x.pos ? `<span class="ppos">${esc(x.pos)}</span>` : ''}${esc(x.text.replace(/,\s*/g, '、'))}</div>`).join('');
}

function card(word, w, off, d, loading) {
  const ox = d?.oxford?.[0];
  let phon = Object.entries({ ...(ox?.phon || {}), ...(d?.cambridge?.[0]?.ipa || {}) }).slice(0, 2).map(([k, v]) => `${k} ${esc(v)}`).join('　');
  if (!phon && off?.phon) phon = `/${esc(off.phon)}/`;
  const senses = (ox?.senses || []).slice(0, 2);
  const inBook = !!state.vocab?.[w]?.custom;
  const isPh = /\s/.test(w);
  const from = off?.from && off.word !== w ? `<p class="muted" style="font-size:12px;margin:2px 0 6px">${off.from.kind === '片語' ? `裡面的片語：<b>${esc(off.word)}</b>` : off.from.kind === '寫法' ? `字典寫法：<b>${esc(off.word)}</b>` : `原形：<b>${esc(off.word)}</b>（${esc(off.from.kind)}）`}</p>` : '';
  const zh = zhLines(d) || offLines(off);
  return `<div class="pw"><b>${esc(word)}</b><button class="icon-btn" data-say="${esc(word)}" aria-label="聽發音">${icon('speaker')}</button><span class="pph">${phon}</span></div>
    ${from}${zh || (loading ? '' : '<p class="muted">沒有找到中文意思。</p>')}
    ${slangHtml(esc, w, off?.word)}
    ${senses
      .map(
        (s) => `<div class="pdef">${s.patterns?.[0] ? `<b>${esc(s.patterns[0])}</b><br>` : ''}<span class="en">${esc(s.def)}</span>${s.def_zh ? `<br>${esc(s.def_zh)}` : ''}
        ${s.examples?.[0] ? `<div class="pex">${esc(s.examples[0])} ${sayBtn(s.examples[0])}${s.examples_zh?.[0] ? `<span>${esc(s.examples_zh[0])}</span>` : ''}</div>` : ''}</div>`
      )
      .join('')}
    ${loading ? `<p class="muted" style="font-size:12px">${zh ? '正在找例句…' : '查字典中…'}</p>` : ''}
    <div class="pact"><button class="btn sm ${inBook ? '' : 'accent'}" data-addword="${esc(w)}" ${inBook ? 'disabled' : ''}>${inBook ? (isPh ? '已在片語本' : '已在單字本') : isPh ? '加入片語本' : '加入單字本'}</button>
      <button class="btn sm" data-openword="${esc(w)}">看完整解釋</button></div>`;
}

let popSeq = 0;
export async function showWord(word, x, y, off) {
  const w = word.toLowerCase().trim();
  const p = pop();
  const seq = ++popSeq;
  // 先用內建字典（瞬間），再補上牛津的例句
  if (off === undefined) {
    try {
      off = await ctx.api.lookupOffline?.(w);
    } catch {}
  }
  const cached = state.words.dict[w];
  p.innerHTML = card(word, w, off, cached, !cached);
  place(x, y);
  if (cached) return;
  let d;
  try {
    d = state.words.dict[w] = await ctx.api.lookupWord(w);
  } catch (e) {
    if (seq !== popSeq || p.classList.contains('hidden')) return;
    p.innerHTML = off ? card(word, w, off, null, false) : `<div class="pw"><b>${esc(word)}</b></div><p class="muted">${esc(errMsg(e))}</p>`;
    return place(x, y);
  }
  if (seq !== popSeq || p.classList.contains('hidden')) return;
  p.innerHTML = card(word, w, off || d.offline, d, false);
  place(x, y);
}

let sentSeq = 0;
export async function showSentence(text, x, y) {
  const p = pop();
  const t = text.replace(/\s+/g, ' ').trim().slice(0, 1500);
  // 翻譯跟片語字典同時開始查（以前是先查完片語才開始翻，片語要等兩次網路）
  const seq = ++sentSeq;
  const trP = ctx.api.translateText(t);
  trP.catch(() => {});
  p.innerHTML = `<div class="orig">${esc(t)}</div><div class="tr muted">翻譯中…</div>`;
  place(x, y);
  // 反白的是片語（2～5 個字）→ 片語字典有收就顯示片語解釋
  const bare = t.replace(/^[^A-Za-z]+|[^A-Za-z]+$/g, '');
  if (/^[A-Za-z'-]+( [A-Za-z'-]+){1,4}$/.test(bare)) {
    try {
      const off = await ctx.api.lookupOffline?.(bare);
      if (seq !== sentSeq) return;
      if (off?.kind === 'phrase') return showWord(bare, x, y, off);
    } catch {}
  }
  try {
    const zh = await trP;
    if (seq !== sentSeq || p.classList.contains('hidden')) return;
    p.innerHTML = `<div class="orig">${esc(t)}</div><div class="tr">${esc(zh) || '沒有翻譯結果'}</div>
      <div class="pact"><button class="btn sm" data-say="${esc(t)}"><span class="ic">${icon('speaker')}</span>聽英文</button></div><div class="phint">機器翻譯，僅供參考</div>`;
  } catch (e) {
    if (seq !== sentSeq || p.classList.contains('hidden')) return;
    // 沒網路：先找 App 裡翻好的同一句，再不然列出每個字的意思（字典已下載就查得到）
    let html = '';
    try {
      const k = await ctx.api.offlineSentence?.(t);
      if (k) html = k.exact ? `<div class="tr">${esc(k.zh)}</div>` : `<div class="tr">${esc(k.zh)}</div><div class="phint">這是整句的翻譯：${esc(k.en)}</div>`;
    } catch {}
    if (!html) {
      const ws = [...new Set((t.match(/[A-Za-z][A-Za-z'-]*/g) || []).map((w) => w.replace(/'s$/i, '')))].slice(0, 25);
      let g = {};
      try { g = (await ctx.api.offlineGloss?.(ws)) || {}; } catch {}
      const rows = ws.filter((w) => g[w]).map((w) => `<div class="gl-row"><b>${esc(w)}</b> ${esc(g[w])}</div>`).join('');
      html = `<div class="tr muted">${esc(errMsg(e))}</div>${rows ? `<div class="phint">沒網路沒辦法整句翻譯，先看每個字的意思：</div><div class="gl-list">${rows}</div>` : ''}`;
    }
    if (seq !== sentSeq || p.classList.contains('hidden')) return;
    p.innerHTML = `<div class="orig">${esc(t)}</div>${html}<div class="pact"><button class="btn sm" data-say="${esc(t)}"><span class="ic">${icon('speaker')}</span>聽英文</button></div>`;
  }
  place(x, y);
}

// 按住不放
document.addEventListener('pointerdown', (e) => {
  // 觸控螢幕：長按交給 iPhone／平板自己的反白（兩個一起搶會選不起來），反白停下來後再查字、翻譯
  if (COARSE || !inArea(e.target) || e.button > 0) return;
  start = { x: e.clientX, y: e.clientY };
  clearTimeout(timer);
  timer = setTimeout(() => {
    const w = wordAt(start.x, start.y);
    if (!w) return;
    suppressClick = true;
    pressedWord = w;
    showWord(w, start.x, start.y);
  }, 480);
});
document.addEventListener('pointermove', (e) => {
  if (start && Math.hypot(e.clientX - start.x, e.clientY - start.y) > 8) clearTimeout(timer);
});
document.addEventListener('pointerup', () => clearTimeout(timer));
document.addEventListener('pointercancel', () => clearTimeout(timer));
// 長按後放開，不要觸發按鈕（例如練習時的選項）
document.addEventListener(
  'click',
  (e) => {
    if (!suppressClick) return;
    suppressClick = false;
    if (!e.target.closest('#pop')) {
      e.stopPropagation();
      e.preventDefault();
    }
  },
  true
);
document.addEventListener('contextmenu', (e) => {
  if (inArea(e.target)) e.preventDefault();
});

// 反白：用手指左鍵拖曳選取一段英文 → 放開後跳出翻譯
// （先按住不放再拖曳也可以：拖出的範圍比原本那個字長，就改成翻譯整段）
let lastSel = '';
function handleSelection(target, cx, cy, word) {
  const sel = getSelection();
  const text = sel.toString().replace(/\s+/g, ' ').trim();
  if (!text || !/[A-Za-z]/.test(text) || text.length > 1500) return (lastSel = '');
  const node = sel.anchorNode?.nodeType === 3 ? sel.anchorNode.parentElement : sel.anchorNode;
  if (!inSelectArea(node) && !inSelectArea(target)) return;
  if (word && text.toLowerCase() === word.toLowerCase()) return; // 只是按住查字
  if (text === lastSel && !pop().classList.contains('hidden')) return;
  lastSel = text;
  let x = cx;
  let y = cy;
  selRect = null;
  try {
    const r = sel.getRangeAt(0).getBoundingClientRect();
    if (r.width) (x = r.left + r.width / 2), (y = r.bottom), (selRect = r);
  } catch {}
  if (/^[A-Za-z'’-]+$/.test(text)) showWord(text, x, y);
  else showSentence(text, x, y);
}
document.addEventListener('mouseup', (e) => {
  if (COARSE || e.button !== 0 || e.target.closest?.('#pop')) return;
  const word = pressedWord;
  pressedWord = null;
  setTimeout(() => handleSelection(e.target, e.clientX, e.clientY, word), 10);
});
// 手機：拖動選取範圍的把手時不會有「放開手指」，所以改成選取範圍停下來 0.8 秒後才翻譯（每次改變選取都會重新翻）
if (COARSE) {
  let selT = null;
  let selChangedAt = 0;
  let preT = null;
  let closeT = null;
  let touching = false;
  let inPop = 0;
  document.addEventListener('touchstart', (e) => { touching = true; if (e.target.closest?.('#pop')) inPop = Date.now(); }, { passive: true, capture: true });
  const up = () => { touching = false; };
  document.addEventListener('touchend', up, { passive: true, capture: true });
  document.addEventListener('touchcancel', up, { passive: true, capture: true });
  document.addEventListener('selectionchange', () => {
    clearTimeout(selT);
    const sel0 = getSelection();
    // 反白消失了（點了別的地方）才關掉翻譯框；剛點翻譯框裡的按鈕不算
    if (!sel0.rangeCount || sel0.isCollapsed) {
      clearTimeout(closeT);
      closeT = setTimeout(() => {
        const s2 = getSelection();
        if ((!s2.rangeCount || s2.isCollapsed) && Date.now() - inPop > 1500) (close(), (lastSel = ''));
      }, 350);
      return;
    }
    clearTimeout(closeT);
    selChangedAt = Date.now();
    const fire = () => {
      // 手指還在螢幕上（正在拉把手）：等放開。但 iPhone 拉反白把手時常常收不到「放開」，反白 1 秒沒再變就直接翻整段
      if (touching && Date.now() - selChangedAt < 1000) return (selT = setTimeout(fire, 150));
      const sel = getSelection();
      if (!sel.rangeCount || sel.isCollapsed) return;
      const n = sel.anchorNode?.nodeType === 3 ? sel.anchorNode.parentElement : sel.anchorNode;
      if (!n || n.closest?.('#pop, input, textarea')) return;
      handleSelection(n, innerWidth / 2, innerHeight / 3, null);
    };
    // 選取停 0.2 秒就先在背景開始翻（還不顯示），0.45 秒沒再動才跳出翻譯框；這時翻譯多半已經回來了
    clearTimeout(preT);
    preT = setTimeout(() => {
      const t = getSelection().toString().replace(/\s+/g, ' ').trim();
      if (t.includes(' ') && /[A-Za-z]/.test(t) && t.length <= 1500) ctx.api.translateText(t.slice(0, 1500)).catch(() => {});
    }, 200);
    selT = setTimeout(fire, 450);
  });
}
// 鍵盤選取（Shift＋方向鍵）後按 Enter 也可以翻譯
document.addEventListener('keydown', (e) => {
  if (e.key !== 'Enter' || e.target.closest?.('input, textarea')) return;
  if (state.cur && !state.cur.submitted && !document.querySelector('#view-exam').classList.contains('hidden')) return;
  const text = getSelection().toString().trim();
  if (text && /[A-Za-z]/.test(text) && /\s/.test(text)) showSentence(text, innerWidth / 2, innerHeight / 3);
});

// 關閉與按鈕
document.addEventListener('mousedown', (e) => {
  if (COARSE) return; // 觸控螢幕：反白消失時才關（見上面 selectionchange），碰一下螢幕調整反白不會關掉再跳出來
  if (!e.target.closest('#pop') && !pop().classList.contains('hidden')) (close(), (lastSel = ''));
});
document.addEventListener('keydown', (e) => e.key === 'Escape' && close());
$('#pop').addEventListener('click', async (e) => {
  const say = e.target.closest('[data-say]');
  if (say) return speak(say.dataset.say);
  const add = e.target.closest('[data-addword]');
  if (add) {
    const w = add.dataset.addword;
    state.vocab[w] = await ctx.api.addCustomWord(w);
    add.textContent = '已加入單字本';
    add.disabled = true;
    add.classList.remove('accent');
    return;
  }
  const open = e.target.closest('[data-openword]');
  if (open) {
    const w = open.dataset.openword;
    // 記住現在在哪裡（哪一頁、捲到哪、上面有沒有開著單字測驗），看完解釋可以按「回到剛才的頁面」回來
    const ov = [...document.querySelectorAll(OVERLAYS)].filter((el) => getComputedStyle(el).display !== 'none');
    const back = { ov: ov.map((el) => [el, el.scrollTop]), lock: ['v7-open', 'qs-lock'].filter((c) => document.body.classList.contains(c)), scrolls: [...document.querySelectorAll('main, .main, .page, .view:not(.hidden)')].map((el) => [el, el.scrollTop]), win: window.scrollY };
    navPush();
    ov.forEach((el) => (el.style.display = 'none'));
    document.body.classList.remove(...back.lock);
    Object.assign(state.words, { selected: w, adhoc: true, tab: /\s/.test(w) ? 'phrase' : 'word', query: '', dictHits: [], flash: null });
    close();
    document.querySelector('.nav [data-tab=words]').click();
    showReturn(back);
  }
});

// 從反白翻譯跳去看完整解釋後，畫面上的「← 回到剛才的頁面」按鈕
function showReturn(back) {
  document.querySelector('#ret-fab')?.remove();
  const b = document.createElement('button');
  b.id = 'ret-fab';
  b.className = 'ret-fab';
  b.textContent = '← 回到剛才的頁面';
  document.body.appendChild(b);
  const show = () => {
    back.ov.forEach(([el, top]) => ((el.style.display = ''), (el.scrollTop = top)));
    document.body.classList.add(...back.lock);
  };
  const done = () => {
    b.remove();
    document.removeEventListener('click', onNav, true);
  };
  // 自己點了別的頁面：就不用回去了
  const onNav = (e) => { if (e.isTrusted && e.target.closest('.nav [data-tab]')) { done(); show(); } };
  setTimeout(() => document.addEventListener('click', onNav, true), 0);
  b.addEventListener('click', async () => {
    done();
    await navBack();
    show();
    setTimeout(() => {
      back.scrolls.forEach(([el, t]) => el.isConnected && (el.scrollTop = t));
      window.scrollTo(0, back.win);
    }, 60);
  });
}
