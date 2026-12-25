#!/bin/sh
# 把這次的 commit 推上去：先 pull --rebase（衝突以這次新產生的為準），
# 遇到 -X theirs 解不開的衝突（例如一邊把章節壓成 .json.gz、另一邊又改了同一章的 .json）就自動收掉再繼續。
# 12/25 自動更新跟加速翻譯同時翻書，常在這裡卡住，整個跑了 3 小時的自動更新白做，所以改成這樣。
tries=${1:-6}
i=1
while [ "$i" -le "$tries" ]; do
  if git pull --rebase -X theirs -q; then
    git push -q && exit 0
  else
    n=0
    while [ -n "$(git diff --name-only --diff-filter=U)" ] && [ "$n" -lt 30 ]; do
      # 先把清單存成檔案再一個一個處理：直接用管線的話，git diff 和 git add 會同時搶 .git/index.lock（12/25 16:19 因此失敗）
      git diff --name-only --diff-filter=U > /tmp/sync-conflicts.txt
      while read -r p; do
        if [ -e "$p" ]; then git add -- "$p"; else git rm -q --cached -- "$p" 2>/dev/null || true; fi
      done < /tmp/sync-conflicts.txt
      rm -f .git/index.lock
      GIT_EDITOR=true git rebase --continue >/dev/null 2>&1 || true
      n=$((n + 1))
    done
    if [ -d .git/rebase-merge ] || [ -d .git/rebase-apply ]; then
      git rebase --abort 2>/dev/null || true
    else
      git push -q && exit 0
    fi
  fi
  sleep $((i * 5))
  i=$((i + 1))
done
exit 1
