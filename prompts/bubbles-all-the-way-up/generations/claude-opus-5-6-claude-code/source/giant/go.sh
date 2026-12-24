#!/bin/bash
# one weather with its pictures.  bash giant/go.sh <name> [words for sim.py]      e.g. bash giant/go.sh b stages=2048:3.5,4096:2,8192:1
cd "${PLANCK:-.}"; n=$1; shift; export WHO=planck PYTHONPATH=lib
(gpu py/bin/python giant/sim.py name=${n}_caps mode=caps stages=${CAPS:-1024:3,2048:1.6} "$@" 2>&1 | grep -v Warning | sed "s/^/   poles /") &
gpu py/bin/python giant/sim.py name=$n "$@" 2>&1 | grep -v Warning; wait
LIGHT=1 gpu py/bin/python giant/view.py run=$n 2>&1 | grep -v Warning
