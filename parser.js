// 試題與答案 PDF 解析（介面與測試共用；pdfjsLib 由呼叫端傳入）

const FW = { 'Ａ': 'A', 'Ｂ': 'B', 'Ｃ': 'C', 'Ｄ': 'D', 'Ｅ': 'E', 'Ｆ': 'F', 'Ｇ': 'G', 'Ｈ': 'H', 'Ｉ': 'I', 'Ｊ': 'J', 'Ｋ': 'K', 'Ｌ': 'L' };
export function normalize(s) {
  return s
    .replace(/[０-９]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xfee0))
    .replace(/[Ａ-Ｌ]/g, (c) => FW[c])
    .replace(/　/g, ' ');
}
const LETTERS = 'ABCDEFGHIJKLMNO';

// 學力檢測的選項是「○」疊一個字母：合成「(A)」，後面就跟別的考卷一樣讀
function circled(items) {
  const gone = new Set();
  for (const c of items) {
    if (c.str.trim() !== '○') continue;
    const l = items.find((it) => /^[A-O]$/.test(it.str.trim()) && !gone.has(it) && it.x >= c.x && it.x + it.w <= c.x + c.w + 1 && Math.abs(it.y - c.y) < c.h * 0.4);
    if (l) gone.add(l), Object.assign(c, { str: `(${l.str.trim()})`, raw: `(${l.str.trim()})`, y: l.y, h: l.h });
  }
  if (gone.size) return items.filter((it) => !gone.has(it));
  // 109～111 年是①②③④：整頁四個都有、又沒有「(A)」時，才當成 (A)(B)(C)(D)（別的考卷的①是註解）
  const at = (n) => items.some((it) => it.raw.trim() === n);
  if ([...'①②③④'].every(at) && !items.some((it) => /\(A\)/.test(it.str)))
    for (const it of items) if (/^[①②③④]$/.test(it.raw.trim())) it.str = it.raw = `(${LETTERS['①②③④'.indexOf(it.raw.trim())]})`;
  return items;
}

export async function extractPages(pdfDoc) {
  const pages = [];
  for (let i = 1; i <= pdfDoc.numPages; i++) {
    const page = await pdfDoc.getPage(i);
    const vp = page.getViewport({ scale: 1 });
    const tc = await page.getTextContent();
    const items = tc.items
      .filter((it) => it.str && it.str.trim())
      .map((it) => ({
        str: normalize(it.str),
        raw: it.str,
        x: it.transform[4],
        y: it.transform[5],
        w: it.width || 0,
        h: Math.abs(it.transform[3]) || it.height || 10,
      }));
    pages.push({ index: i - 1, width: vp.width, height: vp.height, items: circled(items) });
  }
  return pages;
}

// 把多個字的文字塊切成單一詞，並估計各詞的 x 中心位置
function tokensOf(item) {
  const out = [];
  const s = item.str;
  const cw = s.length ? item.w / s.length : 0;
  const re = /\S+/g;
  let m;
  while ((m = re.exec(s))) {
    out.push({ t: m[0], cx: item.x + (m.index + m[0].length / 2) * cw, y: item.y, x0: item.x + m.index * cw, whole: s.trim() === m[0], h: item.h });
  }
  return out;
}

// 一行裡印出來的選項「(A)」：整行接起來看，「(」「B」「)」被拆成三段文字、或「16.(A)」黏在題號後面也認得
export function optionMarks(l) {
  const text = [];
  const at = [];
  let end = null;
  for (const it of l.items) {
    if (end !== null && it.x - end > it.h * 0.25) text.push(' '), at.push([end, it]);
    const s = [...it.str];
    s.forEach((ch, i) => (text.push(ch), at.push([it.x + (it.w * i) / s.length, it])));
    end = it.x + it.w;
  }
  const out = [];
  const str = text.map((c) => (c.length === 1 ? c : ' ')).join('').replace(/[Ａ-Ｏ]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xfee0));
  for (const m of str.matchAll(/[(（]\s*([A-O])\s*[)）]/g)) {
    const before = str.slice(0, m.index);
    if (before && !/(?:\s|\d\s*[.．、]|[\u4e00-\u9fff])$/.test(before)) continue;
    if (!before.trim() && /^\s*\d{1,2}\s*[.．、]\s*[^\d\s]/.test(str.slice(m.index + m[0].length))) continue; // 「（Ｂ）1.」是印好的答案，不是選項
    const [x, it] = at[m.index];
    const last = at[m.index + m[0].length - 1];
    const h = it.h || 10;
    out.push({ L: m[1], x, y: it.y, h, w: Math.max(h * 1.2, Math.min(last[0] - x + h * 0.33, h * 2.2)), i: m.index });
  }
  return out;
}

export function buildLines(items) {
  const sorted = [...items].sort((a, b) => b.y - a.y || a.x - b.x);
  const lines = [];
  for (const it of sorted) {
    const tol = Math.max(2, it.h * 0.45);
    let line = lines.find((l) => Math.abs(l.y - it.y) <= tol);
    if (!line) {
      line = { y: it.y, items: [] };
      lines.push(line);
    }
    line.items.push(it);
  }
  for (const l of lines) {
    l.items.sort((a, b) => a.x - b.x);
    l.tokens = l.items.flatMap(tokensOf).sort((a, b) => a.cx - b.cx);
    let text = '';
    let lastEnd = null;
    for (const it of l.items) {
      if (lastEnd !== null && it.x - lastEnd > it.h * 0.25) text += ' ';
      text += it.str;
      lastEnd = it.x + it.w;
    }
    l.text = text.replace(/\s+/g, ' ').trim();
  }
  lines.sort((a, b) => b.y - a.y);
  return lines;
}

// ---------- 會考答案表：依欄位位置取出「英語閱讀」欄 ----------
export function parseCapAnswerKey(pages, col = '閱') {
  const key = {};
  const headerChars = ['國', '閱', '聽', '數', '社', '自'];
  for (const page of pages) {
    const lines = buildLines(page.items);
    const allTokens = lines.flatMap((l) => l.tokens);
    const cols = {};
    for (const ch of headerChars) {
      const tok = allTokens.find((t) => t.t.includes(ch) && t.t.length <= 4);
      if (tok) {
        // 若是「閱讀」這種多字詞，取整個詞的中心
        cols[ch] = tok.cx;
      }
    }
    if (cols[col] == null) continue;
    const xs = Object.values(cols).sort((a, b) => a - b);
    let minGap = Infinity;
    for (let i = 1; i < xs.length; i++) minGap = Math.min(minGap, xs[i] - xs[i - 1]);
    const tol = isFinite(minGap) ? minGap * 0.5 : 30;
    for (const l of lines) {
      const toks = l.tokens;
      if (!toks.length || !/^\d{1,2}$/.test(toks[0].t)) continue;
      const n = parseInt(toks[0].t, 10);
      for (const tk of toks.slice(1)) {
        if (!/^[A-D]$/.test(tk.t)) continue;
        let best = null;
        let bestD = Infinity;
        for (const [ch, x] of Object.entries(cols)) {
          const d = Math.abs(tk.cx - x);
          if (d < bestD) {
            bestD = d;
            best = ch;
          }
        }
        if (best === col && bestD <= tol && !key[n]) key[n] = tk.t;
      }
    }
  }
  return key;
}

// ---------- 一般答案表（學測等）：「題號 答案」配對或橫式表格 ----------
export function parseGenericAnswerKey(pages) {
  // 好幾科的答案放在同一個檔案時，只看英文科那幾頁（不然會抓到國文科的答案）
  const text = pages.map((p) => buildLines(p.items).map((l) => l.text).join('').replace(/\s/g, ''));
  if (text.some((t) => /英文/.test(t)) && text.some((t) => /國文|數學|社會|自然/.test(t) && !/英文/.test(t))) pages = pages.filter((_, i) => /英文/.test(text[i]));
  const lines = pages.flatMap((p) => buildLines(p.items));
  const key = {};
  // 方法一：直式 "1 B 21 A 41 C"
  for (const l of lines) {
    const toks = l.tokens.map((t) => t.t);
    for (let i = 0; i < toks.length - 1; i++) {
      if (/^\d{1,3}$/.test(toks[i]) && /^[A-L]{1,5}$/.test(toks[i + 1])) {
        const n = parseInt(toks[i], 10);
        if (n >= 1 && n <= 200 && !key[n]) key[n] = toks[i + 1];
        i++;
      }
    }
  }
  // 方法二：橫式 "題號 1 2 3 …" / "答案 B C D …"
  const horiz = {};
  for (let i = 0; i < lines.length; i++) {
    const t = lines[i].tokens.map((x) => x.t);
    if (!/題\s*號|^題$/.test(t[0] || '')) continue;
    const nums = lines[i].tokens.filter((x) => /^\d{1,3}$/.test(x.t));
    const ansLine = lines.slice(i + 1, i + 3).find((l) => /答/.test(l.tokens[0]?.t || ''));
    if (!ansLine || nums.length < 3) continue;
    const lets = ansLine.tokens.filter((x) => /^[A-L]{1,5}$/.test(x.t));
    for (const nTok of nums) {
      let best = null;
      let bd = Infinity;
      for (const lt of lets) {
        const d = Math.abs(lt.cx - nTok.cx);
        if (d < bd) {
          bd = d;
          best = lt;
        }
      }
      if (best && bd < 20) horiz[parseInt(nTok.t, 10)] = best.t;
    }
  }
  return Object.keys(horiz).length > Object.keys(key).length ? horiz : key;
}

// 手動輸入答案：「1 A 2 B」、「1.A,2.B」或連續字母「ABCDA…」
export function parseManualKey(input) {
  if (!input) return {};
  if (typeof input === 'object') return input;
  const s = normalize(String(input)).toUpperCase();
  const key = {};
  const re = /(\d{1,2})\s*[.:：、)）-]?\s*([A-L])/g;
  let m;
  while ((m = re.exec(s))) key[parseInt(m[1], 10)] = m[2];
  if (Object.keys(key).length === 0) {
    const letters = s.replace(/[^A-L]/g, '');
    [...letters].forEach((c, i) => (key[i + 1] = c));
  }
  return key;
}

// ---------- 試題卷：題數、大題配分、選項範圍、各題所在頁 ----------
const CN = '一二三四五六七八九十';
export function parsePaper(pages) {
  const lines = pages.map((p) => buildLines(p.items));
  const fullText = lines.map((ls) => ls.map((l) => l.text).join('\n')).join('\n');
  const compact = fullText.replace(/\s+/g, '');

  const info = { expectedCount: null, sections: [], questionPos: {} };
  const ec = compact.match(/有(\d+)題選擇題/) || compact.match(/選擇題共(\d+)題/) || compact.match(/單選題共(\d+)題/);
  if (ec) info.expectedCount = parseInt(ec[1], 10);

  // 大題標題：例如「一、詞彙題（占10分）」
  const heads = [];
  const hre = new RegExp(`([${CN}])、([^（(、。，\\n]{2,12}?)[（(][占佔]?(\\d+)[分%][）)]`, 'g');
  let m;
  while ((m = hre.exec(compact))) heads.push({ pos: m.index, title: m[2], points: parseInt(m[3], 10) });

  const mix = compact.match(/第[壹貳參叁][部][分份][、：:]混合題[（(][占佔](\d+)分[）)]/);
  if (mix) heads.push({ pos: mix.index, title: '混合題', points: +mix[1] });
  info.mixed = !!mix;

  // 說明：例如「第1題至第10題」「第21至30題」
  const ranges = [];
  const rre = /第?(\d+)(?:題)?[至㉃到](?:第)?(\d+)題|題目?[（(](\d+)[-至](\d+)[)）]/g;
  while ((m = rre.exec(compact))) {
    const from = parseInt(m[1] || m[3], 10);
    const to = parseInt(m[2] || m[4], 10);
    if (to < from || to - from > 30) continue;
    const win = compact.slice(m.index, m.index + 220);
    let maxLetter = null;
    const lm = win.match(/[（(]A[）)]到[（(]([A-L])[）)]/) || win.match(/[（(]A[）)]至[（(]([A-L])[）)]/);
    if (lm) maxLetter = lm[1];
    const om = win.match(/有(\d+)個選項/);
    if (!maxLetter && om) maxLetter = LETTERS[parseInt(om[1], 10) - 1] || null;
    // 「每題答對得2分」「各題答對者，得1分」「每題1分」
    const pt = win.match(/[每各]題(?:答案)?(?:答對者?|答對可)?，?得?(\d)分/);
    ranges.push({ pos: m.index, from, to, maxLetter, pt: pt && !/第\d+題?至第?\d+題/.test(win.slice(8, pt.index)) ? +pt[1] : 0 });
  }

  // 警專：「壹、單選題：（一）30 題，題號自第 1 題至第 30 題，每題 2 分」「貳、多重選擇題：…每題 4 分」
  const NUMW = { 一: 1, 二: 2, 三: 3, 四: 4, 五: 5, 六: 6 };
  const pre = /[壹貳參肆伍]、(單選題|多重選擇題|多選題|選擇題)[：:]?.{0,30}?第(\d+)題至第(\d+)題.{0,6}?每題(\d+|[一二三四五六])分/g;
  while ((m = pre.exec(compact))) {
    const from = +m[2];
    const to = +m[3];
    if (to < from || to - from > 60) continue;
    const per = NUMW[m[4]] || +m[4];
    const nums = [];
    for (let n = from; n <= to; n++) nums.push(n);
    const multi = /多/.test(m[1]);
    info.sections.push({ title: multi ? '多重選擇題' : '單選題', points: per * nums.length, questions: nums, maxLetter: multi ? 'E' : null, perQuestion: per, multi });
  }

  for (let i = 0; i < heads.length; i++) {
    const h = heads[i];
    const end = i + 1 < heads.length ? heads[i + 1].pos : Infinity;
    const rs = ranges.filter((r) => r.pos > h.pos && r.pos < end);
    const nums = new Set();
    let maxLetter = null;
    for (const r of rs) {
      for (let n = r.from; n <= r.to; n++) nums.add(n);
      if (r.maxLetter && (!maxLetter || r.maxLetter > maxLetter)) maxLetter = r.maxLetter;
    }
    if (!nums.size) continue;
    info.sections.push({
      title: h.title,
      points: h.points,
      questions: [...nums].sort((a, b) => a - b),
      maxLetter,
      perQuestion: h.points / nums.size,
      multi: /多選|多重/.test(h.title),
    });
  }
  // 「第壹部分：單選題」這類大部分標題可能被誤判，若區段題號重疊則移除較大的
  info.sections = info.sections.filter(
    (s, i, arr) => !arr.some((o, j) => j !== i && o.questions.length < s.questions.length && o.questions.every((q) => s.questions.includes(q)))
  );

  // 舊考卷的大題標題沒寫「占幾分」（或粗體字重疊讀不出來）：改用說明裡的「第 1 至 15 題…每題答對得 1 分」
  const KIND = /配合題|詞彙與慣用語|詞彙|句子配合|對話|綜合測驗|文意選填|文意閱讀選填|篇章結構|閱讀測驗|克漏字/g;
  for (const r of ranges) {
    if (!r.pt) continue;
    const qs = [];
    for (let n = r.from; n <= r.to; n++) if (!info.sections.some((s) => s.questions.includes(n))) qs.push(n);
    if (!qs.length) continue;
    const kind = compact.slice(Math.max(0, r.pos - 120), r.pos + 60).match(KIND);
    info.sections.push({ title: kind ? kind.at(-1) : `第 ${r.from}～${r.to} 題`, points: r.pt * qs.length, questions: qs, maxLetter: r.maxLetter, perQuestion: r.pt });
  }
  // 混合題的配分標在每一題後面：「（多選題，4 分）」
  if (mix) {
    const part = compact.slice(mix.index);
    info.pointOf = {};
    for (const x of part.matchAll(/(?<!\d)(4\d|5\d)[.．]((?:(?!(?<!\d)[45]\d[.．]).){0,400}?)[（(](單選|多選|簡答|填充|填空)題?[，,、](\d+)分[)）]/g)) info.pointOf[x[1]] = { pt: +x[4], multi: x[3] === '多選' };
  }
  info.perAll = +(compact.match(/題，每題(\d)分，共(?:80|82|84|100)分/)?.[1] || 0);

  // 各題所在頁面與位置（點題號可跳到該題）
  lines.forEach((ls, pi) => {
    const page = pages[pi];
    for (const l of ls) {
      const mm = l.text.match(/^(?:[（(]\s*[A-D]\s*[）)]\s*)?\(?(\d{1,3})\s*[.．、](?!\d)\s*/);
      if (!mm) continue;
      const n = parseInt(mm[1], 10);
      if (n < 1 || n > 200 || info.questionPos[n]) continue;
      info.questionPos[n] = { page: pi, top: Math.max(0, (page.height - l.y) / page.height - 0.06), line: (page.height - l.y - (l.items[0]?.h || 10) * 0.9) / page.height, x: l.items[0]?.x / page.width };
    }
  });
  info.text = fullText;
  return info;
}

// ---------- 組合成可作答的試卷模型 ----------
export function buildExam({ meta, paperInfo, key }) {
  const warnings = [];
  let nums = Object.keys(key)
    .map(Number)
    .filter((n) => /^(?:[A-O]+(?:\|[A-O]+)*|\*)$/.test(key[n]))
    .sort((a, b) => a - b);
  if (paperInfo.expectedCount && meta.exam === 'cap') {
    const over = nums.filter((n) => n > paperInfo.expectedCount);
    if (over.length) nums = nums.filter((n) => n <= paperInfo.expectedCount);
    if (nums.length !== paperInfo.expectedCount) {
      warnings.push(`試題本寫有 ${paperInfo.expectedCount} 題，但只讀到 ${nums.length} 題的答案。`);
    }
  }
  const sectionOf = (n) => paperInfo.sections.find((s) => s.questions.includes(n));
  const questions = nums.map((n) => {
    const sec = sectionOf(n);
    let maxLetter = sec?.maxLetter || 'D';
    const ans = key[n];
    const own = paperInfo.pointOf?.[n];
    const multi = own ? own.multi : sec?.multi || /^[A-O]{2,}$/.test(ans);
    // 單獨一題的多選（混合題）不要把整個大題的選項都撐大
    if (!multi || sec?.multi) for (const c of ans) if (/[A-O]/.test(c) && c > maxLetter) maxLetter = c;
    if (meta.exam === 'cap' || meta.exam === 'bctest') maxLetter = 'D';
    const options = LETTERS.slice(0, LETTERS.indexOf(maxLetter) + 1).split('');
    return {
      q: n,
      answer: ans,
      options,
      points: own?.pt || sec?.perQuestion || paperInfo.perAll || 1,
      multi,
      section: sec?.title || (own ? '混合題' : '') || (meta.exam === 'cap' ? (n <= 20 ? '單題' : '題組') : meta.exam === 'bctest' ? '選擇題' : paperInfo.sections.length ? '其他選擇題' : '選擇題'),
      pos: paperInfo.questionPos[n] || null,
    };
  });
  // 同一大題中，選項範圍取最大者（避免從答案洩漏提示）
  const bySec = {};
  for (const q of questions) (bySec[q.section] ||= []).push(q);
  for (const qs of Object.values(bySec)) {
    const longest = qs.reduce((a, b) => (b.options.length > a.length ? b.options : a), qs[0].options);
    for (const q of qs) {
      q.options = longest;
      if (q.multi) q.scoring = meta.exam === 'police' ? 'police' : 'ceec';
    }
  }
  const totalPoints = questions.reduce((s, q) => s + q.points, 0);
  return { meta, questions, totalPoints, warnings, sections: paperInfo.sections };
}

// ---------- 基測解答卷：答案標在題號前「（Ｂ）1.」，讀出答案並記下要遮住的位置 ----------
export function parseInlineKey(pages) {
  const key = {};
  const masks = {};
  pages.forEach((page, pi) => {
    for (const l of buildLines(page.items)) {
      const m = l.text.match(/^[（(]\s*([A-D])\s*[）)]\s*(\d{1,2})\s*[.．、]?/);
      if (!m) continue;
      const n = parseInt(m[2], 10);
      if (n < 1 || n > 80) continue;
      if (!key[n]) key[n] = m[1];
      // 找出右括號的位置，遮住「（Ｂ）」
      // 依全形／半形字寬估算右括號的位置（全形字約 1 個字寬，半形約 0.55）
      const wgt = (ch) => (/[\u2E80-\uFFEF]/.test(ch) ? 1 : 0.55);
      let xEnd = null;
      let h = 10;
      for (let k = 0; k < l.items.length; k++) {
        const it = l.items[k];
        const raw = it.raw || it.str;
        const idx = raw.search(/[）)]/);
        if (idx < 0) continue;
        const chars = [...raw];
        const total = chars.reduce((a, ch) => a + wgt(ch), 0) || 1;
        const upto = chars.slice(0, idx + 1).reduce((a, ch) => a + wgt(ch), 0);
        xEnd = it.x + (it.w * upto) / total;
        const next = l.items[k + 1];
        if (idx === chars.length - 1 && next) xEnd = Math.min(next.x - 0.5, it.x + it.w + 1);
        h = it.h;
        break;
      }
      if (xEnd == null) continue;
      (masks[pi] ||= []).push([l.items[0].x - 1.5, l.y - h * 0.35, xEnd + 1.5, l.y + h * 1.05]);
    }
  });
  return { key, masks };
}

// ---------- 學校網站的文字詳解：依題號切成每題一段 ----------
export function parseExplanationBlocks(pages) {
  const lines = pages.flatMap((p) => buildLines(p.items).map((l) => l.text));
  const blocks = {};
  let cur = 0;
  let buf = [];
  let group = null; // { from, to, text: [] }
  const flush = () => {
    if (cur > 0 && buf.length) blocks[cur] = buf.join('\n').trim();
    buf = [];
  };
  for (const raw of lines) {
    const text = raw.replace(/^[（(]\s*[A-D]\s*[）)]\s*/, '');
    const g = text.match(/^[（(]?\s*(\d{1,2})\s*[-–~～至]\s*(\d{1,2})\s*[）)]?\s*(題組|題)?\s*$/) ||
      text.match(/^第?\s*(\d{1,2})\s*[-–~～至]\s*(\d{1,2})\s*題/);
    if (g && +g[1] === cur + 1 && +g[2] > +g[1]) {
      flush();
      group = { from: +g[1], to: +g[2], text: [raw] };
      continue;
    }
    const q = text.match(/^(\d{1,2})\s*[.．、]\s*\S/);
    if (q && (+q[1] === cur + 1 || +q[1] === cur + 2)) {
      flush();
      cur = +q[1];
      if (group && cur >= group.from && cur <= group.to && group.text.length) {
        buf.push(group.text.join('\n'), '────────');
        if (cur === group.to) group = null;
      }
      buf.push(raw);
      continue;
    }
    if (group && cur < group.from) group.text.push(raw);
    else if (cur > 0) buf.push(raw);
  }
  flush();
  for (const k of Object.keys(blocks)) if (blocks[k].length > 2500) blocks[k] = blocks[k].slice(0, 2500) + '…';
  return blocks;
}

// ---------- 卷面作答：找出每一題 (A)(B)(C)(D) 印在卷子上的位置 ----------
// 回傳 { 題號: { A: {page, x, y, w, h}, B: … } }，座標為 PDF 座標（左下為原點）
const BLANK_HEAD = /^\d{1,2}\s+\.\s+[A-Z][a-z]/; // 文章空格剛好落在行首、又在句尾：「… added to the 24 . Then they soak…」
export function parseOptionPositions(pages, questionNumbers) {
  const want = new Set(questionNumbers);
  const out = {};
  let cur = 0;
  let lastGood = 0;
  let closed = false;
  pages.forEach((page, pi) => {
    const lines = buildLines(page.items);
    if (!pi && lines.some((l) => /請不要翻到次頁/.test(l.text))) return; // 會考封面：畫卡範例的 (A)(B)(C) 不是題目
    for (const l of lines) {
      if (/[四五]\s*個\s*選\s*項/.test(l.text)) continue; // 注意事項：「每題都有 (A)、(B)、(C)、(D) 四個選項」
      // 題號：「12.」「(12)」，或聽力測驗看圖題的「第 1 題」
      const text = l.text.replace(/[０-９Ａ-Ｌ]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xfee0));
      const head = text.match(/^第\s*(\d{1,3})\s*題(?!\s*[-－~～至到])/);
      const start = !BLANK_HEAD.test(text) && text.match(/^(?:[（(]\s*[A-L]\s*[）)]\s*)?\(?(\d{1,3})(?:\s*[.．、](?!\d)|\s+(?=[(（]\s*A\s*[)）]))/) || head; // 111 統測第 25 題漏印了點：「25 (A) are」
      if (start) {
        const n = parseInt(start[1], 10);
        // 「第 N 題」是明確的題號標題，「1.」是第一題：就算前面的注意事項編號（1. 2. 3.…）已經數到比較大，也要採用
        // 題號可以跳很多（文意選填、篇章結構沒有獨立題號），只要是要找的題目；被文章裡的數字帶歪時，下一題（lastGood+1）也可以接回來
        const fresh = want.has(n) && !out[n];
        if ((n > cur && (n <= cur + 15 || (cur === 0 && n % 50 === 1) || (fresh && n <= cur + 45))) || ((head || n === 1 || n === lastGood + 1) && fresh)) {
          cur = n;
        }
      }
      // 大題標題（「三、文意選填」「說明：」「第 21 至 30 題為題組」）之後的選項不屬於上一題（例如文意選填的字庫）
      if (!start && /^\s*(?:[一二三四五六七八九十]+\s*[、．.]|[IVX]+\s*[.．]\s*[\u4e00-\u9fff]|說明|第\s*\d+\s*[至到-]\s*\d+\s*題)/.test(l.text)) {
        cur = Math.max(cur, 0);
        closed = true;
        continue;
      }
      if (start) closed = false;
      if (closed || !cur || !want.has(cur)) continue;
      for (const o of optionMarks(l)) {
        const slot = (out[cur] ||= {});
        if (slot[o.L]) continue;
        if (o.L === 'A') lastGood = Math.max(lastGood, cur);
        slot[o.L] = { page: pi, x: o.x, y: o.y, w: o.w, h: o.h };
      }
    }
  });
  // 左右兩欄排版，題號印在一行中間（108 會考第 17 題）：從題號往下、往右找
  for (const n of want) {
    if (out[n] && Object.keys(out[n]).length >= 3) continue;
    pages.forEach((page, pi) => {
      const lines = buildLines(page.items);
      const li = lines.findIndex((l) => l.items.slice(1).some((it) => new RegExp(`^\\s*${n}\\s*[.．]`).test(it.str)));
      if (li < 0) return;
      const x0 = lines[li].items.slice(1).find((it) => new RegExp(`^\\s*${n}\\s*[.．]`).test(it.str)).x;
      const slot = {};
      for (const l of lines.slice(li + 1, li + 10)) for (const o of optionMarks({ items: l.items.filter((it) => it.x >= x0 - 5) })) if (!slot[o.L]) slot[o.L] = { page: pi, x: o.x, y: o.y, w: o.w, h: o.h };
      if (slot.A && slot.B && slot.C) out[n] = slot;
    });
  }
  // 只保留選項完整（A 起連續至少 3 個）的題目，避免誤判
  // 中間斷掉的字母（例如 A B C D 之後的 J 是下一大題的字庫）不要
  const okSlot = (slot) => {
    let n = 0;
    while (slot?.[LETTERS[n]]) n++;
    for (const L of Object.keys(slot || {})) if (LETTERS.indexOf(L) >= n) delete slot[L];
    return n >= 3 && n <= 6;
  };
  for (const [q, slot] of Object.entries(out)) if (!okSlot(slot)) delete out[q];
  // 第二輪：還沒找到的題目，直接找「N.」開頭的那一行，收集下面幾行的 (A)(B)(C)(D)
  // （封面注意事項、圖表裡的數字等把題號順序帶歪時的備援）
  const flat = [];
  pages.forEach((page, pi) => buildLines(page.items).forEach((l) => flat.push({ pi, l, page })));
  const startOf = flat.map(({ l }) => {
    const m = l.text.replace(/[０-９]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xfee0)).match(/^\(?(\d{1,3})\s*[.．、](?!\d)\s*\S/) || l.text.match(/^第\s*(\d{1,3})\s*題/);
    return m && !BLANK_HEAD.test(l.text) ? +m[1] : 0;
  });
  let prevIdx = -1;
  for (const q of [...want].sort((a, b) => a - b)) {
    const cands = startOf.map((n, i) => (n === q ? i : -1)).filter((i) => i >= 0);
    if (out[q]) {
      const after = cands.find((i) => i > prevIdx);
      if (after !== undefined) prevIdx = after;
      continue;
    }
    for (const idx of [...cands.filter((i) => i > prevIdx), ...cands.filter((i) => i <= prevIdx)]) {
      const slot = {};
      for (let j = idx; j < flat.length && j < idx + 14; j++) {
        if (j > idx && startOf[j]) break;
        const { pi, l } = flat[j];
        if (j > idx && /^\s*(?:[一二三四五六七八九十]+\s*[、．.]|說明|第\s*\d+\s*[至到-]\s*\d+\s*題)/.test(l.text)) break;
        for (const o of optionMarks(l)) if (!slot[o.L]) slot[o.L] = { page: pi, x: o.x, y: o.y, w: o.w, h: o.h };
      }
      if (okSlot(slot)) {
        out[q] = slot;
        prevIdx = idx;
        break;
      }
    }
  }
  return out;
}

// 答案可能是「B|C」（兩個都給分）或「*」（一律給分）
export const accepts = (answer, mine) => answer === '*' || answer.split('|').includes(mine);
export const answerText = (a) => (a === '*' ? '一律給分' : a.replace(/\|/g, ' 或 '));

export function grade(exam, answers) {
  let correct = 0;
  let score = 0;
  const rows = exam.questions.map((q) => {
    const mine = answers[q.q] || '';
    const ok = accepts(q.answer, mine);
    let got = ok ? q.points : 0;
    if (q.multi && !ok && mine) {
      // 多選題部分給分：警專「錯一個選項給一半」；大考「錯 k 個得 (n−2k)/n」
      const wrongN = q.options.filter((o) => mine.includes(o) !== q.answer.includes(o)).length;
      if (q.scoring === 'police') got = wrongN === 1 ? q.points / 2 : 0;
      else got = Math.max(0, (q.options.length - 2 * wrongN) / q.options.length) * q.points;
    }
    if (ok) correct++;
    score += got;
    return { ...q, mine, ok, got: Math.round(got * 100) / 100 };
  });
  const bySection = {};
  for (const r of rows) {
    const s = (bySection[r.section] ||= { title: r.section, total: 0, correct: 0, points: 0, maxPoints: 0 });
    s.total++;
    s.maxPoints += r.points;
    if (r.ok) s.correct++;
    s.points += r.got;
  }
  return {
    rows,
    correct,
    total: rows.length,
    score: Math.round(score * 100) / 100,
    maxScore: Math.round(exam.totalPoints * 100) / 100,
    percent: rows.length ? Math.round((score / exam.totalPoints) * 1000) / 10 : 0,
    bySection: Object.values(bySection),
  };
}

// ---------- 錯題本：擷取每題的題目句子與選項文字 ----------
export function parseQuestionTexts(pages) {
  const lines = pages.flatMap((p) => buildLines(p.items).map((l) => l.text));
  const raw = {};
  let cur = 0;
  let buf = [];
  let sawOpt = false;
  let ended = false;
  const flush = () => {
    if (cur) raw[cur] = buf.join('\n');
  };
  for (const line of lines) {
    const t = line.replace(/^[（(]\s*[A-L]\s*[）)]\s*(?=\d)/, '');
    const m = t.match(/^\(?(\d{1,3})\s*[.．、](?!\d)\s*(.*)$/);
    if (m && +m[1] > cur && (+m[1] <= cur + 15 || (+m[1] === 21 && cur < 10) || (cur === 0 && +m[1] % 50 === 1))) {
      flush();
      cur = +m[1];
      buf = [m[2]];
      sawOpt = /\([A-L]\)/.test(m[2]);
      ended = false;
      continue;
    }
    if (!cur || ended) continue;
    const hasOpt = /\([A-L]\)/.test(t);
    if (sawOpt && !hasOpt) {
      ended = true; // 選項之後的文字多半是下一篇文章
      continue;
    }
    if (hasOpt) sawOpt = true;
    buf.push(t);
  }
  flush();
  const flat = lines.join(' ');
  const res = {};
  for (const [q, text] of Object.entries(raw)) {
    const one = text.replace(/\s*\n\s*/g, ' ');
    const idx = one.search(/\(A\)/);
    let stem = (idx >= 0 ? one.slice(0, idx) : one).replace(/\s+/g, ' ').trim();
    const options = {};
    if (idx >= 0) {
      const parts = one.slice(idx).split(/\(([A-L])\)/);
      for (let i = 1; i < parts.length; i += 2) {
        if (!options[parts[i]]) options[parts[i]] = parts[i + 1].replace(/\s+/g, ' ').trim().replace(/[.。]$/, '').slice(0, 160);
      }
    }
    if (stem.length < 4) {
      // 克漏字：找文章中「___11___」所在的句子
      const m2 = flat.match(new RegExp(`[^.!?。]{0,200}_+\\s*${q}\\s*_+[^.!?。]{0,200}[.!?。]?`));
      if (m2) stem = m2[0].replace(/\s+/g, ' ').trim();
    }
    res[q] = { stem: stem.slice(0, 400), options };
  }
  return res;
}

// ---------- 錯題分類（依選項的樣子判斷考點，不需要 AI） ----------
const SETS = {
  prep: 'in on at for with of to by from into onto about over under between among through during without within across along around behind beyond toward towards since until till upon against like as off out up down'.split(' '),
  conj: 'and but or so because although though if unless when while whereas since until before after once whether nor yet as'.split(' '),
  rel: 'who whom whose which that where when why what whoever whatever whichever'.split(' '),
  pron: 'it its they them their theirs one ones this that these those he him his she her hers we us our ours you your yours i me my mine itself themselves himself herself myself yourself ourselves another other others each either neither both all some any none so such'.split(' '),
  modal: 'can could may might must shall should will would need dare ought'.split(' '),
  aux: 'am is are was were be been being do does did have has had can could may might must shall should will would'.split(' '),
};
const IRREG = {};
'be:am,is,are,was,were,been,being|go:goes,went,gone,going|do:does,did,done,doing|have:has,had,having|make:made|take:took,taken|see:saw,seen|come:came|get:got,gotten|give:gave,given|eat:ate,eaten|write:wrote,written|buy:bought|bring:brought|think:thought|teach:taught|catch:caught|find:found|leave:left|keep:kept|tell:told|say:said|run:ran|sit:sat|stand:stood|begin:began,begun|drink:drank,drunk|swim:swam,swum|sing:sang,sung|speak:spoke,spoken|break:broke,broken|choose:chose,chosen|forget:forgot,forgotten|know:knew,known|grow:grew,grown|fly:flew,flown|draw:drew,drawn|wear:wore,worn|feel:felt|meet:met|send:sent|spend:spent|lose:lost|pay:paid|sell:sold|hear:heard|hold:held|win:won|fall:fell,fallen|ride:rode,ridden|drive:drove,driven|hide:hid,hidden|steal:stole,stolen'
  .split('|')
  .forEach((g) => {
    const [base, forms] = g.split(':');
    IRREG[base] = base;
    forms.split(',').forEach((f) => (IRREG[f] = base));
  });
const PAST_IRREG = new Set('was were went did had made took saw came got gave ate wrote bought brought thought taught caught found left kept told said ran sat stood began drank swam sang spoke broke chose forgot knew grew flew drew wore felt met sent spent lost paid sold heard held won fell rode drove hid stole'.split(' '));
function lemma(w) {
  const base = IRREG[w] || w.replace(/(ies)$/, 'y').replace(/(ing|ed|es|s)$/, '').replace(/(.)\1$/, '$1');
  return base.replace(/e$/, '');
}

// 細分考點：例如「過去進行式」「不定詞 to V」
export function detailOf(category, answerText = '') {
  const a = answerText.toLowerCase().trim();
  const last = a.split(/\s+/).at(-1) || '';
  if (category === '時態' || category === '被動語態') {
    const pass = category === '被動語態' ? '（被動）' : '';
    if (/\b(has|have) been \w+ing\b/.test(a)) return '現在完成進行式';
    if (/\b(has|have)( been)? \w+/.test(a)) return '現在完成式' + pass;
    if (/\bhad( been)? \w+/.test(a)) return '過去完成式' + pass;
    if (/\b(was|were) \w+ing\b/.test(a)) return '過去進行式';
    if (/\b(am|is|are) \w+ing\b/.test(a) && !/going to/.test(a)) return '現在進行式';
    if (/\b(will|shall)\b|going to/.test(a)) return '未來式' + pass;
    if (/\b(was|were)\b/.test(a)) return '過去式' + pass;
    if (/\b(am|is|are)\b/.test(a)) return '現在式' + pass;
    if (/ed$/.test(last) || PAST_IRREG.has(last)) return '過去簡單式';
    if (/s$/.test(last)) return '現在簡單式（第三人稱單數）';
    return '現在簡單式／原形';
  }
  if (category === '動詞形式') {
    if (/^to /.test(a)) return '不定詞 to V';
    if (/ing$/.test(last)) return '動名詞／現在分詞 V-ing';
    if (/ed$/.test(last) || PAST_IRREG.has(last)) return '過去分詞 p.p.';
    return '原形動詞';
  }
  if (category === '比較級') return /\b(most|the)\b|est$/.test(a) ? '最高級' : /\bmore\b|er$/.test(a) ? '比較級' : '原級';
  return '';
}
// 多數選項是否來自同一個字根（catch / catching / to catch / caught、happy / happily / unhappy）
function sharedRoot(words) {
  const n = words.length;
  let best = 0;
  for (const w of words) {
    if (w.length < 3) continue;
    const root = w.slice(0, Math.min(4, w.length));
    const cnt = words.filter((x) => x.includes(root)).length;
    best = Math.max(best, cnt);
  }
  return best >= Math.min(3, n);
}
const AUX = /\b(am|is|are|was|were|be|been|being|has|have|had|will|would|shall|did|does|do|going to)\b/;
const PASSIVE = /\b(am|is|are|was|were|be|been|being)\s+(\w+ed|\w+en|made|built|sold|told|taught|known|seen|done|given|taken|written|held|kept|left|found|paid|put|read|set|spent|caught|bought|brought|thought|sent)\b/;

export const CATEGORIES = ['時態', '被動語態', '動詞形式', '助動詞', '比較級', '詞性變化', '代名詞', '關係詞', '連接詞', '介係詞', '單字', '片語', '閱讀理解', '其他'];

function commonPrefix(ws) {
  let p = ws[0] || '';
  for (const w of ws) while (p && !w.startsWith(p)) p = p.slice(0, -1);
  return p;
}

export function classifyQuestion({ stem = '', options = {}, answer = '', section = '' }) {
  const opts = Object.values(options).map((o) => o.toLowerCase().replace(/[^a-z' -]/g, ' ').replace(/\s+/g, ' ').trim()).filter(Boolean);
  const correct = (options[answer] || '').trim();
  const words = (cat) => (['單字', '片語', '詞性變化'].includes(cat) ? Object.values(options).map((o) => o.trim()).filter(Boolean) : []);
  const pick = (cat) => ({ category: cat, words: words(cat) });
  if (/閱讀|篇章|題組/.test(section)) return pick('閱讀理解');
  if (/\?\s*$/.test(stem) && /(passage|reading|writer|author|article|story|main idea|according|most likely|probably|mean|true|not|purpose|best title)/i.test(stem)) return pick('閱讀理解');
  if (opts.length < 3) return pick(/詞彙|文意選填/.test(section) ? '單字' : /綜合/.test(section) ? '其他' : '閱讀理解');
  const lens = opts.map((o) => o.split(' ').length);
  const avg = lens.reduce((a, b) => a + b, 0) / lens.length;
  if (avg > 5 || /\?$/.test(stem.trim()) && avg > 3) return pick('閱讀理解');
  const all = (set) => opts.every((o) => o.split(' ').every((w) => SETS[set].includes(w)));
  if (opts.every((o) => SETS.modal.includes(o.split(' ')[0]) && o.split(' ').length <= 3) && !opts.every((o) => o.split(' ').length > 1 && commonPrefix(opts.map((x) => x.split(' ').at(-1))).length >= 3)) return pick('助動詞');
  if (all('aux') && lens.every((n) => n === 1)) return pick('助動詞');
  if (all('rel')) return pick('關係詞');
  if (all('prep')) return pick('介係詞');
  if (all('conj')) return pick('連接詞');
  if (all('pron')) return pick('代名詞');
  const lasts = opts.map((o) => o.split(' ').at(-1));
  const firsts = opts.map((o) => o.split(' ')[0]);
  const lem = lasts.map(lemma);
  const lemCount = Math.max(...lem.map((x) => lem.filter((y) => y === x).length));
  const verbFamily = lemCount >= Math.min(3, opts.length);
  if (verbFamily && !opts.some((o) => /\b(more|most)\b/.test(o)) && !opts.some((o) => /(ly|ness|tion|ment|ful|less|ous|ive|able|ity)$/.test(o))) {
    if (PASSIVE.test(correct.toLowerCase()) || opts.filter((o) => PASSIVE.test(o)).length >= 2) return pick('被動語態');
    if (opts.some((o) => /^to\s/.test(o)) || (opts.some((o) => /ing$/.test(o)) && !opts.some((o) => /ed$/.test(o) || PAST_IRREG.has(o.split(' ').at(-1))) && !opts.some((o) => AUX.test(o) && o.split(' ').length >= 2))) return pick('動詞形式');
    return pick('時態');
  }
  const sameRoot = sharedRoot(lasts) || commonPrefix(firsts).length >= 4;
  if (sameRoot) {
    if (opts.some((o) => /\b(more|most)\b/.test(o)) || opts.filter((o) => /(er|est)$/.test(o)).length >= 2) return pick('比較級');
    if (PASSIVE.test(correct.toLowerCase()) || opts.filter((o) => PASSIVE.test(o)).length >= 2) return pick('被動語態');
    if (opts.some((o) => AUX.test(o) && o.split(' ').length >= 2)) return pick('時態');
    if (opts.some((o) => /^to\s/.test(o)) || opts.filter((o) => /ing$/.test(o)).length >= 1 && opts.some((o) => /(ed|s)$/.test(o))) return pick('動詞形式');
    if (opts.some((o) => /(ly|ness|tion|ment|ful|less|ous|ive|able|ity)$/.test(o))) return pick('詞性變化');
    return pick('動詞形式');
  }
  if (lens.every((n) => n === 1)) return pick('單字');
  if (lens.every((n) => n <= 4)) return pick('片語');
  return pick(/詞彙/.test(section) ? '單字' : '其他');
}


// ---------- 題庫索引：每一題的文字（題目＋選項）和題組文章，用來查「這個字出現在哪一題」 ----------
export function parseCorpus(pages) {
  const lines = pages.flatMap((p) => buildLines(p.items).map((l) => l.text));
  const questions = {};
  const passages = [];
  let cur = 0;
  let buf = [];
  let sawOpt = false;
  let pending = []; // 選項之後、下一題之前的文字（多半是下一個題組的文章）
  let group = null;
  const flush = () => {
    if (cur && buf.length) questions[cur] = buf.join(' ').replace(/\s+/g, ' ').trim().slice(0, 1200);
  };
  for (const line of lines) {
    const t = line.replace(/^[（(]\s*[A-L]\s*[）)]\s*(?=\d)/, '');
    const m = t.match(/^\(?(\d{1,3})\s*[.．、](?!\d)\s*(.*)$/);
    if (m && +m[1] > cur && (+m[1] <= cur + 15 || (+m[1] === 21 && cur < 10) || (cur === 0 && (+m[1] === 1 || +m[1] % 50 === 1 || (+m[1] === 16 && /第二部分/.test(pending.join(''))))))) {
      flush();
      const n = +m[1];
      const text = pending.join(' ').replace(/\s+/g, ' ').trim();
      if (/[A-Za-z]{3,}(?:\s+[A-Za-z]{2,}){5,}/.test(text)) {
        group = { text: text.slice(0, 6000), qs: [] };
        passages.push(group);
      } else if (pending.length) group = null;
      if (group) group.qs.push(n);
      pending = [];
      cur = n;
      buf = [m[2]];
      sawOpt = /\([A-L]\)/.test(m[2]);
      continue;
    }
    if (!cur) {
      pending.push(t);
      continue;
    }
    const hasOpt = /\([A-L]\)/.test(t);
    if (sawOpt && !hasOpt) {
      pending.push(t);
      continue;
    }
    if (hasOpt) sawOpt = true;
    buf.push(t);
  }
  flush();
  return { questions, passages };
}


// ---------- 托福練習卷：聽力的錄音稿印在卷子上，作答時先遮住（交卷後才顯示） ----------
export function parseScriptMasks(pages) {
  const masks = {};
  pages.forEach((page, pi) => {
    let on = false;
    for (const l of buildLines(page.items)) {
      const t = l.text.trim();
      if (/^Listen (to|and)\b/i.test(t)) {
        on = true;
        continue;
      }
      if (/^\(?\d{1,2}\s*[.．)]\s*\S/.test(t) || /^\([A-D]\)/.test(t) || /^(Question Number|Answer Key|Listening Section)/i.test(t)) {
        on = false;
        continue;
      }
      if (!on) continue;
      const x0 = Math.min(...l.items.map((it) => it.x)) - 2;
      const x1 = Math.max(...l.items.map((it) => it.x + it.w)) + 2;
      const h = Math.max(...l.items.map((it) => it.h)) || 10;
      (masks[pi] ||= []).push([x0, l.y - h * 0.35, x1, l.y + h * 1.05]);
    }
  });
  return masks;
}

// 文意選填、篇章結構：文章裡的空格「__31__」的位置（讓學生直接點空格作答）
export function parseBlankPositions(pages, nums, freeNums = []) {
  const want = new Set([...nums, ...freeNums]);
  const free = new Set(freeNums);
  const found = {};
  pages.forEach((page, pi) => {
    for (const l of buildLines(page.items)) {
      if (/[\u4e00-\u9fff]/.test(l.text)) continue; // 「第 31 至 34 題為題組」「第 4 頁」不是空格
      l.tokens.forEach((t, k) => {
        const m = t.t.match(/^(_*)\(?(\d{1,3})\)?(_*)[,.;:!?]?$/);
        if (!m) return;
        const n = +m[2];
        if (!want.has(n) || found[n]) return;
        const under = m[1] || m[3];
        // 行首的「31.」是題號，不是空格；沒有底線的數字要是單獨一段文字（空格通常是獨立的文字）
        if (!under && !t.whole) return;
        if (k === 0 && /^\d+\s*[.．、]/.test(l.text) && !BLANK_HEAD.test(l.text)) return;
        // 混合題的空格：有底線字元，或數字是單獨一段文字（底線是畫上去的）
        if (free.has(n) && !under && !t.whole) return;
        const h = t.h || 10;
        const w = Math.max(h * 2.2, (t.cx - t.x0) * 2 + h);
        // 選好的字母寫在號碼右邊的底線上；後面緊接著別的字就不寫，免得擋到文章
        const cw = ((t.cx - t.x0) * 2) / t.t.length;
        const nx = t.x0 + cw * (m[1].length + m[2].length + (/^_*\(/.test(t.t) ? 2 : 0));
        const right = l.tokens[k + 1]?.x0 ?? 1e4;
        found[n] = { page: pi, x: t.x0, y: t.y, w, h, nx, tight: right - nx < h * 0.75, text: free.has(n), label: String(n) };
      });
    }
  });
  // 非選擇題的填充：「r ___①___」這種圈號空格 → 文字框（每一頁依序編號）
  pages.forEach((page, pi) => {
    let k = 0;
    for (const l of buildLines(page.items)) {
      if (/[\u4e00-\u9fff]/.test(l.text)) continue; // 中文說明裡的「①、②」不是空格
      for (const t of l.tokens) {
        const m = t.t.match(/^_*([\u2460-\u2473])_*[,.;:!?]?$/);
        if (!m) continue;
        const h = t.h || 10;
        found[`c${pi}-${++k}`] = { page: pi, y: t.y, h, text: true, circle: m[1], label: m[1] };
      }
    }
  });
  // 非選擇題（「非選擇題」標題之後）：句子重組、中譯英這種「1. 2. 3.」小題 → 題目下面放一條可以直接打字的作答線
  {
    let on = false;
    let guide = false; // 還在「說明：1.… 2.…」裡面，要等下一個「1.」才是題目
    let group = null; // 「1-5 題為題組」但題號夾在文章中間（85 學測中譯英）→ 補在文章後面
    const seen = new Set();
    pages.forEach((page, pi) => {
      const lines = buildLines(page.items);
      for (const [li, l] of lines.entries()) {
        const flat = l.text.replace(/\s/g, '').normalize('NFKC');
        // 只有大題標題「二、非選擇題」「第參部分：非選擇題」才算（封面說明裡提到「非選擇題」不算）
        if (/^(?:第?[壹貳參叁肆一二三四](?:部[分份])?[、:：．.]*(?:第?[壹貳參叁肆一二三四](?:部[分份])?[、:：．.]*)*)?非選擇題/.test(flat) && !/共.{1,3}大題|答案|筆/.test(flat)) on = true;
        if (!on) continue;
        const range = flat.match(/^1[-至](\d)題為題組/);
        if (range) group = +range[1];
        const essayHead = /^(?:[一二三四]+[、,]|[ⅠⅡⅢIV]+[.．])?.{0,3}(?:英文)?作文/.test(flat);
        if (group && (essayHead || (li === lines.length - 1 && !/題/.test(flat)))) {
          const prev = lines.slice(0, essayHead ? li : li + 1).filter((o) => o.text.length > 20).at(-1);
          if (prev) for (let n = 1; n <= group; n++) if (!seen.has(n)) found[`f${pi}-${n}`] = { page: pi, y: prev.y, h: 10, text: true, free: true, label: String(n) };
          if (prev) group = null;
        }
        if (essayHead) on = false; // 作文另外有一塊作答區
        if (/^說明|^提示/.test(flat)) {
          guide = /1[.．、]/.test(flat);
          continue;
        }
        const m = l.text.match(/^\(?(\d{1,2})\s*[.．、](?!\d)\s*\S/) || l.text.match(/^\(([a-e])\)\s*\S/); // 93 指考的翻譯題是 (a)(b)
        if (!m || !on || /答案|標明|文長|不予計分/.test(flat)) continue; // 說明裡的編號不是題目
        if (guide && /^[2-9]/.test(m[1])) continue;
        guide = false;
        seen.add(+m[1]);
        const t = l.tokens[0];
        const h = t.h || 10;
        let lastY = l.y;
        let hasCircle = /[\u2460-\u2473]/.test(l.text) || /(^|\s)[(（][A-D][)）]/.test(l.text);
        for (let j = li + 1; j < lines.length && j < li + 6; j++) {
          const tx = lines[j].text;
          if (/^\(?\d{1,2}\s*[.．、](?!\d)/.test(tx) || /^\s*(?:[IVX]+\s*[.．]|[一二三四五]\s*、|說明)/.test(tx) || lastY - lines[j].y > h * 3.2) break;
          if (/[\u2460-\u2473]/.test(tx)) hasCircle = true;
          if (/(^|\s)[(（][A-D][)）]/.test(tx)) hasCircle = true; // 有 (A)(B)(C) 選項的是選擇題，不放作答線
          lastY = lines[j].y;
        }
        if (hasCircle) continue; // 填充題（①②）已經有打字格
        found[`f${pi}-${m[1]}`] = { page: pi, y: l.y, h, text: true, free: true, label: m[1] };
      }
    });
  }
  // 混合題裡沒有空格的題目（例如「50.」簡答）
  if (want.size) {
    let last = 0;
    pages.forEach((page, pi) => {
      const lines = buildLines(page.items);
      for (const [li, l] of lines.entries()) {
        const m = l.text.match(/^\(?(\d{1,3})\s*[.．、](?!\d)(?:\s*\S|\s*$)/);
        if (!m || BLANK_HEAD.test(l.text)) continue;
        const n = +m[1];
        if (n <= last) continue;
        last = n;
        // 已經有文字框的（混合題）不動；文章空格按鈕（選擇題）如果題目下面就印著 (A)(B)(C)，改用卷子上的選項
        if (found[n] && (found[n].text || free.has(n))) continue;
        const t = l.tokens[0];
        const h = t.h || 10;
        // 混合題（沒有答案的）→ 文字作答；有答案但選項不是 (A)(B) 的選擇題（例如選商店 A～F）→ 點題號旁的按鈕選
        if (free.has(n)) {
          found[n] = { page: pi, y: l.y, h, text: true, label: String(n) };
        }
        else {
          // 題目下面其實印有 (A)(B)(C)… → 直接把那些當成卷子上的選項（不另外放按鈕）
          const opts = {};
          for (let j = li; j < lines.length && j < li + 16; j++) {
            if (j > li && /^\(?\d{1,3}\s*[.．、](?!\d)/.test(lines[j].text)) break;
            for (const o of optionMarks(lines[j])) if (!opts[o.L]) opts[o.L] = { page: pi, x: o.x, y: o.y, w: o.w, h: o.h };
          }
          const letters = Object.keys(opts).sort();
          if (letters[0] === 'A' && letters.length >= 3) found[n] = { opts };
          
        }
      }
    });
  }
  return found;
}
