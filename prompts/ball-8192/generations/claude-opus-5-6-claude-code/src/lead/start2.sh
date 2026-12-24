#!/bin/bash
# start2.sh [suffix] : from this folder to the finished film data t8 of the corrected film. Processor only, about 6 minutes. Finished steps are skipped, so it can be started again. (start.sh makes the data t5 of the first film.)
# Needs: this folder at /root/work/ball, Python with numpy, scipy and opencv at /root/tools/py/bin/python, a processor with AVX2 and FMA, and bin/ from build2.sh. With a suffix everything gets other names (d3x, p76x, H9x, t8x): a test that touches nothing.
# The programs give the same numbers bit for bit on every run; sums2.txt holds the check sums of the run in the film.
cd /root/work/ball/lead; P=/root/tools/py/bin/python; C=/root/work/ball/cache; L=$C/log; X=$1; D=d3$X; B=p76$X; H=H9$X; T=t8$X; mkdir -p $L; say(){ echo "$(date +%T) $*" | tee -a $L/start2$X.txt; }
grep -qw avx2 /proc/cpuinfo && grep -qw fma /proc/cpuinfo || { say "processor without AVX2 or FMA, stop"; exit 1; }
$P -c "import numpy, scipy, cv2" || { say "Python parts missing, stop"; exit 1; }
[ -s wall.txt ] && [ -s pieces.txt ] && [ -s room.txt ] || $P prep.py
# the drum: twelve doublings, every ball doubles in every round. From 35.9 s on the arm turns forward only
[ -s $C/$D/state.bin ] || { say "drum"; mkdir -p $C/$D; ./bin/sim2 $C/$D 40 table.txt 35.9 $(tail -1 chosen2_drum.txt) > $L/$D.txt 2>&1; }
[ -s $C/$B/stateB.bin ] || { say "pressing"; mkdir -p $C/$B; ./bin/burst2 $C/$D $C/$B end=39.80 trig=39.72 force=220 lock=1 W13=.76 > $L/$B.txt 2>&1; }
[ "$(ls $C/$H/balls 2>/dev/null | wc -l)" -ge 1300 ] || { say "burst"; mkdir -p $C/$H; ./bin/burst2 $C/$D $C/$H lock=1 end=62.02 trig=39.72 fast=.010 wall=.004 crack=.005 floor=.0055 rail=.005 wallM=3 pin0=30 pin1=200 part=.35 load=$C/$B force=315 hitV=11 clearP=.055 air=.030 stoolM=2.6 fricArm=15 span=.0024 quick=.0012 jit=.0003 > $C/$H/log.txt 2>&1; }
[ -s $C/$T/finished.txt ] && { say "ready"; exit 0; }
say "frames, the guide's slats, the counter"; mkdir -p $C/$T; rm -f $C/$T/red.npy $C/$T/rigid_sim.npz $C/$T/cam_centre.npy $C/$T/nudged.txt
$P convert.py $D $H $T > $L/convert_$T.txt 2>&1; $P -c "import numpy as np; np.save('$C/$T/exposure.npy', np.loadtxt('exposure2.txt'))"; cp $C/$T/rigid.npz $C/$T/rigid_sim.npz
LAST=2384 $P slats_wide.py $T $T .22 .07 .10 .30 > $L/slats_$T.txt 2>&1; $P wheels_run.py $T > $L/wheels_$T.txt 2>&1
say "camera"; $P campath.py $T > $L/cam_$T.txt 2>&1
say "balls the arm squeezed into each other are pushed apart by a few millimetres"; $P unpinch.py $T 1000 2340 > $L/unpinch_$T.txt 2>&1; SIG=1.0 LIM=.0014 $P unpinch.py $T 1000 2340 >> $L/unpinch_$T.txt 2>&1
say "count and list of sounds"; $P count_rounds.py $T $D | tail -3; $P events.py $T $D $H ../sound/events_$T.json > $L/events_$T.txt 2>&1
[ -z "$X" ] && { cp ../sound/events_$T.json ../sound/events.json; echo $T > CURRENT.txt; }
[ -s sums2.txt ] && (cd $C; sed "s#  d3/#  $D/#; s#  p76/#  $B/#; s#  H9/#  $H/#; s#  t8/#  $T/#" ../lead/sums2.txt | sha256sum -c --quiet) && say "same numbers as in the film" || say "NOT the same numbers as in the film (or no sums2.txt)"
date > $C/$T/finished.txt; say "ready: $(ls $C/$T/balls | grep -c '^[0-9]*.npy') frames"
