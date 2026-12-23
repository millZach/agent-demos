"""A small orchestra made of recorded notes (VSCO 2 Community Edition, CC0) played by a score. 48 kHz stereo.
Every sample's real pitch and real attack are measured once (index.json), so chords are in tune and notes land on the beat."""
import numpy as np, soundfile as sf, os, re, json, sys
from scipy.signal import fftconvolve, butter, sosfilt, sosfiltfilt
from scipy.ndimage import map_coordinates, gaussian_filter1d
SR = 48000; HERE = os.path.dirname(os.path.abspath(__file__)); LIB = HERE + '/vsco/VSCO-2-CE-master/'
N = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
def midi(s): m = re.fullmatch(r'([A-G]#?|[A-G]b)(-?\d)', s); k = m[1]; return (N[k] if k in N else N[k[0]] - 1) + 12 * (int(m[2]) + 1)
# folder, octave shift of the file names, position left-right, distance (0 near, 1 far), sustained?
I = dict(vln=('Strings/Violin Section/susVib', 12, -.45, .35, 1), vlnS=('Strings/Violin Section/Spic', 12, -.45, .35, 0), vlnT=('Strings/Violin Section/Trem', 12, -.45, .35, 1), vlnP=('Strings/Violin Section/Pizz', 12, -.45, .35, 0),
 vla=('Strings/Viola Section/susvib', 12, .15, .4, 1), vlaS=('Strings/Viola Section/spic', 12, .15, .4, 0), vlaT=('Strings/Viola Section/trem', 12, .15, .4, 1), vc=('Strings/Cello Section/susvib', 12, .4, .35, 1), vcS=('Strings/Cello Section/spic', 12, .4, .35, 0), vcT=('Strings/Cello Section/trem', 12, .4, .35, 1), vcP=('Strings/Cello Section/pizzT', 12, .4, .35, 0),
 cb=('Strings/Solo Contrabass/SusVib', 12, .55, .45, 1), cbP=('Strings/Solo Contrabass/Pizz', 12, .3, .3, 0), cbT=('Strings/Solo Contrabass/Trem', 12, .55, .45, 1), solo=('Strings/Solo Violin/Arco Vib', 0, -.12, .15, 1), harp=('Strings/Harp', 0, -.6, .3, 0),
 hn=('Brass/F Horn/sus', 12, -.3, .6, 1), tp=('Brass/Trumpet/susvib', 12, .25, .6, 1), tpM=('Brass/Trumpet/harmonM-sus', 12, .1, .2, 1), tpS=('Brass/Trumpet/stac', 12, .25, .6, 0), tb=('Brass/Tenor Trombone/sus', 12, .35, .6, 1), tbS=('Brass/Tenor Trombone/stac', 12, .35, .6, 0), tu=('Brass/Tuba/sus', 12, .45, .6, 1), hnS=('Brass/F Horn/stac', 12, -.3, .6, 0),
 fl=('Woodwinds/Flute/susvib', 12, -.15, .5, 1), ob=('Woodwinds/Oboe/Vib', 12, .1, .5, 1), cl=('Woodwinds/Clarinet/susLong', 12, -.1, .5, 1), bn=('Woodwinds/Bassoon/vib', 12, .15, .5, 1), pic=('Woodwinds/Piccolo/Sus', 12, -.2, .5, 1),
 glock=('Percussion/Glock', 12, -.4, .5, 0), mar=('Percussion/Marimba', 12, .3, .5, 0), bell=('Percussion', 12, .5, .7, 0), pno=('Keys/Upright Piano', 0, 0, .2, 0), organ=('Keys/Organ/Loud', 0, 0, .8, 1))
def load(p):
    x, sr = sf.read(p, dtype='float32', always_2d=True); x = x if x.shape[1] == 2 else np.repeat(x[:, :1], 2, 1); return x, sr
def env(x, sr):
    """loudness curve, one value per millisecond"""
    h = sr // 1000; n = len(x) // h; e = np.abs(x[:n * h]).max(1).reshape(n, h).max(1); return gaussian_filter1d(e, 3), h
def pitch(x, sr, guess):
    """measured pitch in midi near the guess (within an octave each way): the pitch whose overtones hold the most energy"""
    e, h = env(x, sr); a = int(np.argmax(e)) * h; s = x[a + int(.08 * sr): a + int(.08 * sr) + 32768].mean(1)
    if len(s) < 4000: return None
    n = 1 << 17; S = np.abs(np.fft.rfft(s * np.hanning(len(s)), n)); c = (np.array([-12, 0, 12])[:, None] + np.arange(-70, 71, 2)[None] / 100).ravel() + guess; f = 440 * 2 ** ((c - 69) / 12); q = np.zeros(len(c))
    for k in range(1, 7): i = f * k * n / sr; ok = i < len(S) - 2; q[ok] += np.interp(i[ok], np.arange(len(S)), S) / k ** .35
    for k in range(1, 5): i = f * (k - .5) * n / sr; ok = i < len(S) - 2; q[ok] -= .6 * np.interp(i[ok], np.arange(len(S)), S)
    return float(c[int(np.argmax(q))])
def one(job):
    name, d, o, sus, f = job
    if name == 'pno': m = re.search(r'dyn(\d)_rr1_(\d+)', f); g = 21 + 2 * int(m[2]); v = int(m[1])
    elif name.startswith('organ'): m = re.search(r'_(\d\d)\.wav', f); g = 36 + int(m[1]) - 1; v = 1
    else:
        m = re.search(r'_([A-G]#?)(-?\d)(?=[_.])', f)
        if not m: return None
        g = midi(m[1] + m[2]) + o; w = re.search(r'_v(\d)|_(ppp|pp|p|mp|mf|f|ff)\.', f); v = 2 if not w else int(w[1]) if w[1] else dict(p=1, f=3).get(w[2], 2)
    x, sr = load(f'{LIB}{d}/{f}'); e, h = env(x, sr); pk = e.max(); i0 = int(np.argmax(e > pk * .03)) * h; i1 = int(np.argmax(e > pk * (.45 if sus else .7))) * h; p = pitch(x, sr, g); body = x[i1:i1 + int(.6 * sr)]
    return name, dict(f=f'{d}/{f}', g=g, p=round(p, 3) if p else g, v=v, i0=i0, i1=i1, sr=sr, n=len(x), rms=float(np.sqrt((body ** 2).mean())) + 1e-6, pk=float(np.abs(x).max()))
def build_index():
    from multiprocessing import Pool
    jobs = [(name, d, o, r[2], f) for name, (d, o, *r) in I.items() for f in sorted(os.listdir(LIB + d)) if f.endswith('.wav') and (name != 'bell' or f.startswith('TB_hit'))]; out = {k: [] for k in I}
    with Pool(16) as P:
        for r in P.imap(one, jobs, 8):
            if r: out[r[0]].append(r[1])
    for name, L in out.items(): off = [round(s['p'] - s['g'], 2) for s in L]; print(f"{name:7s} {len(L):3d} notes {min(s['g'] for s in L)}..{max(s['g'] for s in L)}  attack {np.median([(s['i1'] - s['i0']) / s['sr'] for s in L]) * 1000:.0f} ms  length {np.median([s['n'] / s['sr'] for s in L]):.1f} s  off: " + ' '.join(map(str, sorted(set(np.round(off, 1)))))[:100], flush=True)
    json.dump(out, open(HERE + '/index.json', 'w'))

# ------------------------------------------------------------------ playing
_C = {}; IDX = None
RELEASE = dict(vln=.30, vla=.32, vc=.34, cb=.36, vlnT=.25, vlaT=.25, vcT=.25, cbT=.3, solo=.28, hn=.22, tp=.16, tpM=.14, tb=.2, tu=.22, fl=.18, ob=.16, cl=.18, bn=.18, pic=.14, organ=.35)
def index():
    global IDX
    if IDX is None:
        IDX = json.load(open(HERE + '/index.json'))
        for L in IDX.values():
            for s in L: o = (s['p'] - s['g'] + 6) % 12 - 6; s['p'] = s['g'] + (o if abs(o) < .67 else 0)
    return IDX
def sample(f):
    if f not in _C: _C[f] = load(LIB + f)[0]
    return _C[f]
def read(x, start, step, n):
    """n output samples from x, starting at `start`, moving `step` input samples each time (cubic). step may be an array"""
    pos = start + (np.arange(n) * step if np.isscalar(step) else np.concatenate([[0], np.cumsum(step)[:-1]])); i = np.floor(pos).astype(int); f = (pos - i)[:, None].astype(np.float32); ok = (i >= 1) & (i < len(x) - 3); i = np.clip(i, 1, len(x) - 3)
    a, b, c, d = x[i - 1], x[i], x[i + 1], x[i + 2]; y = b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a))); y[~ok] = 0; return y
class Mix:
    """stereo bus with a dry part and a part that goes to the hall"""
    def __init__(s, sec): s.n = int(sec * SR); s.dry = np.zeros((s.n, 2), np.float32); s.wet = np.zeros((s.n, 2), np.float32)
    def put(s, y, t, dry=1.0, wet=.3):
        a = int(round(t * SR)); k = max(0, -a); m = min(len(y), s.n - a)
        if m > k: s.dry[a + k:a + m] += y[k:m] * dry; s.wet[a + k:a + m] += y[k:m] * wet
def pan(y, p):
    a = (p + 1) * np.pi / 4; m = y.mean(1); w = .55; return np.stack([(y[:, 0] * w + m * (1 - w)) * np.cos(a), (y[:, 1] * w + m * (1 - w)) * np.sin(a)], 1) * 1.414
_R = np.random.default_rng(2027); GN = 1.0; GH = 1.0; TR = 0          # loudness of notes and of hits and the shift of the key in semitones, set per section
def note(mx, inst, m, t, d, v=.6, v1=None, g=1.0, att=None, rel=None, p=None, wet=None, tight=False, bend=0.0):
    """play midi note m (or 'F4') at t seconds for d seconds. v to v1: loudness 0..1, also changes the tone. bend: semitones it slides by the end"""
    if isinstance(m, str): m = midi(m)
    m = m + TR
    folder, o, ps, dist, sus = I[inst]; L = index()[inst]; near = min(abs(s['p'] - m) for s in L); C = [s for s in L if abs(s['p'] - m) < near + .6]; vs = sorted({s['v'] for s in C}); v1 = v if v1 is None else v1
    d = float(d); jit = 0 if tight else float(_R.normal(0, .006)); r = RELEASE.get(inst, .2) if rel is None else rel; n = int((d + r) * SR) if sus else int(min(d + (r if rel is not None else 6.0), 9.0) * SR); k = np.linspace(0, 1, n) if n else 0; dyn = np.clip(v + (v1 - v) * np.minimum(1, k * (d + r) / max(d, .01)), 0, 1)
    def one(s):
        x = sample(s['f']); q = 2 ** ((m - s['p'] + float(_R.normal(0, .02))) / 12) * s['sr'] / SR; a = (att if att is not None else .07) if sus else .004
        st = s['i1'] - (a * s['sr'] if sus else (s['i1'] - s['i0'])); step = q if not bend else q * 2 ** (bend * k ** 1.5 / 12); y = read(x, max(1, st), step, n); lead = a if sus else (s['i1'] - s['i0']) / s['sr'] / q; return y * (.07 / s['rms']), lead, a
    if len(vs) > 1 and sus:                                # soft and loud recordings blended by the loudness
        lo, hi = [[s for s in C if s['v'] == w][0] for w in (vs[0], vs[-1])]; y0, l0, a = one(lo); y1, l1, a = one(hi); w = np.clip((dyn - .3) / .55, 0, 1)[:, None]; y = y0 * np.cos(w * np.pi / 2) + y1 * np.sin(w * np.pi / 2); lead = l1
    else:
        want = vs[min(len(vs) - 1, int(max(v, v1) * len(vs)))]; S = [s for s in C if s['v'] == want]; y, lead, a = one(S[int(_R.integers(len(S)))])
    e = 10 ** (-(1 - dyn) * 28 / 20)
    if sus: f = int(a * SR); e[:f] *= np.sin(np.linspace(0, np.pi / 2, f)) ** 2; j = int(r * SR); e[-j:] *= np.cos(np.linspace(0, np.pi / 2, j)) ** 1.6
    elif rel is not None: j = int(r * SR); e[-j:] *= np.cos(np.linspace(0, np.pi / 2, j)) ** 2
    y = pan(y * e[:, None].astype(np.float32) * (g * GN), ps if p is None else p); mx.put(y, t - lead + jit, 1 - .55 * dist, (.22 + .5 * dist) if wet is None else wet)
def line(mx, inst, txt, t, v=.6, v1=None, beat=.5, tr=0, hold=1.0, **k):
    """a melody: 'C4/1 F4/1.5 -/.5': note/beats, - is a rest, + joins notes to a chord"""
    parts = [x.split('/') for x in txt.split()]; total = sum(float(b) for _, b in parts) or 1; at = 0; v1 = v if v1 is None else v1
    for nm, b in parts:
        b = float(b); a, c = v + (v1 - v) * at / total, v + (v1 - v) * (at + b) / total
        if nm != '-':
            for q in nm.split('+'): note(mx, inst, midi(q) + tr, t + at * beat, b * beat * hold, a, c, **k)
        at += b
    return t + at * beat
def hit(mx, f, t, g=1.0, rate=1.0, p=0.0, wet=.5, start=0.0, length=None, fade=.05, attack=.002, rev=False, align=True):
    """any recorded noise: rate below 1 makes it bigger and lower. align: its loudest attack lands on t"""
    x, sr = load(LIB + f if not f.startswith('/') else f); x = x[::-1] if rev else x; a = int(start * sr); pk = np.abs(x).max() + 1e-9; e, h = env(x[a:], sr); i = int(np.argmax(e > e.max() * .6)) * h if align else 0
    n = int(min((len(x) - a) / sr / rate, length or 99) * SR) - 4; y = read(x, a + 1, rate * sr / SR, n) / pk; j = max(8, int(fade * SR)); y[-j:] *= np.linspace(1, 0, j)[:, None] ** 1.5; j = max(4, int(attack * SR)); y[:j] *= np.linspace(0, 1, j)[:, None]; mx.put(pan(y * (g * GH), p), t - i / sr / rate, 1.0, wet)
def hall(sec=2.3, low=1.25, high=.45, pre=.018, seed=5, echoes=()):
    """a room: decaying noise, shorter for high tones, with a few early reflections and optional far walls (time, level)"""
    r = np.random.default_rng(seed); n = int((sec * low * 1.15 + pre) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2))
    for lo, hi, k in ((30, 250, low), (250, 1500, 1.0), (1500, 5000, .75), (5000, 14000, high)): z = sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), r.normal(size=(n, 2)), axis=0); out += z * (10 ** (-3 * t / (sec * k)))[:, None] * dict([(30, 1.0), (250, 1.0), (1500, .8), (5000, .5)])[lo]
    out *= np.minimum(1, t / .03)[:, None]; out /= np.sqrt((out ** 2).sum(0)).mean(); p = int(pre * SR); out = np.concatenate([np.zeros((p, 2)), out])[:n]
    for i in range(9): a = int((pre + .006 + .055 * r.random()) * SR); out[a, i % 2] += .20 * (1 - i / 12) * r.choice([-1, 1])
    for tt, l in echoes: a = int(tt * SR); m = int(.05 * SR); out[a:a + m] += l * r.normal(size=(m, 2)) * np.exp(-np.arange(m) / m * 4)[:, None] * .12
    return out.astype(np.float32)
def finish(mx, ir, wet=1.0): return mx.dry + wet * np.stack([fftconvolve(mx.wet[:, c], ir[:, c])[:mx.n] for c in (0, 1)], 1).astype(np.float32)
def band(y, lo=None, hi=None, order=2):
    if lo: y = sosfilt(butter(order, lo, 'high', fs=SR, output='sos'), y, axis=0)
    if hi: y = sosfilt(butter(order, hi, 'low', fs=SR, output='sos'), y, axis=0)
    return y.astype(np.float32)
def master(y, peak=.89, drive=1.0):
    """gentle glue, then a clean look-ahead limiter"""
    y = band(y * drive, 24); e = np.abs(y).max(1); w = int(.004 * SR); from_ = np.lib.stride_tricks.sliding_window_view(np.pad(e, (w, w)), 2 * w + 1).max(1)[:len(e)]; g = np.minimum(1, peak / np.maximum(from_, 1e-6)); g = gaussian_filter1d(np.minimum.reduce([g, np.roll(g, w // 2), np.roll(g, -w // 2)]), w / 3); return (y * g[:, None]).astype(np.float32)
if __name__ == '__main__': build_index()
