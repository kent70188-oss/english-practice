// 用電腦版的對齊方法（align.js）：把語音辨識出的字對到逐字稿的每一句
import { alignWords } from '../../align.js';
let s = '';
process.stdin.on('data', (d) => (s += d));
process.stdin.on('end', () => {
  const { lines, words, dur } = JSON.parse(s);
  const r = alignWords(lines, words);
  if (!r.matched || r.matched < r.total * 0.3) return process.stdout.write('null');
  process.stdout.write(JSON.stringify({ lines: r.lines.map((ws) => ws.map((x) => +x.toFixed(2))), end: r.end || dur, rate: `${Math.round((r.matched / r.total) * 100)}%` }));
});
