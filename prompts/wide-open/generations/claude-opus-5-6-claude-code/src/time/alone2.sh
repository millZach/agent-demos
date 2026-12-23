#!/bin/bash
# [ROW=2660,2664,...,2740] bash time/alone2.sh <film frame> ...    like lead/alone.sh time, but only two jobs in all: every frame alone, and all in one run; then the comparison
cd /root/work/wideopen; o=out/alone/time_mine; rm -rf $o; l=$(echo "$@" | tr ' ' ,); A=(); B=(); i=0; for f in "$@"; do [ $((i++ % 2)) = 0 ] && A+=($f) || B+=($f); done; T0=$SECONDS
gpu bash time/ones.sh $o $l "${A[@]}" > logs/time_ones_a.txt 2>&1 & gpu bash time/ones.sh $o "${B[@]}" $ROW > logs/time_ones_b.txt 2>&1 & wait
grep -h -E 'rror|NOT REAL' logs/time_ones_?.txt; echo "alone against together"; py/bin/python time/cmp.py $o/one $o/all "$@"; echo "preview against now"; py/bin/python time/cmp.py out/rough2_done $o/one "$@"; [ -n "$ROW" ] && for d in out/rough2_done $o/all; do echo "row in $d"; py/bin/python lead/flash.py $d ${ROW%%,*} ${ROW##*,} 4; done; echo "$((SECONDS-T0)) s"
