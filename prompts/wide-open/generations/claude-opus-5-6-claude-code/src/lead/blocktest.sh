#!/bin/bash
# blocktest.sh      on the farm: `room` with fixed blocks (room/scene.py BLOCKS). 1. does every block look as in the rough film Zach has seen? 2. can the borders between two blocks be seen (the first picture of a block, once with its own things and once with those of the block before)?
cd /root/work/wideopen; o=out/blocktest; mkdir -p $o/own $o/before logs/blocktest; export WHO=wideopen PYTHONUNBUFFERED=1; AT=${AT:-3}
r(){ tools/b src/render.py -- room $1 --film --out $2 --res 640x360 --spp 16 --force > logs/blocktest/$3.log 2>&1; }
w(){ while [ $(jobs -rp | wc -l) -ge $AT ]; do sleep .5; done; }
OWN="0,12,24,40,56,66,78,88 90,120,150,178,200,230,260,290,320,334 336,360,390,416,418,450,500,540,580,600,620,660,700,740,780,816 820,850,880,910,950,980,992 994,1030,1070,1110,1150,1190,1230,1274 1276,1290,1318 1320,1350,1380,1420,1460,1500,1560,1620,1680,1740 5578,5600,5640,5680,5720,5760,5800,5840,5880,5916 5918,5950,6000,6040,6060,6080,6110 6112,6140,6180,6220,6260,6300,6340,6366,6400,6440"
BEFORE="90:0,89 336:90,335 819:336,818 994:819,993 1276:994,1275 1320:1276,1319 5918:3474,3815 6112:3816,4009"
[ "$1" = borders ] || for x in $OWN; do w; r $x $o/own own-${x%%,*} & done
[ "$1" = blocks ] || { for x in $BEFORE; do w; BLOCK=${x##*:} r ${x%%:*} $o/before before-${x%%:*} & done; w; r 819 $o/own own-819 & }
wait; nice -n 10 py/bin/python lead/blockcmp.py | tee logs/blocktest.txt; echo DONE >> logs/blocktest.txt
