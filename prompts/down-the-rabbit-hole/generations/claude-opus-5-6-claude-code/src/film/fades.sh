#!/bin/bash
# fades.sh <film name> : special copies of the sections for the moments in which her hands or her dress appear or leave while they are out of the picture.
# In these copies their shadows fade in and out over about half a second (mend.py --fade, stretch.py), so no light jumps. drive.py takes them first with --over fade_<tag>.
# Needs build/<film>.blend and its sections in build/sec. Example: src/film/fades.sh film_t36   ->   build/sec/fade_t36_0378_0400.blend and five more
cd "${ALICE:-/root/work/alice}"; f=$1; t=fade_${f#film_}; S=build/sec; B="${BLENDER:-/root/blender-5.2.1-linux-x64/blender} -t 4 -b"; mkdir -p tmp
copy() { nice -n 5 $B -P src/film/mend.py -- $S/${f}_$1.blend $S/.fade_$1.blend --fade 2>&1 | grep 'SAVED\|Error'; }
one() { copy $1; for r in "${@:2}"; do ln -f $S/.fade_$1.blend $S/${t}_$r.blend; done; rm -f $S/.fade_$1.blend; }
one 0276_0725 0378_0400 0640_0668 0712_0725 & one 0726_0959 0726_0750 & one 1620_1979 1710_1770 &
( nice -n 5 $B -P src/film/stretch.py -- build/$f.blend tmp/stretch.blend 2>&1 | grep 'STRETCHED\|Error'      # both dresses at once for half a second at 1980, one fades out while the other fades in
  nice -n 5 $B -P src/film/section.py -- tmp/stretch.blend tmp/cross.blend 1980 2012 2>&1 | grep 'SAVED\|Error'
  nice -n 5 $B -P src/film/mend.py -- tmp/cross.blend $S/${t}_1980_2012.blend --fade 2>&1 | grep 'SAVED\|Error'; rm -f tmp/stretch.blend tmp/cross.blend ) & wait
ls -la $S/${t}_*.blend; echo FADES DONE
