#!/bin/bash
# soft/run.sh [raw folder name, default f] [grid mm, default 8]     rebuilds cache/butter and cache/rubber from parts/*.blend with one command (about 15 minutes of card time in five queued pieces)
cd /work/crash; export SOFT=/dev/shm/crash_soft/${1:-f}; DX=${2:-8}; SP=$(python3 -c "print($DX/2)"); L=logs/soft_run.log; : > $L
G="env LIGHT=1 WHO=crash-soft tools/gate gpu"; P=py/bin/python; set -e
nice -n 10 blender -b --factory-startup -P soft/export.py -- body mech cabin 2>&1 | grep parts >> $L
$G $P soft/conv.py raw 10 $SP >> $L 2>&1
$G $P soft/sim.py --stage butter --dx $DX >> $L 2>&1
$G bash -c "$P soft/foam.py && $P soft/sim.py --stage squash --dx $DX" >> $L 2>&1
if $P -c "import torch, sys; sys.exit(torch.version.cuda is None)"; then $G $P soft/post.py >> $L 2>&1
else for z in butter rubber; do nice -n 5 $P soft/post_par.py $z 32 4 >> $L 2>&1; done; fi          # torch without card support: shared between 32 processes, no card and no waiting, about 2 minutes
rm -f $SOFT/[AB].npz $SOFT/butter.npy $SOFT/squash.npy
tail -3 $L
