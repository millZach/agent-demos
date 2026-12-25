#!/bin/bash
# crease.sh <part> <distance>: bake folds, compress, put into the page
cd /root/work/insideyou; P=$1
/root/work/insideyou/lead/card.sh blender -b --factory-startup -t 8 --python-exit-code 3 -P lead/crease.py -- /root/done/insideyou/$P/$P.glb tmp/$P.crease.glb $2 > tmp/$P.crease.log 2>&1 < /dev/null && cd web && node pack.mjs ../tmp/$P.crease.glb dist/parts/$P/$P.glb >> ../tmp/$P.crease.log 2>&1; echo "ended $?" >> ../tmp/$P.crease.log
