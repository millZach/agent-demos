#!/bin/bash
# end2.sh      on the farm, by itself (setsid nohup): waits until every raw picture of the final is there, every one is finished after it was drawn, and no batch draws any more. Then the film, the phone version and all tests over the whole film at the same time.
# While logs/hold exists it waits (repairs under way). The film lies in out/final.mp4 and as wide-open_first-complete.mp4 in /root/done/wideopen (goes to the Drive); the one that is handed over gets its name after it was looked at.
cd /root/work/wideopen || exit 2; say() { echo "$(date +%H:%M:%S) $*"; }; mkdir -p logs/end; say "waiting"; k=0
while :; do
  read -r N raw fin old all < <(PYTHONPATH=src python3 - <<'P'
import film, os
A = [(p, f) for p, a, b in film.PARTS for f in range(a, b + 1)]; t = lambda q: os.path.getmtime(q) if os.path.exists(q) else 0
R = [t(f"out/final/{p}/{f:04d}.exr") for p, f in A]; D = [t(f"out/final_done/{f:04d}.png") for p, f in A]
print(len({f for p, f in A}), sum(1 for r in R if r), sum(1 for d in D if d), sum(1 for r, d in zip(R, D) if r and d < r), len(A))      # 13 pictures of the join room/space are there twice as raw ones, so all is more than N
P
)
  b=0; for q in $(pgrep -f '^py/bin/python tools/batch.py final'); do [ "$(readlink /proc/$q/cwd)" = /root/work/wideopen ] && b=$((b + 1)); done; k=$((k + 1))      # other films use the same tool name: only the ones that run in our folder
  [ $((k % 12)) = 1 ] && say "raw $raw, finished $fin, still to finish $old, of $all; batches $b $(ls logs/hold 2>/dev/null)"
  [ "$raw" -ge "${all:-99999}" ] && [ "$fin" -ge "${all:-99999}" ] && [ "$old" = 0 ] && [ "$b" = 0 ] && [ ! -e logs/hold ] && break; sleep 10
done
say "all $N there"; touch logs/final_all_there; D=out/final_done; P="nice -n 14 py/bin/python"
( $P tools/check.py $D --ext png --step 1 --jobs 12 > logs/end/check.txt 2>&1; $P lead/shimmer.py $D 0 6441 40 > logs/end/shimmer.txt 2>&1; $P lead/flash.py $D 0 6441 1 > logs/end/flash.txt 2>&1
  $P lead/pops.py $D 0 6441 1 40 out/end_pops.jpg > logs/end/pops.txt 2>&1; $P lead/gone.py $D 0 6441 1 40 out/end_gone.jpg > logs/end/gone.txt 2>&1; say "TESTS READY" ) &
say "film"; sed 's/-threads 16/-threads 24/' tools/film.sh > /tmp/wo_film.sh; bash /tmp/wo_film.sh $D png 60 music/mix/wide-open_D46.wav out/final.mp4 15
cp out/final.mp4 out/copy.mp4 && mv out/copy.mp4 /root/done/wideopen/wide-open_first-complete.mp4; say "FILM READY"; bash tools/verify.sh out/final.mp4 $N > logs/end/verify.txt 2>&1; cat logs/end/verify.txt
nice -n 10 ffmpeg -y -v error -i out/final.mp4 -vf "scale=1920:1080:flags=lanczos" -c:v libx264 -preset medium -crf 20 -threads 16 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a copy -movflags +faststart out/final_phone.mp4; say "PHONE VERSION READY $(stat -c %s out/final_phone.mp4) bytes"
wait; say "END"
