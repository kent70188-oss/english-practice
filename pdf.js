// PDF 工具（444 KB）：開考卷、匯入 PDF 時才載入，打開 App 不用等它。先 await needPdf()，之後用 pdfjsLib
export let pdfjsLib = null;
export async function needPdf() {
  if (pdfjsLib) return pdfjsLib;
  const m = await import('./vendor/pdfjs/pdf.min.mjs');
  m.GlobalWorkerOptions.workerSrc = new URL('./vendor/pdfjs/pdf.worker.min.mjs', location.href).href;
  return (pdfjsLib = m);
}
