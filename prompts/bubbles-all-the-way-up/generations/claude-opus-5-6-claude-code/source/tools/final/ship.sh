#!/bin/bash
# Finished pictures of the ship without its cabin (28.4 to 33.9 s), for tools/night.py.   bash tools/final/ship.sh room <from s> <to s> <fps> <WxH> <folder of the film, from the project's root>
# From 28.4 to 30.6 s her window in the middle is drawn a second time with WINSPP (512) samples and laid into the picture (ship_win.py, ship_lay.py next to this file), otherwise its light shimmers.
# These pictures wait in <folder>/room_raw and come to <folder>/room only when they are complete: tools/night.py joins (and with keep=0 deletes) whatever lies in room.
# Again at any time: what is there stays. Pictures that exist already get their window too.   Ends with 4 when a window is missing (the picture is there all the same).
cd "${PLANCK:-.}"; H=$(realpath --relative-to=. "$(dirname "$0")"); o=$6/room; fps=$4; words="fps=$4 size=$5"; S=${SPP:+spp=$SPP}
read a b m < <(awk -v a=$2 -v b=$3 -v f=$4 'BEGIN {e = int(30.6 * f + .5); s = int(28.4 * f + .5); a = int(a * f + .5); b = int(b * f + .5); m = b < e ? b : e; if (m < a || a < s) m = a; print a, b, m}')          # pictures a to b-1, those before m with a window
sec() { awk -v x=$1 -v f=$fps 'BEGIN {printf "%.6f", x / f}'; }
r=0
if [ $m -gt $a ]; then
  mkdir -p $o ${o}_raw; for f in $(seq $a $((m - 1))); do n=$(printf %05d $f).exr; [ -f $o/$n ] && [ ! -f ${o}_raw/$n ] && ln -s $(realpath $o/$n) ${o}_raw/$n; done          # there already: not drawn again
  tools/b src/render.py -- ship $(sec $a) $(sec $m) $words out=${o}_raw layer=all $S || r=$?
  for f in $(seq $a $((m - 1))); do n=$(printf %05d $f).exr; [ -L ${o}_raw/$n ] && rm ${o}_raw/$n; done
  tools/b src/render.py -- $H/ship_win $(sec $a) $(sec $m) $words out=${o}_win layer=all spp=${WINSPP:-512} || r=$?
  lay() { nice -n 10 blender -b --factory-startup --python-use-system-env -t 4 -P $H/ship_lay.py -- "$@" | grep -v -E '^(Blender|$)'; return ${PIPESTATUS[0]}; }
  for f in $(seq $a $((m - 1))); do n=$(printf %05d $f).exr; [ -f ${o}_raw/$n ] && echo $f; done > ${o}_raw/new.$$
  if [ -s ${o}_raw/new.$$ ]; then lay ${o}_raw ${o}_win $o $a $((m - 1)) $fps || r=$?; fi
  [ $(wc -l < ${o}_raw/new.$$) -lt $((m - a)) ] && { lay $o ${o}_win $o $a $((m - 1)) $fps || r=$?; }          # those that were there before
  rm -f ${o}_raw/new.$$
fi
[ $b -gt $m ] && { tools/b src/render.py -- ship $(sec $m) $(sec $b) $words out=$o layer=all $S || r=$?; }
exit $r
