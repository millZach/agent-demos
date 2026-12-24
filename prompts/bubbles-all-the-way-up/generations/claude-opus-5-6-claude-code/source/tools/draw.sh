#!/bin/bash
# Draws a stretch of a place in several pieces at once and waits.   tools/draw.sh <place> <from s> <to s> <pieces> [the usual words of src/render.py]
# Finished frames stay, so a broken run is simply started again. HOW=cpu in front: without the cards (plain sketches are quick enough there, about 10 threads a piece, 2 pieces at once are fair)
cd "${PLANCK:-.}"; p=$1; a=$2; b=$3; n=$4; shift 4; l=/tmp/planck_draw_${p//\//_}_$$; r=0
for i in $(seq $n); do tools/b $HOW src/render.py -- $p $a $b piece=$i/$n "$@" > $l.$i 2>&1 & sleep 1; done
for j in $(jobs -p); do wait $j || r=1; done
grep -h -E "Error|error|Traceback|NOT THERE" $l.* | sort | uniq -c | head -12; grep -h FRAME $l.* | awk '{s+=$5; n++} END {if (n) printf "%d frames, %.1f s each\n", n, s/n; else print "no new frames"}'; [ $r = 1 ] && tail -n 12 $l.*; rm -f $l.*; exit $r
