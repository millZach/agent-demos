#!/bin/bash
# evenup.sh <exr dir> <glow.npz> <graded dir> <stepmap list> <frames to grade again> : measures steps of light, writes the _even.npz beside the glow file and replaces the graded pictures it touches.
# The list must name every step of the film each time, for example 150:12,1982:5:1.6
cd /root/work/alice; e=$1; g=$2; o=$3; list=$4; fr=$5; V=cache/venv/bin/python; ev=${g%_glow.npz}_even.npz; t=$(mktemp -d tmp/evenup.XXXX); export NUMBA_CACHE_DIR=/root/work/alice/cache/numba OPENBLAS_NUM_THREADS=1
nice -n 8 $V bin/stepmap.py $e $t/x_even.npz $list | grep STEP || exit 1
mv $t/x_even.npz $ev; for i in 1 2 3 4; do nice -n 8 $V src/film/grade.py $e $g $t/g $fr --ext png --part $i/4 > $t/$i.log 2>&1 & done; wait
n=$(ls $t/g | grep -c png); mv -f $t/g/*.png $o/ && echo "replaced $n pictures"; rm -rf $t; echo EVENED
