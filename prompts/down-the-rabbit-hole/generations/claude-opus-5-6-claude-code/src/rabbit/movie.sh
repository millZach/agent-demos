#!/bin/bash
# movie.sh <tag> [file] : moving tests. film window in three parts, chase pictures in two
cd /root/work/alice; export WHO=alice; t=$1; f=${2:-rabbit_test}
for r in 2236-2284 2285-2333 2334-2384; do bin/job rbt_m$r bin/blg src/rabbit/view.py film out/rabbit/$t $r --res 960x540 --spp 32 --file $f; done
LIGHT=1 bin/job rbt_mb bin/blg src/rabbit/view.py look out/rabbit/${t}_bk 2236-2360 --cam bk --res 400x400 --spp 16 --file $f --exp .8
LIGHT=1 bin/job rbt_ms bin/blg src/rabbit/view.py look out/rabbit/${t}_sd 2236-2360 --cam sd --res 400x400 --spp 16 --file $f --exp .8
