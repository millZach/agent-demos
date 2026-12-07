#!/usr/bin/env bash
# Join two comparison drawings into one image: one entry on top, one below, each labelled
# with its model name. Runs on the build host (ffmpeg and Liberation Sans are there).
#
# Usage: stack-drawings.sh <top.png> <top label> <bottom.png> <bottom label> <out.png>
# Each 16:9 entry is scaled to 1920x1080, so the joined image is 1920x2160 (16:18), inside
# X's 4096-pixel limit. The full-size entries stay as they are.
set -euo pipefail
[ $# -eq 5 ] || { sed -n '2,8p' "$0"; exit 2; }
top=$1 top_label=$2 bottom=$3 bottom_label=$4 out=$5

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '%s' "$top_label" > "$tmp/top.txt"
printf '%s' "$bottom_label" > "$tmp/bottom.txt"

font="fontfile='$(fc-match -f '%{file}' 'Liberation Sans:style=Bold')'"
label="$font:fontsize=40:fontcolor=white:expansion=none:x=28:y=26:box=1:boxcolor=0x2a2533@0.78:boxborderw=14"
panel="scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,setsar=1"
filter="[0:v]$panel,drawtext=textfile='$tmp/top.txt':$label[t];"
filter+="[1:v]$panel,drawtext=textfile='$tmp/bottom.txt':$label[b];"
filter+="[t][b]vstack=inputs=2[v]"

nice -n 10 ffmpeg -hide_banner -loglevel error -y -i "$top" -i "$bottom" \
  -filter_complex "$filter" -map '[v]' -frames:v 1 "$out"
ffprobe -v error -show_entries stream=width,height -of csv=p=0 "$out"
