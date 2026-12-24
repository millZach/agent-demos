"""Crash Test: every sound that is not music, 47.0 s, one stem. All of them made with Astra 6.3 (astra/, see SOURCES.md), slowed down where time is slow, and placed where things happen in the picture. hits.json (hits.py) holds the moments at which heavy pieces of glass, wood and ice really meet.
python effects.py -> out/effects.wav, out/cues.json (what should be heard when, for check_effects.py)"""
import json, os, sys, glob, numpy as np, soundfile as sf
from orch import SR, HERE, Mix, read, pan, band, finish, master
from scipy.ndimage import gaussian_filter1d
END = 47.0; OFF = 0.0; R = np.random.default_rng(1959); _S = {}; _E = {}; CUES = []
db = lambda x: 10 ** (x / 20)
def src(n):
    n = str(n)
    if n not in _S: x, sr = sf.read(glob.glob(f'{HERE}/astra/{n}_*.wav')[0], dtype='float32', always_2d=True); x = x if x.shape[1] == 2 else np.repeat(x, 2, 1); x = np.repeat(x[:, :1], 2, 1) if np.corrcoef(x[:, 0], x[:, 1])[0, 1] < -.1 else x; x = x[:int(8.2 * sr)] if n == 'a14' else x; _S[n] = (band(x, 28), sr)          # one side of the skid was upside down; the butter has a click at its end
    return _S[n]
def events(n, a=0, b=1e9):
    """the attacks in a recording, strongest first: (seconds, length until it has died away)"""
    k = (str(n), a, b)
    if k not in _E:
        x, sr = src(n); h = sr // 200; e = np.abs(x[:len(x) // h * h]).max(1).reshape(-1, h).max(1); L = 20 * np.log10(gaussian_filter1d(e, .8) + 1e-5); r = L - np.minimum.reduce([np.roll(L, j) for j in range(2, 9)]); fl = np.percentile(L, 30); o = []
        for i in np.argsort(-L):
            if L[i] < max(fl + 6, L.max() - 34) or len(o) > 60: break
            if a <= i / 200 <= b and r[max(0, i - 3):i + 2].max() > 7 and all(abs(i - j) > 24 for j in o): o.append(int(i))
        q = sorted(o); out = []
        for i in o: nx = [j for j in q if j > i + 24]; z = L[i:i + 1200]; d = int(np.argmax(z < max(fl + 3, L[i] - 30))) or len(z); out.append((i / 200, min(d, (nx[0] - i) if nx else 9999, 1200) / 200))
        _E[k] = out or [(float(np.argmax(L)) / 200, 1.0)]
    return _E[k]
def snap(bus, n, t, g=0., rate=1.0, k=0, at=None, length=None, lo=None, hi=None, p=0., wet=.35, dive=None, a=0, b=1e9, fade=.35, rev=False, pre=.012, fall=20, soft=.004):
    """one recorded blow or crack so that its attack lands on t. g in dB (its peak). k: the k-th strongest in the recording. dive=(rate at the hit, rate later, seconds): time slows down inside it"""
    x, sr = src(n)
    if at is None: E = events(n, a, b); at, d = E[k % len(E)]; d = d * 1.15 + .05
    else: d = 1.5
    d = length or d; m = int((d + pre) / rate * SR) if dive is None else int((length or d) * SR); s = max(1, (at - pre) * sr)
    if dive is not None: tt = np.arange(m) / SR; q = np.interp(tt, [0, .03, dive[2], 99], [dive[0], dive[0], dive[1], dive[1]]) * sr / SR; lead = pre / dive[0]
    else: q = rate * sr / SR; lead = pre / rate
    m = max(m, 600); y = read(x, s, q, m); f = min(int(fade / 1.0 * SR), m // 2); y[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None] ** 2; f = min(int(min(soft, max(lead, soft if soft > .004 else lead)) * SR) + 4, m // 2); y[:f] *= np.linspace(0, 1, f)[:, None] ** (1 if soft <= .004 else 1.5)
    if lo or hi: y = band(y, lo, hi)
    if dive is None and not rev: i = int(lead * SR); z = np.arange(len(y)) - i; y = y * db(-fall * np.clip(z / max(1, len(y) - i), 0, 1))[:, None]        # the blow dies away, the wind behind it goes with it
    y = y / (np.abs(y).max() + 1e-6) * db(g)
    if rev: y = y[::-1]; lead = len(y) / SR
    bus.put(pan(y, p), t - lead, 1.0, wet)
def bed(bus, n, env, rate=1.0, start=0., end=None, lo=None, hi=None, p=0., wet=.25, tame=.35):
    """a texture. env: [(film second, dB), ...]; rate: number or [(film second, rate), ...]. tame evens out its loudness a little"""
    x, sr = src(n); x = x[int(start * sr):int(end * sr) if end else None]; t0, t1 = env[0][0], env[-1][0]; m = int((t1 - t0) * SR); tt = t0 + np.arange(m) / SR; r = (np.interp(tt, *zip(*rate)) if isinstance(rate, list) else np.full(m, float(rate))) * sr / SR; need = int(r.sum()) + 8; c = min(int(.25 * sr), len(x) // 4)
    while len(x) < need: w = np.linspace(0, 1, c)[:, None].astype(np.float32); y0 = x; x = np.concatenate([y0[:-c], y0[-c:] * np.sqrt(1 - w) + src(n)[0][int(start * sr):][:c] * np.sqrt(w), src(n)[0][int(start * sr):int(end * sr) if end else None][c:]])
    y = read(x, 1, r, m)
    if lo or hi: y = band(y, lo, hi)
    e = np.sqrt(gaussian_filter1d((y.astype(float) ** 2).mean(1), .15 * SR, truncate=3)) + 1e-5; ref = np.sqrt((y ** 2).mean()) + 1e-6; y = y / ref * ((ref / e) ** tame)[:, None] * .1; y = y * db(np.interp(tt, *zip(*env)))[:, None]; f = min(480, m // 3); y[:f] *= np.linspace(0, 1, f)[:, None]; y[-f:] *= np.linspace(1, 0, f)[:, None]; bus.put(pan(y.astype(np.float32), p), t0, 1.0, wet)
def cue(name, t, why='hit'): CUES.append((name, round(float(t) + OFF, 3), why))
class Later:
    """the same bus, but everything lands d seconds later"""
    def __init__(s, m, d): s.m, s.d = m, d
    def put(s, y, t, *a): s.m.put(y, t + s.d, *a)
rnd = lambda a, b: float(R.uniform(a, b))
def pick(L): return L[int(R.integers(len(L)))]

H = json.load(open(os.environ.get('HITS', HERE + '/hits.json'))); J = H['joints']
def inorder(n): return sorted(range(len(events(n))), key=lambda k: events(n)[k][0])
def thud(bus, t, g, rate, hi=300, p=0., wet=.5):
    """weight: the deep blow of the car on the wall"""
    snap(bus, 'a01', t, g, rate, hi=hi, p=p, wet=wet, length=1.8)
def flow(zone, g, t0, t1, low=-26):
    """how much of this material is on the move right now, as a loudness curve for bed()"""
    return [(t0 - .5, -50)] + [(t, g + max(low, 20 * np.log10(v + 1e-3))) for t, v in H[zone]['flow'] if t0 <= t <= t1] + [(t1 + .5, -50)]
def knocks(m, zone, clips, g, rate, t0, t1, busy=(), length=.35, lo=150, hi=None, wet=.45, near=.07, weight=None):
    """every heavy piece that hits something: one short knock at that moment, on its side of the picture, louder the harder it hits"""
    for t, s, p, broke in H[zone]['hits']:
        if t0 <= t <= t1 and all(abs(t - b) > near for b in busy): snap(m, pick(clips), t, g + 16 * np.log10(max(s, .08)), rate * rnd(.82, 1.2), k=int(R.integers(10)), p=float(np.clip(p, -.85, .85)), wet=wet, length=length, lo=lo, hi=hi, fade=length * .6); s > .45 and cue(zone + ' hit', t); weight and s > .3 and snap(m, weight[0], t, g + 16 * np.log10(s) + weight[1], weight[2], hi=weight[3], lo=35, length=.6, fade=.4, wet=wet * .7)
def end_of(n, floor=26):
    """second at which a recording stops"""
    x, sr = src(n); e = gaussian_filter1d(np.abs(x[:len(x) // 480 * 480]).max(1).reshape(-1, 480).max(1), 1); return float(np.nonzero(e > e.max() * db(-floor))[0][-1]) * 480 / sr

def race(m):
    """0 to 1.5: the car on its cable, everything sinks into the blow"""
    sink = [(0, 1.0), (.85, 1.14), (1.1, .95), (1.3, .5), (1.45, .22), (2.2, .16)]
    bed(m, 'a22', [(0, 0), (.6, 2), (1.25, 6), (1.42, 3), (1.9, -20), (2.2, -40)], sink, start=.4, lo=50, wet=.12); bed(m, 'a22', [(0, -8), (.8, -5), (1.3, -3), (1.5, -12), (1.9, -40)], [(a, b * 1.5) for a, b in sink], start=2.0, lo=900, p=-.3, wet=.2); cue('race', .3, 'bed')
def impact(m):
    """1.40: weight, metal, glass, and the hall. Time slows down inside the blow"""
    t = 1.40; cue('impact', t); snap(m, 'a01', t, 0, dive=(1.0, .34, .8), length=4.6, wet=.45, fade=2.6); snap(m, 'a01', t + .03, -5, dive=(.6, .24, .6), length=3.6, hi=260, wet=.4, fade=2.4); snap(m, 'a02', t + .004, -2, dive=(1.0, .24, .6), length=3.6, wet=.4, fade=2.2, lo=60); snap(m, 'a02', t + .012, -7, dive=(.7, .2, .5), length=2.8, wet=.4, p=.25, fade=1.8, hi=5000)
    snap(m, 'a04', t, -6, dive=(.9, .3, .5), length=1.6, wet=.4, p=-.2, fade=1.2); snap(m, 'a23', t + .03, -13, dive=(1.0, .3, .6), length=2.4, lo=900, p=-.35, wet=.6, fade=1.8)
def steel(m):
    """1.5 to 8: the front folds"""
    bed(m, 'a03', [(1.7, -34), (2.6, -9), (4.5, -6), (6.5, -8), (8.0, -16), (8.8, -44)], .52, start=.95, lo=45, hi=4500, wet=.4); bed(m, 'a03', [(1.6, -26), (3.0, -10), (6.0, -9), (8.4, -18), (9.4, -40)], .34, start=4.0, hi=700, wet=.4, p=-.25); bed(m, 'a03', [(2.8, -44), (3.6, -13), (4.8, -12), (5.7, -30), (6.6, -20), (7.2, -14), (8.0, -40)], .8, start=2.0, lo=500, p=.35, wet=.5)
    o = events('a04'); n = len(o)
    for i, (t, r, g) in enumerate(((1.98, .55, -11), (3.12, .48, -14), (3.50, .52, -8), (4.94, .44, -7), (5.22, .5, -13), (7.05, .42, -11), (7.80, .47, -15))): snap(m, 'a04', t, g + 7, r, k=i % n, p=(-1) ** i * .3, wet=.4, fade=.6, length=.7, fall=24); thud(m, t, g - 3, .7, 240); cue('steel blow', t)
    for i, (t, p, r) in enumerate(((2.30, -.35, .66), (2.70, .1, .56))): snap(m, 'a23', t, -4, r, k=i, length=1.5, p=p, wet=.4, fade=.9, lo=120); snap(m, 'b07', t + .004, -9, .62 - .08 * i, at=(.31, 3.31)[i], length=.4, p=p, wet=.4, fade=.3, hi=2600); cue('headlight', t)
    t = 6.5; snap(m, 'a24', t, -5, .6, length=2.3, p=.2, wet=.35, fade=1.6); cue('tire', t)
def hush(m):
    """5.9 to 8: the paint clears like breath from a window"""
    bed(m, 'a25', [(5.8, -50), (6.3, -14), (6.9, -8), (7.3, -9), (8.1, -28), (8.5, -50)], [(5.8, .42), (7.0, .55), (8.5, .4)], start=.45, lo=140, hi=2400, wet=.35, tame=.5); cue('hush', 7.0, 'bed')
CRACKS = [(7.1, -9), (7.87, -6), (8.67, -4), (9.53, -6), (10.30, -8), (10.90, -5), (11.73, -6), (12.73, -5), (13.30, -3), (14.0, -7), (14.63, -7)]; PISTONS = [8.52, 9.12, 9.86, 10.58, 11.32, 11.66, 12.28, 12.98]
def glass(m):
    n = len(events('a05')); q = len(events('a07'))
    for i, (t, big) in enumerate(CRACKS): s = (-1) ** i; cue('glass crack', t); snap(m, 'a05', t, big, .72 if i % 3 else .6, k=i % n, p=.15 * s, wet=.45, length=1.1, fade=.5); snap(m, 'a05', t + .006, big - 6, .42, k=(i + 3) % n, wet=.45, p=-.2 * s, length=1.0, hi=3500, fade=.7)
    for i, t in enumerate(PISTONS):
        if i in (3, 6): continue          # these two are covered by a big crack
        snap(m, 'b07', t, (-9, -12, -8, 0, -11, -13, 0, -9)[i], (.46, .40, .50, 0, .43, .38, 0, .48)[i], at=(.31, 3.31, 6.31)[i % 3], length=.36, p=.12 * (-1) ** i, wet=.5, fade=.3, lo=40, hi=(1700, 1300, 2100, 0, 1500, 1200, 0, 1900)[i], fall=26); cue('piston', t)
    bed(m, 'a06', flow('glass', -5, 7.6, 16.6), .55, start=.5, lo=180, wet=.55, tame=.3); bed(m, 'a06', flow('glass', -9, 8.0, 17.0), .38, start=4.0, hi=5000, p=-.35, wet=.6, tame=.3); knocks(m, 'glass', ['a06', 'a05', 'a06'], -14, .72, 7.6, 16.5, [t for t, _ in CRACKS] + PISTONS, lo=250, hi=7000, weight=('b07', -7, .42, 600))
WOOD = [(15.50, -8), (15.87, -6), (16.17, -7), (16.80, -1), (17.17, -2), (17.97, -4), (19.13, -7), (19.43, -5), (20.07, -4), (20.60, -6), (21.37, -4), (22.50, -4)]          # when the planks really break off (hits.json)
def wood(m):
    for i, t in enumerate((13.3, 13.95, 14.5, 14.95, 15.25)): snap(m, 'a26', t, -3 + .6 * i, .62, at=(1.93, 3.46, 6.45, .22, 4.88)[i], length=(.45, .5, .42, .8, .55)[i], p=(-1) ** i * .3, wet=.3, fade=.5, lo=90, pre=.08, fall=8); cue('grain creak', t + .1, 'bed')
    bed(m, 'a26', [(13.2, -44), (14.2, -13), (15.4, -8), (16.2, -28)], .5, start=.2, end=1.0, lo=100, wet=.4, p=-.15); n = len(events('a08'))
    for i, (t, big) in enumerate(WOOD): s = (-1) ** i; cue('wood crack', t); snap(m, 'a08', t, big, .66, k=i % n, p=.2 * s, wet=.35, length=1.2, lo=60, fade=.6); snap(m, 'a08', t + .012, big - 6, .42, k=(i + 4) % n, p=-.25 * s, wet=.4, length=1.1, lo=50, hi=5000, fade=.7); thud(m, t, big - 10, .8, 260)
    bed(m, 'a09', [(15.3, -44), (16.2, -11), (19.5, -9), (21.8, -13), (22.9, -46)], .55, start=.3, lo=110, wet=.35, p=.2); bed(m, 'a10', flow('wood', -3, 15.7, 27.5), .62, start=.3, lo=70, wet=.35, p=-.15, tame=.3); bed(m, 'a10', flow('wood', -8, 16.5, 28.5), .42, start=5.0, hi=3500, wet=.4, p=.3, tame=.3)
    knocks(m, 'wood', ['a10', 'a11', 'a10', 'a08'], -9, .72, 15.6, 28.5, [t for t, _ in WOOD], lo=110, length=.4, weight=('a10', -4, .38, 420)); n = len(events('a11'))
    for i, (k, t) in enumerate(sorted(J.items(), key=lambda a: a[1])): 7 < t < 26 and (snap(m, 'a11', t, -7 if 'neck' in k else -9, .62 if 'neck' in k or 'abdomen' in k else rnd(.72, .9), k=i % n, p=(-1) ** i * .2, wet=.4, length=.45, lo=90, hi=3800, fade=.3), cue(k, t))          # the wooden man's joints give way, inside the heap
ICE = [(21.8, -7), (22.57, -1), (23.57, -5), (24.30, -7), (25.13, -1), (25.77, -2), (26.47, -5), (26.87, -3), (27.70, -3)]
def ice(m):
    bed(m, 'a27', [(20.2, -46), (20.9, -11), (21.8, -7), (22.8, -13), (24.5, -44)], 1.15, start=.3, lo=2200, wet=.5, p=.1, tame=.2); cue('frost', 21.3, 'bed'); n = len(events('a12'))
    for i, (t, big) in enumerate(ICE): s = (-1) ** i; cue('ice boom', t); snap(m, 'c12' if i % 2 else 'b12', t, big, (.66, .58, .72)[i % 3], at=((2.76, 7.62, .41) if i % 2 == 0 else (.41, 5.25, 7.73))[i // 2 % 3], length=1.9, lo=34, fade=1.3, fall=14, wet=.5, p=-.1 * s); snap(m, 'a12', t + .004, big - 6, .60, k=i % n, p=.15 * s, wet=.6, length=1.2, lo=200, fade=.8, fall=26)
    bed(m, 'a13', flow('ice', -6, 21.9, 30.0), .62, start=.3, lo=150, wet=.5, p=-.2, tame=.3); bed(m, 'b13', flow('ice', -9, 22.4, 31.0), .45, start=1.0, hi=5000, wet=.55, p=.3, tame=.3); knocks(m, 'ice', ['a13', 'a12', 'b13', 'a12'], -10, .92, 21.8, 31.0, [t for t, _ in ICE], lo=200, wet=.55, weight=('b12', -5, .9, 380))
def butter(m):
    """28.5 to 34.5: very close, thick, short folds, almost nothing between them"""
    for i, (t, n, at, l, r, g) in enumerate(((28.75, 'b14', 1.62, .50, .78, -14), (29.55, 'e14', .42, .50, .72, -15), (30.35, 'b14', 2.36, .50, .72, -13), (31.15, 'e14', 5.12, .55, .80, -15), (32.0, 'b14', 4.50, .42, .66, -13), (32.75, 'e14', .46, .46, .62, -15), (33.55, 'b14', 5.52, .28, .60, -14))): snap(m, n, t, g, r, at=at, length=l, p=(-1) ** i * .1, wet=.03, lo=55, hi=1250, fade=.35, pre=.14, soft=.20, fall=8); snap(m, n, t + .05, g - 1, r * .55, at=at + .05, length=l * .7, p=-(-1) ** i * .08, wet=.03, lo=40, hi=520, fade=.35, pre=.10, soft=.20, fall=8); cue('butter fold', t, 'bed')
def rubber(m):
    """34.5 to 39.6: one block of rubber that creaks tighter and tighter, no second like the one before; then a last shiver that dies away until 40.0"""
    bed(m, 'b13', [(34.5, -50), (36.0, -26), (38.5, -18), (39.55, -14), (39.64, -50)], [(34.5, .28), (39.6, .42)], start=1.2, end=4.6, lo=32, hi=300, wet=.12, tame=.6)          # the weight that leans on it
    bed(m, 'e15', [(34.4, -44), (35.1, -14), (37, -10), (38.4, -7), (39.0, -7), (39.55, -5), (39.60, -7), (39.66, -30)], [(34.4, .52), (37.0, .58), (39.0, .64), (39.66, .68)], start=7.35, end=11.0, lo=50, hi=5000, wet=.16, tame=.3)
    bed(m, 'e15', [(34.4, -46), (35.4, -16), (37, -12), (38.8, -7), (39.55, -4), (39.66, -34)], [(34.4, .36), (39.66, .52)], start=2.0, end=6.9, lo=38, hi=1100, wet=.16, p=.15, tame=.4)
    bed(m, 'd15', [(34.4, -50), (35.6, -22), (37.5, -14), (39.0, -6), (39.58, -1), (39.66, -28)], [(34.4, .45), (39.66, .72)], start=1.0, end=6.0, lo=120, hi=4000, wet=.16, p=-.15, tame=.2)
    bed(m, 'd15', [(39.58, -40), (39.64, -9), (39.72, -6), (39.86, -11), (40.02, -40)], [(39.58, 1.0), (40.02, 1.25)], start=10.3, end=11.6, lo=90, hi=3500, wet=.12, tame=0)
    cue('rubber creak', 38.8, 'bed')
REL, LAND2 = 40.30, 41.136                                                          # the rubber lets go, the wheels touch the floor again (src/clock.py)
def across(m, a, t0, t1, p0, p1, g=1.4):
    """moves what is on bus a through the picture"""
    t = np.arange(a.n) / SR; k = np.interp(t, [t0, t1], [p0, p1]); L, Q_ = np.cos((k + 1) * np.pi / 4), np.sin((k + 1) * np.pi / 4)
    for b, c in ((m.dry, a.dry), (m.wet, a.wet)): v = c.mean(1) * g; b[:, 0] += v * L; b[:, 1] += v * Q_
def repair(m):
    """40.3 to 40.9: the car snaps back at real speed. The rubber lets go, then the crash runs home like a zip: butter, ice, planks, glass, steel. Under it the crash runs backwards and swells up to the moment the nose leaves the wall"""
    t = REL; cue('rubber lets go', t); snap(m, 'a16', t, -1, 1.0, length=1.4, wet=.25, lo=40, fade=.7); thud(m, t, -4, 1.0, 320, wet=.3); Hh = 40.905          # the nose leaves the wall
    snap(m, 'a02', Hh, -5, 1.3, length=.80, rev=True, wet=.3, lo=50, fade=.12); snap(m, 'a01', Hh - .004, -7, 1.2, length=.60, rev=True, wet=.35, p=-.15, fade=.3); snap(m, 'a06', Hh - .06, -13, 1.2, length=.50, rev=True, wet=.4, p=.3, lo=600, fade=.3)
    for i, t in enumerate((40.440, 40.478, 40.512)): snap(m, 'a14', t, -7, 1.3 + .1 * i, at=(3.66, 5.5, 1.55)[i], length=.22, hi=3800, wet=.12, p=(-1) ** i * .2, fade=.1); cue('butter', t, 'bed')
    for i, t in enumerate((40.532, 40.553, 40.577, 40.598)): snap(m, 'a12' if i % 2 else 'a13', t, -4, 1.15 + .05 * i, k=i, length=.14, lo=250, wet=.35, p=(-1) ** i * .35, fade=.08); cue('ice', t)
    for i, t in enumerate((40.615, 40.634, 40.652, 40.672, 40.691)): snap(m, 'a11' if i % 2 else 'a08', t, -4, 1.05 + .06 * i, k=i, length=.17, wet=.3, p=(-1) ** i * .3, fade=.08); cue('plank', t)
    for i, t in enumerate((40.712, 40.733, 40.752, 40.773, 40.794)): snap(m, 'a05' if i % 2 else 'a07', t, -5, 1.15 + .04 * i, k=i, length=.10, lo=600, wet=.35, p=(-1) ** i * .4, fade=.05); cue('glass', t)
    for i, t in enumerate((40.822, 40.842, 40.861, 40.882)): snap(m, 'a04', t, -4, .95 + .05 * i, k=i, length=.22, lo=150, wet=.3, p=(-1) ** i * .3, fade=.12); cue('dent', t)
    cue('off the wall', Hh); snap(m, 'a04', Hh, -1, .8, k=0, length=.9, wet=.4, lo=70, fade=.6); snap(m, 'a02', Hh + .004, -8, 1.0, length=1.0, lo=500, wet=.5, p=-.3, fade=.8); thud(m, Hh, -7, 1.2, 340, wet=.3)
    a = Mix(58); bed(a, 'a25', [(40.28, -44), (40.45, -8), (40.80, 3), (40.98, 0), (41.25, -18), (41.6, -46)], [(40.28, 1.0), (40.8, 2.0), (41.6, 1.1)], start=1.0, lo=120, hi=7000, wet=.3, tame=.8); bed(a, 'a22', [(40.28, -50), (40.5, -16), (40.80, -6), (40.98, -9), (41.2, -44)], [(40.28, 1.2), (40.8, 2.4), (41.2, 1.6)], start=.5, lo=500, hi=6000, wet=.3); across(m, a, 40.3, 41.15, -.6, .45)          # the air it takes with it, from the wall on the left to the open floor on the right
def wave(m):
    """41.2 to 41.84: the paint runs back over the car from tail to nose. Only a soft brush of air that passes from right to left"""
    a = Mix(58); bed(a, 'a25', [(41.12, -46), (41.35, -14), (41.6, -8), (41.8, -13), (42.05, -46)], [(41.1, 1.3), (41.5, 1.7), (42.05, 1.1)], start=.9, lo=400, hi=8000, wet=.3, tame=.8); across(m, a, 41.15, 41.9, .7, -.7); cue('paint wave', 41.55, 'bed')
def skid(m):
    """41.14 to 41.93: the wheels are locked, the tyres scream over the floor and stop"""
    x, sr = src('a18'); e = gaussian_filter1d(np.abs(x[:len(x) // 480 * 480]).max(1).reshape(-1, 480).max(1), 2); w = np.nonzero(e > e.max() * .22)[0]; s0 = float(w[0]) * .01; L = min(1.4, max(.5, float(w[-1]) * .01 - s0)); r = float(np.clip(L / .80, .8, 1.35))
    bed(m, 'a18', [(41.10, -46), (41.145, -4), (41.45, -3), (41.80, -6), (41.92, -11), (41.98, -50)], [(41.1, r), (41.6, r), (41.97, r * .85)], start=max(0., s0 - .04), lo=250, wet=.25, tame=.35); bed(m, 'a22', [(41.10, -44), (41.16, -4), (41.7, -9), (41.95, -16), (42.0, -46)], [(41.1, 1.2), (41.95, .4)], start=2.0, hi=1500, lo=50, wet=.12); cue('skid', 41.5, 'bed'); thud(m, 41.93, -13, 1.1, 260); snap(m, 'a19', 41.94, -11, .9, k=0, length=.6, lo=120, wet=.2, fade=.4); cue('stands', 41.94)
def ending(m):
    t = LAND2; cue('landing', t); snap(m, 'a17', t, 0, 1.0, k=0, length=1.8, wet=.3, fade=.9); thud(m, t, -1, .9, 260, wet=.3); thud(m, t + .16, -12, 1.0, 260)
    for i, (t, g) in enumerate(((42.10, -25), (42.86, -33))): snap(m, 'b19', t, g, .40 - .04 * i, at=(3.38, 4.62)[i], length=.18, lo=60, hi=850, wet=.2, p=(-1) ** i * .2, fade=.2, pre=.04, fall=8, soft=.07); cue('spring', t, 'bed')
    # 43.55 to 44.75 the head turns on its black rubber neck (the dummy is itself again): dry, small, close. The dull click at its end falls on 44.68
    bed(m, 'g20', [(43.50, -44), (43.66, -10), (44.0, -8), (44.46, -8), (44.64, -44)], 1.25, start=1.50, end=2.94, lo=90, hi=2600, wet=.06, tame=.45); bed(m, 'g20', [(43.52, -46), (43.68, -17), (44.42, -16), (44.62, -46)], .6, start=.88, end=1.54, lo=260, hi=4200, wet=.06, tame=.4); snap(m, 'f20', 44.68, -11, .95, at=2.155, length=.12, wet=.08, lo=80, hi=3000, fade=.06, fall=12); cue('head creak', 43.6, 'bed'); cue('head stops', 44.68)
    t = 45.9; cue('cable', t); snap(m, 'a21', t, -7, 1.0, at=.26, length=1.05, wet=.3, fade=.5, fall=8); snap(m, 'a21', 46.22, -13, 1.0, at=1.74, length=.5, wet=.25, fade=.3, fall=6); snap(m, 'a04', t, -12, 1.3, k=1, length=.5, wet=.35, lo=200, p=-.2); thud(m, t, -8, 1.2, 300, wet=.3); cue('lurch', 46.25); thud(m, 46.2, -8, 1.0, 260, wet=.2); snap(m, 'a19', 46.22, -14, 1.0, k=1, length=.5, wet=.2)
    bed(m, 'a22', [(46.12, -30), (46.28, -5), (46.6, 1), (47.0, 6), (47.5, 7)], [(46.12, .45), (47.0, 1.25), (47.5, 1.4)], start=1, lo=50, wet=.12)
def air(m):
    """the hall itself: never digital silence, except in the held breath"""
    bed(m, 'a28', [(0, -33), (1.4, -33), (28.3, -33), (29.0, -39), (34.4, -39), (39.6, -37), (39.66, -52), (40.28, -52), (40.4, -35), (43.4, -35), (47.5, -35)], 1.0, lo=50, hi=4000, wet=.2)
GAIN = [(0, 0), (40.96, 0), (41.05, -7), (41.125, -9), (41.133, 0), (47.6, 0)]          # the car is in the air for a quarter of a second: a short dip, so that the landing is a blow of its own
PARTS = dict(race=race, impact=impact, steel=steel, hush=hush, glass=glass, wood=wood, ice=ice, butter=butter, rubber=rubber, repair=repair, wave=wave, skid=skid, ending=ending, air=air)
ORDER = 'air butter ending glass hush ice impact race repair rubber steel wave wood skid'.split()          # fixed, so that every part keeps its own chance
def ir(gain=1.0):
    x, _ = sf.read(f'{HERE}/raw/537651.wav', dtype='float32', always_2d=True); e = np.abs(x).max(1); i = max(0, int(np.argmax(e > e.max() * .3)) - 40); x = band(x[i:i + int(3.2 * SR)], 70); w = int(1.2 * SR); x[-w:] *= np.cos(np.linspace(0, np.pi / 2, w))[:, None] ** 2; return x / np.sqrt((x ** 2).sum(0)).mean() * gain          # the echo of a real hall (measured, CC0)
SPAN = dict(race=(0, 1.35), impact=(1.38, 3.2), steel=(1.9, 8), hush=(6.2, 8), glass=(7.6, 15.5), wood=(15.5, 22.5), ice=(21.7, 28), butter=(28.6, 34.4), rubber=(35, 39.55), repair=(40.3, 41.1), wave=(41.2, 41.9), skid=(41.14, 41.93), ending=(41.13, 47), air=(2, 28))
TRIM = dict(race=0, impact=1, steel=0, hush=0, glass=0, wood=0, ice=0, butter=2, rubber=0, repair=0, wave=0, skid=0, ending=0, air=0)          # my own correction in dB
QUIET = dict(air=.9, hush=2.7, wave=.6, skid=-.8)          # without the old parts only the whole old track is there to compare with; that says nothing about the quiet ones
def loud(y, a, b): z = band(y[int(a * SR):int(b * SR)], 90, 9000); return 20 * np.log10(np.sqrt((z.astype(float) ** 2).mean()) + 1e-7)
def one(k):
    """one part, made as loud as the same part of the approved mix (out/fx_old)"""
    global R
    R = np.random.default_rng(1959 + ORDER.index(k)); CUES.clear(); m = Mix(58); PARTS[k](m); y = finish(m, ir(), .5)[:int(END * SR)]; old = f'{HERE}/out/fx_old/{k}.npy'; g = QUIET[k] if not os.path.exists(old) and k in QUIET else loud(np.load(old) if os.path.exists(old) else sf.read(HERE + '/out/effects_approved.wav', dtype='float32')[0], *SPAN[k]) - loud(y, *SPAN[k]) + TRIM[k]; return k, (y * db(g)).astype(np.float32), list(CUES), g
if __name__ == '__main__':
    from multiprocessing import Pool
    want = sys.argv[1:] or list(PARTS); os.makedirs(HERE + '/out/fx', exist_ok=True)
    with Pool(int(os.environ.get('JOBS', 6))) as P:
        for k, y, c, g in P.imap_unordered(one, want): np.save(f'{HERE}/out/fx/{k}.npy', y); json.dump(c, open(f'{HERE}/out/fx/{k}.json', 'w')); print(k, 'peak %.1f dB' % (20 * np.log10(np.abs(y).max() + 1e-9)), len(c), 'cues', 'gain %.1f dB' % g, flush=True)
    y = sum(np.load(f'{HERE}/out/fx/{k}.npy') for k in PARTS); tt = np.arange(len(y)) / SR
    hold = np.interp(tt, [0, 39.62, 39.72, 40.26, 40.29, 60], [0, 0, -12, -17, 0, 0]); y = band(y, 30) * db(np.interp(tt, *zip(*GAIN)) + hold)[:, None]; f = int(.005 * SR); y[-f:] *= np.linspace(1, 0, f)[:, None]; y[:f] *= np.linspace(0, 1, f)[:, None]
    y = master(y.astype(np.float32), .84); json.dump(sorted((c for k in PARTS for c in json.load(open(f'{HERE}/out/fx/{k}.json'))), key=lambda c: c[1]), open(HERE + '/out/cues.json', 'w')); sf.write(HERE + '/out/effects.wav.part', y, SR, subtype='PCM_24', format='WAV'); os.replace(HERE + '/out/effects.wav.part', HERE + '/out/effects.wav')
    e = np.sqrt((y[:len(y) // 24000 * 24000] ** 2).mean(1).reshape(-1, 24000).mean(1)); print(len(y) / SR, 's; dB each half second:', ' '.join(f'{20 * np.log10(v + 1e-6):.0f}' for v in e))
