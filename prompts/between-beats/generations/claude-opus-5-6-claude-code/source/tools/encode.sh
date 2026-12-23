#!/bin/bash
# bash tools/encode.sh                         On the machine, after tools/final.sh said FINAL READY: the three films without sound, side by side, from the joined pictures in out/final/done.
#   master  2560x1440, 60 a second             /root/done/beats/between_beats_1440p60_silent.mp4      (takes the place of the one from final.sh; tools/deliver.sh fetches it)
#   hd      1920x1080, 60 a second             /root/done/beats/between_beats_1080p60_silent.mp4      (for phones and older screens)
#   page    1280x720, 60 a second, two passes  /root/done/beats/between_beats_720p60_page_silent.mp4  (20 MB, for a web page)
# bash tools/encode.sh 580 976 look/film/try   only these pictures, as look/film/try_master.mp4, try_hd.mp4 and try_page.mp4
# Why these numbers (measured at the dark atom and at her cheek): plain crf 16 keeps 77 percent of the finest grain in the dark and lays blocks of colour over it. aq-mode 3 with finer colour steps keeps all of it, for twice the data (about 70 Mbit/s).
# The page version has to share 3.2 Mbit/s: the dark stretch (pictures 1960 to 2330) gets more of it, there blocks show first.
cd "$(dirname "$0")/.." || exit 2; a=${1:-0}; b=${2:-2999}; n=$((b - a + 1)); o=${3:-look/film/final}; mkdir -p "$(dirname "$o")" tmp/enc; S=$PWD/out/final/done
for f in $(seq $a $b); do [ -s $S/$(printf %04d $f).png ] || { echo "picture $f is missing"; exit 3; }; done
Q="flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv"; C="-pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart"; I="-framerate 60 -start_number $a -i $S/%04d.png -frames:v $n"
z0=$((1960 - a)); z1=$((2330 - a)); [ $z0 -lt 0 ] && z0=0; [ $z1 -ge $n ] && z1=$((n - 1)); Z=; [ $z1 -gt $z0 ] && Z=":zones=$z0,$z1,b=1.5"
( nice -n 10 ffmpeg -y -loglevel error $I -threads 32 -vf scale=$Q -c:v libx264 -preset slow -crf 15 -maxrate 110M -bufsize 165M -g 60 -x264-params aq-mode=3:aq-strength=1.0:deblock=-1,-1:chroma-qp-offset=-6 $C ${o}_master.mp4 || echo "MASTER FAILED" ) &
( nice -n 10 ffmpeg -y -loglevel error $I -threads 24 -vf scale=1920:1080:$Q -c:v libx264 -preset slow -crf 17 -maxrate 50M -bufsize 75M -g 60 -x264-params aq-mode=3:aq-strength=1.0:deblock=-1,-1:chroma-qp-offset=-4 $C ${o}_hd.mp4 || echo "HD FAILED" ) &
( for p in 1 2; do t="-f null /dev/null"; [ $p = 2 ] && t=${o}_page.mp4; nice -n 10 ffmpeg -y -loglevel error $I -threads 16 -vf scale=1280:720:$Q -c:v libx264 -preset slower -b:v 3200k -maxrate 8000k -bufsize 16000k -g 120 -x264-params aq-mode=3:aq-strength=1.0:deblock=-1,-1:chroma-qp-offset=-2$Z $C -pass $p -passlogfile tmp/enc/page_$a $t || echo "PAGE FAILED"; done ) & wait
for k in master hd page; do f=${o}_$k.mp4; echo "$f: $(ffprobe -v error -select_streams v -show_entries stream=width,height,r_frame_rate,nb_frames,duration,bit_rate -of csv=p=0 $f), $(stat -c %s $f) bytes"; done
if [ $# = 0 ]; then mkdir -p /root/done/beats; for k in "master 1440p60" "hd 1080p60" "page 720p60_page"; do set -- $k; [ "$(ffprobe -v error -select_streams v -show_entries stream=nb_frames -of csv=p=0 ${o}_$1.mp4)" = 3000 ] && cp ${o}_$1.mp4 /root/done/beats/.e && mv /root/done/beats/.e /root/done/beats/between_beats_$2_silent.mp4 || echo "NOT DELIVERED $1"; done; echo "ALL THREE READY"; fi
