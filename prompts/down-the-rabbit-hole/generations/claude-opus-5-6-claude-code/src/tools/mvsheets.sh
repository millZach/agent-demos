#!/bin/bash
# mvsheets.sh <dir> <glow> <name:first:last> ... : grades what is new and lays every 8th frame out
cd /root/work/alice; d=$1; g=$2; shift 2
for p in 0 1 2 3; do nice -n 10 cache/venv/bin/python src/film/grade.py $d $g ${d}g all --ext jpg --keep --part $p/4 >/dev/null 2>&1 & done; wait
for s in "$@"; do IFS=: read n a b <<< "$s"; F=""; for i in $(seq $a 8 $b); do F="$F ${d}g/$(printf %05d $i).jpg"; done; /root/tools/py/bin/python bin/sheet.py $d$n.jpg 8 320 $F | tail -n 1; done; ls -la $d?.jpg; cat $d/STATUS.txt
