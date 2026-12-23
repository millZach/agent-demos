#!/bin/bash
# lead/around.sh <film.mp4> <out.jpg> <columns> <width> <frame> [<frame> ...]     the given frames of a finished film beside each other (laptop)
f=$1; o=$2; c=$3; w=$4; shift 4; n=$#; s=""; for x in "$@"; do s="$s+eq(n\,$x)"; done
a=$(printf "%s\n" "$@" | sort -n | head -1); b=$(printf "%s\n" "$@" | sort -n | tail -1); from=$(python -c "print(max(0,$a/60-1.0))")
s=""; for x in "$@"; do s="$s+lt(abs(t-$(python -c "print(round($x/60-$from,5))"))\,0.006)"; done
ffmpeg -v error -y -ss $from -i "$f" -t $(python -c "print(($b-$a)/60+1.2)") -vf "select='${s#+}',scale=$w:-1:flags=area,tile=${c}x$(( (n+c-1)/c ))" -frames:v 1 -q:v 3 "$o"
