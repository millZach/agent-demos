#!/bin/bash
# rebuild.sh : from the finished models to pictures of the film. Linux, Blender 5.2 and gcc in the path, python3 with numpy and Pillow, an NVIDIA card with OptiX.
#   bash rebuild.sh                motion and cloth (about 3 minutes), then one test picture
#   bash src/final.sh A            after it: the whole film, music A or B (needs sound/out/mix_A.wav)
# The scripts carry one fixed folder, /root/work/anime. This script puts your folder in its place.
set -e; cd "$(dirname "$(readlink -f "$0")")"; H=$PWD; M=${MODELS:-$H/../models}
[ -e .moved ] || { grep -rl "/root/work/anime" --include=*.py --include=*.sh . | grep -v rebuild.sh | xargs -r sed -i "s#/root/work/anime#$H#g"; touch .moved; }        # only once
mkdir -p share tmp/master tmp/lead
cp $M/hero_body.blend share/body.blend; cp $M/hero_head.blend share/head.blend; cp $M/teacher.blend share/master.blend
B="blender -b --factory-startup --python-exit-code 3"
[ -s share/env.blend ] || $B -P env/join.py -- $M $H/share | grep joined
for w in master body head; do $B -t 8 -P src/bake_anim.py -- $w > tmp/lead/bake_$w.txt 2>&1 & p="$p $!"; done; for x in $p; do wait $x; done; echo "motion baked"
bash master/after.sh
cp motion/anim_body.npz share/anim_body.npz        # the scarf of 24.5 to 29.5 s in the film comes from an earlier bake
$B -t 8 -P src/stage.py -- play tmp/test ${T0:-38.0} ${T1:-38.04167} pct=100 spp=24 step=1 res=${RES:-2560x1440} q=96 | grep drawn; ls tmp/test
