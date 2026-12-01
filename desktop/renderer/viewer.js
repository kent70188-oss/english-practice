// 在錯題、單字頁裡直接顯示原卷的題目（不用離開目前的頁面）
import * as pdfjsLib from './vendor/pdfjs/pdf.min.mjs';
import { ctx, esc } from './ui.js';
import { extractPages, parsePaper, parseInlineKey, buildLines } from './parser.js';

const PDF_OPTS = {
  cMapUrl: new URL('./vendor/pdfjs/cmaps/', location.href).href,
  cMapPacked: true,
  standardFontDataUrl: new URL('./vendor/pdfjs/standard_fonts/', location.href).href,
  wasmUrl: new URL('./vendor/pdfjs/wasm/', location.href).href,
};
if (!pdfjsLib.GlobalWorkerOptions.workerSrc) pdfjsLib.GlobalWorkerOptions.workerSrc = new URL('./vendor/pdfjs/pdf.worker.min.mjs', location.href).href;

const cache = new Map(); // paperId → Promise<{doc, pages, info, masks}>

export function loadPaperDoc(paperId) {
  if (!cache.has(paperId)) {
    cache.set(
      paperId,
      (async () => {
        const data = await ctx.api.loadPaper(paperId);
        const doc = await pdfjsLib.getDocument({ data: data.paper, ...PDF_OPTS }).promise;
        const pages = await extractPages(doc);
        const info = parsePaper(pages);
        const masks = data.meta?.inlineKey ? parseInlineKey(pages).masks : {};
        return { doc, pages, info, masks, meta: data.meta };
      })().catch((e) => {
        cache.delete(paperId);
        throw e;
      })
    );
  }
  return cache.get(paperId);
}

// 找出題組文章的開頭：往上找「第 X 至 Y 題」或上一題的選項之後
function startOf(p, q) {
  const pos = p.info.questionPos[q];
  if (!pos) return null;
  let page = pos.page;
  let top = pos.top;
  // 若前一題在同一頁且距離很近，就從題號開始；閱讀題組往上多留一點
  const prev = p.info.questionPos[q - 1];
  if (!prev || prev.page !== page || top - prev.top > 0.25) {
    const lines = buildLines(p.pages[page].items);
    const h = p.pages[page].height;
    const re = new RegExp(`第\\s*\\d+\\s*(?:題)?\\s*[至到~-]\\s*第?\\s*${q}|${q}\\s*[-~～]\\s*\\d+|Questions?\\s*\\d+\\s*[-–]`);
    for (const l of lines) {
      const t = (h - l.y) / h;
      if (t < top && top - t < 0.9 && re.test(l.text)) {
        top = Math.max(0, t - 0.02);
        break;
      }
    }
  }
  return { page, top };
}

/**
 * 在 box 裡顯示原卷，捲到第 q 題（含題組文章）。
 * opts.hideAnswers：基測解答卷先遮住印好的答案
 */
export async function showQuestion(box, paperId, q, opts = {}) {
  if (!box) return;
  box.innerHTML = '<p class="muted" style="padding:12px">正在打開原卷…（第一次要下載，請稍候）</p>';
  let p;
  try {
    p = await loadPaperDoc(paperId);
  } catch (e) {
    box.innerHTML = `<p class="muted" style="padding:12px">打不開原卷：${esc(String(e?.message || e))}</p>`;
    return;
  }
  const start = startOf(p, q) || { page: 0, top: 0 };
  const width = Math.max(320, Math.min(box.clientWidth || 760, 900));
  box.innerHTML = `<div class="qv-scroll"></div><div class="qv-foot">可以上下捲動看整份考卷；第 ${q} 題的位置有黃色標示。</div>`;
  const sc = box.querySelector('.qv-scroll');
  const els = [];
  for (let i = 0; i < p.doc.numPages; i++) {
    const pg = p.pages[i];
    const scale = width / pg.width;
    const div = document.createElement('div');
    div.className = 'qv-page';
    div.style.width = `${width}px`;
    div.style.height = `${pg.height * scale}px`;
    Object.assign(div, { _i: i, _scale: scale });
    sc.appendChild(div);
    els.push(div);
  }
  const draw = async (div) => {
    if (div._done) return;
    div._done = true;
    const page = await p.doc.getPage(div._i + 1);
    const vp = page.getViewport({ scale: div._scale * (window.devicePixelRatio || 1) });
    const canvas = document.createElement('canvas');
    canvas.width = vp.width;
    canvas.height = vp.height;
    await page.render({ canvasContext: canvas.getContext('2d'), viewport: vp }).promise;
    const ctx2 = canvas.getContext('2d');
    // 基測解答卷：遮住題號前的答案
    if (opts.hideAnswers !== false) {
      const k = div._scale * (window.devicePixelRatio || 1);
      const H = p.pages[div._i].height;
      ctx2.fillStyle = '#fff';
      for (const [x0, y0, x1, y1] of p.masks[div._i] || []) ctx2.fillRect(x0 * k, (H - y1) * k, (x1 - x0) * k, (y1 - y0) * k);
    }
    div.prepend(canvas);
  };
  const io = new IntersectionObserver((ents) => ents.forEach((en) => en.isIntersecting && draw(en.target)), { root: sc, rootMargin: '400px' });
  els.forEach((d) => io.observe(d));
  // 黃色標示題目所在的那一行
  const pos = p.info.questionPos[q];
  if (pos) {
    const d = els[pos.page];
    const mark = document.createElement('div');
    mark.className = 'qv-mark';
    mark.style.top = `${Math.max(0, pos.line) * d.offsetHeight - 4}px`;
    d.appendChild(mark);
  }
  await draw(els[start.page]);
  sc.scrollTop = els[start.page].offsetTop + start.top * els[start.page].offsetHeight - 8;
}
