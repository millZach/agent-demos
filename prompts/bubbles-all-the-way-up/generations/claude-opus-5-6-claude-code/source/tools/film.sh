#!/bin/bash
# Joins everything that is drawn and makes a video.   bash tools/film.sh <folder in out/> <fps> [from s] [to s] [more words for tools/join.py]      -> out/<folder>/film.mp4
cd "${PLANCK:-.}"; d=$1; fps=$2; a=${3:-0}; b=${4:-57.6}; [ $# -ge 4 ] && shift 4 || set --; n=${PIECES:-10}
low=; [ "$(nice)" -lt 10 ] && low="nice -n 10"
for i in $(seq $n); do $low blender -b --factory-startup --python-use-system-env -t 2 -P tools/join.py -- $a $b fps=$fps root=out/$d out=out/$d/film piece=$i/$n "$@" 2>&1 | grep -E "JOINED|MISSING|NOTHING|Error|error" & done | sort | uniq -c | sort -rn | head -30
s=$(python3 -c "print(round($a*$fps))"); k=$(python3 -c "print(round($b*$fps)-round($a*$fps))")
ffmpeg -y -v error -framerate $fps -start_number $s -i out/$d/film/%05d.jpg -frames:v $k -c:v libx264 -crf ${CRF:-17} -preset medium -pix_fmt yuv420p -movflags +faststart out/$d/film.mp4 && ls -la out/$d/film.mp4
