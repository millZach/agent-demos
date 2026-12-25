#!/bin/bash
# everything after the big meshes: fine ER of the hero, split, cuts for section and wall
cd /root/work/insideyou/film/spine; export PYTHONPATH=/root/work/insideyou/spine/pylib ROOM_FLOOR=40 WHO=insideyou; P=../../.venv/bin/python
$P build_long.py heroer > log/d.log 2>&1; room 3 $P cuts.py split > log/split.log 2>&1; $P cuts.py inst > log/inst.log 2>&1; room 3 $P cuts.py wall > log/wall.log 2>&1 & 
sleep 1; cd /root/work/insideyou/film/spine; while ! grep -q "done" log/d.log 2>/dev/null; do sleep 1; done; room 3 $P cuts.py sec > log/sec.log 2>&1; wait
