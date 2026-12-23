"""ElevenLabs takes laid under the recorded orchestra, locked to the picture. python sound/ai_layers.py A|B|C -> sound/out/ai_A.wav
The takes were asked for as single moods in D (sound/ai_music.py). Each one stays only where its notes fit the chords of the score."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orch import *; import see
AI = HERE + '/ai/'
def tuning(x):
    """how many cents the take is away from concert pitch"""
    s = x.mean(1); n = 1 << 16; S = np.zeros(n // 2 + 1)
    for a in range(0, max(1, len(s) - n), n // 2): S += np.abs(np.fft.rfft(s[a:a + n] * np.hanning(n)))
    f = np.arange(len(S)) * SR / n; ok = (f > 110) & (f < 1800); pk = ok & (S > np.roll(S, 1)) & (S > np.roll(S, -1)) & (S > S[ok].max() * .05); i = np.flatnonzero(pk); a, b, c = S[i - 1], S[i], S[i + 1]; fr = (i + .5 * (a - c) / (a - 2 * b + c)) * SR / n; d = 12 * np.log2(fr / 440); return float(np.angle((S[i] * np.exp(2j * np.pi * d)).sum()) / 2 / np.pi * 100)
_T = {}
def take(n):
    if n not in _T:
        x = see.load(AI + n + '.mp3'); c = tuning(x); r = 2 ** (-c / 1200); y = read(x, 1, r, int((len(x) - 8) / r)) if abs(c) > 2 else x; _T[n] = (y, c); print(f'   {n}: {c:+.0f} cents off, corrected')
    return _T[n][0]
def lay(out, n, src, at, length, level, up=.03, down=.4, lo=None, hi=None, close=None):
    """seconds src.. of take n land on film time `at`. level: loudness of its loudest second, in dB. close = (from, to, Hz): a filter that shuts, like a door"""
    x = take(n); a = max(0, int(src * SR)); y = x[a:a + int(length * SR)].copy()
    if len(y) < 100: return
    y = band(y, lo, hi) if lo or hi else y; e = np.sqrt(np.convolve((y ** 2).mean(1), np.ones(SR) / SR, 'same')); y *= 10 ** (level / 20) / e.max(); k = np.arange(len(y)) / SR; y *= (np.minimum(1, k / up) ** 1.5 * np.minimum(1, (len(y) / SR - k) / down) ** 1.5)[:, None].astype(np.float32)
    if close: t0, t1, h = close; w = np.clip((k + at - t0) / (t1 - t0), 0, 1)[:, None].astype(np.float32); y = y * (1 - w) + band(y, None, h) * w
    i = int(at * SR); m = min(len(y), len(out) - i); out[i:i + m] += y[:m]
PLACES = dict(
 A=[('Al', .2, 2.25, 1.8, -31, .7, .5), ('A2', 1.92, 4.0, 9.4, -19, .5, 1.2), ('A3', .53, 12.0, 4.3, -17.5, .01, .5), ('Ab', .3, 17.6, 5.6, -24, 1.6, 1.6), ('Al', .0, 39.8, 3.7, -24, .4, .7), ('Ab', .0, 44.0, 8.05, -22, .8, .25), ('B1', .3, 44.35, 7.95, -19, 1.0, .3), ('Ae', .03, 56.0, 3.9, -19, .004, .5)],
 B=[('Al', .2, 1.45, 2.6, -31, .8, .5), ('Al', .0, 39.8, 3.7, -25, .4, .7), ('Bb', .05, 44.0, 7.95, -22, .3, .25), ('B1', .3, 44.35, 7.95, -20, 1.0, .3), ('Be', .03, 56.0, 3.9, -21, .004, .5)],
 C=[('C2', 8.62, 4.0, 4.2, -19, .5, .12), ('Cm', .03, 8.0, 3.6, -18, .02, 1.4, None, None, (9.6, 11.2, 400)), ('A3', .53, 12.0, 4.3, -20, .01, .5), ('Al', .0, 39.8, 3.7, -26, .4, .7), ('Cb', .02, 44.0, 8.0, -21, .5, .2), ('C1', 8.53, 44.0, 8.0, -21, .02, .25), ('Ce', .11, 56.0, 3.9, -21, .004, .5)])
def layers(w):
    out = np.zeros((60 * SR, 2), np.float32)
    for p in PLACES[w]: lay(out, *p)
    return out
def chroma(y, a, b):
    s = y[int(a * SR):int(b * SR)].mean(1); n = 1 << 16; S = np.abs(np.fft.rfft(s * np.hanning(len(s)), n)) if len(s) else np.zeros(n // 2 + 1); f = np.arange(len(S)) * SR / n; ok = (f > 130) & (f < 1600); pc = np.round(69 + 12 * np.log2(np.maximum(f, 1) / 440)).astype(int) % 12; c = np.array([(S[ok & (pc == q)] ** 2).sum() for q in range(12)]); return np.sqrt(c / (c.sum() + 1e-12))
def compare(m, l):
    """each half second: level of the score, level of the layer, and how much of the two rub against each other in semitones (0 = none)"""
    NN = see.NN
    for x in np.arange(0, 60, .5):
        a, b = int(x * SR), int((x + .5) * SR); r = lambda y: 20 * np.log10(np.sqrt((y[a:b] ** 2).mean()) + 1e-5)
        if r(l) < -48: continue
        p, q = chroma(m, x, x + .5), chroma(l, x, x + .5); rub = float((p * np.roll(q, 1)).sum() + (p * np.roll(q, -1)).sum()); same = float((p * q).sum()); print(f'{x:5.1f} score {r(m):4.0f} dB {"/".join(NN[i] for i in np.argsort(-p)[:4]):14s} layer {r(l):4.0f} dB {"/".join(NN[i] for i in np.argsort(-q)[:4]):14s} together {same:.2f} rub {rub:.2f}{"  <--" if rub > same and r(l) > r(m) - 12 else ""}')
if __name__ == '__main__':
    w = sys.argv[1]; l = layers(w); sf.write(f'{HERE}/out/ai_{w}.wav', l, SR, subtype='FLOAT'); p = f'{HERE}/out/score_{w}.wav'
    if os.path.exists(p): compare(sf.read(p, dtype='float32', always_2d=True)[0], l)
