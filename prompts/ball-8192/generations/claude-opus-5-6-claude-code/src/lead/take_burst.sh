#!/bin/bash
# take_burst.sh <burst run> <data set> : film data from a burst with the locked arm (drum c2): frames, guide that sinks early, camera, sound events, sketch data. About one minute, processor only.
cd /root/work/ball/lead; P=/root/tools/py/bin/python; R=$1; D=$2; C=../cache/$D; mkdir -p $C; rm -f $C/red.npy $C/rigid_sim.npz $C/cam_centre.npy
$P convert.py c2 $R $D | tail -1 | cut -c1-200; cp ../cache/t3/exposure.npy $C/exposure.npy; cp $C/rigid.npz $C/rigid_sim.npz; LAST=2384 $P slats_wide.py $D $D .36 .16 .18 .46 | head -1 | cut -c1-300; echo DATA
$P campath.py $D > ../cache/log/cam_$D.txt 2>&1; echo CAMERA; $P events.py $D c2 $R ../sound/events_$D.json > ../cache/log/events_$D.txt 2>&1; echo EVENTS; $P centre_path.py $D > ../cache/log/centre_$D.txt 2>&1 & $P slats_ghost.py $D $D > ../cache/log/ghost_$D.txt 2>&1 &
CUDA_VISIBLE_DEVICES= blender -b --factory-startup -t 8 --python-exit-code 3 -P gray/gray_export.py -- run=$D frames=2370:2372 out=/tmp/ball_gray crumbs=0 fine=.28 > ../cache/log/gray_$D.txt 2>&1; grep -E "GRAY (objects|written)|Error" ../cache/log/gray_$D.txt | cut -c1-80
$P -c "
import numpy as np
C = np.load('/root/work/ball/cache/$D/cam.npz'); np.concatenate([C['pos'], C['rot'], C['lens'][:, None]], 1).astype(np.float32).tofile('gray/data/cam.bin')"; wait; echo READY
