#!/bin/bash
# part.sh <part> <fold distance>: takes a finished part, bakes its folds, builds the page and looks at it in a browser
cd /root/work/insideyou/web; L=../tmp/part_$1.log
{ ../.venv/bin/python take.py $1 && node closed.mjs /root/done/insideyou/$1/$1.glb && bash ../lead/crease.sh $1 $2 && grep -E "leftover|ended" ../tmp/$1.crease.log; [ $1 = spine ] && bash spine.sh | grep -v leftover; node closed.mjs dist/parts/$1/$1.glb; bash build.sh > /dev/null; ls -la dist/parts/$1/$1.glb; flock ../tmp/card.lock env WHO=insideyou timeout 60 gpu-browser node look.mjs dist ../tmp/shots $1 webgl 1600 1000 views,micro; echo "ended $?"; } > $L 2>&1 < /dev/null
