#!/bin/bash
# after.sh : everything of the monk that has to follow a new bake (cloth, under-robe tucked in, then beads and beard laid on it). Processor only.
mkdir -p /root/work/anime/tmp/master; cd /root/work/anime/master && exec 9>/root/work/anime/tmp/master/after.lock && flock 9
nice -n 15 python3 cloth.py | grep -E "rror|solved|done" && nice -n 15 python3 tuck.py | grep -E "rror|written|left alone" && nice -n 15 python3 chains.py
