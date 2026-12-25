#!/bin/bash
# one picture: bash shot.sh <view> <samples> [w h]   cut, scene, card. Result tmp/<view>.png
cd /root/work/insideyou/mito; export WHO=insideyou ROOM_FLOOR=40; P=/root/work/insideyou/.venv/bin/python; V=$1; L=tmp/shot_$V.log; date > $L
$P plane.py out/g view_$V.json tmp/plane_$V.png >> $L 2>&1; room 1 $P cut.py out/m tmp/cut_$V view_$V.json >> $L 2>&1 && room 2 blender -b --factory-startup -t 8 -P scene.py -- view_$V.json 2>&1 | grep "SCENE\|Error\|error\|line" >> $L
rm -rf tmp/cut_$V; /root/work/insideyou/lead/card.sh blender -b tmp/$V.blend -P shoot.py -- /root/work/insideyou/mito/tmp/$V.png ${3:-1600} ${4:-1000} $2 2>&1 | grep "Saved\|rror" >> $L; rm -f tmp/$V.blend tmp/plane_$V*; date >> $L; echo SHOT >> $L
