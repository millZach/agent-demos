#!/bin/bash
# filmcheck.sh <film.mp4> <graded dir> <sound.wav> <name> : checks the finished file itself. Report in tmp/<name>_film.txt
# size, rate, length and frame count; decodes everything; compares every frame in the file with its source picture (PSNR); looks for black and frozen parts; loudness; whether sound and picture still start together
cd /root/work/alice; f=$1; g=$2; w=$3; n=$4; R=tmp/${n}_film.txt; S=tmp/${n}_psnr.txt; T=${T:-6}
{ ls -la "$f"; md5sum "$f"; ffprobe -v error -show_entries stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,avg_frame_rate,start_time,duration,nb_frames,sample_rate,channels,bit_rate,color_space,color_range -show_entries format=duration,bit_rate,start_time -of compact "$f"
echo "-- decode everything"; nice -n 10 ffmpeg -hide_banner -nostats -v error -xerror -threads $T -i "$f" -map 0 -f null - 2>&1 | head; echo "decode exit ${PIPESTATUS[0]}"
echo "counted frames $(ffprobe -v error -threads $T -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$f")"
echo "-- every frame against its source picture"   # eight parts at once, each starts at a whole number of seconds
N=$(ls $g | grep -c '^[0-9]*[.]png$'); c=$(( (N / 8 + 59) / 60 * 60 )); rm -f $S.*
for k in 0 1 2 3 4 5 6 7; do a=$((k * c)); [ $a -lt $N ] && nice -n 10 ffmpeg -hide_banner -nostats -v error -threads 2 -ss $((a / 60)) -i "$f" -framerate 60 -start_number $a -i "$g/%05d.png" -lavfi "[1:v]scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p[r];[0:v][r]psnr=stats_file=$S.$k:shortest=1" -an -frames:v $c -f null - > $S.log$k 2>&1 & done; wait
cat $S.log? | grep -v "queue" | head; : > $S; for k in 0 1 2 3 4 5 6 7; do [ -e $S.$k ] && awk -v a=$((k * c)) -v c=$c '{split($1,q,":"); if (q[2] <= c) {$1="n:" q[2]+a; print}}' $S.$k >> $S; done; rm -f $S.*
/root/tools/py/bin/python - $S <<'P'
import re,sys
v=[(int(re.search(r'n:(\d+)',l)[1])-1, float(re.search(r'psnr_y:(\S+)',l)[1].replace('inf','99'))) for l in open(sys.argv[1])]
q=sorted(x for _,x in v); print('compared',len(v),'median',q[len(q)//2],'lowest ten',sorted(v,key=lambda a:a[1])[:10])
P
echo "-- black or frozen parts"; nice -n 10 ffmpeg -hide_banner -nostats -threads $T -i "$f" -an -vf "blackdetect=d=0.03:pix_th=0.03,freezedetect=n=0.0003:d=0.05" -f null - 2>&1 | grep -E "black_start|freeze" 
echo "-- loudness"; nice -n 10 ffmpeg -hide_banner -nostats -i "$f" -vn -af ebur128=peak=true -f null - 2>&1 | tail -n 14 | grep -E "I:|LRA:|Peak:"
echo "-- sound against the source"; ffmpeg -hide_banner -v error -y -i "$f" -vn -ac 1 -ar 48000 -c:a pcm_f32le tmp/${n}_a.wav; ffmpeg -hide_banner -v error -y -i "$w" -vn -ac 1 -ar 48000 -c:a pcm_f32le tmp/${n}_b.wav
/root/tools/py/bin/python - tmp/${n}_a.wav tmp/${n}_b.wav <<'P'
import sys,numpy as np
def rd(p):
    b=open(p,'rb').read(); i=b.index(b'data'); return np.frombuffer(b[i+8:len(b)-(len(b)-i-8)%4],'<f4')
a,b=map(rd,sys.argv[1:]); m=min(len(a),len(b)); print('samples',len(a),len(b),'seconds',len(a)/48000,len(b)/48000)
N=1<<(2*m-1).bit_length(); c=np.fft.irfft(np.fft.rfft(a[:m],N)*np.conj(np.fft.rfft(b[:m],N)),N); k=int(np.argmax(c)); k=k-N if k>N//2 else k
print('sound is shifted by',k,'samples =',round(k/48,3),'ms; likeness',round(float(np.corrcoef(a[max(k,0):m],b[:m-max(k,0)])[0,1]),4) if k>=0 else '')
P
rm -f tmp/${n}_a.wav tmp/${n}_b.wav; echo FILM CHECKED; } > $R 2>&1; tail -n 1 $R
