// 首頁「最近更新」：updates.json（改版、新內容，手寫）＋手機上自動更新比對出來的新集數、考卷、發音（web.js 用 logAuto 記下來）
import { esc, $ } from './ui.js';
const LOG = 'upd-log', RAN = 'upd-ran', SEEN = 'upd-open'; // 不用 ep- 開頭：這些不用備份
const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };
const ago = (t) => { const m = Math.max(0, Math.round((Date.now() - Date.parse(t)) / 60000)); return m < 2 ? '剛剛' : m < 60 ? `${m} 分鐘前` : m < 1440 ? `${Math.round(m / 60)} 小時前` : `${Math.round(m / 1440)} 天前`; };
const seen = read(SEEN, ''); // 這次打開之前看到哪裡：之後的標「新」
write(SEEN, new Date().toISOString());
let notes = null, open = false;
const full = new Set(); // 點開看全文的那幾則

// ran：自動更新上次跑的時間；texts：跟上次打開比，新增了什麼
export function logAuto(ran, texts) {
  if (ran) write(RAN, ran);
  if (texts.length) write(LOG, [...texts.map((text) => ({ t: ran || new Date().toISOString(), text })), ...read(LOG, [])].slice(0, 12));
  drawUpdates();
}
export async function drawUpdates() {
  if (!notes) { try { notes = await (await fetch('updates.json')).json(); } catch { notes = []; } }
  const box = $('#hm-upd');
  if (!box) return;
  const items = [...notes, ...read(LOG, [])].sort((a, b) => Date.parse(b.t) - Date.parse(a.t)).slice(0, 12), ran = read(RAN, '');
  box.innerHTML = items.length ? `<section class="upd-card"><div class="upd-h"><h2>最近更新</h2>${ran ? `<span>自動更新 ${ago(ran)}有跑</span>` : ''}</div>
    <ul>${items.slice(0, open ? 12 : 3).map((x) => `<li><span class="upd-t${full.has(x.text) ? ' all' : ''}">${seen && Date.parse(x.t) > Date.parse(seen) ? '<i>新</i>' : ''}${esc(x.text)}</span><small>${ago(x.t)}</small></li>`).join('')}</ul>
    ${items.length > 3 ? `<button class="upd-btn" aria-expanded="${open}">${open ? '收起' : '看更多更新'}</button>` : ''}</section>` : '';
  // 太長的只露出兩行，點一下看全部、再點收起
  box.querySelectorAll('li').forEach((li, i) => {
    const s = li.firstElementChild, key = items[i].text;
    if (!full.has(key) && s.scrollHeight <= s.clientHeight + 2) return;
    const m = Object.assign(document.createElement('button'), { className: 'upd-more', textContent: full.has(key) ? '收起這則' : '看全部' });
    m.setAttribute('aria-expanded', full.has(key));
    li.classList.add('long'); li.append(m);
    li.onclick = () => { full.has(key) ? full.delete(key) : full.add(key); drawUpdates(); };
  });
  const b = $('.upd-btn', box);
  if (b) b.onclick = () => { open = !open; drawUpdates(); };
}
