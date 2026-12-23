"""Paints the two maps for the front caps (5 x 5 m): cap_a = scratches, drips, chalk; cap_b = grime, rust blooms, wipe marks. Run with py/bin/python"""
import numpy as np, cv2, os, sys
N = 4096; g = np.random.default_rng(26); O = 'assets/drum'; os.makedirs(O, exist_ok=True); cv2.setNumThreads(4)
px = lambda x, z: (int(round((x / 5 + .5) * N * 16)), int(round((.5 - z / 5) * N * 16)))
def line(im, pts, w, v): cv2.polylines(im, [np.array([px(*p) for p in pts], np.int32)], False, float(v), max(1, int(round(w))), cv2.LINE_AA, 4)
def fbm(o=7, base=4, p=.55, seed=0):
    r = np.random.default_rng(seed); a = np.zeros((N, N), np.float32); k = 1.
    for i in range(o):
        n = base * 2 ** i
        if n > N: break
        a += k * cv2.resize(r.random((n + 3, n + 3)).astype(np.float32), (N, N), interpolation=cv2.INTER_CUBIC); k *= p
    return (a - a.min()) / np.ptp(a)
scr = np.zeros((N, N), np.float32)
for _ in range(520):                                   # single scratches
    a = g.uniform(0, 6.283); r = 2.45 * np.sqrt(g.random()); x, z = r * np.cos(a), r * np.sin(a); b = g.normal(1.2, .8); L = g.lognormal(-2.1, .8); c = g.normal(0, .5); p = [(x + L * u * np.cos(b + c * u), z + L * u * np.sin(b + c * u)) for u in np.linspace(0, 1, 9)]
    line(scr, p, 1, g.uniform(.12, .75))
for _ in range(26):                                    # something dragged: bundles
    a = g.uniform(0, 6.283); r = 2.2 * np.sqrt(g.random()); x, z = r * np.cos(a), r * np.sin(a); b = g.uniform(0, 3.14); L = g.uniform(.1, .5)
    for k in range(int(g.integers(4, 16))):
        o = g.normal(0, .02); s = g.uniform(0, .3); e = g.uniform(.5, 1); q = [(x + np.cos(b) * L * u - np.sin(b) * o, z + np.sin(b) * L * u + np.cos(b) * o) for u in (s, e)]; line(scr, q, 1, g.uniform(.2, .7))
for _ in range(60):                                    # rubbed by the chuck: arcs on the ring
    r = g.uniform(2.08, 2.47); a = g.uniform(0, 6.283); L = g.uniform(.1, 1.1); line(scr, [(r * np.cos(a + L * u), r * np.sin(a + L * u)) for u in np.linspace(0, 1, 40)], g.choice([1, 1, 2, 3]), g.uniform(.15, .6))
scr = np.clip(scr * (.55 + .8 * fbm(5, 40, .7, 3)), 0, 1)
drip = np.zeros((N, N), np.float32); src = []
for k in range(48): a = np.radians(7.5 * k + 3.75); src.append((1.93 * np.cos(a), 1.93 * np.sin(a), .9))
for k in range(12):
    for j in (-6.6, 0, 6.6): a = np.radians(30 * k + j); src.append((2.29 * np.cos(a), 2.29 * np.sin(a), .8))
for x in np.linspace(-1.6, 1.6, 90): src.append((x + g.normal(0, .01), -.72 + g.normal(0, .02), .55)); src.append((x, .98, .35)); src.append((x, -1.0, .35))
for a in np.linspace(.25, 2.9, 70): src.append((2.03 * np.cos(a), 2.03 * np.sin(a), .6))
for x, z, pr in src:
    if g.random() > pr: continue
    L = g.lognormal(-1.35, .65); w = g.uniform(2, 11); n = 40; wx = np.cumsum(g.normal(0, .0009, n)); v = g.uniform(.25, .95); prev = None
    for i in range(n - 1):
        u = i / n; t = np.zeros(0); line(drip, [(x + wx[i], z - .02 - L * u), (x + wx[i + 1], z - .02 - L * (u + 1 / n))], max(1, w * (1 - .75 * u) * g.uniform(.9, 1.1)), v * (1 - u) ** .7)
drip = np.maximum(cv2.GaussianBlur(drip, (0, 0), 1.6), .75 * cv2.GaussianBlur(drip, (0, 0), 7)); drip = np.clip(drip * (.5 + 1. * fbm(6, 24, .65, 5)), 0, 1)
ch = np.zeros((N, N), np.float32)
def chalk(p, w=9, v=.9): q = np.array(p); line(ch, q + g.normal(0, .002, q.shape), w, v)
for a in (90, 210, 330): r = np.radians(a + g.normal(0, 1)); chalk([(1.80 * np.cos(r), 1.80 * np.sin(r)), (2.02 * np.cos(r), 2.02 * np.sin(r))])
chalk([(-.95, 1.22), (-.87, 1.10), (-.70, 1.38)], 10); chalk([(1.18, -1.05), (1.18, -1.22)]); chalk([(1.23, -1.05), (1.23, -1.21)]); chalk([(1.28, -1.06), (1.28, -1.22)]); chalk([(1.14, -1.20), (1.32, -1.08)])
chalk([(.30 + .10 * np.cos(u), 1.10 + .10 * np.sin(u)) for u in np.linspace(.2, 6.0, 40)], 8, .7); chalk([(-1.45, -.98), (-1.05, -.98)], 7, .6)
ch = ch * (.35 + .95 * fbm(4, 300, .8, 7)) + .16 * cv2.GaussianBlur(ch, (0, 0), 14); ch = np.clip(ch, 0, 1)
gr = np.clip((fbm(8, 3, .6, 11) - .42) * 2.4, 0, 1) * .8
for _ in range(150):                                   # splashes of oil
    a = g.uniform(0, 6.283); r = 2.4 * np.sqrt(g.random()); c = px(r * np.cos(a), r * np.sin(a)); cv2.circle(gr, c, int(16 * g.lognormal(1.9, .8)), float(g.uniform(.4, 1)), -1, cv2.LINE_AA, 4)
gr = np.clip(cv2.GaussianBlur(gr, (0, 0), 2.5), 0, 1)
bl = np.zeros((N, N), np.float32)
for x, z, pr in src:
    if g.random() < .45 * pr: cv2.circle(bl, px(x, z), int(16 * g.uniform(12, 46)), float(g.uniform(.4, 1)), -1, cv2.LINE_AA, 4)
bl = np.clip(cv2.GaussianBlur(bl, (0, 0), 12) * (.3 + 1.3 * fbm(7, 16, .65, 13)), 0, 1)
wp = np.zeros((N, N), np.float32)
for _ in range(34):                                    # a rag went over it
    a = g.uniform(0, 6.283); r = 1.9 * np.sqrt(g.random()); x, z = r * np.cos(a), r * np.sin(a); R = g.uniform(.25, .6); a0 = g.uniform(0, 6.28); L = g.uniform(.6, 1.8)
    for k in range(26): o = g.normal(0, .035); line(wp, [(x + (R + o) * np.cos(a0 + L * u), z + (R + o) * np.sin(a0 + L * u)) for u in np.linspace(g.uniform(0, .2), g.uniform(.7, 1), 24)], g.integers(2, 7), g.uniform(.3, 1))
wp = cv2.GaussianBlur(wp, (0, 0), 2)
s = lambda n, *c: cv2.imwrite(f'{O}/{n}', (np.dstack(c[::-1]) * 255 + .5).clip(0, 255).astype(np.uint8))
s('cap_a.png', scr, drip, ch); s('cap_b.png', gr, bl, np.clip(wp, 0, 1))
cv2.imwrite('look/drum/paint.jpg', cv2.resize(np.hstack([np.dstack([ch, drip, scr]), np.dstack([wp, bl, gr])]) * 255, (2000, 1000), interpolation=cv2.INTER_AREA)); print('painted')
