#!/bin/sh
# App 原始碼在私人倉庫 english-practice-src（2026-12-30 起）；這個公開倉庫只留加密後的網頁、資料、自動更新用的程式。
# 兩邊的檔案都放在同一個資料夾（desktop/、MAINTAINING.md），各自只管自己的，不會重複。
#   sh .github/src.sh setup        新環境第一次：把私人原始碼放進來（要先用 add_repo 加 english-practice-src）
#   sh .github/src.sh save "訊息"   存到私人倉庫（先合併別人的修改）；半成品也用這個存，不會上線
#   sh .github/src.sh check        有沒有還沒存的修改、有沒有原始碼跑到公開倉庫
#   sh .github/src.sh git <指令>    看紀錄用，例如 git log -3
R=$(cd "$(dirname "$0")/.." && pwd); cd "$R" || exit 1
G=$(git rev-parse --absolute-git-dir)/src; URL=${EP_SRC:-https://github.com/kent70188-oss/english-practice-src}
p() { git --git-dir="$G" --work-tree="$R" -c core.quotepath=off -c user.name=kent70188-oss -c user.email=kent70188-oss@users.noreply.github.com "$@"; }
# 該放私人倉庫的：desktop/ 底下和 MAINTAINING.md 裡，公開倉庫沒有的檔案
mine() {
  git -c core.quotepath=off ls-files desktop MAINTAINING.md | sort > "$G/pub.txt"
  { find desktop \( -name __pycache__ -o -name node_modules -o -name .pytest_cache -o -path desktop/renderer/media \) -prune -o \( -type f -o -type l \) -print; [ -e MAINTAINING.md ] && echo MAINTAINING.md; } \
    | grep -v '^desktop/tools/\(books_src\|orig_src\)/\|\.pyc$\|\.DS_Store$' | LC_ALL=C sort > "$G/all.txt"
  LC_ALL=C sort -o "$G/pub.txt" "$G/pub.txt"; LC_ALL=C comm -23 "$G/all.txt" "$G/pub.txt"
}
stage() { mine > "$G/mine.txt"; [ -s "$G/mine.txt" ] || { echo "✗ 找不到原始碼，先跑 sh .github/src.sh setup"; return 1; }; p add -f --pathspec-from-file="$G/mine.txt" && p add -u; }
leak() { # 公開倉庫不可以有名單以外的原始碼
  git -c core.quotepath=off ls-files desktop MAINTAINING.md | grep -v '^desktop/tools/\(books_src\|orig_src\)/' | grep -vxF -f .github/public-src.txt
  # 2026-12-30 清掉公開倉庫的舊紀錄（完整備份在私人倉庫 backup-20261230/ 分支）：舊的 clone 合併後再推，會把舊紀錄又帶回來
  git log --format='舊紀錄裡有原始碼（%h），不要推：先另外存好修改，再 git fetch origin main && git reset --hard origin/main' -1 HEAD -- MAINTAINING.md desktop/renderer/app.js desktop/tests app.js
}
case "$1" in
setup)
  if [ ! -d "$G" ]; then git clone -q --bare --single-branch --branch main "$URL" "$G" || { rm -rf "$G"; echo "✗ 連不到私人倉庫，先用 add_repo 加 kent70188-oss/english-practice-src"; exit 1; }
    p config core.bare false; p config remote.origin.fetch '+refs/heads/main:refs/remotes/origin/main'; fi
  p fetch -q origin main || exit 1
  # 本機已有、內容不同的檔案不蓋掉
  p read-tree HEAD; n=$(p diff --name-only --diff-filter=D | wc -l); p diff --name-only --diff-filter=D -z | xargs -0 -r git --git-dir="$G" --work-tree="$R" checkout -q --
  [ -z "$(p diff --name-only)" ] && p merge -q --ff-only origin/main
  echo "✓ 原始碼放好了（補回 $n 個檔案）"; p diff --name-only | sed 's/^/  本機改過、沒有動：/' ;;
save)
  [ -d "$G" ] || { echo "✗ 先跑 sh .github/src.sh setup"; exit 1; }
  l=$(leak); [ -n "$l" ] && { echo "✗ 這些原始碼會跑到公開倉庫，先 git rm --cached：$l"; exit 1; }
  stage || exit 1
  d=$(p diff --cached --name-only --diff-filter=D | wc -l); [ "$d" -gt 30 ] && [ -z "$EP_DEL" ] && { p reset -q; echo "✗ 一次少了 $d 個檔案，不像是故意的。補回來：sh .github/src.sh setup；真的要刪：前面加 EP_DEL=1"; exit 1; }
  p diff --cached --quiet || p commit -qm "${2:-存檔}" || exit 1
  for i in 1 2 3 4; do
    p fetch -q origin main || { sleep $((i * 2)); continue; }
    p merge -q --no-edit origin/main || { p diff --name-only --diff-filter=U; p merge --abort; echo "✗ 原始碼跟別的工作階段有衝突，已存在本機、還沒上傳"; exit 1; }
    p push -q origin HEAD:main && { echo "✓ 已存到私人倉庫 $(p rev-parse --short HEAD)"; exit 0; }; sleep $((i * 2))
  done; echo "✗ 傳不到私人倉庫"; exit 1 ;;
check)
  bad=0; l=$(leak); [ -n "$l" ] && { echo "✗ 公開倉庫裡有原始碼：$l"; bad=1; }
  [ -d "$G" ] || { echo "✗ 沒有私人原始碼，先跑 sh .github/src.sh setup"; exit 1; }
  stage || exit 1; c=$(p diff --cached --name-only); p reset -q; [ -n "$c" ] && { echo "✗ 還沒存到私人倉庫：$c"; bad=1; }
  [ "$(p rev-parse HEAD)" = "$(p ls-remote origin refs/heads/main | cut -f1)" ] || { echo "✗ 私人倉庫跟本機不是同一版，跑 sh .github/src.sh save"; bad=1; }
  [ $bad = 0 ] && echo "✓ 原始碼都存在私人倉庫，公開倉庫沒有"; exit $bad ;;
git) shift; p "$@" ;;
*) sed -n 2,9p "$0" ;;
esac
