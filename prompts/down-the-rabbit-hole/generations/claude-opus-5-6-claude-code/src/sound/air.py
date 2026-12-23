"""Air: the meadow above, wind at her ears (from her real speed), what she passes, big and small spaces, the blood in her ears."""
from core import *

B = Bus('air'); r = rng('air'); V = speed(TS); dep = -np.interp(TS, FT, CAMP[:, 2])

# ---- the meadow: at first all round her, then only through a hole that gets smaller
n = int(6.4 * SR); d = dep[:n]; T6 = TS[:n]
bird = rec(409146, 7.3, 6.4, clean=.8, lo=350, ch='s', fo=.5, fi=.05); lark = rec(387426, 9.0, 6.4, lo=1500, ch='s', fo=.5, fi=.05); grass = rec(845415, 3.0, 6.4, lo=250, ch='s', fo=.5, fi=.05); bees = rec(639459, 20, 6.4, lo=300, hi=9000, ch='s', fo=.5, fi=.05)
M = rms(bird, -27)[:n] + rms(lark, -37)[:n] + rms(grass, -31)[:n] + rms(bees, -35)[:n]; mid = M.mean(1); sid = (M[:, 0] - M[:, 1]) / 2
hole = 1 / (1 + (np.maximum(d - .3, 0) / 1.15) ** 1.7); wid = np.clip(1.25 - (d - .3) / 1.6, 0, 1.2); fc = lambda t: np.interp(t, T6, np.interp(d, [.3, 1, 2, 3.5, 6, 9], [17000, 9000, 4200, 2300, 1100, 500]))
lpf = lambda f, t: 1 / np.sqrt(1 + (f[None] / fc(t)[:, None]) ** 4)
mid, sid = tv(mid, lpf), tv(sid, lpf); out = fade(np.c_[mid + sid * wid, mid - sid * wid] * hole[:, None], .02, .8); B.add(out, 0, 5.5, -7)

# ---- wind at the ears. low buffeting from the flow around her head, a breath in the middle, hiss only when she is fast
def wind(k, share):
    q = rng('wind', k); w = noise(rng('windc'), NS) * np.sqrt(share) + noise(q, NS) * np.sqrt(1 - share)
    tur = {s: smnoise(rng('t', s, k if s < .3 else 9), NS, s) for s in (.035, .11, .35, 1.1)}; ctl = 200; idx = np.arange(0, NS, SR // ctl); v = V[idx]; tt = TS[idx]
    gust = np.exp(.22 * tur[.11][idx] + .26 * tur[.35][idx] + .18 * tur[1.1][idx]); flut = np.exp(.38 * tur[.035][idx] + .3 * tur[.11][idx]); ve = np.maximum(v, .02) * gust ** .5
    def gain(f, t):
        a = np.interp(t, tt, ve)[:, None]; fl = np.interp(t, tt, flut)[:, None]; f = f[None] + 1
        low = .36 * fl / (1 + (f / (34 + 26 * a)) ** 2) * (f > 28); body = .115 * np.exp(-.5 * (np.log2(f / (210 + 105 * a)) / .95) ** 2); hiss = .015 * np.clip((a - 1.2) / 4, 0, 1.5) * np.exp(-.5 * (np.log2(f / (1500 + 420 * a)) / .8) ** 2)
        return (low + body + hiss) * (a / 2.0) ** 2
    return tv(w, gain)
wl, wr = wind(0, .55), wind(1, .55); W = np.c_[wl, wr]
near = curve([(0, 1), (2.7, .9), (4, .8), (6.3, .7), (11.6, .7), (12.8, 1), (30, 1), (33.0, 1), (33.05, .72), (34.0, .8), (35.26, .95), (35.34, .38), (35.395, .12), (35.45, 0), (40, 0)])
B.add(W * near[:, None] * .85, 0, -6.5, -26)
# the narrow well answers the wind with its own low note; in the wide library that note goes
tube = np.c_[tuple(bp(peak_eq(peak_eq(w, 52, 9, 14), 104, 11, 10), 40, 170, 2) for w in (wl, wr))]; B.add(tube * curve([(0, 0), (2.5, .2), (4, .9), (11.2, .9), (12.4, 0), (22, 0), (23.5, .5), (29, .5), (33, .3), (35, .5), (35.4, 0), (40, 0)])[:, None], 0, -11, None)
# a real howl under the last drop, bent upwards by the speed
h = rec(546871, 4.0, 3.4, lo=180, ch='s', rate=1.0); t = np.arange(len(h)) / SR; h = rms(h, -20) * (np.clip(t / 2.3, 0, 1) ** 2.2 * (t < 2.4))[:, None]; h = fade(h[:int(2.42 * SR)], .05, .03); B.add(h, 33.0, -5, -14)
h2 = rec(117611, 4.2, 2.5, lo=250, ch='s', rate=1.12); t = np.arange(len(h2)) / SR; h2 = fade(rms(h2, -20) * (np.clip(t / 2.2, 0, 1) ** 2)[:, None], .05, .04); B.add(h2[:int(2.41 * SR)] * np.minimum(1, (2.41 - t[:int(2.41 * SR)]) / .03)[:, None], 33.0, -8, -16)

# ---- what she passes
S = SCENE['static']; seen = []
def group(pred): return [(n, np.array(p)) for n, p, _ in S if pred(n, p)]
for n_, p in group(lambda n, p: n.startswith('ERT_root') or n.startswith('JNR_pan')):
    top = p[2] + (1.0 if 'JNR' in n_ else 0); t = passes(top)
    if t < 2.0 or t > 12.2: continue
    whoosh(B, r, t, [p[0] * .85, p[1] * .85, top], .5, -17 + r.uniform(-3, 2), 160, 1300, -12)
ring = passes(-14.25); whoosh(B, r, ring, [1.5, .3, -14.25], 1.0, -7, 90, 1500, -6); whoosh(B, r, ring + .02, [-1.5, -.3, -14.25], 1.0, -7, 90, 1500, -6); B.ev.append(('ring', ring))
def slats(n): e = rng('slat', n); return .35 * bp(noise(e, n), 500, 2600, 1) * (np.abs(np.sin(2 * np.pi * np.cumsum(26 + 5 * smnoise(e, n, .2)) / SR)) ** 3)      # the rail of the balcony is open: the air comes in slices
for k in range(8):
    z = -19.4 - 2.56 * k; R_ = 7.0 - .645 * k - .75; t = passes(z); a0 = r.uniform(0, 6.28)
    for j in range(7):
        a = a0 + j * 2 * np.pi / 7; whoosh(B, r, t + r.normal(0, .006), [R_ * np.cos(a), R_ * np.sin(a), z], .55, np.interp(k, [0, 4, 7], [-5, -5, -6]), 110, 1900, -12, slats if j % 2 else None)
    B.ev.append((f'balcony {k}', t))
for n_, p in group(lambda n, p: n.startswith(('JNR_oak_niche', 'JNR_oak_shelf'))):
    t = passes(p[2] + 1.0)
    if t < 26.5: whoosh(B, r, t, [p[0] * .9, p[1] * .9, p[2] + 1.0], .5, -16, 150, 1500, -12)
z = -53.2                                  # rough stone, close, faster and faster
while z > CAMP[int(35.32 * 60), 2]:
    a = r.uniform(0, 6.28); t = passes(z); whoosh(B, r, t, [1.62 * np.cos(a), 1.62 * np.sin(a), z], .22, -15.5 + r.uniform(-4, 3), 130, 2600, -10); z -= r.uniform(.10, .34)

# ---- rooms by themselves
c = rec(697579, 24, 13.0, lo=35, ch='s', fo=2.5, fi=1.6); B.add(rms(c, -40) * curve([(0, 0), (.9, 1), (6, 1.3), (8, 1), (10.5, .2), (13, 0)], np.arange(len(c)) / SR)[:, None], 11.6, 0, -10)
# the pantry: small, wooden, almost without air. only a bed, so that quiet is never empty
c = rec(697579, 2.5, 9.6, lo=45, hi=900, ch='s', fo=1.2, fi=1.6); m = len(c); c = c + .35 * np.c_[tuple(bp(noise(r, m), 160, 650, 1) for _ in (0, 1))] * c.std(); B.add(fade(rms(c, -50), 1.6, 1.2) * np.exp(.12 * smnoise(r, m, .5))[:, None], 2.8, 0, -12)
sub = bp(noise(r, 4 * SR), 28, 75, 2); sub = np.c_[sub, bp(noise(r, 4 * SR), 28, 75, 2) * .5 + sub * .5]; B.add(fade(rms(sub, -31), 1.4, 1.6), 11.75, 0, None)      # the pressure in the ears lets go
c = rec(852822, 30, 4.6, lo=50, hi=1200, ch='s', fo=.4, fi=.8); B.add(rms(c, -51), 35.5, 0, -10); c = rec(697579, 3, 4.6, lo=40, ch='s', fo=.4, fi=.6); B.add(rms(c, -47), 35.5, 0, -10)

# ---- 30.6 to 33: the blood in her ears
t = 30.72
while t < 32.9:
    for dt, g, f in ((0, 0, 46), (.29, -5, 58)):
        m = int(.34 * SR); u = np.arange(m) / SR; y = np.sin(2 * np.pi * (f * u + 5 * (1 - np.exp(-u * 30)) / 30)) * np.exp(-u / .055) * (1 - np.exp(-u / .009)); y = y + .35 * puff(r, .34, 60, 210, .02, .07); y = y[:m]
        if t + dt < 32.85: B.add(fade(pk(y, 0), .004, .05), t + dt, -31 + g + r.normal(0, .6), None)
    m = int(.7 * SR); u = np.arange(m) / SR; y = np.c_[tuple(bp(noise(r, m), 190, 900, 1) for _ in (0, 1))] * (np.exp(-((u - .2) / .13) ** 2))[:, None]; B.add(fade(rms(y, -62), .03, .1), t, 0, None); t += .98 + r.normal(0, .012)
B.save()
