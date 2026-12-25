#!/bin/bash
# deliver.sh <part> : export and move into the done folder, whole files only
P=/root/work/insideyou/.venv/bin/python; p=$1; D=/root/done/insideyou/$p; O=/root/work/insideyou/$p/out; mkdir -p $D/pictures; rm -f $O/$p.*; $P /root/work/insideyou/spine/export.py $p web $O 2>&1 | tail -1
cp /root/work/insideyou/$p/facts.md $O/facts.md
for f in $O/*; do b=$(basename $f); cp $f $D/.$b.part && mv $D/.$b.part $D/$b; done; for f in $D/$p.*.bin; do [ -f $O/$(basename $f) ] || rm $f; done; ls $D | wc -l
