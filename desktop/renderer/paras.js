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
  // 中文約 6 行、英文約 15 行以內剛剛好；前後都不留太短的一小截
  const [most, talk, full, least, hard] = cn ? [130, 45, 110, 25, 320] : [800, 9999, 420, 160, 1500];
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
// 中文原文的引號統一用「」『』
export const cnQuotes = (t) => t.replace(/“/g, '「').replace(/”/g, '」').replace(/‘/g, '『').replace(/’/g, '』');
