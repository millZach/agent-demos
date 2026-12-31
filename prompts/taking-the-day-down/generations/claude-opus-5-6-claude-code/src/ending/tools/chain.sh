#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# tools/chain.sh <log name> 'script.py args' 'script.py args' ...   jobs that need each other, one after the other, each in its own turn on the card; stops at the first that fails
export TDD=$FILM/projects/tdd-finale HOME=$FILM; cd $TDD; n=$1; shift; export NEED=${NEED:-4000}
export -a JOBS=("$@"); setsid nohup bash -c 'for j in "$@"; do echo "== $j"; tools/run.sh .venv/bin/python src/$j || { echo "[chain] stopped at: $j"; exit 1; }; done; echo "[chain] all done"' _ "$@" > logs/$n.log 2>&1 < /dev/null &
