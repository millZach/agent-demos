#!/bin/bash
# measures the planet's light at the hand-over again and writes field/planet.json (my balls and the sheet under them then shine like it). After every change of the planet's place, colours, clouds or light between 15.0 and 15.5 s: bash field/match.sh      four short pieces in one place on a card, about 2 minutes. Afterwards draw 14.3 to 15.5 s again
cd "${PLANCK:-.}"; export PLANCK=$PWD PYTHONPATH=$PWD/src WHO=planck; [ -n "$IN" ] || IN=1 exec gpu bash field/match.sh
d() { o=out/field/t/$1; rm -rf $o; shift; w=$1; shift; blender -b --factory-startup --python-use-system-env -t 12 --python-exit-code 3 -P src/render.py -- $w "$@" fps=30 size=960x540 spp=24 out=$o 2>&1 | grep -E "rror"; }
d mp room 15.0 15.31 every=3; d mb field 15.0 15.31 every=3 only=sheet raw=1 through=0; d mt field 15.0 15.01 raw=0 through=0; d mf field 15.0 15.01 through=0
tools/b cpu field/try/match.py -- mp mb mt mf write | grep -E "PLANET|^A|beads|rror"; rm -rf out/field/t/mp out/field/t/mb out/field/t/mt out/field/t/mf; echo MATCH DONE
