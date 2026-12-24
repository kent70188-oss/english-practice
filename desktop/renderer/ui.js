// 共用：狀態、小工具、圖示、主題
export const ctx = { api: null };
export const state = {
  catalog: { papers: [], errors: [] },
  level: 'all',
  exam: 'all',
  history: [],
  settings: null,
  cur: null,
  allProgress: {},
  book: {},
  vocab: {},
  wrong: { cat: 'all', paper: 'all', practice: null },
  hist: { exam: null },
  words: { selected: null, query: '', dict: {}, flash: null, showAll: false },
};

export const EXAMS = {
  cap: { name: '國中教育會考', short: '會考', level: 'junior', unit: '年', src: '心測中心' },
  bctest: { name: '國中基本學力測驗', short: '基測', level: 'junior', unit: '年', src: '心測中心' },
  saa: { name: '學生學習能力檢測（七、八年級）', short: '學力檢測', level: 'junior', unit: '年', src: '臺中教育大學' },
  gsat: { name: '大學學科能力測驗', short: '學測', level: 'senior', unit: '學年度', src: '大考中心' },
  ast: { name: '大學指定科目考試', short: '指考', level: 'senior', unit: '學年度', src: '大考中心' },
  tvet: { name: '四技二專統一入學測驗（統測）', short: '統測', level: 'senior', unit: '學年度', src: '技專校院入學測驗中心' },
  police: { name: '警專入學考試', short: '警專', level: 'senior', unit: '期', src: '臺灣警察專科學校' },
  listen: { name: '國中教育會考 英語聽力', short: '會考聽力', level: 'junior', unit: '年', src: '心測中心（試題本、語音檔、參考答案）' },
  listen_hs: { name: '高中英語聽力測驗（大考中心）', short: '高中英聽', level: 'senior', unit: '年', src: '大考中心（試題示例、語音檔、參考答案）' },
  listen_toefl: { name: 'TOEFL 托福聽力（ETS 官方練習卷）', short: '托福聽力', level: 'senior', unit: '', src: 'ETS 官網（只供個人練習）' },
  cert: { name: '英文檢定官方樣題', short: '檢定', level: 'senior', unit: '', src: '各檢定官網（只供個人練習）' },
};
export const SENIOR_EXAMS = ['gsat', 'ast', 'tvet', 'police', 'cert'];
// 「哪一回」的簡短名稱，例如「學測 115」「基測 95 第一次」「警專 44 期」
export function paperLabel(it) {
  const p = state.catalog?.papers?.find((x) => x.id === it.paperId);
  const ex = EXAMS[it.exam || p?.exam];
  if (!ex) return p?.title || it.title || '自行匯入';
  if ((it.exam || p?.exam) === 'cert') return p?.label || it.title || '檢定';
  if ((it.exam || p?.exam) === 'listen_toefl') return p?.round ? `TOEFL ${p.round}` : it.title || '托福聽力';
  if ((it.exam || p?.exam) === 'police') return `警專 ${p?.period || (it.year ? it.year - 70 : '')} 期`;
  const round = p?.round && !/期/.test(p.round) ? ` ${p.round}` : '';
  return `${ex.short} ${it.year ?? p?.year ?? ''}${round}`.trim();
}
// ---------- 返回上一筆：記住看過的頁面與單字 ----------
export const nav = { stack: [], snapshot: null, restore: null, onChange: null };
export function navPush() {
  const snap = nav.snapshot?.();
  if (!snap) return;
  const last = nav.stack[nav.stack.length - 1];
  if (last && JSON.stringify(last) === JSON.stringify(snap)) return;
  nav.stack.push(snap);
  if (nav.stack.length > 60) nav.stack.shift();
  nav.onChange?.();
}
export function navBack() {
  const s = nav.stack.pop();
  nav.onChange?.();
  if (s) nav.restore?.(s);
  return !!s;
}
export const isHigh = (exam) => SENIOR_EXAMS.includes(exam);

export const $ = (s, el = document) => el.querySelector(s);
export const $$ = (s, el = document) => [...el.querySelectorAll(s)];
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export const errMsg = (e) => String(e?.message || e).replace(/^Error invoking remote method '[^']+': (Error: )?/, '');
export const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0);

// 右下角的提示：「…中」「3/10」「40%」這種進度會留著轉圈，直到有新的訊息；其他的（做好了）3 秒後自己消失
let statusT = 0;
export function setStatus(msg) {
  const el = $('#status'), going = /中…?$|…|\d\/\d|%/.test(msg || '');
  clearTimeout(statusT);
  el.textContent = msg || '';
  el.classList.toggle('done', !going);
  if (msg && !going) statusT = setTimeout(() => { el.textContent = ''; }, 3000);
}
export function toastError(e) {
  console.error(e);
  setStatus('');
  alert(errMsg(e));
}
export function fmtTime(s) {
  s = Math.abs(Math.round(s));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const ss = String(s % 60).padStart(2, '0');
  return `${h ? h + ':' + String(m).padStart(2, '0') : m}:${ss}`;
}

// ---------- 圖示（20×20，線條） ----------
const P = {
  home: '<path d="M3.2 9.1c0-.7.3-1.3.8-1.7l4.5-3.8a2.3 2.3 0 0 1 3 0L16 7.4c.5.4.8 1 .8 1.7v5a3 3 0 0 1-3 3H6.2a3 3 0 0 1-3-3Z"/><path d="M7.7 13.2c1.4 1.1 3.2 1.1 4.6 0"/>',
  pen: '<path d="M13.5 3.5l3 3-9 9H4.5v-3z"/><path d="M11.5 5.5l3 3"/>',
  star: '<path d="M10 3l2.1 4.4 4.9.7-3.5 3.4.8 4.8L10 14l-4.3 2.3.8-4.8L3 8.1l4.9-.7z"/>',
  book: '<path d="M10 5.5C8.6 4.4 6.6 4 3.5 4v11c3.1 0 5.1.4 6.5 1.5M10 5.5C11.4 4.4 13.4 4 16.5 4v11c-3.1 0-5.1.4-6.5 1.5M10 5.5v11"/>',
  wrong: '<circle cx="10" cy="10" r="7"/><path d="M7.5 7.5l5 5M12.5 7.5l-5 5"/>',
  paper: '<rect x="3.9" y="2.7" width="12.2" height="14.6" rx="3.4"/><path d="M7.4 7h5.2M7.4 10h5.2M7.4 13h2.4"/>',
  type: '<path d="M2.5 16 7 5l4.5 11M4.2 12h5.6"/><path d="M15.5 5v5M13 7.5h5M13 14.5h5"/>',
  words: '<path d="M2.6 14.7 6 5.7c.3-.9 1.5-.9 1.8 0l3.4 9M3.9 11.6h6"/><circle cx="14.7" cy="12" r="2.7"/><path d="M17.4 9.4v5.3"/>',
  chart: '<path d="M3.5 3.5v13h13"/><path d="M6.5 12.5l3-3.5 2.5 2 4-5"/>',
  gear: '<path d="M9.55 2.97Q10.00 2.75 10.45 2.97Q10.90 3.18 11.24 3.63Q11.59 4.08 11.89 4.39Q12.20 4.69 12.63 4.69Q13.06 4.70 13.62 4.62Q14.19 4.55 14.66 4.71Q15.13 4.87 15.29 5.34Q15.45 5.81 15.38 6.38Q15.30 6.94 15.31 7.37Q15.31 7.80 15.61 8.11Q15.92 8.41 16.37 8.76Q16.82 9.10 17.03 9.55Q17.25 10.00 17.03 10.45Q16.82 10.90 16.37 11.24Q15.92 11.59 15.61 11.89Q15.31 12.20 15.31 12.63Q15.30 13.06 15.38 13.62Q15.45 14.19 15.29 14.66Q15.13 15.13 14.66 15.29Q14.19 15.45 13.62 15.38Q13.06 15.30 12.63 15.31Q12.20 15.31 11.89 15.61Q11.59 15.92 11.24 16.37Q10.90 16.82 10.45 17.03Q10.00 17.25 9.55 17.03Q9.10 16.82 8.76 16.37Q8.41 15.92 8.11 15.61Q7.80 15.31 7.37 15.31Q6.94 15.30 6.38 15.38Q5.81 15.45 5.34 15.29Q4.87 15.13 4.71 14.66Q4.55 14.19 4.62 13.62Q4.70 13.06 4.69 12.63Q4.69 12.20 4.39 11.89Q4.08 11.59 3.63 11.24Q3.18 10.90 2.97 10.45Q2.75 10.00 2.97 9.55Q3.18 9.10 3.63 8.76Q4.08 8.41 4.39 8.11Q4.69 7.80 4.69 7.37Q4.70 6.94 4.62 6.38Q4.55 5.81 4.71 5.34Q4.87 4.87 5.34 4.71Q5.81 4.55 6.38 4.62Q6.94 4.70 7.37 4.69Q7.80 4.69 8.11 4.39Q8.41 4.08 8.76 3.63Q9.10 3.18 9.55 2.97Z"/><circle cx="10" cy="10" r="2.400"/>',
  import: '<path d="M10 3.5v9M6.5 9l3.5 3.5L13.5 9M4 15.5h12"/>',
  refresh: '<path d="M16 10a6 6 0 1 1-1.8-4.3M16 3.8V7h-3.2"/>',
  back: '<path d="M11.5 4.5L6 10l5.5 5.5"/>',
  expand: '<path d="M3.5 7.5v-4h4M16.5 7.5v-4h-4M3.5 12.5v4h4M16.5 12.5v4h-4"/>',
  shrink: '<path d="M7.5 3.5v4h-4M12.5 3.5v4h4M7.5 16.5v-4h-4M12.5 16.5v-4h4"/>',
  clock: '<circle cx="10" cy="10" r="6.5"/><path d="M10 6.5V10l2.3 1.5"/>',
  trash: '<path d="M4 6h12M8 6V4.5h4V6M5.5 6l.8 10h7.4l.8-10"/>',
  read: '<path d="M10 5.7C8.7 4.5 7 4 5 4h-.5a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2H5c2 0 3.7.5 5 1.7 1.3-1.2 3-1.7 5-1.7h.5a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2H15c-2 0-3.7.5-5 1.7Z"/><path d="M10 5.7v11"/>',
  lesson: '<path d="M8.9 4.1 3.1 6.9c-.9.4-.9 1.7 0 2.1l5.8 2.8c.7.3 1.5.3 2.2 0L16.9 9c.9-.4.9-1.7 0-2.1l-5.8-2.8c-.7-.3-1.5-.3-2.2 0Z"/><path d="M5.4 10.4v2.7c0 1.8 2.1 3.1 4.6 3.1s4.6-1.3 4.6-3.1v-2.7"/>',
  video: '<rect x="2.2" y="4.6" width="11" height="10.8" rx="3.4"/><path d="m13.2 8.9 2.7-1.8c.8-.5 1.9 0 1.9 1v3.8c0 1-1.1 1.5-1.9 1l-2.7-1.8"/>',
  headphones: '<path d="M3.2 13V10a6.8 6.8 0 0 1 13.6 0v3"/><rect x="3.2" y="11.2" width="3.7" height="5.8" rx="1.85"/><rect x="13.1" y="11.2" width="3.7" height="5.8" rx="1.85"/>',
  speaker: '<path d="M3.5 8h3l4-3v10l-4-3h-3z"/><path d="M13.5 7.5a3.5 3.5 0 0 1 0 5M15.5 5.5a6.3 6.3 0 0 1 0 9"/>',
  search: '<circle cx="8.5" cy="8.5" r="5"/><path d="M12.3 12.3L16.5 16.5"/>',
  check: '<path d="M4 10.5l3.5 3.5L16 5.5"/>',
  x: '<path d="M5 5l10 10M15 5L5 15"/>',
  info: '<circle cx="10" cy="10" r="7"/><path d="M10 9v4.5M10 6.5v.2"/>',
  open: '<path d="M11 4h5v5M16 4l-7 7M14 11.5V16H4V6h4.5"/>',
  play: '<path d="M7 4.8v10.4c0 .6.7 1 1.2.7l8-5.2c.5-.3.5-1.1 0-1.4l-8-5.2c-.5-.3-1.2 0-1.2.7Z" fill="currentColor"/>',
  pause: '<path d="M7 5v10M13 5v10" stroke-width="2.6"/>',
  minus: '<path d="M5 10h10"/>',
  plus: '<path d="M10 5v10M5 10h10"/>',
  list: '<path d="M7 5.5h9M7 10h9M7 14.5h9M3.8 5.5h.2M3.8 10h.2M3.8 14.5h.2"/>',
};
export const icon = (name) =>
  `<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[name] || ''}</svg>`;
export function fillIcons(root = document) {
  for (const el of $$('[data-icon]', root)) if (!el.firstChild) el.innerHTML = icon(el.dataset.icon);
}

// ---------- 主題 ----------
const mq = window.matchMedia('(prefers-color-scheme: dark)');
export function applyTheme(pref = 'system') {
  const dark = pref === 'dark' || (pref === 'system' && mq.matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
}
mq.addEventListener?.('change', () => applyTheme(state.settings?.theme || 'system'));
export function applyColor(c = 'blue') {
  document.documentElement.dataset.color = c || 'blue';
}

// ---------- 發音（使用 Windows 內建語音，免費） ----------
// 中文版 Windows 預設聲音常是中文（例如 Hanhan、Yating），直接唸英文會有中文口音，
// 所以一定要明確指定英文的聲音。
const ACCENT = { 'en-US': '美式', 'en-GB': '英式', 'en-AU': '澳洲', 'en-CA': '加拿大', 'en-IN': '印度', 'en-IE': '愛爾蘭', 'en-NZ': '紐西蘭', 'en-ZA': '南非', 'en-SG': '新加坡', 'en-HK': '香港', 'en-PH': '菲律賓' };
const FEMALE = /zira|aria|jenny|hazel|susan|eva|linda|heather|catherine|sonia|libby|natasha|clara|emma|michelle|ana|ava|samantha|karen|moira|tessa|serena|female|woman/i;
const MALE = /david|mark|guy|george|james|richard|ryan|william|sean|christopher|eric|brian|andrew|roger|steffan|daniel|alex|fred|tom|male|man\b/i;
let voiceList = [];
// iPhone、Mac 的「特效聲音」（氣泡音、說唱、唱歌、悄悄話、機器人…）不適合學英文，不列出來。
// 名字是英文時看名字；手機設成中文時名字可能是中文（泡泡、超級巨星…），所以也看系統代號：
// 舊式特效聲音是 com.apple.speech.synthesis.voice.*，很舊的機器聲 Eloquence（Eddy、Flo、Grandpa…）是 com.apple.eloquence.*
const NOVELTY = /\b(bad news|good news|bahh|bells|boing|bubbles|cellos|jester|organ|superstar|trinoids|whisper|wobble|zarvox|albert|fred|junior|kathy|ralph|deranged|hysterical|pipe organ|eddy|flo|grandma|grandpa|reed|rocko|sandy|shelley)\b/i;
// 蘋果裝置（iPhone、Mac）只留正式的朗讀聲音：com.apple.voice.*（一般、加強版、高音質）和 Siri；其他 com.apple.* 都是特效或老式機器聲
const appleOdd = (v) => /^com\.apple\./i.test(v.voiceURI || '') && !/^com\.apple\.(voice\.|ttsbundle\.siri)/i.test(v.voiceURI);
const novelty = (v) => appleOdd(v) || NOVELTY.test(v.name) || /speech\.synthesis\.voice|eloquence|novelty/i.test(v.voiceURI || '') || /泡泡|氣泡|鈴|風琴|大提琴|低語|悄悄|超級巨星|壞消息|好消息|小丑|機器人|說唱|饒舌/.test(v.name);
function refreshVoices() {
  try {
    const all = speechSynthesis.getVoices().filter((v) => /^en([-_]|$)/i.test(v.lang));
    voiceList = all.filter((v) => !novelty(v));
    if (!voiceList.length) voiceList = all; // 萬一只剩這些，總比沒有聲音好
  } catch {
    voiceList = [];
  }
  const rank = (v) => (/natural|neural|online|enhanced|premium|siri/i.test(v.name) ? 0 : 1) * 10 + (/en[-_]US/i.test(v.lang) ? 0 : /en[-_]GB/i.test(v.lang) ? 1 : 2);
  voiceList.sort((a, b) => rank(a) - rank(b) || a.name.localeCompare(b.name));
  window.dispatchEvent(new Event('voices-changed'));
}
try {
  refreshVoices();
  speechSynthesis.addEventListener?.('voiceschanged', refreshVoices);
} catch {}

export function englishVoices() {
  return voiceList.map((v) => {
    const lang = v.lang.replace('_', '-');
    const short = v.name.replace(/^Microsoft\s+/i, '').replace(/\s*(Online)?\s*\(Natural\)/i, '').replace(/\s*-\s*English.*$/i, '').replace(/\s+Desktop$/i, '');
    const gender = FEMALE.test(v.name) ? '女聲' : MALE.test(v.name) ? '男聲' : '';
    return { id: v.voiceURI || v.name, name: short, accent: ACCENT[lang] || lang, gender, natural: /natural|neural|online/i.test(v.name), local: v.localService };
  });
}
function pickVoice(id) {
  if (!voiceList.length) refreshVoices();
  return voiceList.find((v) => (v.voiceURI || v.name) === id) || voiceList[0] || null;
}

// 唸之前整理文字：空格線、選項代號、題號、中文都不要唸出來
export function speechText(text) {
  return String(text || '')
    .replace(/[　-〿㐀-鿿＀-￯]+/g, ' ')
    .replace(/_{2,}|＿+|\.{4,}/g, ' blank, ')
    .replace(/\(\s*[A-D]\s*\)/g, ', ')
    .replace(/^\s*\d{1,2}\s*[.、)]\s*/, '')
    .replace(/\bsb\b/g, 'somebody')
    .replace(/\bsth\b/g, 'something')
    .replace(/\bone's\b/g, "one's")
    .replace(/…|\.\.\./g, ', ')
    .replace(/\s+/g, ' ')
    .trim();
}

let noVoiceWarned = false;
// 單字的真人發音（手機版：維基共享資源的美式錄音，data/words/），有錄音的字優先播錄音
let wordAudio = null;
let wordPlayer = null;
fetch('data/words/index.json').then((r) => (r.ok ? r.json() : null)).then((j) => (wordAudio = j)).catch(() => {});
// 考古題例句的 AI 語音（美國腔女聲，GitHub 自動錄好放在音檔倉庫的 exsay/）；編號算法要跟 tools/web_ex_audio.py 一樣
let exAudio = null;
// 音檔放在另一個倉庫 english-practice-media（網址開頭一樣，算同一個網站）；那邊讀不到才讀 data/
let exBase = 'data/';
(async () => {
  for (const base of window.EP_WEB ? ['../english-practice-media/', 'data/'] : []) {
    const j = await fetch(base + 'exsay/index.json').then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (Array.isArray(j)) return void ((exBase = base), (exAudio = new Set(j)));
  }
})();
export function exId(s) {
  let h = 0xcbf29ce484222325n;
  for (const b of new TextEncoder().encode(s)) h = ((h ^ BigInt(b)) * 0x100000001b3n) & 0xffffffffffffffffn;
  return h.toString(16).padStart(16, '0');
}
function playClip(src, rate) {
  speechSynthesis.cancel();
  wordPlayer ||= new Audio();
  wordPlayer.src = src;
  // 真人錄音也照「設定 → 唸英文的速度」放慢／加快（音調不變）。
  // 錄音是用拉長聲音的方式放慢，太慢（低於 0.75 倍）母音會拖得不自然、有回音感，所以最慢只放到 0.75 倍
  const r = Math.min(1.5, Math.max(0.75, Number(rate ?? state.settings?.speechRate) || 1));
  wordPlayer.preservesPitch = true;
  wordPlayer.webkitPreservesPitch = true;
  wordPlayer.defaultPlaybackRate = r;
  wordPlayer.playbackRate = r;
  return wordPlayer.play();
}
function playEx(t, rate) {
  if (!exAudio || !t) return false;
  const id = exId(t);
  if (!exAudio.has(id)) return false;
  try {
    playClip(`${exBase}exsay/${id}.mp3`, rate).catch(() => speakTts(t, {}, rate));
    return true;
  } catch {
    return false;
  }
}
function playWord(t, rate) {
  const e = wordAudio?.[t.trim().toLowerCase()];
  if (!e) return false;
  try {
    playClip('data/words/' + e[0], rate).catch(() => {});
    return true;
  } catch {
    return false;
  }
}
export function speak(text, { voice, rate } = {}) {
  try {
    const t = speechText(text);
    if (!t) return;
    if (!voice && /^[A-Za-z][A-Za-z' -]{0,30}$/.test(t) && playWord(t, rate)) return;
    if (!voice && (playEx(String(text).trim(), rate) || playEx(t, rate))) return;
    speakTts(t, { voice }, rate);
  } catch {}
}
function speakTts(t, { voice } = {}, rate) {
  try {
    const u = new SpeechSynthesisUtterance(t);
    const v = pickVoice(voice ?? state.settings?.voice);
    if (v) {
      u.voice = v;
      u.lang = v.lang;
    } else {
      u.lang = 'en-US';
      if (!noVoiceWarned) {
        noVoiceWarned = true;
        toastError('這台電腦沒有英文語音，發音可能不正確。請到「設定 → 發音」按「新增英文語音」。');
      }
    }
    u.rate = Number(rate ?? state.settings?.speechRate) || 0.8;
    speechSynthesis.cancel();
    speechSynthesis.speak(u);
  } catch {}
}

// 例句旁邊的小喇叭：任何頁面放 sayBtn(英文) 就能聽，不用另外接事件（capture：不會順便觸發外面的卡片）
export const sayBtn = (text) => `<button class="say-mini" data-speak="${esc(String(text ?? '').replace(/_{2,}|＿+/g, ' … '))}" aria-label="聽這句">🔊</button>`;
document.addEventListener('click', (e) => {
  const b = e.target.closest?.('[data-speak]');
  if (!b) return;
  e.stopPropagation();
  e.preventDefault();
  speak(b.dataset.speak);
}, true);

// 點到 data-open 的連結就用瀏覽器開啟
document.addEventListener('click', (e) => {
  const a = e.target.closest('[data-open]');
  if (!a) return;
  e.preventDefault();
  ctx.api?.openExternal(a.dataset.open);
});

// ---------- 今日任務：記錄今天做了哪幾項（words 單字、listen 聽／看、lesson 教學） ----------
export const todayKey = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
// 每天的學習量（每週學習報告用）：聽／看幾秒、做完幾課教學
export function statAdd(k, n = 1) {
  try {
    const all = JSON.parse(localStorage.getItem('ep-stats') || '{}');
    const t = (all[todayKey()] ||= {});
    t[k] = (t[k] || 0) + n;
    for (const d of Object.keys(all).sort().slice(0, -60)) delete all[d];
    localStorage.setItem('ep-stats', JSON.stringify(all));
  } catch {}
}
export function statsGet() {
  try { return JSON.parse(localStorage.getItem('ep-stats') || '{}'); } catch { return {}; }
}
export function dailyAll() {
  try { return JSON.parse(localStorage.getItem('ep-daily') || '{}'); } catch { return {}; }
}
export function dailyGet() {
  try { const all = JSON.parse(localStorage.getItem('ep-daily') || '{}'); return all[todayKey()] || {}; } catch { return {}; }
}
export function markDaily(k) {
  try {
    const all = JSON.parse(localStorage.getItem('ep-daily') || '{}');
    const t = (all[todayKey()] ||= {});
    if (t[k]) return;
    t[k] = Date.now();
    for (const d of Object.keys(all).sort().slice(0, -60)) delete all[d]; // 只留 60 天
    localStorage.setItem('ep-daily', JSON.stringify(all));
    document.dispatchEvent(new CustomEvent('ep-daily', { detail: k }));
  } catch {}
}

// ---------- 看過／做完的紀錄（影片、YouTube、閱讀文章）：{ 代號: 完成時間 } ----------
let SEEN = null;
const seenAll = () => { if (!SEEN) { try { SEEN = JSON.parse(localStorage.getItem('ep-seen') || '{}'); } catch { SEEN = {}; } } return SEEN; };
export const isSeen = (k) => !!seenAll()[k];
export function markSeen(k) {
  const s = seenAll();
  if (s[k]) return;
  s[k] = Date.now();
  try { localStorage.setItem('ep-seen', JSON.stringify(s)); } catch {}
  document.dispatchEvent(new CustomEvent('ep-seen', { detail: k }));
}
// 書的章節重新編號：把看過的記號換到新的章（併在一起的每一段都看過才算）
export function remapSeen(prefix, map) {
  const s = seenAll(), was = map.map((_, i) => s[`${prefix}${i + 1}`]), now = {};
  if (!was.some(Boolean)) return;
  map.forEach((m, i) => { (now[m[0]] ||= []).push(was[i]); delete s[`${prefix}${i + 1}`]; });
  for (const [n, l] of Object.entries(now)) if (l.every(Boolean)) s[prefix + n] = Math.max(...l);
  try { localStorage.setItem('ep-seen', JSON.stringify(s)); } catch {}
}
// 正在打字，或有寫到一半的字
export const isTyping = () => /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName || '') || [...document.querySelectorAll('textarea')].some((t) => t.offsetParent && t.value.trim());
// 播放到 90% 以上或播完，就算看完／聽完
export function trackDone(media, key) {
  if (!media || !key) return;
  const chk = () => { if (media.duration && (media.ended || media.currentTime / media.duration >= 0.9)) markSeen(key); };
  media.addEventListener('timeupdate', chk);
  media.addEventListener('ended', chk);
}
