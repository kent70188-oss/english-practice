#!/bin/sh
# 手機版的聽力音檔：轉成單聲道 48kbps（說話聲音很清楚，檔案小很多），已經轉過的跳過
for f in "$@"; do
  br=$(ffprobe -v error -show_entries format=bit_rate -of csv=p=0 "$f")
  [ "${br:-0}" -le 64000 ] && continue
  ffmpeg -v error -y -i "$f" -ac 1 -ar 24000 -b:a 48k "$f.tmp.mp3" && mv "$f.tmp.mp3" "$f"
done
