#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# tools/sail_try.sh <name> [keys of fin_sail.py]   the scrap as a sail: simulated in one short turn on the card, then a quick film of it as a strip in out/roll/<name>_strip.jpg. TURNONLY=<name>: the cloth of another try, only turn and way anew (TRY_TURN, TRY_BUMP)
cd $FILM/projects/tdd-finale; export TDD=$FILM/projects/tdd-finale HOME=$FILM SAIL=1; unset SHOT FLY; n=$1; shift
if [ "${1:-}" != inside ]; then NEED=4000 LIMIT=300 tools/run.sh bash tools/sail_try.sh $n inside "$@" 2>&1 | grep -v -E "^Warp|^   |^Module|^Kernel|^$"; exit; fi; shift
[ -n "${TURNONLY:-}" ] || .venv/bin/python src/fin_sail.py out=$n "$@" | tail -n ${LINES_:-4}; export FLYSIM=${TURNONLY:-$n}; rm -rf out/roll/$n; .venv/bin/python src/fin_roll.py w=1280 from=${FROM:-22.6} to=${TO:-26.6} every=${EVERY:-6} out=out/roll/$n | tail -n 1
.venv/bin/python - $n <<'P'
import glob, sys, cv2, numpy as np
f = sorted(glob.glob(f'out/roll/{sys.argv[1]}/p_*.png')); s = []
for p in f:
    v = cv2.imread(p); h = v.shape[0]; v = v[:int(h * .62), int(v.shape[1] * .30):int(v.shape[1] * .85)]; cv2.putText(v, f"{(int(p[-8:-4]) - 1) / 30:.2f}", (8, 26), 0, .8, (255, 255, 255), 2, cv2.LINE_AA); s.append(v)
s += [s[-1] * 0] * (-len(s) % 5); cv2.imwrite(f'out/roll/{sys.argv[1]}_strip.jpg', np.vstack([np.hstack(s[i:i + 5]) for i in range(0, len(s), 5)]), [cv2.IMWRITE_JPEG_QUALITY, 86]); print(len(f), 'pictures')
P
echo "sail_try all done"
