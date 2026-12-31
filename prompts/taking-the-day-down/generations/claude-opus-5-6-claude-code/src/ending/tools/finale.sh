#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# tools/finale.sh "<keys>" [dir]     all pictures of the ending, turn after turn on the shared card, until all wanted ones are there. keys: from= to= every= spp= ...   log: logs/finale.log
export TDD=$FILM/projects/tdd-finale HOME=$FILM; cd $TDD; d=${2:-out/finale}; mkdir -p $d; q() { grep -v -E "^Warp|^   |^Module|^Kernel|^Fra:|Saved|^Time|^$|HIPEW|Deprecation|use_nodes|WARNING|^Blender"; }
for p in ${PARTS:-early late}; do for turn in $(seq 1 40); do
  NEED=${NEED:-11000} LIMIT=600 tools/run.sh blender -b --factory-startup --python-exit-code 1 --python src/fin_scene.py -- part=$p dir=$d stop=470 $1 2>&1 | q | tee logs/turn_$p.txt
  NEED=4500 tools/run.sh .venv/bin/python src/fin_comp.py dir=$d keep=${KEEP:-0} 2>&1 | q
  grep -q "time is up\|gave up" logs/turn_$p.txt || break
done; done
echo "[finale] all done: $(ls $d | grep -c '^p_') pictures"
