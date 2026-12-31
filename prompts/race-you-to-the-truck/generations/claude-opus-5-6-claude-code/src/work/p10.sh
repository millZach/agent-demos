#!/bin/bash
# p10.sh NAME TEXT FIRST N START SEED [PREV COUNT] [FILE:FRAME ...]     one part of the film from the rough pictures SRC (START = how much noise covers them). It continues the finished part PREV: its pictures FIRST..FIRST+COUNT-1 stay exactly (COUNT = 8k+1).
# TX = folder with the texts, KEEP = folder with masks (white = free, darker = stays closer to the rough film), numbered like SRC
cd /root/collie/work; N=$1; T=$2; A=$3; K=$4; ST=$5; SD=$6; PV=$7; PC=${8:-17}; shift 8 2>/dev/null || shift $#; J=../raw/join; mkdir -p $J; SRC=${SRC:-../raw/g12}; SZ=${SZ:-1920x1088}
ffmpeg -y -loglevel error -framerate 24 -start_number $((A+1)) -i $SRC/%04d.jpg -frames:v $K -c:v libx264 -crf 8 -pix_fmt yuv420p $J/init_$N.mp4
P=""; if [ -n "$PV" ] && [ "$PV" != "-" ]; then ffmpeg -y -loglevel error -framerate 24 -start_number $A -i ../raw/$PV/%04d.jpg -frames:v $PC -c:v libx264 -crf 3 -pix_fmt yuv420p $J/pin_$N.mp4; P="--pin $J/pin_$N.mp4"; fi
if [ -n "$KEEP" ]; then ffmpeg -y -loglevel error -framerate 24 -start_number $((A+1)) -i $KEEP/%04d.png -frames:v $K -c:v libx264 -crf 4 -pix_fmt yuv420p -color_range pc -vf scale=out_range=pc $J/keep_$N.mp4; P="$P --keep $J/keep_$N.mp4 --keep2 ${KEEP2:-.6}"; fi
if [ -n "$MIX" ]; then ffmpeg -y -loglevel error -framerate 24 -start_number $((A+1)) -i $MIX/%04d.png -frames:v $K -c:v libx264 -crf 4 -pix_fmt yuv420p -color_range pc -vf scale=out_range=pc $J/mix_$N.mp4; P="$P --mix $J/mix_$N.mp4 --mixs ${MIXS:-.7}"; fi
if [ -n "$END" ]; then E=${ENDN:-17}; ffmpeg -y -loglevel error -framerate 24 -start_number $((A+K-E)) -i ../raw/$END/%04d.jpg -frames:v $E -c:v libx264 -crf 3 -pix_fmt yuv420p $J/end_$N.mp4; P="$P --end $J/end_$N.mp4"; fi
IM=""; i=0; for q in "$@"; do f=${q%:*}; n=$J/${N}_$i.${f##*.}; cp -L $f $n; IM="$IM --img $n $(( ${q##*:} - A )) ${IS:-1.0}"; i=$((i+1)); done
echo "$A" > ../cache/first_$N
python3 ltx2.py --name $N --prompt-file ${TX:-pr10}/$T.txt --size $SZ --fps ${FPS:-24} --sec $(python3 -c "print(($K-1)/${FPS:-24})") --seed $SD --init $J/init_$N.mp4 --start $ST --neg "${NEG:-hdr, oversaturated, plastic, cgi, 3d render, video game, illustration, painting, smooth waxy leaves, studio light, sunbeams, golden light}" $P $IM
