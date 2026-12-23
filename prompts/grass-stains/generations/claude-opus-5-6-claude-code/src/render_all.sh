#!/bin/bash
# Grass Stains: renders a range in resumable pieces, then the phone look, then the film. Run from /work/grass/film.
# bash src/render_all.sh <name> <WxH> <spp> <density> [from] [to] [frames per piece] [pieces at once] [extra film.py options]
# Pictures already there are kept, so the same command continues after a stop. Every piece loads the scene once (about 25 s) and waits its turn in the shared queue.
export LIGHT STEP; name=$1; size=$2; spp=$3; dens=$4; a=${5:-0}; b=${6:-1440}; n=${7:-12}; par=${8:-6}; shift 8 2>/dev/null; mkdir -p out/$name logs/$name
piece() { f=$1; e=$((f + n < b ? f + n : b)); for try in 1 2 3; do WHO=grass-film gpu blender -b --factory-startup -t 12 --python-exit-code 3 -P src/film.py -- --frames $f:$e:${STEP:-1} --size $size --spp $spp --density $dens --skip --out out/$name "${@:2}" > logs/$name/$(printf %04d $f).log 2>&1 && return 0; echo "piece $f failed, try $try: $(grep -m1 -i 'error' logs/$name/$(printf %04d $f).log)"; sleep 5; done; return 1; }
export -f piece; export name size spp dens b n
seq $a $n $((b - 1)) | xargs -P $par -I{} bash -c 'piece "$@"' _ {} "$@"
have=$(ls out/$name/[0-9]*.exr 2>/dev/null | grep -vc part); echo "pictures: $have of $((b - a))"
