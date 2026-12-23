#!/bin/bash
# gradetry.sh <exr dir> <glow> <out dir> <frames,> <name=options> ... : the same frames with different haze settings, side by side work
cd /root/work/alice; d=$1; g=$2; o=$3; f=$4; shift 4
for v in "$@"; do for i in ${f//,/ }; do cache/venv/bin/python src/film/grade.py $d $g $o/${v%%=*} $i --ext jpg ${v#*=} >/dev/null 2>$o.err & done; done; wait; tail -n 2 $o.err
