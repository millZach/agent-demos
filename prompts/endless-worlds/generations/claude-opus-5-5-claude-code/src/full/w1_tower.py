"""World 1 helper: the great clock tower and its two flanking towers. Each stage is modelled in metres and shrunk by its own scale,
which grows upwards, so the carving is fine near the clock and bold at the top."""
from w1_cliff import *

def pt(w, h, c, n=9):
    """Pointed arch outline with centres c off the axis, so offset copies stay parallel. Returns L, R, springing height."""
    R_ = w / 2 + c; top = math.sqrt(R_ ** 2 - c ** 2); a = np.linspace(math.pi, math.pi - math.acos(c / R_), n); L = np.r_[[[-w / 2, 0]], np.c_[c + R_ * np.cos(a), h - top + R_ * np.sin(a)]]; L[-1, 0] = 0; return L, L * [-1, 1], h - top
def xz(p, y=0.0): p = np.asarray(p, float); return np.c_[p[:, 0], np.full(len(p), y), p[:, 1]]
def ring_path(cx, cz, r, y, n=20): a = np.arange(n + 1) * TAU / n; return np.c_[cx + r * np.cos(a), np.full(n + 1, y), cz + r * np.sin(a)]
def tracery(g, x, z, w, h, lev, r, y, mat='htrim'):
    """Window bars that split in two, and in two again, with a foiled circle in every head."""
    c = w * .28; L, Rr, hs = pt(w, h, c, 7); p = path_open(L, Rr) + [x, z]; g.add(tube(xz(p, y), r, 5), mat)
    if lev > 0:
        hh = hs - .12 * w + math.sqrt((w * .39) ** 2 - (w * .14) ** 2)
        for q in (-1, 1): tracery(g, x + q * w / 4, z, w / 2 - r, hh, lev - 1, r * .74, y, mat)
        zc = z + hs + .405 * w; rr = .205 * w; g.add(tube(ring_path(x, zc, rr, y), r * .8, 5), mat)
        for a in np.arange(6) * TAU / 6: g.add(tube(ring_path(x + rr * .56 * math.cos(a), zc + rr * .56 * math.sin(a), rr * .36, y, 10), r * .45, 4), mat)
def crockets(g, a, b, s, n, mat='htrim'):
    a, b = np.asarray(a, float), np.asarray(b, float); k = ((np.arange(n) + .7) / n)[:, None]; kn = Geo().add(ball(1, 6, 4, (.7, .7, .55)), mat); kn.add(ball(.6, 5, 3), mat, t=[0, -.3, .5]); g.many(kn, a + (b - a) * k, scale=s * (1.1 - .5 * k[:, 0]))
def finial(g, p, s, mat='htrim'): g.add(lathe(np.array([(.12, 0), (.14, .5), (.45, .75), (.16, 1.0), (.12, 1.3), (.75, 1.75), (.5, 2.0), (.12, 2.1), (.3, 2.5), (1e-4, 2.9)]) * s, 8), mat, t=p)
def pinnacle(h, mat='htrim'):
    g = Geo(2); w = h * .11; g.add(cbox(-w, w, -w, w, 0, h * .36, w * .08), mat)
    for k in range(4):
        M = rotz(k * math.pi / 2); L, Rr, _ = pt(w * 1.1, h * .26, w * .3, 5); g.add(trim(L, Rr, [(0, .02 * w), (0, -.12 * w), (.14 * w, -.16 * w), (.2 * w, 0)]), mat, M, M @ [0, -w, h * .05]); g.add((np.array([[-w * 1.15, -w * 1.1, h * .34], [w * 1.15, -w * 1.1, h * .34], [0, -w * 1.1, h * .47], [0, 0, h * .47]]), [np.array([[0, 1, 2], [1, 3, 2], [0, 2, 3]])]), mat, M); e = np.array([-w * .78, -w * .78, h * .40]); crockets(g, M @ e, [0, 0, h * .94], h * .018, 8, mat)
    g.add(prism(rect(w * 1.6, w * 1.6), h * .36, h * .95, rect(w * .12, w * .12)), mat); finial(g, [0, 0, h * .92], h * .035, mat); return g
def niche(h, seed):
    """Statue on a corbel under a spired canopy; back at y=0."""
    g = Geo(seed); w = h * .13; g.add(lathe([(w * .15, 0), (w * .5, h * .05), (w * .95, h * .09), (w * 1.05, h * .12), (1e-4, h * .121)], 10), 'htrim', t=[0, -w * .9, 0]); g.put(statue(seed, seed % 2 == 0, 'htrim'), np.eye(3) * h * .46, [0, -w * .9, h * .12])
    for x in (-1, 1): g.add(tube([[x * w * 1.05, -w * .3, h * .04], [x * w * 1.05, -w * .3, h * .66]], w * .13, 6), 'htrim')
    g.add(lathe([(w * .95, h * .62), (w * 1.1, h * .63), (w * 1.1, h * .68), (w * .8, h * .70), (w * .55, h * .76), (w * .1, h * .98)], 8), 'htrim', t=[0, -w * .9, 0]); finial(g, [0, -w * .9, h * .96], h * .022)
    for a in (-2.6, -2.0, -1.57, -1.14, -.5): q = np.array([w * 1.05 * math.cos(a), -w * .9 + w * 1.05 * math.sin(a), 0]); g.add((np.array([q + [-w * .28, 0, h * .66], q + [w * .28, 0, h * .66], q + [0, 0, h * .745]]), [np.array([[0, 1, 2]])]), 'htrim'); g.add(tube([q + [w * .3, .0, h * .62], q + [w * .3, 0, h * .74]], w * .06, 4), 'htrim')
    return g
def window_bay(g, x, z, w, h, orders=3, lev=2, fill='cglass', gable=True, mat='hstone', frac=.56, deep=None, seed=0):
    """A stepped pointed opening with shafts, bars, glass and a crocketed gable, in a wall panel w x h with its foot at z."""
    d = w * .045 * (3 / max(orders, 2)) ** .5; D = deep or d * (orders + 1.5); w0 = w * frac - 0; out = d * orders; w0 = min(w0, w * .94 - 2 * out); hb = h * (.80 if gable else .93); c = w0 * .28; L, Rr, hs = pt(w0, hb - out, c); L2, R2, _ = pt(w0 + 2 * out, hs + math.sqrt((w0 / 2 + c + out) ** 2 - c * c), c); o = [x, z]
    g.add(hole_wall(x - w / 2, x + w / 2, z, z + h, L2 + o, R2 + o), mat, rnd=.5); pr = [(0, D)]
    for k in range(orders): y0 = D * (1 - k / orders); y1 = D * (1 - (k + 1) / orders); pr += [(d * k + .0, y0 - (y0 - y1) * .55), (d * (k + .18), y0 - (y0 - y1) * .8), (d * (k + .5), y1 + (y0 - y1) * .12), (d * (k + .85), y1 + .02 * d), (d * (k + 1), y1)]
    g.add(trim(L + o, Rr + o, pr), 'htrim', rnd='each'); g.add(trim(L2 + o, R2 + o, [(0, 0), (0, -d * .5), (d * .5, -d * .75), (d * .9, -d * .4), (d * 1.0, 0)]), 'htrim')
    for k in range(orders):
        for q in (-1, 1): xx = x + q * (w0 / 2 + d * (k + .62)); yy = D * (1 - (k + .72) / orders); g.add(lathe([(d * .42, 0), (d * .42, d * .5), (d * .22, d * .8), (d * .2, hs - d * 1.1), (d * .24, hs - d), (d * .5, hs - d * .25), (d * .52, hs)], 8), 'htrim', t=[xx, yy, z])
    if fill == 'louvre':
        g.add(pane(L + o, Rr + o, D * 1.8), 'dark'); [g.add((np.array([[x - w0 / 2, D * .75, zz], [x + w0 / 2, D * .75, zz], [x + w0 / 2, D * 1.15, zz + hs * .035], [x - w0 / 2, D * 1.15, zz + hs * .035]]), [np.array([[0, 1, 2, 3]])]), 'wood') for zz in np.arange(z + hs * .45, z + hs * 1.02, hs * .045)]; tracery(g, x, z, w0, hb - out, 1, w0 * .03, D * .6)
        s = w0 * .34; g.add(lathe(np.array([(1.0, 0), (.95, .08), (.72, .5), (.6, 1.1), (.5, 1.35), (.2, 1.5), (1e-4, 1.55)]) * s, 20), 'bell', t=[x, D * 1.1, z + hs * .16]); g.add(box(x - w0 / 2, x + w0 / 2, D * 1.0, D * 1.2, z + hs * .16 + s * 1.5, z + hs * .16 + s * 1.75), 'wood')
    elif fill: g.add(pane(L + o, Rr + o, D * .92), fill, rnd=(seed * .37) % 1); tracery(g, x, z, w0, hb - out, lev, w0 * (.026 if lev > 1 else .04), D * .8)
    else: g.add(pane(L + o, Rr + o, D), mat, rnd=.5)
    if gable:
        a = np.array([x, -d * .8, z + h * 1.06]); b = w0 / 2 + out + d; zz = z + hs + (w0 / 2 + out) * .45
        for q in (-1, 1): e = np.array([x + q * b, -d * .8, zz]); g.add(tube([e, a], d * .42, 5), 'htrim'); crockets(g, e, a, d * .62, 9)
        finial(g, a - [0, 0, d * .4], d * 1.0); g.add(tube(ring_path(x, z + hb + h * .085, w * .05, -d * .5, 12), d * .25, 4), 'htrim')
def blind_arcade(g, x0, x1, z, h, n, dp, mat='hstone'):
    """Row of little niches on shafts."""
    w = (x1 - x0) / n; b = Geo(); L, Rr, hs = pt(w * .7, h * .86, w * .2, 6); b.add(hole_wall(-w / 2, w / 2, 0, h, L, Rr, -dp), 'htrim'); b.add(reveal(L, Rr, -dp, 0), 'htrim'); b.add(pane(L, Rr, -.02 * w), mat, rnd=.5); b.add(trim(L, Rr, [(0, -dp), (0, -dp * 1.3), (w * .07, -dp * 1.4), (w * .1, -dp)]), 'htrim'); b.add(lathe([(w * .12, 0), (w * .12, w * .12), (w * .07, w * .2), (w * .065, hs - w * .15), (w * .14, hs), (w * .14, hs + w * .05)], 7), 'htrim', t=[-w / 2, -dp * 1.3, 0]); g.many(b, np.c_[x0 + w * (np.arange(n) + .5), np.zeros(n), np.full(n, z)]); g.add(box(x0, x1, -dp * 1.5, 0, z - h * .08, z), 'htrim')
def cornice(g, w, d, z, s, dentil=True):
    """Deep moulding round a w x d stage with a row of blocks under it."""
    g.add(mould(rect(w, d), np.array([(0, -2.2), (.15, -2.1), (.2, -1.6), (.5, -1.3), (.55, -1.0), (1.1, -.6), (1.3, -.2), (1.3, 0), (1.15, .1), (-2.0, .14)]) * s + [0, z]), 'htrim')
    if dentil:
        for a, D, Lw in ((0, d, w), (math.pi / 2, w, d), (-math.pi / 2, w, d)): M = rotz(a); n = int(Lw / (s * .9)); g.many(Geo().add(cbox(-.25 * s, .25 * s, -.9 * s, 0, -1.25 * s, -.65 * s, .05 * s), 'htrim'), (np.c_[(np.arange(n) + .5) / n * Lw - Lw / 2, np.full(n, -D / 2), np.full(n, z)]) @ M.T, np.full(n, a))
def parapet(g, w, d, z, h, out=0.0):
    c = rect(w + 2 * out, d + 2 * out); [balustrade(g, [*a, z], [*b, z], h, 'htrim', h * .42, h * 4) for a, b in ((c[0], c[1]), (c[1], c[2]), (c[3], c[0]))]
def buttress(g, x, w, dp, h, k, M=None, t=None, seed=0):
    """Stepped pier on the wall face at x: k lifts, each shallower, with a statue in a niche, and a pinnacle."""
    b = Geo(seed); z = 0.0
    for i in range(k):
        hh = h / k; d = dp * (1 - i / (k + .6)); d2 = dp * (1 - (i + 1) / (k + .6)); b.add(cbox(-w / 2, w / 2, -d, 1, z - (2 if i == 0 else 0), z + hh, w * .03), 'hstone', rnd=.5); b.add(mould(np.array([[-w / 2, 1], [-w / 2, -d], [w / 2, -d], [w / 2, 1]]), [(0, z + hh - w * .18), (w * .07, z + hh - w * .12), (w * .07, z + hh)], closed=False), 'htrim'); b.add((np.array([[-w / 2 - w * .07, -d - w * .07, z + hh], [w / 2 + w * .07, -d - w * .07, z + hh], [w / 2 + w * .07, -d2, z + hh + (d - d2) * 1.3], [-w / 2 - w * .07, -d2, z + hh + (d - d2) * 1.3]]), [np.array([[0, 1, 2, 3]])]), 'htrim')
        b.put(niche(hh * .62, seed * 7 + i + 1), None, [0, -d, z + hh * .2]); [b.add(tube([[q * w * .46, -d - .01, z + hh * .08], [q * w * .46, -d - .01, z + hh * .86]], w * .05, 5), 'htrim') for q in (-1, 1)]; z += hh
    b.put(pinnacle(h * .34), None, [0, -dp * .3, h]); g.put(b, M, t)
def rose(g, x, z, R_, y=0.0, n=16):
    """Great wheel window."""
    M = rotx(math.pi / 2); o = [x, y, z]; g.add(lathe(np.array([(1.0, -.12), (1.02, .0), (1.08, .03), (1.10, .0), (1.16, .05), (1.22, .03), (1.25, 0)]) * R_, 64), 'htrim', M, o); g.add(lathe([(1e-3, -.1 * R_), (R_ * 1.01, -.1 * R_)], 64), 'cglass', M, o, rnd='each'); yy = y + R_ * .05
    for r, t in ((.97, .03), (.62, .022), (.26, .03), (.16, .02)): g.add(tube(ring_path(x, z, R_ * r, yy, 64), R_ * t, 5), 'htrim')
    for k in range(n):
        a = k * TAU / n; u = np.array([math.cos(a), 0, math.sin(a)]); g.add(tube([np.array([x, yy, z]) + u * R_ * .26, np.array([x, yy, z]) + u * R_ * .70], R_ * .016, 5), 'htrim'); a += TAU / n / 2; u = np.array([math.cos(a), math.sin(a)]); g.add(tube(ring_path(x + u[0] * R_ * .79, z + u[1] * R_ * .79, R_ * .145, yy, 14), R_ * .016, 5), 'htrim'); [g.add(tube(ring_path(x + u[0] * R_ * .79 + R_ * .07 * math.cos(b), z + u[1] * R_ * .79 + R_ * .07 * math.sin(b), R_ * .052, yy, 8), R_ * .008, 4), 'htrim') for b in np.arange(4) * TAU / 4 + a]
        g.add(tube(ring_path(x + u[0] * R_ * .50, z + u[1] * R_ * .50, R_ * .085, yy, 10), R_ * .012, 4), 'htrim')
    for k in range(48): a = k * TAU / 48; g.add(ball(R_ * .022, 6, 4), 'htrim', t=[x + R_ * 1.12 * math.cos(a), y - R_ * .05, z + R_ * 1.12 * math.sin(a)])
def turret(r, h, lifts, seed, cap=None, n=8):
    """Octagonal stair turret with blind arches on every lift."""
    g = Geo(seed); p = ngon(n, r, math.pi / n); side = 2 * r * math.sin(math.pi / n); rr = r * math.cos(math.pi / n); hh = h / lifts; b = Geo(); L, Rr, _ = pt(side * .56, hh * .66, side * .16, 6); L, Rr = L + [0, hh * .12], Rr + [0, hh * .12]; b.add(hole_wall(-side / 2, side / 2, 0, hh, L, Rr), 'hstone', rnd=.5); b.add(reveal(L, Rr, 0, r * .16), 'htrim'); b.add(pane(L, Rr, r * .16), 'hstone', rnd=.5); b.add(trim(L, Rr, [(0, 0), (0, -r * .05), (r * .05, -r * .07), (r * .07, 0)]), 'htrim'); lit = Geo(); lit.put(b); lit.add(pane(L * [.4, .7] + [0, hh * .1], Rr * [.4, .7] + [0, hh * .1], r * .1), 'glass', rnd=.93)
    for i in range(lifts):
        for k in range(n): a = k * TAU / n + math.pi / 2; g.put(lit if (k + i) % 3 == 0 else b, rotz(a + math.pi / 2), [rr * math.cos(a), rr * math.sin(a), i * hh])
        g.add(mould(p, np.array([(0, -.22), (.06, -.2), (.1, -.1), (.16, -.04), (.16, .03), (0, .06)]) * r + [0, (i + 1) * hh]), 'htrim')
    for k in range(n): a = (k + .5) * TAU / n; g.add(tube([[r * math.cos(a), r * math.sin(a), -2], [r * math.cos(a), r * math.sin(a), h]], r * .07, 5), 'htrim')
    if cap: g.height = brass_cap(g, r, h, cap, 24, 'copper' if cap == 'copper' else 'brass')
    return g

# ---------------------------------------------------------------- the stages
def four(g, w, d, fn_front, fn_side):
    """Front and two sides; the back is never seen."""
    for a, D, Lw, fn in ((0, d, w, fn_front), (math.pi / 2, w, d, fn_side), (-math.pi / 2, w, d, fn_side)): f = Geo(int(abs(a) * 10) + 3); fn(f, Lw); M = rotz(a); g.put(f, M, M @ [0, -D / 2, 0])
def stage_a(w, d, h, P):
    g = Geo(11); rng = np.random.default_rng(1)
    def front(f, L):
        f.add(mould(np.array([[-L / 2, 1], [-L / 2, 0], [L / 2, 0], [L / 2, 1]]), [(9, -14), (9, 4), (7.5, 6), (7, 12), (4, 15), (3.5, 22), (1.2, 25), (0, 26)], closed=False), 'hstone', rnd=.5); blind_arcade(f, -L / 2 + 34, L / 2 - 34, 5, 16, 30, 4.2)
        window_bay(f, 0, 26, 132, h - 26, 6, 3, 'cglass', False, frac=.5, seed=3)
        for s in (-1, 1):
            for k, (x, w2) in enumerate(((s * 86, 40), (s * 124, 36))): window_bay(f, x, 26, w2, 92, 4, 2, 'cglass', True, seed=k + 2); f.add(flat(x - w2 / 2, x + w2 / 2, 118, 128), 'hstone', rnd=.5); window_bay(f, x, 128, w2, h - 128 - 16, 3, 2, 'cglass', True, seed=k + 5); f.add(flat(x - w2 / 2, x + w2 / 2, h - 16, h), 'hstone', rnd=.5)
            f.add(flat(*sorted((s * 142, s * L / 2)), 26, h), 'hstone', rnd=.5); blind_arcade(f, *sorted((s * 68, s * 140)), 119, 8.5, 20, 1.6); blind_arcade(f, *sorted((s * 68, s * 140)), h - 13, 10, 18, 2.0); b = Geo(); buttress(b, 0, 10, 20, h * .80, 4, seed=5 + s); f.put(b, None, [s * 67, 0, 20]); b = Geo(); buttress(b, 0, 7, 12, h * .80, 5, seed=8 + s); f.put(b, None, [s * 105, 0, 20])
    def side(f, L):
        f.add(mould(np.array([[-L / 2, 1], [-L / 2, 0], [L / 2, 0], [L / 2, 1]]), [(9, -14), (9, 4), (7.5, 6), (7, 12), (4, 15), (3.5, 22), (1.2, 25), (0, 26)], closed=False), 'hstone', rnd=.5); m = 4; w2 = (L - 30) / m; [f.add(flat(*sorted((s * L / 2, s * (L / 2 - 15))), 26, h), 'hstone', rnd=.5) for s in (-1, 1)]
        for i in range(m): x = -L / 2 + 15 + w2 * (i + .5); window_bay(f, x, 26, w2, 92, 4, 2, 'cglass', True, seed=i); f.add(flat(x - w2 / 2, x + w2 / 2, 118, 128), 'hstone', rnd=.5); window_bay(f, x, 128, w2, h - 144, 3, 2, 'cglass', True, seed=i + 4); f.add(flat(x - w2 / 2, x + w2 / 2, h - 16, h), 'hstone', rnd=.5); b = Geo(); buttress(b, 0, 9, 18, h * .8, 4, seed=20 + i); f.put(b, None, [x - w2 / 2, 0, 20])
        blind_arcade(f, -L / 2 + 15, L / 2 - 15, h - 13, 10, 34, 2.0)
    four(g, w, d, front, side); cornice(g, w, d, h, 5); parapet(g, w, d, h + .6, 4.6, 4.5)
    for k in range(34): q = crowd(k, int(rng.integers(3, 8)), 3.0, P); g.put(q, np.eye(3) * 1.5, [rng.uniform(-.5, .5) * w, -d / 2 - rng.uniform(1.0, 2.2), h + .7])
    g.add(prism(rect(w, d), h - 1, h + .3), 'pave'); return g
def stage_b(w, d, h, P):
    g = Geo(12); rng = np.random.default_rng(2)
    def front(f, L):
        n = 17; x0, x1 = -L / 2 + 16, L / 2 - 16; f.add(flat(-L / 2, L / 2, 0, 32), 'hstone', rnd=.5); st = (x1 - x0) / n; [f.put(niche(27, 40 + i), None, [x0 + st * (i + .5), -.5, 2]) for i in range(n)]; f.add(box(x0, x1, -4.5, 0, 30, 32), 'htrim')
        S_ = 54; R_ = 46; zc = 32 + 4 + R_ * 1.25; a = np.linspace(0, TAU, 65)[:-1]; inr = np.c_[R_ * 1.2 * np.cos(a), np.zeros(64), zc + R_ * 1.2 * np.sin(a)]; c2 = np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a))); outr = np.c_[S_ / c2 * np.cos(a) * 1.2, np.zeros(64), np.clip(zc + 60 / c2 * np.sin(a), 32, h)]; f.add(grid(np.stack([inr, outr]), wrap_v=True), 'hstone', rnd=.5); rose(f, 0, zc, R_, 1.0); zt = zc + 60
        if h > zt: f.add(flat(-S_ * 1.2, S_ * 1.2, zt, h), 'hstone', rnd=.5)
        for sx in (-1, 1):
            for sz in (-1, 1): f.add(tube(ring_path(sx * 50, zc + sz * 45, 9.5, -.3, 18), 1.2, 5), 'htrim'); f.add(lathe([(1e-3, 0), (8.5, 0)], 18), 'cglass', rotx(math.pi / 2), [sx * 50, -.2, zc + sz * 45]); [f.add(tube(ring_path(sx * 50 + 4.6 * math.cos(b), zc + sz * 45 + 4.6 * math.sin(b), 3.2, -.3, 10), .5, 4), 'htrim') for b in np.arange(4) * TAU / 4]
            x = sx * (64.8 + L / 2 - 0) / 2; w2 = L / 2 - 64.8; window_bay(f, x, 32, w2, h - 32 - 14, 4, 2, 'cglass', True, seed=4 + sx); f.add(flat(x - w2 / 2, x + w2 / 2, h - 14, h), 'hstone', rnd=.5); b = Geo(); buttress(b, 0, 8.5, 15, (h - 32) * .86, 3, seed=31 + sx); f.put(b, None, [sx * 65, 0, 32])
        blind_arcade(f, -L / 2 + 10, L / 2 - 10, h - 12, 9.5, 44, 1.8)
    def side(f, L):
        m = 3; w2 = (L - 24) / m; [f.add(flat(*sorted((s * L / 2, s * (L / 2 - 12))), 0, h), 'hstone', rnd=.5) for s in (-1, 1)]
        for i in range(m): x = -L / 2 + 12 + w2 * (i + .5); window_bay(f, x, 0, w2, h - 14, 4, 2, 'cglass', True, seed=i + 2); f.add(flat(x - w2 / 2, x + w2 / 2, h - 14, h), 'hstone', rnd=.5); b = Geo(); buttress(b, 0, 8, 14, h * .84, 3, seed=40 + i); f.put(b, None, [x - w2 / 2, 0, 0])
    four(g, w, d, front, side); cornice(g, w, d, h, 4.4); parapet(g, w, d, h + .6, 4.2, 4)
    for k in range(18): g.put(crowd(50 + k, int(rng.integers(2, 6)), 2.4, P), np.eye(3) * 1.5, [rng.uniform(-.5, .5) * w, -d / 2 - rng.uniform(.8, 2), h + .7])
    g.add(prism(rect(w, d), h - 1, h + .3), 'pave'); return g
def stage_c(w, d, h, P):
    g = Geo(13)
    def wall(f, L):
        m = 3 if L > 120 else 2; w2 = (L - 26) / m; [f.add(flat(*sorted((s * L / 2, s * (L / 2 - 13))), 0, h), 'hstone', rnd=.5) for s in (-1, 1)]; blind_arcade(f, -L / 2 + 13, L / 2 - 13, 2, 12, int(L / 5), 2.0)
        for i in range(m + 1): b = Geo(); buttress(b, 0, 8, 12, (h - 16) * .80, 3, seed=60 + i); f.put(b, None, [-L / 2 + 13 + w2 * i, 0, 14])
        for i in range(m): x = -L / 2 + 13 + w2 * (i + .5); f.add(flat(x - w2 / 2, x + w2 / 2, 0, 16), 'hstone', rnd=.5); window_bay(f, x, 16, w2, h - 16 - 16, 4, 1, 'louvre', True, frac=.6, seed=i); f.add(flat(x - w2 / 2, x + w2 / 2, h - 16, h), 'hstone', rnd=.5)
        blind_arcade(f, -L / 2 + 8, L / 2 - 8, h - 13, 10, int(L / 4.4), 1.8)
    four(g, w, d, wall, wall); cornice(g, w, d, h, 4.2); parapet(g, w, d, h + .6, 4.0, 3.8); g.add(prism(rect(w, d), h - 1, h + .3), 'pave'); rng = np.random.default_rng(5); [g.put(crowd(80 + k, 3, 1.8, P), np.eye(3) * 1.4, [rng.uniform(-.5, .5) * w, -d / 2 - 1.4, h + .7]) for k in range(9)]; return g
def stage_d(w, d, h, P):
    """The stage with the great public dial."""
    g = Geo(14)
    def front(f, L):
        f.add(flat(-L / 2, L / 2, 0, h), 'hstone', rnd=.5); zc, R_ = h * .5, 41; M = rotx(math.pi / 2); o = [0, 0, zc]; f.add(lathe(np.array([(1.0, .5), (1.02, 2.6), (1.07, 3.4), (1.11, 2.6), (1.13, 4.2), (1.2, 4.6), (1.24, 3.2), (1.26, 0)]) * [R_, 1], 72), 'htrim', M, o); f.add(lathe([(1e-3, .9), (R_ * 1.01, .9)], 72), 'enamel', M, o); f.add(lathe([(R_ * .60, 1.0), (R_ * .61, 1.5), (R_ * .63, 1.5), (R_ * .64, 1.0)], 64), 'gold', M, o); f.add(lathe([(R_ * .95, 1.0), (R_ * .955, 1.8), (R_ * 1.0, 1.8)], 72), 'gold', M, o); f.add(lathe([(1e-3, 1.1), (R_ * .42, 1.1)], 48), 'blue', M, o); f.add(lathe([(R_ * .42, 1.0), (R_ * .42, 1.7), (R_ * .45, 1.7), (R_ * .46, 1.0)], 48), 'gold', M, o)
        for k in range(60): a = k * TAU / 60; f.add(box(R_ * (.88 if k % 5 else .86), R_ * .94, -.35 if k % 5 else -.7, .35 if k % 5 else .7, 1.0, 1.7), 'black', M @ rotz(a), o)
        for k in range(12): f.put(numeral(k or 12, R_ * .185), M @ rotz(-k * TAU / 12), M @ [R_ * .745 * math.sin(k * TAU / 12), R_ * .745 * math.cos(k * TAU / 12), 1.0] + o)
        for k in range(16): a = k * TAU / 16; f.add((np.array([[0, 0, 1.3], [R_ * .12 * math.cos(a - .2), R_ * .12 * math.sin(a - .2), 1.2], [R_ * (.38 if k % 2 else .28) * math.cos(a), R_ * (.38 if k % 2 else .28) * math.sin(a), 1.3], [R_ * .12 * math.cos(a + .2), R_ * .12 * math.sin(a + .2), 1.2]]) + [0, 0, .4], [np.array([[0, 1, 2, 3]])]), 'gold', M, o)
        for a, l, b, z in ((-1.02, .52, 2.6, 2.2), (1.15, .84, 1.7, 3.2)): l *= R_; f.add(prism(np.array([[-b * .5, -l * .22], [b * .5, -l * .22], [b * .8, l * .55], [b * 1.5, l * .7], [0, l], [-b * 1.5, l * .7], [-b * .8, l * .55]]), z, z + .7), 'black', M @ rotz(-a), o)
        f.add(lathe([(3.4, 1.6), (3.2, 4.4), (1.6, 5.2), (1e-3, 5.4)], 20), 'gold', M, o)
        for sx in (-1, 1):
            for z, s in ((zc + 37, 1), (zc - 37, -1)): f.add(tube(ring_path(sx * 41, z, 9, -.6, 18), 1.2, 5), 'htrim'); f.add(lathe([(1e-3, 0), (8, 0)], 18), 'cglass', rotx(math.pi / 2), [sx * 41, -.3, z])
        blind_arcade(f, -L / 2 + 6, L / 2 - 6, h - 14, 11, 24, 2.0); blind_arcade(f, -L / 2 + 6, L / 2 - 6, 1, 10, 24, 2.0)
    def side(f, L): f.add(flat(-L / 2, -L / 2 + 10, 0, h), 'hstone', rnd=.5); f.add(flat(L / 2 - 10, L / 2, 0, h), 'hstone', rnd=.5); [window_bay(f, x, 0, (L - 20) / 2, h, 4, 2, 'cglass', True, seed=3) for x in (-(L - 20) / 4, (L - 20) / 4)]
    four(g, w, d, front, side); cornice(g, w, d, h, 5); parapet(g, w, d, h + .6, 4.0, 4); g.add(prism(rect(w + 6, d + 6), h - 1, h + .3), 'pave'); return g
def numeral(k, h, mat='black', t=.8):
    """Roman numeral, h tall, foot towards -y, centred, lying in the x-y plane and standing t proud."""
    g = Geo(k); s = {1: 'I', 2: 'II', 3: 'III', 4: 'IV', 5: 'V', 6: 'VI', 7: 'VII', 8: 'VIII', 9: 'IX', 10: 'X', 11: 'XI', 12: 'XII'}[k]; wd = {'I': .30, 'V': .66, 'X': .66}; W_ = sum(wd[c] for c in s); sq = min(1, 1.55 / W_); x = -W_ / 2; b, n = .15, .055
    def poly(p): p = np.array(p, float); q = p.mean(0) + (p - p.mean(0)) * .93; g.add(prism(p * [h * sq, h], 0, t, q * [h * sq, h]), mat)
    for c in s:
        m = x + wd[c] / 2
        if c == 'I': poly([[m - b / 2, -.46], [m + b / 2, -.46], [m + b / 2, .46], [m - b / 2, .46]]); e = [(m, -.5), (m, .46)]
        elif c == 'V': poly([[m - .02, -.5], [m + .06, -.5], [m - .12, .46], [m - .28, .46]]); poly([[m + .0, -.5], [m + .05, -.5], [m + .24, .46], [m + .24 - n, .46]]); e = [(m - .2, .46), (m + .21, .46)]
        else: poly([[m + .12, -.46], [m + .28, -.46], [m - .12, .46], [m - .28, .46]]); poly([[m - .24, -.46], [m - .24 + n, -.46], [m + .24, .46], [m + .24 - n, .46]]); e = [(m - .2, .46), (m + .21, .46), (m - .21, -.5), (m + .2, -.5)]
        for ex, ez in e: poly([[ex - .14, ez], [ex + .14, ez], [ex + .14, ez + .04], [ex - .14, ez + .04]])
        x += wd[c]
    return g
def roof_stage(w, d, rise):
    g = Geo(15); over = 4; W2, D2 = w / 2 + over, d / 2 + over; S, Ms = slope(D2, rise); hip = D2 * .62; f = lambda u: S * np.minimum(1, np.minimum(u, 2 * W2 - u) / hip); kw = dict(sp=1.5, course=2.4, mat='glaze'); sc = np.diag([1, 1, 3.2])
    for sg in (0, 1): A = rotz(math.pi * sg); tile_plane(g, 2 * W2, S, f, M=A @ Ms @ sc, t=A @ [-W2, -D2, 0], **kw)
    S2, M2 = slope(hip, rise)
    for sg in (1, -1):
        A = rotz(math.pi / 2 * sg); tile_plane(g, 2 * D2, S2, lambda u: S2 * np.minimum(1, np.minimum(u, 2 * D2 - u) / D2), M=A @ M2 @ sc, t=A @ [-D2, -W2, 0], **kw)
        for q in (1, -1): a, b = np.array([sg * (W2 - hip), 0, rise]), np.array([sg * W2, q * D2, 0]); g.add(tube([a, b], .9, 6), 'copper'); crockets(g, b, a, 1.3, 16, 'copper')
    r = W2 - hip; g.add(tube([[-r, 0, rise], [r, 0, rise]], 1.2, 6), 'copper'); [g.add(lathe(np.array([(.2, 0), (.5, 1.5), (.15, 2.6), (.5, 3.6), (1e-3, 5.2)]) * 1.2, 7), 'copper', t=[x, 0, rise]) for x in np.linspace(-r, r, 13)]
    for k, (z, n) in enumerate(((.10, 5), (.32, 4), (.54, 3))):      # dormers
        zz = rise * z; yy = -D2 * (1 - z); ww = (W2 - hip * z) * 1.45
        for i in range(n): x = (i - (n - 1) / 2) / max(n - 1, 1) * ww if n > 1 else 0; s = 9 - 1.6 * k; b = Geo(i); b.add(box(-s * .45, s * .45, 0, s * 1.4, -2, s * 1.3), 'htrim'); L, Rr, _ = pt(s * .55, s * 1.05, s * .15); b.add(pane(L, Rr, -.05), 'glass', rnd=.93 if (i + k) % 2 else .1); b.add(trim(L, Rr, [(0, 0), (0, -.5), (.6, -.6), (.8, 0)]), 'htrim'); V = np.array([[0, -.8, s * 2.3], [0, s * 1.5, s * 2.3], [s * .62, s * 1.5, s * 1.2], [s * .62, -.8, s * 1.2]]); [b.add((V * [q, 1, 1], [np.array([[0, 1, 2, 3]])]), 'copper') for q in (1, -1)]; b.add((np.array([[-s * .45, -.01, s * 1.3], [s * .45, -.01, s * 1.3], [0, -.01, s * 2.2]]), [np.array([[0, 1, 2]])]), 'htrim'); finial(b, [0, -.5, s * 2.2], s * .16, 'copper'); g.put(b, None, [x, yy, zz])
    t = Geo(4); t.put(turret(9, 22, 2, 5)); arcade_ring(t, 8, 22, 18, 8, 'htrim'); t.add(cyl(3, 22, 40, 10), 'hstone'); brass_cap(t, 9, 40, 'cone', 24, 'copper'); g.put(t, None, [0, 0, rise - 6]); return g

def flank(seed, cap):
    """Slim flanking tower: 12 sided, five lifts that grow upwards. Returns [(Geo, scale, z)]."""
    out = []; z = -.27; r0 = .098
    for i, (s, hh) in enumerate(((.0019, .30), (.0021, .32), (.0024, .34), (.0028, .36), (.0032, .36))):
        g = Geo(seed + i); r = r0 * (1 - .035 * i) / s; n = 12; h = hh / s; side = 2 * r * math.sin(math.pi / n); rr = r * math.cos(math.pi / n); b1, b2 = Geo(1), Geo(2); m = 2; hl = h / m
        for j in range(m): window_bay(b1, 0, j * hl, side, hl, 3, 1, 'cglass', True, seed=j + seed); window_bay(b2, 0, j * hl, side, hl, 3, 0, None, True); b2.put(niche(hl * .5, seed * 3 + j + i), None, [0, side * .08, j * hl + hl * .06])
        for k in range(n): a = k * TAU / n + math.pi / 2; g.put(b1 if k % 2 == i % 2 else b2, rotz(a + math.pi / 2), [rr * math.cos(a), rr * math.sin(a), 0]); a += math.pi / n; b = Geo(k); b.add(cbox(-side * .07, side * .07, -side * .16, 1, 0, h, .3), 'htrim'); b.put(pinnacle(h * .22), None, [0, -side * .1, h * .88]); g.put(b, rotz(a + math.pi / 2), [r * math.cos(a), r * math.sin(a), 0])
        p = ngon(n, r, math.pi / n); g.add(mould(p, np.array([(0, -.22), (.08, -.2), (.1, -.14), (.22, -.06), (.24, 0), (.22, .02), (-.2, .025)]) * r + [0, h]), 'htrim'); q = ngon(n, r * 1.2, math.pi / n); q = np.r_[q, q[:1]]; [balustrade(g, [*q[k], h + r * .02], [*q[k + 1], h + r * .02], r * .11, 'htrim', r * .05, r * .5) for k in range(n)]; out.append((g, s, z)); z += hh
    g = Geo(seed + 9); s = .0036; r = .07 / s; arcade_ring(g, r, 0, .13 / s, 10, 'htrim'); g.add(cyl(r * .55, 0, .13 / s, 12), 'hstone', rnd=.5); g.add(mould(ngon(20, r * 1.05), [(0, .125 / s), (2, .13 / s), (3, .14 / s), (-r, .143 / s)]), 'htrim'); brass_cap(g, r * 1.1, .14 / s, cap, 32); out.append((g, s, z)); return out
def sky_bridge(P, L=.13, s=.0021):
    """Pierced stone bridge between the tower and a flanking tower, along x, deck at z=0."""
    g = Geo(21); l = L / s; n = 24; x = np.linspace(-l / 2, l / 2, n + 1); w = 9; zb = -3 - 16 * np.abs(x / (l / 2)) ** 2.2
    for q in (-1, 1): y = np.full(n + 1, q * w / 2); g.add(grid(np.stack([np.c_[x, y, zb], np.c_[x, y, 0 * x]])[:: -q]), 'hstone', rnd=.5); g.add(tube(np.c_[x, y * 1.05, zb], .9, 5), 'htrim'); balustrade(g, [-l / 2, q * w / 2, 0], [l / 2, q * w / 2, 0], 3.2, 'htrim', 1.4, 12); blind = Geo(); blind_arcade(blind, -l / 2, l / 2, -2.6, 2.4, 14, .5); g.put(blind, rotz(0 if q < 0 else math.pi), [0, q * w / 2, 0])
    g.add(grid(np.stack([np.c_[x, 0 * x - w / 2, 0 * x], np.c_[x, 0 * x + w / 2, 0 * x]])), 'pave'); g.add(grid(np.stack([np.c_[x, 0 * x + w / 2, zb], np.c_[x, 0 * x - w / 2, zb]])), 'hstone', rnd=.5); rng = np.random.default_rng(7); [g.put(crowd(k, 4, 2.2, P), np.eye(3) * 1.4, [rng.uniform(-.4, .4) * l, 0, .1]) for k in range(4)]; return g

TOWER_Y = .62
def build_tower(W, M, P):
    """Everything behind the clock. Front face at y = .44."""
    C = [0, TOWER_Y]; put = lambda name, g, s, x, y, z, a=0.0: _obj(W, to_mesh(W, name, g, M, proto=False), s, (x, y, z), a)
    parts = [(stage_a, .62, .36, -.255, .525, .0020), (stage_b, .56, .32, .27, .41, .0024), (stage_c, .50, .28, .68, .48, .0030), (stage_d, .43, .26, 1.16, .46, .0036)]
    for i, (fn, w, d, z, h, s) in enumerate(parts): put(f'stage{i}', fn(w / s, d / s, h / s, P), s, 0, TOWER_Y, z)
    put('roof', roof_stage(.45 / .004, .28 / .004, .52 / .004), .004, 0, TOWER_Y, 1.625)
    for sx in (-1, 1):      # corner stair turrets, one run per stage so they step in with it
        for (w, d, z, h, s, r, cap) in ((.62, .36, -.255, .57, .0020, .030, None), (.62, .36, .315, .11, .0020, .026, 'cone'), (.56, .32, .27, .48, .0024, .026, None), (.56, .32, .75, .12, .0024, .024, 'cone'), (.50, .28, .68, .54, .0030, .025, None), (.50, .28, 1.22, .13, .0030, .024, 'cone'), (.43, .26, 1.16, .52, .0036, .025, None), (.43, .26, 1.68, .12, .0036, .026, 'cone')): put('turret', turret(r / s, h / s, max(2, int(h / r / 3)), 7, cap), s, sx * w / 2, TOWER_Y - d / 2, z)
        for g, s, z in flank(100 + 20 * (sx > 0), 'cone'): put('flank', g, s, sx * .49, .51, z, .13 * sx)
        for z in (.275, 1.0): put('skybridge', sky_bridge(P), .0021, sx * .345, .53, z, 0.0)
def _obj(W, ob, s, p, a=0.0): ob.scale = (s,) * 3; ob.location = p; ob.rotation_euler = (0, 0, a); return ob
