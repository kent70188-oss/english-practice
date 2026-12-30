// 逐字稿對時：BBC 等節目的逐字稿沒有時間標記，所以
// 1. 分析音檔找出「停頓」（說話間的空白），把每一句的開頭對到最合理的停頓上（也會自動略過片頭音樂）
// 2. 句子裡面依每個字的音節數和標點估算每個字的時間（一字一字反白）
// 3. 使用者可以手動對齊：在「對齊」模式點一句，就把那一句定在目前的播放時間

const SPEAKER = /^([A-Z][\w'.-]*(?: [A-Z][\w'.-]*)?):\s*/;

// 一個字大約幾個音節（數母音組），數字唸起來比較長
export function syllables(word) {
  const w = word.toLowerCase().replace(/[^a-z0-9']/g, '');
  if (!w) return 0;
  if (/^\d+$/.test(w)) return Math.min(8, w.length * 1.3);
  let n = (w.match(/[aeiouy]+/g) || []).length;
  if (/[^aeiou]e$/.test(w) && n > 1) n--;
  return Math.max(1, n);
}

// 把一句英文拆成字，回傳 [{t: 顯示的字, w: 權重, speak: 有沒有唸出來}]
export function wordsOf(en) {
  const out = [];
  const m = en.match(SPEAKER);
  let rest = en;
  if (m) {
    out.push({ t: m[0].trimEnd(), w: 0, speak: false });
    rest = en.slice(m[0].length);
  }
  for (const tok of rest.split(/\s+/).filter(Boolean)) {
    let w = syllables(tok) + 0.35; // 每個字之間的小空隙
    if (/[,;:]["')\]]?$/.test(tok)) w += 0.9;
    if (/[.!?…]["')\]]?$/.test(tok)) w += 1.6;
    out.push({ t: tok, w, speak: w > 0.35 });
  }
  return out;
}
export const lineWeight = (en) => Math.max(1, wordsOf(en).reduce((a, x) => a + x.w, 0));

// 音量包絡線：每 frame 秒一個 RMS
export function envelope(samples, sr, frame = 0.02) {
  const n = Math.max(1, Math.round(sr * frame));
  const out = new Float32Array(Math.floor(samples.length / n));
  for (let i = 0; i < out.length; i++) {
    let s = 0;
    for (let k = i * n, e = k + n; k < e; k++) s += samples[k] * samples[k];
    out[i] = Math.sqrt(s / n);
  }
  return out;
}

// 找停頓：比背景音量高一點點以下、連續至少 minDur 秒
export function findPauses(rms, frame = 0.02, minDur = 0.14) {
  const sorted = Float32Array.from(rms).sort();
  const q = (p) => sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * p))] || 0;
  const floor = q(0.08);
  const speech = q(0.6);
  const thr = floor + (speech - floor) * 0.22;
  const out = [];
  let st = -1;
  for (let i = 0; i <= rms.length; i++) {
    const quiet = i < rms.length && rms[i] <= thr;
    if (quiet && st < 0) st = i;
    if (!quiet && st >= 0) {
      const d = (i - st) * frame;
      if (d >= minDur) out.push({ s: st * frame, e: i * frame, t: ((st + i) / 2) * frame, d });
      st = -1;
    }
  }
  return out;
}

// 把每一句的開始時間對到停頓上（動態規劃）。weights：每一句的長度權重；回傳每一句的開始時間
export function alignLines(weights, pauses, dur) {
  const N = weights.length;
  if (!N || !dur) return [];
  const total = weights.reduce((a, b) => a + b, 0);
  const cum = [0];
  for (const w of weights) cum.push(cum[cum.length - 1] + w);
  // 開始：0 或前面 45 秒內的停頓結束處（略過片頭）；結束：最後 60 秒內的停頓開始處（略過片尾）
  const strong = (arr, k) => arr.sort((a, b) => b.d - a.d).slice(0, k);
  // 片頭音樂後面通常有一段明顯的停頓：從那裡開始的加分
  const Ss = [{ t: 0, b: 0 }, ...strong(pauses.filter((p) => p.e < Math.min(45, dur * 0.25)), 9).map((p) => ({ t: p.e, b: Math.min(1, p.d / 0.6) * 0.8 }))];
  const Es = [{ t: dur, b: 0 }, ...strong(pauses.filter((p) => p.s > dur - Math.min(60, dur * 0.25)), 9).map((p) => ({ t: p.s, b: Math.min(1, p.d / 0.6) * 0.8 }))];
  let best = null;
  for (const { t: S, b: bS } of Ss) {
    for (const { t: E, b: bE } of Es) {
      if (E - S < dur * 0.45) continue;
      const r = (E - S) / total;
      const win = Math.max(3, (E - S) * 0.14);
      // 每個分界（第 i 句開始，i=1..N-1）的候選：附近的停頓，或沒有停頓時用估計值（扣分）
      const cand = [[{ t: S, bonus: 0 }]];
      for (let i = 1; i < N; i++) {
        const T = S + cum[i] * r;
        const c = pauses.filter((p) => p.t > S && p.t < E && Math.abs(p.t - T) < win).map((p) => ({ t: p.e - 0.05, bonus: Math.min(1, p.d / 0.6) }));
        c.push({ t: T, bonus: -0.6 });
        cand.push(c);
      }
      // dp[i][k]：前 i 句、第 i 句從 cand[i][k] 開始的最小花費
      let prev = [{ cost: 0, from: -1 }];
      const back = [prev];
      for (let i = 1; i < N; i++) {
        const cur = cand[i].map((c) => {
          let bc = Infinity;
          let bf = -1;
          cand[i - 1].forEach((p, k) => {
            const seg = c.t - p.t;
            if (seg < 0.25 || prev[k].cost === Infinity) return;
            const x = Math.log(seg / (weights[i - 1] * r));
            const cost = prev[k].cost + x * x - 0.9 * c.bonus;
            if (cost < bc) (bc = cost), (bf = k);
          });
          return { cost: bc, from: bf };
        });
        back.push(cur);
        prev = cur;
      }
      let bk = -1;
      let bc = Infinity;
      prev.forEach((p, k) => {
        const seg = E - cand[N - 1][k].t;
        if (p.cost === Infinity || seg < 0.25) return;
        const x = Math.log(seg / (weights[N - 1] * r));
        if (p.cost + x * x - bS - bE < bc) (bc = p.cost + x * x - bS - bE), (bk = k);
      });
      if (bk < 0) continue;
      if (!best || bc < best.cost) {
        const starts = new Array(N);
        for (let i = N - 1, k = bk; i >= 0; i--) {
          starts[i] = cand[i][k].t;
          k = back[i][k].from;
        }
        best = { cost: bc, starts, end: E };
      }
    }
  }
  if (best) return { starts: best.starts, end: best.end };
  // 找不到合理的對法 → 依長度平均分配
  return { starts: cum.slice(0, N).map((c) => (c / total) * dur), end: dur };
}

// 手動對齊點 {句子: 秒} → 重新換算每一句的開始時間（兩個對齊點之間按比例伸縮）
export function applyAnchors(starts, end, anchors) {
  const keys = Object.keys(anchors || {}).map(Number).filter((i) => i >= 0 && i < starts.length).sort((a, b) => a - b);
  if (!keys.length) return starts.slice();
  const out = starts.slice();
  for (let j = 0; j < starts.length; j++) {
    const lo = [...keys].reverse().find((k) => k <= j);
    const hi = keys.find((k) => k > j);
    if (lo === undefined) out[j] = starts[j] + (anchors[hi] - starts[hi]);
    else if (hi === undefined) out[j] = starts[j] + (anchors[lo] - starts[lo]);
    else {
      const a = starts[hi] - starts[lo];
      out[j] = anchors[lo] + (a > 0 ? ((starts[j] - starts[lo]) * (anchors[hi] - anchors[lo])) / a : 0);
    }
  }
  return out;
}

// 一句裡面每個字的開始時間
export function wordTimes(en, start, end) {
  const ws = wordsOf(en);
  const tot = ws.reduce((a, x) => a + x.w, 0) || 1;
  let acc = 0;
  return ws.map((x) => {
    const t = start + ((end - start) * acc) / tot;
    acc += x.w;
    return t;
  });
}

// ---------- 自動校正：用語音辨識的結果（每個字的時間）對齊逐字稿 ----------
const NUM = { 0: 'zero', 1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten', 12: 'twelve', 15: 'fifteen', 20: 'twenty', 100: 'hundred' };
export function normWord(w) {
  let x = (w || '').toLowerCase().replace(/[’‘]/g, "'").replace(/[^a-z0-9']/g, '').replace(/^'+|'+$/g, '');
  if (NUM[x]) x = NUM[x];
  return x;
}
// lines：逐字稿每一句的英文；rec：[{w, s, e}]。回傳每一句、每個字（和 wordsOf 一樣的順序）的開始時間
export function alignWords(lines, rec) {
  const toks = [];
  lines.forEach((en, li) => wordsOf(en).forEach((x, k) => toks.push({ li, k, n: x.speak ? normWord(x.t) : '', w: x.w, speak: x.speak && !!normWord(x.t) })));
  const A = toks.filter((t) => t.speak);
  const B = rec.map((r) => ({ ...r, n: normWord(r.w) })).filter((r) => r.n);
  const n = A.length;
  const m = B.length;
  const timesOut = lines.map((en) => new Array(wordsOf(en).length).fill(0));
  if (!n || !m) return { lines: timesOut, matched: 0, total: n };
  // 全域序列對齊（Needleman–Wunsch）：相同的字 +2、不同 −1、跳過 −1
  const W = m + 1;
  let prev = new Float32Array(W);
  let cur = new Float32Array(W);
  const back = new Uint8Array((n + 1) * W); // 1=對角 2=上（跳過逐字稿的字）3=左（跳過辨識的字）
  for (let j = 1; j <= m; j++) (prev[j] = -0.5 * j), (back[j] = 3);
  for (let i = 1; i <= n; i++) {
    cur[0] = -0.5 * i;
    back[i * W] = 2;
    const a = A[i - 1].n;
    for (let j = 1; j <= m; j++) {
      const b = B[j - 1].n;
      const sim = a === b ? 2 : a.length > 3 && b.length > 3 && (a.startsWith(b) || b.startsWith(a)) ? 1 : -1;
      const d = prev[j - 1] + sim;
      const u = prev[j] - 0.5;
      const l = cur[j - 1] - 0.5;
      if (d >= u && d >= l) (cur[j] = d), (back[i * W + j] = 1);
      else if (u >= l) (cur[j] = u), (back[i * W + j] = 2);
      else (cur[j] = l), (back[i * W + j] = 3);
    }
    [prev, cur] = [cur, prev];
  }
  const match = new Array(n).fill(-1);
  for (let i = n, j = m; i > 0 || j > 0; ) {
    const b = back[i * W + j];
    if (b === 1) {
      const a = A[i - 1].n;
      const r = B[j - 1].n;
      if (a === r || (a.length > 3 && r.length > 3 && (a.startsWith(r) || r.startsWith(a)))) match[i - 1] = j - 1;
      i--, j--;
    } else if (b === 2 || j === 0) i--;
    else j--;
  }
  // 孤立的配對（前後都沒對到）多半是巧合，丟掉
  const fixed = match.map((x, i) => (x >= 0 && (match[i - 1] >= 0 || match[i + 1] >= 0 || A[i].n.length > 5) ? B[x].s : null));
  // 沒對到的字：在前後對到的字之間依權重內插
  const cumW = [];
  let acc = 0;
  A.forEach((t) => (cumW.push(acc), (acc += t.w)));
  const known = fixed.map((t, i) => (t == null ? -1 : i)).filter((i) => i >= 0);
  const rate = known.length > 1 ? (fixed[known.at(-1)] - fixed[known[0]]) / Math.max(1e-6, cumW[known.at(-1)] - cumW[known[0]]) : 0.2;
  const tA = fixed.map((t, i) => {
    if (t != null) return t;
    const lo = [...known].reverse().find((k) => k < i);
    const hi = known.find((k) => k > i);
    if (lo === undefined && hi === undefined) return 0;
    if (lo === undefined) return Math.max(0, fixed[hi] - (cumW[hi] - cumW[i]) * rate);
    if (hi === undefined) return fixed[lo] + (cumW[i] - cumW[lo]) * rate;
    return fixed[lo] + ((cumW[i] - cumW[lo]) / Math.max(1e-6, cumW[hi] - cumW[lo])) * (fixed[hi] - fixed[lo]);
  });
  // 時間不能倒退
  for (let i = 1; i < tA.length; i++) if (tA[i] < tA[i - 1]) tA[i] = tA[i - 1];
  // 放回每一句：不唸的字（說話者名字、符號）用下一個字的時間
  let ai = 0;
  let last = 0;
  const pending = [];
  toks.forEach((t) => {
    if (t.speak) {
      last = tA[ai++];
      timesOut[t.li][t.k] = last;
      while (pending.length) {
        const p = pending.pop();
        timesOut[p.li][p.k] = last;
      }
    } else pending.push(t);
  });
  pending.forEach((p) => (timesOut[p.li][p.k] = last));
  const mB = match.filter((x, i) => x >= 0 && fixed[i] != null);
  // 節目中間的廣告：前後兩個對到的字之間，聽到一大段逐字稿沒有的話（≥15 個字、≥12 秒），逐字稿本身卻是接著的
  const gaps = [];
  let pi = -1;
  for (let i = 0; i < n; i++) {
    if (match[i] < 0 || fixed[i] == null) continue;
    if (pi >= 0) {
      const j1 = match[pi], j2 = match[i];
      if (j2 - j1 - 1 >= 15 && B[j2].s - B[j1].e >= 12 && i - pi <= 3) {
        // 插在下一句前面；廣告剛好卡在一句話中間就放在那一句後面
        const at = A[i].k === 0 || A[i].li !== A[pi].li ? A[i].li : A[pi].li + 1;
        gaps.push({ at, words: B.slice(j1 + 1, j2) });
      }
    }
    pi = i;
  }
  return { lines: timesOut, matched: known.length, total: n, end: B.at(-1).e, firstB: mB.length ? Math.min(...mB) : -1, lastB: mB.length ? Math.max(...mB) : -1, B, gaps };
}

// 逐字稿沒寫到的開頭、結尾（例如節目片頭的開場白）：用語音辨識聽到的字補成句子，時間也一起帶上
// r：alignWords 的結果。回傳 { pre: [{en, times}], post: [{en, times}] }
// 把聽到的字分成一句一句（停頓 0.7 秒以上或太長就斷），每句帶上每個字的時間
export function groupWords(ws) {
  const res = [];
  let cur = [];
  const flush = () => {
    if (!cur.length) return;
    const en = cur.map((w) => w.w).join(' ');
    const tk = wordsOf(en); // 時間要跟畫面上一個一個字的切法一樣多
    const off = tk.length - cur.length;
    res.push({ en, times: tk.map((_, i) => +cur[Math.max(0, Math.min(cur.length - 1, i - off))].s.toFixed(2)) });
    cur = [];
  };
  ws.forEach((w, i) => {
    const gap = i ? w.s - ws[i - 1].e : 0;
    if (cur.length && (gap > 0.7 || (cur.length >= 22 && gap > 0.25) || cur.length >= 36)) flush();
    cur.push(w);
  });
  flush();
  return res;
}
export function extraLines(r, minWords = 4) {
  const out = { pre: [], post: [] };
  if (!r?.B || r.firstB < 0) return out;
  const group = groupWords;
  // 廣告通常跟節目之間有一段停頓（或音樂）：片頭只取緊接著第一句、中間沒有超過 2 秒空檔的那一段；片尾同理
  let a = r.firstB;
  while (a > 0 && r.B[a].s - r.B[a - 1].e <= 2) a--;
  let b = r.lastB;
  while (b + 1 < r.B.length && r.B[b + 1].s - r.B[b].e <= 2) b++;
  const ad = /\b(sponsored|sponsor|promo code|visit [a-z]+\.com|\.com\b|terms apply|learn more at|download the app|subscribe now|whole foods|offer ends)/i;
  const pre = r.B.slice(a, r.firstB);
  const post = r.B.slice(r.lastB + 1, b + 1);
  if (ad.test(pre.map((w) => w.w).join(' '))) pre.length = 0;
  if (ad.test(post.map((w) => w.w).join(' '))) post.length = 0;
  // 片頭：至少幾個字、而且在第一句之前至少 1.5 秒（避免把逐字稿第一句沒對到的一兩個字誤當片頭）
  if (pre.length >= minWords && r.B[r.firstB].s - pre[0].s > 1.5) out.pre = group(pre);
  if (post.length >= minWords && post.at(-1).e - post[0].s > 1.5) out.post = group(post);
  return out;
}

// 節目中間的廣告 → [{ at: 插在第幾句前面, lines: [{ en, times }] }]
export function midAds(r) {
  return (r?.gaps || []).map((g) => ({ at: g.at, lines: groupWords(g.words) }));
}
