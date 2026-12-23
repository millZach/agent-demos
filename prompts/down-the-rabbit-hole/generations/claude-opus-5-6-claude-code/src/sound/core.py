"""Shared tools: time and motion of the film, recordings, synthesis, a head to listen with, rooms."""
import os, sys, glob, json, zlib
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
from numba import njit
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, sosfilt, fftconvolve, lfilter
from scipy.ndimage import gaussian_filter1d

ROOT = '/root/work/alice'; CACHE = f'{ROOT}/cache/sound'; DL = f'{CACHE}/dl'; BUS = f'{CACHE}/bus'
sys.path.insert(0, f'{ROOT}/src/film')
import timeline as tl
SR = 48000; NS = 40 * SR; FPS = 60; TS = np.arange(NS) / SR
os.makedirs(BUS, exist_ok=True)


def newest_glow():
    f = [x for x in glob.glob(f'{ROOT}/build/film_t*_glow.npz')]
    return max(f, key=os.path.getmtime)


GLOW = np.load(os.environ.get('GLOW', newest_glow())); CAMP = GLOW['cam_p'].astype(float); CAMQ = GLOW['cam_q'].astype(float)
SCENE = json.load(open(f'{CACHE}/scene.json')) if os.path.exists(f'{CACHE}/scene.json') else None
ZEYE, VEYE = tl.depth(); FT = tl.T; CAMP = tl.eye_path()[0]      # the path in the timeline is always the newest


def head_axes():
    w, x, y, z = CAMQ.T
    right = np.c_[1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)]
    up = np.c_[2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)]
    back = np.c_[2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)]
    return right, up, -back


HR, HU, HF = head_axes()


def rng(*k): return np.random.default_rng(zlib.crc32(repr(k).encode()))
def db(x): return 10 ** (x / 20)
def curve(keys, t=None, sm=0.0):
    k = np.array(keys, float); v = np.interp(TS if t is None else t, k[:, 0], k[:, 1])
    return gaussian_filter1d(v, sm * SR) if sm else v
def speed(t): return np.interp(t, FT, VEYE)
def smooth01(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- filters and envelopes
def bp(x, lo=None, hi=None, order=2):
    hi = None if hi and hi > 23000 else hi
    if lo and hi: s = butter(order, [lo, hi], 'band', fs=SR, output='sos')
    elif lo: s = butter(order, lo, 'high', fs=SR, output='sos')
    elif hi: s = butter(order, hi, 'low', fs=SR, output='sos')
    else: return x
    return sosfilt(s, x, axis=0)


def peak_eq(x, f, q, gain):
    A = 10 ** (gain / 40); w = 2 * np.pi * f / SR; a = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + a * A, -2 * c, 1 - a * A]); d = np.array([1 + a / A, -2 * c, 1 - a / A]); return lfilter(b / d[0], d / d[0], x, axis=0)


def fade(x, a=0.003, b=0.01):
    x = np.array(x, float); na, nb = min(len(x), max(1, int(a * SR))), min(len(x), max(1, int(b * SR)))
    w = np.ones(len(x)); w[:na] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(na) / na); w[-nb:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(1, nb + 1) / nb)
    return x * (w if x.ndim == 1 else w[:, None])


def pk(x, d): m = np.abs(x).max(); return x * (db(d) / m) if m > 0 else x
def rms(x, d):
    e = x.astype(float) ** 2; e = e if e.ndim == 1 else e.mean(1); m = np.sqrt(np.mean(e[e > e.max() * 1e-6])) if e.max() > 0 else 0
    return x * (db(d) / m) if m > 0 else x


def smnoise(r, n, sec, ctl=1000):
    """smooth random movement, unit variance, correlation time sec, n samples"""
    m = int(n / SR * ctl) + 8; g = gaussian_filter1d(r.standard_normal(m + int(8 * sec * ctl) + 8), max(0.5, sec * ctl)); g = g[int(4 * sec * ctl):][:m]; g = (g - g.mean()) / (g.std() + 1e-9)
    return np.interp(np.arange(n) / SR * ctl, np.arange(len(g)), g)


def tv(x, gain, nfft=2048, hop=512):
    """time-varying filter: gain(freqs, times) -> (times, freqs) amplitude"""
    w = np.sqrt(0.5 - 0.5 * np.cos(2 * np.pi * np.arange(nfft) / nfft)); n = len(x); p = np.pad(x, (nfft, 2 * nfft)); k = (len(p) - nfft) // hop
    f = np.fft.rfftfreq(nfft, 1 / SR); out = np.zeros(len(p))
    for a in range(0, k, 512):
        i = np.arange(a, min(k, a + 512)); F = np.fft.rfft(p[i[:, None] * hop + np.arange(nfft)] * w, axis=1); F *= gain(f, (i * hop - nfft / 2) / SR)
        y = np.fft.irfft(F, nfft, axis=1) * w
        for j, q in zip(i, y): out[j * hop:j * hop + nfft] += q
    return out[nfft:nfft + n] / (nfft / hop / 2)


# ---------------------------------------------------------------- recordings
_R = {}
def rec(i, a=0.0, d=None, clean=0.0, lo=None, hi=None, rate=1.0, ch='m', lead=0.004, snap=False, fo=0.02, fi=None):
    """a piece of a recording. snap: move the start to the loudest rise within 0.15 s of a (then the hit sits at sample lead*SR / rate)"""
    if i not in _R:
        sr, w = wavfile.read(f'{DL}/{i}.wav'); assert sr == SR; _R[i] = w.astype(np.float32) / 32768
    w = _R[i]
    if snap: a = hit(i, a) - lead
    s = max(0, int(a * SR)); e = len(w) if d is None else min(len(w), int(s + d * SR * rate)); m = int(0.35 * SR); s0, e0 = max(0, s - m), min(len(w), e + m)
    x = w[s0:e0].astype(float); x = x.mean(1) if ch == 'm' else x
    if clean: x = denoise(x, noise_floor(i), clean)
    if lo or hi: x = bp(x, lo, hi)
    x = x[s - s0:e - s0]
    if rate != 1.0: n = int(len(x) / rate); q = np.arange(n) * rate; x = np.interp(q, np.arange(len(x)), x) if x.ndim == 1 else np.c_[np.interp(q, np.arange(len(x)), x[:, 0]), np.interp(q, np.arange(len(x)), x[:, 1])]
    return fade(x, (lead * 0.7 if snap else 0.004) if fi is None else fi, fo)


_NF = {}
def noise_floor(i):
    if i not in _NF:
        x = _R[i].mean(1); n = 1024; k = max(1, (len(x) - n) // n); F = np.abs(np.fft.rfft(x[:k * n].reshape(k, n) * np.hanning(n), axis=1)); F = F[F.sum(1) > 1e-4] if (F.sum(1) > 1e-4).any() else F
        _NF[i] = np.percentile(F, 25, axis=0) * 1.2
    return _NF[i]


def denoise(x, nf, amount=1.0):
    n = 1024; h = 256; w = np.hanning(n); st = x.ndim == 1; X = x[:, None] if st else x; out = np.zeros((len(X) + 2 * n, X.shape[1])); k = (len(X) + n) // h
    for c in range(X.shape[1]):
        p = np.pad(X[:, c], (n, 2 * n)); i = np.arange(k)[:, None] * h + np.arange(n); F = np.fft.rfft(p[i] * w, axis=1); M = np.abs(F); M = np.maximum(M, np.maximum(np.roll(M, 1, 0), np.roll(M, -1, 0)) * 0.7)
        G = np.clip(1 - amount * (nf * 1.7 / (M + 1e-9)) ** 2, 0.04, 1) ** 0.5; y = np.fft.irfft(F * G, n, axis=1) * w
        for j in range(k):
            if j * h + n <= len(out): out[j * h:j * h + n, c] += y[j]
    out = out[n:n + len(X)] / 1.5; return out[:, 0] if st else out


def envelope(x, sec=0.002):
    x = x if x.ndim == 1 else np.sqrt((x ** 2).mean(1)); n = max(1, int(sec * SR)); return np.sqrt(np.convolve(x ** 2, np.ones(n) / n, 'same') + 1e-16)


def hit(i, a, w=0.15):
    """exact time of the strongest rise near a"""
    if i not in _R: rec(i, 0, 0.1)
    s = max(0, int((a - w) * SR)); x = _R[i][s:int((a + w) * SR)].mean(1); e = envelope(bp(x - x.mean(), 300), 0.001); t = e.max() * 0.25; return (s + int(np.argmax(e > t))) / SR


def hits(i, a, b, gap=0.12, k=4.0):
    """all transients between a and b seconds"""
    if i not in _R: rec(i, 0, 0.1)
    x = bp(_R[i][int(a * SR):int(b * SR)].mean(1).astype(float), 700); h = 48; e = np.abs(x[:len(x) // h * h]).reshape(-1, h).max(1); m = np.median(e) + 1e-7; th = max(k * m, 0.12 * np.percentile(e, 99.7)); out = []; j = 0
    while j < len(e):
        if e[j] > th: out.append(a + max(0, j * h - 24) / SR); j += int(gap * SR / h)
        else: j += 1
    return out


# ---------------------------------------------------------------- synthesis
def noise(r, n): return r.standard_normal(int(n))
def modal(r, freqs, decays, amps, dur, attack=0.0004, jitter=0.0):
    n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for f, d, a in zip(freqs, decays, amps):
        if f < 21000: y += a * np.exp(-6.91 * t / d) * np.sin(2 * np.pi * f * (1 + jitter * r.standard_normal()) * t + r.uniform(0, 6.28))
    return y * (1 - np.exp(-t / attack))


def puff(r, dur, lo, hi, a=0.01, tau=0.06, order=2):
    n = int(dur * SR); t = np.arange(n) / SR; e = (1 - np.exp(-t / a)) * np.exp(-t / tau); return bp(noise(r, n), lo, hi, order) * e


def glass(r, f, dur=1.6, soft=0.5, bright=1.0):
    """a struck thin glass: pairs of close modes beat slowly"""
    ra = np.array([1, 2.32, 4.25, 6.63, 9.38]); fr, de, am = [], [], []
    for k, q in enumerate(ra):
        for s in (0, r.uniform(0.0006, 0.003)): fr.append(f * q * (1 + s) * (1 + 0.004 * r.standard_normal())); de.append(dur * r.uniform(.7, 1.1) / (1 + 1.1 * k)); am.append(bright ** k * r.uniform(.5, 1) / (1 + k * (1 + 2 * soft)))
    y = modal(r, fr, de, am, dur * 1.05, 0.0006 + 0.002 * soft); m = int(.03 * SR); y[:m] += .10 * bp(noise(r, m), 900, 12000, 1) * np.exp(-np.arange(m) / SR / .0035); return y + modal(r, [f * r.uniform(.42, .5), f * r.uniform(1.4, 1.6), f * r.uniform(3.1, 3.4)], [.06, .09, .05], [.05, .07, .05], dur * 1.05, .0008)


# ---------------------------------------------------------------- the head
@njit(cache=True)
def _render(x, dl, dr, gl, gr, hl, hr, al):
    """near and far ear: fractional delay, separate gain for lows and highs"""
    n = len(dl); m = len(x); out = np.zeros((n, 2)); lp = np.zeros(2); lp2 = np.zeros(2)
    for i in range(n):
        for c in range(2):
            p = i - (dl[i] if c == 0 else dr[i]); k = int(np.floor(p)); u = p - k
            x0 = x[k - 1] if 0 <= k - 1 < m else 0.0; x1 = x[k] if 0 <= k < m else 0.0; x2 = x[k + 1] if 0 <= k + 1 < m else 0.0; x3 = x[k + 2] if 0 <= k + 2 < m else 0.0
            v = x1 + 0.5 * u * (x2 - x0 + u * (2 * x0 - 5 * x1 + 4 * x2 - x3 + u * (3 * (x1 - x2) + x3 - x0)))
            lp2[c] += al[i] * (v - lp2[c]); v = lp2[c]                # distance takes the top off
            lp[c] += 0.13 * (v - lp[c]); lo = lp[c]; hi = v - lo       # about 1.1 kHz
            out[i, c] = lo * (gl[i] if c == 0 else gr[i]) + hi * (hl[i] if c == 0 else hr[i])
    return out


def rel(t, pos):
    """head-frame coordinates (right, ahead, up) of world points at times t"""
    f = np.clip(np.asarray(t) * FPS, 0, len(CAMP) - 1.001); i = f.astype(int); u = (f - i)[:, None]; L = lambda A: A[i] * (1 - u) + A[i + 1] * u
    d = pos - L(CAMP); return np.c_[(d * L(HR)).sum(1), (d * L(HF)).sum(1), (d * L(HU)).sum(1)]


def first(y, q=.3):
    """the sample at which a sound, heard alone, really begins: first time its fast envelope passes 30 % of its strongest 5 ms"""
    e = np.abs(bp(y, 150)).max(1); e = np.maximum.accumulate(e[:int(.2 * SR)]); m = np.abs(bp(y, 150)).max(); return int(np.argmax(e > q * m)) if (e > q * m).any() else 10 ** 6


class Bus:
    def __init__(self, name): self.name = name; self.dry = np.zeros((NS + SR, 2), np.float32); self.send = np.zeros((NS + SR, 2), np.float32); self.ev = []

    def add(self, x, t, g=0.0, send=None):
        """a ready stereo or mono sound"""
        x = x if x.ndim == 2 else np.c_[x, x]; i = int(round(t * SR)); a = max(0, -i); b = min(len(x), NS + SR - i)
        if b <= a: return
        y = (x[a:b] * db(g)).astype(np.float32); self.dry[i + a:i + b] += y
        if send is not None: self.send[i + a:i + b] += y * db(send)

    def at(self, x, t, g=0.0, pos=None, head=None, path=None, send=-12.0, lead=0.0, near=0.28, dist=True, tag=None, ref=1.0):
        """a mono sound that starts at t (its hit at t, lead seconds into x). pos: world point; path: (times, points) in the world; head: fixed (right, ahead, up) or (times, points) around her head"""
        t0 = t - lead; n = len(x) + 64; ct = np.arange(0, n + 480, 480); tt = t0 + ct / SR
        if head is not None:
            h = np.asarray(head[1]) if isinstance(head, tuple) and np.ndim(head[1]) == 2 else None
            R = np.c_[tuple(np.interp(tt, head[0], h[:, k]) for k in range(3))] if h is not None else np.repeat(np.array(head, float)[None], len(tt), 0)
        elif path is not None: R = rel(tt, np.c_[tuple(np.interp(tt, path[0], path[1][:, k]) for k in range(3))])
        else: R = rel(tt, np.repeat(np.array(pos, float)[None], len(tt), 0))
        d = np.sqrt((R ** 2).sum(1)) + 1e-6; s = np.clip(R[:, 0] / np.maximum(d, 0.12), -1, 1); behind = np.clip(-R[:, 1] / d, 0, 1); th = np.arcsin(s); itd = 0.000235 * (th + s)
        dd = np.interp(t, tt, d); dly = (d - dd) / 343.0 if dist else np.zeros(len(d)); G = ref / np.maximum(d, near) if dist else np.ones(len(d)); prox = np.clip(0.5 / np.maximum(d, 0.2), 0, 1.6)
        lo = 1.6 * s * (1 + prox); hi = 3.2 * s; far = 9.0 * np.abs(s)
        c = dict(dl=(dly + np.maximum(itd, 0)) * SR, dr=(dly + np.maximum(-itd, 0)) * SR, gl=G * db(-lo), gr=G * db(lo), hl=G * db(-hi - far * (s > 0) - 3.5 * behind), hr=G * db(hi - far * (s < 0) - 3.5 * behind), al=1 - np.exp(-2 * np.pi * np.clip(26000 / (1 + d / 7.0), 1500, 23000) / SR) if dist else np.full(len(d), .97))
        c = [np.interp(np.arange(n), ct, v) for v in c.values()]; y = _render(np.asarray(x, float), *c); i = int(round(t0 * SR)); a = max(0, -i); b = min(n, NS + SR - i)
        if b <= a: return
        y = y[a:b] * db(g); self.dry[i + a:i + b] += y
        if send is not None:
            w = np.interp(np.arange(n), ct, ref / np.maximum(d, 0.8) ** 0.35) if dist else np.ones(n); m = x[a:min(b, len(x))]; k = len(m); p = np.interp(np.arange(n), ct, s)[a:a + k]; w = w[a:a + k] * db(g + send)
            self.send[i + a:i + a + k, 0] += m * w * np.sqrt(0.5 * (1 - 0.8 * p)); self.send[i + a:i + a + k, 1] += m * w * np.sqrt(0.5 * (1 + 0.8 * p))
        if tag: self.ev.append((tag, float(t), (i + a + first(y)) / SR, float(20 * np.log10(np.abs(y).max() * db(g) + 1e-9))))

    def save(self):
        np.save(f'{BUS}/{self.name}_dry.tmp.npy', self.dry); np.save(f'{BUS}/{self.name}_send.tmp.npy', self.send)
        for k in ('dry', 'send'): os.replace(f'{BUS}/{self.name}_{k}.tmp.npy', f'{BUS}/{self.name}_{k}.npy')
        json.dump(self.ev, open(f'{BUS}/{self.name}_ev.json', 'w')); p = np.abs(self.dry).max(); print(self.name, 'peak', round(20 * np.log10(p + 1e-9), 1), 'events', len(self.ev), flush=True)


def passes(z, z0=0.0):
    """time at which her eyes pass depth z"""
    k = int(35.3 * FPS); return float(np.interp(-(z - z0), -np.minimum.accumulate(CAMP[:k, 2]), FT[:k]))


def whoosh(bus, r, t, pos, size=0.5, g=0.0, lo=120, hi=1600, send=-14.0, col=None):
    """air pushed aside by something she passes: swells, peaks as it passes, thins out. width follows from distance and speed"""
    v = max(0.25, speed(t)); p = np.array(pos, float); d = np.linalg.norm(p - np.array([np.interp(t, FT, CAMP[:, k]) for k in range(3)])); w = np.clip((0.55 * d + 0.5 * size) / v, 0.05, 0.9); n = int(6 * w * SR); u = (np.arange(n) / SR - 3 * w) / w
    e = 1 / (1 + (u * 1.5) ** 2) ** 1.4 * (1 - smooth01((np.abs(u) - 2.2) / 0.8)); e *= np.clip(1 + 0.28 * smnoise(r, n, 0.03) + 0.2 * smnoise(r, n, 0.12), 0.1, 3); br = np.clip(v / 4, 0.25, 1.4)
    x = bp(noise(r, n), lo, hi * br, 1) * e; x += 0.5 * bp(noise(r, n), lo * 2.2, lo * 4.5, 2) * e ** 2
    if col is not None: x = x * 0.8 + col(n) * e
    bus.at(x * 0.25, t, g + 20 * np.log10((v / 2.0) ** 2 + 0.02), pos=p, send=send, lead=3 * w)
