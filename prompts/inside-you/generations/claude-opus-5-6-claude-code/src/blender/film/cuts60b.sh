#!/bin/bash
# the slices of the mitochondrion for 60 pictures a second, then the check of their cut faces
cd /root/work/insideyou/film/branch; export ROOM_FLOOR=25 WHO=insideyou OPENBLAS_NUM_THREADS=2; P=/root/work/insideyou/.venv/bin/python; L=/root/work/insideyou/tmp
room 4 $P cuts.py moving 18.25 19.80 60 > $L/cuts60_slice.log 2>&1; room 2 $P repair.py > $L/cuts60_repair.log 2>&1; echo "SLICES DONE $(date -u +%H:%M:%S)" >> $L/cuts60.log
