#!/bin/bash
# start.sh : on a new machine, from this folder to the finished film data t5. Processor only, about 6 minutes. Finished steps are skipped, so it can be started again.
# Needs: this folder at /root/work/ball, Python with numpy, scipy and opencv at /root/tools/py/bin/python, a processor with AVX2 and FMA, and bin/ from freeze.sh.
# The programs gave the same numbers bit for bit on every run; sums.txt holds the check sums of the run in the film.
cd /root/work/ball/lead; P=/root/tools/py/bin/python; C=../cache; L=$C/log; D=t5; mkdir -p $L; chmod +x bin/*; say(){ echo "$(date +%T) $*" | tee -a $L/start.txt; }
grep -qw avx2 /proc/cpuinfo && grep -qw fma /proc/cpuinfo || { say "processor without AVX2 or FMA, stop"; exit 1; }
$P -c "import numpy, scipy, cv2" || { say "Python parts missing, stop"; exit 1; }
. ./chosen.txt   # RUN=<name of the burst run>  BURST="<its settings>"
G="lock=1 end=62.02 trig=39.72 fast=.010 wall=.004 crack=.005 floor=.0055 rail=.005 wallM=3 pin0=30 pin1=200 part=.35 load=$C/base2"
[ -s wall.txt ] && [ -s pieces.txt ] && [ -s room.txt ] || $P prep.py
# 35.9: from this second on the arm's worm gear lets it turn forward only, whatever the balls do
[ -s $C/c2/state.bin ] || { say "drum, about 1 minute"; mkdir -p $C/c2; ./bin/sim_lock $C/c2 41 table.txt 35.9 > $L/c2.txt 2>&1; }
[ -s $C/base2/stateB.bin ] || { say "pressing"; mkdir -p $C/base2; ./bin/burst_lock $C/c2 $C/base2 end=39.80 trig=39.72 force=220 lock=1 > $L/base2.txt 2>&1; }
[ "$(ls $C/$RUN/balls 2>/dev/null | wc -l)" = "$FRAMES" ] || { say "burst, about 3 minutes"; mkdir -p $C/$RUN; ./bin/burst_lock $C/c2 $C/$RUN $G $BURST > $C/$RUN/log.txt 2>&1; }
(cd $C && sha256sum -c ../lead/sums.txt --quiet) && say "same numbers as in the film" || say "NOT the same numbers as in the film: look at the ending (endlook.py $RUN), near_cam.py and near_flash.py, and make the sound again"
[ -s $C/$D/finished.txt ] && { say "ready"; exit 0; }
say "frames, the guide's slats, camera"; mkdir -p $C/$D; rm -f $C/$D/red.npy $C/$D/rigid_sim.npz
$P convert.py c2 $RUN $D > $L/convert.txt 2>&1; cp $C/$D/rigid.npz $C/$D/rigid_sim.npz; LAST=2384 $P slats_wide.py $D $D .36 .16 .18 .46 > $L/slats.txt 2>&1; $P campath.py $D > $L/cam.txt 2>&1
$P -c "import numpy as np; np.save('$C/$D/exposure.npy', np.loadtxt('exposure.txt'))"          # brightness over time, measured with meter_log.py and exposure.py
say "touches after the simulation (each script says what and why)"; $P first_split.py $D; $P nudge_balls.py $D; $P wedge.py $D; $P stud.py $D; $P rise.py $D d
$P centre_path.py $D > $L/centre.txt 2>&1; $P events.py $D c2 $RUN ../sound/events.json > $L/events.txt 2>&1; echo $D > CURRENT.txt; date > $C/$D/finished.txt; say "ready: $(ls $C/$D/balls | grep -c '^[0-9]*.npy') frames"
