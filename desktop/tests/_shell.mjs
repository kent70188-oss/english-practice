// 測試用：假裝網站出了新版。files：{ 檔名: 新內容 }，回傳新的 { 'sw.js', 'sw-shell.js' }
import fs from 'fs'; import crypto from 'crypto';
export function patchShell(root, sw, files) {
  const t = fs.readFileSync(root + '/sw-shell.js', 'utf8'), old = /id: "(\w+)"/.exec(t)[1], f = JSON.parse(t.slice(t.indexOf(', f: ') + 5, t.lastIndexOf('}'))), body = JSON.stringify({ ...f, ...files }), id = crypto.createHash('sha1').update(body).digest('hex').slice(0, 10);
  return { 'sw.js': Buffer.from(String(sw).replaceAll(old, id)), 'sw-shell.js': Buffer.from(`self.SHELL = { id: "${id}", f: ${body} };\n`) };
}
