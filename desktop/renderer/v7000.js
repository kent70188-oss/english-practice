// 7000 單字測驗：大考中心《高中英文參考詞彙表》（111 學年度起適用）第 1～6 級，約 6,000 個詞條（第 1、2 級就是國中小常用 2000 字）。
// KK 音標：由美式發音字典 CMU Pronouncing Dictionary（卡內基美隆大學，BSD 授權）轉換（tools/kk.py）。
// 用艾賓浩斯遺忘曲線排複習：學會的字在第 1、2、4、7、15、30 天回來考；答錯就從明天重新開始。
import { ctx, state, $, esc, speak, markDaily, statsGet, dailyAll } from './ui.js';

const GAPS = [1, 2, 4, 7, 15, 30];
const MASTER = 4; // 撐過 15 天的間隔，算「記住了」
const POS_ZH = { phr: '片語', n: '名詞', v: '動詞', adj: '形容詞', adv: '副詞', prep: '介系詞', conj: '連接詞', pron: '代名詞', aux: '助動詞', art: '冠詞', int: '感嘆詞', num: '數詞', det: '限定詞' };
const posText = (p) => p.split('/').map((x) => x.replace(/[()]/g, '').replace('.', '')).filter(Boolean).map((x) => `${x}. ${POS_ZH[x] || ''}`.trim()).join('／');
const LV_NAME = ['場景單字', '第 1 級', '第 2 級', '第 3 級', '第 4 級', '第 5 級', '第 6 級'];
const LV_NOTE = ['', '國小～國中基礎', '國中', '高中', '高中', '高中（學測）', '高中進階（分科）'];
let LIST = null; // [{w, h, p, l, z}]
let S = null; // 自己的進度
let run = null; // 正在考的這一輪
let moreOpen = false; // 「要考哪幾級」有沒有打開（重畫時保持原樣，不會自己收起來）

const dayStr = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const addDays = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return dayStr(d); };
const today = () => dayStr();

let SCN = null; // 場景單字 { groups, scenes }
const zhOf = (x) => (run?.scene && (x.szBy?.[run.scene] || x.sz)) || x.z; // 場景測驗用場景裡的意思
async function load() {
  if (!LIST) {
    LIST = await (await fetch('v7000.json')).json();
    // 場景單字：跟 7000 單字共用同一套複習排程；不在字表裡的字加進來（級別 0＝場景單字，不會出現在每天的新單字）
    try {
      SCN = await (await fetch('scenes.json')).json();
      const byW = new Map(LIST.map((x) => [x.w.toLowerCase(), x]));
      for (const sc of SCN.scenes) {
        sc.items = sc.words.map((w) => {
          let x = byW.get(w.w.toLowerCase());
          if (!x) (x = { w: w.w, h: w.w, p: w.pos, l: 0, z: w.zh, k: w.k }), LIST.push(x), byW.set(w.w.toLowerCase(), x);
          x.e ||= w.e;
          x.sz = w.zh; // 場景裡用的中文（比較貼近這個場景的意思）
          (x.szBy ||= {})[sc.id] = w.zh; // 同一個字在不同場景意思不同（cold：感冒／冷的）
          if (w.x) ((x.sxBy ||= {})[sc.id] = w.x), (x.sx ||= w.x); // 生活例句 [英文, 中文]
          (x.scenes ||= []).includes(sc.id) || x.scenes.push(sc.id);
          return x;
        });
      }
    } catch { SCN = null; }
  }
  if (!S) {
    try { S = (await ctx.api.getV7k?.()) || {}; } catch { S = {}; }
    S.words ||= {}; // 字: [階段, 下次複習日期, 答對次數, 答錯次數]
    S.levels ||= [1, 2];
    S.perDay ||= 15;
    S.log ||= {}; // 日期: 這天做了幾題
    S.hist ||= {}; // 日期: {字: 第一次有沒有答對}（給「複習考過的字」用，留 30 天）
    // 以前沒有記到「哪天考了哪些字」的日子：從複習排程推回來
    // 每個字最後一次作答的日子 ＝ 下次複習日 − 這一階段的間隔（只推得到最後一次，更早的作答沒辦法還原）
    const back = {};
    for (const [w, v] of Object.entries(S.words)) {
      const gap = v[0] < GAPS.length ? GAPS[v[0]] : 60;
      const d = new Date(v[1] + 'T00:00:00');
      d.setDate(d.getDate() - gap);
      const day = dayStr(d);
      if (day < addDays(-30) || day > today()) continue;
      (back[day] ||= {})[w] = !(v[0] === 0 && v[3] > 0); // 還在第 0 階段又答錯過 → 當作答錯
    }
    for (const [day, h] of Object.entries(back)) {
      if (S.hist[day]) { for (const [w, ok] of Object.entries(h)) if (!(w in S.hist[day])) S.hist[day][w] = ok; }
      else S.hist[day] = h;
      S.log[day] ||= Object.keys(h).length; // 那天有練習
    }
  }
}
let saveT;
function save() {
  clearTimeout(saveT);
  saveT = setTimeout(() => ((saveT = null), ctx.api.saveV7k?.(S).catch(() => {})), 300);
}
// 答完馬上切走或關掉頁面時，不等 0.3 秒，立刻存（不然最後一題可能沒存到）
function flush() {
  if (!saveT || !S) return;
  clearTimeout(saveT);
  saveT = null;
  ctx.api.saveV7k?.(S).catch(() => {});
}
addEventListener('pagehide', flush);
document.addEventListener('visibilitychange', () => document.hidden && flush());

const due = () => LIST.filter((x) => { const s = S.words[x.w]; return s && s[1] <= today(); });
const fresh = () => LIST.filter((x) => S.levels.includes(x.l) && !S.words[x.w]);
const stats = () => {
  const seen = Object.keys(S.words).length;
  const master = Object.values(S.words).filter((s) => s[0] >= MASTER).length;
  return { seen, master, due: due().length };
};
// 中斷：最近一次練習之後沒練的天數（今天還沒練不算中斷）；這 30 天裡沒練的天數（從第一次練習那天算起）
function breaks() {
  const days = Object.keys(S.log).filter((d) => S.log[d]).sort();
  if (!days.length) return { now: 0, month: 0 };
  const last = days.at(-1);
  const diff = (a, b) => Math.round((new Date(b + 'T00:00:00') - new Date(a + 'T00:00:00')) / 86400000);
  const now = Math.max(0, diff(last, today()) - 1);
  const from = days[0] > addDays(-29) ? days[0] : addDays(-29);
  let month = 0;
  for (let k = 0; k <= diff(from, addDays(-1)); k++) {
    const d = new Date(from + 'T00:00:00'); d.setDate(d.getDate() + k);
    if (!S.log[dayStr(d)]) month++;
  }
  return { now, month };
}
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
  await ensureMine();
  const st = stats();
  const newLeft = Math.max(0, S.perDay - (S.newToday?.[today()] || 0));
  const nMine = Math.min(Math.max(0, MINE_PER_DAY - (S.mineToday?.[today()] || 0)), mineNew().length);
  const nNew = Math.min(newLeft, fresh().filter((x) => !x.mine).length) + nMine;
  const byLv = [1, 2, 3, 4, 5, 6].map((l) => {
    const all = LIST.filter((x) => x.l === l);
    const got = all.filter((x) => (S.words[x.w]?.[0] || 0) >= MASTER).length;
    const seen = all.filter((x) => S.words[x.w]).length;
    return { l, all: all.length, got, seen };
  });
  const sk = streak();
  const streakHtml = (n) => {
    const b = breaks();
    if (!n && !b.now && !b.month) return '';
    return `<span class="v7-streak">${n ? `連續 ${n} 天` : '連續 0 天'}${b.now ? `<small>已經中斷 ${b.now} 天</small>` : b.month ? `<small>這 30 天中斷 ${b.month} 天</small>` : ''}</span>`;
  };
  box.innerHTML = `<section class="v7-card">
    <div class="v7-head"><div><h2>7000 單字測驗</h2><p class="muted">大考中心高中英文參考詞彙表 6 個級別（含國中小 2000 字），照遺忘曲線安排複習</p></div>${streakHtml(sk)}</div>
    <div class="v7-today">
      <div><b>${Math.min(st.due, 60)}</b><span>今天要複習</span></div>
      <div><b>${nNew || (S.newToday?.[today()] ? '✓' : 0)}</b><span>${nNew || !S.newToday?.[today()] ? '今天的新單字' : `新單字 ${S.newToday[today()]} 個完成`}</span></div>
      <div><b>${st.master}</b><span>已經記住</span></div>
    </div>
    ${mineList().length ? `<p class="muted v7-mine">單字本 ${mineList().length} 個字也會照遺忘曲線出題${nMine ? `，今天有 ${nMine} 個新字` : ''}（一天最多 ${MINE_PER_DAY} 個新字）</p>` : ''}
    ${(() => { const r = loadRun(); return r ? `<button class="btn accent big v7-go" data-v7="start">繼續今天的單字測驗（做到第 ${(r.before || 0) + r.i + 1}／${(r.before || 0) + r.queue.length} 題）</button>` : `<button class="btn accent big v7-go" data-v7="start" ${st.due || nNew ? '' : 'disabled'}>${st.due || nNew ? '開始今天的單字測驗' : '今天的單字都做完了'}</button>`; })()}
    ${Object.keys(S.hist).length ? '<button class="btn v7-go v7-review" data-v7="hist">看我前幾天考過的單字</button>' : ''}
    <details class="v7-more" ${moreOpen ? 'open' : ''}><summary>要考哪幾級、每天幾個新單字</summary>
      <div class="v7-lv">${byLv.map((x) => `<label class="v7-lvrow"><input type="checkbox" data-v7lv="${x.l}" ${S.levels.includes(x.l) ? 'checked' : ''}><span class="v7-lvname"><b>${LV_NAME[x.l]}</b><small>${LV_NOTE[x.l]}</small></span><span class="v7-bar"><i style="width:${(x.got / x.all) * 100}%"></i><em style="width:${(x.seen / x.all) * 100}%"></em></span><span class="v7-num">${x.got}／${x.all}</span></label>`).join('')}</div>
      <label class="v7-per">每天新單字 <select data-v7="per">${[5, 10, 15, 20, 30, 50].map((n) => `<option ${n === S.perDay ? 'selected' : ''}>${n}</option>`).join('')}</select> 個</label>
      <p class="muted v7-note">深色長條是已經記住的字（連續答對、撐過 15 天的複習），淺色是學過的字。學過的字會在第 1、2、4、7、15、30 天回來考，答錯就從明天重新開始。學測主要考第 1～5 級。</p>
    </details>
  </section>
  ${sceneCard()}`;
  box.querySelector('.v7-more').addEventListener('toggle', (e) => (moreOpen = e.target.open));
  box.onclick = (e) => {
    const scb = e.target.closest('[data-v7scene]');
    if (scb) return openScene(scb.dataset.v7scene);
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

// ---------- 場景單字：依生活場景分類，每天 1～2 個場景，學完照遺忘曲線複習 ----------
// 詞彙空間接手複習排程後，場景的進度改看詞彙空間的紀錄
let PROG = null;
export function setProgressSource(fn) { PROG = fn; }
const prog = (w) => (PROG ? PROG(w) : S.words[w]);
const sceneStat = (sc) => {
  const got = sc.items.filter((x) => prog(x.w)).length;
  const master = sc.items.filter((x) => prog(x.w)?.[0] >= MASTER).length;
  return { got, master, all: sc.items.length };
};
function sceneCard() {
  if (!SCN?.scenes?.length) return '';
  const next = SCN.scenes.find((sc) => sceneStat(sc).got < sc.items.length);
  return `<section class="v7-card v7-scenes"><div class="v7-head"><div><h2>場景單字</h2><p class="muted">依生活場景記單字：同一個場景的字一起學，比一個一個背更好記。建議每天 1～2 個場景，學過的字會照遺忘曲線回來複習。</p></div></div>
    ${SCN.groups.map((g) => { const list = SCN.scenes.filter((sc) => sc.group === g.id); return list.length ? `<div class="v7-sgroup"><b>${esc(g.name)}</b><div class="v7-schips">${list.map((sc) => { const st = sceneStat(sc); return `<button class="v7-schip${st.got === st.all ? ' done' : ''}${sc === next ? ' next' : ''}" data-v7scene="${sc.id}"><span class="v7-sicon">${sc.icon}</span><span><b>${esc(sc.name)}</b><small>${st.got === st.all ? '<span class="done-pill">✓ 已學完</span>' : st.got ? `學了 ${st.got}／${st.all}` : `${st.all} 個字`}</small>${sc === next ? '<small class="v7-snext">建議今天學這個</small>' : ''}</span></button>`; }).join('')}</div></div>` : ''; }).join('')}
  </section>`;
}
let sceneOpen = null;
export function openScene(id) {
  const sc = SCN.scenes.find((x) => x.id === id);
  if (!sc) return;
  sceneOpen = id;
  openOverlay();
  const st = sceneStat(sc);
  const nNew = sc.items.filter((x) => !prog(x.w)).length;
  $('#v7-run').innerHTML = `<div class="v7-box">
    <div class="v7-top"><button class="btn subtle" data-v7="close">回首頁</button><b class="v7-htitle">${sc.icon} ${esc(sc.name)}</b></div>
    <p class="muted v7-hsum">${esc(sc.desc)}。共 ${st.all} 個字，學過 ${st.got} 個、記住 ${st.master} 個。先把整頁看一遍、每個字點一下聽發音並跟著唸，再按「開始學」測驗。</p>
    <div class="v7-hbtns"><button class="btn accent" data-v7="scenelearn" ${nNew ? '' : 'disabled'}>${nNew ? `開始學（${nNew} 個新字）` : '這個場景都學過了'}</button><button class="btn" data-v7="scenepractice">全部練一次</button></div>
    <div class="v7-hlist">${sc.words.map((w, i) => { const x = sc.items[i]; const s = prog(x.w); return `<div class="v7-hrow v7-hrow2 v7-srow"><span class="v7-semoji" aria-hidden="true">${w.e}</span><div class="v7-hbody"><button class="v7-hword" data-v7say="${esc(x.h)}" data-v7lp="${esc(x.h)}"><span class="v7-hw"><b>${esc(w.w)}</b><small>${esc(w.k || '')}　${esc(posText(w.pos))}${x.l ? `　（7000 單字第 ${x.l} 級）` : ''}</small><span>${esc(w.zh)}</span></span><span class="v7-smark">${s ? (s[0] >= MASTER ? '記住了' : '學過') : ''}</span><span aria-hidden="true">🔊</span></button>${w.x ? `<div class="v7-hex"><p>${markWord(w.x[0], x.h, false)}</p><p class="v7-hzh">${esc(w.x[1])}</p><button class="btn subtle sm" data-v7say="${esc(w.x[0])}">🔊 聽例句</button></div>` : ''}</div></div>`; }).join('')}</div>
    <p class="muted v7-note">「開始學」的新字會加進遺忘曲線，在第 1、2、4、7、15、30 天跟 7000 單字一起回來複習；「全部練一次」不改變複習日期。點單字聽發音，長按查字典；例句可以反白看翻譯、按「聽例句」聽整句。</p></div>`;
}
function startScene(practiceAll) {
  const sc = SCN.scenes.find((x) => x.id === sceneOpen);
  if (!sc) return;
  if (PROG) { // 交給詞彙空間：同一套記憶方式和複習排程
    close();
    document.dispatchEvent(new CustomEvent('ws-start', { detail: { words: sc.items.map((x) => x.w), practice: !!practiceAll } }));
    return;
  }
  const items = practiceAll ? sc.items : sc.items.filter((x) => !S.words[x.w]);
  if (!items.length) return;
  run = { queue: shuffle(items.map((x) => ({ x, isNew: !practiceAll }))), i: 0, ok: 0, bad: 0, total: items.length, wrongAgain: [], scene: sc.id, practice: !!practiceAll };
  next();
}

// ---------- 測驗 ----------
const shuffle = (a) => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
function options(item, mode) {
  // 場景單字：錯的選項從同一個場景挑（例如廚房的字跟廚房的字比），比較有鑑別度
  const sc = run?.scene && SCN?.scenes.find((x) => x.id === run.scene);
  const same = sc ? sc.items.filter((x) => x !== item && zhOf(x) !== zhOf(item)) : [];
  const pool = same.length >= 3 ? same : item.l < 0
    ? LIST.filter((x) => x !== item && x.l > 0 && x.z !== item.z && (!item.p || x.p.split('/')[0] === item.p.split('/')[0])) // 單字本的字（不在 7000 字表）
    : LIST.filter((x) => x !== item && Math.abs(x.l - item.l) <= 1 && x.z !== item.z && x.p.split('/')[0] === item.p.split('/')[0]);
  const pick = shuffle(pool.slice()).slice(0, 3);
  while (pick.length < 3) pick.push(LIST[Math.floor(Math.random() * LIST.length)]);
  return shuffle([item, ...pick]).map((x) => ({ x, text: mode === 'en' ? zhOf(x) : x.w }));
}

// ---------- 今天的測驗做到哪：關掉 App 再打開，也能從同一題接著做 ----------
const RUN_KEY = 'ep-v7run';
function saveRun() {
  if (!run || run.scene || run.practice) return;
  try {
    localStorage.setItem(RUN_KEY, JSON.stringify({ day: today(), i: run.i, ok: run.ok, bad: run.bad, total: run.total, before: run.before || 0,
      wrongAgain: run.wrongAgain.map((q) => ({ w: q.x.w, isNew: q.isNew })),
      queue: run.queue.map((q) => ({ w: q.x.w, isNew: q.isNew, retry: q.retry, mode: q.mode, ex: q.ex, answered: q.answered, right: q.right, typed: q.typed, opts: q.opts?.map((o) => [o.x.w, o.text]) })) }));
  } catch {}
}
function loadRun() {
  try {
    const d = JSON.parse(localStorage.getItem(RUN_KEY) || 'null');
    if (!d || d.day !== today()) return null;
    const by = new Map(LIST.map((x) => [x.w, x]));
    const queue = d.queue.map((q) => (by.has(q.w) ? { ...q, x: by.get(q.w), opts: q.opts?.filter(([w]) => by.has(w)).map(([w, text]) => ({ x: by.get(w), text })) } : null)).filter(Boolean);
    if (!queue.length || d.i >= queue.length) return null;
    return { queue, i: d.i, ok: d.ok, bad: d.bad, total: d.total, before: d.before, wrongAgain: d.wrongAgain.filter((q) => by.has(q.w)).map((q) => ({ x: by.get(q.w), isNew: q.isNew })) };
  } catch {
    return null;
  }
}
const clearRun = () => { try { localStorage.removeItem(RUN_KEY); } catch {} };

// ---------- 單字本（自己加的字）也照遺忘曲線排進每天的測驗 ----------
const MINE_PER_DAY = 10; // 單字本的新字一天最多排幾個（不佔 7000 單字的每日新字額度）
const mineList = () => Object.entries(state.vocab || {}).filter(([, v]) => v.custom).map(([w]) => w);
async function ensureMine() {
  const byW = new Map(LIST.map((x) => [x.w.toLowerCase(), x]));
  for (const w of mineList()) {
    let x = byW.get(w);
    if (!x) {
      // 不在 7000 單字表裡的字或片語：用內建字典查中文、詞性、音標
      const d = await ctx.api.lookupOffline?.(w).catch(() => null);
      const zh = d?.zh?.[0];
      if (!zh?.text) continue; // 字典查不到中文，就沒辦法出選擇題
      const ZH_POS = { 名詞: 'n', 動詞: 'v', 及物動詞: 'vt', 不及物動詞: 'vi', 形容詞: 'adj', 副詞: 'adv', 介系詞: 'prep', 連接詞: 'conj', 代名詞: 'pron', 感嘆詞: 'int' };
      const pz = (zh.pos || '').replace(/[.\s]/g, '');
      x = { w, h: w, p: ZH_POS[pz] || pz.replace(/[^a-z]/gi, '') || '', l: -1, z: zh.text.split(/[;；]/).slice(0, 2).join('、').slice(0, 40), k: d.phon ? `[${d.phon}]` : '' };
      LIST.push(x);
      byW.set(w, x);
    }
    x.mine = true;
  }
}
const mineNew = () => LIST.filter((x) => x.mine && !S.words[x.w]);

async function start() {
  await ensureMine();
  const saved = loadRun();
  if (saved) {
    run = saved;
    openOverlay();
    return next();
  }
  const rev = due().sort((a, b) => S.words[a.w][1].localeCompare(S.words[b.w][1])).slice(0, 60);
  const newLeft = Math.max(0, S.perDay - (S.newToday?.[today()] || 0));
  const nw = fresh().filter((x) => !x.mine).slice(0, newLeft); // 照級別、字母順序
  const mineLeft = Math.max(0, MINE_PER_DAY - (S.mineToday?.[today()] || 0));
  const mn = mineNew().slice(0, mineLeft);
  const queue = shuffle([...rev.map((x) => ({ x, isNew: false })), ...nw.map((x) => ({ x, isNew: true })), ...mn.map((x) => ({ x, isNew: true, mine: true }))]);
  if (!queue.length) return;
  // 今天已經做過的題數（中途按「結束」再進來時，進度從那裡接著算，不會又從 1 開始）
  const before = Object.keys(S.hist[today()] || {}).length;
  run = { queue, i: 0, ok: 0, bad: 0, total: queue.length, wrongAgain: [], before };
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
    bindLongPress(ov);
    ov.addEventListener('submit', (e) => {
      e.preventDefault();
      if (run && run.queue[run.i]?.mode === 'spell') answer(0, $('#v7-spell')?.value);
    });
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

// 考古題例句（手機版：data/v7000_ex.json.gz，從歷屆考卷找出這個字出現的句子）
let EX = null;
const exLoad = () => (EX ||= (window.EP_GZ || fetch)('data/v7000_ex.json').then((r) => (r.ok ? r.json() : {})).catch(() => ({})));
let EXD = {};
exLoad().then((d) => (EXD = d || {}));
const exs = (x) => EXD[x.w] || [];
// 場景單字的生活例句：可以反白翻譯、聽例句，中文按一下才顯示（先自己猜意思）
const lifeEx = (lx, h) => `<div class="v7-ex"><small>生活例句</small><p>${markWord(lx[0], h, false)}</p><div class="v7-exbtns"><button class="btn subtle sm" data-v7say="${esc(lx[0])}" aria-label="聽例句">🔊 聽例句</button><button class="btn subtle sm" data-v7zh="${esc(lx[1])}">看中文翻譯</button></div></div>`;
// 例句裡把這個字（含變化形）標出來／挖空
function markWord(sent, h, blank) {
  const w = h.toLowerCase().replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp(`\\b(${w}(?:s|es|ed|d|ing|er|est|ies|ied)?|${w.replace(/e$/, '')}ing|${w.replace(/y$/, '')}(?:ies|ied))\\b`, 'i');
  const m = sent.match(re);
  if (!m) return blank ? null : esc(sent);
  const i = m.index;
  return esc(sent.slice(0, i)) + (blank ? '<span class="v7-blank">＿＿＿＿</span>' : `<b>${esc(m[0])}</b>`) + esc(sent.slice(i + m[0].length));
}

// 題型：越熟的字考越難（看英文選中文 → 看中文選英文 → 聽發音選字 → 考古題例句填空 → 拼字）
function pickMode(q) {
  if (q.isNew || q.retry) return 'en';
  const lv = S.words[q.x.w]?.[0] || 0;
  const ex = exs(q.x).find((e) => markWord(e[1], q.x.h, true));
  const pool = lv <= 0 ? ['en', 'zh'] : lv === 1 ? ['zh', 'listen', 'en'] : lv === 2 ? ['listen', ex ? 'cloze' : 'zh', 'zh'] : [ex ? 'cloze' : 'listen', 'spell', 'listen'];
  return pool[Math.floor(Math.random() * pool.length)];
}
function next() {
  if (run.i >= run.queue.length) {
    if (run.wrongAgain.length) { // 答錯的字再考一次，直到答對
      run.queue.push(...run.wrongAgain.map((q) => ({ x: q.x, isNew: q.isNew, retry: true })));
      run.wrongAgain = [];
    } else return finish();
  }
  const q = run.queue[run.i];
  if (q.mode) { // 已經出過的題目（按「上一題」再回來、或關掉 App 重開接著做）：照原樣顯示，不重新出題
    saveRun();
    draw();
    if (q.answered == null && (q.mode === 'en' || q.mode === 'listen')) speak(q.x.h);
    return;
  }
  q.mode = pickMode(q);
  q.ex = q.mode === 'cloze' ? exs(q.x).find((e) => markWord(e[1], q.x.h, true)) : null;
  q.opts = q.mode === 'spell' ? [] : options(q.x, q.mode === 'en' ? 'en' : 'zh');
  q.answered = null;
  q.typed = '';
  saveRun();
  draw();
  if (q.mode === 'en' || q.mode === 'listen') speak(q.x.h);
  if (q.mode === 'spell') setTimeout(() => $('#v7-spell')?.focus(), 50);
}

function questionHtml(q) {
  const pos = `<div class="v7-pos">${esc(posText(q.x.p))}</div>`;
  if (q.mode === 'en') return `<button class="v7-word" data-v7="say">${esc(q.x.w)} <span aria-hidden="true">🔊</span></button>${q.x.k ? `<div class="v7-kk">${esc(q.x.k)}</div>` : ''}${pos}<p class="muted">選出正確的中文意思</p>`;
  if (q.mode === 'zh') return `<div class="v7-zh">${esc(zhOf(q.x))}</div>${pos}<p class="muted">選出正確的英文單字</p>`;
  if (q.mode === 'listen') return `<button class="v7-listen" data-v7="say" aria-label="再聽一次">🔊</button><p class="muted">聽發音，選出你聽到的單字（可以再按一次喇叭）</p>`;
  if (q.mode === 'cloze') return `<div class="v7-cloze">${markWord(q.ex[1], q.x.h, true)}</div><div class="v7-src">${esc(q.ex[0])} 考古題</div><p class="muted">選出空格裡的單字（可能要變化成適當的形式）</p>`;
  return `<div class="v7-zh">${esc(zhOf(q.x))}</div>${pos}<button class="btn subtle" data-v7="say">🔊 聽發音</button><p class="muted">拼出這個英文單字（第一個字母是 ${esc(q.x.h[0])}，共 ${q.x.h.length} 個字母）</p>`;
}
function draw() {
  const q = run.queue[run.i];
  const n = Math.min(run.i + 1, run.queue.length);
  const s = S.words[q.x.w];
  const done = q.answered != null;
  const lx = (run.scene && q.x.sxBy?.[run.scene]) || (!exs(q.x)[0] && q.x.sx) || null; // 場景單字用生活例句
  const ex = lx ? null : exs(q.x)[0];
  $('#v7-run').innerHTML = `<div class="v7-box">
    <div class="v7-top"><button class="btn subtle" data-v7="close">結束</button>${run.i > 0 ? '<button class="btn subtle" data-v7="prev" aria-label="回到上一題">← 上一題</button>' : ''}<span class="v7-prog"><i style="width:${(((run.before || 0) + run.i) / ((run.before || 0) + run.queue.length)) * 100}%"></i></span><span class="muted">${(run.before || 0) + n}／${(run.before || 0) + run.queue.length}</span>${done ? '<button class="btn accent" data-v7="next">下一題</button>' : ''}</div>
    <div class="v7-tags"><span class="v7-tag">${run.scene ? esc(SCN.scenes.find((x) => x.id === run.scene)?.name || '') : q.x.l < 0 ? '單字本' : LV_NAME[q.x.l]}</span>${q.x.mine && q.x.l >= 0 && !run.scene ? '<span class="v7-tag">單字本</span>' : ''}${q.isNew && !q.retry ? '<span class="v7-tag new">新單字</span>' : q.retry ? '<span class="v7-tag again">再考一次</span>' : `<span class="v7-tag">複習第 ${(s?.[0] || 0) + 1} 次</span>`}<span class="v7-tag">${{ en: '看英文選中文', zh: '看中文選英文', listen: '聽音選字', cloze: '例句填空', spell: '拼字' }[q.mode]}</span></div>
    <div class="v7-q">${questionHtml(q)}</div>
    ${q.mode === 'spell'
      ? `<form class="v7-spellbox" data-v7form><input id="v7-spell" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" inputmode="latin" value="${esc(q.typed)}" ${done ? 'disabled' : ''} placeholder="在這裡輸入英文"><button class="btn accent" ${done ? 'disabled' : ''}>確定</button></form>${done && !q.right ? `<p class="v7-yours">你拼的是：<s>${esc(q.typed || '（空白）')}</s></p>` : ''}`
      : `<div class="v7-opts">${q.opts.map((o, i) => {
        let cls = '';
        if (done) cls = o.x === q.x ? 'ok' : i === q.answered ? 'bad' : 'dim';
        return done ? `<div class="v7-opt opt-done ${cls}">${esc(o.text)}</div>` : `<button class="v7-opt" data-v7opt="${i}">${esc(o.text)}</button>`;
      }).join('')}</div>`}
    ${done ? `<div class="v7-fb ${q.right ? 'ok' : 'bad'}"><b>${q.right ? '答對了！' : run.practice ? '答錯了' : '答錯了，明天會再考這個字'}</b>
      <div class="v7-ans"><button class="v7-word sm" data-v7="say">${esc(q.x.w)} 🔊</button>${q.x.k ? `<span class="v7-kk">${esc(q.x.k)}</span>` : ''}</div><div class="v7-pos sm">${esc(posText(q.x.p))}</div><div class="v7-zhans">${esc(q.x.z)}</div>
      ${state.vocab?.[q.x.h.toLowerCase()]?.custom ? '<p class="v7-booked">✓ 已在單字本</p>' : `<button class="btn subtle sm v7-addbook" data-v7add="${esc(q.x.h.toLowerCase())}">＋ 加入單字本</button>`}
      ${lx ? lifeEx(lx, q.x.h) : ''}
      ${ex ? `<div class="v7-ex"><small>考古題例句・${esc(ex[0])}</small><p>${markWord(ex[1], q.x.h, false)}</p><div class="v7-exbtns"><button class="btn subtle sm" data-v7say="${esc(ex[1])}" aria-label="聽例句">🔊 聽例句</button>${ex[2] ? `<button class="btn subtle sm" data-v7zh="${esc(ex[2])}">看中文翻譯</button>` : `<button class="btn subtle sm" data-v7tr="${esc(ex[1])}">看中文翻譯</button>`}</div></div>` : ''}
      <p class="muted">${run.practice ? '練習模式不會改變複習日期' : q.right ? `下次在 ${S.words[q.x.w][1].slice(5).replace('-', '/')} 複習` : '等一下這一輪最後會再考一次'}</p>
      <button class="btn accent big" data-v7="next">下一題</button></div>` : ''}
  </div>`;
}

function showFeedback() {
  setTimeout(() => $('#v7-run .v7-fb')?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }), 30);
}
function answer(i, typed) {
  const q = run.queue[run.i];
  if (q.answered != null) return;
  q.answered = i;
  if (q.mode === 'spell') {
    q.typed = (typed || '').trim();
    const ok = new Set(q.x.w.toLowerCase().replace(/\(.*?\)/g, '').split('/').map((x) => x.trim()));
    q.right = ok.has(q.typed.toLowerCase());
  } else q.right = q.opts[i].x === q.x;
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
    if (q.isNew && !run.scene && q.x.mine && q.x.l < 0) (S.mineToday ||= {})[today()] = (S.mineToday[today()] || 0) + 1;
    else if (q.isNew && !run.scene) (S.newToday ||= {})[today()] = (S.newToday[today()] || 0) + 1;
    S.log[today()] = (S.log[today()] || 0) + 1;
    for (const k of Object.keys(S.newToday || {})) if (k < addDays(-7)) delete S.newToday[k];
    for (const k of Object.keys(S.mineToday || {})) if (k < addDays(-7)) delete S.mineToday[k];
  } else if (!q.right) run.wrongAgain.push({ x: q.x, isNew: q.isNew });
  if (run.practice && !q.retry) q.right ? run.ok++ : (run.bad++, run.wrongAgain.push({ x: q.x, isNew: false }));
  if (!q.retry && !run.practice) {
    const h = (S.hist[today()] ||= {});
    if (!(w in h)) h[w] = q.right;
    for (const k of Object.keys(S.hist)) if (k < addDays(-30)) delete S.hist[k];
  }
  saveRun();
  toWrongbook(q); // 答錯的字自動進「錯題」（單字本不會自動加，要自己按「加入單字本」）
  save();
  draw();
  showFeedback();
}

function finish() {
  const st = stats();
  if (!run.scene && !run.practice) clearRun();
  if (!run.practice) markDaily('words'); // 今日任務：做完一整輪（今天的單字測驗或一個場景）才打勾
  if (run.scene) {
    const sc = SCN.scenes.find((x) => x.id === run.scene);
    $('#v7-run').innerHTML = `<div class="v7-box v7-done"><h2>${sc.icon} ${esc(sc.name)}：${run.practice ? '練習' : '學習'}完成！</h2>
      <div class="v7-today"><div><b>${run.ok}</b><span>第一次就答對</span></div><div><b>${run.bad}</b><span>答錯</span></div><div><b>${sceneStat(sc).got}／${sc.items.length}</b><span>這個場景學過</span></div></div>
      <p class="muted">${run.practice ? '練習不會改變複習日期。' : '這些字會照遺忘曲線，跟 7000 單字一起在每天的測驗裡回來複習。'}</p>
      <button class="btn big" data-v7="sceneback">回到這個場景</button><button class="btn accent big" data-v7="close">回首頁</button></div>`;
    return;
  }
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
  const ab = e.target.closest('[data-v7add]');
  if (ab) {
    const w = ab.dataset.v7add;
    ab.disabled = true;
    ctx.api.addCustomWord?.(w).then((v) => { state.vocab[w] = v; ab.outerHTML = '<p class="v7-booked">✓ 已加入單字本</p>'; }).catch(() => (ab.disabled = false));
    return;
  }
  const zb = e.target.closest('[data-v7zh]');
  if (zb) return void (zb.outerHTML = `<p class="v7-extr">${esc(zb.dataset.v7zh)}</p>`);
  const tr = e.target.closest('[data-v7tr]');
  if (tr) {
    tr.disabled = true;
    tr.textContent = '翻譯中…';
    // 失敗時可以再按一次重試（翻譯網站偶爾會擋或網路不穩）
    ctx.api.translateText(tr.dataset.v7tr).then((z) => { if (!z) throw 0; tr.outerHTML = `<p class="v7-extr">${esc(z)}</p>`; }).catch(() => { tr.disabled = false; tr.textContent = '翻譯失敗，按這裡重試'; });
    return;
  }
  const day = e.target.closest('[data-v7day]');
  if (day) return (histDay = day.dataset.v7day), openHist();
  const say = e.target.closest('[data-v7say]');
  if (say) return pressed ? (pressed = false) : speak(say.dataset.v7say); // 長按已經跳到字典，就不要再唸
  const pb = e.target.closest('[data-v7="practice"]');
  if (pb) return practice(pb.dataset.only);
  const a = e.target.closest('[data-v7]')?.dataset.v7;
  if (a === 'say') return speak(run?.queue[run.i]?.x.h || '');
  if (a === 'next') return run.i++, next();
  if (a === 'prev') return run.i > 0 && (run.i--, saveRun(), draw());
  if (a === 'close') return close();
  if (a === 'hist') return (histDay = today()), openHist();
  if (a === 'scenelearn') return startScene(false);
  if (a === 'scenepractice') return startScene(true);
  if (a === 'sceneback') return openScene(sceneOpen);
}

// ---------- 答錯的字收進「錯題」（考點：7000 單字），答對 3 次算學會 ----------
function toWrongbook(q) {
  if (q.retry) return;
  const L = 'ABCD';
  const opts = q.opts.length ? q.opts : options(q.x, 'zh');
  const optMap = Object.fromEntries(opts.map((o, i) => [L[i], o.text]));
  const ans = L[opts.findIndex((o) => o.x === q.x)];
  const now = new Date().toISOString();
  const item = { correct: q.right, paperId: 'v7000', title: '7000 單字測驗', year: null, q: q.x.w, section: '7000 單字',
    stem: q.mode === 'en' ? `${q.x.w} ${q.x.k || ''}　${posText(q.x.p)}　的中文意思是？` : `「${zhOf(q.x)}」（${posText(q.x.p)}）的英文是？`,
    options: optMap, answer: ans, mine: q.opts.length ? L[q.answered] : '', category: run?.scene ? '場景單字' : '7000 單字', detail: zhOf(q.x), words: [q.x.h], lastWrong: now, addedAt: now };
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
    <p class="muted v7-hsum">${label(histDay)}考了 ${ws.length} 個字，答錯 ${ws.filter(([, ok]) => !ok).length} 個。點單字聽發音，長按單字查字典；例句可以反白看翻譯。</p>
    <div class="v7-hbtns"><button class="btn accent" data-v7="practice" data-only="wrong" ${ws.some(([, ok]) => !ok) ? '' : 'disabled'}>只練答錯的字</button><button class="btn" data-v7="practice" data-only="all">全部再練一次</button></div>
    <div class="v7-hlist">${ws.map(([w, ok]) => { const x = item(w); const ex = exs(x)[0]; return x ? `<div class="v7-hrow v7-hrow2 ${ok ? '' : 'bad'}"><span class="v7-hmark">${ok ? '✓' : '✗'}</span><div class="v7-hbody"><button class="v7-hword" data-v7say="${esc(x.h)}" data-v7lp="${esc(x.h)}"><span class="v7-hw"><b>${esc(x.w)}</b><small>${esc(x.k || '')}　${esc(posText(x.p))}</small><span>${esc(x.z)}</span></span><span aria-hidden="true">🔊</span></button>${ex ? `<div class="v7-hex"><p>${markWord(ex[1], x.h, false)}<small>（${esc(ex[0])}）</small></p><button class="btn subtle sm" data-v7say="${esc(ex[1])}">🔊 聽例句</button></div>` : ''}</div></div>` : ''; }).join('')}</div>
    <p class="muted v7-note">「再練一次」不會改變遺忘曲線的複習日期，只是讓你多練習。</p></div>`;
}
// 長按考過的字：跳到字典，打開這個字的解釋
function openInDict(word) {
  close();
  $('[data-tab="dict"]')?.click();
  const w = word.toLowerCase();
  let tries = 0;
  const go = () => {
    const inp = $('#word-q');
    if (!inp) return ++tries < 20 && setTimeout(go, 100);
    inp.value = w;
    inp.dispatchEvent(new Event('input', { bubbles: true }));
    const pick = () => {
      const b = $(`.wl-list [data-word="${CSS.escape(w)}"]`) || $('.wl-list .witem');
      if (b) b.click();
      else if (++tries < 30) setTimeout(pick, 150);
    };
    setTimeout(pick, 200);
  };
  setTimeout(go, 80);
}
let pressT = null, pressed = false, pressXY = null;
function bindLongPress(ov) {
  ov.addEventListener('pointerdown', (e) => {
    const row = e.target.closest('[data-v7lp], button.v7-hrow');
    if (!row) return;
    pressed = false;
    pressXY = [e.clientX, e.clientY];
    pressT = setTimeout(() => {
      pressed = true;
      navigator.vibrate?.(15);
      openInDict(row.dataset.v7lp || row.dataset.v7say);
    }, 550);
  });
  const cancel = (e) => {
    if (pressT && (e.type !== 'pointermove' || Math.hypot(e.clientX - pressXY[0], e.clientY - pressXY[1]) > 10)) clearTimeout(pressT), (pressT = null);
  };
  for (const t of ['pointerup', 'pointercancel', 'pointermove', 'pointerleave']) ov.addEventListener(t, cancel);
  ov.addEventListener('contextmenu', (e) => e.target.closest('[data-v7lp], button.v7-hrow') && e.preventDefault());
}
function practice(only) {
  const ws = Object.entries(S.hist[histDay] || {}).filter(([, ok]) => only === 'all' || !ok).map(([w]) => LIST.find((x) => x.w === w)).filter(Boolean);
  if (!ws.length) return;
  run = { queue: shuffle(ws.map((x) => ({ x, isNew: false }))), i: 0, ok: 0, bad: 0, total: ws.length, wrongAgain: [], practice: true };
  next();
}

// ---------- 每週學習報告（我的成績頁最上面） ----------
export async function weekReport(box) {
  if (!box) return;
  try { await load(); } catch { return; }
  const days = [...Array(7)].map((_, k) => { const d = new Date(); d.setDate(d.getDate() - (6 - k)); return dayStr(d); });
  const prevDays = [...Array(7)].map((_, k) => { const d = new Date(); d.setDate(d.getDate() - (13 - k)); return dayStr(d); });
  const inWeek = (iso, set) => iso && set.includes(dayStr(new Date(iso)));
  const hist = state.history || [];
  const wk = hist.filter((r) => inWeek(r.date, days));
  const pw = hist.filter((r) => inWeek(r.date, prevDays));
  const avg = (a) => (a.length ? Math.round(a.reduce((x, r) => x + (r.percent || 0), 0) / a.length) : null);
  const mins = Math.round(wk.reduce((x, r) => x + (r.seconds || 0), 0) / 60);
  const wordsDone = days.reduce((x, d) => x + (S.log[d] || 0), 0);
  const newW = days.reduce((x, d) => x + (S.newToday?.[d] || 0), 0);
  const master = Object.values(S.words).filter((v) => v[0] >= MASTER).length;
  const book = Object.values(state.book || {});
  const newWrong = book.filter((i) => inWeek(i.lastWrong, days));
  const cats = {};
  for (const i of newWrong) cats[i.category] = (cats[i.category] || 0) + 1;
  const top = Object.entries(cats).sort((a, b) => b[1] - a[1]).slice(0, 3);
  const st = statsGet(), dl = dailyAll();
  const listenMin = Math.round(days.reduce((x, d) => x + (st[d]?.listen || 0), 0) / 60);
  const prevListen = Math.round(prevDays.reduce((x, d) => x + (st[d]?.listen || 0), 0) / 60);
  const lessonsN = days.reduce((x, d) => x + (st[d]?.lessons || 0), 0);
  const mineN = days.reduce((x, d) => x + (S.mineToday?.[d] || 0), 0);
  // 每天的練習量：單字題數＋聽的分鐘數＋教學課數×10＋考卷份數×20
  const act = days.map((d) => (S.log[d] || 0) + Math.round((st[d]?.listen || 0) / 60) + (st[d]?.lessons || 0) * 10 + hist.filter((r) => inWeek(r.date, [d])).length * 20 + (dl[d] ? Object.keys(dl[d]).length : 0));
  const mx = Math.max(1, ...act);
  const activeDays = act.filter(Boolean).length;
  const a = avg(wk), b = avg(pw);
  const wd = ['日', '一', '二', '三', '四', '五', '六'];
  const wdOf = (d) => wd[new Date(d + 'T00:00:00').getDay()];
  const missed = days.slice(0, -1).filter((d, k) => !act[k]).map((d) => '週' + wdOf(d));
  const full = days.filter((d) => dl[d] && ['words', 'listen', 'lesson'].every((k) => dl[d][k])).length;
  box.innerHTML = `<section class="wr">
    <div class="wr-h"><b>這 7 天的學習報告</b><span class="muted">${+days[0].slice(5, 7)}/${+days[0].slice(8)}～${+days[6].slice(5, 7)}/${+days[6].slice(8)}・有練習 ${activeDays} 天${full ? `・今日任務全部完成 ${full} 天` : ''}</span></div>
    <div class="wr-grid">
      <div><b>${newW + mineN}</b><span>新學的單字${mineN ? `（含單字本 ${mineN} 個）` : ''}，共記住 ${master} 個</span></div>
      <div><b>${wordsDone}</b><span>單字測驗題數</span></div>
      <div><b>${listenMin}</b><span>聽／看了幾分鐘${prevListen ? `（上週 ${prevListen}）` : ''}</span></div>
      <div><b>${lessonsN}</b><span>完成的教學課</span></div>
      <div><b>${wk.length}</b><span>寫了幾份考卷</span></div>
      <div><b>${a == null ? '－' : a + '%'}</b><span>平均得分${a != null && b != null ? `（上週 ${b}%${a > b ? '，進步了！' : ''}）` : ''}</span></div>
    </div>
    <div class="wr-bars">${act.map((v, k) => `<div><i style="height:${Math.round((v / mx) * 48)}px" class="${v ? '' : 'zero'}"></i><small>${wdOf(days[k])}</small></div>`).join('')}</div>
    <p class="wr-note">${missed.length ? `${missed.join('、')}沒有練習。` : activeDays >= 6 ? '這週每天都有練習，很棒！' : ''}${newWrong.length ? `這週多了 ${newWrong.length} 題錯題，最常錯的是：${top.map(([c, n]) => `<b>${esc(c)}</b>（${n} 題）`).join('、')}。到「錯題練習」選這個考點多練幾次。` : ''}${mins ? `考卷作答時間共 ${mins} 分鐘。` : ''}</p>
  </section>`;
}

// 給詞彙空間用：7000 單字、場景單字、單字本的字，和以前的複習紀錄（搬過去用）
export async function v7Data() {
  await load();
  await ensureMine().catch(() => {});
  await exLoad();
  EXD = (await exLoad()) || {};
  return { LIST, SCN, S, EX: EXD, LV_NAME, LV_NOTE, MINE_PER_DAY };
}
