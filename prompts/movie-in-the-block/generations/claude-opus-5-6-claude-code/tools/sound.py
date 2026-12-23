"""The soundtrack. Every cut you see is a real stroke of a hand plane; the music is a slow piece in D minor for a real handpan, cellos, violins, double bass and harp, eight bars that follow the film, 80 beats a minute.
python tools/sound.py out/sound (writes out/sound-cuts.wav and out/sound-both.wav; needs numpy, scipy, ffmpeg)"""
import json, os, re, subprocess, sys, tempfile, wave
import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d
sys.path.insert(0, 'src'); import scene as M
SR = 48000; DUR = int(M.DUR); N = DUR * SR; t = np.arange(N) / SR; BEAT = M.BEAT; OFF = -BEAT / 2; rg = np.random.default_rng(7); fr = np.fft.rfftfreq(N, 1 / SR)      # OFF: a blade enters the block half a beat before it crosses the middle, and that is where the beat is
def load(f, a=0., d=None): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a)] + (['-t', str(d)] if d else []) + ['-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, 'f4').astype(float)
def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def add(y, s, when, gain, pan=0.): k = (int(round(when * SR)) + np.arange(len(s))) % N; a = (np.clip(pan, -1, 1) + 1) * np.pi / 4; np.add.at(y, k, s[:, None] * gain * np.sqrt(2) * np.array([np.cos(a), np.sin(a)]))
def shape(x, fn): L = len(x); F = np.fft.rfftfreq(2 * L, 1 / SR); return np.fft.irfft(np.fft.rfft(x, 2 * L, axis=0) * fn(np.maximum(F, 1.)).reshape((-1,) + (1,) * (x.ndim - 1)), 2 * L, axis=0)[:L]
def lowpass(x, f, n=2): return shape(x, lambda F: 1 / (1 + (F / f) ** (2 * n)))
def play(s, r): i = np.arange(0, len(s) - 1, r); k = i.astype(int); return s[k] * (1 - (i - k)) + s[k + 1] * (i - k)
def hall(x, rate, tone, L=4.5, low=110):
    n = int(L * SR); ir = np.random.default_rng(3).standard_normal((n, 2)) * (np.exp(-np.arange(n) / SR * rate) * np.minimum(1, np.arange(n) / (SR * .012)))[:, None]; F = np.fft.rfft(ir, N, axis=0) * (1 / (1 + (fr / tone) ** 2) * (fr > low))[:, None]; e = np.sqrt((np.fft.irfft(F, N, axis=0) ** 2).sum(0)); return np.fft.irfft(np.fft.rfft(x, axis=0) * F, N, axis=0) / e
# ---------- the cuts
PLANE = [load('sfx/real/fs847374.mp3', a - .03, d + .10) for a, d in ((16.93, 1.17), (20.38, 1.15), (23.74, 1.13), (27.72, 1.17), (31.39, 1.26))]; PEEL = [shape(load('sfx/real/fs634142.mp3', a, d + .06), lambda F: 1 / (1 + (1500 / F) ** 6)) for a, d in ((.73, .26), (1.45, .29), (2.83, .25), (4.16, .26), (5.55, .23), (6.12, .27))]
PLANE = [s / np.sqrt((s ** 2).mean()) for s in PLANE]; PEEL = [s / np.sqrt((s ** 2).mean()) for s in PEEL]
def fit(s, d):      # the beginning and the end of a real stroke, joined so that it lasts as long as the blade needs
    n = int(d * SR); x = int(.22 * n); a = n // 2 + x // 2; b = n - a + x
    if len(s) < a + b: s = play(s, len(s) / (a + b + 8))
    r = np.zeros(n); w = np.cos(np.linspace(0, np.pi / 2, x)); r[:a] = s[:a]; r[a - x:a] *= w; e = s[-b:].copy(); e[:x] *= np.sin(np.linspace(0, np.pi / 2, x)); r[n - b:] += e; f = int(.006 * SR); r[:f] *= np.linspace(0, 1, f); r[-3 * f:] *= np.linspace(1, 0, 3 * f) ** 1.5; return r
cuts = np.zeros((N, 2)); far = np.zeros((N, 2)); WHEN = []
def near(c): return 1 - ss((c - DUR + 5.6) / 3.6) * (c < DUR - .1)      # while we fall into the eye the cuts sound further and further away
for k in range(M.NC):
    c = M.cut(k); w = M.way(c); a, b = float(M.when(w - M.HB)), float(M.when(w + M.HB)); th = (c - M.cut(k - 1)) / BEAT; last = k == 0; WHEN.append(a % DUR); d = (b - a) * 1.04; j = (k * 3) % 5; semis = (-3.2 if th > .7 else -1.8 if th > .4 else -.2) + [0, .5, -.6, .3, -.3][(k * 2) % 5]
    s = fit(play(PLANE[j], 2 ** (semis / 12)), d); s = lowpass(s, 5200 + 3600 * (1 - th), 1); s = shape(s, lambda F: 1 + .9 * th * np.exp(-(np.log2(F / 420) / .8) ** 2)); beat = ((a - OFF) / BEAT) % 1; acc = 1. if beat < .06 or beat > .94 else .74 if abs(beat - .5) < .06 else .60; g = (.30 + .70 * th ** .55) * acc * (.94 + .12 * rg.random()); q = near(c); pan = .16 * np.sin(k * 2.4)
    if th < .7: p = PEEL[k % 6]; p = play(p, max(len(p) / (d * SR * .8), .8)); add(cuts, lowpass(p, 9000, 1), a + .01, .050 * g * q ** 2, -pan)
    if last: s = s + .8 * np.pad(fit(play(PLANE[4], 2 ** (-7 / 12)), d), (0, 0)); g *= 1.25      # the last blade of the film is the heaviest
    s = lowpass(s, 900 + 9000 * q ** 2, 1); add(cuts, s, a - .012, .135 * g * (.35 + .65 * q), pan); add(far, s, a - .012, .135 * g * (1 - q) * .8, pan)
for (w, g), a in zip(((12.35, 1.), (15.30, .35)), (5.30, 3.90)):      # the air under the big wings, very quiet: linen swung through the air, once for every stroke of the wings
    s = lowpass(play(load('sfx/real/fs670509.mp3', a - .28, .80), .60), 1500, 1); s = s * np.sin(np.linspace(0, np.pi, len(s))) ** .7; add(cuts, s / np.sqrt((s ** 2).mean()), w - .28 / .60, .036 * g)
cuts = cuts + .16 * hall(cuts, 5.5, 4200, 1.6) + .8 * hall(far, 1.4, 1800)
# ---------- the instruments
FILE = dict(C3=587412, D3=587418, E3=587413, F3=587414, G3=587415, A3=587411, C4=587417, D4=587407, E4=587410, F4=587408, G4=587409, A4=587416); NOTES = list(FILE); LOW = {'C3', 'D3', 'E3', 'F3', 'G3'}; HARD, SOFT, TAP = {}, {}, {}
for n, i in FILE.items():
    x = load(f'sfx/handpan/fs{i}.mp3'); e = np.sqrt(uniform_filter1d(x ** 2, 96)); on = int(np.argmax(e > .3 * e.max())); x = x[max(on - 96, 0):]; x = x[:int(5.5 * SR)]; f = min(len(x), int(1.2 * SR)); x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2; x[:48] *= np.linspace(0, 1, 48); x /= np.sqrt((x[:int(.35 * SR)] ** 2).mean()); HARD[n] = x; SOFT[n] = lowpass(x, 1500 if n in LOW else 2300, 1) * .9; k = int(.075 * SR); TAP[n] = lowpass(x[:k] * np.linspace(1, 0, k) ** 2, 3500, 1)
INFO = json.load(open('sfx/strings/notes.json')); INFO['cello_susvib_C1_v1_1.wav']['midi'] -= 12; INFO['cello_susvib_E1_v1_1.wav']['midi'] -= 12; CACHE = {}
NAME = {n: i for i, n in enumerate('C C# D D# E F F# G G# A A# B'.split())}; NAME['Bb'] = 10
def midi(n): return NAME[n[:-1]] + 12 * (int(n[-1]) + 1)
def note(kind, m):      # the nearest recorded note of this instrument, brought to the exact pitch
    f = min((f for f in INFO if f.startswith(kind)), key=lambda f: abs(INFO[f]['midi'] - m)); r = 2 ** ((m - INFO[f]['midi']) / 12)
    if (f, m) not in CACHE: x = load('sfx/strings/' + f); x = play(x[int(max(INFO[f]['on'] - .01, 0) * SR):], r); CACHE[f, m] = x / np.sqrt((x[:2 * SR] ** 2).mean() + 1e-12)
    return CACHE[f, m]
pan_, str_, hrp = np.zeros((N, 2)), np.zeros((N, 2)), np.zeros((N, 2))
def T(b): return OFF + BEAT * b
def strike(n, b, v, pan=0.): h = float(np.clip((v - .25) / .6, 0, 1)); add(pan_, HARD[n] * h + SOFT[n] * (1 - h), T(b) - .002 + rg.normal(0, .002), .11 * v, pan)
def bow(kind, n, b, beats, g, pan=0., att=.45, rel=.7):
    x = note(kind, midi(n)); L = int((beats * BEAT + rel) * SR); x = x[:L].copy(); L = len(x); a, r = int(att * SR), int(rel * SR); x[:a] *= ss(np.linspace(0, 1, a)); x[-r:] *= ss(np.linspace(1, 0, r)); add(str_, x, T(b) - att * .35, .036 * g, pan)
def pluck(n, b, g, pan=0.): x = note('harp', midi(n)); x = x[:int(4.5 * SR)].copy(); f = int(.8 * SR); x[-f:] *= np.linspace(1, 0, f); add(hrp, x, T(b) - .004 + rg.normal(0, .002), .040 * g, pan)
# ---------- the score: one line a bar, eight eighth notes; + struck together, . nothing
PAN = """
D3+A3+D4 A3 F4 A3 E4 A3 D4 A3   | 1.00
F3 D4 A4 D4 G4 D4 F4 D4         | .84
E3+G3 C4 G4 C4 F4 C4 E4 C4      | .86
G3 D4 G4 D4 A3+E4 C4+F4 D4+G4 E4+A4 | .92
F3+C4+F4 C4 A4 C4 E3+C4+G4 C4 E4 G4 | 1.00
D3+A3+D4 F4 A4 F4 F3+D4+A4 G4 D4 F3 | .96
C3+G3+C4+E4+G4 . . . E4 . G4 .  | .86
A3+D4 . G4 . E4 . A3 .          | .62
"""
for bar, line in enumerate(PAN.strip().splitlines()):
    seq, v0 = line.split('|'); v0 = float(v0)
    for i, g in enumerate(seq.split()):
        if g == '.': continue
        names = sorted(g.split('+'), key=NOTES.index); v = v0 * (1. if i == 0 else .80 if i % 4 == 0 else .66 if i % 2 == 0 else .46)
        for j, n in enumerate(names): strike(n, bar * 4 + i * .5 + .010 * j, v * (1. if len(names) == 1 else .86 if n in LOW else .72), (-.4 + .8 * j / max(len(names) - 1, 1)) if len(names) > 1 else .35 * np.sin(i * 1.9))
    if 3 <= bar <= 5:      # soft notes in between while the blades run fastest
        for q, n in ((.75, 'A3'), (1.75, 'C4'), (2.75, 'A3'), (3.75, 'D4')): strike(n, bar * 4 + q, .26 * v0, .45 * (-1) ** int(q))
    if bar < 5:
        for q in range(4): add(pan_, TAP['A3' if q % 2 else 'E4'], T(bar * 4 + q + .25) + rg.normal(0, .003), .020 * v0, .4 * (-1) ** q)
for b, d, n, g in ((0, 4, 'D2', 1.2), (4, 4, 'Bb1', 1.9), (8, 4, 'C2', 1.5), (12, 2, 'G1', 1.5), (14, 2, 'A1', 1.6), (16, 2, 'F2', 1.7), (18, 2, 'E2', 1.9), (20, 2, 'D2', 1.8), (22, 2, 'Bb1', 2.6), (24, 4, 'C2', 1.3), (28, 4, 'A1', 1.4)): bow('bass', n, b, d, g, .1)
for b, d, lo, hi, g in ((0, 4, 'A3', 'D4', .42), (4, 4, 'Bb2', 'D4', .62), (8, 4, 'G3', 'C4', .55), (12, 2, 'G3', 'D4', .70), (14, 2, 'A3', 'E4', .85), (16, 2, 'A3', 'C4', 1.), (18, 2, 'G3', 'C4', .95), (20, 2, 'A3', 'D4', 1.), (22, 2, 'Bb3', 'D4', .95), (24, 4, 'G3', 'C4', .55), (28, 4, 'A3', 'D4', .55)):
    bow('cello', lo, b, d, g, -.35)
    if b == 28: bow('cello', 'D4', 28, 2, g, .3); bow('cello', 'C#4', 30, 2, g * 1.15, .3)
    else: bow('cello', hi, b, d, g * .9, .3)
for b, d, n, g in ((15, 1, 'G4', .55), (16, 2, 'A4', .95), (18, 1, 'C5', 1.), (19, 1, 'G4', .9), (20, 1, 'F4', .9), (21, 1, 'A4', .95), (22, 2, 'D5', 1.05), (24, 4, 'C5', .45)): bow('violin', n, b, d, g * .9, -.1, .30, .55)
for b, ch in ((16, 'F3 C4 F4 A4 C5 F5 A5 C5'), (18, 'G5 E5 C5 G4 E4 C4 E4 G4'), (20, 'D3 A3 D4 F4 A4 D5 F5 D5'), (22, 'A5 F5 D5 A4 F4 D4 A3 F3')):
    for i, n in enumerate(ch.split()): pluck(n, b + i * .25, (.62 if i % 4 == 0 else .40) * (1. if b < 22 else .8 - .05 * i), .55 * np.sin((b - 16) * 3.2 + i * .8))
for b, n, g in ((24, 'E5', .6), (24.02, 'C5', .5), (26.5, 'G5', .32), (27.5, 'D6', .22), (28.25, 'A5', .26), (28.75, 'E5', .2), (29.25, 'D6', .24), (29.5, 'A6', .13), (30, 'G5', .24), (30.5, 'E5', .24), (30.75, 'A5', .22), (31.25, 'D6', .2), (31.5, 'A6', .12)): pluck(n, b, g, .8 * np.sin(b * 7.3))      # gold flecks
mus = pan_ + .30 * hall(pan_, 2.2, 5200) + .14 * hall(pan_, .9, 3000, 7.) + str_ + .42 * hall(str_, 1.7, 4200, 5.) + hrp + .55 * hall(hrp, 1.3, 5600, 6.)
def breath(when, gain, d):      # a breath in: the chord that follows, played backwards through the room
    n = int(d * SR); k = int(round(when * SR)); s = np.zeros((N, 2)); s[:n] = (pan_ + str_)[(k + np.arange(n)) % N] * np.exp(-t[:n] * 1.3)[:, None]; s = hall(s, 1.6, 4200)[:n][::-1] * (np.linspace(0, 1, n) ** 1.8)[:, None]; e = int(.03 * SR); s[-e:] *= np.cos(np.linspace(0, np.pi / 2, e))[:, None]; s *= .13 / np.sqrt((s[-SR // 2:] ** 2).mean()) * gain; r = np.zeros((N, 2)); r[(k - n + np.arange(n)) % N] = s; return r
mus = mus + breath(T(16), .30, 1.6) + breath(T(0), .42, 2.0)
# ---------- level and a gentle ceiling
def save(p, y): w = wave.open(p, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
def lufs(y): p = tempfile.mktemp('.wav'); save(p, y); o = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; os.remove(p); return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', o)[-1])
def ceil(y, c=.82): g = np.minimum(1, c / np.maximum(maximum_filter1d(np.abs(y).max(1), 481, mode='wrap'), 1e-9)); q = uniform_filter1d(g, 481, mode='wrap'); ceil.off = (round(-20 * np.log10(q.min()), 1), round(float((q < .89).mean() * DUR), 2)); return y * q[:, None]
def level(y, goal):
    for _ in range(3): y = ceil(y * 10 ** ((goal - lufs(y)[0]) / 20))
    return y
db = lambda y, a, b: 20 * np.log10(np.sqrt((y[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-6); cuts = level(cuts, -19.); mus = level(mus, -17.); S0 = int(M.START / M.FPS * SR)
for name, y in (('cuts', level(cuts, -16.)), ('both', level(cuts * .84 + mus, -14.5))):
    print(name, 'loudness and peak', lufs(y), 'ceiling at most', ceil.off[0], 'dB, over 1 dB for', ceil.off[1], 's'); j = np.abs(np.diff(np.concatenate([y[-2000:], y[:2000]]), axis=0)).max(1); print('  step at the loop point', j[1999].round(4), 'largest nearby', j.max().round(4)); save(f'{sys.argv[1]}-{name}.wav', np.roll(y, -S0, 0))
print('second:  ' + ' '.join(f'{a:3d}' for a in range(DUR))); print('cuts     ' + ' '.join(f'{db(cuts, a, a + 1):3.0f}' for a in range(DUR))); print('music    ' + ' '.join(f'{db(mus, a, a + 1):3.0f}' for a in range(DUR)))
g = np.array(WHEN); off = (g - OFF) / (BEAT / 4); print('cuts off the sixteenth grid, ms:', ' '.join(f'{1000 * (o - round(o)) * BEAT / 4:.0f}' for o in off))
