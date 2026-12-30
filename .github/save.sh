#!/bin/sh
# 自動工作把結果存回倉庫。用法：sh .github/save.sh "提交訊息" <重試次數> <路徑>...
# 12/29 自動更新跑了 3.5 小時，最後 git 一個指令失敗（代碼 128），整次的結果都沒存到，紀錄又要登入才看得到。
# 所以：一個路徑加不進去就略過那個、其他照存；錯誤用 ::error:: 寫在工作頁上（不用登入就查得到）
msg=$1; tries=$2; shift 2
say() { echo "::$1::$(printf '%s' "$2" | tr '\n' ' ' | cut -c1-300)"; }
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
[ -e .git/index.lock ] && { rm -f .git/index.lock; say warning "清掉上一步留下的 index.lock"; }
if [ -d .git/rebase-merge ] || [ -d .git/rebase-apply ]; then git rebase --quit; say warning "上一步的 rebase 沒做完"; fi
if ! git symbolic-ref -q HEAD >/dev/null; then git branch -f main HEAD && git symbolic-ref HEAD refs/heads/main; say warning "不在分支上，已接回 main"; fi
for p in "$@"; do
  err=$(git add -- "$p" 2>&1) || say error "git add $p 失敗：$err"
done
git diff --cached --quiet && exit 0
err=$(git commit -q -m "$msg" 2>&1) || { say error "git commit 失敗：$err"; exit 1; }
git stash -u -q 2>/dev/null || true  # 沒加進去的暫存檔先收起來，免得 pull --rebase 失敗
sh "$(dirname "$0")/sync-push.sh" "$tries" || { say error "推不上去（看 sync-push 的訊息）"; exit 1; }
