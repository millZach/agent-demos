#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# tools/shots.sh <dir> <early pictures or -> <late pictures or -> [more keys for the drawing]   single pictures in the full look, in turns; log in logs/<name of dir>.log
export TDD=$FILM/projects/tdd-finale HOME=$FILM; cd $TDD; d=$1; e=$2; l=$3; shift 3; mkdir -p $d; q() { grep -v -E "^Warp|^   |^Module|^Kernel|^Fra:|^Saved|^Time|^$|HIPEW|Deprecation|use_nodes|WARNING"; }
crop=$(echo "$@" | tr ' ' '\n' | grep -E '^crop=')
{ for p in early late; do k=$([ $p = early ] && echo $e || echo $l); [ "$k" = - ] && continue; NEED=${NEED:-11000} tools/run.sh blender -b --factory-startup --python-exit-code 1 --python src/fin_scene.py -- part=$p pick=$k dir=$d "$@" 2>&1 | q; done; NEED=4500 tools/run.sh .venv/bin/python src/fin_comp.py dir=$d $crop 2>&1 | q; echo "[shots] all done"; } > logs/$(basename $d).log 2>&1
