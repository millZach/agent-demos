#!/bin/bash
# tools/crew.sh <folder> <fps> <workers> <pictures per run> "<from:to from:to ...>" [film.py options]
# Draws several parts in the order given: first every second picture of all parts (that is already the whole film at half the rate), then the ones between.
# Finished pictures are skipped and jobs are claimed in tmp/claim/<folder>, so several crews can work in one folder. A part waits while notes/HOLD_<its first picture> exists; the workers look again every 20 s.
# After every job a worker starts at the top of the list again. A job that failed 5 times is left out (logs/<folder>/<job>.try).
cd /work/crash; f=$1; r=$2; n=$3; c=$(($4 * 2)); R=$5; shift 5; C=tmp/claim/$f; mkdir -p $C logs/$f out/lead/$f; D=${DRAW:-tools/b src/film.py --}
I=($(python3 -c "
import math
P = [[math.ceil(float(x) * $r - 1e-6) for x in p.split(':')] for p in '$R'.split()]
print(*(f'{i}:{min(i + $c, b)}:{o}:{a}' for o in (0, 1) for a, b in P for i in range(a, b, $c)))"))
lack() { local k p; M=0; for ((k = $1; k < $2; k++)); do [ $((k % 2)) = $3 ] || continue; printf -v p "out/lead/$f/%05d.jpg" $k; [ -s "$p" ] || M=$((M + 1)); done; }
work() { local q i j o s g p left y; while :; do left=0; for q in ${I[@]}; do IFS=: read -r i j o s <<< "$q"; lack $i $j $o; [ $M = 0 ] && continue; y=0; [ -s logs/$f/$i.$o.try ] && read -r y < logs/$f/$i.$o.try; [ $y -ge 5 ] && continue
  left=1; [ -e notes/HOLD_$s ] && continue; g=$C/$i.$o; mkdir $g 2> /dev/null || { p=; [ -s $g/pid ] && read -r p < $g/pid; [ -n "$p" ] && [ ! -d /proc/$p ] && rm -rf $g && mkdir $g 2> /dev/null || continue; }; echo $BASHPID > $g/pid
  lack $i $j $o; [ $M = 0 ] || { WHO=crash-film $D --t0 $(python3 -c "print($i / $r)") --t1 $(python3 -c "print($j / $r)") --every 2 --first $o --fps $r --out out/lead/$f "$@" > logs/$f/$i.$o.log 2>&1; lack $i $j $o; [ $M = 0 ] || echo $((y + 1)) > logs/$f/$i.$o.try; }
  rm -rf $g; left=2; break; done; [ $left = 0 ] && break; [ $left = 1 ] && sleep 20; done; }
for ((w = 0; w < n; w++)); do work "$@" & sleep .3; done; wait; m=0; for q in ${I[@]}; do IFS=: read -r i j o s <<< "$q"; lack $i $j $o; m=$((m + M)); done
echo "$(date -u +%T) $f $R: $m pictures missing"; grep -l -E "rror|Killed" logs/$f/*.log 2> /dev/null | head; [ $m = 0 ]
