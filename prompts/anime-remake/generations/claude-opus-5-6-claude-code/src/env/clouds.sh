#!/bin/bash
# clouds.sh [regex]: light pictures + brush + paint for the clouds of clouds.txt, one after the other
command -v gpu > /dev/null || gpu() { "$@"; }
cd /root/work/anime; export WHO=anime
B="blender -b --factory-startup -t 8 --python-exit-code 3"
grep -v '^#' env/clouds.txt | grep -E "${1:-.}" | while read n sh az el w px spp fl far; do
  if [ -z "$NOSHOT" ]; then
  [ -f tmp/env/cl/$sh.npy ] && [ tmp/env/cl/$sh.npy -nt env/cloudgen.py ] || gpu python3 env/cloudgen.py $sh </dev/null 2>&1 | tail -1
  gpu $B -P env/cloudshot.py -- $n $sh $az $el $w $px $spp $fl </dev/null 2>&1 | grep -E 'RENDER|stats|Error|error'
  $B -P env/kuwa.py -- 4,10 $n </dev/null 2>&1 | grep -E 'Error' ; fi
  nice python3 env/paint.py $n:$far </dev/null 2>&1 | tail -1
done
echo ALLDONE
