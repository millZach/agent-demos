#!/bin/bash
# bursts_lock.sh "<name> <params>" ... : burst runs side by side with the locked arm (worm gear), from drum c2 and pressing phase base2, frozen camera route (route.txt)
cd /root/work/ball/lead; C="lock=1 end=62.02 trig=39.72 fast=.010 wall=.004 crack=.005 floor=.0055 rail=.005 wallM=3 pin0=30 pin1=200 part=.35 load=/root/work/ball/cache/base2"
for a in "$@"; do set -- $a; mkdir -p ../cache/$1; nice -n 10 ./bin/burst_lock ../cache/c2 ../cache/$1 $C "${@:2}" > ../cache/$1/log.txt 2>&1 & done; wait; echo BURSTS DONE
