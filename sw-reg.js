// 註冊離線功能＋打不開時自動修復（最先載入，不靠其他程式）。有新版會在背景裝好，關掉 App 再開就換過去
// 顏色最先套用：等程式載完才套，深色模式會先閃一片白
(() => {
  let s = {};
  try { s = JSON.parse(localStorage.getItem('ep-settings')) || {}; } catch {}
  const d = document.documentElement;
  d.dataset.theme = s.theme === 'dark' || (s.theme !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches) ? 'dark' : 'light';
  d.dataset.color = s.color || 'blue';
})();
// 閃退紀錄：畫面開著時每 5 秒記一下在哪一頁；正常離開（切到背景、換頁）會清掉，所以打開時還在＝上次閃退了。設定頁看得到
(() => {
  const LIVE = 'run-live', LOG = 'run-crash', get = (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, put = (k, v) => { try { v ? localStorage.setItem(k, JSON.stringify(v)) : localStorage.removeItem(k); } catch {} };
  const was = get(LIVE), t0 = Date.now();
  if (was?.t) { put(LOG, [was, ...(get(LOG) || [])].slice(0, 5)); if (t0 - was.t < 864e5) window.EP_CRASH = was; }
  put(LIVE, null);
  const beat = () => {
    if (document.hidden || !document.querySelector('.nav')) return;
    const q = (s) => document.querySelector(s);
    put(LIVE, { t: Date.now(), up: Math.round((Date.now() - t0) / 1000), tab: q('.nav button[aria-current="page"]')?.dataset.tab || '', at: (q('#read-body .rd-art') && q('#bk-chpick')?.selectedOptions[0]?.textContent) || '', off: !!window.EP_OFFLINE?.busy(), v: (q('#appbar-ver')?.textContent || '').slice(0, 20) });
  };
  setInterval(beat, 5000);
  document.addEventListener('visibilitychange', () => (document.hidden ? put(LIVE, null) : beat()));
  addEventListener('pagehide', () => put(LIVE, null));
})();
(() => {
  let up = false, tried = 0;
  try { tried = +sessionStorage.getItem('ep-fix') || 0; } catch {}
  const sw = navigator.serviceWorker;
  // app.js 全部載入、開始執行時會叫這個
  window.epUp = () => {
    up = true;
    document.getElementById('ep-broke')?.remove();
    setTimeout(() => { try { sessionStorage.removeItem('ep-fix'); } catch {} sw?.controller?.postMessage('ep-ready'); }, 4000);
  };
  // 只清 App 程式的暫存；書、進度、離線資料都不動
  const fix = async () => {
    try { sessionStorage.setItem('ep-fix', Date.now()); } catch {}
    const work = (async () => {
      const reg = await sw?.getRegistration();
      reg?.waiting?.postMessage('ep-skip');
      for (const k of await caches.keys()) if (k.startsWith('ep-app-')) await caches.delete(k);
      if (!reg?.waiting) await reg?.unregister();
    })().catch(() => {});
    await Promise.race([work, new Promise((ok) => setTimeout(ok, 5000))]);
    location.reload();
  };
  const broke = () => {
    if (up || document.getElementById('ep-broke')) return;
    const on = navigator.onLine;
    if (on && !tried) return void fix(); // 第一次自己修，還是不行才問
    const d = document.createElement('div');
    d.id = 'ep-broke';
    d.style.cssText = 'position:fixed;inset:0;z-index:99999;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;padding:24px;background:#fff;color:#222;font:18px/1.6 system-ui;text-align:center';
    d.innerHTML = `<div>${on ? '程式沒有載入完整' : '沒有網路，程式沒有載入完整。<br>連上網路後再按下面的按鈕'}<br><small>你的書和進度都還在</small></div><button style="min-height:54px;padding:0 28px;border:0;border-radius:14px;background:#0f6cbd;color:#fff;font-size:18px">修復並重新打開</button>`;
    d.querySelector('button').onclick = fix;
    (document.body || document.documentElement).append(d);
  };
  // 程式檔載入失敗、新舊版混在一起：馬上知道；什麼都沒發生但一直沒開：等 20 秒
  addEventListener('error', (e) => { if (!up && (e.target?.tagName === 'SCRIPT' || /module|import|export|SyntaxError/i.test(e.message || ''))) setTimeout(broke, 300); }, true);
  addEventListener('load', () => setTimeout(broke, 20000));
  if (sw) addEventListener('load', () => sw.register('sw.js', { updateViaCache: 'none' }).catch(() => {}));
})();
