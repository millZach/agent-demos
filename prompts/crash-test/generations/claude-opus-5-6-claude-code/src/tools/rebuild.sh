#!/bin/bash
# On a fresh Linux machine with an NVIDIA card:  bash tools/rebuild.sh [step ...]      steps: env parts break steel soft sound collide check   (default: all)
# Makes everything that is not in this folder: Blender, Python, car, hall pictures, broken pieces, steel, butter and rubber, and all collisions. About 30 minutes with 2 card jobs at once.
# Every step can be repeated by itself. Times and results: logs/rebuild.txt, details: logs/rebuild_<step>.txt
H=$(cd "$(dirname "$0")/.." && pwd); [ "$H" = /work/crash ] || { mkdir -p /work; ln -sfn "$H" /work/crash; }
cd /work/crash || exit 2; mkdir -p logs notes tmp/gate/wait cache/parts cache/frac cache/steel_raw cache/soft_raw cache_final parts out/lead sound/out
[ -s notes/SLOTS ] || echo "2   card jobs at once for the whole project" > notes/SLOTS
J=$(nproc); [ $J -gt 12 ] && J=12; J=${JOBS:-$J}; R=logs/rebuild.txt; B="nice -n 10 blender -b --factory-startup"; P=${PY:-/work/crash/py/bin/python}
say() { echo "$(date -u +%T) $*" | tee -a $R; }
step() { local n=$1 t=$SECONDS; shift; say "$n ..."; if "$@" > logs/rebuild_$n.txt 2>&1; then say "$n ok, $((SECONDS - t)) s"; else say "$n FAILED after $((SECONDS - t)) s, see logs/rebuild_$n.txt"; tail -n 5 logs/rebuild_$n.txt; return 1; fi; }
have() { for f in "$@"; do [ -s "$f" ] || { echo "MISSING $f"; return 1; }; done; }

env_() {
  command -v gpu > /dev/null || { printf '#!/bin/bash\n# no card queue on this machine: just run it\nexec "$@"\n' > /usr/local/bin/gpu; chmod +x /usr/local/bin/gpu; }
  for c in xz curl ffmpeg git; do command -v $c > /dev/null || { apt-get update -q; apt-get install -y -q xz-utils curl ffmpeg git libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libxkbcommon0 libsm6 libice6; break; }; done
  blender --version 2> /dev/null | grep -q "5\.2\.1" || { mkdir -p /opt; curl -sfL --retry 3 https://download.blender.org/release/Blender5.2/blender-5.2.1-linux-x64.tar.xz | tar -xJ -C /opt; ln -sfn /opt/blender-5.2.1-linux-x64/blender /usr/local/bin/blender; }
  blender --version | head -1 | grep "5\.2\.1" || { echo "Blender 5.2.1 does not start"; ldd /opt/blender-5.2.1-linux-x64/blender | grep "not found"; return 1; }
  [ -x $P ] || python3 -m venv py || { apt-get install -y -q python3-venv; python3 -m venv py; }
  local I="$P -m pip install -q --disable-pip-version-check"; command -v uv > /dev/null && I="uv pip install -q --python $P"          # uv shares downloads between projects
  $I numpy scipy opencv-python-headless pillow matplotlib warp-lang manifold3d trimesh pymeshlab soundfile & local a=$!
  $P -c 'import torch' 2> /dev/null || $I torch --index-url https://download.pytorch.org/whl/cpu || return 1; wait $a || return 1          # only soft/post.py needs it; the small version for the processor (DEV=cpu), the one for cards is 3 GB
  $P -c "import numpy, scipy, cv2, PIL, warp, manifold3d, trimesh, pymeshlab, soundfile, torch; print('python ok, warp', warp.__version__, 'numpy', numpy.__version__, 'torch', torch.__version__)"
}
build() { local n=$1; shift; "$@" 2>&1 | grep -v -E '^Blender|^Read|^$' | tail -n 6; $B -t 2 -P tools/check.py -- $n 2>&1 | grep -E 'XX|CHECK|parts'; have parts/$n.blend; }
body_() { rm -f parts/body_try.blend parts/body.blend; $B -t 8 --python-exit-code 3 -P body/build.py || return 1; [ -e parts/body_try.blend ] && mv parts/body_try.blend parts/body.blend; build body true; }
mech_() { local k; for k in engine wheels chassis; do (cd mech; $P $k.py) & done; wait; have cache/mech_engine.npz cache/mech_wheels.npz cache/mech_chassis.npz && build mech $B --python-exit-code 3 -P mech/pack.py; }
cabin_() { $B -P cabin/floor.py > /dev/null 2>&1; have cabin/floor.npz && build cabin $B -t 8 --python-exit-code 3 -P cabin/cabin.py; }
dummy_() { build dummy $B -t 8 --python-exit-code 3 -P cabin/dummy.py; have notes/head_pivot.json || echo "no notes/head_pivot.json, film.py uses its own number"; }
tex_() { $P look/tex.py && ls look/tex; }
parts_() { step body body_ & local a=$!; step tex tex_ & local b=$!; step dummy dummy_ & local c=$!; step mech mech_ && step cabin cabin_; local r=$?; wait $a && wait $b && wait $c && [ $r = 0 ]; }
break_() { $B -t 8 -P frac/extract.py -- body mech cabin dummy && OMP_NUM_THREADS=1 nice -n 10 $P frac/shatter.py --jobs $J && have cache/frac/glass.npz cache/frac/wood.npz cache/frac/ice.npz; }
steel_() { local r=${STEEL:-v3}; bash steel/build.sh $r && have cache_final/steel_$r/pos.npy && ln -sfn $PWD/cache_final/steel_$r cache/steel.new && rm -rf cache/steel && mv -T cache/steel.new cache/steel; }
soft_() { $P -c 'import torch; raise SystemExit(not torch.cuda.is_available())' 2> /dev/null || export DEV=cpu; bash soft/run.sh f && have cache/butter/pos.npy cache/rubber/pos.npy && rm -rf /dev/shm/crash_soft/f; }
sound_() { local m; for m in mix_A mix_B mix_C effects; do [ -s sound/out/$m.wav ] || ffmpeg -v error -y -i sound/out/$m.m4a sound/out/$m.wav; done; have sound/out/mix_A.wav sound/out/mix_B.wav sound/out/mix_C.wav; }          # good enough for previews; for the final: bash sound/build.sh
collide_() { WHO=crash-collide tools/gate gpu $P frac/balls.py && WHO=crash-collide tools/gate gpu $P frac/hit.py && $P frac/lens_fix.py '' && have cache/frac/hit_glass_d.npy cache/frac/hit_wood_d.npy cache/frac/hit_ice_d.npy cache/frac/hit_dummy.npz && rm -f cache/frac/plan_* cache/frac/run_* cache/frac/run*_?.npy; }          # needs break, steel and soft
check_() { $P - <<'PY'
import numpy as np, json, os
bad = 0
for z in ('glass', 'wood', 'ice'):
    d = np.load(f'cache/frac/{z}.npz', allow_pickle=True); n = {k: d[k].shape for k in d.files if hasattr(d[k], 'shape')}; print(z, 'pieces', max((s[0] for k, s in n.items() if k.startswith(('c', 'p')) and s), default=0), 'arrays', len(n))
for z, t0, t1 in (('steel', 1.4, 40), ('butter', 28.0, 42.6), ('rubber', 34.0, 42.6)):
    t = np.load(f'cache/{z}/t.npy'); p = np.load(f'cache/{z}/pos.npy', mmap_mode='r'); f = all(np.isfinite(p[i]).all() for i in (0, len(t) // 3, len(t) // 2, len(t) - 1)); ok = f and len(p) == len(t) and abs(t[0] - t0) < .06 and abs(t[-1] - t1) < .1; bad += not ok
    print(z, p.shape, f'{t[0]:.2f} to {t[-1]:.2f} s', 'finite' if f else 'NOT FINITE', 'ok' if ok else 'WRONG')
raise SystemExit(bad)
PY
}
S=${*:-env parts break steel soft sound collide check}; say "=== rebuild: $S ($(nproc) cores, $J used)"; has() { [[ " $S " == *" $1 "* ]]; }
has env && { step env env_ || exit 1; }; for k in body tex dummy mech cabin; do has $k && { step $k ${k}_ || exit 1; }; done; has parts && { parts_ || { say "car parts incomplete, stopping"; exit 1; }; }; F=0; K=()
for k in break steel soft sound; do has $k && { step $k ${k}_ & K+=($!); }; done; for p in "${K[@]}"; do wait $p || F=1; done
has collide && { step collide collide_ || F=1; }
has check && { step check check_ || F=1; cat logs/rebuild_check.txt; }; [ $F = 0 ] && say "ALL DONE" || say "SOMETHING FAILED"; exit $F
