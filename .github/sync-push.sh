#!/bin/sh
# 把這次的 commit 推上去：pull --rebase 後再 push。
# 12/29 修正：以前用 -X theirs，兩個對話同時改同一個原始碼檔時，後推的會「不報錯、直接蓋掉」先推的
# （12/29 00:34 就蓋掉了另一個對話剛整理的西遊記第 1、2 回和白蛇傳）。現在只有「程式自動產生的檔案」
# （data/、加密的 *.enc、sw.js、sw-shell.js）衝突時才自動用這次的版本；其他檔案衝突一律停下來，結束碼 3，
# 要人手動合併，絕不默默覆蓋。測試：desktop/tests/test_sync_push.py
tries=${1:-6}
here=$(mktemp -d) && cp "$(dirname "$0")/merge_books.py" "$here/"  # rebase 時工作目錄會換版本，先放一份在外面
generated() {
  case "$1" in
    data/*|*.enc|sw.js|sw-shell.js) return 0 ;;
    *) return 1 ;;
  esac
}
i=1
while [ "$i" -le "$tries" ]; do
  if git pull --rebase -q 2>/dev/null; then
    git push -q && exit 0
  else
    n=0
    while [ -d .git/rebase-merge ] || [ -d .git/rebase-apply ]; do
      git diff --name-only --diff-filter=U > /tmp/sync-conflicts.txt
      while read -r p; do
        if ! generated "$p"; then
          git rebase --abort 2>/dev/null || true
          echo "sync-push：$p 兩邊都改了，這不是自動產生的檔案，不能自動蓋掉。" >&2
          echo "正確作法：git pull --rebase 後手動合併 $p（保留兩邊的修改），跑測試，再 commit／push。" >&2
          exit 3
        fi
        case "$p" in
          data/books/index.json)  # 書單：一本一本合併
            if git show ":1:$p" > /tmp/mb1 2>/dev/null && git show ":2:$p" > /tmp/mb2 && git show ":3:$p" > /tmp/mb3 && python3 "$here/merge_books.py" /tmp/mb1 /tmp/mb2 /tmp/mb3 "$p"; then git add -- "$p"; continue; fi ;;
          data/books/*)  # 書的內容：網站上的比較新（自動工作跑幾小時，手上的是舊的）；網站上刪掉的就刪掉
            if git checkout -q --ours -- "$p" 2>/dev/null; then git add -- "$p"; else git rm -q --cached -- "$p" 2>/dev/null || true; rm -f -- "$p"; fi
            continue ;;
        esac
        # 節目清單由程式產生：衝突代表網站上的程式比這輪新，留網站上的（12/30：不然新加的節目會從清單消失到下一輪）
        if [ "$p" = data/podcast/feeds.json ]; then git checkout -q --ours -- "$p" && git add -- "$p"; continue; fi
        # rebase 時 --theirs 是「這次要推的 commit」；自動產生的檔案以這次重新產生的為準
        if git checkout -q --theirs -- "$p" 2>/dev/null; then git add -- "$p"; else git rm -q --cached -- "$p" 2>/dev/null || true; fi
      done < /tmp/sync-conflicts.txt
      rm -f .git/index.lock
      GIT_EDITOR=true git rebase --continue >/dev/null 2>&1 || true
      n=$((n + 1))
      [ "$n" -ge 30 ] && { git rebase --abort 2>/dev/null || true; break; }
    done
    git push -q && exit 0
  fi
  sleep $((i * 5))
  i=$((i + 1))
done
exit 1
