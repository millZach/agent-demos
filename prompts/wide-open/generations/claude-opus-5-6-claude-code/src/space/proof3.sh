#!/bin/bash
# What is left of proof.sh and proof2.sh: the early set, two runs that touch at 2210, and the look against the preview.   bash space/proof3.sh      two jobs at a time
cd /root/work/wideopen; export WHO=wideopen
AT=2 bash lead/alone.sh space 1742 1760 1800 1840 1900
for r in 2200-2210:2 2210-2220:2; do tools/b src/render.py -- space $r --film --out look/space/touch_${r%%-*} --res 640x360 --spp 16 --force > logs/alone/touch_${r%%-*}.log 2>&1 & done; wait
py/bin/python space/alone_look.py look/space/touch.jpg look/space/touch_2200 look/space/touch_2210 2210
bash space/proof2.sh "1766 1980 2016 2030 2032 2038 2046 2048 2056 2072 2098 2240"
