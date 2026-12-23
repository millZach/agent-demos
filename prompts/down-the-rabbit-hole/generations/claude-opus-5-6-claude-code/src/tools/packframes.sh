#!/bin/bash
# packframes.sh <graded dir> <name> : the 2,400 finished pictures (PNG, 2560x1440, sRGB) as six tar files of 400, written to pack/frames first, tested, then moved into /root/done/alice
cd /root/work/alice; d=$1; n=$2; P=pack/frames; mkdir -p $P /root/done/alice
for a in 0 400 800 1200 1600 2000; do
  b=$((a + 399)); t=$P/${n}_$(printf %04d_%04d $a $b).tar
  (cd $d && for i in $(seq $a $b); do printf '%05d.png\n' $i; done | nice -n 10 tar cf /root/work/alice/$t --transform "s,^,${n}/," -T -) || { echo "FAILED $t"; exit 1; }
  c=$(tar tf $t | grep -c png); [ $c = 400 ] || { echo "WRONG COUNT $c in $t"; exit 1; }
  mv $t /root/done/alice/ && echo "in place $(basename $t) $(stat -c %s /root/done/alice/$(basename $t) | numfmt --to=si)"
done; echo FRAMES DONE
