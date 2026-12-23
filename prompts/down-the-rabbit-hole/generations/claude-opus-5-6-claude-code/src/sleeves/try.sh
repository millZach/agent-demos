#!/bin/bash
# try.sh <action> <side> <tag> [PAR=..]   one trial simulation, own file names, does not touch the good ones. STOP=frames to simulate
cd /root/work/alice/cache/sleeves || exit 1; S=/root/work/alice/src/sleeves; a=$1; s=$2; t=$3; shift 3; mkdir -p t_$t; cp m_$a.npz t_$t/
SLV_C=$PWD/t_$t/ /root/tools/py/bin/python $S/prep.py $a $s "$@" && OMP_WAIT_POLICY=active OMP_NUM_THREADS=6 nice -n 10 ./sim t_$t/${a}_$s.bin t_$t/${a}_$s.f32 | tail -1
