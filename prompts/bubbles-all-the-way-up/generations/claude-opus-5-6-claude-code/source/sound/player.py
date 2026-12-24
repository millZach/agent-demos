"""The players. Every tone is a recorded note from in/bank (bank.py); nothing here makes a sound of its own. Time is a circle of 57.6 s, so whatever rings over the end is heard at the beginning.
A string note is played by several desks: each takes another recording (nearest pitches first), its own moment, tuning and bow. Soft and loud recordings are blended by loudness, so louder is also brighter."""
import os
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(k, '4' if 'NUMBA' in k else '2')
import json, pathlib, re, zlib, numpy as np
from numba import njit
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.ndimage import uniform_filter1d
H = pathlib.Path(__file__).resolve().parent; B = H / 'in/bank'; SR = 48000; T = 57.6; N = 2764800; BEAT = .6
IDX = {}; _X = {}
for r in json.loads((B / 'index.json').read_text()): IDX.setdefault(r['k'], []).append(r)
def wav(n):
    if n not in _X:
        if len(_X) > 26: _X.pop(next(iter(_X)))
        _X[n] = np.load(B / f'{n}.npy')
    return _X[n]
PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(s): m = re.fullmatch(r'([A-G])(#|b)?(-?\d)', s); return PC[m[1]] + {'#': 1, 'b': -1, None: 0}[m[2]] + 12 * (int(m[3]) + 1)
@njit(cache=True, fastmath=True)
def _read(x, pos, out):
    """band-limited reading of a recording at moving positions (12 neighbours)"""
    n = len(x)
    for j in range(len(pos)):
        p = pos[j]; i = int(np.floor(p)); f = p - i; a = 0.; b = 0.
        for k in range(-5, 7):
            q = i + k
            if q < 0 or q >= n: continue
            d = k - f; w = 1. if abs(d) < 1e-9 else np.sin(np.pi * d) / (np.pi * d) * np.cos(np.pi * d / 12.5) ** 2; a += x[q, 0] * w; b += x[q, 1] * w
        out[j, 0] = a; out[j, 1] = b
def read(x, pos): o = np.empty((len(pos), 2), np.float32); _read(x, pos.astype(np.float64), o); return o
def add(bus, y, t):
    a = int(round(t * SR)) % N; n = len(y)
    while n > 0: k = min(n, N - a); bus[a:a + k] += y[:k]; y = y[k:]; n -= k; a = 0
def place(y, p, w=.6):
    """seat in the room: p -1 left .. 1 right, w = how wide the recording itself stays"""
    m = y.mean(1); s = (y[:, 0] - y[:, 1]) / 2 * w; a = (np.clip(p, -1, 1) + 1) * np.pi / 4; return np.stack([m * np.cos(a) + s * .7, m * np.sin(a) - s * .7], 1) * 1.414
def slow(n, step, rng): k = max(4, n // step + 4); z = np.convolve(rng.standard_normal(k + 2), [.25, .5, .25], 'valid'); return np.interp(np.arange(n) / step, np.arange(k), z)
# what each section is: recordings, seat, desks, how far away (0 near .. 1), loudness trim in dB
INST = dict(vn1=dict(k='vln', pan=-.55, desks=4, far=.42, trim=0), vn2=dict(k='vln', pan=-.22, desks=4, far=.5, trim=0), va=dict(k='vla', pan=.18, desks=4, far=.5, trim=0), vc=dict(k='vc', pan=.42, desks=3, far=.42, trim=0, plus='solovc'), vc2=dict(k='vc', pan=.55, desks=3, far=.5, trim=0),
            cb=dict(k='cb', pan=.30, desks=4, far=.5, trim=0), sv=dict(k='solovn', pan=-.12, desks=1, far=.26, trim=0), sc=dict(k='solovc', pan=.16, desks=1, far=.28, trim=0), rub=dict(k='rub', pan=.0, desks=1, far=.62, trim=0), gl=dict(k='glass', pan=-.1, desks=1, far=.42, trim=0), hp=dict(k='pan', pan=.05, desks=1, far=.16, trim=0))
# the recordings hardly swing (5 cents, the solo cello not at all), so the players' left hands do it: the reading of the recording moves a little. depth in cents, swings a second
VIB = dict(vln=(10, 5.6), vla=(9, 5.4), vc=(8, 5.2), solovn=(23, 5.7), solovc=(14, 5.2), cb=(3.5, 4.7))
def swing(n, k, dyn, legato, rng):
    """a living vibrato: it starts late, grows, is never quite even, and is wider when they play louder"""
    d, v = VIB[k]; t = np.arange(n) / SR; v = v * (1 + rng.normal(0, .035)); ph = 2 * np.pi * np.cumsum(v * (1 + .05 * slow(n, 12000, rng))) / SR + rng.uniform(0, 6.28); late = rng.uniform(.10, .26); a = np.clip((t - late) / .45, 0, 1); a = a * a * (3 - 2 * a); a = .4 + .6 * a if legato else a
    return d * a * (.62 + .55 * np.clip(dyn, 0, 1)) * (1 + .22 * slow(n, 16000, rng)) * np.sin(ph), 1 + .03 * a * np.sin(ph + .7)
BODY = None
def body(y):
    """the wood of the violin: fixed narrow resonances, so that a swinging tone also shimmers"""
    global BODY
    if BODY is None:
        L = []
        for f, db in ((470, 2.), (700, -1.8), (980, 2.2), (1350, -2.), (1720, 2.4), (2150, -2.2), (2600, 2.6), (3150, -2.4), (3800, 2.2), (4700, -2.)): A = 10 ** (db / 40); w = 2 * np.pi * f / SR; a = np.sin(w) / 2 / 9; L.append(np.array([1 + a * A, -2 * np.cos(w), 1 - a * A, 1 + a / A, -2 * np.cos(w), 1 - a / A]) / (1 + a / A))
        BODY = np.array(L)
    return sosfilt(BODY, y, axis=0).astype('f4')
RANGE = dict(vln=5, vla=4, vc=4, solovn=4, solovc=3, cb=3.6, rub=14)
def choose(k, m, need, dyn, j, rng, used, only=None):
    """the j-th desk's recording"""
    best = []
    for r in IDX[k]:
        if only and only not in r['n']: continue
        d = m - r['p']; c = abs(d) * (1.15 if d > 0 else 1.) + (4 * (abs(d) - RANGE[k]) if abs(d) > RANGE[k] else 0) + abs(r['dyn'] - dyn) * (9 if k in ('vln', 'vla', 'vc', 'solovn') else 3.2) + max(0, need * 2 ** (d / 12) + .35 - (r['e'] - r['s']) / SR) * (1.6 if k == 'cb' else .8) + used.get(r['n'], 0) * 1.7 + rng.random() * .35; best.append((c, r['n'], r))
    best.sort(key=lambda q: q[:2]); return best[min(j, len(best) - 1)][2]
SPK = {}
def speak(r):
    """the moment at which a recorded bow has 70 % of its strength: players begin early so that the tone is there on the beat"""
    if r['n'] not in SPK: x = wav(r['n']); z = r['s'] + int(1.2 * SR); e = np.sqrt(uniform_filter1d((x[:z].astype(float) ** 2).mean(1), 1920, mode='nearest')); lev = np.median(e[r['s']:z]); k = np.nonzero(e[r['a']:] > .7 * lev)[0]; SPK[r['n']] = r['a'] + int(k[0]) if len(k) else r['s']
    return SPK[r['n']]
def shape(k, m, sec, dyn, fresh, j, rng, used, cents, steps, prev, noglide=False, lead=.1):
    """sec seconds of one bow at pitch m, made even and set to loudness 1. dyn: array 0..1. steps: extra bend in semitones"""
    n = len(dyn); mean = float(dyn.mean()); lay = []; w = np.clip((dyn - .22) / .62, 0, 1); two = k in ('vln', 'vla', 'vc')          # a soloist is one player: never two recordings at once, they would beat against each other
    c = cents + slow(n, 14400, rng) * (3. if k != 'rub' else 1.) + steps * 100
    sway = 1.
    if k in VIB: v, sway = swing(n, k, dyn, not fresh, rng); c = c + v
    if not fresh and prev is not None and not noglide: c = c + np.clip((prev - m) * 100, -130, 130) * np.exp(-np.arange(n) / SR / .035)
    for q in ((0, 1) if two else (float(np.clip(mean, 0, 1)),)):
        if two and ((q == 0 and w.min() > .98) or (q == 1 and w.max() < .02)): lay.append(None); continue
        r = choose(k, m, sec, q, j, rng, used); used[r['n']] = used.get(r['n'], 0) + 1; x = wav(r['n'])
        a = speak(r) - int(.45 * lead * SR * 2 ** ((m - r['p']) / 12)) if fresh else r['s'] + int(rng.uniform(.05, .35) * SR)
        pos = a + np.cumsum(2 ** ((m - r['p'] + c / 100) / 12)); end = r['e'] - .06 * SR; L = max(end - r['s'] - .3 * SR, .4 * SR)
        if pos[-1] > end: over = np.maximum(pos - end, 0); pos = np.where(over > 0, end - np.abs((over + L) % (2 * L) - L), pos)             # a very long note: the reading turns round inside the steady part
        y = read(x, pos); e = np.sqrt(uniform_filter1d((y ** 2).mean(1).astype(float), 8640, mode='nearest')) + 1e-9; ref = np.percentile(e, 65); g = np.clip(ref / e, .35, 3.) ** .85
        if fresh: z = min(n, int(.22 * SR)); g[:z] = 1 + (g[:z] - 1) * np.linspace(0, 1, z)
        lay.append(y * (g / ref)[:, None].astype('f4'))
    if two and lay[0] is not None and lay[1] is not None: y = lay[0] * np.cos(w * np.pi / 2)[:, None].astype('f4') + lay[1] * np.sin(w * np.pi / 2)[:, None].astype('f4')
    else: y = lay[0] if lay[0] is not None else lay[1]
    if k in VIB: y = sosfilt(butter(4, 440 * 2 ** ((m - 69) / 12) * .6, 'high', fs=SR, output='sos'), y, axis=0) * sway[:, None]; y = body(y) if k == 'solovn' else y
    return y.astype('f4')
SHELF = butter(1, 1400, fs=SR, output='sos')
def level(d): return 10 ** (-29 * (1 - np.clip(d, 0, 1.1)) ** 1.08 / 20) if np.ndim(d) == 0 else 10 ** (-29 * np.clip(1 - d, 0, 1) ** 1.08 / 20)
def strings(bus, name, notes, dyn, seed=0, bend=None, desks=None, vibe=None, legato=.10):
    """notes: list of dict(b, d, m, new, sl). dyn(beat) -> 0..1"""
    I = INST[name]; k = I['k']; D = desks or I['desks']; D = D + (1 if I.get('plus') else 0); notes = sorted(notes, key=lambda q: (q['b'], q['m']))
    for j in range(D):
        rng = np.random.default_rng(zlib.crc32(f'{name}{j}{seed}'.encode())); used = {}; lazy = rng.normal(0, .010) if D > 1 else 0; cents = rng.normal(0, 3.5) if D > 1 else 0; kk = I['plus'] if I.get('plus') and j == D - 1 else k; prev = None
        for i, q in enumerate(notes):
            voice = [p for p in notes[:i] if abs(p['b'] + p['d'] - q['b']) < .02 and abs(p['m'] - q['m']) <= 12]; before = min(voice, key=lambda p: abs(p['m'] - q['m'])) if voice else None; after = any(abs(p['b'] - q['b'] - q['d']) < .02 and not p.get('new') for p in notes[i + 1:i + 9])
            fresh = q.get('new', False) or before is None; soft = float(dyn(q['b'] + .1)); t0 = q['b'] * BEAT + lazy + rng.normal(0, .008 if D > 1 else .006); att = float(np.interp(soft, [.05, .3, .6, 1], [.42, .24, .12, .07])) * q.get('att', 1) if fresh else legato; lead = att * .45 + (.05 if k == 'cb' else 0) if fresh else legato * .5
            rel = (legato * 1.15 if after else float(np.interp(soft, [.05, .3, 1], [.75, .5, .32]))) * q.get('rel', 1); left = q['d'] * BEAT + lead + rel; st = t0 - lead; first = True; mx = 5.6 if k != 'rub' else 14
            while left > .06:
                sec = left if left <= mx + 1.2 else mx * rng.uniform(.72, 1.); n = int(sec * SR); tb = (st + np.arange(n) / SR); d = dyn(tb / BEAT); u = np.clip((tb / BEAT - q['b']) / q['d'], 0, 1); arch = (.045 * np.sin(np.pi * np.minimum(1, u ** .8)) - .02) * min(1., q['d'] / 2) if k != 'rub' else 0; d = np.clip(d + arch + q.get('v', 0), .02, 1.08)
                y = shape(kk, q['m'], sec, d, fresh and first, j if kk == k else 0, rng, used, cents, bend(tb) if bend is not None else 0, before['m'] if before is not None and first else None, not first, lead); used = {a: b * .72 for a, b in used.items()}
                e = level(d); fi = min(n // 2, int((att if first else .11) * SR)); fo = min(n // 2, int((rel if sec >= left else .13) * SR)); e[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** (1.6 if fresh and first else 1.); e[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** (1. if after or sec < left else 1.7)
                y = sosfilt(butter(4, 440 * 2 ** ((q['m'] - 69) / 12) * .75, 'high', fs=SR, output='sos'), y, axis=0).astype('f4') if k == 'rub' else y; lo = sosfilt(SHELF, y, axis=0).astype('f4'); hi = np.clip(.52 + .40 * d, .5, .94)[:, None].astype('f4'); y = (lo + (y - lo) * hi) * (e * .09 / np.sqrt(D))[:, None].astype('f4'); p = I['pan'] + ((j - (D - 1) / 2) * .16 if D > 1 else 0)
                add(bus, place(y, p, .75 if D > 1 else .35).astype('f4'), st); st += sec - (.12 if sec < left else 0); left -= sec - (.12 if sec < left else 0) if sec < left else left; first = False
    return bus
SIDES = json.loads((B / 'sides.json').read_text()) if (B / 'sides.json').exists() else {}
def clean(y, r, m, scale):
    """takes out side tones of a recording that do not belong to the key"""
    L = []
    for s, d in SIDES.get(r['n'], []):
        q = m + s; off = abs(q - round(q))
        if scale and round(q) % 12 in scale and off < .3: continue
        f = 440 * 2 ** ((q - 69) / 12)
        if 60 < f < 15000: A = 10 ** ((-16 if r['k'] == 'pan' else -9) / 40); w = 2 * np.pi * f / SR; a = np.sin(w) / 2 / (16 if r['k'] == 'pan' else 10); L.append(np.array([1 + a * A, -2 * np.cos(w), 1 - a * A, 1 + a / A, -2 * np.cos(w), 1 - a / A]) / (1 + a / A))
    return sosfilt(np.array(L), y, axis=0).astype('f4') if L else y
PURE = {'glass_478038_752': 2.5, 'glass_478038_1880': .8}                 # glasses with a rough second tone are taken last
def pluck(bus, name, notes, dyn, seed=0, spread=.35, bright=1.0, bend=None, human=.007, scale=None):
    """struck glass or handpan: notes dict(b, d, m, v). Repeated notes come from different recordings, soft strokes are duller"""
    I = INST[name]; k = I['k']; rng = np.random.default_rng(zlib.crc32(f'{name}{seed}'.encode())); used = {}; C = IDX[k]
    for q in sorted(notes, key=lambda q: q['b']):
        v = float(np.clip(dyn(q['b']) + q.get('v', 0) + rng.normal(0, .018), .03, 1.05)); L = []
        for r in C:
            d = q['m'] - r['p']; lim = 2.6 if k == 'pan' else 6.5; L.append((abs(d) * (1.2 if d < 0 else 1.) * (1 if k == 'pan' else .5) + (6 * (abs(d) - lim) if abs(d) > lim else 0) + used.get(r['n'], 0) * (1.9 if k == 'pan' else 1.6) + rng.random() * .3 + (.5 * abs(d) + sum(10 ** (v / 20) for s, v in SIDES.get(r['n'], []) if scale and (round(q['m'] + s) % 12 not in scale or abs(q['m'] + s - round(q['m'] + s)) > .3)) * 1.6 if k == 'pan' else PURE.get(r['n'][:-2], 0)), r['n'], r))
        r = min(L, key=lambda z: z[:2])[2]; used = {a: b * .8 for a, b in used.items()}; used[r['n']] = 1.; x = wav(r['n']); step = 2 ** ((q['m'] - r['p'] + rng.normal(0, .015)) / 12); n = int(min((len(x) - 8) / step, 9.5 * SR)); t0 = q['b'] * BEAT + rng.normal(0, human)
        pos = np.arange(n) * step if bend is None else np.cumsum(step * 2 ** (bend(t0 + np.arange(n) / SR) / 12)); y = read(x, np.minimum(pos, len(x) - 1.)) * np.float32(.10 / r['r'])
        y = clean(y, r, q['m'], scale)
        if k == 'glass': y = sosfilt(butter(4, 440 * 2 ** ((q['m'] - 69) / 12) * .72, 'high', fs=SR, output='sos'), y, axis=0).astype('f4')
        lo = sosfilt(butter(1, (1500 if k == 'pan' else 3800), fs=SR, output='sos'), y, axis=0).astype('f4'); h = float(np.clip(.18 + 1.0 * v, .15, 1.1)) * bright; y = lo + (y - lo) * np.float32(h)
        if q.get('damp'): z = int(q['damp'] * BEAT * SR); f = int(.25 * SR); y = y[:z + f]; y[-min(f, len(y)):] *= np.cos(np.linspace(0, np.pi / 2, min(f, len(y)))) [:, None].astype('f4') ** 2
        side = I['pan'] + (spread * np.sin(q['m'] * 1.7) + rng.normal(0, .05)); add(bus, (place(y, side, .5) * np.float32(level(v) * q.get('g', 1))).astype('f4'), t0 - 96 / SR / step)
    return bus
