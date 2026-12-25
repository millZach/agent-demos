#!/bin/bash
# models.sh: runs on the machine. Puts the 3D models of the film (not the cuts of single pictures) as parts of 60 MB with md5 into /root/done/insideyou/models
set -o pipefail; cd /root/work/insideyou; O=/root/done/insideyou/models; mkdir -p $O; command -v pigz > /dev/null && Z="pigz -p 16 -3" || Z="gzip -1"
one() { n=$1; shift; tar cf - "$@" | nice $Z | split -b 60M -d -a 3 - $O/.$n.tar.gz.part && for f in $O/.$n.tar.gz.part*; do mv $f $O/$(basename $f | cut -c2-); done && cat $O/$n.tar.gz.part* | gzip -t && echo "$n whole, $(tar tzf <(cat $O/$n.tar.gz.part*) | grep -vc '/$') files"; }
one neuron neuron/neuron.blend neuron/surface2.npz neuron/skeleton.npz neuron/fibres.npz neuron/fibres_shade.npy &
one molecules spine/tmp/mol membrane/tmp/mol mito/out &
one synapse spine/tmp/web spine/tmp/fine spine/tmp/inst film/spine/mesh film/spine/inst film/spine/fuse/still.npz film/spine/fuse/near.npz film/spine/fuse/drops.npz film/membrane/tmp &
one mitochondrion film/branch/out/m film/branch/out/p film/branch/out/fine film/branch/out/crowd.npz film/branch/out/em film/branch/out/cut/whole.npz film/branch/out/cut/rest.npz &
wait; cd $O && md5sum *.part* > md5.txt; du -sh .; ls | wc -l; echo MODELS SAVED
