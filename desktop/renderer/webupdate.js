// 手機版自動更新：打開、切回 App 時檢查；有新版先在背景裝好，等安全的時候（沒在作答、聽、打字）自動重新整理，不用關掉重開。
// 最上面的版本標籤：平常顯示「v3.9.133」；正在用、不能跳掉時變成「更新到 v…」按鈕；更新完顯示「已更新到 v…」
import { $, isTyping } from './ui.js';
const BACK = 'upd-back', TRY = 'upd-try', LAST = 'upd-ver';
const sess = { get: (k) => { try { return JSON.parse(sessionStorage.getItem(k)); } catch { return null; } }, set: (k, v) => { try { sessionStorage.setItem(k, JSON.stringify(v)); } catch {} } };
let ver = '', next = '', reg = null, opts = null, busy = false, shown = Date.now(), touch = 0, checked = 0, ok = 0;
for (const t of ['pointerdown', 'keydown', 'scroll']) addEventListener(t, (e) => { if (t !== 'scroll' || touch) touch = Date.now(); }, { capture: true, passive: true });

function paint(text) {
  const b = $('#appbar-ver'), s = $('#upd-check-msg');
  if (b) {
    b.textContent = text || (next ? `更新到 v${next}` : ok > Date.now() ? `已更新到 v${ver}` : ver && `v${ver}`);
    b.classList.toggle('go', !!next && !text);
    b.classList.toggle('wide', !!text || ok > Date.now());
    if (next && !text) { b.setAttribute('role', 'button'); b.tabIndex = 0; } else { b.removeAttribute('role'); b.removeAttribute('tabindex'); }
  }
  if (s && next) s.textContent = `有新版 v${next}`;
}
async function apply() {
  if (busy || !reg?.waiting) return;
  busy = true;
  paint('更新中…');
  sess.set(BACK, opts.where());
  sess.set(TRY, next);
  const swapped = new Promise((r) => navigator.serviceWorker.addEventListener('controllerchange', () => r(true), { once: true }));
  reg.waiting.postMessage('ep-skip');
  // 新版真的接手了才重新整理：沒接手就維持原樣，不會卡在黑畫面
  if (await Promise.race([swapped, new Promise((r) => setTimeout(r, 8000, false))])) return location.reload();
  busy = false;
  paint();
}
// 首頁：3 秒沒碰就換；其他頁：剛打開或剛切回來、還沒碰畫面才換
function auto() {
  if (!next || busy || document.hidden || sess.get(TRY) === next || !opts.safe() || isTyping()) return;
  if (opts.where().tab === 'home' ? Date.now() - touch > 3000 : touch < shown) apply();
}
async function found() {
  const w = reg?.waiting;
  if (!w || !navigator.serviceWorker.controller) return;
  const c = new MessageChannel();
  const v = await new Promise((r) => { c.port1.onmessage = (e) => r(e.data); w.postMessage('ep-ver', [c.port2]); setTimeout(r, 3000, ''); });
  if (!v || !reg.waiting) return;
  next = v;
  paint();
  auto();
}
export async function checkUpdate(force) {
  if (!reg || (!force && Date.now() - checked < 60000)) return;
  checked = Date.now();
  await reg.update().catch(() => { if (force) throw new Error('連不上網路，等一下再試'); });
  const w = reg.installing;
  if (w) await new Promise((r) => { w.addEventListener('statechange', () => w.state !== 'installing' && r()); setTimeout(r, 60000); });
  await found();
}
// o.where()：現在在哪一頁（換好後回到這裡）；o.safe()：現在重新整理會不會打斷使用者
export async function initWebUpdate(version, o) {
  opts = o;
  ver = version;
  let was = '';
  try { was = localStorage.getItem(LAST) || ''; localStorage.setItem(LAST, ver); } catch {}
  if (was && was !== ver) { ok = Date.now() + 10000; setTimeout(paint, 10100); }
  paint();
  const back = sess.get(BACK);
  sess.set(BACK, null);
  if (back?.tab) o.go(back);
  document.addEventListener('click', async (e) => {
    if (e.target.closest('#appbar-ver.go')) return apply();
    const b = e.target.closest('#upd-check');
    if (!b) return;
    const s = $('#upd-check-msg');
    if (next) return apply();
    b.disabled = true; s.textContent = '檢查中…';
    try { await checkUpdate(true); if (next) apply(); else s.textContent = `已經是最新版（v${ver}）`; } catch (err) { s.textContent = err.message; }
    b.disabled = false;
  });
  if (!navigator.serviceWorker) return;
  reg = await navigator.serviceWorker.ready;
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { shown = Date.now(); auto(); checkUpdate(); } });
  addEventListener('pageshow', (e) => e.persisted && checkUpdate(true).catch(() => {}));
  setInterval(() => { auto(); if (!document.hidden && Date.now() - checked > 1800000) checkUpdate(); }, 2000);
  checkUpdate();
}
