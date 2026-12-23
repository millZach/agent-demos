#!/bin/bash
# on the farm, processor only: every film frame alone against all of them in one run, in numbers.   bash lead/pure.sh PART NAME "FRAMES WITH SPACES" [final]     AT=1 at a time (each run holds what a render of the part holds)
cd /root/work/wideopen; p=$1; o=out/pure/$p-$2; q=${4:-rough}; mkdir -p $o; run(){ CUDA_VISIBLE_DEVICES= nice -n 12 blender -b --factory-startup -t 2 --python-exit-code 3 -P lead/pure.py -- $p $1 all $o/$2.pkl $q > $o/$2.log 2>&1; }
run $(echo $3 | tr ' ' ,) all & for f in $3; do while [ $(jobs -rp | wc -l) -ge ${AT:-1} ]; do sleep .3; done; run $f $f & done; wait
py/bin/python space/pure_cmp.py $(for f in $3; do echo $o/$f.pkl; done | paste -sd,) $o/all.pkl
