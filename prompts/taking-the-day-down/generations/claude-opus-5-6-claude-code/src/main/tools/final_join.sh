#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# The final film out of its finished parts (2560x1440, 60 a second). The parts come from tools/final60.sh and lie in $OUT/<part>60.
#   tools/final_join.sh parts            what the parts still get: the grey crumple over the lake (goldspot), the cranes (birds), the stars on the snow of the shore (shore), the distances of the bare land (landfar), the wind at the summit (fin_gust)
#   tools/final_join.sh join [a-b]       all pictures of the film into $OUT/whole60 (or only a to b)
#   tools/final_join.sh test             stands still, jumps, flashes? and a sheet
#   tools/final_join.sh film [A|B|C]     (MANY=16 for a test with that many pictures) the file with sound: $OUT/taking-the-day-down_1440p60.mp4, and a small one to look at
R=$FILM/projects; M=$R/taking-the-day-down; E=$R/tdd-finale; OUT=${OUT:-$M/out/final}; N=${N:-5}; cd $M; export HOME=$FILM FLY=whole FPS=60 W=2560 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; P="nice -n 9 taskset -c ${CPUS:-0-$(($(nproc) - 1))} .venv/bin/python"; do=${1:-}
q() { grep --line-buffered -v -E "^Warp|^   |^Module|^Kernel|^$|HIP|CUDA"; }
count() { ls $1 2>/dev/null | grep -cE "^$2_[0-9]{4}\.png$"; }
J="ridge:$OUT/ridge60_b:0:0:10.4 lake:$OUT/lake60_s:9.9:9.93:13.7 village:$OUT/village60:13.2:13.5:16.9 race:$OUT/race60:16.4:16.5:21.1 ending:$OUT/ending60:film:20.1:28.0 wipe=race:20.562:21.014:7500 gold=race:20.669:20.931 slide=lake,village spray=$OUT/spray60 front=race:20.324=6.3,20.383=7.6,20.460=9.6,20.538=11.0,20.617=12.3,20.698=14.4,20.776=17.4,20.855=21,20.936=34,21.014=120"          # as in stills/film/join_args10.txt of the rough version, only the first pictures of village and ending differ (tools/join_test.sh compared both)
case $do in
parts) mkdir -p $OUT/ridge60_g $OUT/spray60
  for f in $OUT/ridge60/p_*.png; do ln -f $f $OUT/ridge60_g/; done; SHOT=ridge $P tools/goldspot.py $OUT/ridge60 $OUT/ridge60_g 303 352 | tail -n 1 &          # it puts changed pictures beside the links, never into them
  $P tools/shore.py $OUT/lake60 $OUT/lake60_s 167 212 | cut -c1-200 &
  for r in "221 236" "237 252" "253 268" "269 283"; do set -- $r; SHOT=race $P tools/landfar.py $OUT/race60 16.4 $1 $2 2>&1 | q & done
  (cd $E && env -u SHOT -u FLY TDD=$E nice -n 9 taskset -c ${CPUS:-0-$(($(nproc) - 1))} .venv/bin/python src/fin_gust.py $OUT/spray60 from=1309 to=1436 way=$E/data/fin/scrap_way.txt 2>&1 | q | tail -n 1) & wait
  SHOT=ridge $P tools/birds.py $OUT/ridge60_g $OUT/ridge60_b 1 625 n=$N 2>&1 | q | tail -n 1
  echo "ridge $(count $OUT/ridge60_b p) of 625, lake $(count $OUT/lake60_s p) of 229, village $(count $OUT/village60 p) of 207, race $(count $OUT/race60 p) of 279 with $(count $OUT/race60 l) of 63 distances of the land, ending $(count $OUT/ending60 p) of 474, layers of snow $(count $OUT/spray60 s)";;
join) a=1 b=1680; [ -n "${2:-}" ] && { a=${2%-*} b=${2#*-}; }; mkdir -p $OUT/whole60; for k in $(seq $a 40 $b); do e=$((k + 39)); [ $e -gt $b ] && e=$b; echo $k-$e; done | xargs -P $N -I{} env THREADS=1 $P tools/join_film.py $OUT/whole60 $J only={} | grep -v "^40 of 40" ; echo "$(count $OUT/whole60 f) of 1680 joined";;
test) for r in "1 560" "540 1130" "1110 1680"; do set -- $r; $P tools/stutter.py $OUT/whole60 $1 $2 | tail -n 6 > $OUT/test_a_$1.txt & $P tools/smooth.py $OUT/whole60 $1 $2 | tail -n 5 > $OUT/test_b_$1.txt & done; wait; tail -n +1 $OUT/test_?_*.txt | cut -c1-600; $P tools/sheet_look.py $OUT/whole60 $OUT/sheet.jpg $(seq -s, 1 48 1680) cols=6 w=640;;
film) m=${2:-A}; F=$(.venv/bin/python -c "import imageio_ffmpeg as i; print(i.get_ffmpeg_exe())") || { .venv/bin/pip install -q imageio-ffmpeg; F=$(.venv/bin/python -c "import imageio_ffmpeg as i; print(i.get_ffmpeg_exe())"); }; [ $(count $OUT/whole60 f) = ${MANY:-1680} ] || { echo "not all pictures"; exit 1; }
  C="-pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart"; nice -n 9 taskset -c ${CPUS:-0-$(($(nproc) - 1))} $F -y -loglevel error -framerate 60 -start_number 1 -i $OUT/whole60/f_%04d.png $([ -s sound/mix4/mix_$m.wav ] && echo "-i sound/mix4/mix_$m.wav" || echo "-f lavfi -i anullsrc=r=48000:cl=stereo") -frames:v ${MANY:-1680} -t $(python3 -c "print(${MANY:-1680} / 60)") -vf "scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int+full_chroma_inp,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709" -c:v libx264 -preset slow -crf ${CRF:-14} -threads 6 $C -c:a aac -b:a 320k $OUT/taking-the-day-down_1440p60.mp4 && $F -y -loglevel error -i $OUT/taking-the-day-down_1440p60.mp4 -c:v libx264 -preset medium -crf 21 -maxrate 24M -bufsize 36M -g 60 -threads 6 $C -c:a copy $OUT/taking-the-day-down_look.mp4; ls -la $OUT/*.mp4;;
*) echo "parts, join, test or film"; exit 1;;
esac
