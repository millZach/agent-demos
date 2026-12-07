#!/usr/bin/env bash
# Join two comparison entries into one 1080x1350 video: one entry on top, one below,
# each labelled with its model name, the watermark on the seam. Runs on the build host.
#
# Usage: stack-compare.sh <top.mp4> <top label> <bottom.mp4> <bottom label> <out.mp4> \
#                         [watermark text, or ""] [sound: top|bottom|none, default top]
# Entries are rendered at 1080x676 (H.264 needs an even height); each is centre-cropped
# to 1080x675 so the stack is exactly 1080x1350.
# The shorter entry holds its last frame until the longer one ends.
set -euo pipefail
[ $# -ge 5 ] || { sed -n '2,10p' "$0"; exit 2; }
top=$1 top_label=$2 bottom=$3 bottom_label=$4 out=$5 mark=${6:-} sound=${7:-top}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '%s' "$top_label" > "$tmp/top.txt"
printf '%s' "$bottom_label" > "$tmp/bottom.txt"
printf '%s' "$mark" > "$tmp/mark.txt"

font="fontfile='$(fc-match -f '%{file}' 'Liberation Sans:style=Bold')'"
label="$font:fontsize=36:fontcolor=white:expansion=none:x=26:box=1:boxcolor=0x2a2533@0.78:boxborderw=14"
panel="scale=1080:675:force_original_aspect_ratio=increase,format=yuv444p,crop=1080:675,setsar=1,format=yuv444p"
filter="[0:v]$panel,drawtext=textfile='$tmp/top.txt':$label:y=22[t];"
filter+="[1:v]$panel,drawtext=textfile='$tmp/bottom.txt':$label:y=60[b];"
filter+="[t][b]vstack=inputs=2[s]"
if [ -n "$mark" ]; then
  filter+=";[s]drawtext=textfile='$tmp/mark.txt':$font:fontsize=34:fontcolor=white:expansion=none:x=(w-tw)/2:y=675-th/2:box=1:boxcolor=0x2a2533@0.78:boxborderw=12,format=yuv420p[v]"
else
  filter+=";[s]format=yuv420p[v]"
fi

case $sound in
  top) audio=(-map '0:a?' -c:a aac -b:a 192k) ;;
  bottom) audio=(-map '1:a?' -c:a aac -b:a 192k) ;;
  none) audio=(-an) ;;
  *) echo "FAILED: sound must be top, bottom or none"; exit 2 ;;
esac

nice -n 10 ffmpeg -hide_banner -loglevel error -y -i "$top" -i "$bottom" \
  -filter_complex "$filter" -map '[v]' "${audio[@]}" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -movflags +faststart "$out"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate:format=duration -of compact "$out"
