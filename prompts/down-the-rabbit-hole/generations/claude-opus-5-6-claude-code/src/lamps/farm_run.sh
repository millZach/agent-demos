#!/bin/bash
# farm_run.sh [-b] <list>   detached: optional rebuild, then every picture of src/lamps/<list> in one Blender run
cd /root/work/alice
L=logs/lamps_run.log; rm -f $L
if [ "$1" = -b ]; then shift; T=10 bin/bl src/lamps/build.py 2>&1 | grep -E "BUILT|SAVED|rror|line " | cut -c1-220 >> $L; fi
[ -n "$1" ] && ${BL:-bin/bl} src/lamps/multi.py src/lamps/$1 2>&1 | grep --line-buffered -E "rror|WROTE" | grep --line-buffered -v HIPEW >> $L
echo DONE >> $L
