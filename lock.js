// 密碼鎖。同一支程式兩個地方用：
// 1. 網站打開時（index.html 換成這個）：輸入密碼 → 解出鑰匙存在這支裝置 → sw.js 用鑰匙解開程式
// 2. 設定密碼頁（data/lock/）：在使用者的手機上產生一組鎖。網站上只放「用密碼鎖住的鑰匙」，密碼不會傳出去
const LOCK = 'EPLOCK1.AXOdKqctCBnuajW1WMRQ7_pGExwjxEnUlWzBIvI_uoVWx9yKmt-3mMjvt5fDbE-fjZe6ifUaa5cszrOtPZNfAJdvxQnhUAWjJMdasC8ESu6j15RaEV_SmHipo-0Rq03hd0-cwRn89sUwnhWpNacNmm1ywkojAzR1kdvSg0fDYePv-V0tnGQFe83eMaGUNg';
const ITER = 600000, te = new TextEncoder(), $ = (s) => document.querySelector(s);
const b64 = (u) => btoa(String.fromCharCode(...u)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64 = (s) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0));
const EC = { name: 'ECDH', namedCurve: 'P-256' };
async function passKey(pw, salt) {
  const k = await crypto.subtle.importKey('raw', te.encode(pw.normalize('NFKC').trim()), 'PBKDF2', false, ['deriveKey']);
  return crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: ITER }, k, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
}
// 鎖＝版本 1 + 鹽 16 + iv 12 + 密碼加密過的私鑰 48 + 公鑰 65（位元組）
async function makeLock(pw) {
  const kp = await crypto.subtle.generateKey(EC, true, ['deriveBits']), jwk = await crypto.subtle.exportKey('jwk', kp.privateKey), pub = new Uint8Array(await crypto.subtle.exportKey('raw', kp.publicKey));
  const salt = crypto.getRandomValues(new Uint8Array(16)), iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, await passKey(pw, salt), unb64(jwk.d)));
  return 'EPLOCK1.' + b64(new Uint8Array([1, ...salt, ...iv, ...ct, ...pub]));
}
async function openLock(lock, pw) { // 密碼不對會丟錯誤
  const u = unb64(lock.split('.')[1]), d = new Uint8Array(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: u.slice(17, 29) }, await passKey(pw, u.slice(1, 17)), u.slice(29, 77)));
  return { kty: 'EC', crv: 'P-256', d: b64(d), x: b64(u.slice(78, 110)), y: b64(u.slice(110, 142)) };
}
const idb = (mode, f) => new Promise((ok, no) => {
  const r = indexedDB.open('ep-lock', 1);
  r.onupgradeneeded = () => r.result.createObjectStore('k');
  r.onerror = () => no(r.error);
  r.onsuccess = () => { const q = f(r.result.transaction('k', mode).objectStore('k')); q.onsuccess = () => { ok(q.result); r.result.close(); }; q.onerror = () => { no(q.error); r.result.close(); }; };
});
const say = (t, bad) => { const m = $('#msg'); m.textContent = t; m.className = bad ? 'bad' : ''; };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// ---------- 打開網站 ----------
// 請 service worker 試著用鑰匙開；開得了就重新整理，看到的就是 App
async function enter() {
  const sw = navigator.serviceWorker;
  if (!sw) throw new Error('這個瀏覽器不支援（可能是無痕模式），請用 Safari 或 Chrome 的一般視窗。');
  const reg = await sw.register('sw.js', { updateViaCache: 'none' });
  if (!reg.active) await Promise.race([sw.ready, wait(120000).then(() => { throw new Error('下載太久了，請確認網路後再試一次。'); })]);
  const ask = (w) => new Promise((r) => { const c = new MessageChannel(); c.port1.onmessage = (e) => r(e.data); w.postMessage('ep-open', [c.port2]); setTimeout(r, 15000, 'slow'); });
  let r = await ask(reg.active);
  if (r !== true && (reg.installing || reg.waiting)) { // 手機裡還是舊版，等新版裝好
    const w = reg.installing;
    if (w) await Promise.race([new Promise((ok) => w.addEventListener('statechange', () => w.state !== 'installing' && ok())), wait(120000)]);
    reg.waiting?.postMessage('ep-skip');
    await Promise.race([new Promise((ok) => sw.addEventListener('controllerchange', ok, { once: true })), wait(4000)]);
    r = await ask(reg.active);
  }
  if (r === 'slow') throw new Error('程式沒有回應，請關掉再打開一次。');
  if (r !== true) return false;
  let n = 0; try { n = +sessionStorage.getItem('ep-lock-n') || 0; sessionStorage.setItem('ep-lock-n', n + 1); } catch {}
  if (n > 3) throw new Error('打不開，請關掉再打開一次。你的書和進度都還在。');
  if (!sw.controller) await Promise.race([new Promise((ok) => sw.addEventListener('controllerchange', ok, { once: true })), wait(4000)]);
  location.reload();
  return true;
}
async function openPage() {
  const form = $('form'), pw = $('#pw'), go = $('#go');
  const has = await idb('readonly', (s) => s.get('key')).catch(() => null);
  if (has) { // 這支裝置輸入過密碼：不用再輸入
    say('正在打開…');
    try { if (await enter()) return; say('密碼換過了，請輸入新的密碼。'); } catch (e) { say(e.message, true); }
  }
  form.hidden = false;
  form.onsubmit = async (e) => {
    e.preventDefault();
    if (!pw.value.trim()) return;
    go.disabled = true; say('檢查密碼…');
    try {
      let key; try { key = await openLock(LOCK, pw.value); } catch { say('密碼不對，再試一次。', true); pw.select(); return; }
      try { sessionStorage.removeItem('ep-lock-n'); } catch {}
      await idb('readwrite', (s) => s.put(key, 'key'));
      navigator.storage?.persist?.().catch(() => {});
      say('密碼正確，正在準備程式（第一次約需幾十秒，請連著網路）…');
      if (!(await enter())) say('程式剛更新，請過幾分鐘再打開一次。', true);
    } catch (err) { say(err.message || '發生錯誤，請再試一次。', true); } finally { go.disabled = false; }
  };
}
// ---------- 設定密碼 ----------
const weak = (p) => (p.length < 12 ? '至少要 12 個字。' : /^\d+$/.test(p) && p.length < 18 ? '全部是數字太容易猜，請加上英文字或中文。' : new Set(p).size < 6 ? '重複的字太多，換一個比較難猜的。' : '');
function setPage() {
  const go = $('#go'), out = $('#out');
  $('form').onsubmit = async (e) => {
    e.preventDefault();
    const a = $('#pw').value.trim(), w = weak(a);
    if (w) return say(w, true);
    if (a !== $('#pw2').value.trim()) return say('兩次輸入的密碼不一樣。', true);
    go.disabled = true; say('產生中，約需幾秒…');
    try {
      const lock = await makeLock(a);
      await openLock(lock, a); // 自己先開一次，確定沒問題
      out.value = lock; $('#done').hidden = false; $('form').hidden = true; say('');
      $('#done').scrollIntoView({ block: 'start' });
    } catch (err) { say('產生失敗：' + err.message, true); } finally { go.disabled = false; }
  };
  $('#copy').onclick = async () => {
    let ok = false;
    try { await navigator.clipboard.writeText(out.value); ok = true; } catch { out.focus(); out.select(); ok = document.execCommand('copy'); }
    $('#copied').textContent = ok ? '已複製，回到對話貼上就可以。' : '沒有複製成功，請長按上面的文字，選「全選」再「拷貝」。';
  };
}
$('#show').onchange = (e) => document.querySelectorAll('.pw').forEach((x) => (x.type = e.target.checked ? 'text' : 'password'));
if (!globalThis.crypto?.subtle) say('這個瀏覽器太舊，請更新手機系統。', true);
else if (document.documentElement.dataset.page === 'set') setPage();
else openPage();
