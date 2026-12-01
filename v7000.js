// 7000 單字測驗：大考中心《高中英文參考詞彙表》（111 學年度起適用）第 1～6 級，約 6,000 個詞條（第 1、2 級就是國中小常用 2000 字）。
// KK 音標：由美式發音字典 CMU Pronouncing Dictionary（卡內基美隆大學，BSD 授權）轉換（tools/kk.py）。
// 用艾賓浩斯遺忘曲線排複習：學會的字在第 1、2、4、7、15、30 天回來考；答錯就從明天重新開始。
import { ctx, state, $, esc, speak } from './ui.js';

const GAPS = [1, 2, 4, 7, 15, 30];
const MASTER = 4; // 撐過 15 天的間隔，算「記住了」
const POS_ZH = { n: '名詞', v: '動詞', adj: '形容詞', adv: '副詞', prep: '介系詞', conj: '連接詞', pron: '代名詞', aux: '助動詞', art: '冠詞', int: '感嘆詞', num: '數詞', det: '限定詞' };
const posText = (p) => p.split('/').map((x) => x.replace(/[()]/g, '').replace('.', '')).filter(Boolean).map((x) => `${x}. ${POS_ZH[x] || ''}`.trim()).join('／');
const LV_NAME = ['', '第 1 級', '第 2 級', '第 3 級', '第 4 級', '第 5 級', '第 6 級'];
const LV_NOTE = ['', '國小～國中基礎', '國中', '高中', '高中', '高中（學測）', '高中進階（分科）'];
let LIST = null; // [{w, h, p, l, z}]
let S = null; // 自己的進度
let run = null; // 正在考的這一輪
let moreOpen = false; // 「要考哪幾級」有沒有打開（重畫時保持原樣，不會自己收起來）

const dayStr = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const addDays = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return dayStr(d); };
const today = () => dayStr();

async function load() {
  if (!LIST) LIST = await (await fetch('v7000.json')).json();
  if (!S) {
    try { S = (await ctx.api.getV7k?.()) || {}; } catch { S = {}; }
    S.words ||= {}; // 字: [階段, 下次複習日期, 答對次數, 答錯次數]
    S.levels ||= [1, 2];
    S.perDay ||= 15;
    S.log ||= {}; // 日期: 這天做了幾題
    S.hist ||= {}; // 日期: {字: 第一次有沒有答對}（給「複習考過的字」用，留 30 天）
    // 舊版沒有記錄考過哪些字：從複習排程推回來（今天考的字，下次複習是明天）
    if (S.log[today()] && !S.hist[today()]) {
      const h = {};
      for (const [w, v] of Object.entries(S.words)) if (v[0] === 0 && v[1] === addDays(1)) h[w] = v[3] === 0;
      if (Object.keys(h).length) S.hist[today()] = h;
    }
  }
}
let saveT;
function save() {
  clearTimeout(saveT);
  saveT = setTimeout(() => ctx.api.saveV7k?.(S).catch(() => {}), 300);
}

const due = () => LIST.filter((x) => { const s = S.words[x.w]; return s && s[1] <= today(); });
const fresh = () => LIST.filter((x) => S.levels.includes(x.l) && !S.words[x.w]);
const stats = () => {
  const seen = Object.keys(S.words).length;
  const master = Object.values(S.words).filter((s) => s[0] >= MASTER).length;
  return { seen, master, due: due().length };
};
function streak() {
  let n = 0;
  for (let k = S.log[today()] ? 0 : 1; ; k++) {
    const d = new Date(); d.setDate(d.getDate() - k);
    if (!S.log[dayStr(d)]) break;
    n++;
  }
  return n;
}

// ---------- 首頁卡片 ----------
export async function homeCard(box) {
  await load();
  const st = stats();
  const newLeft = Math.max(0, S.perDay - (S.newToday?.[today()] || 0));
  const nNew = Math.min(newLeft, fresh().length);
  const byLv = [1, 2, 3, 4, 5, 6].map((l) => {
    const all = LIST.filter((x) => x.l === l);
    const got = all.filter((x) => (S.words[x.w]?.[0] || 0) >= MASTER).length;
    const seen = all.filter((x) => S.words[x.w]).length;
    return { l, all: all.length, got, seen };
  });
  const sk = streak();
  box.innerHTML = `<section class="v7-card">
    <div class="v7-head"><div><h2>7000 單字測驗</h2><p class="muted">大考中心高中英文參考詞彙表 6 個級別（含國中小 2000 字），照遺忘曲線安排複習</p></div>${sk ? `<span class="v7-streak">連續 ${sk} 天</span>` : ''}</div>
    <div class="v7-today">
      <div><b>${Math.min(st.due, 60)}</b><span>今天要複習</span></div>
      <div><b>${nNew || (S.newToday?.[today()] ? '✓' : 0)}</b><span>${nNew || !S.newToday?.[today()] ? '今天的新單字' : `新單字 ${S.newToday[today()]} 個完成`}</span></div>
      <div><b>${st.master}</b><span>已經記住</span></div>
    </div>
    <button class="btn accent big v7-go" data-v7="start" ${st.due || nNew ? '' : 'disabled'}>${st.due || nNew ? '開始今天的單字測驗' : '今天的單字都做完了'}</button>
    ${S.hist[today()] ? `<div class="v7-todaywords" data-v7="hist"><b>今天學的字（${Object.keys(S.hist[today()]).length} 個）</b><div>${Object.entries(S.hist[today()]).slice(0, 30).map(([w, ok]) => `<span class="${ok ? '' : 'bad'}">${esc(w)}</span>`).join('')}</div><small>點這裡看意思、聽發音、再練一次 ›</small></div>` : ''}
    ${Object.keys(S.hist).length ? '<button class="btn v7-go v7-review" data-v7="hist">看今天和前幾天考過的單字</button>' : ''}
    <details class="v7-more" ${moreOpen ? 'open' : ''}><summary>要考哪幾級、每天幾個新單字</summary>
      <div class="v7-lv">${byLv.map((x) => `<label class="v7-lvrow"><input type="checkbox" data-v7lv="${x.l}" ${S.levels.includes(x.l) ? 'checked' : ''}><span class="v7-lvname"><b>${LV_NAME[x.l]}</b><small>${LV_NOTE[x.l]}</small></span><span class="v7-bar"><i style="width:${(x.got / x.all) * 100}%"></i><em style="width:${(x.seen / x.all) * 100}%"></em></span><span class="v7-num">${x.got}／${x.all}</span></label>`).join('')}</div>
      <label class="v7-per">每天新單字 <select data-v7="per">${[5, 10, 15, 20, 30, 50].map((n) => `<option ${n === S.perDay ? 'selected' : ''}>${n}</option>`).join('')}</select> 個</label>
      <p class="muted v7-note">深色長條是已經記住的字（連續答對、撐過 15 天的複習），淺色是學過的字。學過的字會在第 1、2、4、7、15、30 天回來考，答錯就從明天重新開始。學測主要考第 1～5 級。</p>
    </details>
  </section>`;
  box.querySelector('.v7-more').addEventListener('toggle', (e) => (moreOpen = e.target.open));
  box.onclick = (e) => {
    if (e.target.closest('[data-v7="start"]')) start();
    if (e.target.closest('[data-v7="hist"]')) (histDay = today()), openHist();
  };
  box.onchange = (e) => {
    const lv = e.target.closest('[data-v7lv]');
    if (lv) {
      const n = +lv.dataset.v7lv;
      S.levels = lv.checked ? [...new Set([...S.levels, n])].sort() : S.levels.filter((x) => x !== n);
      if (!S.levels.length) S.levels = [n];
      save();
      return homeCard(box);
    }
    if (e.target.matches('[data-v7="per"]')) {
      S.perDay = +e.target.value;
      save();
      homeCard(box);
    }
  };
}

// ---------- 測驗 ----------
const shuffle = (a) => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
function options(item, mode) {
  const pool = LIST.filter((x) => x !== item && Math.abs(x.l - item.l) <= 1 && x.z !== item.z && x.p.split('/')[0] === item.p.split('/')[0]);
  const pick = shuffle(pool.slice()).slice(0, 3);
  while (pick.length < 3) pick.push(LIST[Math.floor(Math.random() * LIST.length)]);
  return shuffle([item, ...pick]).map((x) => ({ x, text: mode === 'en' ? x.z : x.w }));
}

function start() {
  const rev = due().sort((a, b) => S.words[a.w][1].localeCompare(S.words[b.w][1])).slice(0, 60);
  const newLeft = Math.max(0, S.perDay - (S.newToday?.[today()] || 0));
  const nw = fresh().slice(0, newLeft); // 照級別、字母順序
  const queue = shuffle([...rev.map((x) => ({ x, isNew: false })), ...nw.map((x) => ({ x, isNew: true }))]);
  if (!queue.length) return;
  run = { queue, i: 0, ok: 0, bad: 0, total: queue.length, wrongAgain: [] };
  openOverlay();
  next();
}

function openOverlay() {
  let ov = $('#v7-run');
  if (!ov) {
    ov = document.createElement('div');
    ov.id = 'v7-run';
    ov.className = 'v7-run';
    document.body.append(ov);
    ov.addEventListener('click', onClick);
  }
  ov.classList.remove('hidden');
  document.body.classList.add('v7-open');
}
function close() {
  $('#v7-run')?.classList.add('hidden');
  document.body.classList.remove('v7-open');
  run = null;
  const box = $('#v7-home');
  if (box) homeCard(box);
}

function next() {
  if (run.i >= run.queue.length) {
    if (run.wrongAgain.length) { // 答錯的字再考一次，直到答對
      run.queue.push(...run.wrongAgain.map((q) => ({ ...q, retry: true })));
      run.wrongAgain = [];
    } else return finish();
  }
  const q = run.queue[run.i];
  q.mode = q.isNew || q.retry ? 'en' : Math.random() < 0.5 ? 'en' : 'zh'; // 新字先看英文選中文；複習時兩種都考
  q.opts = options(q.x, q.mode);
  q.answered = null;
  draw();
  if (q.mode === 'en') speak(q.x.h);
}

function draw() {
  const q = run.queue[run.i];
  const n = Math.min(run.i + 1, run.queue.length);
  const s = S.words[q.x.w];
  $('#v7-run').innerHTML = `<div class="v7-box">
    <div class="v7-top"><button class="btn subtle" data-v7="close">結束</button><span class="v7-prog"><i style="width:${(run.i / run.queue.length) * 100}%"></i></span><span class="muted">${n}／${run.queue.length}</span>${q.answered != null ? '<button class="btn accent" data-v7="next">下一題</button>' : ''}</div>
    <div class="v7-tags"><span class="v7-tag">${LV_NAME[q.x.l]}</span>${q.isNew && !q.retry ? '<span class="v7-tag new">新單字</span>' : q.retry ? '<span class="v7-tag again">再考一次</span>' : `<span class="v7-tag">複習第 ${(s?.[0] || 0) + 1} 次</span>`}</div>
    <div class="v7-q">${q.mode === 'en' ? `<button class="v7-word" data-v7="say">${esc(q.x.w)} <span aria-hidden="true">🔊</span></button>${q.x.k ? `<div class="v7-kk">${esc(q.x.k)}</div>` : ''}<div class="v7-pos">${esc(posText(q.x.p))}</div><p class="muted">選出正確的中文意思</p>` : `<div class="v7-zh">${esc(q.x.z)}</div><div class="v7-pos">${esc(posText(q.x.p))}</div><p class="muted">選出正確的英文單字</p>`}</div>
    <div class="v7-opts">${q.opts.map((o, i) => {
      let cls = '';
      if (q.answered != null) cls = o.x === q.x ? 'ok' : i === q.answered ? 'bad' : 'dim';
      return `<button class="v7-opt ${cls}" data-v7opt="${i}" ${q.answered != null ? 'disabled' : ''}>${esc(o.text)}</button>`;
    }).join('')}</div>
    ${q.answered != null ? `<div class="v7-fb ${q.right ? 'ok' : 'bad'}"><b>${q.right ? '答對了！' : '答錯了，明天會再考這個字'}</b>
      <div class="v7-ans"><button class="v7-word sm" data-v7="say">${esc(q.x.w)} 🔊</button>${q.x.k ? `<span class="v7-kk">${esc(q.x.k)}</span>` : ''}</div><div class="v7-pos sm">${esc(posText(q.x.p))}</div><div class="v7-zhans">${esc(q.x.z)}</div>
      <p class="muted">${q.right ? `下次在 ${S.words[q.x.w][1].slice(5).replace('-', '/')} 複習` : '等一下這一輪最後會再考一次'}</p>
      <button class="btn accent big" data-v7="next">下一題</button></div>` : ''}
  </div>`;
}

function showFeedback() {
  setTimeout(() => $('#v7-run .v7-fb')?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }), 30);
}
function answer(i) {
  const q = run.queue[run.i];
  if (q.answered != null) return;
  q.answered = i;
  q.right = q.opts[i].x === q.x;
  const w = q.x.w;
  const s = S.words[w] || [0, today(), 0, 0];
  if (!q.retry && !run.practice) {
    if (q.right) {
      if (q.isNew) S.words[w] = [0, addDays(GAPS[0]), 1, 0];
      else {
        const lv = s[0] + 1;
        S.words[w] = [lv, addDays(lv < GAPS.length ? GAPS[lv] : 60), s[2] + 1, s[3]];
      }
      run.ok++;
    } else {
      S.words[w] = [0, addDays(GAPS[0]), s[2], s[3] + 1];
      run.bad++;
      run.wrongAgain.push({ x: q.x, isNew: q.isNew });
    }
    if (q.isNew) (S.newToday ||= {})[today()] = (S.newToday[today()] || 0) + 1;
    S.log[today()] = (S.log[today()] || 0) + 1;
    for (const k of Object.keys(S.newToday || {})) if (k < addDays(-7)) delete S.newToday[k];
  } else if (!q.right) run.wrongAgain.push({ x: q.x, isNew: q.isNew });
  if (run.practice && !q.retry) q.right ? run.ok++ : (run.bad++, run.wrongAgain.push({ x: q.x, isNew: false }));
  if (!q.retry && !run.practice) {
    const h = (S.hist[today()] ||= {});
    if (!(w in h)) h[w] = q.right;
    for (const k of Object.keys(S.hist)) if (k < addDays(-30)) delete S.hist[k];
  }
  toWrongbook(q);
  save();
  draw();
  showFeedback();
}

function finish() {
  const st = stats();
  $('#v7-run').innerHTML = `<div class="v7-box v7-done">
    <h2>今天的單字測驗完成了！</h2>
    <div class="v7-today"><div><b>${run.ok}</b><span>第一次就答對</span></div><div><b>${run.bad}</b><span>答錯（明天再考）</span></div><div><b>${st.master}</b><span>已經記住</span></div></div>
    <p class="muted">明天要複習 ${LIST.filter((x) => S.words[x.w]?.[1] === addDays(1)).length} 個字。每天做一點，比一次背很多更記得住。</p>
    <button class="btn big" data-v7="hist">看今天考過的單字</button>
    <button class="btn accent big" data-v7="close">回首頁</button></div>`;
}

function onClick(e) {
  const o = e.target.closest('[data-v7opt]');
  if (o) return answer(+o.dataset.v7opt);
  const day = e.target.closest('[data-v7day]');
  if (day) return (histDay = day.dataset.v7day), openHist();
  const say = e.target.closest('[data-v7say]');
  if (say) return speak(say.dataset.v7say);
  const pb = e.target.closest('[data-v7="practice"]');
  if (pb) return practice(pb.dataset.only);
  const a = e.target.closest('[data-v7]')?.dataset.v7;
  if (a === 'say') return speak(run?.queue[run.i]?.x.h || '');
  if (a === 'next') return run.i++, next();
  if (a === 'close') return close();
  if (a === 'hist') return (histDay = today()), openHist();
}

// ---------- 答錯的字收進「錯題練習」（考點：7000 單字），答對 3 次算學會 ----------
function toWrongbook(q) {
  if (q.retry) return;
  const L = 'ABCD';
  const options = Object.fromEntries(q.opts.map((o, i) => [L[i], o.text]));
  const ans = L[q.opts.findIndex((o) => o.x === q.x)];
  const now = new Date().toISOString();
  const item = { correct: q.right, paperId: 'v7000', title: '7000 單字測驗', year: null, q: q.x.w, section: '7000 單字',
    stem: q.mode === 'en' ? `${q.x.w} ${q.x.k || ''}　${posText(q.x.p)}　的中文意思是？` : `「${q.x.z}」（${posText(q.x.p)}）的英文是？`,
    options, answer: ans, mine: L[q.answered], category: '7000 單字', detail: q.x.z, words: [q.x.h], lastWrong: now, addedAt: now };
  ctx.api.addWrong?.([item]).then((book) => { if (book) state.book = book; }).catch(() => {});
}

// ---------- 看今天和前幾天考過的單字（可以聽、看意思，再練一次） ----------
let histDay = null;
function openHist() {
  openOverlay();
  const days = Object.keys(S.hist).sort().reverse();
  histDay ||= days[0];
  if (!days.includes(histDay)) histDay = days[0];
  const ws = Object.entries(S.hist[histDay] || {});
  const item = (w) => LIST.find((x) => x.w === w);
  const label = (d) => (d === today() ? '今天' : d === addDays(-1) ? '昨天' : `${+d.slice(5, 7)}/${+d.slice(8)}`);
  $('#v7-run').innerHTML = `<div class="v7-box">
    <div class="v7-top"><button class="btn subtle" data-v7="close">回首頁</button><b class="v7-htitle">考過的單字</b></div>
    <div class="v7-days">${days.map((d) => `<button data-v7day="${d}" aria-pressed="${d === histDay}">${label(d)}<small>${Object.keys(S.hist[d]).length}</small></button>`).join('')}</div>
    <p class="muted v7-hsum">${label(histDay)}考了 ${ws.length} 個字，答錯 ${ws.filter(([, ok]) => !ok).length} 個。點單字可以聽發音。</p>
    <div class="v7-hbtns"><button class="btn accent" data-v7="practice" data-only="wrong" ${ws.some(([, ok]) => !ok) ? '' : 'disabled'}>只練答錯的字</button><button class="btn" data-v7="practice" data-only="all">全部再練一次</button></div>
    <div class="v7-hlist">${ws.map(([w, ok]) => { const x = item(w); return x ? `<button class="v7-hrow ${ok ? '' : 'bad'}" data-v7say="${esc(x.h)}"><span class="v7-hmark">${ok ? '✓' : '✗'}</span><span class="v7-hw"><b>${esc(x.w)}</b><small>${esc(x.k || '')}　${esc(posText(x.p))}</small><span>${esc(x.z)}</span></span><span aria-hidden="true">🔊</span></button>` : ''; }).join('')}</div>
    <p class="muted v7-note">「再練一次」不會改變遺忘曲線的複習日期，只是讓你多練習。</p></div>`;
}
function practice(only) {
  const ws = Object.entries(S.hist[histDay] || {}).filter(([, ok]) => only === 'all' || !ok).map(([w]) => LIST.find((x) => x.w === w)).filter(Boolean);
  if (!ws.length) return;
  run = { queue: shuffle(ws.map((x) => ({ x, isNew: false }))), i: 0, ok: 0, bad: 0, total: ws.length, wrongAgain: [], practice: true };
  next();
}
