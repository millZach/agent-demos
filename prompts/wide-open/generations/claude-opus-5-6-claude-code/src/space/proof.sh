#!/bin/bash
# pictures: does space depend on the other frames of its run? (lead/alone.sh for both stretches, then two runs that touch at 2210).   on the farm: bash space/proof.sh      two jobs at a time
cd /root/work/wideopen; [ -d look/space/alone_before ] || cp -a out/alone/space look/space/alone_before
AT=2 bash lead/alone.sh space 1760 1840 1920 2000 2080 2160 2240 2280
[ -d look/space/alone_mixed ] || cp -a out/alone/space look/space/alone_mixed
AT=2 bash lead/alone.sh space 2170 2200 2240 2262 2284
AT=2 bash lead/alone.sh space 1742 1760 1800 1840 1900
export WHO=wideopen; for r in 2200-2210:2 2210-2220:2; do tools/b src/render.py -- space $r --film --out look/space/touch_${r%%-*} --res 640x360 --spp 16 --force > logs/alone/touch_${r%%-*}.log 2>&1 & done; wait
py/bin/python space/alone_look.py look/space/touch.jpg look/space/touch_2200 look/space/touch_2210 2210
