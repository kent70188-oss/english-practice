import { alignWords, envelope, findPauses, alignLines, lineWeight, applyAnchors, wordTimes, wordsOf } from '../../renderer/align.js';
let fail = 0;
const check = (n, ok) => (console.log(`${ok ? '✓' : '✗'} ${n}`), ok || fail++);
// 模擬音檔：8 秒片頭音樂（連續）、0.8 秒空白，然後 12 句話（長度不同），句子間 0.4～0.9 秒停頓，句子裡有 0.15 秒的小停頓
const sr = 8000;
let rnd = 1;
const rand = () => ((rnd = (rnd * 16807) % 2147483647) / 2147483647);
const lines = Array.from({ length: 12 }, (_, i) => 'Phil: ' + 'word '.repeat(4 + ((i * 7) % 11)).trim() + '.');
const segs = [];
let t = 0;
const push = (dur, amp) => segs.push({ t0: t, dur, amp }) && (t += dur);
push(8, 0.3); push(0.8, 0);
const truth = [];
lines.forEach((l, i) => {
  truth.push(t);
  const d = lineWeight(l) * 0.21 * (0.85 + rand() * 0.3); // 語速會變
  // 句子中間插一個短停頓
  push(d * 0.5, 0.4); push(0.12, 0); push(d * 0.5, 0.4);
  push(0.4 + rand() * 0.5, 0);
});
push(6, 0.25); // 片尾音樂
const dur = t;
const s = new Float32Array(Math.ceil(dur * sr));
for (const g of segs) for (let k = Math.floor(g.t0 * sr); k < (g.t0 + g.dur) * sr && k < s.length; k++) s[k] = g.amp * Math.sin(k * 0.3) * (0.6 + 0.4 * rand()) + (rand() - 0.5) * 0.004;
const rms = envelope(s, sr);
const pauses = findPauses(rms);
const { starts } = alignLines(lines.map(lineWeight), pauses, dur);
const err = starts.map((x, i) => Math.abs(x - truth[i]));
console.log('max error', Math.max(...err).toFixed(2), 'first', starts[0].toFixed(2), 'truth', truth[0].toFixed(2));
check('自動略過片頭，第一句對到 ±0.5 秒', err[0] < 0.5);
check('每一句都對到 ±0.6 秒', Math.max(...err) < 0.6);
// 平均分配（舊方法）的誤差比較
const tot = lines.map(lineWeight).reduce((a, b) => a + b, 0);
let acc = 0;
const naive = lines.map((l) => { const x = (acc / tot) * dur; acc += lineWeight(l); return x; });
console.log('naive max error', Math.max(...naive.map((x, i) => Math.abs(x - truth[i]))).toFixed(2));
// 手動對齊
const a = applyAnchors([0, 10, 20, 30], 40, { 1: 12, 3: 34 });
check('手動對齊：兩點之間按比例', a[1] === 12 && a[3] === 34 && Math.abs(a[2] - 23) < 1e-9 && a[0] === 2);
const wt = wordTimes('Phil: Hello there, my friend.', 10, 14);
check('說話者名字不算時間、字依序增加', wt[0] === 10 && wt[1] === 10 && wt[2] > wt[1] && wt[4] < 14 && wordsOf('Phil: Hi')[0].speak === false);
// 自動校正：辨識結果有錯字、漏字、多字
{
  const lines = ['Georgie: Hi Phil.', "Phil: Hi Georgie. Today we're talking about 15-year-olds and tests.", 'Georgie: Interesting!'];
  const rec = [['hi', 9.1], ['phil', 9.4], ['hi', 10.2], ['george', 10.5], ['today', 11.0], ['were', 11.4], ['talking', 11.6], ['about', 12.0], ['fifteen', 12.3], ['year', 12.7], ['olds', 12.9], ['and', 13.2], ['the', 13.3], ['tests', 13.5], ['interesting', 15.0]].map(([w, s]) => ({ w, s, e: s + 0.3 }));
  const r = alignWords(lines, rec);
  check('自動校正：每句開始時間對到辨識結果', r.lines[0][1] === 9.1 && r.lines[1][1] === 10.2 && r.lines[2][1] === 15 && r.lines[1][0] === 10.2);
  check('自動校正：沒對到的字內插、時間不倒退', r.lines[1].every((t, i, a) => i === 0 || t >= a[i - 1]) && r.lines[1][2] > 10.2 && r.lines[1][2] < 11.0);
}
console.log(fail ? `${fail} 個失敗` : '全部通過');
process.exit(fail ? 1 : 0);
