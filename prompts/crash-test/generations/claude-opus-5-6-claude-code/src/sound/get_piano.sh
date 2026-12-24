#!/bin/bash
# On the render machine: the grand of version C, Steinway B from the Versilian Community Sample Library (CC0) -> lib/steinway, measured into steinway.json
cd /work/crash/sound; mkdir -p lib/steinway dl; [ -s dl/vcsl.json ] || curl -s "https://api.github.com/repos/sgossner/VCSL/git/trees/master?recursive=1" -o dl/vcsl.json
python3 -I -c "
import json,re,urllib.parse
for x in json.load(open('dl/vcsl.json'))['tree']:
    m=re.search(r'Steinway B/NoSus/JHPiano_NoSus_Close_([A-G]#?)(-?\d)_vl(\d)_rr1.wav',x['path'])
    if m and 0<=int(m[2])<=6: print(urllib.parse.quote(x['path']),m[1].replace('#','s')+m[2]+'v'+m[3]+'.wav')" | xargs -P 10 -L 1 sh -c '[ -s lib/steinway/$1 ] || { curl -sf --retry 3 -m 60 -o lib/steinway/$1.part https://raw.githubusercontent.com/sgossner/VCSL/master/$0 && mv lib/steinway/$1.part lib/steinway/$1; } || echo fail $1'
../py/bin/python - <<P
import glob, re, json, numpy as np, soundfile as sf
S = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11); o = []
for f in sorted(glob.glob('lib/steinway/*.wav')):
    m = re.search(r'/([A-G])(s?)(\d)v(\d)', f); x, sr = sf.read(f, dtype='float32', always_2d=True); g = 12 * (int(m[3]) + 1) + S[m[1]] + (m[2] != ''); e = np.abs(x).max(1); i = max(0, int(np.argmax(e > e.max() * .08)) - int(.002 * sr)); y = x[i + sr // 12:i + sr // 12 + int(1.6 * sr)].mean(1); n = 1 << 19; A = np.sqrt(np.abs(np.fft.rfft(y * np.hanning(len(y)), n))); best = []
    for sh in (-12, 0, 12): c = np.arange(-60, 61); F = 440 * 2 ** ((g + sh - 69) / 12) * 2 ** (c / 1200); q = sum(np.interp(F * h * n / sr, np.arange(len(A)), A) for h in (1, 2, 3, 4, 5)); sub = sum(np.interp(F * (h - .5) * n / sr, np.arange(len(A)), A) for h in (1, 2, 3)); k = int(np.argmax(q)); best.append((float(q[k] - sub[k]), sh, int(c[k])))
    o.append(dict(f=f, g=g, v=int(m[4]), i=i, sr=sr, sh=max(best)[1], c=[b[2] for b in best], pk=float(e.max()), n=len(x) / sr))
json.dump(o, open('steinway.json', 'w')); print(len(o), 'files, notes', sorted({s['g'] for s in o}), 'sr', {s['sr'] for s in o}, 'octave shift votes', {k: sum(s['sh'] == k for s in o) for k in (-12, 0, 12)}, 'cents', [s['c'][1] for s in o if s['v'] == 3], 'peak dB by layer', {v: round(float(np.median([20 * np.log10(s['pk']) for s in o if s['v'] == v])), 1) for v in (2, 3, 4)}, 'length', round(min(s['n'] for s in o), 1), 'start ms', round(max(s['i'] / s['sr'] for s in o) * 1000))
P
