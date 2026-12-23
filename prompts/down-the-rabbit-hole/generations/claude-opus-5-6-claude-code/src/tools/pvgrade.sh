#!/bin/bash
# pvgrade.sh : the preview's pictures from two builds, graded into one folder as they arrive. new build where it was rendered again, first build elsewhere
cd /root/work/alice; o=out/film/pvf; mkdir -p $o; n() { ls $o/*.jpg 2>/dev/null | wc -l; }
R=$(seq -s, 2 2 234 | sed 's/,28,/,/')
for i in 1 2 3 4; do nice -n 10 cache/venv/bin/python src/film/grade.py out/film/pv25 build/film_t25_glow.npz $o $R --ext jpg --keep --part $i/4 & done; wait
for f in $(seq 726 2 1318) $(seq 2114 2 2398); do g=$(printf %05d.jpg $f); [ -f $o/$g ] || cp out/film/pvg/$g $o/$g; done
while true; do
  for i in 1 2 3 4; do nice -n 10 cache/venv/bin/python src/film/grade.py out/film/pv30 build/film_t30_glow.npz $o all --ext jpg --keep --part $i/4 & done; wait
  echo "GRADED $(n)"; [ $(n) -ge 1200 ] && break; [ -f out/film/pvf.stop ] && break; sleep 5
done; echo ALL GRADED
