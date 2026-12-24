#!/bin/bash
# everything again with one command:  bash steel/build.sh <new run name>      (the frozen film version v3 was made with exactly these options)
# parts/*.blend -> in_real.pkl -> sim_real -> solver (raw files in /dev/shm/crash_steel, 1.2 GB, deleted at the end) -> cache_final/steel_<run>/
# The film's link stays where it is. To use the new one: ln -s $PWD/cache_final/steel_<run> cache/steel.new && mv -T cache/steel.new cache/steel
cd /work/crash; r=${1:?run name}; set -e
[ -e cache_final/steel_$r ] && { echo "cache_final/steel_$r exists, take another name"; exit 1; }
nice blender -b --factory-startup -t 4 -P steel/convert.py | grep "parts;"
(cd steel; nice -n 10 ../py/bin/python prep.py real)
WHO=crash-steel LIGHT=1 tools/gate gpu bash steel/go.sh $r real Mh=.75 hh=1.4 || true          # its last filter returns 1 when there is nothing to complain about
[ -s /dev/shm/crash_steel/raw_$r/x.npy ] || { echo 'the solver left no result'; exit 1; }
nice -n 10 py/bin/python steel/post.py $r real nolink
rm -rf /dev/shm/crash_steel/raw_$r cache/steel_raw/raw_$r; nice py/bin/python steel/verify.py $r
WHO=crash-steel LIGHT=1 tools/gate gpu bash -c "cd steel; ../py/bin/python quick.py final:$r - f_$r 2,3.5,5,6.5,8,10 low+near+top 640x360 3; ../py/bin/python quick.py final:$r - clip_$r 1.5:10.5:270 low 640x360 0 9" || true
