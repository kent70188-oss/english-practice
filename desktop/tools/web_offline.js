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
const SOFT = { files: 1500, bytes: 60e6 };
let touched = 0;
for (const t of ['touchstart', 'touchmove', 'scroll', 'keydown']) addEventListener(t, () => (touched = Date.now()), { capture: true, passive: true });
const calm = async () => { while (!job.stop && (document.hidden || Date.now() - touched < 2500)) await new Promise((r) => setTimeout(r, 700)); };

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
// 手機裡已經存了哪些檔案：iPhone 上 caches.keys() 幾千個檔案要好幾秒，只讀一次，之後自己記
let haveCache = null;
async function haveSet() {
  if (haveCache) return haveCache;
  const c = await caches.open(OFF);
  return (haveCache = new Set((await c.keys()).map((r) => r.url)));
}

// 每個檔案下載時的大小（清單上寫的）：網站上的檔案換過（壓小、補了翻譯）大小就不一樣，要重抓那一個
const META = 'ep-off-meta', SIZES = new URL('data/__sizes', location.href).href;
let sizes = null;
async function sizeMap() {
  if (sizes) return sizes;
  const r = await (await caches.open(META)).match(SIZES);
  return (sizes = r ? await r.json().catch(() => ({})) : {});
}
const saveSizes = async () => sizes && (await caches.open(META)).put(SIZES, new Response(JSON.stringify(sizes))).catch(() => {});

// 省空間（都不會動到還要用的檔案，也不會動到自己下載的 Podcast 集數）：
// 1. 以前同一個檔案存了兩份（看過的資料、離線資料），刪掉多的那份  2. 網站已經沒有的舊檔案刪掉  3. 大小跟清單不同的舊版記下來，等等重抓
async function tidy(m) {
  const files = m.packs.flatMap((p) => p.files);
  if (files.length < 500 || !m.packs.every((p) => p.sizes?.length === p.files.length)) return; // 清單不完整就不動
  const want = new Map(m.packs.flatMap((p) => p.files.map((f, i) => [dataUrl(f), p.sizes[i]])));
  const root = new URL('data/', location.href).href, far = new URL(MEDIA, location.href).href;
  const c = await caches.open(OFF), have = await haveSet(), sz = await sizeMap();
  const seen = await caches.open('ep-data');
  for (const r of await seen.keys()) if (have.has(r.url.split('?')[0])) await seen.delete(r);
  // 音檔搬到另一個倉庫了：手機裡已經有的直接換成新網址，不用重新下載
  for (const u of [...have]) {
    const to = far + u.slice(root.length);
    if (!/^(exsay|media)\//.test(u.startsWith(root) ? u.slice(root.length) : '') || want.has(u) || !want.has(to)) continue;
    const r = have.has(to) ? null : await c.match(u);
    if (r) await c.put(to, r), have.add(to), sz[u] != null && (sz[to] = sz[u]);
    await c.delete(u), have.delete(u), delete sz[u];
  }
  for (const u of [...have]) if ((u.startsWith(root) || u.startsWith(far)) && !want.has(u)) await c.delete(u), have.delete(u), delete sz[u];
  let n = 0;
  for (const u of have) {
    if (!want.has(u) || sz[u] != null) continue;
    const r = await c.match(u);
    if (r) sz[u] = (!r.headers.get('Content-Encoding') && Number(r.headers.get('Content-Length'))) || (await r.blob()).size;
    if (++n % 300 === 0) await saveSizes();
  }
  await saveSizes();
}

// ---------- 整包下載 ----------
async function downloadPack(p, { quiet = false, refresh = false, soft = null } = {}) {
  const sz = await sizeMap(), want = new Map(p.files.map((f, i) => [f, p.sizes?.[i]]));
  // 基本資料（節目清單等）一天會變很多次，半天更新一次就好，不看大小
  const changed = (f) => p.id !== 'core' && want.get(f) != null && sz[dataUrl(f)] != null && sz[dataUrl(f)] !== want.get(f);
  const c = await caches.open(OFF);
  const have = await haveSet();
  // refresh：連已經有的也重抓一次（基本資料每天會更新，例如例句翻譯、節目清單）
  const todo = refresh ? p.files.slice() : p.files.filter((f) => !have.has(dataUrl(f)) || changed(f));
  if (!todo.length) return render();
  Object.assign(job, { pack: p.id, stop: false, done: p.files.length - todo.length, total: p.files.length, fail: 0 });
  navigator.storage?.persist?.().catch(() => {});
  render();
  let i = 0;
  const seen = await caches.open('ep-data');
  const worker = async () => {
    while (i < todo.length && !job.stop) {
      if (soft) { await calm(); if (soft.files-- <= 0 || soft.bytes <= 0) return; soft.bytes -= want.get(todo[i]) || 0; }
      const f = todo[i++];
      try {
        const res = await fetch(dataUrl(f), { cache: 'no-cache', headers: { 'x-ep-off': '1' } });
        if (!res.ok) throw new Error(res.status);
        await c.put(dataUrl(f), res);
        await seen.delete(dataUrl(f));
        have.add(dataUrl(f));
        if (want.get(f) != null) sz[dataUrl(f)] = want.get(f);
      } catch (e) {
        job.fail++;
        if (e?.name === 'QuotaExceededError') (job.stop = true), (job.full = true);
      }
      job.done++;
      if (job.done % 20 === 0 || job.done === job.total) progress();
    }
  };
  await Promise.all(soft ? [worker()] : [worker(), worker(), worker(), worker()]); // 自己按下載：同時抓 4 個
  await saveSizes();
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
  const have = await haveSet();
  const est = (await navigator.storage?.estimate?.().catch(() => null)) || null;
  box.innerHTML = `<p class="muted off-note">沒網路也能開 App；想在沒網路的地方查字典、聽發音、做考卷，先在 Wi-Fi 下載。</p>
    ${(() => {
      const tot = m.packs.reduce((n, p) => n + p.files.length, 0);
      const got = m.packs.reduce((n, p) => n + p.files.filter((f) => have.has(dataUrl(f))).length, 0);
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
}

let allRun = false;
async function downloadAll() {
  allRun = true; job.stop = false;
  let fail = 0;
  try {
    await tidy(manifest).catch(() => {});
    for (const p of manifest.packs) {
      if (job.stop) break;
      await downloadPack(p, { quiet: true });
      fail += job.fail || 0;
    }
  } finally { allRun = false; await render(); }
  if (!job.stop && fail) alert(`有 ${fail} 個檔案沒下載成功，可以再按一次「繼續全部下載」補齊。`);
}
async function removeAll() {
  if (!confirm('要刪掉手機裡所有離線資料嗎？刪掉後沒網路就不能用，有網路時一樣可以正常使用。')) return;
  const c = await caches.open(OFF);
  await Promise.all(manifest.packs.flatMap((p) => p.files.map((f) => c.delete(dataUrl(f)))));
  haveCache = null;
  sizes = {};
  await saveSizes();
  render();
}
document.addEventListener('click', async (e) => {
  const b = e.target.closest('[data-off]');
  if (!b || !b.closest('#off-box') || !manifest) return;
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
async function autoSync() {
  const net = navigator.connection; // iPhone 沒有這個資訊，照設定的開關
  if (auto.running || auto.off || !autoOn() || navigator.onLine === false || net?.saveData || net?.type === 'cellular') return;
  auto.running = true;
  try {
    manifest = null; // 每次打開都拿最新的清單
    const m = await loadManifest();
    await tidy(m).catch(() => {});
    await render();
    let last = 0;
    const soft = { ...SOFT };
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
// 打開 App 後過一下再開始，不影響一開始的畫面；上次就是在下載時閃退的，這次等 10 分鐘
setTimeout(autoSync, window.EP_OFF_WAIT || (window.EP_CRASH?.off ? 600000 : 20000));

function mount() {
  const view = $('#view-settings');
  if (!view || $('#off-box')) return;
  const head = $('.page-head', view);
  head.insertAdjacentHTML('afterend', '<h2 class="group-title">離線使用</h2><div class="setting-list" id="off-box"><p class="muted">讀取中…</p></div>');
  render();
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
  async list() {
    return new Set(await haveSet());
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
    haveCache?.add(new Request(audio).url);
    return got;
  },
  async remove(audio) {
    await (await caches.open(OFF)).delete(audio);
    haveCache?.delete(new Request(audio).url);
  },
};
