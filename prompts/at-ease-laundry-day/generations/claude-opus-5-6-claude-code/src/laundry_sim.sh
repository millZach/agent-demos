#!/bin/bash
# laundry_sim.sh <folder> [pieces...]: the whole film for every piece, side by side on the processor
cd /work/atease; o=$1; shift; mkdir -p $o; [ $# = 0 ] && set -- sheet1 sheet2 sheet3 sheet4 sheet5 sheet7 shirt1 shirt2 shirt3 shirt4 shirt5 towel1 towel2 towel3 trousers1 trousers2 trousers3 apron pillow1 pillow2 small1 small2 blanket
for n in "$@"; do e=60; [ $n = sheet6 ] && e=15; [ $n = shirt4 ] && e=13; [ $n = sheet7 ] && e=10; WHO=atease room 2 nice -n 5 blender -b -t 4 --python-exit-code 1 -P src/laundry_move.py -- sim $n $o $e > $o/$n.log 2>&1 & done; wait; grep -ahE "MOVE|Traceback|Error:" $o/*.log > $o/done.txt
