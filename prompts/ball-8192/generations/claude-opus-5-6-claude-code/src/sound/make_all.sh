#!/bin/bash
# everything from the events table to the finished mixes: bash make_all.sh [A B C]   One step after the other, so that it stays under 3 GB.
cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=2; P="nice -n 10 /root/tools/py/bin/python"; K=${@:-A B C}; mkdir -p tmp out stems
$P fx.py > tmp/fx.log 2>&1 || { tail -5 tmp/fx.log; exit 1; }; tail -n 6 tmp/fx.log
for k in $K; do $P music.py $k > tmp/m$k.log 2>&1 || { tail -5 tmp/m$k.log; exit 1; }; tail -n 1 tmp/m$k.log; done
$P mix.py effects - > tmp/xfx.log 2>&1 & n=1; for k in $K; do $P mix.py $k > tmp/x$k.log 2>&1 & n=$((n+1)); [ $((n%2)) = 0 ] && wait; done; wait; cat tmp/xfx.log; for k in $K; do cat tmp/x$k.log; done
for k in $K; do ffmpeg -v error -y -i out/mix_$k.wav -c:a aac -b:a 224k out/listen_$k.m4a; done; echo ALLDONE
