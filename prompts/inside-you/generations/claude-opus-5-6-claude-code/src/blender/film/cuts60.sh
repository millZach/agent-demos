#!/bin/bash
# cuts for the final film: first the planes of every second picture (30 a second), then the ones between (60). bash cuts60.sh   Log: tmp/cuts60_*.log
cd /root/work/insideyou/film/spine; export PYTHONPATH=/root/work/insideyou/spine/pylib ROOM_FLOOR=30 WHO=insideyou OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=4; P=/root/work/insideyou/.venv/bin/python; L=/root/work/insideyou/tmp
times() { python3 -c "print(*[k/60 for k in range(int($1*60//2*2), int($2*60)+3, 2)] if $3==0 else [k/60 for k in range(int($1*60//2*2)+1, int($2*60)+3, 2)])"; }
for odd in 0 1; do
  room 3 $P cuts.py sec 60 $(times 5.35 6.55 $odd) > $L/cuts60_sec$odd.log 2>&1 &
  room 3 $P cuts.py wall 60 $(times 15.60 17.90 $odd) > $L/cuts60_wall$odd.log 2>&1 &
  [ $odd = 0 ] && F=30 || F=60; room 3 $P fusion.py surf $F > $L/cuts60_surf$odd.log 2>&1 &
  wait; echo "CUTS $odd DONE $(date -u +%H:%M:%S)" >> $L/cuts60.log
done
