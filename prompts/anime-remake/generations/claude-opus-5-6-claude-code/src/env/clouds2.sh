#!/bin/bash
# clouds2.sh [regex] : clouds of clouds.txt one after the other
command -v gpu > /dev/null || gpu() { "$@"; }
cd /root/work/anime; export WHO=anime
grep -v '^#' env/clouds.txt | grep -E "${1:-.}" | while read l; do gpu bash env/one.sh $l </dev/null 2>&1 | grep -v waiting; done
echo ALLDONE
