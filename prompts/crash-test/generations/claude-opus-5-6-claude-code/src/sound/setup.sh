#!/bin/bash
# once: fetches only the instrument folders the scores use (about 0.7 GB, RATE per connection, 4 at a time), two measured hall echoes and the piano, measures them. Then: bash build.sh
cd /work/crash/sound; mkdir -p lib/vsco dl out raw; export RATE=${RATE:-600k}; P="nice -n 10 ../py/bin/python"
../py/bin/python -c 'import soundfile, scipy' 2> /dev/null || uv pip install -q --python ../py/bin/python soundfile scipy || exit 1
sed "s|LIB = HERE + '/vsco/VSCO-2-CE-master/'|LIB = HERE + '/lib/vsco/'|; s|spic', 12, .15, .4, 0), vlaT|spic', 12, .15, .4, 0), vlaP=('Strings/Viola Section/pizz', 12, .15, .4, 0), vlaT|" orch_base.py > orch.py; grep -q "vlaP=" orch.py && grep -q "/lib/vsco/" orch.py || { echo "orch.py not adapted"; exit 1; }
[ -s dl/vsco.json ] || curl -sf --retry 3 -m 60 "https://api.github.com/repos/sgossner/VSCO-2-CE/git/trees/master?recursive=1" -o dl/vsco.json
python3 -I - > dl/vsco.txt <<'P'
import json, re, urllib.parse
want = ('Strings/Violin Section/susVib', 'Strings/Violin Section/Trem', 'Strings/Violin Section/Pizz', 'Strings/Viola Section/susvib', 'Strings/Viola Section/trem', 'Strings/Viola Section/pizz', 'Strings/Cello Section/susvib', 'Strings/Cello Section/pizzT', 'Strings/Solo Contrabass/SusVib', 'Strings/Solo Contrabass/Pizz')
for x in json.load(open('dl/vsco.json'))['tree']:
    p = x['path']
    if p.endswith('.wav') and (p.rsplit('/', 1)[0] in want): print(urllib.parse.quote(p))
P
one() { f="lib/vsco/$(python3 -I -c 'import sys, urllib.parse; print(urllib.parse.unquote(sys.argv[1]))' "$1")"; [ -s "$f" ] && exit; mkdir -p "$(dirname "$f")"; curl -sf --retry 4 -m 170 --limit-rate $RATE -o "$f.part" "https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/$1" && mv "$f.part" "$f" || echo "fail $1"; }
export -f one; xargs -P 4 -I{} bash -c 'one "{}"' < dl/vsco.txt & a=$!
{ [ -d lib/cello ] || git clone -q --depth 1 https://github.com/sfzinstruments/karoryfer-bigcat.cello.git lib/cello; } & b=$!
bash get_raw.sh < list_echo.txt & c=$!; wait $a $b $c; bash get_piano.sh
echo "$(wc -l < dl/vsco.txt) string files wanted, $(find lib/vsco -name '*.wav' | wc -l) there; $(ls raw/*.wav | wc -l) echoes"
[ -s cello.json ] || $P cello_index.py > /dev/null
$P - <<'P'
import json, os, sys; sys.path.insert(0, '.')
from multiprocessing import Pool
import orch
use = ('vln', 'vlnT', 'vlnP', 'vla', 'vlaT', 'vlaP', 'vc', 'vcP', 'cb', 'cbP'); jobs = [(n, orch.I[n][0], orch.I[n][1], orch.I[n][4], f) for n in use for f in sorted(os.listdir(orch.LIB + orch.I[n][0])) if f.endswith('.wav')]; out = {k: [] for k in use}
with Pool(16) as p:
    for r in p.imap(orch.one, jobs, 8):
        if r: out[r[0]].append(r[1])
json.dump(out, open('index.json', 'w')); print({k: (min(s['g'] for s in L), max(s['g'] for s in L), len(L)) for k, L in out.items()})
P
$P retune.py
