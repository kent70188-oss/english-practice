// 清單快照：節目、影片、書單、最近看的章節和逐字稿，另外存一份在 IndexedDB，打開 App 馬上拿得到。
// 為什麼不靠 service worker 的暫存（Cache Storage）：使用者下載了幾萬個離線檔案時，iPhone 第一次讀它要好幾秒。
// 有快照就先給快照，同時在背景抓新的；內容有變就換掉快照，發 ep-data 請畫面更新（app.js）
const LIST = /\/data\/((podcast\/(titles\/)?[\w-]+|videos-\w+|catalog|s2t|words\/index|news|books\/index)\.json|v7000_ex\.json(?:\.gz)?)$/;
const RECENT = /\/data\/((?:podcast\/tr\/[\w-]+|books\/[\w-]+\/\d+)\.json(?:\.gz)?)$/; // 最近看的，只留 40 個
const APP = /\/((?:videos|lessons|dialogs|drills|scenes|v7000|wordspace|updates)\.json)$/; // 跟著 App 版本走，同一版不會變
const real = window.fetch.bind(window), local = new URL('./', location.href).pathname, fresh = new Map(); // 路徑 → 上次檢查新版的時間
let version = '', dbWait = null;
const db = () => (dbWait ||= new Promise((ok) => {
  try {
    const r = indexedDB.open('ep-snap', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('s');
    r.onsuccess = () => { r.result.onclose = () => (dbWait = null); ok(r.result); };
    r.onerror = r.onblocked = () => { dbWait = null; ok(null); };
  } catch { ok(null); }
}));
const req = (mode, f) => db().then((d) => d && new Promise((ok) => {
  try { const q = f(d.transaction('s', mode).objectStore('s')); q.onsuccess = () => ok(q.result); q.onerror = () => { dbWait = null; ok(null); }; } catch { dbWait = null; ok(null); } // iPhone 切到背景會斷線：下次重新連
}));
const load = (k) => req('readonly', (s) => s.get(k));
const same = (a, b) => { if (a?.byteLength !== b.byteLength) return false; const x = new Uint8Array(a), y = new Uint8Array(b); for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return false; return true; };
async function save(k, buf) {
  await req('readwrite', (s) => s.put(buf, k));
  if (!k.startsWith('r:')) return;
  let ks = []; try { ks = JSON.parse(localStorage.getItem('snap-recent')) || []; } catch {}
  ks = [k, ...ks.filter((x) => x !== k)];
  for (const old of ks.splice(40)) req('readwrite', (s) => s.delete(old));
  try { localStorage.setItem('snap-recent', JSON.stringify(ks)); } catch {}
}
const answer = (buf) => new Response(buf, { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
// 到網站（經過 service worker）拿新的；回傳有沒有變
async function refresh(k, url, opts, was) {
  fresh.set(k, Date.now());
  try {
    const r = await real(url, { ...opts, cache: 'no-cache', headers: { 'x-ep-fresh': '1' } }); // 沒有這個標頭時，網路一慢 sw.js 會拿舊的離線檔頂替，清單就變舊、書變少
    if (!r.ok) return false;
    const buf = await r.arrayBuffer();
    if (same(was, buf)) return false;
    await save(k, buf);
    return true;
  } catch { return false; }
}
const tell = (path) => dispatchEvent(new CustomEvent('ep-new', { detail: path }));
window.fetch = async (input, opts) => {
  if (typeof input !== 'string' || (opts?.method && opts.method !== 'GET') || opts?.headers || opts?.cache === 'no-store') return real(input, opts);
  const u = new URL(input, location.href);
  if (u.origin !== location.origin || u.search || !u.pathname.startsWith(local)) return real(input, opts);
  const p = u.pathname.slice(local.length - 1), app = APP.exec(p), m = app || LIST.exec(p) || RECENT.exec(p);
  if (!m || (app && !version)) return real(input, opts);
  const k = app ? `a:${version}:${m[1]}` : (RECENT.test(p) ? 'r:' : 'l:') + m[1];
  const snap = await Promise.race([load(k), new Promise((ok) => setTimeout(ok, 800))]); // 小資料庫卡住就照舊
  if (snap?.byteLength) {
    if (!app && Date.now() - (fresh.get(k) || 0) > 60000) refresh(k, input, opts, snap).then((changed) => changed && tell(m[1]));
    return answer(snap);
  }
  const r = await real(input, opts);
  if (r.ok) fresh.set(k, Date.now()), r.clone().arrayBuffer().then((b) => save(k, b)).catch(() => {});
  return r;
};
// service worker 說清單有新的：先換掉快照，再請畫面更新
navigator.serviceWorker?.addEventListener('message', async (e) => {
  const path = e.data?.epData;
  if (!path) return;
  const k = 'l:' + path;
  await refresh(k, 'data/' + path, { cache: 'no-cache' }, await load(k));
  tell(path);
});
export async function snapVersion(v) {
  version = v;
  const all = (await req('readonly', (s) => s.getAllKeys())) || []; // 刪掉舊版的
  for (const k of all) if (k.startsWith('a:') && !k.startsWith(`a:${v}:`)) req('readwrite', (s) => s.delete(k));
}
// 有空時先存好還沒打開過的頁面，下次打開就快
export async function snapWarm(list) {
  for (const f of list) { try { await (await fetch(f)).arrayBuffer(); } catch {} await new Promise((ok) => setTimeout(ok, 300)); }
}
