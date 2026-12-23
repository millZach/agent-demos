"""My bowed string beside real ones: harmonics, noise between them, movement of pitch"""
import re, html, urllib.parse, urllib.request, time
from core import *
UA = {'User-Agent': 'Mozilla/5.0'}; W = f'{CACHE}/web'; L = []
if not os.path.exists(f'{W}/cello2.json'):
    for q in ('cello', 'cello long', 'violin note'):
        h = urllib.request.urlopen(urllib.request.Request('https://freesound.org/search/?' + urllib.parse.urlencode({'q': q, 'f': 'license:"Creative Commons 0" duration:[2 TO 25]'}), headers=UA), timeout=25).read().decode(); time.sleep(1.2)
        for b in h.split('class="bw-player"')[1:]: g = lambda n: html.unescape((re.search(rf'data-{n}="([^"]*)"', b) or [0, ''])[1]); L.append((g('sound-id'), g('title'), g('duration'), g('ogg').replace('-lq', '-hq')))
    json.dump(L, open(f'{W}/cello2.json', 'w'))
L = json.load(open(f'{W}/cello2.json')); print(len(L), [(a, b[:34]) for a, b, _, _ in L][:24]); import subprocess
def an(x, name):
    x = x - x.mean(); n = 1 << 16; k = max(0, len(x) // 2 - n // 2); s = x[k:k + n]
    if len(s) < n: return
    S = np.abs(np.fft.rfft(s * np.hanning(n))); f = np.fft.rfftfreq(n, 1 / SR); c = np.arange(55, 500, .25); I = lambda q: np.interp(q, f, gaussian_filter1d(S, 2)); sc = sum(np.log(I(c * h) + 1e-9) for h in range(1, 9)) - sum(np.log(I(c * (h + .5)) + 1e-9) for h in range(1, 9)); f0 = c[np.argmax(sc)]
    H = np.array([S[(f > f0 * (h - .12)) & (f < f0 * (h + .12))].max() for h in range(1, 17)]); N = np.array([np.sqrt(np.mean(S[(f > f0 * (h + .35)) & (f < f0 * (h + .65))] ** 2)) for h in range(1, 17)]); print(f'{name:38s} f0 {f0:6.1f}  harmonics dB', np.round(20 * np.log10(H / H.max())).astype(int), ' noise under them dB', np.round(20 * np.log10(N / H)).astype(int)[[1, 4, 8, 12]])
n = 0
for i, t, d, u in L:
    if n >= 7 or not re.search('cello|violin', t, re.I) or re.search('pizz|loop|pluck|hit|synth', t, re.I): continue
    w = f'{DL}/{i}.wav'
    if not os.path.exists(w): open(f'{DL}/{i}.ogg', 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25).read()); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{DL}/{i}.ogg', '-t', '25', '-ar', '48000', '-ac', '2', w])
    an(rec(int(i)), i + ' ' + t[:28]); n += 1
src = open(f'{ROOT}/src/sound/music.py').read(); exec(src[:src.index('# ---------------------------------------------------------------- the opening')].replace('from core import *', '').replace('@njit(cache=True)', '@njit'))
for nt in ('D2', 'A2', 'A3', 'C#5'):
    for pl in (1, 3): B = Bus('x'); bowed(rng('s', nt), hz(nt), 0, 3, .4, .5, 0, .4, 0, 0, pl); an(B.dry[:int(3 * SR)].mean(1).astype(float), f'mine {nt}, {pl} players')
