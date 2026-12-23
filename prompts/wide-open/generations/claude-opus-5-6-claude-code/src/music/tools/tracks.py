"""The three versions, put together from the takes on the film's own clock. python tools/tracks.py A|B|C   writes A.wav and beats_A.json
Every row: film bar, take, bar in the take, bars, then options: p pitch in semitones, l loudness (LUFS), hp / lp cuts in Hz, pan, ride (dB at start, dB at end), solo row gets no crossfade."""
import json, os, sys, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from dsp import *
N = 70 * SR; T16 = 16 * BAR; b136 = 240 / 136
# where each bar really starts in each take, measured with fold.py
def src(k, b):
    if k == 'A1': return b * b136 + .036
    if k == 'A2': return b * b136 + float(np.interp(b, [0, 2, 4, 6, 8, 10, 12, 24, 36], [.021, .013, .004, -.005, -.012, -.018, -.018, -.021, -.024]))
    if k == 'B1': return b * b136 + .038
    if k == 'B2': return b * BAR + .030
    if k == 'C1': return b * b136 + float(np.interp(b, [0, 1, 3, 5, 7, 9, 11, 16], [.062, .070, .080, .060, .050, .058, .050, .050])) if b <= 16 else 28.281 + (b - 16) * BAR
    if k == 'C2': return b * BAR + float(np.interp(b, [0, 10, 14, 24], [.024, .023, .013, .013]))
def piece(k, b, n, p=0., pad=.3):
    x = load(os.path.join(HERE, 'takes', k + '.mp3')); a, z = src(k, b), src(k, b + n); tempo = (z - a) / (n * BAR); i, j = int(round((a - pad) * SR)), int(round((z + pad) * SR)); s = x[max(i, 0):min(j, len(x))]; s = np.pad(s, ((max(0, -i), max(0, j - len(x))), (0, 0)))
    return bend(s, tempo, p), pad / tempo        # sound and how far in the first beat sits
class Song:
    def __init__(s): s.y = np.zeros((N + 2 * SR, 2))
    def put(s, at, k, b, n, p=0, l=None, hp=None, lp=None, pan_=0, ride=None, fin=None, fout=None, delay=0., g=0.):
        x, z = piece(k, b, n, p); z = int(round(z * SR)); x = moving(x, hp and (hp if not callable(hp) else (lambda t: hp(at * BAR + t - z / SR))), lp and (lp if not callable(lp) else (lambda t: lp(at * BAR + t - z / SR))))
        L = int(round(n * BAR * SR)); body = x[z:z + L]; g = 10 ** ((g if l is None else l - lufs(body)) / 20)
        # cut 12 to 4 ms before the beat, so every attack stays whole and neighbours cross over cleanly
        a, c = int(.012 * SR), int(.004 * SR); e = np.interp(np.arange(len(x)), [z - a, z - c, z + L - a, z + L - c], [0, 1, 1, 0])
        if fin: e *= np.clip((np.arange(len(x)) - z + a) / (fin * BEAT * SR), 0, 1) ** 1.5
        if fout: e *= np.clip((z + L - c - np.arange(len(x))) / (fout * BEAT * SR), 0, 1) ** 1.5
        if ride: e *= 10 ** (np.interp(np.arange(len(x)), [z, z + L], ride) / 20)
        x = pan(x * e[:, None] * g, pan_); o = int(round((at * BAR + delay * BEAT) * SR)) - z; i0 = max(0, -o); m = min(len(x), len(s.y) - o); s.y[o + i0:o + m] += x[i0:m]
    def echo(s, a, z, beats, g, hp=450, times=1, tail=None):
        """what plays from bar a to bar z comes back later and quieter, left and right in turn"""
        i, j = int(a * BAR * SR), int(z * BAR * SR); x = s.y[i:j].copy(); f = int(.01 * SR); x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f:] *= np.linspace(1, 0, f)[:, None]; x = moving(np.pad(x, ((0, SR // 4), (0, 0))), hp=hp)
        for q in range(times):
            o = i + int(round((q + 1) * beats * BEAT * SR)); y = pan(x, .55 * (-1) ** q) * 10 ** ((g - 4 * q) / 20); m = min(len(y), (int(tail * BAR * SR) if tail else len(s.y)) - o)
            if m > 0: y = y[:m].copy(); f2 = min(m, int(.02 * SR)); y[-f2:] *= np.linspace(1, 0, f2)[:, None]; s.y[o:o + m] += y
    def stop(s):      # the last beat before the first drop: nothing at all
        i, j = int(63 * BEAT * SR), int(64 * BEAT * SR); f = int(.016 * SR); s.y[i - f:i] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None]; s.keep = s.y[j - int(.012 * SR):].copy(); s.y[i:j - int(.012 * SR)] = 0
climb = lambda lo, hi: (lambda t: lo * (hi / lo) ** np.clip((t - 12 * BAR) / (3.75 * BAR), 0, 1) ** 1.6)
opening = lambda lo, hi, a, z: (lambda t: lo * (hi / lo) ** np.clip((t / BAR - a) / (z - a), 0, 1))
def A(s):
    s.put(0, 'A1', 0, 8, l=-25, hp=150); s.put(8, 'A1', 0, 4, l=-26, hp=150); s.put(3.25, 'A2', 36.25, .75, p=-2, l=-25, hp=220, fin=1, fout=.5)
    s.put(4, 'A2', 0, 4, l=-19.5, lp=opening(1800, 9000, 4, 8)); s.put(8, 'A2', 4, 4, l=-16.5); s.put(8, 'B2', 0, 4, l=-24, hp=500); s.put(9, 'C1', 9, 3, l=-23, hp=200); s.put(10, 'A1', 4, 2, l=-24, hp=300)
    s.put(12, 'A2', 8, 3.75, l=-14.5, hp=climb(30, 520), ride=(-1.5, 2)); s.put(14, 'C1', 14, 1.75, l=-17, hp=250, ride=(-4, 4)); s.stop()
    s.put(16, 'A1', 16, 8, p=-3, l=-11.5); s.put(20.5, 'A1', 36, 3.5, p=-3, l=-18, hp=350, pan_=-.5); s.put(21, 'A1', 36, 3, p=-3, l=-22, hp=350, pan_=.6)
    for q, k in enumerate((2, 3, 5, 7)): s.put(24 + q, 'A1', 24 + q, 1, p=k - 3, l=-11.5)
    s.echo(27, 28, 2, -11, 600, 3); s.put(28, 'A1', 36, 4, p=-3, l=-20.5, hp=70); s.put(31, 'B1', 14.9, 1, l=-29, hp=3000, ride=(-8, 6))
    s.put(32, 'A1', 24, 4, p=-1, l=-10.3); s.put(32, 'A1', 24, 4, p=11, l=-24, hp=1500); s.put(32, 'B2', 0, 4, p=2, l=-22, hp=600); s.put(32, 'A1', 0, 4, l=-24, hp=400)
    s.echo(35, 36, 2, -10, 600, 4); s.put(36, 'A2', 36, 4, l=-19, hp=70)
def B(s):
    s.put(0, 'B1', 0, 8, l=-25, hp=150); s.put(8, 'B1', 0, 4, l=-26, hp=150); s.put(3.25, 'B2', 26.25, .75, l=-25, hp=220, fin=1, fout=.5)
    s.put(4, 'B2', 4, 4, l=-19.5, ride=(-2, 5)); s.put(6, 'B1', 28, 2, l=-26, lp=200); s.put(8, 'B2', 16, 4, l=-16.5); s.put(9, 'C1', 9, 3, l=-25, hp=200); s.put(10, 'B1', 28, 2, l=-21, lp=260); s.put(11, 'B1', 29, 1, l=-25, hp=4500)
    s.put(12, 'B2', 20, 3.75, l=-15, hp=climb(30, 480), ride=(-1, 2)); s.put(12, 'C1', 12, 3.75, l=-17, hp=250, ride=(-6, 5)); s.put(12, 'B1', 20, 2, l=-20, lp=260); s.stop()
    s.put(16, 'B1', 16, 8, l=-11.5); s.echo(20, 23.5, 2, -7, 500, 2, 24)
    for q, k in enumerate((3, 5, 2, -2)): s.put(24 + q, 'B1', 24 + q, 1, p=k, l=-11.5)
    s.echo(27, 28, 2, -11, 600, 3); s.put(28, 'B2', 24, 4, l=-20.5, hp=110); s.put(31, 'B1', 14.9, 1, l=-29, hp=3000, ride=(-8, 6))
    s.put(32, 'B1', 32, 4, p=2, l=-10.3); s.put(32, 'B1', 32, 4, p=14, l=-24, hp=1800); s.put(32, 'B2', 0, 4, p=2, l=-21, hp=500); s.put(32, 'B1', 0, 4, l=-24, hp=400)
    s.echo(35, 36, 2, -10, 600, 4); s.put(36, 'B2', 26.5, 3.6, p=2, l=-19, hp=90, fout=2)
def C(s):
    s.put(0, 'C1', 0, 8, l=-25, hp=150); s.put(3.25, 'C2', 26.5, .75, p=-2, l=-25, hp=220, fin=1, fout=.5)
    s.put(4, 'C2', 0, 4, p=-2, l=-20.5, lp=opening(900, 9000, 4, 8)); s.put(4, 'C2', 24.5, 4, p=-2, l=-21, hp=260); s.put(8, 'C2', 0, 4, p=-2, l=-18); s.put(8, 'C1', 8, 4, l=-19, hp=150, ride=(-3, 2)); s.put(8, 'C2', 26.5, 4, p=-2, l=-18.5, hp=260)
    s.put(12, 'C2', 8, 3.75, p=-2, l=-16, hp=climb(30, 520), ride=(-1.5, 2)); s.put(12, 'C1', 12, 3.75, l=-16.5, hp=250, ride=(-5, 5)); s.stop()
    s.put(16, 'C1', 16, 8, l=-11.5); s.echo(20, 23.5, 2, -7, 500, 2, 24)
    for q, k in enumerate((2, 5, 3, -2)): s.put(24 + q, 'C1', 24 + q, 1, p=k, l=-11.5)
    s.echo(27, 28, 2, -11, 600, 3); s.put(28, 'C2', 24.5, 4, p=-2, l=-20.5, hp=110); s.put(31, 'B1', 14.9, 1, l=-29, hp=3000, ride=(-8, 6))
    s.put(32, 'C1', 28, 4, p=2, l=-10.3); s.put(32, 'C1', 28, 4, p=14, l=-24, hp=1800); s.put(32, 'C2', 0, 4, l=-22, hp=700); s.put(32, 'C1', 0, 4, l=-24, hp=400)
    s.echo(35, 36, 2, -10, 600, 4); s.put(36, 'C1', 36, 2, p=2, l=-19, hp=70, fout=1); s.put(37.75, 'C2', 28.5, 2.2, l=-20, hp=110, fin=1, fout=1)
def facts(v, x):
    """beats, drops and 4200 loudness values, for the picture"""
    n = N // 4200; e = lambda y: np.convolve(np.pad((y ** 2).mean(1).reshape(4200, n).mean(1), 1, 'edge'), [.25, .5, .25], 'valid'); q = {k: 10 * np.log10(e(z) + 1e-9) for k, z in (('all', x), ('low', moving(x, lp=140)), ('mid', moving(x, 250, 3500)), ('high', moving(x, hp=5000)))}
    d = dict(version=v, bpm=137.0, beat=BEAT, bar=BAR, fps=60, beats=[round(k * BEAT, 4) for k in range(160)], bars=[round(k * BAR, 4) for k in range(40)], drops=[round(16 * BAR, 4), round(32 * BAR, 4)], silence=[round(63 * BEAT, 4), round(64 * BEAT, 4)], sections={'leaves': 0, 'pulse and voice': 4, 'layers': 8, 'build': 12, 'drop 1': 16, 'echo': 20, 'new keys': 24, 'voice alone': 28, 'drop 2': 32, 'sunrise': 36},
        note='env_* : one value per film frame (60 a second), 0 = 50 dB under the loudest frame, 1 = the loudest', **{'env_' + k: [round(float(u), 3) for u in np.clip((z - z.max() + 50) / 50, 0, 1)] for k, z in q.items()}); json.dump(d, open(os.path.join(HERE, f'beats_{v}.json'), 'w'))
if __name__ == '__main__':
    for v in sys.argv[1:]:
        s = Song(); globals()[v](s); x = s.y[:N]; x = moving(x, hp=24, order=2); i, j = int(63 * BEAT * SR), int(64 * BEAT * SR) - int(.012 * SR); x[i:j] = 0      # no filter ringing in the silence
        f = int(1.6 * SR); x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None]; x[:240] *= np.linspace(0, 1, 240)[:, None]
        y, g, deep, part = master(x); save(os.path.join(HERE, f'{v}.wav'), y); facts(v, y); print(f'{v}: {len(y) / SR:.3f} s, {lufs(y):.2f} LUFS, true peak {truepeak(y):.2f} dB, gain {g:+.1f}, limiter at most {deep:.1f} dB, over 1.5 dB for {100 * part:.1f} % of the time; per 4 bars', ' '.join(f'{lufs(y[int(k * 4 * BAR * SR):int(min((k + 1) * 4 * BAR * SR, N))]):.1f}' for k in range(10)), flush=True)
