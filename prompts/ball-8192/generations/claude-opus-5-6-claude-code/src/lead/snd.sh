#!/bin/bash
# snd.sh <data set> <burst run> : sound events again from the film data, then effects and mix with music A -> sound/out/mix_A_<data set>.wav (own name per data set, so that no film can get another film's sound).
# The music (stems/music_A.wav) hangs only on the hits and on the slow motion: it is kept if both are the same as in stems/music_A.json, otherwise this stops (then: fetch/again.py for the recordings and music.py A).
cd /root/work/ball/sound; P=/root/tools/py/bin/python; export WHO=ball OPENBLAS_NUM_THREADS=2; mkdir -p raw/fs
for x in 579114 501552; do [ -s raw/fs/$x.mp3 ] || { u=$(grep -ho "\b${x}_[0-9]*\b" fetch/dl[123].sh | head -1 | cut -d_ -f2); curl -s -m 30 -A "Mozilla/5.0" -o raw/fs/$x.mp3 https://cdn.freesound.org/previews/$((x/1000))/${x}_$u-hq.mp3; }; ls -la raw/fs/$x.mp3; done
cd ../lead; $P events.py $1 d3 $2 ../sound/events_$1.json > ../cache/log/events_$1.txt 2>&1; tail -1 ../cache/log/events_$1.txt | cut -c1-400; cd ../sound; cp events_$1.json events.json
$P - <<'PY' || exit 1
import json, os
key = lambda f: (lambda E: [sorted(e['t'] for e in E['events'] if e['kind'] == 'crack'), sorted(E['tracks']['timescale'])])(json.load(open(f)))
if not os.path.exists('stems/music_A.json'): json.dump(key('events_t9_first.json'), open('stems/music_A.json', 'w'))   # the music there was made from the first events of t9
ok = json.load(open('stems/music_A.json')) == json.loads(json.dumps(key('events.json'))); print('music fits these hits:', ok); raise SystemExit(0 if ok else 1)
PY
rm -f out/mix_A.wav; room 3 $P fx.py > tmp/fx.log 2>&1 || { tail -4 tmp/fx.log; exit 1; }; tail -6 tmp/fx.log | cut -c1-200; room 2 $P mix.py A > tmp/xA.log 2>&1; cat tmp/xA.log | cut -c1-300; [ -s out/mix_A.wav ] && mv out/mix_A.wav out/mix_A_$1.wav && echo "SOUND $1 DONE $(date -u +%T)"
