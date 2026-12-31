#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# tools/redraw.sh <dir> <from> <to> [shapes]   pictures of the late part anew, into another folder: shapes (if asked), drawing in turns on the card, finishing on the processor beside it. Then tools/swap.sh <dir> <from> <to> puts them in.
cd $FILM/projects/tdd-finale; unset SHOT FLY; export TDD=$FILM/projects/tdd-finale HOME=$FILM; d=$1; a=$2; b=$3; n=$(basename $d); mkdir -p $d; q() { grep -E "\[scene\]|\[run|rror|time is up|gave up|line [0-9]"; }; say() { echo "$(date +%H:%M:%S) $*"; }
if [ "${4:-}" = shapes ]; then w=$(( (b - a + 3) / 3 )); for i in 0 1 2; do x=$((a + i * w)); y=$((x + w - 1)); [ $y -gt $b ] && y=$b; CPU=1 tools/run.sh .venv/bin/python src/fin_shapes.py from=$x to=$y many=6 > logs/shapes_${n}_$i.log 2>&1 & sleep 1; done; wait; tail -qn 1 logs/shapes_${n}_?.log; say shapes; fi
rm -f $d/enough; for i in $(seq 0 $((${FIN:-9} - 1))); do DEV=cpu nice -n 8 .venv/bin/python src/fin_comp.py dir=$d keep=0 loop=1 slot=$i slots=${FIN:-9} > logs/fin_${n}_$i.log 2>&1 & done
for turn in $(seq 1 12); do NEED=${NEED:-11000} LIMIT=600 tools/run.sh blender -b --factory-startup --python-exit-code 1 --python src/fin_scene.py -- part=late dir=$d stop=530 from=$a to=$b 2>&1 | q | tee logs/draw_$n.txt | tail -n 3; grep -q "time is up\|gave up" logs/draw_$n.txt || break; sleep 12; done
touch $d/enough; say drawn; wait; say "$(ls $d | grep -c '^p_') pictures, all done"
