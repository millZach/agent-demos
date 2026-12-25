#!/bin/bash
# start_here.sh : from an empty rented machine to the finished film with one command. Safe to call again: goes on where it stopped.
#   PER_CARD=2   programs on each card      END="2026-12-25 11:25 UTC"   last picture      ONLY=build   stop before the final
# Unpacked into /root/work/christmas. Log: /root/work/christmas/build/all.log   State: build/state.txt   Stop: touch build/STOP
C=/root/work/christmas; cd $C || exit 1; mkdir -p build/ok build/fail build/log tmp /root/done/christmas; exec 7>build/lock; flock -n 7 || { echo "runs already"; exit 0; }; exec > >(tee -a build/all.log) 2>&1
say(){ echo "$(date -u +%H:%M:%S) $*"; }; say "START cards $(nvidia-smi -L | wc -l), processors $(nproc), memory $(free -g | awk '/Mem/{print $2}') GB"; export PATH=$PATH:$C/build/bin WHO=christmas PER_CARD=${PER_CARD:-2} OPENBLAS_NUM_THREADS=12
ok(){ [ -f build/ok/$1 ]; }; rm -f build/fail/* build/STOP
# need a b c : waits until these parts stand; fails when one of them has failed for good
need(){ for x in "$@"; do until ok $x; do [ -f build/fail/$x ] && return 1; [ -f build/STOP ] && return 1; sleep 1; done; done; }
# part <name> <file that must be new> <command> : one try, one more try, then a note in build/fail
part(){ local n=$1 f=$2 t0=$(date +%s); shift 2; ok $n && return 0; for k in 1 2; do ( eval "$*" ) > build/log/$n.$k.txt 2>&1 < /dev/null 7>&-; local e=$?; if [ $e = 0 ] && [ -s "$f" ]; then touch build/ok/$n; say "stands: $n, $(( $(date +%s) - t0 )) s, $(du -shc $f | tail -1 | cut -f1)"; return 0; fi; say "try $k of $n failed ($e): $(grep -aE 'Error|error|No such' build/log/$n.$k.txt | grep -v HIP | tail -1 | cut -c1-200)"; done; touch build/fail/$n; say "FAILED: $n, see build/log/$n.2.txt"; return 1; }
B="blender -b --factory-startup --python-exit-code 3"
# ---- tools; torch (big) on its own, only the cloth and the breath of the ridge wait for it
pipi(){ python3 -m pip install -q --break-system-packages "$@" || python3 -m pip install -q "$@"; }
torch_(){ set -e; until [ -f $C/build/ok/tools ]; do [ -f $C/build/fail/tools ] && exit 1; sleep 1; done; T='import torch; assert torch.cuda.is_available(); torch.ones(9).cuda().sum().item(); print("torch", torch.__version__)'; python3 -c "$T" 2>/dev/null || pipi torch; python3 -c "$T" > $C/build/torch.txt; }
tools(){ set -e; export DEBIAN_FRONTEND=noninteractive; need_apt=""; mkdir -p $C/build/bin; for q in ffmpeg xz-utils unzip curl tmux time libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libgl1 libegl1 python3-pip python3-numpy python3-pil python3-scipy; do dpkg -s $q > /dev/null 2>&1 || need_apt="$need_apt $q"; done
  [ -z "$need_apt" ] || { apt-get -o DPkg::Lock::Timeout=400 update -q || true; apt-get -o DPkg::Lock::Timeout=400 install -y -q --no-install-recommends $need_apt; }
  # Blender and gpu come from the machine's manager (/root/kit); wait up to 6 minutes for them, otherwise take own copies in own folders and never write over theirs
  bl(){ for x in /root/blender-5.2.1-linux-x64/blender $C/build/blender-5.2.1-linux-x64/blender $(command -v blender); do $x --version 2>/dev/null | grep -q "Blender 5.2.1" && { echo $x; return 0; }; done; return 1; }
  for i in $(seq 180); do bl > /dev/null && command -v gpu > /dev/null && break; [ -d /root/kit ] || [ $i -lt 30 ] || break; sleep 2; done
  if ! bl > /dev/null; then cd $C/build; curl -fsSL -o b.tar.xz https://download.blender.org/release/Blender5.2/blender-5.2.1-linux-x64.tar.xz; tar xf b.tar.xz; rm b.tar.xz; cd $C; fi
  command -v blender > /dev/null || ln -sf $(bl) $C/build/bin/blender; for t in gpu room; do command -v $t > /dev/null || { cp $C/build_tools/$t $C/build/bin/$t; chmod +x $C/build/bin/$t; }; done
  python3 -c "import PIL, numpy, scipy" 2>/dev/null || pipi numpy pillow scipy; python3 -c "import PIL, numpy, scipy"; blender --version | head -1 > $C/build/tools.txt; }
part tools build/tools.txt tools & part torch build/torch.txt torch_ & part assets star/dl/hbm/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend python3 build_tools/assets.py $C & 
need tools assets || { say "STOPPED: tools or downloads failed"; exit 1; }
say "tools and models are here"; mkdir -p star/tmp ridge/tmp ridge/smoke w_{ice,harbour,ginger,desert,train,balloon,lagoon,workshop,carousel,moon}/{tmp,cache,looks,tex} w_workshop_parts/tmp film/cards film/tmp/preview valley tree
R=$C
# ---- tree, valley
( part tree tree/tree.blend "cd $R/tree && nice $B -t 16 -P tree.py" && { part lights tree/lights.blend "cd $R/tree && nice $B -t 8 -P lights.py" & part clumps valley/clumps.blend "cd $R/valley && $B -t 8 -P clumps.py" & wait; } ) &
part valley valley/valley.blend "cd $R/valley && $B -t 8 -P valley.py" & part snowfall valley/snowfall.blend "cd $R/valley && $B -t 8 -P snowfall.py" &
# the extra globes (film/extras.py) need the cards of all ten worlds: prepare.sh builds them after the cards
# ---- star: blanket and three pieces of clothing are real cloth runs (the slowest part of all, 9 to 15 minutes)
part blanket star/blanket.npy "cd $R/star && $B -t 8 -P blanket.py" &
for w in jumper trousers; do part cloth_$w star/cloth_$w.npy "cd $R/star && $B -t 12 -P cloth.py -- --what $w" & done; part cloth_pyjamas star/cloth_pyjamas.npy "cd $R/star && $B -t 16 -P cloth.py -- --what pyjamas --a 30.0 --self 0 --quality 5 --cq 2" &
( need blanket cloth_jumper cloth_trousers cloth_pyjamas && part reach star/reach.npy "cd $R/star && $B -t 8 -P sweep.py" && part star star/star.blend "cd $R/star && $B -P build.py -- --out star.blend" ) &
# ---- ridge: coat, hat and sack are cloth on the card, the breath is simulated smoke
drape(){ need torch && part drape_$1 ridge/tmp/$1.npz "cd $R/ridge && $B -t 8 -P coat.py -- --what $1 && gpu python3 drape.py tmp/$1_in.npz tmp/$1.npz $2"; }
drape coat "grav=.9 it=60 steps=420 bend=.22" & drape hat "grav=.6 it=60 steps=300 bend=.25" & drape sack "grav=1.6 it=60 steps=300 bend=.35" &
( need torch && part breath ridge/smoke/b_3035.vdb "cd $R/ridge && gpu python3 breathsim.py sim && $B -t 4 -P breathsim.py -- vdb && mv smoke_next/*.vdb smoke/ && [ \$(ls smoke/*.vdb | wc -l) = 336 ]" ) &
( need drape_coat drape_hat drape_sack breath && part ridge ridge/ridge.blend "cd $R/ridge && $B -t 16 -P build.py -- --out ridge.blend" ) &
# ---- ten worlds
part w_ice w_ice/world.blend "cd $R/w_ice && $B -t 16 -P build.py -- --out world.blend" &
part w_harbour w_harbour/world.blend "cd $R/w_harbour && gpu $B -t 12 -P pano.py && $B -t 16 -P build.py" &
part w_ginger w_ginger/world.blend "cd $R/w_ginger && python3 static.py && $B -P build.py" &
part w_train w_train/world.blend "cd $R/w_train && $B -t 16 -P build.py -- --out world.blend" &
part w_carousel w_carousel/world.blend "cd $R/w_carousel && $B -t 16 -P build.py -- --out world.blend" &
part w_moon w_moon/world.blend "cd $R/w_moon && $B -t 16 -P build.py -- --out world.blend" &
part w_balloon w_balloon/world.blend "cd $R/w_balloon && $B -P clouds.py && $B -P build.py" &
part w_lagoon w_lagoon/world.blend "cd $R/w_lagoon && $B -P cloud.py && { gpu $B -t 12 -P far.py -- --state 1 --w 2560 --samples 96 & gpu $B -t 12 -P far.py -- --state 0 --w 2560 --samples 96 & wait; } && $B -t 16 -P build.py" &
part w_workshop w_workshop/world.blend "cd $R/w_workshop_parts && $B -t 16 -P pelves.py -- --toys all --out parts.blend && cp parts.blend ../w_workshop/parts_copy.blend && cd ../w_workshop && $B -t 16 -P build.py -- --out world.blend" &
( part camel w_desert/camel.npz "cd $R/w_desert && $B -P ../build_tools/camel_npz.py" & part d_sky w_desert/sky2.exr "cd $R/w_desert && $B -P paint.py -- sky" & part d_cut w_desert/cut_h.exr "cd $R/w_desert && $B -P paint.py -- cut" & part wisps w_desert/wisps/f_2600.vdb "cd $R/w_desert && $B -P wisps.py -- $R/w_desert/wisps 215 && $B -P loop.py" & need camel d_sky d_cut wisps && part w_desert w_desert/world.blend "cd $R/w_desert && $B -P build.py -- world.blend" ) &
ALL="tree lights valley snowfall clumps star ridge w_ice w_harbour w_ginger w_desert w_train w_balloon w_lagoon w_workshop w_carousel w_moon"
while :; do n=0; for x in $ALL; do ok $x && n=$((n+1)); done; echo "$(date -u +%H:%M:%S) parts $n of $(echo $ALL | wc -w), missing: $(for x in $ALL; do ok $x || echo -n "$x "; done) failed: $(ls build/fail | tr '\n' ' ')" > build/state.txt; [ $n = $(echo $ALL | wc -w) ] && break; [ -f build/STOP ] && { say "STOP, waiting for the programs that still run"; wait $(jobs -p); exit 1; }; [ -n "$(ls build/fail)" ] && [ $(jobs -r | wc -l) = 0 ] && { say "STOPPED, parts failed: $(ls build/fail | tr '\n' ' ')  (repair, then call start_here.sh again)"; exit 1; }; sleep 3; done
say "all parts stand"
# ---- cards of the ten globes, frozen copy, reference pictures out of the approved preview
part frozen film/tmp/preview/snap/film/film.py "cd $R/film && ./prepare.sh $R/film/tmp/preview" || exit 1
part refs film/tmp/preview/film_3560.png "cd $R/film/tmp/preview && ffmpeg -v error -y -i $R/build_tools/preview_ref.mp4 r_%05d.png && python3 $R/build_tools/refs.py" || exit 1
# ---- twelve pictures over the whole film against the approved preview: numbers and a sheet with pairs
part compare build/compare.jpg "python3 build_tools/compare.py" ; cat build/compare.txt 2>/dev/null
[ "$ONLY" = build ] && { say "ONLY=build: the final is not started"; exit 0; }
if ! tail -1 build/compare.txt | grep -q "^SAME"; then say "the comparison is not clean: look at build/compare.jpg. Goes on by itself in 12 minutes, stop with: touch build/HOLD, go on at once: touch build/GO"; for i in $(seq 144); do [ -f build/GO ] && break; while [ -f build/HOLD ]; do sleep 5; done; sleep 5; done; fi
say "the final starts"; cd film; if [ -f final/lock ] && ! flock -n final/lock true; then say "ending the early part of the drawing"; touch final/STOP; flock -w 120 final/lock true; fi; export PLACES=$(( $(nvidia-smi -L | wc -l) * PER_CARD )) END="${END:-2026-12-25 11:25 UTC}" NREF=1750; tail -1 ../build/compare.txt | grep -q "^SAME" || export LOOSE=2.5; exec 7>&-; ./night.sh real "Start the final (the owner, written in the thread at 20:02 on Dec 24; rebuilt after the machine was lost)"
