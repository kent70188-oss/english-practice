// 手機版的小調整（不改電腦版程式）
import { makeCloud } from './cloud.js';
import { logAuto } from './updates.js';
import { dumpBooks, restoreBooks } from './mybooks.js';
import './web_offline.js';
const $ = (s, r = document) => r.querySelector(s);
const mobile = () => matchMedia('(max-width: 760px)').matches;

// 聽力分類的小選單：點了其他頁面或選好分類就收起來
document.addEventListener('click', (e) => {
  const b = e.target.closest('.nav button');
  if (!b || !mobile()) return;
  const sub = $('#listen-sub');
  if (!sub) return;
  if (b.closest('#listen-sub') || (b.dataset.tab && b.dataset.tab !== 'listen')) {
    setTimeout(() => {
      sub.classList.add('hidden');
      $('[data-tab="listen"]')?.setAttribute('aria-expanded', 'false');
    }, 0);
  }
}, true);

// 單字、字典：手機上先看列表，點一個字再整頁打開解釋（上面有「返回列表」）
function watchEntry() {
  const entry = $('#entry');
  if (!entry || entry.dataset.web) return;
  entry.dataset.web = '1';
  const fix = () => {
    const empty = !!$('.empty', entry);
    entry.classList.toggle('m-empty', empty);
    if (!empty && !$('.m-back', entry)) {
      const b = document.createElement('button');
      b.className = 'm-back btn';
      b.textContent = '← 返回列表';
      b.onclick = () => entry.classList.add('m-closed');
      entry.prepend(b);
    }
  };
  new MutationObserver((ms) => {
    if (ms.some((m) => [...m.addedNodes].some((n) => n.classList?.contains('entry-inner')))) entry.classList.remove('m-closed');
    fix();
  }).observe(entry, { childList: true });
  fix();
}
new MutationObserver(watchEntry).observe(document.body, { childList: true, subtree: true });
document.addEventListener('click', (e) => {
  if (e.target.closest('.wl-list [data-word], .wl-list button, .wl-list .witem')) $('#entry')?.classList.remove('m-closed');
}, true);

// 下方選單：往下捲自動收起，往上捲或按右下角「選單」按鈕叫出來（跟小學堂一樣）
const fab = document.createElement('button');
fab.id = 'nav-fab';
fab.setAttribute('aria-label', '打開選單');
fab.innerHTML = '<span>☰</span>選單';
document.body.append(fab);
const showNav = (show) => document.body.classList.toggle('nav-hidden', !show && mobile());
fab.onclick = () => showNav(true);
// 閱讀全螢幕時最上面那一條浮在文章上（收起、出現時文章不會跳動），所以要知道它多高
const appbar = $('.appbar');
if (appbar && window.ResizeObserver) new ResizeObserver(() => document.body.style.setProperty('--appbar-h', `${appbar.offsetHeight}px`)).observe(appbar);
const lastY = new WeakMap();
let byHand = false; // 手指滑的才收起選單；按按鈕後程式自己捲動（例如點教學分類）不收
for (const t of ['touchstart', 'wheel']) document.addEventListener(t, () => (byHand = true), { capture: true, passive: true });
document.addEventListener('scroll', (e) => {
  const el = e.target === document ? document.scrollingElement : e.target;
  if (!el || !mobile() || el.closest?.('.nav') || el.id === 'pdf-scroll') return; // 作答畫面沒有下方選單
  const y = el.scrollTop;
  const prev = lastY.get(el) ?? 0;
  if (y > prev + 8 && y > 60) byHand && showNav(false);
  else if (y < 20 || (y < prev - 8 && y < el.scrollHeight - el.clientHeight - 2)) showNav(true); // 捲到底時高度變了被推回來的不算
  lastY.set(el, y);
}, { capture: true, passive: true });
document.addEventListener('click', (e) => {
  byHand = false;
  if (e.target.closest('.nav button[data-tab]')) showNav(true);
}, true);


// 手機上一打開不要先跳出聽力分類小選單
if (mobile()) setTimeout(() => $('#listen-sub')?.classList.add('hidden'), 0);

// 聽力頁：顯示 Podcast 上次自動更新的時間（每 2 小時自動抓新的集數）
let upd = null;
async function showUpdated() {
  const sub = $('#listen-sub-desc');
  if (!sub || $('#view-listen')?.classList.contains('hidden')) return;
  if ($('#pod-updated')) $('#pod-updated').hidden = $('#listen-title')?.textContent === '聽力測驗';
  if (upd === null) {
    try { upd = (await (await fetch('data/podcast/updated.json', { cache: 'no-store' })).json()).at || ''; } catch { upd = ''; }
  }
  let el = $('#pod-updated');
  if (!el) {
    el = document.createElement('p');
    el.id = 'pod-updated';
    el.className = 'muted';
    sub.after(el);
  }
  const d = upd ? new Date(upd) : null;
  el.textContent = `Podcast 每 2 小時自動更新新的集數、逐字稿和中文翻譯${d && !isNaN(d) ? `（上次更新：${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}）` : ''}。`;
}
setInterval(showUpdated, 1500);

// ---------- 作答畫面（手機） ----------
// 1. 不能用雙指放大（只能用工具列的 ＋／－ 縮放，畫面才不會亂跳）
const inExam = () => !$('#view-exam')?.classList.contains('hidden');
// iPhone 點到小字的輸入欄會自動放大整個畫面：maximum-scale=1 就不會（iPhone 上雙指放大不受這個影響；安卓沒有自動放大，不用改）
const vp = $('meta[name="viewport"]'), vp0 = vp?.content || '';
const isIOS = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
if (vp && isIOS) vp.content = vp0 + ', maximum-scale=1';
const zoomedIn = () => (window.visualViewport?.scale || 1) > 1.02;
// 萬一作答時還是被放大：收起鍵盤、點卷子時縮回來；也可以用雙指縮回去
function unzoom() {
  if (!vp || !isIOS || !inExam() || !zoomedIn()) return;
  vp.content = vp0 + ', minimum-scale=1, maximum-scale=1.001';
  setTimeout(() => (vp.content = vp0 + ', maximum-scale=1'), 60);
}
document.addEventListener('focusout', () => setTimeout(unzoom, 250));
window.visualViewport?.addEventListener('resize', () => setTimeout(unzoom, 300));
document.addEventListener('gesturestart', (e) => inExam() && !zoomedIn() && e.preventDefault(), { passive: false });
document.addEventListener('touchmove', (e) => {
  if (!inExam()) return;
  if (zoomedIn()) return; // 已經被放大：讓手指可以移動、縮回去
  if (e.touches.length > 1) return e.preventDefault(); // 不能雙指放大
  // 卷子以外的地方（工具列、空白）拖動時，整個畫面不要跟著動
  const sc = e.target.closest?.('#pdf-scroll, .cmdbar, .result-pane, .flyout, .audio-bar, select');
  if (!sc) e.preventDefault();
}, { passive: false });
// 2. 上面的工具列、播放列：往下捲收起來，往上捲或按「工具」按鈕再出現
const top = document.createElement('div');
top.className = 'exam-top';
const ex = $('#view-exam');
if (ex) {
  ex.prepend(top);
  top.append($('#cmdbar'), $('#audio-bar'));
  new ResizeObserver(() => ex.style.setProperty('--exam-top', top.offsetHeight + 'px')).observe(top);
}
const tools = document.createElement('button');
tools.id = 'exam-fab';
tools.innerHTML = '<span>☰</span>工具';
tools.setAttribute('aria-label', '顯示工具列');
document.body.append(tools);
let examY = 0, examRun = 0;
const showBars = (show) => ((examRun = 0), document.body.classList.toggle('exam-bars-hidden', !show && mobile()));
tools.onclick = () => showBars(true);
let lockUntil = 0;
document.addEventListener('scroll', (e) => {
  if (e.target.id !== 'pdf-scroll' || !mobile()) return;
  // 拉過頭（頂端、底端的回彈）不算；同一個方向要連續捲一段才收放，手指抖一下不會閃
  const y = Math.max(0, Math.min(e.target.scrollTop, e.target.scrollHeight - e.target.clientHeight));
  const dy = y - examY;
  examY = y;
  examRun = dy * examRun < 0 ? dy : examRun + dy;
  if (Date.now() < lockUntil) return; // 剛收起或叫出來：等一下再判斷，避免來回閃動
  const hidden = document.body.classList.contains('exam-bars-hidden');
  if (!hidden && examRun > 40 && y > 80) (showBars(false), (lockUntil = Date.now() + 400));
  else if (hidden && (examRun < -80 || y < 10)) (showBars(true), (lockUntil = Date.now() + 400));
}, { capture: true, passive: true });
// 卷子放大超過 100% 才可以左右移動；100% 以下固定在中間。放大時先停在正中間
let lastZoom = 100;
setInterval(() => {
  const sc = $('#pdf-scroll');
  if (!sc || !inExam()) return;
  const z = parseInt($('#zoom-label')?.textContent || '100', 10);
  const zoomed = z > 100;
  sc.classList.toggle('zoomed', zoomed);
  if (!zoomed && sc.scrollLeft) sc.scrollLeft = 0;
  if (z !== lastZoom) {
    lastZoom = z;
    setTimeout(() => (sc.scrollLeft = (sc.scrollWidth - sc.clientWidth) / 2), 150);
  }
}, 300);
// 放大時的左右移動：一次拖動只走一個方向（主要往上下拖，就完全不會左右偏）
let pan = null;
document.addEventListener('touchstart', (e) => {
  const sc = e.target.closest?.('#pdf-scroll');
  pan = sc && sc.classList.contains('zoomed') && e.touches.length === 1 ? { sc, x: e.touches[0].clientX, y: e.touches[0].clientY, left: sc.scrollLeft, dir: null } : null;
}, { passive: true });
document.addEventListener('touchmove', (e) => {
  if (!pan || e.touches.length !== 1) return;
  const dx = e.touches[0].clientX - pan.x, dy = e.touches[0].clientY - pan.y;
  if (!pan.dir && Math.hypot(dx, dy) > 8) pan.dir = Math.abs(dx) > Math.abs(dy) * 1.3 ? 'x' : 'y';
  if (pan.dir === 'x') pan.sc.scrollLeft = pan.left - dx;
}, { passive: true });
document.addEventListener('touchend', () => (pan = null), { passive: true });
// 換到別的頁面、打開新的試卷時，工具列先出現
new MutationObserver(() => !inExam() && showBars(true)).observe(ex || document.body, { attributes: true, attributeFilter: ['class'] });

// ---------- 手機：點「聽力」直接打開聽力頁，分類改放在頁面上方 ----------
// （iPhone 的 Safari 會把放在可左右滑動的選單裡的彈出選單裁掉，所以不用彈出選單）
const LGROUPS = [['exam', '測驗'], ['general', '英語 Podcast'], ['au', '澳洲 Podcast'], ['whv', '澳洲打工度假'], ['native', '母語人士節目'], ['night', '深夜節目 18+'], ['bbc', 'BBC'], ['voa', 'VOA']];
let lastGroup = 'bbc';
document.addEventListener('click', (e) => {
  const g = e.target.closest('#listen-sub [data-lsub]')?.dataset.lsub;
  if (g) lastGroup = g;
  const b = e.target.closest('.nav [data-tab="listen"]');
  if (!b || !mobile()) return;
  e.preventDefault();
  e.stopImmediatePropagation();
  $('#listen-sub')?.classList.add('hidden');
  $(`#listen-sub [data-lsub="${lastGroup}"]`)?.click();
}, true);
const lbar = document.createElement('div');
lbar.className = 'm-lgroups';
lbar.innerHTML = LGROUPS.map(([k, t]) => `<button data-mlg="${k}">${t}</button>`).join('');
$('#view-listen .page-head')?.before(lbar);
lbar.addEventListener('click', (e) => {
  const k = e.target.closest('[data-mlg]')?.dataset.mlg;
  if (!k) return;
  lastGroup = k;
  $(`#listen-sub [data-lsub="${k}"]`)?.click();
  $('#listen-sub')?.classList.add('hidden');
});
setInterval(() => {
  if ($('#view-listen')?.classList.contains('hidden')) return;
  lastGroup = $('#listen-sub [data-lsub][aria-current="page"]')?.dataset.lsub || lastGroup; // 從播放列、首頁跳回來時也要對得上
  for (const b of lbar.querySelectorAll('[data-mlg]')) b.setAttribute('aria-pressed', b.dataset.mlg === lastGroup);
}, 400);

// ---------- 學習紀錄備份／換手機（設定 → 資料） ----------
// 匯出：這支手機的所有紀錄（錯題、單字進度、成績、設定、匯入的試卷）存成一個檔案；匯入：在另一支手機選這個檔案就接著用
const KEEP = (k) => /^(ep-|tr-timing:|tr-anchor:|tr-size|nav-order|kid-|wl-width)/.test(k) && !/^(ep-translations|ep-dict-online|ep-zh-)/.test(k); // 翻譯、字典快取可以重抓，不放進備份
const b64 = (u8) => { let s = ''; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode(...u8.subarray(i, i + 0x8000)); return btoa(s); };
const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
function idbAll() {
  return new Promise((ok) => {
    const r = indexedDB.open('ep-files', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('files');
    r.onerror = () => ok([]);
    r.onsuccess = () => {
      const out = [];
      const tx = r.result.transaction('files', 'readonly').objectStore('files').openCursor();
      tx.onsuccess = () => {
        const c = tx.result;
        if (!c) return ok(out);
        const v = c.value;
        out.push([c.key, { paper: v.paper && b64(v.paper), answer: v.answer && b64(v.answer), key: v.key || null }]);
        c.continue();
      };
      tx.onerror = () => ok(out);
    };
  });
}
function idbPut(key, v) {
  return new Promise((ok) => {
    const r = indexedDB.open('ep-files', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('files');
    r.onerror = () => ok();
    r.onsuccess = () => {
      const tx = r.result.transaction('files', 'readwrite');
      tx.objectStore('files').put({ paper: v.paper && unb64(v.paper), answer: v.answer && unb64(v.answer), key: v.key }, key);
      tx.oncomplete = () => ok();
      tx.onerror = () => ok();
    };
  });
}
async function buildBackup() {
  const ls = {};
  for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (KEEP(k)) ls[k] = localStorage.getItem(k); }
  return { app: 'english-practice', version: 1, at: new Date().toISOString(), ls, files: await idbAll(), books: await dumpBooks() };
}
async function applyBackup(data) {
  const before = Object.fromEntries(Object.keys(localStorage).map((k) => [k, localStorage.getItem(k)]));
  try {
    for (const k of Object.keys(localStorage)) if (KEEP(k) || /^(ep-translations|ep-dict-online|ep-zh-)/.test(k)) localStorage.removeItem(k);
    for (const [k, v] of Object.entries(data.ls)) if (KEEP(k)) localStorage.setItem(k, v);
    // 備份裡沒有、但這支手機有的書：讀到哪裡、看過的章不要跟著不見
    for (const [k, mine] of [['ep-books', /^my-/], ['ep-seen', /^bk:my-/]]) {
      const was = JSON.parse(before[k] || '{}'), now = JSON.parse(localStorage.getItem(k) || '{}');
      for (const i of Object.keys(was)) if (mine.test(i) && !(i in now)) now[i] = was[i];
      localStorage.setItem(k, JSON.stringify(now));
    }
  } catch {
    // 存不下：退回原本的紀錄，不要留下只還原一半的資料
    localStorage.clear();
    for (const [k, v] of Object.entries(before)) try { localStorage.setItem(k, v); } catch {}
    throw new Error('手機空間不夠，沒有還原；原本的紀錄都還在。');
  }
  for (const [k, v] of data.files || []) await idbPut(k, v);
  let more = '';
  try { const n = await restoreBooks(data.books); if (n) more = `匯入的書加回 ${n} 本。`; } catch (e) { more = e.message + '。'; }
  alert(`還原好了。${more}畫面會重新整理。`);
  location.reload();
}
async function exportBackup() {
  const data = await buildBackup();
  const d = new Date();
  const name = `英文練習備份_${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}.json`;
  await saveFile(new File([JSON.stringify(data)], name, { type: 'application/json' }));
}
// 手機：跳出分享選單（存到檔案、LINE、AirDrop）；不支援的瀏覽器直接下載
async function saveFile(file) {
  if (navigator.canShare?.({ files: [file] })) {
    try { await navigator.share({ files: [file], title: file.name }); return; } catch (e) { if (e.name === 'AbortError') return; }
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(file);
  a.download = file.name;
  document.body.append(a);
  a.click();
  setTimeout(() => (URL.revokeObjectURL(a.href), a.remove()), 3000);
}
window.EP_SAVE_FILE = saveFile;
async function importBackup(f) {
  let data;
  try { data = JSON.parse(await f.text()); } catch { return alert('這不是英文練習的備份檔'); }
  if (data?.app !== 'english-practice' || !data.ls) return alert('這不是英文練習的備份檔');
  const when = new Date(data.at).toLocaleString('zh-TW');
  if (!confirm(`要用 ${when} 的備份取代這支手機現在的紀錄嗎？（錯題、單字進度、成績、設定都會換成備份裡的；備份裡的書會加回來，手機上現有的書不會刪掉）`)) return;
  try { await applyBackup(data); } catch (e) { alert(e.message); }
}
// 雲端備份（GitHub 私人倉庫）：設定存在 gh-backup（不會放進備份檔）
const cloud = makeCloud({
  device: 'phone',
  loadCfg: async () => { try { return JSON.parse(localStorage.getItem('gh-backup') || 'null'); } catch { return null; } },
  saveCfg: async (c) => { try { localStorage.setItem('gh-backup', JSON.stringify(c)); if (c.last) localStorage.setItem('bk-last', c.last); } catch {} },
  getData: buildBackup,
  restore: applyBackup,
  books: true,
});
setTimeout(() => cloud.auto(), 6000);
function addBackupUi() {
  const list = $('#data-list') || $('[data-clear="history"]')?.closest('.setting-list');
  if (!list || $('#bk-row')) return;
  const row = document.createElement('div');
  row.className = 'setting';
  row.id = 'bk-row';
  row.innerHTML = `<div><b>備份／換手機</b><p>${(() => { try { return JSON.parse(localStorage.getItem('gh-backup') || '{}').token; } catch { return ''; } })() ? '每天會自動備份到雲端（GitHub）。' : '紀錄只存在這支手機。'}進度、錯題、匯入的考卷和書（含翻譯）都會備份。更新 App 只要往上滑掉再打開，<b>不要刪除主畫面圖示</b>（會連紀錄一起刪掉）。</p></div>
    <div class="bk-btns"><button class="btn accent" id="bk-out">匯出備份</button><label class="btn" for="bk-in">匯入備份</label><input type="file" id="bk-in" accept="application/json,.json" hidden></div>`;
  list.prepend(row);
  const cb = document.createElement('div');
  cb.id = 'cloud-box';
  row.after(cb);
  cb.className = 'setting';
  cloud.mount(cb);
  $('#bk-out').onclick = () => exportBackup().then(() => { try { localStorage.setItem('bk-last', Date.now()); } catch {} }).catch((e) => alert('匯出失敗：' + e.message));
  $('#bk-in').onchange = (e) => e.target.files[0] && importBackup(e.target.files[0]);
}
new MutationObserver(addBackupUi).observe(document.body, { childList: true, subtree: true });
addBackupUi();

// ---------- 每次打開 App，跟上次比，把自動更新新增的東西記進首頁「最近更新」 ----------
(async () => {
  const get = async (p) => { try { const r = await fetch(p, { cache: 'no-store' }); return r.ok ? await r.json() : null; } catch { return null; } };
  const [ai, words, upd, cat] = await Promise.all([get('data/podcast/ai.json'), get('data/words/index.json'), get('data/podcast/updated.json'), get('data/catalog.json')]);
  if (!ai || !words || !upd || !cat) return; // 沒網路：不要把空的記下來
  const now = {
    sync: Object.keys(ai || {}).filter((k) => ai[k] === 'sync'),
    ai: Object.keys(ai || {}).filter((k) => ai[k] === 'ai'),
    words: words ? Object.keys(words).length : 0,
    eps: Object.keys(upd?.eps || {}),
    papers: (cat?.papers || []).map((p) => p.id),
  };
  let seen = null;
  try { seen = JSON.parse(localStorage.getItem('upd-seen2') || 'null'); } catch {}
  const save = () => { try { localStorage.setItem('upd-seen2', JSON.stringify(now)); } catch {} };
  if (!seen) seen = now; // 第一次打開：先記下來，不然會說「新增 300 集」
  const fresh = (a, b) => { const s = new Set(b || []); return a.filter((x) => !s.has(x)); };
  const news = [];
  const newEps = fresh(now.eps, seen.eps);
  if (newEps.length) {
    const by = {};
    for (const k of newEps) by[upd.eps[k]] = (by[upd.eps[k]] || 0) + 1;
    news.push(`Podcast 新的集數 ${newEps.length} 集：${Object.entries(by).map(([n, c]) => `${n} ${c} 集`).join('、')}`);
  }
  const newIds = new Set(fresh(now.papers, seen.papers));
  const newPapers = (cat?.papers || []).filter((p) => newIds.has(p.id));
  if (newPapers.length) news.push(`新的考卷 ${newPapers.length} 份：${newPapers.slice(0, 4).map((p) => p.title).join('、')}${newPapers.length > 4 ? ' 等' : ''}`);
  const nSync = fresh(now.sync, seen.sync).length;
  const nAi = fresh(now.ai, seen.ai).length;
  if (nSync) news.push(`${nSync} 集逐字稿用 AI 對好每個字的時間、補上片頭片尾`);
  if (nAi) news.push(`${nAi} 集原本沒有逐字稿的節目，AI 聽寫好了（有中文翻譯）`);
  if (now.words > seen.words) news.push(`${now.words - seen.words} 個單字新增真人發音（目前共 ${now.words} 個）`);
  save();
  logAuto(upd?.at, news);
})();

// ---------- 保護資料：請瀏覽器永久保存；在 Safari 分頁裡打開時，提醒加到主畫面 ----------
try { navigator.storage?.persist?.(); } catch {}
(() => {
  const standalone = navigator.standalone || matchMedia('(display-mode: standalone)').matches;
  const ios = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  let hide = false;
  try { hide = !!localStorage.getItem('a2hs-tip-off'); } catch {}
  if (standalone || !ios || hide) return;
  const el = document.createElement('div');
  el.className = 'upd-note a2hs-note';
  el.innerHTML = `<div><b>建議把「英文練習」加到主畫面</b>
    <p>直接在 Safari 裡用的話，7 天沒打開，Safari 會清掉你的進度（單字、錯題、成績）；無痕分頁關掉也會清掉。加到主畫面後就不會被清。</p>
    <ol><li>先到「設定 → 備份」按「匯出備份」，把目前的進度存起來</li>
    <li>按 Safari 下方的「分享」<span aria-hidden="true">⬆︎</span>，選「加入主畫面」</li>
    <li>從主畫面打開，到「設定 → 備份」按「匯入備份」（主畫面的 App 跟 Safari 的資料是分開的）</li></ol>
    <p>之後要更新，把 App 往上滑掉關閉再打開就好，<b>不要刪除主畫面圖示</b>（會連紀錄一起刪掉）。</p></div>
    <button class="btn small">知道了</button>`;
  el.querySelector('button').onclick = () => { try { localStorage.setItem('a2hs-tip-off', '1'); } catch {} el.remove(); };
  const put = () => document.querySelector('#view-home')?.prepend(el);
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', put) : put();
})();

// ---------- 備份提醒：有練習紀錄、超過 7 天沒備份，首頁提醒一下 ----------
(() => {
  let last = 0, has = false, snooze = 0;
  try {
    last = +localStorage.getItem('bk-last') || 0;
    snooze = +localStorage.getItem('bk-snooze') || 0;
    has = Object.keys(JSON.parse(localStorage.getItem('ep-v7000') || '{}').words || {}).length > 20 || (localStorage.getItem('ep-history') || '[]').length > 2;
  } catch {}
  const day = 86400000;
  if (!has || Date.now() - last < 7 * day || Date.now() < snooze) return;
  const el = document.createElement('div');
  el.className = 'upd-note bk-note';
  el.innerHTML = `<div><b>${last ? `上次備份是 ${Math.floor((Date.now() - last) / day)} 天前` : '還沒有備份過'}</b><p>紀錄只存在這支手機，刪除主畫面圖示或換手機都會不見。建議每週匯出一次備份。</p></div>
    <div class="bk-btns"><button class="btn accent small" data-bk="go">去備份</button><button class="btn small" data-bk="later">下週再說</button></div>`;
  el.onclick = (e) => {
    const b = e.target.closest('[data-bk]');
    if (!b) return;
    if (b.dataset.bk === 'later') { try { localStorage.setItem('bk-snooze', Date.now() + 7 * day); } catch {} }
    else document.querySelector('[data-tab="settings"]')?.click(), setTimeout(() => document.querySelector('#bk-row')?.scrollIntoView({ block: 'center' }), 300);
    el.remove();
  };
  const put = () => document.querySelector('#view-home')?.prepend(el);
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', put) : put();
})();
