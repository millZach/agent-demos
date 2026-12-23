"""Paints the atlas of single marks for certain years (4 x 4 tiles of 1024, each tile = the 5 x 5 m front): R = bright metal, G = dark, B = pale. Tile 0 stays empty. Run with py/bin/python"""
import numpy as np, cv2, os
T = 1024; K = 2; N = T * K; A = np.zeros((4 * T, 4 * T, 3), np.float32); cv2.setNumThreads(4)
TILES = ['none', 'ground', 'ball', 'boot', 'hookscar', 'thumb', 'spatter', 'bigscratch', 'stitch', 'meteor', 'rope', 'eclipse', 'segment', 'chalkall', 'runs', 'spare']
px = lambda x, z: (int(round((x / 5 + .5) * N * 16)), int(round((.5 - z / 5) * N * 16))); m = N / 5
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); X = (xx / N - .5) * 5; Z = (.5 - yy / N) * 5; R = np.hypot(X, Z); TH = np.arctan2(Z, X)
def fbm(seed, base=6, o=7, p=.6):
    r = np.random.default_rng(seed); a = np.zeros((N, N), np.float32); k = 1.
    for i in range(o): n = min(base * 2 ** i, N); a += k * cv2.resize(r.random((n + 3, n + 3)).astype(np.float32), (N, N), interpolation=cv2.INTER_CUBIC); k *= p
    return (a - a.min()) / np.ptp(a)
ss = lambda x, a, b: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1)); blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
def line(im, p, w, v): cv2.polylines(im, [np.array([px(*q) for q in p], np.int32)], False, float(v), max(1, int(round(w * m))), cv2.LINE_AA, 4)
def dot(im, x, z, r, v): cv2.circle(im, px(x, z), int(16 * r * m), float(v), -1, cv2.LINE_AA, 4)
def poly(im, p, v): cv2.fillPoly(im, [np.array([px(*q) for q in p], np.int32)], float(v), cv2.LINE_AA, 4)
n1, n2 = fbm(1), fbm(2, 40, 5, .7)
for i, k in enumerate(TILES):
    a, b, c = (np.zeros((N, N), np.float32) for _ in range(3)); g = np.random.default_rng(50 + i)
    if k == 'ground':
        q = np.hypot(X - .75, Z + .35); a = ss(R, 1.25, 1.55) * ss(R, 2.06, 2.03) * ss(q, 1.72, 2.05) * (.65 + .5 * n2) * (.6 + .4 * (np.sin(R * 160 + 3 * n1) > -.2))
    if k == 'ball': q = np.hypot(X + .62, Z - 1.18); a = ss(q, .155, .10) * (.7 + .4 * n2) + .8 * np.exp(-((q - .165) / .010) ** 2); b = np.exp(-((q - .19) / .03) ** 2) * n1
    if k == 'boot':
        x0, z0, t = .98, 1.12, -.35; u = (X - x0) * np.cos(t) + (Z - z0) * np.sin(t); v = -(X - x0) * np.sin(t) + (Z - z0) * np.cos(t); u, v = u / 1.0, v / 1.0
        w = .060 + .012 * np.cos((v - .06) * 16); sole = ss(np.abs(u) - w, .006, -.004) * ss(np.abs(v), .170, .160); sole = np.maximum(sole * 1., 0); bars = (np.sin(v * 2 * np.pi / .026) > -.15).astype(np.float32); inner = ss(np.abs(u) - w + .012, .004, -.004)
        b = sole * (.35 + .65 * blur(bars, 1.2) * inner); c = np.clip(blur(sole, 6) - sole, 0, 1) * 1.2
    if k == 'hookscar':
        p = [(-1.35, 1.25), (-.95, .98), (-.5, .92), (-.1, 1.02)]; q = np.array([[np.interp(s, [0, .33, .66, 1], [w[j] for w in p]) for j in (0, 1)] for s in np.linspace(0, 1, 60)])
        for o in range(7): line(a, q + g.normal(0, .012, 2) + np.cumsum(g.normal(0, .0015, q.shape), 0), .006 * g.uniform(.6, 2.2), g.uniform(.5, 1))
        for z in (-.95, -1.15): line(a, [(.4 + g.uniform(0, .2), z), (1.35, z - .22)], .009, .9)
    if k == 'thumb': q = np.hypot((X - 1.12) / 1., (Z - 1.05) / 1.3); a = ss(q + .05 * n2, .13, .05)
    if k == 'spatter':
        q = [(-1.55, .95), (-.7, 1.28), (.35, 1.36), (1.35, 1.12)]; s = np.linspace(0, 1, 50); cx = np.interp(s, [0, .35, .7, 1], [w[0] for w in q]); cz = np.interp(s, [0, .35, .7, 1], [w[1] for w in q])
        for _ in range(900): f = g.beta(1.0, 2.2); j = int(f * 49); sp = .02 + .20 * f; dot(a if g.random() < .7 else b, cx[j] + g.normal(0, .02), cz[j] + g.normal(0, sp * .5), .003 * g.lognormal(.4, .5), g.uniform(.5, 1))
        line(a, np.stack([cx, cz], 1)[:16], .022, .8); b = np.maximum(b, .7 * blur(a, 22))
    if k == 'bigscratch':
        for o in range(4): p = np.stack([np.linspace(-1.75, 1.78, 60), np.linspace(-1.02, 1.05, 60)], 1); line(a, p[g.integers(0, 14):60 - g.integers(0, 14)] + g.normal(0, .006, 2) + np.cumsum(g.normal(0, .0012, (60, 2)), 0)[:1], .004 * g.uniform(.7, 2), g.uniform(.6, 1))
    if k == 'stitch':
        p = np.stack([np.linspace(-1.55, 1.7, 90), -.95 + np.cumsum(g.normal(0, .012, 90)) * .6], 1); line(b, p, .010, 1)
        for j in range(4, 88, 6): d = g.normal(0, .02, 2); q = [(p[j, 0] - .012 + d[0], p[j, 1] + .085), (p[j, 0] + .012, p[j, 1] - .085)]; line(a, q, .020, .85); line(b, [(q[0][0], q[0][1] + .012), (q[0][0], q[0][1] + .014)], .024, .8)
        dot(b, *p[0], .022, 1); dot(b, *p[-1], .022, 1); b = np.maximum(b, .5 * blur(b, 9))
    if k == 'meteor':
        dot(b, -.80, 1.22, .045, 1); q = np.hypot(X + .80, Z - 1.22); a = .9 * np.exp(-((q - .060) / .010) ** 2)
        for _ in range(420): an = g.normal(-.6, .9); r = .06 + g.exponential(.16); dot(b, -.80 + r * np.cos(an), 1.22 + r * np.sin(an), .0035 * g.lognormal(.3, .5), g.uniform(.6, 1))
        b = np.maximum(b, .75 * np.exp(-(q / .17) ** 2) * (.5 + n1))
    if k == 'rope': s = X * .30 + Z - 1.18; a = ss(np.abs(s + .02 * np.sin(X * 2)), .060, .035) * (.55 + .6 * n2) * ss(R, 2.02, 1.98); s2 = X * -.12 + Z + 1.22; a = np.maximum(a, ss(np.abs(s2), .045, .028) * (.5 + .6 * n2) * ss(R, 2.02, 1.98))
    if k == 'eclipse': q = np.hypot(X - .45, Z + .15); b = ss(np.abs(q - 1.50), .20, .04) * (.55 + .5 * n1) * ss(R, 2.05, 2.03); a = ss(np.abs(q - 1.255), .016, .006) * .9 * ss(R, 2.05, 2.03)
    if k == 'segment':
        d = np.abs((TH - np.radians(60) + np.pi) % (2 * np.pi) - np.pi); q = ss(d, np.radians(30.2), np.radians(29.9)) * ss(R, 2.06, 2.075); a = q * (.85 + .2 * n2); e = np.exp(-((d - np.radians(30.2)) / .0022) ** 2) * (R > 2.06); b = np.maximum(b, e); a *= 1 - e
    if k == 'chalkall':
        for j in range(48):
            t = (j + .5) * 2 * np.pi / 48; r0 = 1.80; x, z = r0 * np.cos(t), r0 * np.sin(t)
            if abs(z) < .80 and abs(x) > .9: continue
            s = .035; d = g.normal(0, .006, 4); line(c, [(x - s + d[0], z), (x - s * .2, z - s + d[1]), (x + s * 1.3, z + s * 1.4 + d[2])], .009, .95)
        for x, z in ((-.9, -1.18), (1.28, 1.06), (.36, 1.15), (.95, -1.05)): line(c, [(x - .05, z - .05), (x + .05, z + .05)], .010, .9); line(c, [(x - .05, z + .05), (x + .05, z - .05)], .010, .9)
        c *= .4 + .8 * n2
    A[i // 4 * T:(i // 4 + 1) * T, i % 4 * T:(i % 4 + 1) * T] = cv2.resize(np.dstack([c, b, a]).clip(0, 1), (T, T), interpolation=cv2.INTER_AREA)
cv2.imwrite('assets/drum/marks.png', (A * 255 + .5).astype(np.uint8)); cv2.imwrite('look/drum/marks.jpg', (cv2.resize(A, (1600, 1600), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8)); print('marks painted')
