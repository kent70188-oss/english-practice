// 手機版「離線使用」：一次把字典、發音、例句語音、考卷存進手機；Podcast 可以一集一集下載。
// 存在瀏覽器的 Cache Storage（ep-offline），service worker（sw.js）沒網路時從這裡拿。
const OFF = 'ep-offline';
const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const mb = (n) => (n >= 1e9 ? `${(n / 1e9).toFixed(1)} GB` : `${Math.max(1, Math.round(n / 1e6))} MB`);
const MEDIA = '../english-practice-media/'; // 音檔倉庫（例句語音、考卷聽力）
const dataUrl = (f) => new URL(f.split('/').map(encodeURIComponent).join('/'), location.href).href;

// 自動更新一次只抓一個、手指停下來才抓、每次打開最多抓這麼多：書庫一天可能換上萬個檔案，
// 以前一打開就同時抓 4 個、幾百 MB，看書看到一半 iPhone 記憶體不夠會把 App 關掉（使用者 2026-12-25 回報閃退）
const SOFT = { files: 800, bytes: 30e6 };
let touched = 0;
for (const t of ['touchstart', 'touchmove', 'scroll', 'keydown']) addEventListener(t, () => (touched = Date.now()), { capture: true, passive: true });
// 正在看文章、播放音檔影片、切到背景、手指剛動過：都先不要下載（2026-12-25 又回報看書時閃退）
const using = () => !!$('#view-read:not(.hidden) .rd-art') || [...document.querySelectorAll('audio, video')].some((m) => !m.paused);
const busyUser = () => document.hidden || Date.now() - touched < 2500 || using();
const calm = async () => { while (!job.stop && busyUser()) await new Promise((r) => setTimeout(r, 1500)); };

let manifest = null;
const job = { pack: null, stop: false, done: 0, total: 0, fail: 0 };

async function loadManifest() {
  if (manifest) return manifest;
  const r = await fetch('data/offline.json', { cache: 'no-cache' });
  if (!r.ok) throw new Error('讀不到離線清單');
  const m = await r.json();
  for (const p of m.packs) p.files = p.files.map((f) => (p.base || (/^exsay\//.test(f) || (p.id === 'papers' && /^media\//.test(f)) ? MEDIA : 'data/')) + f); // 從這裡開始都是完整的相對路徑（舊清單沒有 base，搬走的音檔也要到音檔倉庫找）
  return (manifest = m);
}
// 「已經存了什麼」的清單：每一包一份 {檔案: 大小}，另外記每一包有幾個、自己下載了哪些集數。
// 絕對不要用 caches.keys() 去數 ep-offline：五萬多個檔案時電腦上的 Chrome 直接失敗（Operation too large），iPhone 會閃退。
const META = 'ep-off-meta', note = (k) => new URL('data/__have/' + k, location.href).href, OLD = new URL('data/__sizes', location.href).href;
const readNote = async (k) => { const r = await (await caches.open(META)).match(k); return r ? r.json().catch(() => null) : null; };
const saveNote = async (k, v) => (await caches.open(META)).put(k, new Response(JSON.stringify(v))).catch(() => {});
const packHave = async (id) => (await readNote(note(id))) || {};
let counts = null, own = null; // {包: 幾個}、Set(自己下載的集數)
const savePack = async (p, h) => { await saveNote(note(p.id), h); counts[p.id] = p.files.reduce((n, f) => n + (f in h), 0); await saveNote(note('_n'), counts); };
let readying = null;
// 第一次用新的記法：把舊的大小清單（一整份）分成每一包一份，只做一次
const ready = (m) => (readying ||= (async () => {
  own = new Set((await readNote(note('_own'))) || []);
  counts = await readNote(note('_n'));
  if (counts) return;
  counts = {};
  const was = await readNote(OLD);
  if (was) {
    for (const p of m.packs) { const h = {}; for (const f of p.files) { const u = dataUrl(f); if (was[u] != null) (h[f] = was[u]), delete was[u]; } await savePack(p, h); }
    await saveNote(note('_gone'), Object.keys(was)); // 清單上已經沒有的，之後慢慢刪
    await (await caches.open(META)).delete(OLD);
  } else await saveNote(note('_n'), counts);
})().catch((e) => { readying = null; throw e; }));

// 音檔、考卷 PDF 搬到另一個倉庫以前的位置
const oldPlace = (f) => (f.startsWith(MEDIA) ? 'data/' + f.slice(MEDIA.length) : null);
// 省空間：網站已經沒有的舊檔案刪掉（不會動到還要用的檔案，也不會動到自己下載的 Podcast 集數）
async function tidy(m) {
  if (m.packs.reduce((n, p) => n + p.files.length, 0) < 500 || !m.packs.every((p) => p.sizes?.length === p.files.length)) return; // 清單不完整就不動
  const gone = new Set((await readNote(note('_gone'))) || []);
  const n0 = gone.size;
  for (const p of m.packs) {
    const h = await packHave(p.id), now = new Set(p.files), dead = Object.keys(h).filter((f) => !now.has(f));
    if (!dead.length) continue;
    for (const f of dead) gone.add(dataUrl(f)), delete h[f];
    await saveNote(note('_gone'), [...gone]);
    await savePack(p, h);
  }
  if (!gone.size) return;
  const want = new Set(), c = await caches.open(OFF);
  for (const p of m.packs) for (const f of p.files) { want.add(dataUrl(f)); const o = oldPlace(f); if (o) want.add(dataUrl(o)); } // 搬家的先留著，等一下直接搬
  let n = 0;
  for (const u of [...gone]) { if (!want.has(u)) { await calm(); await c.delete(u); } gone.delete(u); if (++n % 200 === 0) await saveNote(note('_gone'), [...gone]); }
  if (n || n0) await saveNote(note('_gone'), []);
}
// 清單上沒記到的：下載前先看手機裡是不是其實已經有（一次只看一個）
async function already(c, seen, f, size) {
  let r = await c.match(dataUrl(f));
  if (!r) {
    const o = oldPlace(f), was = o && (await c.match(dataUrl(o)));
    if (!was) return false;
    await c.put(dataUrl(f), was); await c.delete(dataUrl(o));
    r = await c.match(dataUrl(f));
  }
  const n = (!r.headers.get('Content-Encoding') && Number(r.headers.get('Content-Length'))) || (await r.blob()).size;
  if (size != null && n !== size) return false;
  await seen.delete(dataUrl(f)); // 以前同一個檔案存了兩份
  return true;
}

// ---------- 整包下載 ----------
async function downloadPack(p, { quiet = false, refresh = false, soft = null } = {}) {
  const want = new Map(p.files.map((f, i) => [f, p.sizes?.[i]])), c = await caches.open(OFF);
  let have = await packHave(p.id);
  const one = p.files.find((f) => f in have);
  if (one && !(await c.match(dataUrl(one)))) have = {}; // 手機把檔案清掉了，清單不能信
  // 基本資料（節目清單等）一天會變很多次，半天更新一次就好，不看大小
  const changed = (f) => p.id !== 'core' && want.get(f) != null && have[f] !== want.get(f);
  // refresh：連已經有的也重抓一次（基本資料每天會更新，例如例句翻譯、節目清單）
  const todo = refresh ? p.files.slice() : p.files.filter((f) => !(f in have) || changed(f));
  if (!todo.length) { if (counts[p.id] !== p.files.length) await savePack(p, have); return render(); }
  Object.assign(job, { pack: p.id, stop: false, done: p.files.length - todo.length, total: p.files.length, fail: 0 });
  navigator.storage?.persist?.().catch(() => {});
  render();
  let i = 0, bad = 0;
  const seen = await caches.open('ep-data');
  const worker = async () => {
    while (i < todo.length && !job.stop) {
      if (soft) { await calm(); if (job.stop || soft.files <= 0 || soft.bytes <= 0) return; }
      if (!soft) while (!job.stop && using()) await new Promise((r) => setTimeout(r, 1500)); // 自己按的下載：看文章、播放時也先停，看完接著抓
      if (job.stop || i >= todo.length) return;
      const f = todo[i++];
      try {
        if (!(f in have) && !refresh && (await already(c, seen, f, want.get(f)))) { have[f] = want.get(f) ?? 0; if (++job.done % 20 === 0) progress(); if (job.done % 200 === 0) await savePack(p, have); continue; }
        if (soft) soft.files--, (soft.bytes -= want.get(f) || 0);
        const res = await fetch(dataUrl(f), { cache: 'no-cache', headers: { 'x-ep-off': '1' } });
        if (!res.ok) throw new Error(res.status);
        await c.put(dataUrl(f), res);
        await seen.delete(dataUrl(f));
        have[f] = want.get(f) ?? 0; bad = 0;
      } catch (e) {
        job.fail++;
        if (++bad >= 12) job.stop = job.broke = true; // 網路斷了：不要把剩下幾萬個都試一遍
        if (e?.name === 'QuotaExceededError') (job.stop = true), (job.full = true);
      }
      job.done++;
      if (job.done % 20 === 0 || job.done === job.total) progress();
      if (job.done % 100 === 0) await savePack(p, have); // 中途被關掉，下次從這裡接著抓
    }
  };
  await Promise.all(soft ? [worker()] : [worker(), worker(), worker(), worker()]); // 自己按下載：同時抓 4 個
  await savePack(p, have);
  const stopped = job.stop;
  job.pack = null;
  await render();
  if (job.full) return (job.full = false), (auto.off = true), alert('手機空間不夠，沒辦法再存了。可以先刪掉其他不用的離線資料。');
  if (quiet) return !stopped;
  if (!stopped && job.fail) alert(`「${p.name}」有 ${job.fail} 個檔案沒下載成功，可以再按一次「繼續下載」補齊。`);
}
function progress() {
  const el = $('#off-prog');
  if (el) el.textContent = `${job.done}／${job.total}${job.fail ? `（${job.fail} 個失敗）` : ''}`;
  const bar = $('#off-bar i');
  if (bar) bar.style.width = `${(job.done / Math.max(1, job.total)) * 100}%`;
}

// 先放上次的樣子，不用等清單讀完（iPhone 上第一次讀暫存要好幾秒，畫面一直停在「讀取中…」）
const LAST = 'ep-off-last';
const lastBox = () => { try { return localStorage.getItem(LAST) || ''; } catch { return ''; } };
async function render() {
  const box = $('#off-box');
  if (!box) return;
  let m;
  try {
    m = await loadManifest();
  } catch {
    box.innerHTML = '<p class="muted">現在沒有網路，連上網路後才能下載離線資料。已經下載的照常可以用。</p>';
    return;
  }
  await ready(m);
  const est = (await navigator.storage?.estimate?.().catch(() => null)) || null;
  box.innerHTML = `<p class="muted off-note">沒網路也能開 App；想在沒網路的地方查字典、聽發音、做考卷，先在 Wi-Fi 下載。</p>
    ${(() => {
      const tot = m.packs.reduce((n, p) => n + p.files.length, 0);
      const got = m.packs.reduce((n, p) => n + Math.min(p.files.length, counts[p.id] || 0), 0);
      const all = got === tot;
      const running = !!job.pack || allRun;
      const cur = m.packs.find((p) => p.id === job.pack);
      return `<div class="off-pack off-all">
        <div class="off-info"><b>全部離線資料</b><small>字典、發音、考卷、逐字稿等，共 ${mb(m.packs.reduce((a, p) => a + p.bytes, 0))}</small>
          <span class="off-state">${running ? `下載中${cur ? `：${esc(cur.name)}` : ''} <span id="off-prog">${job.done}／${job.total}</span>` : all ? '<span class="done-pill">✓ 全部下載好了</span>' : got ? `已下載 ${Math.floor((got / tot) * 100)}%` : '還沒下載'}</span>
          ${running ? `<span class="off-bar" id="off-bar"><i style="width:${(job.done / Math.max(1, job.total)) * 100}%"></i></span>` : ''}</div>
        <div class="off-btns">${running ? '<button class="btn subtle" data-off="stop">停止</button>'
          : `${all ? '' : `<button class="btn accent big" data-off="get">${got ? '繼續全部下載' : '全部下載'}</button>`}${got ? '<button class="btn subtle" data-off="del">全部刪除</button>' : ''}`}</div>
      </div>`;
    })()}
    <label class="off-auto"><input type="checkbox" id="off-auto" ${autoOn() ? 'checked' : ''}> 打開 App 時自動下載、更新<small class="muted">會用到行動數據，流量計費可以先關掉。</small></label>
    ${est ? `<p class="muted off-note">App 總共用了 ${mb(est.usage || 0)}（含自己下載的集數）。舊檔案會自動清掉，不用刪掉重抓。</p>` : ''}`;
  if (job.pack) progress();
  else if (!allRun) try { localStorage.setItem(LAST, box.innerHTML); } catch {}
}

let allRun = false;
async function downloadAll() {
  allRun = true; job.stop = job.broke = false;
  let fail = 0;
  try {
    const tag = await tagNow();
    manifest = null; await loadManifest(); // 按的時候拿最新的清單
    await ready(manifest);
    for (const p of manifest.packs) {
      if (job.stop) break;
      await downloadPack(p, { quiet: true });
      fail += job.fail || 0;
    }
    if (!job.stop) await markAll(manifest, tag);
  } finally { allRun = false; await render(); }
  if (job.broke) return (job.broke = false), alert('網路斷了，先停在這裡。已經下載的都留著，網路恢復後再按「繼續全部下載」就會接著抓。');
  if (!job.stop && fail) alert(`有 ${fail} 個檔案沒下載成功，可以再按一次「繼續全部下載」補齊。`);
}
async function removeAll() {
  await ready(await loadManifest());
  if (!confirm('要刪掉手機裡所有離線資料嗎？刪掉後沒網路就不能用，有網路時一樣可以正常使用。')) return;
  const c = await caches.open(OFF);
  for (const p of manifest.packs) {
    for (let i = 0; i < p.files.length; i += 40) await Promise.all(p.files.slice(i, i + 40).map((f) => c.delete(dataUrl(f))));
    await savePack(p, {});
  }
  await saveNote(note('_all'), '');
  render();
}
document.addEventListener('click', async (e) => {
  const b = e.target.closest('[data-off]');
  if (!b || !b.closest('#off-box')) return;
  if (b.dataset.off === 'get') {
    b.disabled = true;
    b.textContent = '準備中…';
    downloadAll().catch((err) => ((job.pack = null), (allRun = false), render(), alert('下載失敗：' + (err?.message || err))));
  }
  if (b.dataset.off === 'stop') (job.stop = true), (b.disabled = true);
  if (b.dataset.off === 'del') removeAll();
});

// ---------- 打開 App 自動下載（預設開啟，設定頁可以關） ----------
const AUTO_KEY = 'ep-off-auto';
const auto = { running: false, off: false };
function autoOn() {
  try { return localStorage.getItem(AUTO_KEY) !== '0'; } catch { return true; }
}
// 這 24 小時內下載時閃退過：先不要自動下載（自己按「下載」還是可以）
const hurt = () => { try { return !window.EP_OFF_WAIT && JSON.parse(localStorage.getItem('run-crash') || '[]').some((x) => x.off && Date.now() - x.t < 864e5); } catch { return false; } };
// 全部下載好以後，記住那時的清單編號（ETag）；下次打開編號一樣就代表什麼都沒變，連清單都不用讀
const tagNow = async () => { const r = await fetch('data/offline.json', { method: 'HEAD', cache: 'no-cache' }).catch(() => null); return (r?.ok && r.headers.get('etag')?.replace(/^W\//, '')) || ''; };
const markAll = async (m, tag) => { if (tag && m.packs.every((p) => (counts[p.id] || 0) >= p.files.length)) await saveNote(note('_all'), tag); };
async function autoSync() {
  if (hurt()) return;
  const net = navigator.connection; // iPhone 沒有這個資訊，照設定的開關
  if (auto.running || auto.off || !autoOn() || navigator.onLine === false || net?.saveData || net?.type === 'cellular') return;
  auto.running = true;
  try {
    let at = 0;
    try { at = Number(localStorage.getItem('ep-off-core-at')) || 0; } catch {}
    const tag = await tagNow();
    if (tag && Date.now() - at < 12 * 3600e3 && (await readNote(note('_all'))) === tag) return void (auto.running = false);
    manifest = null; // 每次打開都拿最新的清單
    const m = await loadManifest();
    await calm();
    await ready(m);
    await tidy(m).catch(() => {});
    await render();
    let last = 0;
    const soft = { ...SOFT, ...window.EP_OFF_SOFT };
    try { last = Number(localStorage.getItem('ep-off-core-at')) || 0; } catch {}
    // 小的先下載：基本資料 → 字典 → 單字發音 → 例句語音 → 考卷
    for (const p of [...m.packs].sort((a, b) => a.bytes - b.bytes)) {
      if (!autoOn() || auto.off || navigator.onLine === false || soft.files <= 0 || soft.bytes <= 0) break;
      while (job.pack) await new Promise((r) => setTimeout(r, 2000)); // 使用者自己按的下載先跑完
      const refresh = p.id === 'core' && Date.now() - last > 12 * 3600e3;
      const ok = await downloadPack(p, { quiet: true, refresh, soft });
      if (ok === false) break; // 被按了「停止」
      if (refresh) try { localStorage.setItem('ep-off-core-at', String(Date.now())); } catch {}
    }
    await markAll(m, tag);
  } catch {}
  auto.running = false;
}
document.addEventListener('change', (e) => {
  if (e.target.id !== 'off-auto') return;
  try { localStorage.setItem(AUTO_KEY, e.target.checked ? '1' : '0'); } catch {}
  if (e.target.checked) (auto.off = false), autoSync();
  else job.stop = true;
});
window.addEventListener('online', () => setTimeout(autoSync, 3000));
// 打開 App 後過一下再開始，不影響一開始的畫面
setTimeout(autoSync, window.EP_OFF_WAIT || 20000);

function mount() {
  const view = $('#view-settings');
  if (!view || $('#off-box')) return;
  const head = $('.page-head', view);
  head.insertAdjacentHTML('afterend', '<h2 class="group-title">離線使用</h2><div class="setting-list" id="off-box"></div>'); $('#off-box').innerHTML = lastBox() || '<p class="muted">讀取中…</p>'; $('#off-auto') && ($('#off-auto').checked = autoOn()); // 打開設定頁才去讀（下面），一打開 App 不用
}
// 打開「設定」時更新
// 只在「設定」從看不到變成看得到的那一次更新（以前任何畫面變化都重畫，按鈕會在按下去的瞬間被換掉，按了沒反應）
let shown = false;
new MutationObserver(() => {
  const v = $('#view-settings');
  const now = !!v && !v.classList.contains('hidden');
  if (now && !shown) mount(), render();
  shown = now;
}).observe(document.body, { attributes: true, subtree: true, attributeFilter: ['class'] });
mount();

// ---------- Podcast：一集一集下載（音檔 + 逐字稿 + 翻譯） ----------
// 有些節目的伺服器不允許從別的網站下載音檔（SBS、BBC 等），這種就沒辦法存
window.EP_OFFLINE = {
  busy: () => !!job.pack || auto.running,
  async has(audio) {
    const c = await caches.open(OFF);
    return !!(await c.match(audio));
  },
  // 這些集數裡哪些已經存在手機。scan：以前下載的沒有記，每個節目一集一集看過一次就記住
  async list(id, audios) {
    own ||= new Set((await readNote(note('_own'))) || []);
    const done = (await readNote(note('_feeds'))) || {};
    if (!done[id]) {
      const c = await caches.open(OFF);
      for (const a of audios) if (!own.has(a) && (await c.match(a))) own.add(a);
      done[id] = 1;
      await saveNote(note('_own'), [...own]); await saveNote(note('_feeds'), done);
    }
    return own;
  },
  async save(audio, onProgress) {
    const res = await fetch(audio, { mode: 'cors' }).catch(() => null);
    if (!res || !res.ok) throw new Error('這個節目的網站不允許下載音檔，只能連網聽');
    const total = Number(res.headers.get('Content-Length')) || 0;
    const reader = res.body.getReader();
    const parts = [];
    let got = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      parts.push(value);
      got += value.length;
      onProgress?.(total ? got / total : 0, got);
    }
    const type = res.headers.get('Content-Type') || 'audio/mpeg';
    navigator.storage?.persist?.().catch(() => {});
    await (await caches.open(OFF)).put(audio, new Response(new Blob(parts, { type }), { headers: { 'Content-Type': type } }));
    own ||= new Set((await readNote(note('_own'))) || []);
    own.add(audio); await saveNote(note('_own'), [...own]);
    return got;
  },
  async remove(audio) {
    await (await caches.open(OFF)).delete(audio);
    own ||= new Set((await readNote(note('_own'))) || []);
    own.delete(audio); await saveNote(note('_own'), [...own]);
  },
};
