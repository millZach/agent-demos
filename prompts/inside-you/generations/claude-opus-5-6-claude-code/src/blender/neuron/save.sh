#!/bin/bash
# puts the neuron into the finished folder: pictures, browser files, scripts, scene in parts of 60 MB with an md5 list
set -eo pipefail; D=/root/done/insideyou/neuron; W=/root/work/insideyou; mkdir -p $D/pictures $D/browser $D/scripts $D/scene
command -v pigz >/dev/null && Z='nice pigz -p4 -3' || Z='nice gzip -3'
cp $W/tmp/f_whole.png $D/pictures/1_whole.png; cp $W/tmp/f_body.png $D/pictures/2_cell_body.png; cp $W/tmp/f_twigs.png $D/pictures/3_branch_tips.png
cp $W/web/dist/parts/neuron/* $D/browser/; cp $W/neuron/*.py $W/neuron/*.sh $W/lead/look.py $W/lead/palette.json $W/lead/strong.sh $W/lead/card.sh $D/scripts/; cp $W/neuron/root.npz $W/neuron/skeleton.npz $W/neuron/fibres.npz $W/neuron/fibres_shade.npy $D/scene/
rm -f $D/scene/neuron.blend.gz.*; $Z -c $W/neuron/neuron.blend | split -b 60M -d - $D/scene/neuron.blend.gz.; $Z -c $W/neuron/surface2.npz | split -b 60M -d - $D/scene/surface2.npz.gz.
cd $D && find . -type f ! -name md5.txt -exec md5sum {} + > md5.txt; a=$(cat scene/neuron.blend.gz.* | gzip -dc | md5sum); b=$(md5sum < $W/neuron/neuron.blend); [ "$a" = "$b" ] || { echo 'SCENE COPY DIFFERS'; exit 1; }; ls -la scene; du -sh $D; wc -l md5.txt; echo saved
