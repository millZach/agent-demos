#!/bin/bash
# shoot.sh <film.blend> <out dir> <frames> [shoot.py options]: renders through the queue and starts again where it stopped if Blender dies
cd /root/work/alice; b=$1; o=$2; f=$3; shift 3
for try in 1 2 3 4 5 6; do
  T=${T:-12} bin/blg src/film/shoot.py $b $o $f --keep "$@"; c=$?
  [ $c = 0 ] && { echo "SHOOT DONE"; exit 0; }
  echo "SHOOT stopped with code $c, try $try"; sleep 3
done
exit 1
