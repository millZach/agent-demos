#!/bin/bash
# On the render machine: the three scores, side by side -> out/music_?.wav, logs out/log_?.txt
cd /work/crash/sound; export OMP_NUM_THREADS=2; for w in ${*:-A B C}; do (nice -n 10 ../py/bin/python music.py $w > out/log_$w.txt 2>&1 && nice -n 10 ../py/bin/python check_music.py $w >> out/log_$w.txt 2>&1; echo done >> out/log_$w.txt) & done; wait
