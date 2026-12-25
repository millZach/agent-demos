#!/bin/bash
# night.sh real "<the owner's words>" : the whole final without anybody watching. ONLY after the owner's yes (typed in "Start the Christmas final.cmd", or written in the thread and passed on by the lead).
# night.sh test : the same way with small stand-in pictures (folder tmp/nt, results in tmp/nt_done), changes no places.
# places -> draw (even pictures first, goes on where it stopped, repairs bad ones, starts again after a stop) -> 30 a second film as soon as all even ones are there -> 60 a second film -> /root/done/christmas -> places back
# Stops drawing at END; if odd pictures are missing then, the 30 a second film stays the result. Log: <picture folder>/night.log   state: <picture folder>/state.txt
cd /root/work/christmas/film || exit 1; export WHO=christmas; S=/root/work/christmas/sound; P=$PWD/tmp/preview; END=${END:-2026-12-25 11:35 UTC}; NAME=all-in-one-night
if [ "$1" = real ]; then [ -n "$2" ] || { echo "not started: the owner's words are missing"; exit 1; }; D=$PWD/final; DONE=/root/done/christmas; W=2560; SM=128; MORE=2130:2390:256; PL=${PLACES:-10}; CRF=17
elif [ "$1" = test ]; then D=$PWD/tmp/nt; DONE=$PWD/tmp/nt_done; W=320; SM=8; MORE=""; PL=2; CRF=24; set -- test "test with stand-in pictures"
else sed -n 2,5p $0; exit 1; fi
mkdir -p $D $DONE; exec 8>$D/night.lock; flock -n 8 || { echo "is running already"; exit 0; }
[ -f $DONE/ready60.txt ] && { echo "is finished already"; exit 0; }
say(){ echo "$(date -u +%H:%M:%S) $*" | tee -a $D/night.log; }
if [ "$1" = real ]; then
  [ $(ls $P/film_*.png | wc -l) -ge ${NREF:-1800} ] || { say "STOPPED: the preview pictures are not complete"; exit 1; }
  used=$(du -sBG $D | cut -dG -f1); need=$(( 32 - used )); [ $need -lt 6 ] && need=6; [ $(df -BG --output=avail /root/work | tail -1 | tr -dc 0-9) -ge $need ] || { say "STOPPED: not enough free disk, $need GB needed"; exit 1; }
  echo "$(date -u) $2" >> $D/approval.txt; [ ! -f /root/share/gpu/xmas_final_on.sh ] || bash /root/share/gpu/xmas_final_on.sh
fi
back(){ [ "$1" = real ] && [ -f /root/share/gpu/xmas_final_off.sh ] && bash /root/share/gpu/xmas_final_off.sh; }; trap 'back '$1 EXIT
end=$(date -d "$END" +%s); say "START $1, drawing stops at $(date -u -d @$end +%H:%M) UTC"
have(){ ls $D | grep -c "^film_[0-9]*$1\.png$"; }                       # have "[02468]" = even ones
film(){ # film <step> : picture folder -> two films with music A and B, md5 list last
  local st=$1 r=$(( 60 / $1 )) n=$(( 3600 / $1 )) T=$D/enc$1 k; rm -rf $T; mkdir -p $T/l
  python3 - $D $T/l $st <<'P' || return 1
import os, sys
D, L, st = sys.argv[1], sys.argv[2], int(sys.argv[3]); last = None; held = 0
for i, f in enumerate(range(0, 3600, st)):
    p = f"{D}/film_{f:04d}.png"
    if os.path.exists(p): last = p
    else: held += 1
    if last is None: sys.exit("the first picture is missing")
    os.symlink(last, f"{L}/{i:05d}.png")
print("pictures", 3600 // st, "held", held)
P
  local q=$(( n / 10 )) pp=""; for k in 0 1 2 3 4 5 6 7 8 9; do ffmpeg -v error -y -framerate $r -start_number $(( k * q )) -i $T/l/%05d.png -frames:v $q -vf "$( [ $k = 9 ] && echo "fade=t=out:st=$(awk "BEGIN{print 59.4-54}"):d=0.55" || echo null )" -c:v libx264 -crf $CRF -preset medium -threads 6 -pix_fmt yuv420p $T/$k.mp4 < /dev/null 2>> $T/err.txt & pp="$pp $!"; done; wait $pp
  for k in 0 1 2 3 4 5 6 7 8 9; do echo "file '$T/$k.mp4'"; done > $T/list.txt
  for m in A B; do ffmpeg -v error -y -f concat -safe 0 -i $T/list.txt -i $S/mix${m}_60_loud.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -t 60 -movflags +faststart $T/$m.mp4 < /dev/null 2>> $T/err.txt || return 1
    [ $(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 $T/$m.mp4 | tr -dc 0-9) = $n ] || { say "film $r $m has a wrong number of pictures"; return 1; }; done
  [ $(ffmpeg -v error -i $T/B.mp4 -f null - 2>&1 < /dev/null | wc -l) = 0 ] || { say "film $r is broken"; return 1; }
  for m in A B; do mv $T/$m.mp4 $DONE/$NAME-2560x1440-${r}fps-music-$m.mp4; done; ( cd $DONE; md5sum $NAME-2560x1440-${r}fps-music-?.mp4 > r.tmp && mv r.tmp ready$r.txt ); rm -rf $T; say "film with $r pictures a second is ready in $DONE"
}
rm -f $D/STOP; half=""
draw(){ while [ $(date +%s) -lt $end ]; do python3 run.py --plan final --yes "$1" --out $D --snap $P/snap --ref $P --w $W --samples $SM $([ -n "$MORE" ] && echo --more $MORE) --noise .02 --span 90 --places $PL >> $D/run.out 2>&1 8>&- && return 0; [ -f $D/STOP ] && return 1; sleep ${PAUSE:-45}; done; return 1; }
draw "$2" & dp=$!
while kill -0 $dp 2>/dev/null; do
  [ $(date +%s) -ge $end ] && [ ! -f $D/STOP ] && { say "time is up, drawing stops"; touch $D/STOP; }
  [ -z "$half" ] && [ ! -f $DONE/ready30.txt ] && [ $(have "[02468]") -ge 1800 ] && [ $(( end - $(date +%s) )) -gt 600 ] && { say "all even pictures are there"; film 2 & half=$!; }
  sleep 5
done; wait $dp; ok=$?; [ -n "$half" ] && wait $half; back $1; trap - EXIT; N=$(ls $D | grep -c '^film_[0-9]*\.png$'); say "drawing ended, pictures $N of 3600"
if [ $N -ge 3600 ]; then python3 ../common/jumps.py $D 0 3600 1 > $D/jumps.txt 2>&1 & for i in 1 2 3; do film 1 && break; sleep 10; done; wait
elif [ ! -f $DONE/ready30.txt ]; then for i in 1 2 3; do film 2 && break; sleep 10; done; fi
echo "$N" > $DONE/ended.txt; say "END"
