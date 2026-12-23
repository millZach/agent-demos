"""The film's sound: python mix.py A [B C] [--shift name=+0.2 ...] [--gain name=-3 ...] [--music-shift 0.0] [--out name]
Writes mix/wide-open_<v>.wav (70.000 s, 48 kHz, 24 bit) and mix/<v>_music.wav, mix/<v>_effects.wav, which add up to it exactly. Shifts and gains can also live in offsets.json: {"shift": {"laughter": 0.1}, "gain": {"rafters": -2}, "music_shift": 0}"""
import argparse, json, os, sys, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]; from dsp import *; import cues; from scipy.signal import fftconvolve
N = 70 * SR
def find(f): return next(p for p in (os.path.join(HERE, 'sfx', d, f + e) for d in ('', 'real') for e in ('.mp3', '.wav', '.flac', '.ogg')) if os.path.exists(p))
def loud(x):      # loudest .4 s
    p = (kw(np.pad(x, ((0, max(0, 19200 - len(x))), (0, 0)))) ** 2).sum(1); c = np.r_[0, np.cumsum(p)]; return -.691 + 10 * np.log10(((c[19200:] - c[:-19200]) / 19200).max() + 1e-12)
def pitch_of(x):
    m = x.mean(1)[2400:50400]; A = np.abs(np.fft.rfft(m * np.hanning(len(m)), 1 << 18)); f = np.fft.rfftfreq(1 << 18, 1 / SR); A[f < 200] = 0; return f[A.argmax()]
def room(kind):      # a plain room or a wide open sky: how a space rings, no tone of its own
    d, cut = dict(house=(.55, 3500), sky=(2.6, 5000))[kind]; r = np.random.default_rng(dict(house=1, sky=2)[kind]); n = int(d * 1.3 * SR); h = r.standard_normal((n, 2)) * np.exp(-6.9 * np.arange(n) / SR / d)[:, None] * np.clip(np.arange(n) / (.01 * SR), 0, 1)[:, None]; h = moving(h, 180, cut, 2); return h / np.sqrt((h ** 2).sum(0))
def cue(f, a, z, l, o):
    x = load(find(f)); x = x[int(max(0, a - .05) * SR):int((z + .05) * SR)]; pre = a - max(0, a - .05)
    if 'tune' in o: x = bend(x, 1, round(12 * np.log2(440 * 2 ** ((o['tune'] - 69) / 12) / pitch_of(x)), 3))
    elif o.get('p'): r = 2 ** (o['p'] / 12); from fractions import Fraction as F; q = F(1 / r).limit_denominator(60); x = resample_poly(x, q.numerator, q.denominator, axis=0); pre /= r; a, z = 0, (z - a) / r      # like tape: slower is deeper and bigger
    x = moving(x, o.get('hp'), o.get('lp')); n = int(round((z - a) * SR)); i = int(round(pre * SR)); x = x[i:i + n]
    if o.get('loop'):      # one piece after the other, crossing over for 1.5 s
        c = int(1.5 * SR); L = int(o['loop'] * SR); y = np.zeros((L + len(x), 2)); w = np.ones(len(x)); w[:c] = np.sin(np.linspace(0, np.pi / 2, c)); w[-c:] = np.cos(np.linspace(0, np.pi / 2, c)); k = 0
        while k < L: v = w.copy(); (k == 0) and v.__setitem__(slice(0, c), 1); y[k:k + len(x)] += x * v[:, None]; k += len(x) - c
        x = y[:L]
    if 'hit' in o: x = x * np.exp(-np.arange(len(x)) / SR / o['hit'])[:, None]
    x = x * 10 ** ((l - loud(x)) / 20); e = np.ones(len(x)); fi, fo = int(o.get('fi', .004) * SR), int(o.get('fo', .02) * SR); e[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** 2 if fi else 1; e[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2; x = x * e[:, None]
    p = o.get('pan', 0); p = np.linspace(*p, len(x)) if isinstance(p, tuple) else np.full(len(x), float(p)); m = x.mean(1, keepdims=True); w = np.minimum(1, np.abs(p) * 1.4)[:, None]; g = np.stack([np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)], 1) * np.sqrt(2); return x * (1 - w) + m * g * w      # centred sounds keep their own width, placed ones become a point
def attack(x): e = np.abs(x).max(1); return int(np.argmax(e > .3 * e.max()))
def build(shift, gain, keep=None):
    y = np.zeros((N + 6 * SR, 2)); wet = {k: np.zeros_like(y) for k in ('house', 'sky')}; front = np.zeros(N + 6 * SR); log = []
    for name, part, f, a, z, t, l, o in cues.C:
        t = t + shift.get(name, 0) + shift.get(part, 0); l = l + gain.get(name, 0) + gain.get(part, 0); x = cue(f, a, z, l, o); i = int(round(t * SR)) - (attack(x) if o.get('snap') else 0); j = max(0, -i); x = x[j:]; i += j; m = min(len(x), len(y) - i)
        if m <= 0: continue
        x = x[:m]
        if o.get('ride'): T, G = zip(*o['ride']); d = shift.get(name, 0) + shift.get(part, 0); x = x * 10 ** (np.interp((i + np.arange(m)) / SR - d, T, G) / 20)[:, None]
        y[i:i + m] += x; log.append((round(t, 3), name, f, round(m / SR, 2), l))
        if keep is not None: keep.append((name, t, i, x))
        if 'room' in o: wet[o['room']][i:i + m] += x * 10 ** (o['send'] / 20)
        if name in ('laughter', 'man', 'ages', 'gulp', 'pour', 'calls', 'swallow'): front[i:i + m] += (x ** 2).mean(1)
    for k, w in wet.items(): y += fftconvolve(w, room(k), axes=0)[:len(y)]
    return y[:N], front[:N], sorted(log)
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('versions', nargs='+'); ap.add_argument('--shift', nargs='*', default=[]); ap.add_argument('--gain', nargs='*', default=[]); ap.add_argument('--music-shift', type=float); ap.add_argument('--out'); q = ap.parse_args(); j = os.path.join(HERE, 'offsets.json'); d = json.load(open(j)) if os.path.exists(j) else {}
    pairs = lambda a, k: {**d.get(k, {}), **{s.split('=')[0]: float(s.split('=')[1]) for s in a}}; sh, gn = pairs(q.shift, 'shift'), pairs(q.gain, 'gain'); ms = q.music_shift if q.music_shift is not None else d.get('music_shift', 0)
    known = {c[0] for c in cues.C} | {c[1] for c in cues.C} | {'music', 'effects'}; bad = (set(sh) | set(gn)) - known
    if bad: sys.exit(f'no such sound: {bad}. There are: {sorted(known)}')
    fx, front, log = build(sh, gn); fx *= 10 ** (gn.get('effects', 0) / 20)
    def one(v, fx=fx):
        mu = load(os.path.join(HERE, v + '.wav')); s = int(round(ms * SR)); mu = np.pad(mu, ((max(s, 0), max(-s, 0)), (0, 0)))[max(-s, 0):][:N] * 10 ** (gn.get('music', 0) / 20)
        # the held breath before the drop: everything is gone, not only the music
        g = np.interp(np.arange(N) / SR, [0, 63 * BEAT + ms - .03, 63 * BEAT + ms, 64 * BEAT + ms - .005, 64 * BEAT + ms], [1, 1, 0, 0, 1]); fx = fx * g[:, None]
        # the music leans back by up to 1.5 dB while somebody laughs or the cup is drunk
        e = lfilter([1 - np.exp(-1 / (.12 * SR))], [1, -np.exp(-1 / (.12 * SR))], front); mu = mu * 10 ** (-1.5 * np.clip((10 * np.log10(e + 1e-9) + 34) / 14, 0, 1) / 20)[:, None]
        end = np.interp(np.arange(N) / SR, [0, 69.35, 69.99, 70], [1, 1, 0, 0])[:, None]; fx = fx * end; mu = mu * end
        x = fx + mu; G = -14. - lufs(x)
        for _ in range(3): y, r = limit(x * 10 ** (G / 20), -1.3); G += -14. - lufs(y)
        y, r = limit(x * 10 ** (G / 20), -1.3); k = 10 ** (G / 20) * r[:, None]; O = os.path.join(HERE, 'mix'); os.makedirs(O, exist_ok=True); nm = f'{q.out}_{v}' if q.out else v; save(os.path.join(O, f'wide-open_{nm}.wav'), y); save(os.path.join(O, f'{nm}_music.wav'), mu * k); save(os.path.join(O, f'{nm}_effects.wav'), fx * k); json.dump(log, open(os.path.join(O, 'cue_sheet.json'), 'w'), indent=0)
        sec = [0, 7.007, 14.015, 21.022, 28.029, 35.036, 42.044, 49.051, 56.058, 63.066, 70]; row = lambda w: ' '.join(f'{lufs(w[int(a * SR):int(b * SR)]):6.1f}' for a, b in zip(sec, sec[1:])); print(f'{nm}: {len(y) / SR:.3f} s, {lufs(y):.2f} LUFS, true peak {truepeak(y):.2f} dB, limiter at most {-20 * np.log10(r.min()):.1f} dB\n  music   {row(mu * k)}\n  effects {row(fx * k)}', flush=True)
    from concurrent.futures import ThreadPoolExecutor
    list(ThreadPoolExecutor(3).map(one, q.versions))
