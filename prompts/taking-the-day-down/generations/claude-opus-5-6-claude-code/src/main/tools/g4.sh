#!/usr/bin/env bash
: "${FILM:?run setup.sh first, then: export FILM=<its folder>}"
# The final way of the silk as one movement, the snag drawn tight, the first ten seconds made ready for Blender, four test pictures.
# The hem of so big a cloth waves differently on every machine and after every small change, so the horn sometimes finds it 30 m too high. Try the first five seconds until the horn has it well, keep that moment, go on from there. All in one turn on the card.
cd $FILM/projects/taking-the-day-down; export SHOT=ridge FLY=whole SPARE=.18,.07,.04; quiet() { grep --line-buffered -v -E "^Warp|^   |^Module|^Kernel|^$"; }
if [ "${1:-}" = move ]; then
  first() { .venv/bin/python src/journey.py tag=g4a each=2 end=5.45 save=5.0 high=60 rest=$1 > logs/g4_try.log 2>&1; }
  best= low=41 lowest=; for try in 1 1.12 .88 1.24 .76 1.36 .64; do          # how long the cloth settles before it starts
    first $try
    up=$(sed -n 's/.*caught by -62, [0-9]* m from the hem, \(-\{0,1\}[0-9]*\) m above it.*/\1/p' logs/g4_try.log); echo "settled for $try s: the hem passed ${up:-?} m above the tip"
    [ -n "$up" ] && [ "$up" -ge 8 ] && [ "$up" -le 26 ] && { best=$try; break; }
    [ -n "$up" ] && [ "$up" -ge 8 ] && [ "$up" -lt $low ] && low=$up lowest=$try
  done
  [ -z "$best" ] && [ -n "$lowest" ] && { best=$lowest; echo "none between 8 and 26 m: takes the lowest, $low m; src/snag.py puts the rest right"; first $best; }
  [ -n "$best" ] || { echo "no good catch, stopped"; exit 1; }
  .venv/bin/python src/journey.py tag=g4 each=2 high=60 resume=g4a:5.0 save=8.0,12.6,15.6 2>&1 | quiet
  .venv/bin/python src/taut.py g4 r0=230 2>&1 | quiet; exit 0
fi
[ -n "${SKIP:-}" ] || { NEED=7000 tools/run.sh bash tools/g4.sh move; grep -q "slips off -62" logs/g4.log || { echo "no snag, stopped"; exit 1; }; echo "movement g4 stands"; }
tools/film.sh prep g4 "since=0 until=10.6"
mkdir -p out/look_g4; tools/film.sh draw g4 "w=1920 spp=48 pick=200,216,178,228" out/look_g4
echo "g4 all done"
