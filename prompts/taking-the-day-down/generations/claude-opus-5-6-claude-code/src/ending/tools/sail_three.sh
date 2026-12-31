#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# tools/sail_three.sh "<name> [keys]" "<name> [keys]" ...   several tries of the scrap at the same time in one short turn on the card (each as in sail_try.sh). Strips in out/roll/<name>_strip.jpg
cd $FILM/projects/tdd-finale; export TDD=$FILM/projects/tdd-finale HOME=$FILM SAIL=1; unset SHOT FLY
if [ "$1" != inside ]; then NEED=${NEED:-5000} LIMIT=420 tools/run.sh bash tools/sail_three.sh inside "$@" 2>&1 | grep -v -E "^Warp|^   |^Module|^Kernel|^$"; echo "sail_three all done"; exit; fi; shift
for a in "$@"; do set -- $a; n=$1; shift; ( LINES_=2 bash tools/sail_try.sh $n inside "$@" 2>&1 | sed "s/^/$n: /" ) & sleep 1; done; wait
