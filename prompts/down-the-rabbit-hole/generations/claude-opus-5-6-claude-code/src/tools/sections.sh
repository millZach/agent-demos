#!/bin/bash
# sections.sh <film.blend> : cuts the film into sections in build/sec/<name>_<first>_<last>.blend, a few at a time
cd /root/work/alice; b=$1; n=$(basename $b .blend); mkdir -p build/sec; rm -f build/sec/${n}_*.blend
for s in ${SECS:-"0 275" "276 725" "726 959" "960 1199" "1200 1349" "1350 1619" "1620 1979" "1980 2159" "2160 2399"}; do set -- $s
  T=5 bin/bl src/film/section.py $b build/sec/${n}_$(printf %04d_%04d $1 $2).blend $1 $2 2>&1 | grep -E "SECTION|Error|error|Traceback" &
  while [ $(jobs -r | wc -l) -ge 5 ]; do sleep 0.3; done
done; wait; ls -la build/sec/${n}_*.blend
