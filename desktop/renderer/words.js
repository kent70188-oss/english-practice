// 單字／片語：左邊列表（分單字、片語兩頁），右邊像字典一樣的詞條（內建離線字典立即顯示＋牛津用法）
import { titleTabs } from './titletabs.js';
import { sayBtn, ctx, state, $, esc, icon, speak, errMsg, paperLabel, navPush, navBack, nav } from './ui.js';
import { occurrences, scan, missing, scannable, scanAll } from './corpus.js';
import { slangHtml } from './slang_warn.js';
import { startWords, wsRichHtml } from './wordspace.js';

const key = (w) => w.toLowerCase().trim();
const W = () => state.words;

function vocabList() {
  const map = new Map();
  const add = (word, it, other) => {
    const k = key(word);
    if (!k || k.length > 50 || k.split(/\s+/).length > 5) return;
    const v = map.get(k) || { word: word.trim(), wrong: 0, confused: new Set(), seen: [], papers: new Map() };
    v.wrong += it.wrongCount || 1;
    if (it.paperId) v.papers.set(it.paperId, paperLabel(it));
    if (other) v.confused.add(other.trim());
    if (it.stem && v.seen.length < 3 && !v.seen.some((s) => s.stem === it.stem)) v.seen.push({ stem: it.stem, src: `${paperLabel(it)} 第 ${it.q} 題`, paperId: it.paperId, q: it.q });
    map.set(k, v);
  };
  for (const it of Object.values(state.book || {})) {
    if (!it.words?.length || !it.options) continue;
    const ans = it.options[it.answer];
    const mine = it.mine && it.options[it.mine];
    if (ans) add(ans, it, mine);
    if (mine) add(mine, it, ans);
  }
  // 單字本只放自己按「加入單字本」的字和片語；錯題裡的資訊（錯幾次、跟哪個字搞混）有的話一起顯示
  const out = [];
  for (const [w, st] of Object.entries(state.vocab || {})) {
    if (!st.custom) continue;
    out.push(Object.assign(map.get(w) || { word: w, wrong: 0, confused: new Set(), seen: [], papers: new Map() }, { custom: true }));
  }
  for (const v of out) {
    v.occ = occOf(v);
    for (const o of v.occ) if (!v.papers.has(o.paperId)) v.papers.set(o.paperId, o.label);
  }
  return out.sort((a, b) => b.wrong - a.wrong || a.word.localeCompare(b.word));
}
const isPhrase = (w) => /\s/.test(key(w));
// 字形變化：內建字典查到的（went、children）＋規則變化
const IRREG_E = /e$/;
export function formsOf(t) {
  const off = state.words.off?.[t]?.entry;
  const f = new Set(off?.forms ? Object.values(off.forms).map((x) => String(x).toLowerCase()) : []);
  if (/^[a-z]+$/.test(t) && t.length > 2) {
    f.add(t + 's');
    f.add(t + 'es');
    if (IRREG_E.test(t)) (f.add(t + 'd'), f.add(t.slice(0, -1) + 'ing'));
    else (f.add(t + 'ed'), f.add(t + 'ing'));
    if (/y$/.test(t)) (f.add(t.slice(0, -1) + 'ies'), f.add(t.slice(0, -1) + 'ied'));
  }
  return [...f];
}
// 這個字在所有考卷（題庫索引）裡出現的地方
const occOf = (v) => occurrences(v.word, formsOf);
const known = () => false; // 「已背熟」功能拿掉了（使用者要求），單字本只有自己加的字，不用的直接移除
const OFF = () => (W().off ||= {});
const glossOf = (w) => {
  const off = OFF()[key(w)];
  if (off?.gloss) return off.gloss;
  const d = W().dict[key(w)];
  const g = d?.zh?.google?.[0];
  if (g) return g.terms.slice(0, 3).join('、');
  const y = d?.zh?.yahoo?.[0];
  if (y) return y.meanings[0];
  return d?.cambridge?.[0]?.senses?.[0]?.zh || d?.zh?.short || d?.oxford?.[0]?.senses?.[0]?.def_zh || '';
};

const RECENT_KEY = 'dict-recent';
function recent() {
  try {
    return JSON.parse(localStorage.getItem(RECENT_KEY) || '[]');
  } catch {
    return [];
  }
}
function remember(word, gloss) {
  try {
    const r = recent().filter((x) => x.word !== word);
    r.unshift({ word, gloss });
    localStorage.setItem(RECENT_KEY, JSON.stringify(r.slice(0, 30)));
  } catch {}
}

export function renderWords(opts = {}) {
  const w = W();
  w.tab ||= 'word';
  w.paper ||= 'all';
  const all = vocabList();
  const nWord = all.filter((v) => !isPhrase(v.word)).length;
  const dict = w.tab === 'dict';
  const tabList = dict ? [] : all.filter((v) => isPhrase(v.word) === (w.tab === 'phrase'));
  // 哪一回：這些字出現在哪些考卷
  const papers = new Map();
  for (const v of tabList) for (const [id, label] of v.papers || []) papers.set(id, { label, n: (papers.get(id)?.n || 0) + 1 });
  if (w.paper !== 'all' && !papers.has(w.paper)) w.paper = 'all';
  const list = tabList.filter((v) => w.paper === 'all' || v.papers?.has(w.paper));
  const label = dict ? '字' : w.tab === 'phrase' ? '片語' : '單字';
  if (w.flash && !dict) return renderFlash(list);
  if (dict) {
    if (!w.selected || !w.adhoc) w.selected = null;
  } else if (w.selected && !w.adhoc && !list.some((v) => key(v.word) === w.selected)) {
    w.selected = null;
    w.adhoc = false;
  } else if (!w.selected && !matchMedia('(max-width: 760px)').matches) {
    // 電腦寬度左右兩欄：右邊先顯示第一個字；手機只有一欄，先看清單，點了才打開
    w.selected = list[0] ? key(list[0].word) : null;
    w.adhoc = false;
  }
  const q = w.query.trim().toLowerCase();
  const shown = list.filter((v) => (!q || key(v.word).includes(q) || glossOf(v.word).includes(q)) && (!w.hideKnown || !known(v.word)));
  const cur = w.selected ? list.find((v) => key(v.word) === w.selected) || all.find((v) => key(v.word) === w.selected) || { word: w.selected, wrong: 0, confused: new Set(), seen: [], papers: new Map(), adhoc: true } : null;
  const dictHits = (w.dictHits || []).filter((h) => !list.some((v) => key(v.word) === h.word));
  const empty = w.tab === 'phrase'
    ? '<div class="wl-empty">錯題裡的片語會收在這裡。<br>也可以在上面輸入英文或中文，查內建的 2.5 萬個片語。</div>'
    : '<div class="wl-empty">寫錯單字題時，正確答案和你選的字會收在這裡。</div>';
  const hitBtn = (h) => `<button class="witem" role="option" data-word="${esc(h.word)}" data-adhoc="1" aria-selected="${h.word === w.selected}"><span class="wtext"><span class="w">${esc(h.word)}</span><span class="g">${esc(h.gloss || '')}</span></span><span class="n">${h.from ? `${esc(h.from)} 的原形` : h.kind === 'phrase' ? '片語' : ''}</span></button>`;
  let listHtml;
  if (dict) {
    const rec = recent();
    listHtml = q
      ? dictHits.length ? dictHits.map(hitBtn).join('') : `<div class="wl-empty">${w.searching ? '查詢中…' : `字典裡找不到「${esc(w.query)}」。`}</div>`
      : rec.length ? `<div class="wl-sub">最近查過</div>${rec.map(hitBtn).join('')}` : '<div class="wl-empty">在上面輸入英文或中文，就能查內建字典（約 3.7 萬個單字、2.5 萬個片語，不用網路）。<br><br>輸入英文會找開頭相同的字，例如 acc；輸入中文會找意思相近的字，例如「蘋果」。</div>';
  } else {
    listHtml = `${shown.map(itemHtml).join('') || (q ? '' : empty)}
        ${dictHits.length ? `<div class="wl-sub">內建字典裡的${label}</div>${dictHits.map(hitBtn).join('')}` : ''}
        ${q && !shown.length && !dictHits.length ? `<div class="wl-empty">找不到「${esc(w.query)}」。</div>` : ''}`;
  }
  const paperSel = !dict && papers.size
    ? `<label class="paper-pick"><span>出現在</span><select id="word-paper" aria-label="出現在哪一回考卷"><option value="all">全部考卷（${tabList.length}）</option>${[...papers.entries()]
        .sort((a, b) => a[1].label.localeCompare(b[1].label, 'zh-Hant'))
        .map(([id, v]) => `<option value="${esc(id)}" ${w.paper === id ? 'selected' : ''}>${esc(v.label)}（${v.n}）</option>`)
        .join('')}</select></label>`
    : '';
  const toolsHtml = dict ? '' : `<span>${list.length} 個${label}</span><span class="spacer"></span>`;
  // 打字搜尋時只更新列表，不重畫輸入框（重畫會讓中文輸入法多打出一個字）
  if (opts.listOnly && $('#word-q') && $('#wl-list')) {
    $('#wl-list').innerHTML = listHtml;
    if ($('#wl-tools')) $('#wl-tools').innerHTML = toolsHtml;
    return;
  }
  $('#words-body').innerHTML = `<div style="display:flex;flex:1;min-width:0;height:100%">
    <div class="wl">
      <div class="wl-head">${titleTabs(dict ? 'dict' : 'words')}
        ${dict ? '' : `<div class="seg" role="tablist" aria-label="單字或片語">
          <button role="tab" data-tab="word" aria-selected="${w.tab === 'word'}">單字<span class="count">${nWord}</span></button>
          <button role="tab" data-tab="phrase" aria-selected="${w.tab === 'phrase'}">片語<span class="count">${all.length - nWord}</span></button>
        </div>`}
        <label class="search"><span class="ic">${icon('search')}</span><input id="word-q" placeholder="${dict ? '輸入英文或中文查字典' : w.tab === 'phrase' ? '查片語：英文或中文' : '搜尋單字或中文'}" value="${esc(w.query)}" aria-label="搜尋${label}" /></label>
        ${paperSel}${dict ? '' : scanStatusHtml()}</div>
      ${dict ? '' : `<div class="wl-tools" id="wl-tools">${toolsHtml}</div>`}
      <div class="wl-list" id="wl-list" role="listbox" aria-label="${label}列表">${listHtml}</div>
      ${dict || !list.length ? '' : `<div class="wl-foot"><button class="btn accent big" data-act="flash">背這些${label}</button></div>`}
    </div>
    <div class="splitter" id="splitter" role="separator" aria-orientation="vertical" aria-label="拖動調整寬度" tabindex="0"></div>
    <div class="entry" id="entry">${cur ? entryHtml(cur) : `<div class="entry-inner"><div class="empty"><b>${dict ? '字典' : `還沒有${label}`}</b>${dict ? '在左邊輸入要查的英文字或中文。查到的字可以按「加入單字本」收進來背。' : w.tab === 'phrase' ? '在左上角輸入英文或中文，就能查內建片語字典。' : '在「錯題」裡按住一個英文字，也可以把它加進來。'}</div></div>`}</div>
  </div>`;
  if (cur) addRich($('#entry'), cur);
  const sel = $('#word-paper');
  if (sel) sel.onchange = () => {
    navPush();
    w.paper = sel.value;
    w.selected = null;
    renderWords();
  };
  initSplitter();
  const inp = $('#word-q');
  let composing = false;
  const onType = () => {
    w.query = inp.value;
    renderWords({ listOnly: true });
    searchDict(w.query);
  };
  inp.addEventListener('compositionstart', () => (composing = true));
  inp.addEventListener('compositionend', () => ((composing = false), onType()));
  inp.addEventListener('input', (e) => {
    if (composing || e.isComposing) return; // 中文輸入法選字中，先不要更新
    onType();
  });
  if (cur) ensureDict(cur.word);
  loadGloss(list);
  prefetch(list);
}

// 這個字出現在哪幾回考卷（不算 7000 單字測驗這種練習）
const examPapers = (v) => [...(v.papers?.entries() || [])].filter(([id]) => id !== 'v7000').map(([, l]) => l);
function itemHtml(v) {
  const w = W();
  return `<button class="witem ${known(v.word) ? 'known' : ''}" role="option" data-word="${esc(key(v.word))}" aria-selected="${key(v.word) === w.selected}">
    <span class="wtext"><span class="w">${esc(v.word)}</span><span class="g">${esc(glossOf(v.word)) || '&nbsp;'}</span></span><span class="n" title="${esc(examPapers(v).join('、'))}">${examPapers(v).length ? `出現在 ${esc(examPapers(v)[0])}${examPapers(v).length > 1 ? `<br>等 ${examPapers(v).length} 回考卷` : ''}` : '考卷沒出現過'}</span></button>`;
}

// 搜尋內建字典（片語頁查片語；單字頁查單字），不需網路
let searchTimer;
function searchDict(q) {
  clearTimeout(searchTimer);
  const w = W();
  q = (q || '').trim();
  if (q.length < (w.tab === 'dict' ? 1 : 2)) {
    if (w.dictHits?.length) (w.dictHits = []), renderWordsKeepFocus();
    return;
  }
  if (w.tab === 'dict' && !w.dictHits?.length) w.searching = true;
  searchTimer = setTimeout(async () => {
    let hits = [];
    try {
      if (w.tab === 'dict') hits = await ctx.api.searchWords(q);
      else if (w.tab === 'phrase') hits = await ctx.api.searchPhrases(q);
      else if (/^[a-z]/i.test(q)) {
        const d = await ctx.api.lookupOffline(q);
        if (d && !/\s/.test(d.word)) hits = [{ word: d.word, gloss: glossFromOffline(d) }];
      }
    } catch {}
    if (w.query.trim() !== q) return;
    w.searching = false;
    w.dictHits = hits.slice(0, w.tab === 'dict' ? 60 : 40);
    renderWordsKeepFocus();
  }, 220);
}
function renderWordsKeepFocus() {
  renderWords({ listOnly: true });
}

function glossFromOffline(d) {
  const t = d?.zh?.[0]?.text || '';
  return t.split(/[;；,，]/).map((x) => x.trim()).filter(Boolean).slice(0, 2).join('、');
}

// 內建字典的中文意思（瞬間完成），讓左邊列表馬上有中文
async function loadGloss(list) {
  const need = list.map((v) => key(v.word)).filter((k) => !(k in OFF()));
  if (!need.length || !ctx.api.offlineGloss) return;
  for (const k of need) OFF()[k] ||= { gloss: '' };
  try {
    const g = await ctx.api.offlineGloss(need);
    for (const [k, v] of Object.entries(g || {})) {
      OFF()[k].gloss = v;
      const el = document.querySelector(`.witem[data-word="${CSS.escape(k)}"] .g`);
      if (el && v) el.textContent = v;
    }
  } catch {}
}

// ---------- 詞條 ----------
function entryHtml(v) {
  const w = W();
  const d = w.dict[key(v.word)];
  const ox = d?.oxford || [];
  const cam = d?.cambridge || [];
  const phon = {};
  for (const e of ox) Object.assign(phon, e.phon || {});
  for (const c of cam) for (const [k, val] of Object.entries(c.ipa || {})) phon[k] ||= val;
  const limit = (arr, n) => (w.showAll ? arr : arr.slice(0, n));
  const off = OFF()[key(v.word)]?.entry || d?.offline;
  if (off?.phon && !Object.keys(phon).length) phon[''] = `/${off.phon}/`;
  const offZh = off?.zh?.length ? off.zh.map((x) => `<div class="pos-block">${x.pos ? `<span class="pos">${esc(x.pos)}</span>` : ''}<div class="zh-def">${esc(x.text.replace(/,\s*/g, '、'))}</div></div>`).join('') : '';
  const extra = offlineExtra(off, v);
  let body;
  if (!d && offZh) body = `<div class="section-title" style="border:0;padding-top:0;margin-top:0">中文意思</div>${offZh}${extra}${w.loading === key(v.word) ? '<p class="muted" style="font-size:13px">正在從牛津字典找用法和例句…</p>' : w.error?.[key(v.word)] ? '<p class="muted" style="font-size:13px">沒有網路，先顯示內建字典的內容。</p>' : ''}`;
  else if (!d && w.loading === key(v.word)) body = '<p class="muted">正在查字典…</p>';
  else if (!d) body = `<p class="muted">${esc(w.error?.[key(v.word)] || '還沒有字典資料。')}</p><button class="btn" data-act="retry">重新查詢</button>`;
  else {
    const g = d.zh?.google || [];
    const y = d.zh?.yahoo || [];
    let zh = '';
    if (isPhrase(v.word) && offZh) zh = offZh + (g.length ? `<div class="pos-block" style="margin-top:-6px"><span class="muted" style="font-size:13px">Google 翻譯：${esc(g.map((x) => x.terms.slice(0, 3).join('、')).join('；'))}</span></div>` : '');
    else if (g.length) zh = g.map((x) => `<div class="pos-block"><span class="pos">${esc(x.pos)}</span><div class="zh-def">${esc(x.terms.join('、'))}</div></div>`).join('');
    else if (y.length) zh = y.map((x) => `<div class="pos-block"><span class="pos">${esc(x.pos)}</span><ol class="senses">${x.meanings.map((m) => `<li><div class="zh-def">${esc(m)}</div></li>`).join('')}</ol></div>`).join('');
    else if (cam.length) zh = cam.map((c) => `<div class="pos-block"><span class="pos">${esc(c.pos)}</span><ol class="senses">${limit(c.senses, 3).map((x) => `<li><div class="zh-def">${esc(x.zh || x.def)}</div>${x.examples?.length ? `<ul class="exs">${x.examples.map((e) => `<li>${esc(e.en)} ${sayBtn(e.en)}<span class="zh">${esc(e.zh)}</span></li>`).join('')}</ul>` : ''}</li>`).join('')}</ol></div>`).join('');
    else if (offZh) zh = offZh;
    else if (d.zh?.short) zh = `<div class="zh-def">${esc(d.zh.short)}</div>`;
    if (offZh && zh !== offZh) zh += `<details class="off-more"><summary>內建字典的解釋</summary>${offZh}</details>`;
    if (!isPhrase(v.word) && g.length && y.length) zh += `<div class="pos-block" style="margin-top:-6px"><span class="muted" style="font-size:13px">Yahoo 字典：${esc(y.slice(0, 3).map((x) => `${x.pos} ${x.meanings.slice(0, 2).join('；')}`).join('　'))}</span></div>`;
    const usage = ox
      .map(
        (e) => `<div class="pos-block"><span class="pos">${esc(e.pos)}</span><ol class="senses">${limit(e.senses, 4)
          .map(
            (s) => `<li>${s.grammar || s.label ? `<span class="gram">${esc([s.grammar, s.label].filter(Boolean).join(' '))}</span>` : ''}${s.patterns?.map((p) => `<span class="pattern">${esc(p)}</span>`).join('') || ''}
            <div class="zh-def" style="font-size:16px">${esc(s.def_zh || s.def)}</div>${s.def_zh ? `<div class="en-def">${esc(s.def)}</div>` : ''}
            ${s.examples?.length ? `<ul class="exs">${s.examples.slice(0, 2).map((x, i) => `<li>${esc(x)} ${sayBtn(x)}${s.examples_zh?.[i] ? `<span class="zh">${esc(s.examples_zh[i])}</span>` : ''}</li>`).join('')}</ul>` : ''}</li>`
          )
          .join('')}</ol></div>`
      )
      .join('');
    const total = ox.reduce((n, e) => n + e.senses.length, 0);
    body = `${zh ? `<div class="section-title" style="border:0;padding-top:0;margin-top:0">中文意思</div>${zh}` : ''}${extra}
      ${usage ? `<div class="section-title">用法和例句（牛津字典，附中文翻譯）</div>${usage}` : ''}
      ${openDictHtml(d)}
      ${total > 4 ? `<button class="more-btn" data-act="more">${w.showAll ? '只看主要解釋' : `顯示全部 ${total} 個解釋`}</button>` : ''}`;
  }
  const wikLink = `<a href="#" data-open="https://en.wiktionary.org/wiki/${encodeURIComponent(key(v.word).replace(/ /g, '_'))}">維基詞典</a>`;
  const links = [`<a href="#" data-open="${esc(d?.links?.oxford || 'https://www.oxfordlearnersdictionaries.com/definition/english/' + encodeURIComponent(key(v.word).replace(/ /g, '-')))}">牛津學習者字典</a>`, `<a href="#" data-open="${esc(d?.links?.cambridge || 'https://dictionary.cambridge.org/zht/詞典/英語-漢語-繁體/' + encodeURIComponent(key(v.word)))}">劍橋英漢字典</a>`];
  return `<div class="entry-inner">
    ${nav.stack.length ? `<button class="btn subtle sm entry-back" data-act="back"><span class="ic">${icon('back')}</span>上一個</button>` : ''}
    <div class="hw"><h2>${esc(v.word)}</h2><button class="icon-btn" data-act="say" title="聽發音" aria-label="聽發音">${icon('speaker')}</button>
      <div class="phon">${Object.entries(phon).map(([k, val]) => `<span>${k ? `<b>${esc(k)}</b>` : ''}${esc(val)}</span>`).join('')}</div></div>
    ${off?.levels?.some((l) => /國中|高中/.test(l)) ? `<div class="levels">${off.levels.filter((l) => /國中|高中/.test(l)).map((l) => `<span class="lv">${esc(l)}</span>`).join('')}</div>` : ''}
    ${slangHtml(esc, key(v.word), off?.word)}
    <div class="entry-actions">${v.adhoc ? `<button class="btn accent" data-act="add">加入${isPhrase(v.word) ? '片語' : '單字'}本</button><span class="muted" style="align-self:center">內建字典查到的${isPhrase(v.word) ? '片語' : '字'}</span>` : `<button class="btn" data-act="remove">從${isPhrase(v.word) ? '片語' : '單字'}本移除</button><span class="muted" style="align-self:center">你自己加入的${isPhrase(v.word) ? '片語' : '單字'}${v.wrong ? `（在錯題中出現 ${v.wrong} 次）` : ''}</span>`}</div>
    <div class="hint-line"><span class="ic">${icon('info')}</span>按住任何英文字可以查意思，反白一句話可以看翻譯。</div>
    ${body}
    ${occHtml(v)}
    ${v.seen.length ? `<div class="section-title">你在錯題中看到</div><ul class="seen" style="padding-left:18px">${v.seen.map((s) => `<li>${highlight(s.stem, v.word)} ${sayBtn(s.stem)} <span class="muted">（${esc(s.src)}，<a href="#" data-paper="${esc(s.paperId)}" data-q="${s.q}">看原卷</a>）</span></li>`).join('')}</ul>` : ''}
    ${v.confused.size ? `<div class="section-title">容易搞混的字</div><div class="confused">${[...v.confused].map((c) => `<button class="chip" data-word="${esc(key(c))}">${esc(c)}</button>`).join('')}</div>` : ''}
    <div class="dict-src">字典資料：${[...links, wikLink].join('、')}、Free Dictionary API、Datamuse、內建 ECDICT${d?.fetchedAt ? `　${new Date(d.fetchedAt * 1000).toLocaleDateString('zh-TW')} 更新，每 30 天自動重新查一次` : ''}　<a href="#" data-act="refresh">現在重新查詢</a></div>
  </div>`;
}

// 內建字典的附加資訊：字形變化、原形、常用片語
function offlineExtra(off, v) {
  if (!off) return '';
  const KIND = ['過去式', '過去分詞', '現在分詞', '第三人稱單數', '複數', '比較級', '最高級'];
  const forms = Object.entries(off.forms || {}).sort((a, b) => KIND.indexOf(a[0]) - KIND.indexOf(b[0]));
  let h = '';
  if (off.from && off.word !== key(v.word)) h += `<p class="muted" style="font-size:13px">「${esc(off.from.word)}」是 <a href="#" data-word="${esc(off.word)}" data-adhoc="1">${esc(off.word)}</a> 的${esc(off.from.kind === '片語' ? '片語原形' : off.from.kind)}。</p>`;
  if (forms.length) h += `<div class="section-title">字形變化</div><div class="forms">${forms.map(([k, val]) => `<span><span class="muted">${esc(k)}</span> ${esc(val)}</span>`).join('')}</div>`;
  if (off.phrases?.length) h += `<div class="section-title">常用片語</div><div class="phrase-chips">${off.phrases.map((p) => `<button class="pchip" data-word="${esc(p.word)}" data-adhoc="1"><b>${esc(p.word)}</b><span>${esc(p.gloss)}</span></button>`).join('')}</div>`;
  return h;
}

// 開放授權字典：維基詞典的解釋（附中文翻譯）、同義字／反義字
function openDictHtml(d) {
  const wk = d?.wiktionary || [];
  let h = '';
  if (wk.length)
    h += `<div class="section-title">維基詞典 Wiktionary（開放授權）</div>${wk
      .map((b) => `<div class="pos-block"><span class="pos">${esc(b.pos)}</span><ol class="senses">${b.defs
        .slice(0, 5)
        .map((x) => `<li><div class="zh-def" style="font-size:16px">${esc(x.def_zh || x.def)}</div>${x.def_zh ? `<div class="en-def">${esc(x.def)}</div>` : ''}${x.examples?.length ? `<ul class="exs">${x.examples.map((e) => `<li>${esc(e)} ${sayBtn(e)}</li>`).join('')}</ul>` : ''}</li>`)
        .join('')}</ol></div>`)
      .join('')}`;
  const chips = (arr) => arr.map((x) => `<button class="chip" data-word="${esc(x)}" data-adhoc="1">${esc(x)}</button>`).join('');
  if (d?.synonyms?.length) h += `<div class="section-title">同義字（Datamuse）</div><div class="confused">${chips(d.synonyms)}</div>`;
  if (d?.antonyms?.length) h += `<div class="section-title">反義字</div><div class="confused">${chips(d.antonyms)}</div>`;
  return h;
}

function scanStatusHtml() {
  const total = scannable().length;
  const left = missing().length;
  if (!total) return '';
  if (scan.running) return `<div class="scan-status" id="scan-status">正在掃描題庫，找單字出現在哪一題：${scan.done}/${scan.total} 份</div>`;
  if (left) return `<div class="scan-status" id="scan-status">還有 ${left} 份考卷沒掃描 <button class="btn subtle sm" data-act="scan">掃描全部考卷</button></div>`;
  return '';
}

// 在所有歷屆考卷出現的地方（第幾回、第幾題、題目內容）
function occHtml(v) {
  const occ = v.occ || occOf(v);
  const w = W();
  if (!occ.length) return scannable().length && !missing().length ? '<div class="section-title">在歷屆考卷出現</div><p class="muted">掃描過的考卷裡沒有出現這個字。</p>' : '';
  const byPaper = new Map();
  for (const o of occ) byPaper.set(o.paperId, (byPaper.get(o.paperId) || 0) + 1);
  const shown = w.occAll ? occ : occ.slice(0, 12);
  return `<div class="section-title">在歷屆考卷出現 ${occ.length} 次（${byPaper.size} 回）</div>
    <ul class="occ">${shown
      .map((o) => {
        const q = o.kind === '題目' ? questionText(o) : null;
        return `<li><div class="occ-head"><b>${esc(o.label)}</b><span>${o.kind === '文章' ? `第 ${o.qs?.length > 1 ? `${o.qs[0]}～${o.qs[o.qs.length - 1]}` : o.q} 題的閱讀文章` : `第 ${o.q} 題`}</span></div>
          ${q ? `${q.cloze ? `<div class="occ-kind">${q.stem ? '克漏字／文意選填（文章裡的空格）' : '克漏字／文意選填（考卷檔案裡讀不到空格那一句，只列選項）'}</div>` : ''}${q.stem ? `<div class="occ-text">${markHit(around(q.stem, o.hit), o.hit)} ${sayBtn(around(q.stem, o.hit))}</div>` : ''}${optsHtml(q.opts, o.hit)}` : `<div class="occ-text">${markHit(around(o.text, o.hit), o.hit)} ${sayBtn(around(o.text, o.hit))}</div>`}</li>`;
      })
      .join('')}</ul>
    ${occ.length > 12 ? `<button class="more-btn" data-act="occ-all">${w.occAll ? '只看前 12 筆' : `顯示全部 ${occ.length} 筆`}</button>` : ''}`;
}
// 題目原文：題目句子＋選項
function questionText(o) {
  const raw = state.corpus?.[o.paperId]?.questions?.[o.q] || o.text;
  const i = raw.search(/\(A\)/);
  const stem = (i >= 0 ? raw.slice(0, i) : raw).trim();
  const opts = [];
  if (i >= 0) {
    const parts = raw.slice(i).split(/\(([A-L])\)/);
    for (let k = 1; k < parts.length; k += 2) opts.push([parts[k], parts[k + 1].trim()]);
  }
  if (!stem) {
    // 克漏字、文意選填：題目是文章裡的空格，找出空格所在的那一句當題目
    // 空格就是夾在英文中間的題號（後面可能直接接標點）；先找這一題所屬的文章，找不到就找整份考卷的每一篇
    const re = new RegExp(`(?<=[A-Za-z,;:.?!'’"”)]\\s)_*${o.q}_*(?=\\s*[,.;:!?—]|\\s+[A-Za-z(“"])`);
    const ps = state.corpus?.[o.paperId]?.passages || [];
    let g = ps.find((x) => x.qs?.includes(o.q) && re.test(x.text)) || ps.find((x) => re.test(x.text));
    const m = g?.text.match(re);
    if (g && m) {
      let a = m.index, b = m.index + m[0].length;
      while (a > 0 && m.index - a < 220 && !/[.!?。]/.test(g.text[a - 1])) a--;
      while (b < g.text.length && b - m.index < 220 && !/[.!?。]/.test(g.text[b])) b++;
      const sent = g.text.slice(a, m.index).trim() + ` ＿(${o.q})＿ ` + g.text.slice(m.index + m[0].length, Math.min(g.text.length, b + 1)).trim();
      return { stem: (a > 0 ? '…' : '') + sent.replace(/\s+/g, ' '), opts, cloze: true };
    }
    return { stem: '', opts, cloze: true };
  }
  return { stem, opts };
}
// 去掉 PDF 的頁首頁尾（「- 4 - 第 5 頁 106年指考 共 7 頁 英 文 考 科」這類）
const cleanPdf = (t) => String(t || '')
  .replace(/-\s*\d+\s*-/g, ' ')
  .replace(/第\s*\d+\s*頁|共\s*\d+\s*頁|\d+\s*(?:學年度|年)\s*(?:指考|學測|會考|統測|分科)?|英\s*文\s*考\s*科|請記得在答題卷簽名欄位以正楷簽全名|請翻頁繼續作答|－\s*\d+\s*－/g, ' ')
  .replace(/(?:\(\s*[A-L]\s*\)\s*){2,}/g, ' ')
  .replace(/\s{2,}/g, ' ')
  .trim();
// 太長的題目（整段文章、篇章結構）：只留查的字所在的那一句
function around(text, hit, max = 200) {
  text = cleanPdf(text);
  if (!text || text.length <= max) return text;
  const i = hit ? text.toLowerCase().indexOf(hit.toLowerCase()) : -1;
  if (i < 0) return text.slice(0, max) + '…';
  let a = i, b = i + hit.length;
  while (a > 0 && i - a < 140 && !/[.!?。]/.test(text[a - 1])) a--;
  while (b < text.length && b - i < 140 && !/[.!?。]/.test(text[b])) b++;
  return (a > 0 ? '…' : '') + text.slice(a, Math.min(text.length, b + 1)).trim() + (b + 1 < text.length ? '…' : '');
}
// 選項很多（文意選填 A～L）：只列出有這個字的選項
function optsHtml(opts, hit) {
  if (!opts.length) return '';
  const has = (t) => hit && t.toLowerCase().includes(hit.toLowerCase());
  const show = opts.length > 5 ? opts.filter(([, t]) => has(t)).slice(0, 4) : opts; // 選項很多：最多列 4 個有這個字的
  const rest = opts.length - show.length;
  return `<div class="occ-opts">${show.map(([L, t]) => `<span><b>(${L})</b> ${markHit(around(t, hit, 120), hit)}</span>`).join('')}${rest ? `<span class="muted">（其他 ${rest} 個選項省略）</span>` : ''}</div>`;
}
function markHit(text, hit) {
  const t = esc(text);
  if (!hit) return t;
  const i = text.toLowerCase().indexOf(hit.toLowerCase());
  if (i < 0) return t;
  return esc(text.slice(0, i)) + '<mark>' + esc(text.slice(i, i + hit.length)) + '</mark>' + esc(text.slice(i + hit.length));
}

function highlight(sentence, word) {
  const s = esc(sentence);
  const re = new RegExp(`_{2,}|\\b${esc(word).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`, 'i');
  return s.replace(re, `<mark>${esc(word)}</mark>`);
}

async function ensureDict(word) {
  const w = W();
  const k = key(word);
  if (!OFF()[k]?.entry && ctx.api.lookupOffline) {
    try {
      const e = await ctx.api.lookupOffline(k);
      (OFF()[k] ||= { gloss: '' }).entry = e || false;
      if (e && !OFF()[k].gloss) OFF()[k].gloss = glossFromOffline(e);
    } catch {}
    if (w.selected === k) refreshEntry(k);
  }
  if (w.dict[k] || w.loading === k) return;
  w.loading = k;
  if (w.selected === k && $('#entry')) refreshEntry(k);
  try {
    w.dict[k] = await ctx.api.lookupWord(k);
  } catch (e) {
    (w.error ||= {})[k] = errMsg(e);
  }
  if (w.loading === k) w.loading = null;
  if (!$('#view-words').classList.contains('hidden') && w.selected === k && !w.flash) {
    refreshEntry(k);
    const item = document.querySelector(`.witem[data-word="${CSS.escape(k)}"] .g`);
    if (item) item.textContent = glossOf(k);
  }
}

function refreshEntry(k) {
  if ($('#view-words').classList.contains('hidden') || W().flash) return;
  const v = vocabList().find((x) => key(x.word) === k) || { word: k, wrong: 0, confused: new Set(), seen: [], papers: new Map(), adhoc: true };
  const el = $('#entry');
  if (el) {
    const top = el.scrollTop;
    el.innerHTML = entryHtml(v);
    el.scrollTop = top;
    addRich(el, v);
  }
}

// 詞彙空間有完整詞條的字：在動作按鈕下面加「看詳細詞條」，按了展開
async function addRich(el, v) {
  if (!el || !v?.word) return;
  let h = '';
  try { h = await wsRichHtml(key(v.word)); } catch { return; }
  if (!h || !el.isConnected || el.querySelector('.ws-detail')) return;
  if (key(el.querySelector('.hw h2')?.textContent || '') !== key(v.word)) return;
  el.querySelector('.entry-actions')?.insertAdjacentHTML('afterend', `<details class="ws-detail"><summary class="btn subtle">看詳細詞條（字根、詞源、搭配、例句）</summary><div class="ws-detail-body">${h}</div></details>`);
}

// 背景依序查詢列表中的字，讓左側顯示中文意思
let prefetching = false;
async function prefetch(list) {
  if (prefetching) return;
  prefetching = true;
  for (const v of list.slice(0, 40)) {
    const k = key(v.word);
    if (W().dict[k] || W().error?.[k]) continue;
    try {
      W().dict[k] = await ctx.api.lookupWord(k);
    } catch {
      (W().error ||= {})[k] = '查不到';
    }
    const g = document.querySelector(`.witem[data-word="${CSS.escape(k)}"] .g`);
    if (g) g.textContent = glossOf(k);
    if (W().selected === k) refreshEntry(k);
  }
  prefetching = false;
}

// ---------- 抽認卡 ----------
function renderFlash(list) {
  const f = W().flash;
  if (f.i >= f.queue.length) {
    $('#words-body').innerHTML = `<div class="page"><div class="flash"><div class="fw">完成</div><p class="muted">這一輪記住 ${f.right} / ${f.queue.length} 個字。</p><div class="row"><button class="btn accent" data-act="flash-end">回單字列表</button></div></div></div>`;
    return;
  }
  const v = list.find((x) => key(x.word) === f.queue[f.i]) || { word: f.queue[f.i], seen: [] };
  const d = W().dict[key(v.word)];
  const offE = OFF()[key(v.word)]?.entry;
  const zh0 = d?.zh?.google?.length ? d.zh.google.slice(0, 3).map((g) => `${g.pos}　${g.terms.slice(0, 4).join('、')}`) : d?.cambridge?.flatMap((c) => c.senses.slice(0, 2).map((s) => `${c.pos ? c.pos + '　' : ''}${s.zh || s.def}`)).slice(0, 3) || (d?.zh?.short ? [d.zh.short] : []);
  const zh = zh0?.length ? zh0 : (offE?.zh || []).slice(0, 3).map((x) => `${x.pos ? x.pos + '　' : ''}${x.text}`);
  const s0 = d?.oxford?.[0]?.senses?.[0];
  const ex = s0?.examples?.[0] ? { en: s0.examples[0], zh: s0.examples_zh?.[0] } : d?.cambridge?.[0]?.senses?.[0]?.examples?.[0] || null;
  $('#words-body').innerHTML = `<div class="page"><header class="page-head"><h1>用卡片背單字</h1><div class="actions"><button class="btn" data-act="flash-end">結束</button></div></header>
    <p class="page-sub">第 ${f.i + 1} / ${f.queue.length} 個字</p>
    <div class="flash"><div class="fw">${esc(v.word)}</div><button class="icon-btn" style="margin:6px auto 0" data-act="say" aria-label="聽發音">${icon('speaker')}</button>
      ${
        f.reveal
          ? `<div class="fz">${zh.map(esc).join('<br>') || esc(d?.oxford?.[0]?.senses?.[0]?.def || '沒有字典資料')}</div>${ex ? `<div class="fe">${esc(ex.en)} ${sayBtn(ex.en)}${ex.zh ? '<br>' + esc(ex.zh) : ''}</div>` : ''}
             <div class="row"><button class="btn big" data-act="flash-no">還不熟</button><button class="btn accent big" data-act="flash-yes">記住了</button></div>`
          : `<p class="muted" style="margin-top:14px">先想想這個字是什麼意思，再按下面的按鈕。</p><div class="row"><button class="btn accent big" data-act="flash-show">看意思</button></div>`
      }</div></div>`;
}

$('#view-words').addEventListener('click', async (e) => {
  const w = W();
  const tab = e.target.closest('[data-tab]');
  if (tab && tab.closest('.seg')) {
    if (w.tab === tab.dataset.tab) return;
    navPush();
    Object.assign(w, { tab: tab.dataset.tab, selected: null, adhoc: false, query: '', dictHits: [], paper: 'all' });
    return renderWords();
  }
  const item = e.target.closest('[data-word]');
  if (item) {
    e.preventDefault();
    const k = item.dataset.word;
    if (k === w.selected) return;
    navPush();
    const inList = vocabList().some((v) => key(v.word) === k);
    if (w.tab === 'dict') remember(k, item.querySelector('.g')?.textContent || '');
    else if (inList && isPhrase(k) !== (w.tab === 'phrase')) w.tab = isPhrase(k) ? 'phrase' : 'word';
    w.selected = k;
    w.adhoc = w.tab === 'dict' || !inList;
    w.showAll = false;
    renderWords();
    $('#entry')?.scrollTo?.(0, 0);
    return;
  }
  const paper = e.target.closest('[data-paper]');
  if (paper) {
    e.preventDefault();
    const { openPaper } = await import('./app.js');
    return openPaper(paper.dataset.paper, { jump: Number(paper.dataset.q) });
  }
  const act = e.target.closest('[data-act]')?.dataset.act;
  if (!act) return;
  const list = vocabList().filter((v) => isPhrase(v.word) === (w.tab === 'phrase'));
  const cur = w.flash ? w.flash.queue[w.flash.i] : w.selected;
  if (act === 'say') return speak(cur);
  if (act === 'back') return navBack();
  if (act === 'refresh') {
    e.preventDefault();
    try {
      w.dict[cur] = await ctx.api.lookupWord(cur, true);
    } catch (err) {
      (w.error ||= {})[cur] = errMsg(err);
    }
    return refreshEntry(cur);
  }
  if (act === 'scan') return scanAll();
  if (act === 'occ-all') return (w.occAll = !w.occAll), refreshEntry(cur);
  if (act === 'more') return (w.showAll = !w.showAll), renderWords();
  if (act === 'hide') return (w.hideKnown = !w.hideKnown), renderWords();
  if (act === 'retry') {
    delete w.error?.[cur];
    return ensureDict(cur), renderWords();
  }
  if (act === 'add') {
    state.vocab[cur] = await ctx.api.addCustomWord(cur);
    w.adhoc = false;
    w.tab = isPhrase(cur) ? 'phrase' : 'word';
    return renderWords();
  }
  if (act === 'remove') {
    state.vocab[cur] = await ctx.api.setVocabState(cur, { custom: false, known: false });
    w.selected = null;
    return renderWords();
  }
  if (act === 'flash') { // 用詞彙空間的方式背（七種記憶方式、遺忘曲線、打卡）
    startWords(list.map((v) => v.word));
    return;
  }
  if (act === 'flash-old') {
    const queue = list.filter((v) => !known(v.word)).map((v) => key(v.word));
    w.flash = { queue: (queue.length ? queue : list.map((v) => key(v.word))).slice(0, 20), i: 0, reveal: false, right: 0 };
    return renderWords();
  }
  if (act === 'flash-show') {
    w.flash.reveal = true;
    if (!w.dict[cur] && !OFF()[cur]?.entry) await ensureDict(cur);
    return renderWords();
  }
  if (act === 'flash-yes' || act === 'flash-no') {
    if (act === 'flash-yes') w.flash.right++;
    w.flash.i++;
    w.flash.reveal = false;
    return renderWords();
  }
  if (act === 'flash-end') return (w.flash = null), renderWords();
});

// ---------- 左右拖動分隔線 ----------
function initSplitter() {
  const sp = $('#splitter');
  if (!sp) return;
  let saved = null;
  try {
    saved = localStorage.getItem('wl-width');
  } catch {}
  if (saved) $('#words-body').style.setProperty('--wl-width', saved + 'px');
  const set = (px) => {
    const w = Math.max(200, Math.min(640, px));
    $('#words-body').style.setProperty('--wl-width', w + 'px');
    try {
      localStorage.setItem('wl-width', String(Math.round(w)));
    } catch {}
  };
  sp.onpointerdown = (e) => {
    e.preventDefault();
    sp.setPointerCapture(e.pointerId);
    sp.classList.add('drag');
    const left = $('.wl').getBoundingClientRect().left;
    sp.onpointermove = (ev) => set(ev.clientX - left);
    sp.onpointerup = () => {
      sp.classList.remove('drag');
      sp.onpointermove = null;
    };
  };
  sp.onkeydown = (e) => {
    const cur = $('.wl').getBoundingClientRect().width;
    if (e.key === 'ArrowLeft') set(cur - 20);
    if (e.key === 'ArrowRight') set(cur + 20);
  };
}

// 掃描進度：只更新狀態列，掃描完再重畫一次
let scanT;
scan.listeners.add(() => {
  const el = document.getElementById('scan-status');
  if (el && scan.running) el.textContent = `正在掃描題庫，找單字出現在哪一題：${scan.done}/${scan.total} 份`;
  clearTimeout(scanT);
  if (!scan.running) scanT = setTimeout(() => {
    if (!$('#view-words').classList.contains('hidden') && !W().flash && document.activeElement?.id !== 'word-q') renderWords();
  }, 300);
});
