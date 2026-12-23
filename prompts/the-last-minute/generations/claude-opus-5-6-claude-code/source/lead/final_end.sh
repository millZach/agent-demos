# bash lead/final_end.sh [folder in out/] [name]    after the last picture is drawn: counts, looks for faults, colours, encodes with music A, checks both files and puts them into /root/work/lastminute/out/done
cd /root/work/lastminute; O=${1:-final}; N=${2:-the_last_minute}; D=/root/work/lastminute/out/done; mkdir -p $D; T0=$(date +%s); say() { echo "END $(date +%H:%M:%S) $*"; }
r=$(ls out/$O/[0-9]*.exr | wc -l); j=$(ls out/$O/[0-9]*.jpg | wc -l); say "$r raw pictures, $j coloured ones"; [ $r = 3600 ] && [ $j = 3600 ] || { say "pictures are missing"; exit 1; }
grep -l "STAND-IN\|Error\|out of memory" out/$O/log_*.txt | head -5
( FPS=60 nice -n 10 py/bin/python city/oneframe.py out/$O > out/lead/one_$O.txt 2>&1; say "one-picture faults:"; head -n 10 out/lead/one_$O.txt | cut -c1-200 ) &
( nice -n 10 py/bin/python lead/bright.py out/$O 60 > out/lead/bright_$O.txt 2>&1; say "brightness:"; tail -n 1 out/lead/bright_$O.txt | cut -c1-300 ) &
nice -n 10 blender -b --factory-startup -P lead/grade_table.py 2>&1 | grep -a "grade\]\|Error"
nice -n 10 py/bin/python lead/encode.py $O sound/out/mix_A.wav $N --also1080 --jobs ${JOBS:-20} 2>&1 | cut -c1-400; wait
for f in out/$N.mp4 out/${N}_1080p.mp4; do
  ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,bit_rate -show_entries format=duration,size -of compact=p=0 "$f" | tr '\n' ' '; echo
  ffmpeg -v error -i "$f" -f null - && say "plays from start to end without a fault: $f"
done
cp out/$N.mp4 $D/.a.part && mv $D/.a.part $D/${N}_1440p60.mp4; cp out/${N}_1080p.mp4 $D/.b.part && mv $D/.b.part $D/${N}_1080p60_for_X.mp4
md5sum $D/${N}_1440p60.mp4 $D/${N}_1080p60_for_X.mp4; say "finished after $(( ($(date +%s) - T0) / 60 )) min"
