#!/bin/bash
# On the render machine: bash get_raw.sh < list_echo.txt   lines "id_user" of freesound.org CC0 recordings -> raw/<id>.wav (48 kHz stereo)
cd /work/crash/sound; mkdir -p raw
one() { n=${1%%_*}; f=raw/$n.wav; [ -s $f ] && exit; r=raw/$n.mp3; curl -sf --retry 3 -m 110 -o $r https://cdn.freesound.org/previews/$((n/1000))/$1-hq.mp3 || { echo fail $1; exit; }
 ffmpeg -v error -y -i $r -ar 48000 -ac 2 $f.part.wav && mv $f.part.wav $f && rm -f $r || echo bad $*; }
export -f one; xargs -P 8 -L 1 bash -c 'one $*' _
