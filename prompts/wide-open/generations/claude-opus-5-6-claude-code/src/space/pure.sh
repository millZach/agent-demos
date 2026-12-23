#!/bin/bash
# on the farm, processor only: every film frame alone against all of them in one run, in numbers.   bash space/pure.sh FOLDER "FRAMES WITH SPACES" [final]     two at a time
cd /root/work/wideopen; o=out/space_pure/$1; q=${3:-rough}; mkdir -p $o; run(){ CUDA_VISIBLE_DEVICES= nice -n 12 blender -b --factory-startup -t 2 --python-exit-code 3 -P space/pure.py -- $1 all $o/$2.pkl $q > $o/$2.log 2>&1; }
run $(echo $2 | tr ' ' ,) all & for f in $2; do while [ $(jobs -rp | wc -l) -ge 2 ]; do sleep .3; done; run $f $f & done; wait
py/bin/python space/pure_cmp.py $(for f in $2; do echo $o/$f.pkl; done | paste -sd,) $o/all.pkl
