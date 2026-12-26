#!/bin/bash
# final.sh: draws the three films one after the other and adds the music Zach picked (starry A, mona B, wave B)
cd "$(dirname "$0")"; PY=${PYTHON:-python}; mkdir -p out final
for a in "starry A 1920" "mona B 1440" "wave B 1920"; do set -- $a
  $PY engine.py $1 video out/$1.mp4 --width $3 --fps 60 --crf 14 || exit 1
  ffmpeg -y -loglevel error -i out/$1.mp4 -i sound/$1-$2.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -t 21.4 -movflags +faststart final/$1.mp4 || exit 1
  $PY jumps.py final/$1.mp4
done
