#!/bin/sh
# 建手機版並放到倉庫根目錄（只放檔案，不 commit）。用法：sh desktop/tools/publish.sh <建置資料夾>
# 有密碼鎖（web_lock.txt）時一定是加密的，並清掉根目錄裡以前沒加密的程式檔
set -e
OUT=$(mkdir -p "$1" && cd "$1" && pwd); TOOLS=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$TOOLS/../.." && pwd)
python3 "$TOOLS/build_web.py" "$OUT"
cd "$REPO"
for f in *.js *.css *.json *.enc; do [ -e "$f" ] && [ ! -e "$OUT/$f" ] && rm -f "$f"; done
(cd "$OUT" && find . -type f -not -path './data*' -not -name 'icon-*' | tar cf - -T -) | tar xf - -C .
if [ -s "$TOOLS/web_lock.txt" ] && { [ -e app.js ] || ! grep -q '"e": "' sw-shell.js; }; then echo "⚠ 有密碼鎖，但根目錄的程式沒有加密，不要上傳"; exit 1; fi
