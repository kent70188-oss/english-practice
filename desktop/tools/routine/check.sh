#!/bin/bash
# 每 2 小時的例行檢查：英文練習（電腦版 + 手機版）
# 用法：bash tools/routine/check.sh   （約 15–20 分鐘；結果在 /tmp/routine/）
set -u
# 原始碼倉庫（這個檔案在 tools/routine/ 底下）、網站倉庫、手機版建置資料夾；可用環境變數改
# 這個檔案在 english-practice 倉庫的 desktop/tools/routine/ 底下：SRC＝電腦版原始碼（desktop/），REPO＝網站倉庫根目錄
SRC=${SRC:-$(cd "$(dirname "$0")/../.." && pwd)}
REPO=${REPO:-$(cd "$SRC/.." && pwd)}
WEB=${WEB:-$(cd "$REPO/.." && pwd)/ep-web}
export EP_WEB=$WEB
[ -d "$SRC/node_modules/playwright" ] || (cd "$SRC" && npm install -s playwright >/dev/null 2>&1 && npx playwright install chromium >/dev/null 2>&1)
OUT=/tmp/routine
R=kent70188-oss/english-practice
mkdir -p $OUT
cd $REPO
git stash -q 2>/dev/null; git pull -q --rebase 2>&1 | tail -2; git stash pop -q 2>/dev/null

echo "=== 1. 自動更新（GitHub Actions）==="
gh run list -R $R -w update.yml -L 4 2>&1 | cut -f1,2,4,7,8 | head -4
last=$(gh run list -R $R -w update.yml -L 6 --json databaseId,status -q '[.[]|select(.status=="completed")][0].databaseId')
if [ -n "$last" ]; then
  jid=$(gh api repos/$R/actions/runs/$last/jobs -q '.jobs[0].id')
  gh api repos/$R/actions/jobs/$jid/logs 2>/dev/null | sed 's/^[0-9TZ:.-]* //' > $OUT/lastlog.txt
  echo "最近完成的 run $last：失敗 $(grep -c '✗' $OUT/lastlog.txt) 筆；錯誤訊息（前幾種）："
  grep '✗' $OUT/lastlog.txt | sed -E 's/.*　//' | sort | uniq -c | sort -rn | head -5
  grep -E "Traceback|Error:|error:" $OUT/lastlog.txt | grep -v "^##\|ERRORS" | sort | uniq -c | sort -rn | head -5
  grep -E "這次 AI 語音辨識|新增逐字稿|翻譯.*完成|單字發音|真人發音" $OUT/lastlog.txt | tail -6
fi

echo "=== 2. 資料完整性 ==="
python3 $SRC/tools/routine/data_audit.py $REPO/data $REPO

echo "=== 3. 重新建置手機版並測試 ==="
cd $SRC && python3 tools/build_web.py $WEB > /dev/null && echo "建置 OK"
[ -L $WEB/data ] || { rm -rf $WEB/data; ln -s $REPO/data $WEB/data; }
# 網站上的檔案跟原始碼建出來的一樣嗎（避免有改了沒上傳）
for f in app.js bridge.js web.js web.css styles.css words.js v7000.js wrong.js ui.js pop.js corpus.js align.js index.html; do
  # bridge.js 裡有建置時間，比對時忽略那一行
  diff -q <(grep -v "手機版 .* 更新" $WEB/$f) <(grep -v "手機版 .* 更新" $REPO/$f) >/dev/null || echo "  ⚠ 網站上的 $f 跟原始碼不同（要上傳）"
done
cd $SRC/tests
timeout 1500 node _crawl.mjs > $OUT/crawl.json 2>/dev/null
node -e "const d=require('$OUT/crawl.json');console.log('手機全頁點擊：錯誤',d.errs.length,d.errs.slice(0,5),'console錯誤',d.cerr.filter(x=>!/英文語音/.test(x)).slice(0,5),'缺檔',d.missing);const o=Object.keys(d.report).filter(k=>k.startsWith('overflow')&&!JSON.stringify(d.report[k]).includes('警專'));console.log('超出畫面',o.slice(0,6));const t=Object.keys(d.report).filter(k=>k.startsWith('text:'));console.log('畫面出現 undefined/NaN',t.map(k=>k+' '+d.report[k][0]))" 2>&1 || echo "  ⚠ 全頁測試沒跑完"
timeout 120 node _big.mjs 2>&1 | grep -v ^404 | head -3

echo "=== 4. 電腦版測試 ==="
cd $SRC && timeout 300 python3 -m pytest -q tests 2>&1 | tail -1
python3 -m py_compile app.py core/*.py tools/*.py && echo "Python 語法 OK"
