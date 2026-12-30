// 用電腦版的對齊方法（align.js）：把語音辨識出的字對到逐字稿的每一句
// 輸入 {lines, words, dur, extra}；extra=true 時，逐字稿沒寫到的片頭／片尾（pre、post）和節目中間的廣告（ads）也一起回傳
import { alignWords, extraLines, midAds } from '../renderer/align.js';
let s = '';
process.stdin.on('data', (d) => (s += d));
process.stdin.on('end', () => {
  const { lines, words, dur, extra } = JSON.parse(s);
  const r = alignWords(lines, words);
  if (!r.matched || r.matched < r.total * 0.3) return process.stdout.write('null');
  const out = { lines: r.lines.map((ws) => ws.map((x) => +x.toFixed(2))), end: r.end || dur, rate: `${Math.round((r.matched / r.total) * 100)}%` };
  if (extra) {
    const ex = extraLines(r);
    out.pre = ex.pre;
    out.post = ex.post;
    out.ads = midAds(r);
  }
  process.stdout.write(JSON.stringify(out));
});
