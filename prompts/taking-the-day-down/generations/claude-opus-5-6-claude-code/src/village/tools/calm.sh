#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# tools/calm.sh   the village once more, with the silk of the lake (spread.py, iron.py) and the tent over the tooth of the summit (tooth.py): fine cloth and preparation in one turn on the card, the calm shapes on the processor. Writes data/film_vg2
export TDD=$FILM/projects/tdd-village HOME=$FILM SHOT=village FLY=whole; cd $TDD; q() { grep --line-buffered -v -E "^Warp|^   (CUDA|Dev)|^     |^Module|^Kernel|^$|Deprecation"; }
[ "${1:-}" = shapes ] || NEED=7000 LIMIT=590 tools/run.sh bash -c '.venv/bin/python src/drape.py d4 of=g4v | tail -n 1 && .venv/bin/python src/vprep.py g4v fine=d4 as=vg2' 2>&1 | q
rm -f data/pull/d4/f_*.npy; CPU=1 NEED=6000 LIMIT=590 tools/run.sh .venv/bin/python src/vprep.py g4v shapes=1 as=vg2 2>&1 | q | tail -n 2; echo "calm all done: $(ls data/film_vg2/shape_*.npz | wc -l) shapes"
