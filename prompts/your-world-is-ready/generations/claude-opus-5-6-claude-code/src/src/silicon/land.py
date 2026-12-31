"""The surface of the big chip as geometry: districts of parts, at any size. Only numpy.

    P = land.Box()                          collects boxes, tracks, cans
    land.fill(P, rect, s, rng, hole)        fills a rectangle with districts, s = size of a typical part, hole = rectangle that stays free
Materials (numbers): see MAT."""
import numpy as np

from silicon import kit

MAT = ["mask", "copper", "gold", "tin", "epoxy", "ceramic", "beige", "sheen", "print", "plastic", "dull"]
MASK, COPPER, GOLD, TIN, EPOXY, CERAMIC, BEIGE, SHEEN, PRINT, PLASTIC, DULL = range(11)


class Box:
    def __init__(self):
        self.b, self.pile = [], kit.Pile()

    def add(self, cx, cy, z0, sx, sy, h, mat, bev=None, rnd=None, rng=None, tap=0.0):
        a = np.broadcast_arrays(*(np.asarray(x, float) for x in (cx, cy, z0, sx, sy, h, mat)))
        a = np.stack([x.ravel() for x in a], -1)
        n = len(a)
        if n == 0:
            return
        be = np.broadcast_to(np.minimum(np.minimum(a[:, 3], a[:, 4]) * .08, a[:, 5] * .25) if bev is None else bev, n)
        r = np.broadcast_to((rng.random(n) if rng is not None else .5) if rnd is None else rnd, n)
        self.b.append(np.c_[a, be, r, np.broadcast_to(tap, n)])

    def track(self, p, w, h, mat, rnd=.5, z=0.0):
        v, q = kit.ribbon(p, w, z, h, min(h * .4, w * .2))
        self.pile.add(v, q, mat, rnd)

    def bus(self, p, n, pitch, w, h, mat, rng, z=0.0):
        """n parallel tracks along p, all bend together"""
        p = np.asarray(p, float)
        d = np.diff(p, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-30
        nr = np.stack([-d[:, 1], d[:, 0]], -1)
        a, b = np.vstack([nr[:1], nr]), np.vstack([nr, nr[-1:]])
        m = a + b
        m /= np.maximum((m * a).sum(1), .2)[:, None]
        for i in range(n):
            o = (i - (n - 1) / 2) * pitch
            self.track(p + m * o, w, h, mat, rng.random(), z)

    def cans(self, cx, cy, r, h, mat, rnd, side=16):
        for x, y, a, b, m, q in zip(*np.broadcast_arrays(cx, cy, r, h, mat, rnd)):
            v, f = kit.loft([(a, a, a, 0), (a, a, a, b * .10), (a * .95, a * .95, a, b * .14), (a, a, a, b * .2), (a, a, a, b - a * .16), (a * .95, a * .95, a, b - a * .04), (a * .86, a * .86, a, b), (a * .80, a * .80, a, b - a * .05)], side // 4 - 1)
            v[:, 0] += x
            v[:, 1] += y
            k = np.full(len(f), int(m))
            self.pile.add(v, f, k, q, True)

    def done(self, name, mats, sc, loc=(0, 0, 0), scale=1.0):
        if self.b:
            a = np.concatenate(self.b)
            v, q = kit.boxes(a[:, 0], a[:, 1], a[:, 2], a[:, 3], a[:, 4], a[:, 5], a[:, 7], None, 0.0)
            self.pile.add(v, q, np.repeat(a[:, 6].astype(int), 9), np.repeat(a[:, 8], 9))
        n = sum(len(q) for q in self.pile.q)
        print(f"{name}: {len(self.b) and len(a)} boxes, {n} faces", flush=True)
        return self.pile.mesh(name, mats, sc, loc, scale)


# ------------------------------------------------------------------ small groups
def smd(P, x, y, L, W, H, turn, kind, rng, z=0.0):
    """capacitors and resistors: body and two metal ends. Arrays"""
    x, y, L, W, H, turn, kind = (np.broadcast_to(q, np.shape(x)).astype(float) for q in (x, y, L, W, H, turn, kind))
    t = turn > .5
    for part, l, o, h, w in (("body", .60, 0, 1.0, .96), ("a", .21, -.395, 1.03, 1.0), ("b", .21, .395, 1.03, 1.0)):
        ll, oo = L * l, L * o
        m = np.where(kind < .5, BEIGE, np.where(kind < .8, EPOXY, CERAMIC)) if part == "body" else TIN
        P.add(x + np.where(t, 0, oo), y + np.where(t, oo, 0), z, np.where(t, W * w, ll), np.where(t, ll, W * w), H * h, m, rng=rng)
    P.add(x, y, z, np.where(t, W * 1.35, L * 1.4), np.where(t, L * 1.4, W * 1.35), H * .10, TIN, rng=rng)


def pins(P, x0, y0, x1, y1, pitch, l, h, rng, mat=TIN, z=0.0):
    """legs all round a body"""
    for a, b, c, vert in ((x0, x1, y0, 0), (x0, x1, y1, 1), (y0, y1, x0, 2), (y0, y1, x1, 3)):
        n = max(int((b - a) / pitch) - 1, 1)
        u = np.linspace(a + pitch, b - pitch, n) if n > 1 else np.array([(a + b) / 2])
        s = -1 if vert in (0, 2) else 1
        for o, ll, hh in ((.35, .7, h), (1.05, .8, h * .22)):
            c1 = c + s * l * o
            if vert < 2:
                P.add(u, c1, z, pitch * .45, ll * l, hh, mat, rng=rng)
            else:
                P.add(c1, u, z, ll * l, pitch * .45, hh, mat, rng=rng)


def squares(P, cx, cy, e, z, h, mat=PRINT, w=.10):
    """the logo: three nested squares"""
    for f in (1.0, .62, .26):
        a, t = e * f, e * w
        P.add([cx, cx, cx - a / 2 + t / 2, cx + a / 2 - t / 2], [cy - a / 2 + t / 2, cy + a / 2 - t / 2, cy, cy], z, [a, a, t, t], [t, t, a - 2 * t, a - 2 * t], h, mat, bev=0, rnd=.5)


# ------------------------------------------------------------------ districts: r = (x0, y0, x1, y1), s = size of a part
def package(P, r, s, rng):
    x0, y0, x1, y1 = r
    w, h = x1 - x0, y1 - y0
    m = min(w, h) * rng.uniform(.10, .16)
    a = (x0 + m, y0 + m, x1 - m, y1 - m)
    H = s * rng.uniform(1.1, 2.2)
    cer = rng.random() < .45
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    bw, bh = a[2] - a[0], a[3] - a[1]
    pins(P, *a, s * rng.uniform(.45, .7), min(m * .5, s * 1.3), H * .45, rng, GOLD if cer else TIN)
    P.add(cx, cy, s * .12, bw, bh, H, CERAMIC if cer else EPOXY, bev=s * .10, rng=rng)
    top = s * .12 + H
    if cer:
        P.add(cx, cy, top - s * .01, bw * .74, bh * .74, s * .05, GOLD, bev=s * .02, rng=rng)
        P.add(cx, cy, top + s * .03, bw * .68, bh * .68, s * .14, TIN, bev=s * .05, rng=rng)
        top += s * .17
    e = min(bw, bh) * .20
    squares(P, cx - bw * .22, cy + bh * .16, e, top, s * .012)
    k = 4
    for i in range(k):
        P.add(cx + bw * .05 * rng.random(), cy - bh * (.06 + .055 * i), top, bw * rng.uniform(.2, .5), bh * .018, s * .012, PRINT, bev=0, rng=rng)
    P.add(a[0] + s * .8, a[3] - s * .8, top, s * .5, s * .5, s * .02, PRINT, bev=0, rng=rng)
    # small capacitors standing round it
    n = int((w + h) / s * .55)
    u = rng.random(n)
    side = rng.integers(0, 4, n)
    o = m * .22
    x = np.where(side == 0, x0 + u * w, np.where(side == 1, x0 + u * w, np.where(side == 2, x0 + o, x1 - o)))
    y = np.where(side == 0, y0 + o, np.where(side == 1, y1 - o, y0 + u * h))
    smd(P, x, y, s * .75, s * .38, s * .3, (side < 2) * 0.0 + (side >= 2) * 1.0, rng.random(n), rng)


def memory(P, r, s, rng):
    x0, y0, x1, y1 = r
    w, h = x1 - x0, y1 - y0
    pw, ph = s * rng.uniform(2.5, 5.5), s * rng.uniform(1.6, 3.2)
    nx, ny = max(1, int(w / pw)), max(1, int(h / ph))
    pw, ph = w / nx, h / ny
    X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * pw, y0 + (np.arange(ny) + .5) * ph)
    X, Y = X.ravel(), Y.ravel()
    keep = rng.random(len(X)) > .03
    X, Y = X[keep], Y[keep]
    g = s * rng.uniform(.28, .5)
    H = s * rng.uniform(.35, .7)
    mat = rng.choice([SHEEN, SHEEN, EPOXY, SHEEN])
    P.add(X, Y, 0, pw - g, ph - g, H, mat, rng=rng, bev=s * .03)
    P.add(X, Y, H, s * .16, ph - g * 1.6, s * .03, COPPER, rng=rng)
    P.add(X, Y - (ph - g) * .5 - g * .1, 0, pw - g * 2, g * .3, H * .5, TIN, rng=rng)
    P.add((x0 + x1) / 2, (y0 + y1) / 2, 0, w, h, s * .05, MASK, bev=0, rng=rng)


def passives(P, r, s, rng):
    x0, y0, x1, y1 = r
    k = s * rng.uniform(.6, 1.1)
    px, py = k * rng.uniform(1.8, 2.6), k * rng.uniform(1.1, 1.7)
    X, Y = np.meshgrid(np.arange(x0 + px / 2, x1 - px / 3, px), np.arange(y0 + py / 2, y1 - py / 3, py))
    row = np.arange(X.shape[0])[:, None] + 0 * X
    X, Y, row = X.ravel(), Y.ravel(), row.ravel().astype(int)
    keep = (rng.random(len(X)) > .16) & (rng.random(row.max() + 1)[row] > .10)
    kind = rng.random(row.max() + 1)[row]
    kind = np.where(rng.random(len(X)) < .1, rng.random(len(X)), kind)
    X, Y = X + rng.normal(size=len(X)) * k * .04, Y + rng.normal(size=len(X)) * k * .04
    smd(P, X[keep], Y[keep], k, k * .5, k * (.30 + .25 * kind[keep]), 0, kind[keep], rng)


def town(P, r, s, rng):
    """lots with houses: connectors, small parts, shields"""
    todo, done = [r], []
    while todo:
        x0, y0, x1, y1 = todo.pop()
        w, h = x1 - x0, y1 - y0
        big = max(w, h)
        if big < s * 1.0 or (big < s * 4 and rng.random() < .30):
            done.append((x0, y0, x1, y1))
            continue
        f = rng.uniform(.3, .7)
        g = s * (.10 if big < s * 6 else .30)
        if w > h:
            m = x0 + w * f
            todo += [(x0, y0, m - g, y1), (m + g, y0, x1, y1)]
        else:
            m = y0 + h * f
            todo += [(x0, y0, x1, m - g), (x0, m + g, x1, y1)]
    a = np.array(done)
    w, h = a[:, 2] - a[:, 0], a[:, 3] - a[:, 1]
    ok = (w > s * .15) & (h > s * .15)
    a, w, h = a[ok], w[ok], h[ok]
    n = len(a)
    cx, cy = (a[:, 0] + a[:, 2]) / 2, (a[:, 1] + a[:, 3]) / 2
    H = np.minimum(s * .35 * np.exp(rng.normal(size=n) * .75), np.minimum(w, h) * 1.8)
    mat = rng.choice([EPOXY, PLASTIC, CERAMIC, TIN, BEIGE, SHEEN, COPPER], n, p=[.30, .20, .10, .14, .10, .10, .06])
    P.add(cx, cy, 0, w, h, H, mat, rng=rng, bev=s * .025)
    # smaller things on the roofs
    i = np.where(np.minimum(w, h) > s * .6)[0]
    for _ in range(3):
        j = i[rng.random(len(i)) < .7]
        ww, hh = w[j] * rng.uniform(.1, .45, len(j)), h[j] * rng.uniform(.1, .45, len(j))
        P.add(cx[j] + (rng.random(len(j)) - .5) * (w[j] - ww) * .9, cy[j] + (rng.random(len(j)) - .5) * (h[j] - hh) * .9, H[j], ww, hh, s * .12 * rng.random(len(j)) + s * .02, rng.choice([TIN, EPOXY, GOLD, PRINT], len(j)), rng=rng)


def pour(P, r, s, rng):
    """a plain of bare copper with slots and rows of holes"""
    x0, y0, x1, y1 = r
    w, h = x1 - x0, y1 - y0
    n = max(1, int(round(w / (s * rng.uniform(4, 9)))))
    e = np.sort(np.r_[0, 1, rng.random(n - 1)]) if n > 1 else np.array([0, 1])
    g = s * .22
    for a, b in zip(e[:-1], e[1:]):
        if (b - a) * w < 3 * g:
            continue
        m = rng.integers(1, 4)
        f = np.sort(np.r_[0, 1, rng.random(m - 1)])
        for c, d in zip(f[:-1], f[1:]):
            if (d - c) * h > 3 * g:
                P.add(x0 + (a + b) / 2 * w, y0 + (c + d) / 2 * h, 0, (b - a) * w - g, (d - c) * h - g, s * .10, rng.choice([COPPER, COPPER, COPPER, TIN]), rng=rng, bev=s * .03)
    k = int(w * h / (s * s) * .02)
    x, y = rng.uniform(x0 + s, x1 - s, k), rng.uniform(y0 + s, y1 - s, k)
    P.add(x, y, s * .10, s * rng.uniform(.4, 1.6, k), s * rng.uniform(.4, 1.2, k), s * rng.uniform(.1, .6, k), rng.choice([EPOXY, TIN, CERAMIC, BEIGE], k), rng=rng)


def lines(P, r, s, rng):
    """a bundle of tracks that crosses the district with one or two bends"""
    x0, y0, x1, y1 = r
    w, h = x1 - x0, y1 - y0
    pitch = s * rng.uniform(.30, .75)
    flip = h > w
    if flip:
        x0, y0, x1, y1, w, h = y0, x0, y1, x1, h, w
    n = max(2, int(h / pitch * .5))
    o = h - n * pitch
    a = x0 + w * rng.uniform(.2, .5)
    d = rng.choice([-1, 1])
    y = y0 + n * pitch / 2 + (o if d < 0 else 0)
    k = min(o, w * .4)
    p = np.array([[x0, y], [a, y], [a + k, y + d * k], [x1, y + d * k]])
    mat = rng.choice([COPPER, COPPER, MASK])
    P.bus(p[:, ::-1] if flip else p, n, pitch, pitch * rng.uniform(.4, .62), s * .09, mat, rng)
    for (tx0, ty0, tx1, ty1) in ((a + k * 1.2, y0, x1, y0 + o * .8) if d > 0 else (a + k * 1.2, y1 - o * .8, x1, y1), (x0, y1 - o * .8, a, y1) if d > 0 else (x0, y0, a, y0 + o * .8)):
        if tx1 - tx0 > 2 * s and ty1 - ty0 > 2 * s:
            q = (ty0, tx0, ty1, tx1) if flip else (tx0, ty0, tx1, ty1)
            (passives if rng.random() < .5 else town)(P, q, s * .8, rng)


def fingers(P, r, s, rng):
    x0, y0, x1, y1 = r
    w, h = x1 - x0, y1 - y0
    p = s * rng.uniform(.5, 1.0)
    if w > h:
        u = np.arange(x0 + p / 2, x1, p)
        P.add(u, (y0 + y1) / 2, 0, p * .62, h * .8, s * .09, GOLD, rng=rng)
        P.add((x0 + x1) / 2, y1 - h * .12, 0, w, h * .2, s * .8, PLASTIC, rng=rng)
    else:
        u = np.arange(y0 + p / 2, y1, p)
        P.add((x0 + x1) / 2, u, 0, w * .8, p * .62, s * .09, GOLD, rng=rng)
        P.add(x1 - w * .12, (y0 + y1) / 2, 0, w * .2, h, s * .8, PLASTIC, rng=rng)


def coil(P, r, s, rng):
    x0, y0, x1, y1 = r
    e = min(x1 - x0, y1 - y0) * .84
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    n = 5
    t = e * .045
    p = []
    a = e / 2
    st = e * .5 / (n + .8)
    for i in range(n):
        b = a - st
        p += [(cx - a + (st if i else 0), cy - a), (cx + a, cy - a), (cx + a, cy + a), (cx - b, cy + a)]
        p[-1] = (cx - a + st, cy + a)
        if i == 0:
            p[0] = (cx - a, cy - a)
        a = b
        p[-1] = (cx - a - 0 * st, cy + a + st)
    q = [(cx - e / 2, cy - e / 2)]
    a = e / 2
    for i in range(n):
        q += [(cx + a, cy - a), (cx + a, cy + a), (cx - a + st, cy + a), (cx - a + st, cy - a + st)]
        a -= st
    P.track(np.array(q), t * 1.4, s * .3, COPPER, rng.random())


def cans(P, r, s, rng):
    x0, y0, x1, y1 = r
    d = s * rng.uniform(1.6, 3.2)
    X, Y = np.meshgrid(np.arange(x0 + d * .6, x1 - d * .4, d * 1.2), np.arange(y0 + d * .6, y1 - d * .4, d * 1.2))
    X, Y = X.ravel(), Y.ravel()
    k = rng.random(len(X)) > .12
    X, Y = X[k], Y[k]
    n = len(X)
    P.add(X, Y, 0, d * 1.02, d * 1.02, s * .2, EPOXY, rng=rng)
    P.cans(X, Y, np.full(n, d * .46), np.full(n, d * .8) * rng.uniform(.95, 1.05, n), TIN, rng.random(n), 20)


def plate(P, r, s, rng):
    """a bare piece of silicon in a ceramic bed, with pads and wires"""
    x0, y0, x1, y1 = r
    w, h = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    P.add(cx, cy, 0, w * .94, h * .94, s * .55, CERAMIC, bev=s * .1, rng=rng)
    P.add(cx, cy, s * .55, w * .72, h * .72, s * .03, GOLD, rng=rng)
    P.add(cx, cy, s * .58, w * .66, h * .66, s * .35, SHEEN, rng=rng, bev=s * .02)


WHITE = (-.0144, .0041)                 # a point on the largest plain of LAND_B: from 27.3 to 27.7 s it lies at the left edge and threw the sun into the lens as one white area


def lanes(P, n0, r, s):
    """the same plain, but cut into lanes with holes, contacts and print, in dull copper. Only this one; dice of its own, so that everything else stays where it is"""
    rng = np.random.default_rng(2750)
    x0, y0, x1, y1 = r
    del P.b[n0:-1]                                                    # the sheets go, the small parts on them stay
    g, top, x, k = s * .36, s * .10, x0, 0
    while x < x1 - s * 1.2:
        k += 1
        if k % 4 == 0:                                                # a street of paint with thin tracks
            for i in range(3):
                P.add(x + s * (.35 + .42 * i), (y0 + y1) / 2, 0, s * .17, (y1 - y0) * rng.uniform(.80, .98), s * .07, DULL, rng=rng)
            x += s * 1.55
            continue
        w = min(s * rng.uniform(1.9, 4.1), x1 - x)
        if x1 - x - w < s * 1.6:
            w = x1 - x
        c = x + w / 2
        e = np.sort(np.r_[0, rng.uniform(.12, .88, rng.integers(1, 4)), 1])
        for a, b in zip(e[:-1], e[1:]):
            l = (b - a) * (y1 - y0)
            if l < 3 * g:
                continue
            m = y0 + (a + b) / 2 * (y1 - y0)
            P.add(c, m, 0, w - g, l - g, top, DULL, rng=rng, bev=s * .03)
            lo, hi = m - l / 2 + g * 1.6, m + l / 2 - g * 1.6
            what, free = rng.random(), []                             # free: stretches without holes
            if what > .45 and w > 2.2 * s and l > 6 * s:              # two rows of contacts with print round them, parts on some
                p = s * .80
                n = min(int(rng.integers(3, 7)), int((hi - lo) / p) - 2)
                y = rng.uniform(lo + p, hi - n * p)
                for i in range(n):
                    if rng.random() < .55:
                        smd(P, np.array([c]), np.array([y + i * p]), s * 1.05, s * .46, s * .34, np.array([0.0]), rng.random(1), rng, top)
                    else:
                        P.add(c + np.array([-.42, .42]) * s, y + i * p, top, s * .40, s * .46, s * .03, GOLD, rng=rng)
                a0, b0, t = y - p * .75, y + (n - .25) * p, s * .10
                for sx, sy, wx, wy in ((-.88, None, t, b0 - a0), (.88, None, t, b0 - a0), (0, a0, s * 1.76 + t, t), (0, b0, s * 1.76 + t, t)):
                    P.add(c + sx * s, (a0 + b0) / 2 if sy is None else sy, top, wx, wy, s * .012, PRINT, rng=rng)
                free.append((a0 - s * .4, b0 + s * .4))
            elif w > 2.2 * s and l > 4 * s:                           # a short line of print
                y, m = rng.uniform(lo + s, hi - s), int(rng.integers(3, 6))
                for i in range(m):
                    P.add(c + (i - (m - 1) / 2) * s * .32, y, top, s * .20, s * rng.uniform(.25, .42), s * .012, PRINT, rng=rng)
                free.append((y - s * .5, y + s * .5))
            if what < .62 and l > 5 * s:                              # rows of holes along the rims
                for side in ((-1, 1) if w > 2.6 * s else (rng.choice([-1, 1]),)):
                    y = np.arange(lo, hi, s * .95)
                    y = y[rng.random(len(y)) < .90]
                    for u, v in free:
                        y = y[(y < u) | (y > v)]
                    q = c + side * (w / 2 - g / 2 - s * .36)
                    P.cans(np.full(len(y), q), y, s * .25, s * .035 + top, TIN, .3, 12)
                    P.cans(np.full(len(y), q), y, s * .13, s * .045 + top, EPOXY, .1, 12)
        x += w


def bare(P, r, s, rng):
    x0, y0, x1, y1 = r
    k = int((x1 - x0) * (y1 - y0) / (s * s) * .035) + 1
    x, y = rng.uniform(x0 + s, x1 - s, k), rng.uniform(y0 + s, y1 - s, k)
    smd(P, x, y, s * .8, s * .4, s * .3, rng.random(k) < .5, rng.random(k), rng)


KIND = [(package, .20), (memory, .17), (passives, .10), (town, .15), (pour, .12), (lines, .12), (fingers, .03), (coil, .025), (cans, .03), (plate, .035), (bare, .02)]


def fill(P, rect, s, rng, hole=None, leaf=(9, 30), street=(.9, 2.6), rivers=True, keep=()):
    """guillotine cuts; the cuts are avenues, the wide ones carry copper rivers"""
    todo = [(*rect, 0)]
    fn, pr = [k[0] for k in KIND], np.array([k[1] for k in KIND])
    if hole:
        hx0, hy0, hx1, hy1 = hole
        g = s * 1.2
        x0, y0, x1, y1 = rect
        todo = [(x0, y0, x1, hy0 - g, 1), (x0, hy1 + g, x1, y1, 1), (x0, hy0 - g, hx0 - g, hy1 + g, 1), (hx1 + g, hy0 - g, x1, hy1 + g, 1)]
    count = {}
    while todo:
        x0, y0, x1, y1, d = todo.pop()
        w, h = x1 - x0, y1 - y0
        if min(w, h) < 2.2 * s:
            continue
        big = max(w, h)
        if big < leaf[0] * s * 1.3 or (big < leaf[1] * s and min(w, h) > leaf[0] * s * .5 and rng.random() < (.34 if big < 30 * s else .20) and big / min(w, h) < 2.6):
            f = rng.choice(len(fn), p=pr / pr.sum())
            if fn[f] in (package, plate, coil) and big / min(w, h) > 1.9:
                f = 1
            if fn[f] is lines and big < 16 * s:
                f = 1
            if big > 34 * s and fn[f] in (package, plate, coil, cans, fingers):
                f = int(rng.choice([1, 2, 3, 4, 5, 3, 5]))
            q = s * .3
            r = (x0 + q, y0 + q, x1 - q, y1 - q)
            n0 = len(P.b)
            size = s * (rng.uniform(.7, 1.0) if big > 20 * s else 1)
            if fn[f] is lines and big > 34 * s:                       # one bundle so large looks like a letter: smaller fields instead. The dice roll as before, so the rest of the land stays
                lines(Box(), r, size, rng)
                own = np.random.default_rng(int(abs(x0 * 7919 + y0 * 104729) * 1e6) % (1 << 31))
                fill(P, r, size * .8, own, None, (9, 22), (.9, 1.8), True)
            else:
                fn[f](P, r, size, rng)
                if fn[f] is pour and r[0] < WHITE[0] < r[2] and r[1] < WHITE[1] < r[3] and .00015 < size < .0004:
                    lanes(P, n0, r, size)
            if rng.random() < .30:                                    # a plateau: everything stands higher
                up = s * rng.uniform(.25, .9)
                for a in P.b[n0:]:
                    a[:, 2] += up
                P.add((x0 + x1) / 2, (y0 + y1) / 2, 0, x1 - x0 - q, y1 - y0 - q, up, rng.choice([MASK, CERAMIC, EPOXY, MASK]), rng=rng)
            count[fn[f].__name__] = count.get(fn[f].__name__, 0) + 1
            continue
        f = rng.uniform(.32, .68)
        g = s * rng.uniform(*street) * (3.2 if d < 4 else 1.7 if d < 6 else 1) / 2
        vert = w > h
        if vert:
            m = x0 + w * f
            todo += [(x0, y0, m - g, y1, d + 1), (m + g, y0, x1, y1, d + 1)]
            line = np.array([[m, y0], [m, y1]])
        else:
            m = y0 + h * f
            todo += [(x0, y0, x1, m - g, d + 1), (x0, m + g, x1, y1, d + 1)]
            line = np.array([[x0, m], [x1, m]])
        if rivers and rng.random() < .85:
            n = int(rng.choice([1, 1, 2, 3, 5]))
            pt = 2 * g * .84 / n
            P.bus(line, n, pt, pt * (.80 if n < 3 else .6), s * .075, rng.choice([COPPER, COPPER, COPPER, TIN]), rng)
    return count
