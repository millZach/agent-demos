#!/bin/bash
# motion.sh <folder> <step> <w> <h> <samples> [from to]: the scene in motion, on the processors
cd /root/work/insideyou; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 ROOM_FLOOR=40 WHO=insideyou
room 4 blender -b --factory-startup -t 8 --python-exit-code 3 -P film/membrane/cpu.py -- membrane ${6:-10.2} ${7:-14.6} $2 $3 $4 $5 film/membrane/$1 2>&1 | grep -E "rror|BUILT|PICTURE|wait|File" > film/membrane/$1.log
