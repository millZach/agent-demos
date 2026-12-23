#!/bin/bash
# spread.sh <film> <out dir> <step> <offset> <from> <to> : one frame every <step>, section after section, to see the whole film early at full quality (they are real final frames)
cd /root/work/alice; film=$1; o=$2; st=$3; off=$4; a=$5; b=$6
for s in $(ls build/sec/${film}_*.blend); do
  x=$(echo $s | sed 's/.*_\([0-9]*\)_\([0-9]*\)\.blend/\1 \2/'); set -- $x; p=$((10#$1)); q=$((10#$2)); L=''
  for f in $(seq $p $q); do [ $f -ge $a ] && [ $f -le $b ] && [ $(( (f - off) % st )) = 0 ] && [ ! -s $o/$(printf %05d $f).exr ] && L="$L,$f"; done
  [ -n "$L" ] && { echo "$s ${L#,}"; bin/shoot.sh $s $o ${L#,} --res 2560x1440 --spp 192 --thr 0.015; }
done; echo SPREAD DONE
