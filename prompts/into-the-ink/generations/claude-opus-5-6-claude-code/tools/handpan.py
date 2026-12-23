"""The soundtrack, played by the drops. Every landing in the film strikes its own note on a real handpan (twelve recorded notes of one instrument, C3 to A4), and soft notes keep the rhythm flowing in between.
python tools/handpan.py out/sound-H.wav      (needs numpy, scipy, ffmpeg)"""
import os, re, subprocess, sys, tempfile, wave
import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d
sys.path.insert(0, 'src'); import scene as M
SR = 48000; DUR = 30; N = DUR * SR; t = np.arange(N) / SR; BEAT, T0 = M.BEAT, M.T0; rg = np.random.default_rng(11); fr = np.fft.rfftfreq(N, 1 / SR)
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, 'f4').astype(float)
def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def add(y, s, when, gain, pan=0.): k = (int(round(when * SR)) + np.arange(len(s))) % N; a = (np.clip(pan, -1, 1) + 1) * np.pi / 4; np.add.at(y, k, s[:, None] * gain * np.sqrt(2) * np.array([np.cos(a), np.sin(a)]))
def lowpass(x, f, n=2): L = len(x); F = np.fft.rfftfreq(2 * L, 1 / SR); return np.fft.irfft(np.fft.rfft(x, 2 * L, axis=0) * (1 / (1 + (F / f) ** (2 * n))).reshape((-1,) + (1,) * (x.ndim - 1)), 2 * L, axis=0)[:L]
def play(s, r): i = np.arange(0, len(s) - 1, r); k = i.astype(int); return s[k] * (1 - (i - k)) + s[k + 1] * (i - k)
def hall(x, rate, tone, L=4.5):
    n = int(L * SR); ir = rg.standard_normal((n, 2)) * (np.exp(-np.arange(n) / SR * rate) * np.minimum(1, np.arange(n) / (SR * .012)))[:, None]; F = np.fft.rfft(ir, N, axis=0) * (1 / (1 + (fr / tone) ** 2) * (fr > 110))[:, None]; e = np.sqrt((np.fft.irfft(F, N, axis=0) ** 2).sum(0)); return np.fft.irfft(np.fft.rfft(x, axis=0) * F, N, axis=0) / e
# ---------- the instrument
FILE = dict(C3=587412, D3=587418, E3=587413, F3=587414, G3=587415, A3=587411, C4=587417, D4=587407, E4=587410, F4=587408, G4=587409, A4=587416); NOTES = list(FILE); LOW = {'C3', 'D3', 'E3', 'F3', 'G3'}; HARD, SOFT, TAP = {}, {}, {}
for n, i in FILE.items():
    x = load(f'sfx/handpan/fs{i}.mp3'); e = np.sqrt(uniform_filter1d(x ** 2, 96)); on = int(np.argmax(e > .3 * e.max())); x = x[max(on - 96, 0):]; x = x[:int(5.5 * SR)]; f = min(len(x), int(1.2 * SR)); x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2; x[:48] *= np.linspace(0, 1, 48)
    x /= np.sqrt((x[:int(.35 * SR)] ** 2).mean()); HARD[n] = x; SOFT[n] = lowpass(x, 1500 if n in LOW else 2300, 1) * .9; k = int(.075 * SR); TAP[n] = lowpass(x[:k] * np.linspace(1, 0, k) ** 2, 3500, 1)
def strike(y, n, when, v, pan=0.):      # soft strokes are duller, as on the real thing
    h = float(np.clip((v - .25) / .6, 0, 1)); add(y, HARD[n] * h + SOFT[n] * (1 - h), when - .002, .11 * v, pan)
# ---------- the score. One line per beat: the notes of the landing (one group per step, + means struck together), then the soft notes that follow on the remaining quarters of the beat
SCORE = """
0  D3                          | . . A3
1  D3+A3 D4                    | . . .
2  A3 C4 F4                    |
3  A3 D4 E4 F4                 |
4  F3+C4+F4+A4                 | C4 F4 E4
5  F3+A4 G4 F4 C4              |
6  A3+F4 G4                    | C4 . F4
7  C4 F4 G4 A4                 |
8  C3+G3+E4+G4                 | E4 D4 C4
9  C3+G4 E4 D4 C4              |
10 G3+E4 G4                    | D4 . E4
11 A4 G4 E4 D4                 |
12 G3+D4+G4                    | A3 D4 G4
13 D3+A3+D4+F4+A4 A4 F4        | . D4 E4
14 D3+D4 F4 A4 G4              |
15 F4 E4 D4 A3                 |
16 F3+A3+C4+F4                 | C4 F4 G4
17 F3+A4 G4 F4 C4              |
18 A3+C4 F4 A4                 |
19 F3+G4 F4 E4 C4              |
20 C3+G3+E4 E4+G4              | D4 . C4
21 G3+E4 G4 A4 G4              |
22 C3+E4 D4 C4 G3              |
23 C4 D4 E4 G4 A4 G4 E4 D4     |
24 G3+D4 G4 A4 G4              |
25 G3+A4 G4 D4 C4              |
26 A3 C4 D4 E4 F4 G4 E4 D4     |
27 C3 D3 E3 F3 G3 A3 C4 D4 E4 F4 G4 A4 |
28 D3+A3+D4+F4+A4              | A3 D4 F4
29 D3+A4 G4 F4 E4              |
30 A3+F4+D4 A4+F4              | E4 . D4
31 G4 F4 E4 D4                 |
32 F3+C4+F4+A4                 | C4 F4 A4
33 F3+C4 F4 G4 A4              |
34 C4+F4 A4+E4                 | G4 . F4
35 A4 G4 F4 E4 D4 C4           |
36 C3+G3+C4+E4+G4              | G3 C4 E4
37 C3+E4 G4 A4 G4              |
38 E4 D4 C4 G3                 |
39 A3+E4+A4                    | C4 D4 E4
40 D3+A3+D4+F4+A4              | A3 D4 E4
41 F4 E4 D4 A3                 |
42 D3+D4 E4 F4 A4              |
43 G4 F4 D4 A3                 |
44 F3+C4 F4 E4 C4              |
45 A3 C4                       |
46 D3+A3 D4                    |
47 A3                          | . . .
"""
y = np.zeros((N, 2)); wet = np.zeros((N, 2)); hits = {h[0]: h for h in M.HITS}; loud = lambda b: float(np.interp(b, [0, 4, 8, 13, 16, 24, 28, 33, 39, 40, 41, 44, 47], [1.05, .95, .92, 1.02, .92, .98, 1.12, 1., .95, 1.25, .74, .74, .6])); STRUCK = []
D = load('sfx/real/water_drops_1.ogg')
def clip(q, a, d): s = q[int(a * SR):int((a + d) * SR)].copy(); f = int(.10 * SR); s[-f:] *= np.linspace(1, 0, f) ** 2; s[:48] *= np.linspace(0, 1, 48); return s / np.abs(s).max()
def onset(s): e = np.sqrt(uniform_filter1d(s ** 2, 96)); return int(np.argmax(e > .35 * e.max())) / SR
PLOP = [clip(D, a, .42) for a in (3.705, 6.575)]; PITCH = {'D4': 293.66, 'F4': 349.23, 'A4': 440., 'C4': 261.63, 'E4': 329.63, 'G4': 392.}; DEEP = {'C3': .5, 'D3': .5, 'F3': .5, 'G3': .5}
for line in SCORE.strip().splitlines():
    head, _, tail = line.partition('|'); b, *groups = head.split(); b = int(b); T = float(M.tb(b)); v0 = loud(b); land = hits.get(b); h = land[4] if land else 1; m = land[3] if land else 0; bar = b % 4 == 0
    if b == 13: when = [T, T + .075, T + .150]      # the two floors that burst open right after
    else: when = [T + BEAT * i / max(len(groups), 1) for i in range(len(groups))]
    if land and b != 13: assert len(groups) == h, (b, len(groups), h)
    for i, (g, w) in enumerate(zip(groups, when)):
        if g == '-': continue
        names = g.split('+'); first = i == 0; v = v0 * (1. if first and bar else .86 if first else (.62 if h >= 8 else .74) + .05 * (i % 2 == 0) + (.012 * i if h == 12 else 0)); side = np.sin(2 * np.pi * (i / max(h, 1) + .13)) * .55 if h > 1 else 0.
        for j, n in enumerate(sorted(names, key=NOTES.index)): strike(y, n, w + .007 * j, v * (1. if len(names) == 1 else .92 if n in LOW else .78), side if len(names) == 1 else -.45 + .9 * j / max(len(names) - 1, 1)); STRUCK.append((w, n))
        if land: k = (b + i) % 2; top = [n for n in names if n in PITCH]; s = play(PLOP[k], PITCH[top[-1]] * 2 / 738.) if top else play(PLOP[k], .8); add(wet, s, w - onset(s), .11 if first else .065, side)      # the drop itself: a real plop, tuned to the same note
    for i, n in enumerate(tail.split()):      # soft notes on the second, third and fourth quarter of the beat
        if n != '.': strike(y, n, T + BEAT * (i + 1) / 4 + rg.normal(0, .003), v0 * (.40 + .08 * (i == 1) + rg.uniform(-.04, .04)), [-.35, .3, -.15][i])
    if b < 40 and h in (1, 2) and b > 1:
        for q in (1, 3): add(y, TAP['A3' if q == 1 else 'E4'], T + BEAT * q / 4 + rg.normal(0, .003), .030 * v0, .5 * (-1) ** q)      # finger taps
for b, n, g in ((13, 'D3', .10), (28, 'D3', .17), (40, 'D3', .15), (4, 'F3', .06), (8, 'C3', .06), (16, 'F3', .07), (32, 'F3', .09), (36, 'C3', .09)): add(y, play(HARD[n], .5), float(M.tb(b)) - .002, g)      # the same note an octave lower under the big moments: slowed down, nothing else
# ---------- a breath in before the big moments: the chord that follows, played backwards through the room
def breath(T, gain, d):
    n = int(d * SR); k = int(round(T * SR)); s = np.zeros((N, 2)); s[:n] = y[(k + np.arange(n)) % N] * np.exp(-t[:n] * 1.3)[:, None]; s = hall(s, 1.6, 4200)[:n][::-1] * (np.linspace(0, 1, n) ** 1.8)[:, None]; e = int(.03 * SR); s[-e:] *= np.cos(np.linspace(0, np.pi / 2, e))[:, None]; s *= .13 / np.sqrt((s[-SR // 2:] ** 2).mean()) * gain; r = np.zeros((N, 2)); r[(k - n + np.arange(n)) % N] = s; return r
y = y + breath(18.0, .50, 2.2) + breath(25.5, .32, 1.8) + breath(8.625, .30, 1.2)
under = np.clip(ss((t - 28.0) / 1.3) + (t < T0) * 1., 0, 1)[:, None]; dry = y + wet; k = int(T0 * SR); y = dry * (1 - under) + np.fft.irfft(np.fft.rfft(dry, axis=0) * (1 / (1 + (fr / 420) ** 4))[:, None], N, axis=0) * under * 1.1      # inside the pupil everything goes under water, until the drop lands
y = y + .30 * hall(y, 2.2, 5200) + .16 * hall(y, .9, 3000, 7.)      # a room around it
# ---------- level and a gentle ceiling
def save(p, y): w = wave.open(p, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
def lufs(y): p = tempfile.mktemp('.wav'); save(p, y); o = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; os.remove(p); return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', o)[-1])
def ceil(y, c=.82): g = np.minimum(1, c / np.maximum(maximum_filter1d(np.abs(y).max(1), 481, mode='wrap'), 1e-9)); q = uniform_filter1d(g, 481, mode='wrap'); print('the ceiling takes off at most', round(-20 * np.log10(q.min()), 1), 'dB, more than 1 dB for', round(float((q < .89).mean() * DUR), 2), 's'); return y * q[:, None]
for _ in range(3): y = ceil(y * 10 ** ((-14.5 - lufs(y)[0]) / 20))
save(sys.argv[1], y); print('struck', len(STRUCK), 'notes with the drops; loudness and peak', lufs(y)); db = lambda a, b: 20 * np.log10(np.sqrt((y[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-6); print('level every second:', ' '.join(f'{db(a, a + 1):.0f}' for a in range(DUR))); j = np.abs(np.diff(np.concatenate([y[-2000:], y[:2000]]), axis=0)).max(1); print('step at the loop point', j[1999].round(4), 'largest nearby', j.max().round(4))
