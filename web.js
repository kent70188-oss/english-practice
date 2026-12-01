// 手機版的小調整（不改電腦版程式）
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
