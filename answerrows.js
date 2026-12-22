// 卷子上的作答列：選項不是印在題目旁邊的題目（文意選填、篇章結構、混合題、填充、翻譯、作文），
// 在題目下面放一排跟考卷同字體、同大小的「21. (A) (B) (C)…」或作答線，文章裡不蓋任何東西
import { buildLines, optionMarks } from './parser.js';

const LETTERS = 'ABCDEFGHIJKLMNO';
const FOOT = /^[-－—\s]*\d{1,2}[-－—\s]*$|^第\s*\d+\s*頁|共\s*\d+\s*頁|翻\s*頁|背\s*面|[尚還]\s*有\s*試\s*題|公告試題|僅供參考|^ˉ$/;
const STOP = /^\(?\d{1,2}\s*[.．、](?!\d)|^\d{1,2}\s*[-－]\s*\d{1,2}|^第\s*\d+\s*[題至到-]|^第\s*[壹貳參叁一二三]\s*部|^[一二三四五六]\s*[、.．]|^[IVXⅠ-Ⅹ]+\s*[.．]|^說\s*明|^[_＿\s]+$|以下空白|^非\s*選/;
const mid = (a, q = 0.5) => [...a].sort((x, y) => x - y)[Math.floor((a.length - 1) * q)] ?? 0;

export function planAnswerRows(pages, exam, optionPos, blankPos, freeSections = []) {
  const flat = [];
  const info = pages.map((page, pi) => {
    const lines = buildLines(page.items).filter((l) => l.text);
    const body = [];
    for (const l of lines) {
      const o = { pi, y: l.y, h: mid(l.items.map((i) => i.h)) || 10, text: l.text, l, foot: FOOT.test(l.text) };
      flat.push(o);
      if (!o.foot && l.text.length > 25) body.push(o);
    }
    const x0 = body.length ? mid(body.map((o) => o.l.items[0].x), 0.1) : page.width * 0.1;
    const x1 = body.length ? mid(body.map((o) => Math.max(...o.l.items.map((i) => i.x + i.w))), 0.9) : page.width * 0.9;
    return { x: x0, w: Math.max(x1 - x0, page.width * 0.6) };
  });
  const fs = Math.min(14, Math.max(9, mid(flat.filter((o) => o.text.length > 25).map((o) => o.h)) || 11));
  // 這一題（這一段）的最後一行
  const blockEnd = (i) => {
    while (flat[i + 1] && flat[i + 1].pi === flat[i].pi && !flat[i + 1].foot && !STOP.test(flat[i + 1].text) && flat[i].y - flat[i + 1].y < Math.max(flat[i].h, fs) * 2.1) i++;
    return i;
  };
  const lineAt = (p) => flat.findIndex((o) => o.pi === p.page && Math.abs(o.y - p.y) < 3);
  const at = new Map();
  const add = (i, row, bottom) => {
    const k = bottom ? `b${flat[i].pi}` : i;
    if (!at.has(k)) at.set(k, { i, bottom, rows: [] });
    at.get(k).rows.push(row);
  };

  // ---------- 選擇題 ----------
  const rest = exam.questions.filter((q) => !optionPos[q.q]);
  const groups = [];
  for (const q of rest) {
    const g = groups.at(-1);
    if (g && g.at(-1).q === q.q - 1 && g[0].section === q.section && !q.multi && !g[0].multi) g.push(q);
    else groups.push([q]);
  }
  for (const g of groups) {
    const nums = g.map((q) => q.q);
    const where = nums.map((n) => (blankPos[n] ? lineAt(blankPos[n]) : -1)).filter((i) => i >= 0);
    const head = flat.findIndex((o) => new RegExp(`第\\s*${nums[0]}\\s*題?\\s*[至㉃到-]`).test(o.text) && !/說\s*明/.test(o.text));
    const own = flat.findIndex((o) => new RegExp(`^\\(?${nums[0]}\\s*[.．、](?!\\d)`).test(o.text));
    const pic = flat.findIndex((o) => new RegExp(`(?:^|\\s)第\\s*${nums[0]}\\s*題`).test(o.text) && !/說\s*明|[至到]/.test(o.text));
    const part2 = flat.findIndex((o) => /第\s*二\s*部\s*分.*題/.test(o.text) && o.pi > 0); // 83 學測：第二部分的題號又從 1 開始
    const first = where.length ? Math.min(...where) : own >= 0 ? own : head >= 0 ? head : pic >= 0 ? pic : g.length > 5 ? part2 : -1;
    if (first < 0) continue;
    // 字庫：(A)…(J)，或配合題右欄的「A.…」
    let seen = 0;
    let last = -1;
    if (nums.length > 1) {
      const until = where.length ? Math.max(...where) : first;
      for (let i = first; i < flat.length && i < first + 90 && seen < LETTERS.length; i++) {
        const t = flat[i].text;
        const n = +(t.match(/^\(?(\d{1,2})\s*[.．、](?!\d)/)?.[1] || 0);
        if (i > until && (n > nums.at(-1) || (seen > 3 && STOP.test(t) && !(n >= nums[0] && n <= nums.at(-1))))) break;
        const ms = optionMarks(flat[i].l).map((m) => m.L);
        const alt = ms.length ? ms : [...t.matchAll(/(?:^|\s)([A-O])\s*[.…]/g)].map((m) => m[1]);
        for (const L of alt) if (L === LETTERS[seen]) seen++, (last = i);
      }
    }
    if (seen >= 4 && g.every((q) => q.answer === '*' || [...q.answer].every((c) => c === '|' || LETTERS.indexOf(c) < seen))) {
      for (const q of g) q.options = LETTERS.slice(0, seen).split('');
      last = blockEnd(last);
      for (const q of g) add(last, { type: 'opt', q: q.q, label: q.label || q.q, options: q.options });
      continue;
    }
    // 自己一題：「From (A) to (H)…」、「請從下列 (A) 到 (F)」，或選項是文章裡的 A. B. C. 小標
    for (const q of g) {
      const i = own >= 0 && q === g[0] ? own : first;
      if (q.multi && own >= 0) {
        const t = flat.slice(i, blockEnd(i) + 1).map((o) => o.text).join(' ');
        const m = t.match(/\(A\)\s*(?:to|到|至)\s*\(([B-O])\)/);
        let n = m ? LETTERS.indexOf(m[1]) + 1 : 0;
        if (!n) for (const o of flat) if (o.pi >= flat[i].pi - 3 && o.pi <= flat[i].pi && new RegExp(`^\\(?${LETTERS[n]}\\)?[.．]\\s+[A-Z]`).test(o.text)) n++;
        if (n >= 4 && [...q.answer].every((c) => LETTERS.indexOf(c) < n)) q.options = LETTERS.slice(0, n).split('');
        add(blockEnd(i), { type: 'opt', q: q.q, label: q.q, options: q.options });
      } else {
        // 看圖選答案（圖片裡沒有文字）→ 放在那一頁最下面
        const pg = flat[pic >= 0 ? pic : first].pi;
        add(flat.findLastIndex((o) => o.pi === pg && !o.foot), { type: 'opt', q: q.q, label: q.q, options: q.options }, true);
      }
    }
  }

  // ---------- 填充、簡答、句子重組、翻譯、作文 ----------
  for (const [id, p] of Object.entries(blankPos)) {
    if (!p.text) continue;
    const i = lineAt(p.src || p);
    if (i < 0) continue;
    add(blockEnd(i), { type: 'line', key: `t${id}`, label: p.circle ? p.label : `${p.label}.`, lines: p.free ? 2 : 1 });
  }
  const essay = freeSections.find((x) => /作文/.test(x));
  if (essay) {
    const k = flat.findLastIndex((o) => !o.foot && o.text.length > 6 && !/以下空白/.test(o.text));
    if (k >= 0) add(k, { type: 'line', key: `n:${essay}`, label: '作文', lines: 14, essay: true }, true);
  }

  // ---------- 位置：考卷有空白就放在空白處，不夠就把下面的內容往下推 ----------
  const gaps = [];
  for (const g of at.values()) {
    const a = flat[g.i];
    const rows = g.rows.sort((x, y) => (x.q || 0) - (y.q || 0));
    const need = rows.reduce((s, r) => s + (r.type === 'opt' ? 1.95 : 0.45 + 1.75 * r.lines), 0) * fs + fs * 1.1;
    const next = flat.slice(g.i + 1).find((o) => o.pi === a.pi && a.y - o.y > 2);
    if (g.bottom && !rows.some((r) => r.essay)) {
      // 圖片下面：緊貼在頁碼上方
      const y = Math.min(a.y - a.h * 0.45, next ? next.y + next.h * 1.6 : pages[a.pi].height * 0.06);
      gaps.push({ page: a.pi, y, h: need, need, rows, fs, ...info[a.pi] });
      continue;
    }
    // 作文放在提示圖片的下面
    const pics = rows.some((r) => r.essay) ? (pages[a.pi].pics || []).filter((p) => p < a.y) : [];
    const y = Math.min(a.y - a.h * 0.45, ...pics.map((p) => p - fs * 0.6));
    const room = y - (next ? next.y + next.h * 1.2 : pages[a.pi].height * 0.05);
    const blank = rows.every((r) => r.type === 'opt') && room > need + fs;
    gaps.push({ page: a.pi, y, h: blank ? 0 : Math.max(need, 0), need, rows, fs, ...info[a.pi] });
  }
  gaps.sort((x, y) => x.page - y.page || y.y - x.y);
  return gaps;
}
// 卷面上高度 y（從下面算）的東西，要往下移多少
export const shiftOf = (gaps, page, y) => gaps.reduce((s, g) => (g.page === page && g.y >= y ? s + g.h : s), 0);
