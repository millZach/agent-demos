#!/bin/bash
# people/make.sh phase seat ...      everything for these people: head, hair, clothes, bare skin, asset. SKIP="head hair cloth" leaves steps out.
# Two people at a time, two threads each: four threads in all.
cd /root/work/wideopen; export PYTHONPATH=people OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SKIP; export ph=$1; shift
[ people/tex/skirt.png -nt people/patterns.py ] || py/bin/python people/patterns.py
one(){ k=$1; case "$SKIP" in *head*) ;; *) py/bin/python people/kithead.py $k || exit 1;; esac
  case "$SKIP" in *hair*) ;; *) py/bin/python people/hairtest.py $k || exit 1;; esac
  case "$SKIP" in *cloth*) ;; *) py/bin/python people/wardrobe.py $k $ph || exit 1;; esac
  py/bin/python people/skins.py $k $ph && case $k$ph in 3late|9late|5late|5sit) py/bin/python people/trim.py $k $ph;; esac && blender -b --factory-startup -t 2 --python-exit-code 3 -P people/asset.py -- $k $ph 2>&1 | grep -E "SAVED|Error|rror:|File .*people"; }
export -f one; echo "$@" | tr ' ' '\n' | xargs -P 2 -I{} bash -c 'one {}'
