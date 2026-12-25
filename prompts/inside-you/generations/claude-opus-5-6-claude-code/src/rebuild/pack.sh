#!/bin/bash
# pack.sh: runs on the machine beside the drawer. Every 10 minutes the new finished pictures go as packs of 60 MB at most into /root/done/insideyou/pictures (from there to Drive). List of what is packed: tmp/packed.txt
#   Back again on a new machine: cat pack_*.tar one after another through "tar xf" into film/final
R=/root/work/insideyou; O=/root/done/insideyou/pictures; mkdir -p $O; cd $R/film/final || exit 1; exec 5> $R/tmp/pack.lock; flock -n 5 || exit 0; L=$R/tmp/packed.txt; touch $L
while :; do
  find . -name "*.png" ! -name "*.part.png" -printf "%P %s %T@\n" | LC_ALL=C sort | LC_ALL=C comm -23 - <(LC_ALL=C sort $L) > $R/tmp/pack.new; n=$(ls $O | grep -c "\.tar$"); size=0; : > $R/tmp/pack.part; k=0
  put() { [ -s $R/tmp/pack.part ] || return; n=$((n+1)); p=$(printf "pack_%04d.tar" $n); cut -d' ' -f1 $R/tmp/pack.part | tar cf $O/.$p -T - && mv $O/.$p $O/$p && cat $R/tmp/pack.part >> $L && (cd $O && md5sum $p >> md5.txt); : > $R/tmp/pack.part; size=0; }
  while read -r f s t; do [ $((size + s)) -gt 58000000 ] && put; echo "$f $s $t" >> $R/tmp/pack.part; size=$((size + s)); k=$((k+1)); done < $R/tmp/pack.new; put
  echo "$(date +%H:%M:%S) $k new pictures packed, $(wc -l < $L) in all, $n packs"; grep -qE "ALL DONE|ENDED" $R/tmp/final.log 2>/dev/null && [ $k = 0 ] && break; sleep ${EVERY:-600} 5>&-
done
