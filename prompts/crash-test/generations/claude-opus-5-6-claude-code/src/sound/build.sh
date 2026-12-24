#!/bin/bash
# On the render machine, one command for everything: bash build.sh [fx]   music A B C, effects and mixes -> out/*.wav, checks in out/log_*.txt. "fx": only the effects and the mixes. The effect sounds must lie in astra/ (made with Astra 6.3 after astra/ORDER.md and ORDER2.md); hits.json is made new by hits.py when the collisions change
cd /work/crash/sound; export OMP_NUM_THREADS=2; P="nice -n 10 ../py/bin/python"; rm -f out/built out/log_*.txt; [ "$(ls astra/a*.wav 2> /dev/null | wc -l)" -ge 28 ] || { echo "the effect sounds are missing in astra/"; exit 1; }
[ -s index.json ] || bash setup.sh; [ -s steinway.json ] || bash get_piano.sh; [ -s hits.json ] || $P hits.py ''
[ "$1" = fx ] || bash play_all.sh & $P effects.py > out/log_fx.txt 2>&1 & wait
$P check_effects.py > out/log_check.txt 2>&1 & for w in A B C; do [ -s out/music_$w.wav ] && $P mix.py $w > out/log_mix$w.txt 2>&1 & done; wait; date > out/built
