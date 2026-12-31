#!/bin/bash
# clips.sh <dry|rough|show> <city|kitchen|moth|reef>   (on the machine) puts the wide pictures of a world where the next maker's laptop reads them
cd /root/worlds || exit 1
A="$1"; W="$2"; S="raw/$A/$W"; D="raw/$A/clips/$W"; mkdir -p "$D"
n=0; for f in "$S"/w*.exr; do [ -e "$f" ] || break; b=$(basename "$f"); ln -f "$f" "$D/f${b#w}"; n=$((n+1)); done
for f in cache/clips/*.exr; do b=$(basename "$f"); [ -e "raw/$A/clips/$b" ] || cp "$f" "raw/$A/clips/$b"; done        # stills for seconds that have no picture
echo "$n pictures of $W in $D, from $(ls $D | head -1) to $(ls $D | tail -1)"
