#!/usr/bin/env bash
# From the land to the meshes of one still.  SHOT=band tools/make.sh "steps" [q]     steps: sites:peak  cover  rocks  rocks_peak  village  silk  prep  check
export RAIN=.12,3.0,.08 SHOT=${SHOT:-ridge}; P=.venv/bin/python; t=$SECONDS; quiet() { grep -v -E "^Warp|^   |^Module|^Kernel"; }
for s in $1; do case $s in
  sites:*) $P src/sites.py ${s#sites:} 2>&1 | quiet ;;
  cover) $P src/cover.py 2>&1 | quiet ;;
  rocks) $P src/rocks.py cell=.5 2>&1 | quiet ;;
  rocks_*) $P src/rocks.py cell=.5 lev=${s#rocks_} 2>&1 | quiet ;;
  crag) $P src/crag.py 2>&1 | quiet ;;
  village) $P src/village.py 2>&1 | quiet ;;
  silk) if [ $SHOT = ridge ]; then $P src/silk.py size=2048 tag=_t 2>&1 | grep -E "2048|lowest|rror|line "; else $P src/silks.py 2>&1 | quiet; fi ;;
  water) $P src/water.py 2>&1 | quiet ;;
  prep) $P src/prep.py q=${2:-1} 2>&1 | quiet ;;
  check) $P src/check.py 2>&1 | quiet ;;
esac; echo "[$s] $((SECONDS-t)) s"; done
