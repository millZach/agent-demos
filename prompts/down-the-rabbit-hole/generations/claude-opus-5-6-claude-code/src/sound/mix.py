"""Rooms, balance, master. Writes the mix and five stems that add up to it, sample for sample."""
from core import *
import subprocess
from concurrent.futures import ThreadPoolExecutor as Pool_
from scipy.signal import resample_poly
OUT = f'{ROOT}/assets'; CONCERT = -18.3; CEIL = -2.5

BANDS = [63, 125, 250, 500, 1000, 2000, 4000, 8000, 14000]
def room(name, *a, **k):
    f = f'{CACHE}/ir_{name}_{zlib.crc32(repr((a, k)).encode())}.npy'
    if not os.path.exists(f): np.save(f, _room(name, *a, **k))
    return np.load(f)


def _room(name, rt, R, early, dens=.004, pre=0.0, tail=1.0, bright=0.0):
    """impulse response: walls of a round shaft (echoes at multiples of the diameter), then a tail whose bands die at their own speed"""
    r = rng('room', name); n = int((max(rt) * 1.15 + .05) * SR); t = np.arange(n) / SR; ir = np.zeros((n, 2)); p = int(pre * SR)
    for c in range(2):
        w = noise(r, n)
        for f, q in zip(BANDS, rt): ir[:, c] += bp(w, f / 1.42 if f > 63 else 25, min(f * 1.42, 22000), 2) * np.exp(-6.91 * t / q) * db(bright * np.log2(f / 1000))
        ir[:, c] *= 1 - np.exp(-t / dens)
    ir *= tail / np.sqrt((ir ** 2).sum() / 2); T1 = 2 * R / 343
    for k in range(1, early + 1):
        for j in range(3):
            for c in range(2): d = int((T1 * (k - .5 * r.random() ** 2) + r.normal(0, .0004) + .0006 * j) * SR) + 1; m = int(.004 * SR); q = bp(np.r_[1.0, np.zeros(m - 1)], 160, 7500 / (1 + .5 * k), 1); q /= np.sqrt((q ** 2).sum()); d < n - m and ir[d:d + m, c].__iadd__(q * r.choice([-1, 1]) * .5 * .62 ** k * r.uniform(.5, 1))
    ir = np.r_[np.zeros((p, 2)), ir]; return ir / np.sqrt((ir ** 2).sum() / 2)


ROOMS = {   # name: impulse response, how much of it at what time
    'earth': (room('earth', [.30, .24, .18, .13, .10, .08, .06, .05, .04], .9, 1, .001), [(0, .8), (2.4, 1), (4.6, .3), (6, 0)]),
    'pantry': (room('pantry', [.55, .5, .46, .42, .38, .34, .28, .2, .15], 1.65, 3, .002), [(2.4, 0), (4.6, 1), (11.65, 1), (12.6, 0)]),
    'library': (room('library', [3.6, 3.4, 3.1, 2.8, 2.4, 1.9, 1.3, .8, .5], 6.6, 2, .030, .018, bright=-1.0), [(11.55, 0), (12.0, .28), (13.0, 1), (19.4, 1), (21.6, .4), (22.6, 0)]),
    'clocks': (room('clocks', [1.0, 1.0, .95, .9, .85, .75, .6, .42, .3], 2.06, 4, .003), [(20.4, 0), (22.0, 1), (28.4, 1), (29.9, .6), (30.4, .6), (30.45, 0)]),
    'void': (room('void', [2.4, 2.6, 2.6, 2.4, 2.1, 1.7, 1.2, .7, .4], 5.0, 0, .06, .02, bright=-2.0), [(27.0, 0), (29.8, .55), (30.4, .55), (30.45, 0)]),
    'shaft': (room('shaft', [1.5, 1.5, 1.5, 1.45, 1.4, 1.25, .95, .6, .4], 1.72, 6, .002), [(32.98, 0), (32.99, 1), (35.30, 1), (35.40, 0)]),
    'hall': (room('hall', [2.0, 2.2, 2.3, 2.3, 2.1, 1.8, 1.3, .8, .5], 1.2, 7, .012, .006), [(35.30, 0), (35.40, 1), (40, 1)])}
GAIN = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'balance.json')))
PARTS = dict(air=['air'], foley=['foleya', 'foleyb', 'foleyc'], clocks=['clocksa', 'clocksb'], music=['music'])


def kw(x):
    """BS.1770 weighting at 48 kHz"""
    return lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0), axis=0)
def loud(x, win=.4, hop=.1):
    k = kw(x) ** 2; c = np.cumsum(np.r_[np.zeros((1, 2)), k], 0); a = np.arange(0, len(x) - int(win * SR) + 1, int(hop * SR)); p = ((c[a + int(win * SR)] - c[a]) / int(win * SR)).sum(1); return a / SR + win / 2, -.691 + 10 * np.log10(p + 1e-12), p
def integrated(x):
    _, l, p = loud(x); g = p[l > -70]; th = -.691 + 10 * np.log10(g.mean()) - 10; return -.691 + 10 * np.log10(p[(l > -70) & (l > th)].mean())
def truepeak(x): return 20 * np.log10(np.abs(resample_poly(x, 4, 1, axis=0)).max() + 1e-12)


def squash(y, c=1.1):
    """the landing pushes its own bus into a soft ceiling (4x oversampled), so that the master does not have to duck everything"""
    a, b = int(35.35 * SR), int(36.2 * SR); z = resample_poly(y[a - 480:b + 480], 4, 1, axis=0); z = np.where(np.abs(z) < .5 * c, z, np.sign(z) * c * (.5 + .5 * np.tanh((np.abs(z) - .5 * c) / (.5 * c)))); y[a:b] = resample_poly(z, 1, 4, axis=0)[480:480 + b - a]; return y


def main():
    import time; T0 = time.time(); tick = lambda n: print(f'[{n} {time.time() - T0:.0f}s]', end=' ', flush=True)
    st = {}; send = {}; tt = np.arange(NS + SR) / SR
    for s, L in PARTS.items():
        st[s] = np.zeros((NS, 2))
        for p in L:
            g = curve(GAIN[p], tt) if isinstance(GAIN[p], list) else np.full(NS + SR, float(GAIN[p])); g = db(g)[:, None]; y = (np.load(f'{BUS}/{p}_dry.npy') * g)[:NS]; y = squash(y) if p == 'foleyc' else y; st[s] += y; q = np.load(f'{BUS}/{p}_send.npy') * g
            tot_ = q if s == 'air' else tot_ + q
    wet = np.zeros((NS, 2))
    def one(k):
        ir, w = ROOMS[k]; send[k] = tot_ * curve(w, tt)[:, None]
        a = max(0, int((w[0][0] if w[0][1] == 0 else 0) * SR)); x = send[k][a:]; x = bp(x, 60, None, 1)
        y = np.c_[fftconvolve(x[:, 0] + .25 * x[:, 1], ir[:, 0]), fftconvolve(x[:, 1] + .25 * x[:, 0], ir[:, 1])][:NS - a]; return a, y * db(GAIN['rooms'].get(k, 0))
    for a, y in Pool_(4).map(one, ROOMS): wet[a:a + len(y)] += y
    st['room'] = wet; tick('rooms')
    #dull = 1 - np.clip((TS - 33.0) / .006, 0, 1) * (TS < 33.02)      # when weight returns the tail of the weightless room is cut by the strike itself
    for k, v in zip(st, Pool_(5).map(lambda k: bp(st[k], 24, None, 2), list(st))): st[k] = v
    if GAIN.get('ride'):
        ride = db(curve(GAIN['ride'], sm=.05))[:, None]
        for k in st: st[k] *= ride
    w = np.ones(NS); m = int(.4 * SR); w[-m:] = np.cos(np.linspace(0, np.pi / 2, m)) ** 2; w[:240] = np.linspace(0, 1, 240)
    for k in st: st[k] *= w[:, None]
    mix = sum(st.values()); lim = np.ones(NS); tick('sum')
    U = np.max(list(Pool_(2).map(lambda c: np.abs(resample_poly(mix[:, c], 4, 1)).reshape(-1, 4).max(1), (0, 1))), 0)
    for _ in range(3):
        g = db(CONCERT - integrated(mix * lim[:, None])); up = U * g; need = np.minimum(1, db(CEIL) / np.maximum(up, 1e-9)); L = int(.004 * SR)
        from scipy.ndimage import minimum_filter1d, uniform_filter1d
        q = minimum_filter1d(need, 2 * L + 1); rel_ = np.exp(-1 / (.12 * SR)); q = _release(q, rel_); lim = uniform_filter1d(uniform_filter1d(q, L), L) * g; g0 = lim / g; lim = g0; G_ = g
    tick('limiter')
    I = {k: np.round(v * (lim * G_)[:, None] * 8388607).astype(np.int32) for k, v in st.items()}; tot = sum(I.values())
    def put(name, a):
        f = f'{OUT}/{name}.wav'; raw = np.ascontiguousarray(np.clip(a, -8388608, 8388607).astype('<i4').reshape(-1)); b = raw.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's24le', '-ar', '48000', '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', '-fflags', '+bitexact', f + '.tmp.wav'], input=b, check=True); os.replace(f + '.tmp.wav', f)
    for k, v in I.items(): np.save(f'{CACHE}/last_{k}.npy', v)
    np.save(f'{CACHE}/last_mix.npy', tot); list(Pool_(4).map(lambda a: put(*a), [('sound', tot)] + [(f'sound_{k}', v) for k, v in I.items()]))
    x = tot / 8388607; print(f'gain {20*np.log10(G_):.1f} dB  LUFS {integrated(x):.2f}  true peak {truepeak(x):.2f}  most limiting {20*np.log10(lim.min()):.1f} dB at {np.argmin(lim)/SR:.2f}s  time limited >1dB {np.mean(lim < .89)*40:.2f}s')
    tick('done'); np.save(f'{CACHE}/limiter.npy', lim[::480])


@njit(cache=True)
def _release(q, a):
    y = q.copy()
    for i in range(1, len(q)): y[i] = min(q[i], 1 - (1 - y[i - 1]) * a)
    return y


if __name__ == '__main__': main()
