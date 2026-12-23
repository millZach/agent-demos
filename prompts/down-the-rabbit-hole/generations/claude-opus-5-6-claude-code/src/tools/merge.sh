#!/bin/bash
# merge.sh : out/film/check_g holds links to the newest graded version of every frame (corrected ones first)
cd /root/work/alice/out/film; mkdir -p check_g; for f in final_g/0*.png; do ln -sf ../$f check_g/$(basename $f); done
for d in redo_g redo_fade_g redo2_g; do for f in $d/0*.png; do [ -e "$f" ] && ln -sf ../$f check_g/$(basename $f); done; done; ls check_g | wc -l
