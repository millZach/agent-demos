#!/bin/bash
# bash tools/final.sh 4        On the machine, ONLY after Zach's own yes: the final, 2560x1440 with 60 pictures a second, with that many places in the queue.
# The yes goes into the file YES first (who, when, the exact words, where). Without it nothing starts. A message from another agent is not a yes.
# Freezes the code, draws, packs finished pictures into /root/done/beats/raw while it draws, joins, looks for holes and jumps, encodes. Give the same line again after a stop: finished pictures are kept. Log: logs/final_all.log
cd /root/work/beats || exit 2; [ -s YES ] || { echo "no file YES: the final needs Zach's own yes"; exit 2; }
at=${1:-4}; mkdir -p logs out/final look/film /root/done/beats/raw; say() { echo "$(date +%T) $*"; }
[ -d /root/work/beats_final ] || bash tools/freeze.sh final > logs/final_freeze.log 2>&1 || { say FREEZE FAILED; exit 3; }
cd /root/work/beats_final || exit 3; export PATH=$PWD/tools:$PATH PYTHONUNBUFFERED=1 BUNDLED=${BUNDLED-dna,cell}; say "drawing with $at places, bundled: $BUNDLED"          # dna and cell are 1.7 and 2.6 times faster with the manager's bundle.so and the same to .1 percent (tools/measure.py); : > logs/final.log
py/bin/python tools/save.py final /root/done/beats/raw >> logs/final_save.log 2>&1 &
( while ! grep -qE "ALL DONE|GAVE UP" logs/final.log; do sleep 90; nice -n 10 py/bin/python src/film.py 0-2999 --raw out/final --out out/final/done --jobs 12 --ready; done >> logs/final_join.log 2>&1 ) & J=$!          # joins beside the drawing what is complete
py/bin/python tools/batch.py final --final --minutes 6 --at $at --gb 200 >> logs/final.log 2>&1; tail -1 logs/final.log; grep -q "ALL DONE" logs/final.log || { say "NOT COMPLETE"; exit 4; }
wait $J; say "joining the rest, $(ls out/final/done | grep -c png) are there"; r=$(py/bin/python src/film.py 0-2999 --raw out/final --out out/final/done --jobs 48 | tail -1 | cut -c1-600); echo "$r"; echo "$r" | grep -q "remarks 0" || { say "PICTURES MISSING"; exit 5; }
C=; for s in "0 750 a" "750 1500 b" "1500 2250 c" "2250 2999 d"; do set -- $s; py/bin/python tools/check.py out/final/done $1 $2 --step 1 --every 16 --cols 8 --wide 420 --sheet look/film/final_$3.jpg > logs/final_check_$3.log 2>&1 & C="$C $!"; done
seq -f "file '%04g.png'" 0 2999 > out/final/done/all.txt; v="-vf scale=out_color_matrix=bt709:out_range=tv -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart"
ffmpeg -y -loglevel error -r 60 -f concat -safe 0 -i out/final/done/all.txt -r 60 -c:v libx264 -preset slow -crf 16 $v look/film/final.mp4 || { say "ENCODING FAILED"; exit 6; }
ffprobe -v error -select_streams v -show_entries stream=width,height,r_frame_rate,nb_frames,duration -of csv=p=0 look/film/final.mp4; ls -la look/film/final.mp4 | cut -c20-80
wait $C; for k in a b c d; do tail -5 logs/final_check_$k.log | cut -c1-700; done
cp look/film/final.mp4 /root/done/beats/.f && mv /root/done/beats/.f /root/done/beats/between_beats_1440p60_silent.mp4; wait; say FINAL READY
