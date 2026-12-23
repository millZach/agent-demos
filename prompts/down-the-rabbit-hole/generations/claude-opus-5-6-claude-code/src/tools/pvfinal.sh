#!/bin/bash
# pvfinal.sh <graded dir> <out.mp4> [frames 1200] : waits for the last graded frame of the preview, then makes the film and looks it over
cd /root/work/alice; d=$1; o=$2; n=${3:-1200}
until [ $(ls $d/*.jpg 2>/dev/null | grep -vc part) -ge $n ]; do sleep 2; done; sleep 2; date -u +%H:%M:%S
AT=6 bash src/film/assemble.sh $d jpg assets/sound.wav $o 60 2 18 1080 medium
ffmpeg -v error -i $o -f null - 2>&1 | head -5; echo "DECODED, errors above if any"
ffmpeg -hide_banner -nostats -i $o -vf "blackdetect=d=0.03:pix_th=0.03,freezedetect=n=0.0003:d=0.05" -af ebur128=peak=true -f null - 2>&1 | grep -E "black_start|freeze_start|I:|Peak:|frame=" | tail -n 12; md5sum $o; date -u +%H:%M:%S; echo PREVIEW DONE
