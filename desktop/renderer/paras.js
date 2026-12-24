// 太長的段落在畫面上多分幾段（書的資料不變）。中文古典小說原文一段常有一兩千字，手機上整頁都是字
// 回傳要在後面分段的句子編號。lines：{ en, zh, para }；para＝原書在這裡分段
const TALK = /^[^，。！？：；“「]{0,14}(?:道|曰|說|云|問|答|叫|罵|喝|笑)[^，。！？：；“「]{0,3}[：，]\s*[“「『]/;
export function extraBreaks(lines) {
  const out = new Set();
  for (let a = 0; a < lines.length; ) {
    let z = a;
    while (z < lines.length - 1 && !lines[z].para) z++;
    split(lines, a, z, out);
    a = z + 1;
  }
  return out;
}
function split(lines, a, z, out) {
  const cn = !lines[a].en, text = (i) => (cn ? lines[i].zh : lines[i].en) || '';
  // 手機上中文約 6 行、英文約 12 行剛剛好；前後都不留太短的一小截
  const [most, talk, full, least, hard] = cn ? [110, 45, 90, 25, 200] : [700, 9999, 420, 160, 900];
  let left = 0;
  for (let i = a; i <= z; i++) left += text(i).length;
  if (left <= most) return;
  let len = 0, open = 0; // open：引號還沒關，話講到一半不分段
  for (let i = a; i < z; i++) {
    const t = text(i);
    len += t.length; left -= t.length;
    open = Math.max(0, open + (t.match(/[“「]/g) || []).length - (t.match(/[”」]/g) || []).length);
    if (!cn && (t.match(/"/g) || []).length % 2) open = open ? 0 : 1;
    if (left < least || (open && len < hard) || /：$/.test(t)) continue;
    const said = /[”」]$/.test(t), next = TALK.test(text(i + 1));
    if (len >= full || (len >= talk && (said || next))) { out.add(i); len = 0; open = 0; }
  }
}
// 有些書「一句」就好幾百字（標點少，或整段對話算一句）：在句子裡的標點處再切開。回傳切好的幾截
export function pieces(text, cn) {
  const [most, want, least] = cn ? [220, 90, 25] : [900, 420, 120];
  if (text.length <= most) return [text];
  const out = [];
  const cutBy = (t, re) => { // 滿了 want 個字之後，遇到的第一個標點
    let a = 0;
    const got = [];
    for (const m of t.matchAll(re)) { const z = m.index + m[0].length; if (z - a >= want && t.length - z >= least) { got.push(t.slice(a, z)); a = z; } }
    return [...got, t.slice(a)];
  };
  for (const p of cutBy(text, cn ? /[。！？]+[”」』]*/g : /[.?!]["”’']*\s+/g)) out.push(...(p.length <= most ? [p] : cutBy(p, cn ? /[；：，、\s]+/g : /[;:,—]\s*/g).flatMap((x) => (x.length > most * 2 ? cutBy(x, /\s+/g) : [x])))); // 完全沒標點的：切在空白
  return out;
}
// 中文原文的引號統一用「」『』
export const cnQuotes = (t) => t.replace(/“/g, '「').replace(/”/g, '」').replace(/‘/g, '『').replace(/’/g, '』');
