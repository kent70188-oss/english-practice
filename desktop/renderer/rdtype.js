// 閱讀的字體設定：字的大小、行距、段落間距（經典好書和 VOA 短文共用，存在 ep-rd-type，會跟著備份）
// 預設值照使用者平常看小說的樣子：字 20、行距寬、段落間多留一點
import { icon } from './ui.js';
const KEY = 'ep-rd-type', BASE = { s: 20, l: 2, p: 1 }, MIN = 14, MAX = 34;
const LINE = [['緊', 1.6], ['中', 1.95], ['寬', 2.35]], GAP = [['小', 0.3], ['中', 0.65], ['大', 1.2]];
let v = { ...BASE };
try {
  const o = JSON.parse(localStorage.getItem(KEY)) || {};
  if (o.s >= MIN && o.s <= MAX) v.s = +o.s;
  if (LINE[o.l]) v.l = o.l;
  if (GAP[o.p]) v.p = o.p;
} catch {}
function apply() {
  const st = document.documentElement.style;
  st.setProperty('--rd-fs', `${v.s}px`); st.setProperty('--rd-lh', LINE[v.l][1]); st.setProperty('--rd-gap', `${GAP[v.p][1]}em`);
}
apply();
export const typeBtn = () => `<button class="rd-tool" data-rdtype aria-haspopup="dialog"><span class="ic">${icon('type')}</span><span>字體</span></button>`;
let box = null;
export function closeType() { box?.remove(); box = null; }
function draw() {
  const seg = (k, list, name) => `<div class="rt-row"><span>${name}</span><div class="rt-seg" role="group" aria-label="${name}">${list.map(([t], i) => `<button data-rt="${k}" data-v="${i}" aria-pressed="${v[k] === i}">${t}</button>`).join('')}</div></div>`;
  box.innerHTML = `<div class="rt-h"><b>字體設定</b><button data-rtx aria-label="關閉">${icon('x')}</button></div>
    <div class="rt-row"><span>字體大小</span><div class="rt-seg"><button data-rt="s" data-v="-1" aria-label="字變小" ${v.s <= MIN ? 'disabled' : ''}>−</button><output>${v.s}</output><button data-rt="s" data-v="1" aria-label="字變大" ${v.s >= MAX ? 'disabled' : ''}>＋</button></div></div>
    ${seg('l', LINE, '行距')}${seg('p', GAP, '段落間距')}
    <button class="rt-base" data-rt="base">恢復預設</button>`;
}
// 改字體時，正在看的那一句留在原來的位置，不要跳走
function keep(fn) {
  const view = document.querySelector('#view-read'), y = 160, s = [...document.querySelectorAll('#read-body .rd-s')].find((e) => e.getBoundingClientRect().bottom > y), was = s?.getBoundingClientRect().top;
  fn();
  if (s && view) view.scrollTop += s.getBoundingClientRect().top - was;
}
document.addEventListener('click', (e) => {
  if (e.target.closest('[data-rdtype]')) {
    if (box) return closeType();
    box = Object.assign(document.createElement('div'), { className: 'rd-type' });
    box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', '字體設定');
    draw(); document.body.append(box);
    return;
  }
  if (!box) return;
  const b = e.target.closest('.rd-type [data-rt]');
  if (b) {
    const k = b.dataset.rt, n = +b.dataset.v;
    keep(() => { if (k === 'base') v = { ...BASE }; else v[k] = k === 's' ? Math.min(MAX, Math.max(MIN, v.s + n)) : n; apply(); });
    try { localStorage.setItem(KEY, JSON.stringify(v)); } catch {}
    draw();
    box.querySelector(k === 'base' ? '.rt-base' : `[data-rt="${k}"][data-v="${n}"]`)?.focus({ preventScroll: true });
  } else if (e.target.closest('[data-rtx]') || !e.target.closest('.rd-type')) {
    if (!e.target.closest('button, a, select, input')) { e.stopPropagation(); e.preventDefault(); } // 點旁邊只是關掉，不要順便打開那句的中文
    closeType();
  }
}, true);
