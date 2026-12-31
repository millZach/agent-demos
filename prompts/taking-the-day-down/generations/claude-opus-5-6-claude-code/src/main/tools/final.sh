#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# One still in full quality.  SHOT=band tools/final.sh band_v1 [samples]     writes out/<name>.exr, .png and .blend, log in out/<name>.log
cd $FILM/projects/taking-the-day-down; n=$1; export SHOT=${SHOT:-ridge}
{ CAP=7200M NEED=6500 tools/draw.sh w=2560 spp=${2:-256} noise=.006 out=out/$n && CPU=1 NEED=3500 GNEED=2000 tools/run.sh .venv/bin/python src/comp.py out/$n.exr out/$n.png; echo "finished $?"; } > out/$n.log 2>&1; tail -3 out/$n.log
