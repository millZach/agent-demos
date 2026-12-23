#!/bin/bash
# puts the trial versions into the film, face and acting together: first all scenes must load with them. The versions before go to out/face/face_stranger*_<tag>.blend
#   bash face/release.sh <tag of the old ones> [suffix of the trial, _ready]          way back:  bash face/release.sh back <tag>
cd /root/work/wideopen
if [ "$1" = back ]; then for v in "" _far; do cp out/face/face_stranger${v}_$2.blend assets/.rel$v.blend && mv assets/.rel$v.blend assets/face_stranger$v.blend; done; rm -f out/face/step2; echo "BACK to $2"; exit; fi
x=${2:-_ready}; FACE_TRY=$x bash face/check | tee /tmp/face_rel; [ $(grep -c fine /tmp/face_rel) = 3 ] || { echo "NOT RELEASED"; exit 1; }
for v in "" _far; do [ -e out/face/face_stranger${v}_$1.blend ] || cp -p assets/face_stranger$v.blend out/face/face_stranger${v}_$1.blend; cp assets/face_stranger${v}$x.blend assets/.rel$v.blend; done
for v in "" _far; do mv assets/.rel$v.blend assets/face_stranger$v.blend; done; touch out/face/step2
echo "RELEASED $(date +%H:%M:%S)"; ls -la assets/face_stranger*.blend | cut -c20-110
