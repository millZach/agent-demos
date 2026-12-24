#!/bin/bash
# bash tools/splice.sh            On the machine: new pictures at both ends of the finished film (her scene), the middle stays bit for bit as it was. No sound.
# Needs: out/new/done/0000 to 0294 and 2751 to 2999.png (src/film.py from out/final) and the three finished films in /root/done/beats (or OLD=folder).  Writes out/new/film/<same names>
#   master: new 0-294, old 295-2735, new 2736-2999        hd: new 0-295, old 296-2730, new 2731-2999        page: encoded anew from the new master, two passes
# The cuts lie on key pictures of the old films. Pictures 295 and 2731 to 2750 are not new: taken out of the old master and encoded once more
cd /root/work/beats || exit 2; O=${OLD:-/root/done/beats}; S=$PWD/${SRC:-out/new/done}; D=${DST:-out/new/film}; T=tmp/splice; rm -rf $T; mkdir -p $T $D; M=between_beats_1440p60_silent.mp4; H=between_beats_1080p60_silent.mp4; P=between_beats_720p60_page_silent.mp4
fmt=$(ffprobe -v error -show_entries stream=pix_fmt -of csv=p=0 $S/0000.png); for r in "295 1" "2731 20"; do set -- $r; ffmpeg -y -v error -ss $(python3 -c "print($1 / 60 - .002)") -i $O/$M -frames:v $2 -vf "scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int,format=$fmt" -start_number $1 $T/%04d.png; done
for f in $(seq 0 294) $(seq 2751 2999); do n=$(printf %04d $f); [ -s $S/$n.png ] || { echo "picture $n is missing"; exit 3; }; ln -s $S/$n.png $T/$n.png; done
C="-pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709"; F="flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv"
part() { local k=$1 a=$2 b=$3 v; if [ $k = m ]; then v="-vf scale=$F -c:v libx264 -preset slow -crf 15 -maxrate 110M -bufsize 165M -g 60 -x264-params aq-mode=3:aq-strength=1.0:deblock=-1,-1:chroma-qp-offset=-6"; else v="-vf scale=1920:1080:$F -c:v libx264 -preset slow -crf 17 -maxrate 50M -bufsize 75M -g 60 -x264-params aq-mode=3:aq-strength=1.0:deblock=-1,-1:chroma-qp-offset=-4"; fi          # as in tools/encode.sh
  nice -n 5 ffmpeg -y -v error -framerate 60 -start_number $a -i $T/%04d.png -frames:v $((b - a + 1)) -threads 24 $v $C -video_track_timescale 15360 $T/$k$a.mp4 || echo "FAILED $k $a"; }
keep() { ffmpeg -y -v error -ss $(python3 -c "print($3 / 60 + .001)") -i $O/$2 -frames:v $(($4 - $3 + 1)) -c copy -video_track_timescale 15360 -avoid_negative_ts make_zero $T/$1$3.mp4; }
part m 0 294 & part m 2736 2999 & part h 0 295 & part h 2731 2999 & keep m $M 295 2735 & keep h $H 296 2730 & wait
concat() { local k=$1 o=$2; shift 2; for q in "$@"; do echo "file '$k$q.mp4'"; done > $T/$k.txt; ffmpeg -y -v error -f concat -safe 0 -i $T/$k.txt -c copy -movflags +faststart $D/$o; }
# the three parts must carry the same head (SPS and PPS), else a player shows rubbish after the cut
for k in "m0 m295 m2736" "h0 h296 h2731"; do for q in $k; do ffmpeg -v error -y -i $T/$q.mp4 -c copy -bsf:v h264_mp4toannexb -frames:v 1 -f h264 - | python3 -c "
import sys, re, hashlib; d = sys.stdin.buffer.read(); n = [x for x in re.split(b'\x00\x00\x00?\x01', d) if x]; h = [x.rstrip(b'\x00') for x in n if x[0] & 31 in (7, 8)]; print('$q', 'head', [len(x) for x in h], hashlib.md5(b'|'.join(h)).hexdigest()[:12])"; done; done
concat m $M 0 295 2736; concat h $H 0 296 2731
for p in 1 2; do t="-f null /dev/null"; [ $p = 2 ] && t="$D/$P"; nice -n 5 ffmpeg -y -v error -i $D/$M -threads 32 -vf scale=1280:720:flags=lanczos+accurate_rnd+full_chroma_int -c:v libx264 -preset slower -b:v 3200k -maxrate 8000k -bufsize 16000k -g 120 -x264-params aq-mode=3:aq-strength=1.0:deblock=-1,-1:chroma-qp-offset=-2:zones=1960,2330,b=1.5 $C -movflags +faststart -pass $p -passlogfile $T/page $t || echo "PAGE FAILED"; done
for f in $M $H $P; do echo "$f: $(ffprobe -v error -count_frames -select_streams v -show_entries stream=width,height,r_frame_rate,nb_frames,nb_read_frames,duration,bit_rate -of csv=p=0 $D/$f), $(stat -c %s $D/$f) bytes"; done
