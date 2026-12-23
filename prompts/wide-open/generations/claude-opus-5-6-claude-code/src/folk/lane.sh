#!/bin/bash
# folk/lane.sh who_kind[_by] ...    bakes several one after the other and builds their .blend (lift = child held by that person comes along)
cd /root/work/wideopen
for x in "$@"; do IFS=_ read who kind by <<< "$x"; case $x in lumi*) unset REUSE;; esac; exec 9>folk/cache/.lock_$who$kind; flock 9; T=${T:-4} bash folk/py bake.py $who $kind $by 2>&1 | grep -E "Error|error|SAVED|stretch|line " ; if [ -n "$by" ]; then mv folk/cache/${who}_${kind}.npz folk/cache/${who}_${kind}-$by.npz; mv look/folk/b_${who}_${kind}.jpg look/folk/b_${who}_${kind}-$by.jpg; else c=; [ $kind = lift ] && c=+lumi_held-$who; bash folk/bl fasset.py -- ${who}_$kind$c 2>&1 | grep -E "SAVED|Error"; fi; exec 9>&-; done
