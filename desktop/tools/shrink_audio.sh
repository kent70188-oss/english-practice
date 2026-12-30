#!/bin/sh
# 手機版的聽力音檔：轉成單聲道 32kbps（說話聲音夠清楚，檔案小很多；網站上限 1 GB），已經夠小的跳過
for f in "$@"; do
  br=$(ffprobe -v error -show_entries stream=bit_rate -of csv=p=0 "$f" | head -1)
  [ "${br:-0}" -le 33000 ] && continue
  ffmpeg -v error -y -i "$f" -map 0:a:0 -ac 1 -ar 24000 -b:a 32k -compression_level 0 "$f.tmp.mp3" && mv "$f.tmp.mp3" "$f"
done
