#!/bin/bash
# Everything of the galaxy that was computed, from nothing (needs out/web/grains.npz: bash web/all.sh).   bash galaxy/all.sh      one to two minutes. The same numbers come out every time
cd "$(dirname "$0")/.."; export PLANCK="$PWD"; mkdir -p out/galaxy look/galaxy; rm -f out/galaxy/{tc.npz,tc_{map,stars,rot,came}.npy,pair.npy,small.npy,round.npy}
[ -f out/galaxy/lut.npz ] || tools/b cpu galaxy/lut.py | tail -1 &                                                                              # the film's own view as a table, only for looking
galaxy/g galaxy/sim.py tc n=1024 stars=3 end=5.55 fine=.8,.33 every=9 cs=.03 sn=.5 stir=.035 | tail -1 &                                        # our galaxy: stars and gas under their own gravity, stars are born in groups, explode and blow the holes. The one we see from the edge is the same one
galaxy/g light galaxy/pair.py save 1 0 | tail -1 &                                                                                              # the two that tear at each other
wait
galaxy/g light galaxy/make.py tc tc old=6 young=2.5 ly=2.2 | tail -1                                                                            # points and maps for the drawing program
galaxy/g light galaxy/make.py small tc | tail -1                                                                                                # models for the many small ones, and the round giant's clusters
for f in lut.npz tc_{map,stars,came}.npy pair.npy small.npy round.npy; do [ -s out/galaxy/$f ] || { echo "MISSING out/galaxy/$f"; bad=1; }; done; du -sm out/galaxy; exit ${bad:-0}
