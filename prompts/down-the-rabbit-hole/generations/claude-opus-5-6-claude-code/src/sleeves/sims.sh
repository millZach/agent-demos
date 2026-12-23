#!/bin/bash
# sims.sh "<action> <action>" [PAR=value ...]   prepares and simulates both sleeves of each action, one after the other, six threads, low priority
cd /root/work/alice/cache/sleeves || exit 1; S=/root/work/alice/src/sleeves; L=/root/work/alice/logs; acts="$1"; shift
[ sim -nt $S/sim.c ] || gcc -fopenmp -O3 -march=native -ffast-math $S/sim.c -lm -o sim || exit 1
for a in $acts; do for s in ${SIDES:-R L}; do
  ( nice -n 10 /root/tools/py/bin/python $S/prep.py $a $s "$@" && OMP_WAIT_POLICY=active OMP_NUM_THREADS=${TH:-6} nice -n 10 ./sim ${a}_$s.bin ${a}_$s.tmp.f32 && mv ${a}_$s.tmp.f32 ${a}_$s.f32 && mv ${a}_${s}_meta.tmp.npz ${a}_${s}_meta.npz && echo DONE ) > $L/sleeves_${a}_$s.log 2>&1
  echo "$a $s: $(tail -n 2 $L/sleeves_${a}_$s.log | tr '\n' ' ')"
done; done
