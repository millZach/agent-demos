#!/bin/bash
# test.sh PART FRAMES      on the farm: the same final pictures without and with bundle.so, one after the other on the same place of the same card; then compare.py
cd /root/work/wideopen || exit 2; P=$1; F=$2; N=${P}_${F%%,*}; O=out/bundletest/$N; rm -rf $O; mkdir -p $O logs/bundle; export WHO=wideopen P F N O
B='blender -b --factory-startup -t 12 --python-exit-code 3 --log cycles --log-level debug -P src/render.py -- $P $F --film --final'
gpu bash -c "BUNDLE_SAY=1 LD_PRELOAD=/root/work/wideopen/tools/bundle/bundle.so $B --out \$O/with > logs/bundle/\${N}_with.txt 2>&1; $B --out \$O/without > logs/bundle/\${N}_without.txt 2>&1"
for x in without with; do echo "$x: $(grep -h "^FRAME" logs/bundle/${N}_$x.txt | grep -oE "[0-9.]+ s," | tr "\n" " ")"; done; grep -h "^bundle\|rror" logs/bundle/${N}_with.txt | tail -4
py/bin/python tools/bundle/compare.py $O/without $O/with; echo "TEST DONE $(date +%H:%M:%S)"
