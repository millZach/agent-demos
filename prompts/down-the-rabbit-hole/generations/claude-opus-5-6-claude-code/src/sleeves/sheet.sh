#!/bin/bash
# sheet.sh <out name> <action> <side(s)> <frames> <tag> [shot options]   a quick picture of a trial
cd /root/work/alice; o=$1; a=$2; s=$3; f=$4; t=$5; shift 5; R=""; for x in R L; do case $s in *$x*) R="$R --raw$x cache/sleeves/t_$t/${a}_$x.f32";; esac; done
timeout 100 bin/blg src/sleeves/shot.py out/sleeves/$o.png --act $a --sides $s --frames $f $R "$@" 2>&1 | grep -E "SHOT|Error|line"
