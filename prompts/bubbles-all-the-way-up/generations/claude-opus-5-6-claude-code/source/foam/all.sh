#!/bin/bash
# Everything the place foam needs, from nothing (needs out/foam_d.npz: bash lead/all.sh). Processor only.   bash foam/all.sh      Finished parts stay: delete a file in out/foam/ and it is made again. FPS=60 for finer steps in time
cd "$(dirname "$0")/.."; export NUMBA_NUM_THREADS=${NUMBA_NUM_THREADS:-10} OMP_NUM_THREADS=10 OPENBLAS_NUM_THREADS=8 PYTHONPATH=lib:src:foam NUMBA_CACHE_DIR=$PWD/out/foam/cache; py="nice -n 10 py/bin/python -u"; o=out/foam; fps=${FPS:-30}; mkdir -p $o/moves $o/cache; s=$(date +%s)
if [ ! -f $o/net.npz ] || [ ! -f $o/sim.npz ]; then rm -f $o/moves/*.npy $o/water_m.npz; $py foam/build.py && $py foam/sim.py rest || exit 1; rm -f $o/net0.npz $o/rest.npz; fi                     # the net with every wall that ever exists, and all of it at rest
if [ $(ls $o/moves | wc -l) -lt $((fps == 30 ? 381 : 87 * fps / 10)) ]; then rm -f $o/moves/*.npy; $py foam/sim.py run 53 61.7 fps=$fps fine=1 & a=$!; fi                                                                    # its movement
if [ ! -f $o/water_m.npz ]; then { $py foam/wetnet.py && $py foam/wetgeo_few.py m .6 .11 -23,17,-2.9,11,-12,14.5 2 1.0 && $py foam/rims.py m && rm -f out/foam_m.npz out/wet_m.npz; } & b=$!; fi   # the water in its seams
r=0; [ -n "$a" ] && { wait $a || r=1; }; [ -n "$b" ] && { wait $b || r=1; }
[ $r = 0 ] && [ ! -f $o/line.npz ] && { $py foam/lines.py || r=1; }                                                                                # how far every point lies from the next seam, for the look from far away
echo "foam: $(ls $o/moves | wc -l) moves, $(du -sm $o | cut -f1) MB, $(($(date +%s) - s)) s, $([ $r = 0 ] && echo done || echo BROKEN)"; exit $r
