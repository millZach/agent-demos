#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# From a movement to moving pictures, in turns on the shared card.
#   tools/film.sh prep <movement> [keys]         sorts the land, refines the cloth. For a part of a long movement: SHOT=lake tools/film.sh prep g4 "as=g4_lake step=1 since=9.9 until=13.7"; the other steps then take the name g4_lake
#   tools/film.sh check <movement> [every=3]     does the silk go through anything?
#   tools/film.sh draw <movement> "keys" [dir]   draws and finishes what is still missing, turn after turn, until all wanted pictures are there
#   tools/film.sh join <movement> [dir] [fps]    makes the film
cd $FILM/projects/taking-the-day-down; export SHOT=${SHOT:-ridge}; what=$1; m=$2; quiet() { grep -v -E "^Warp|^   |^Module|^Kernel|^Fra:|^Saved|^Time|^$|HIPEW|DeprecationWarning|use_nodes"; }
case $what in
  prep) NEED=${NEED:-9000} tools/run.sh .venv/bin/python src/filmprep.py $m $3 2>&1 | quiet; CPU=1 NEED=5000 tools/run.sh .venv/bin/python src/filmprep.py $m shapes=1 $(grep -o 'as=[^ ]*' <<< "$3") 2>&1 | quiet
    n=$(grep -o 'as=[^ ]*' <<< "$3" | cut -c4-); [ $SHOT = lake ] && CPU=1 NEED=4000 tools/run.sh .venv/bin/python src/wake.py ${n:-$m} 2>&1 | quiet ;;
  check) NEED=6000 tools/run.sh .venv/bin/python src/filmcheck.py $m $3 2>&1 | quiet ;;
  draw) d=${4:-out/film_$m}; mkdir -p $d; for turn in $(seq 1 60); do
      NEED=${NEED:-9500} tools/run.sh blender -b --factory-startup --python-exit-code 1 --python src/scene.py -- film=$m to_dir=$PWD/$d $3 2>&1 | quiet | grep -E "\[scene\]|rror|line [0-9]|run.sh|memory" | tee $d/turn.txt
      NEED=4500 tools/run.sh .venv/bin/python src/filmcomp.py $m dir=$PWD/$d ${KEEP:+keep=$KEEP} 2>&1 | quiet
      grep -q "time is up" $d/turn.txt || break; done ;;
  join) d=${3:-out/film_$m}; ffmpeg -y -loglevel error -framerate ${4:-60} -pattern_type glob -i "$d/p_*.png" -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -movflags +faststart -color_primaries bt709 -color_trc bt709 -colorspace bt709 -vf "scale=out_color_matrix=bt709:out_range=tv" $d/film.mp4 && ls -la $d/film.mp4 ;;
esac
echo "finished $what $m"
