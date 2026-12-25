#!/bin/bash
# everything of this scene from nothing, about 6 minutes plus waiting. bash all.sh [geom|place|cuts|em|crowd]   (start at this step)
cd /root/work/insideyou/film/branch; P=/root/work/insideyou/.venv/bin/python; export ROOM_FLOOR=40 WHO=insideyou; s=${1:-geom}; case $s in geom) n=1;; place) n=2;; cuts) n=3;; crowd) n=4;; em) n=5;; esac; set -e
# the molecules' fine shapes: $P fine.py; the micrograph's tone: blender -P tone.py (both once)
[ $n -le 1 ] && bash base.sh geom; [ $n = 2 ] && bash base.sh place
[ $n -le 3 ] && { rm -rf out/cut; room 2 $P cuts.py whole > tmp/c1.log 2>&1; room 4 $P cuts.py rest > tmp/c2.log 2>&1; room 4 $P skin.py > tmp/skin.log 2>&1; room 4 $P cuts.py moving 18.5 19.80 > tmp/c3.log 2>&1; }
[ $n -le 4 ] && room 2 $P crowd_b.py > tmp/crowd.log 2>&1; room 4 $P em_b.py > tmp/em.log 2>&1; echo ALL DONE >> tmp/em.log
