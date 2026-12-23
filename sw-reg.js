// 註冊離線功能；背景裝好新版時，剛打開、還沒碰畫面就直接換成新版，已經在用就等下次打開
if ('serviceWorker' in navigator) {
  const had = !!navigator.serviceWorker.controller;
  let touched = false;
  for (const t of ['pointerdown', 'keydown', 'touchstart']) addEventListener(t, () => (touched = true), { capture: true, once: true, passive: true });
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    let last = 0;
    try { last = +sessionStorage.getItem('ep-reload') || 0; sessionStorage.setItem('ep-reload', Date.now()); } catch { return; }
    if (had && !touched && Date.now() - last > 60000) location.reload();
  });
  addEventListener('load', () => navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).catch(() => {}));
}
