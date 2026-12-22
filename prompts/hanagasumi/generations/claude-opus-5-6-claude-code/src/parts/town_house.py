"""Town: whole buildings. House frame: +x is the street front, y runs along the front, z = 0 is the ground. Walls are built here, roofs and fittings are copies of the small models."""
from town_protos import *
STYLES = ['mushiko', 'sudare', 'gable', 'kura', 'inn', 'bath', 'deck', 'tall', 'udatsu', 'vent', 'hip', 'cross', 'shingle']
P_WHITE, P_CREAM, P_OCHRE, P_MUD, P_BLACK = c3('dcd6ca'), c3('cbc0ad'), c3('a89a84'), c3('8f8272'), c3('4e4b49')
class Cloth:
    """All hanging cloth in one mesh that moves with the breeze."""
    def __init__(s): s.m = MB(5); s.N, s.w, s.ph = [], [], []; s.rg = np.random.default_rng(77)
    def add(s, fr, G, nrm, w, col, uv, ex=0, ph=None):
        """fr = (yaw, at); G grid of points in that frame; nrm direction of swing; w weight per point."""
        G = np.asarray(G, float); a, b = G.shape[:2]; s.m.frame(*fr); s.m.sheet(G, CLOTH, col, np.stack([uv[0], uv[1], np.zeros((a, b)) if len(uv) < 3 else uv[2]], -1).reshape(-1, 3), ex); s.N.append(np.repeat((rot(fr[0]) @ np.asarray(nrm, float))[None], a * b, 0)); s.w.append(np.broadcast_to(w, (a, b)).ravel()); s.ph.append((s.rg.uniform(0, 6.28) if ph is None else 0) + (np.zeros((a, b)) if ph is None else ph).ravel())
    def hang(s, fr, x, ya, yb, z, l, col, ex=0, lvl=0, split=None, amp=.05, crest=None):
        """Curtain across y at x, top at z, l long, split into panels."""
        n = split or max(1, round((yb - ya) / .36)); pw = (yb - ya) / n; nu, nv = ((9, 11), (4, 5), (2, 3))[min(lvl, 2)]; c = (ya + yb) / 2; cz = z - l * .5
        for i in range(n):
            e = .006; u, v = np.meshgrid(np.linspace(ya + i * pw + e, ya + (i + 1) * pw - e, nu), np.linspace(0, 1, nv)); p = s.rg.uniform(0, 6.28); f = .016 * np.sin(u * 21 + p) * (.25 + v) + v * v * s.rg.uniform(-.01, .05); G = np.stack([x + f, u + .012 * v * np.sin(p), z - l * v * (1 - .01 * np.sin(p * 3))], -1); cu = u - (c if crest is None else round((u.mean() - c) / crest) * crest + c)
            s.add(fr, G, (1, 0, 0), amp * v ** 1.4 * l, np.asarray(col) * s.rg.uniform(.94, 1.06), (cu, G[..., 2] - cz), ex, p * .35 + u * 1.3 - v * 1.2)
    def flag(s, fr, p, dirn, l, wid, col, ex=0, lvl=0, amp=.10):
        """Tall banner tied along its left side to a pole at p (top of the cloth); dirn = direction it flies, in the frame."""
        nu, nv = ((9, 44), (4, 23), (3, 12))[min(lvl, 2)]; u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); d = np.array([math.cos(dirn), math.sin(dirn), 0]); q = np.array([-d[1], d[0], 0]); h = s.rg.uniform(0, 6.28); b = (.05 * np.sin(u * 3.2 + v * 5 + h) + .022 * np.sin(u * 9 + v * 13 + 2 * h)) * u ** .7; G = np.asarray(p, float) + u[..., None] * wid * d + b[..., None] * q; G[..., 2] -= v * l + .03 * u * u; vz = l * v - .40; bd = ((v > .80) & (v < .87)) | (v > .905) & (v < .93); s.add(fr, G, q, amp * u ** .8 * (1 + .5 * v), col, ((u - .5) * wid * .8, -vz * .8, bd * 1000.0), ex, u * 2.4 + v * 3.1 + h)
    def done(s, W):
        if not s.N: return
        s.ob = s.m.obj(W, 'cloth'); N, w, ph = np.concatenate(s.N), np.concatenate(s.w), np.concatenate(s.ph); V = np.concatenate([p[0] for p in s.m.P]); sd = np.cross(N, (0, 0, 1.0))
        def move(fr):
            t = fr['t']; a = .5 * np.sin(1.7 * t + ph) + .28 * np.sin(2.9 * t + 1.9 * ph + 1.3) + .12 * np.sin(5.3 * t + 3.1 * ph) + .25 * math.sin(.55 * t); b = .22 * np.sin(1.3 * t + 1.4 * ph); Q = V + N * (a * w)[:, None] + sd * (b * w)[:, None]; s.ob.data.vertices.foreach_set('co', Q.astype('f4').ravel()); s.ob.data.update()
        W.tick.append(move)

# the fronts the street shot walks past: wood colour and brightness picked by hand
SHOW = {131: (1, .85), 130: (3, .85), 129: (2, .75), 128: (1, .8), 127: (7, .6)}
class House:
    def __init__(h, S, i, x, y, z, yaw, w, d, kind, seed, lvl):
        h.S, h.i, h.w, h.d, h.kind, h.lvl, h.rg = S, i, w, d, kind, lvl, np.random.default_rng(seed); h.m = S.near if lvl == 0 else S.far; h.fr = (yaw, np.array([x, y, z])); h.m.frame(*h.fr); h.P = S.P; h.P.frame(*h.fr); h.cl = S.cloth; rg = h.rg; h.x0, h.x1 = -d / 2, d / 2; h.dep = -1.4 if kind < 2 else -2.6
        k = rg.choice([1, 1, 2, 2, 3, 4, 6, 7]); f = rg.uniform(.42, .85); h.show = 0.0; k, f = SHOW.get(i, (k, f)); h.show = .85 if i in SHOW else 0.0; h.wt = k + f; h.wc = np.array(WOODS[k]) * (.5 + f); k2 = rg.choice([k, k, 1, 6, 2]); h.lt = k2 + rg.uniform(.3, .75); h.rt = rg.choice([0, 0, 0, 0, 1, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6, 6]) + rg.uniform(.12, .95); h.lod = 'fmc'[min(lvl, 2)]
    # ---- short names
    def wood(h, *b, k=1.0): h.m.box(*b, WOOD, h.wc * k)
    def pan(h, name, x, ya, yb, za, zb, t=None, rz=0.0):
        """Fit a wall panel between ya..yb (or, for a side wall with rz = +-90 degrees, x is the y of the wall and ya..yb run along x)."""
        c = (ya + yb) / 2; h.P(name, (x, c, za) if rz == 0 else (c, x, za) if abs(abs(rz) - math.pi / 2) < .1 else (x, c, za), rz, sc=(1, yb - ya, zb - za), tint=h.lt if t is None else t)
    def lamp(h, name, p): h.P(name, p, h.rg.uniform(-.4, .4), sc=h.rg.uniform(.9, 1.08), group='swing')
    # ---- roofs
    def slope(h, o, yaw, wid, run, pitch, lim=None, kind='tile', sag=0.0, under=True, raft=True, ends=(1, 1), t=None):
        """One roof plane: o = middle of the eave line, yaw = the way down, wid along the eave, run = level depth. lim(offsets) = level depth per column, for hips."""
        o = np.asarray(o, float); R = rot(yaw, pitch); al = np.array([-math.sin(yaw), math.cos(yaw), 0]); cs = math.cos(pitch); ln = run / cs; m, P, rg = h.m, h.P, h.rg; t = h.rt if t is None else t
        if kind == 'tile':
            nc = max(1, round(wid / TW)); sy = wid / (nc * TW); off = (np.arange(nc) + .5) * wid / nc - wid / 2; le = np.full(nc, ln) if lim is None else np.maximum(lim(off), .1) / cs; n = np.maximum(np.round(le / TC), 1).astype(int); sx = le / (n * TC); sx = np.where(lim is None, sx, np.where(n < 3, 1, sx)); nv = {'f': 5, 'm': 3, 'c': 2}[h.lod]; pos = o + off[:, None] * al; pos[:, 2] += rg.normal(0, .0025, nc) - sag * (1 - (2 * off / wid) ** 2) + .012 * L.noise(off * .7 + h.i, off * 0)
            P([f'tile:{a}:{b}:{h.lod}' for a, b in zip(n, rg.integers(0, nv, nc))], pos, yaw, pitch, sc=np.c_[sx, np.full(nc, sy), np.ones(nc)], tint=t)
            if lim is None:
                n0 = round(ln / TC)
                for sd, on in ((1, ends[0]), (-1, ends[1])):
                    if on: P(f'verge:{n0}:{h.lod}', o + al * sd * (wid / 2 - .02), yaw, pitch, sc=(ln / (n0 * TC), sd, 1), tint=t); m.raw(o + R @ np.array([-ln / 2, sd * (wid / 2 - .035), -.13]), (ln / 2, .02, .085), WOOD, h.wc * .9, R=R)
        else:
            na, nb = max(1, round(wid)), max(1, round(ln)); I, J = np.meshgrid(np.arange(na), np.arange(nb), indexing='ij'); I, J = I.ravel(), J.ravel(); q = np.c_[-J * ln / nb, (I + .5) * wid / na - wid / 2, np.zeros(len(I))] @ R.T + o; P([f'shing:{v}' for v in rg.integers(0, 4, len(I))], q, yaw, pitch, sc=(ln / nb, wid / na, 1), tint=t)
            for s_ in np.linspace(.35, ln - .5, max(2, round(ln / 1.05))):
                m.raw(o + R @ np.array([-s_, 0, .065]), (.022, wid / 2, .018), WOOD, c3('8a7d6d'), R=R); ns = int(wid / .62); q = np.c_[np.full(ns, -s_ - .06) + rg.normal(0, .03, ns), np.linspace(-wid / 2 + .25, wid / 2 - .25, ns) + rg.normal(0, .07, ns), np.full(ns, .045)] @ R.T + o; P([f'pebble:{v}' for v in rg.integers(0, 4, ns)], q, rg.uniform(0, 6.28, ns), sc=rg.uniform(.75, 1.25, ns)[:, None])
            for sd in (-1, 1): m.raw(o + R @ np.array([-ln / 2, sd * (wid / 2 - .02), -.05]), (ln / 2, .02, .1), WOOD, h.wc, R=R)
        if under:
            if lim is None: m.raw(o + R @ np.array([-ln / 2, 0, -.022]), (ln / 2, wid / 2 - .015, .010), WOOD, h.wc * .55, R=R, bv=0)
            else: g = float(np.max(lim(np.zeros(1)))); a = wid / 2 - .02; b = max(a - g, 0) if abs(float(lim(np.array([wid / 2]))[0])) < .05 else a; tz = math.tan(pitch); f = lambda u, r: o + al * u - np.array([math.cos(yaw), math.sin(yaw), 0]) * r + (0, 0, r * tz - .02); m.add([f(-a, .02), f(a, .02), f(b, g), f(-b, g)], [(0, 1, 2, 3)], None, WOOD, h.wc * .55, smooth=False)
        if raft and h.lvl < 2: nr = max(1, round(wid)); u = (np.arange(nr) + .5) * wid / nr - wid / 2; rl = np.full(nr, min(run, 1.25)) if lim is None else np.clip(np.minimum(np.minimum(lim(u - .5 * wid / nr), lim(u + .5 * wid / nr)) - .06, 1.25), .1, None); P('rafters', (o + u[:, None] * al) + (0, 0, -.012), yaw, pitch, sc=np.c_[rl / cs, np.full(nr, wid / nr), np.ones(nr)], tint=h.wt)
    def rline(h, a, b, v=1, t=None, sc=1.0, caps=(1, 1)):
        a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; l = np.linalg.norm(d); n = max(1, round(l)); rz = math.atan2(d[1], d[0]) - math.pi / 2; rx = math.asin(d[2] / l); t = h.rt if t is None else t; h.P(f'ridge:{v}', a + d * ((np.arange(n) + .5) / n)[:, None], rz, 0, rx, sc=(sc, l / n, sc), tint=t)
        for p, on, s_ in ((a, caps[0], -1), (b, caps[1], 1)):
            if on: h.P(f'oni:{h.i % 2}', p + d / l * s_ * .02 + (0, 0, .0), rz + math.pi / 2 * (1 if s_ > 0 else -1), sc=(1, .72 * sc + .1 * v, (.62 + .1 * v) * sc), tint=t)
    def side_roof(h, ze, pitch, ov=.85, ovb=.6, xr=0.0, sd=.14, v=2, kind='tile', wid=None, yc=0.0):
        """Ridge along the street. Returns the height of the underside as a function of x."""
        W_ = (h.w if wid is None else wid) + 2 * sd; tp = math.tan(pitch); rf = h.x1 + ov - xr; rb = xr - h.x0 + ovb; zr = ze + rf * tp; sag = h.rg.uniform(.0, .06); h.zr, h.xr = zr, xr
        h.slope((h.x1 + ov, yc, ze), 0, W_, rf, pitch, kind=kind, sag=sag); h.slope((h.x0 - ovb, yc, zr - rb * tp), math.pi, W_, rb, pitch, kind=kind, sag=sag)
        if kind == 'tile':
            n = max(3, round(W_)); y = np.linspace(-W_ / 2 + .05, W_ / 2 - .05, n + 1); z = zr - sag * (1 - (2 * y / W_) ** 2) + .015
            for i in range(n): h.rline((xr, yc + y[i], z[i]), (xr, yc + y[i + 1], z[i + 1]), v, caps=(i == 0, i == n - 1))
        else: h.m.box(xr - .16, xr + .16, yc - W_ / 2, yc + W_ / 2, zr + .02, zr + .07, SHINGLE, c3('8d857a')); h.m.tube([(xr - .12, yc - W_ / 2, zr + .1), (xr - .12, yc + W_ / 2, zr + .1)], .04, BAMBOO, BAMD, 7); h.m.tube([(xr + .12, yc - W_ / 2, zr + .1), (xr + .12, yc + W_ / 2, zr + .1)], .04, BAMBOO, BAMD, 7)
        return lambda x: np.where(np.asarray(x) > xr, ze + (h.x1 + ov - x) * tp, zr - (xr - x) * tp) - .04
    def gable_roof(h, ze, pitch, ovf=.8, ovb=.4, sd=.18, v=3, x0=None, x1=None, wid=None, yc=0.0, cap=(1, 1)):
        """Gable end to the street."""
        W_ = h.w if wid is None else wid; a, b = (h.x0 if x0 is None else x0) - ovb, (h.x1 if x1 is None else x1) + ovf; run = W_ / 2 + sd; tp = math.tan(pitch); zr = ze + run * tp; h.zr = zr
        for s_ in (1, -1): h.slope(((a + b) / 2, yc + s_ * run, ze), s_ * math.pi / 2, b - a, run, pitch)
        h.rline((a + .05, yc, zr + .015), (b - .05, yc, zr + .015), v, caps=cap); return lambda y: zr - np.abs(np.asarray(y) - yc) * tp - .04
    def hip_roof(h, ze, pitch, ov=.8, g=2.0, v=2, x0=None, x1=None, wid=None, yc=0.0):
        """Hip-and-gable roof, ridge along y."""
        a, b = (h.x0 if x0 is None else x0) - ov, (h.x1 if x1 is None else x1) + ov; W_ = (h.w if wid is None else wid) + 2 * min(ov, .45); D = b - a; run = D / 2; xc = (a + b) / 2; tp = math.tan(pitch); zr = ze + run * tp; g = min(g, W_ / 2 - .8, run - .5); h.zr, h.xr = zr, xc; lf = lambda u: np.where(np.abs(u) > W_ / 2 - g, W_ / 2 - np.abs(u), run); ls = lambda u: np.minimum(g, D / 2 - np.abs(u))
        for s_ in (0, 1): h.slope((b if s_ == 0 else a, yc, ze), s_ * math.pi, W_, run, pitch, lim=lf)
        for s_ in (1, -1):
            h.slope((xc, yc + s_ * W_ / 2, ze), s_ * math.pi / 2, D, g, pitch, lim=ls); y = yc + s_ * (W_ / 2 - g); q = run - g; zg = ze + g * tp; h.m.prism([(-q, zg - .1), (q, zg - .1), (0, zr - .05)], .06, WOOD, h.wc * .8, R=rot(math.pi / 2), at=(xc, y - .03 + s_ * -.12, 0));
            for r_ in (1, -1): h.rline((xc + r_ * (D / 2 - .05), yc + s_ * (W_ / 2 - .05), ze + .06), (xc + r_ * (D / 2 - g), y, zg + .07), 0, sc=.85, caps=(1, 0)); h.rline((xc + r_ * q, y, zg + .06), (xc, y, zr + .03), 0, sc=.7, caps=(0, 0))
        h.rline((xc, yc - W_ / 2 + g - .05, zr + .015), (xc, yc + W_ / 2 - g + .05, zr + .015), v); return ze
    def hisashi(h, z=3.05, run=1.15, pitch=.36, ya=None, yb=None, x=None, kind='tile'):
        """Small lower roof over the front, meeting the wall at height z."""
        ya, yb, x = -h.w / 2 - .06 if ya is None else ya, h.w / 2 + .06 if yb is None else yb, h.x1 if x is None else x; c, wd = (ya + yb) / 2, yb - ya; ze = z - run * math.tan(pitch); h.slope((x + run, c, ze), 0, wd, run, pitch, kind=kind); h.m.box(x - .02, x + .13, ya + .05, yb - .05, z - .02, z + .10, PLASTER, c3('cfc7b8'), bv=0); h.he = ze
        if kind == 'tile' and h.lvl < 2: n = max(1, round(wd)); h.P('ridge:0', np.c_[np.full(n, x + .09), ya + (np.arange(n) + .5) * wd / n, np.full(n, z + .055)], 0, sc=(.62, wd / n, .7), tint=h.rt)
        if h.lvl < 2:
            zk = ze + run * .22 * math.tan(pitch) - .12; h.wood(x + run * .78 - .055, x + run * .78 + .055, ya + .06, yb - .06, zk - .12, zk); n = max(2, round(wd / 1.95)) + 1
            for y in np.linspace(ya + .16, yb - .16, n): h.m.beam((x - .05, y, zk - .10), (x + run * .80, y, zk - .06), .09, .11, WOOD, h.wc); h.m.beam((x, y, zk - .55), (x + run * .55, y, zk - .12), .07, .08, WOOD, h.wc)
        return ze
    # ---- walls
    def base(h, z=.22): h.footing(h.x0 - .05, h.x1 + .05, -h.w / 2 - .04, h.w / 2 + .04, z); h.m.box(h.x0 - .05, h.x1 + .05, -h.w / 2 - .04, h.w / 2 + .04, h.dep, z, STONE, STN)
    def footing(h, x0, x1, y0, y1, z):
        """Fitted stone wall under the floor wherever the ground falls away; also finds how deep the plinth must go."""
        h.dep = -1.4
        if h.low > -.3: return
        R = rot(h.fr[0]); lo = 0.0
        for (ax, ay), (bx, by), rz in (((x1, y0), (x1, y1), 0), ((x0, y0), (x0, y1), math.pi), ((x0, y1), (x1, y1), math.pi / 2), ((x0, y0), (x1, y0), -math.pi / 2)):
            l = math.hypot(bx - ax, by - ay); n = max(1, round(l)); t = (np.arange(n) + .5) / n; p = np.c_[ax + (bx - ax) * t, ay + (by - ay) * t, np.zeros(n)]; q = p @ R.T + h.fr[1]; e = np.array([math.cos(rz), math.sin(rz), 0]) @ R.T; g = np.minimum(gnd(q[:, 0], q[:, 1]), gnd(q[:, 0] + e[0] * .5, q[:, 1] + e[1] * .5)) - h.fr[1][2]; lo = min(lo, float(g.min()))
            if h.lvl == 2 and h.S.W.near(h.fr[1])[0] > 300: continue
            for i in range(n):
                for r in range(min(9, math.ceil(z - g[i] - .1)) if z - g[i] > .5 else 0): h.P(f'swall:{h.rg.integers(4)}', p[i] + (0, 0, z - 1 - r), rz, sc=(1, l / n, 1))
        h.dep = max(-9.0, lo - .5)
    def shell(h, top, z1=3.0, col=P_CREAM, side=None, shop=False, gal=0.0, depth=2.7):
        """Solid walls: ground floor (hollow at the front for a shop) and upper floor up to the roof, whose underside is top(x) for a side roof."""
        m, w2, x0, x1 = h.m, h.w / 2, h.x0, h.x1; col = np.asarray(col); lo = col if side is None else side; xf = x1 - .14; h.xw = xf
        if shop:
            xi = x1 - depth; h.xi = xi; m.box(x0, xi, -w2, w2, .1, z1, PLASTER, lo, bv=0); [m.box(xi, x1 - .02, s * w2 - s * .1, s * w2, .1, z1, PLASTER, lo, bv=0) for s in (-1, 1)]; m.box(xi, x1, -w2, w2, z1 - .28, z1, WOOD, h.wc * .8, bv=0); m.box(xi, x1 - 1.0, -w2 + .1, w2 - .1, .1, .44, WOOD, c3('8a6b4c')); m.box(x1 - 1.0, x1 - .96, -w2 + .1, w2 - .1, .1, .46, WOOD, h.wc)
        else: m.box(x0, xf, -w2, w2, .1, z1, PLASTER, lo, bv=0)
        xu = xf - gal; xs = np.unique(np.r_[x0, xu, h.xr if x0 < getattr(h, 'xr', 0) < xu else xu]); O = [(-x0, z1), (-xu, z1)] + [(-x, float(top(x))) for x in xs[::-1]]; m.prism(O, h.w, PLASTER, col, R=rot(math.pi / 2), at=(0, -w2, 0)); h.xu = xu
        h.sides(top, z1); h.i >= 246 and h.back(top, z1)
    def sides(h, top, z1, low=None):
        """Posts, beams and rain boards on the two side walls."""
        m, w2 = h.m, h.w / 2; n = max(2, round(h.d / 1.95)); X = np.linspace(h.x0 + .06, h.x1 - .16, n + 1); lh = h.rg.choice([1.15, 1.9, 2.7]) if low is None else low; nm = h.rg.choice(['clap', 'board:b', 'board:a'])
        for s in (-1, 1):
            y = s * w2
            for x in X: m.box(x - .055, x + .055, y - .03, y + .03, .2, float(top(x)) - .02 if x != 0 else float(top(.01)), WOOD, h.wc)
            for z in (.22, z1 - .1): m.box(h.x0, h.x1, y - .035, y + .035, z, z + .16, WOOD, h.wc)
            m.box(h.x0, h.x1, y - .03, y + .03, float(min(top(h.x0), top(h.x1))) - .16, float(min(top(h.x0), top(h.x1))) - .02, WOOD, h.wc)
            q = np.linspace(h.x0, h.x1, 61); tq = np.asarray(top(q)) * np.ones(61); lo_, hi_ = float(min(tq[0], tq[-1])), float(tq.max())
            if hi_ - lo_ > .8:                              # framed gable: ties, and a slatted opening under the ridge
                for f in (.36, .70): z = lo_ + (hi_ - lo_) * f; k = q[tq > z + .06]; m.box(k[0], k[-1], y - .034, y + .034, z - .07, z + .05, WOOD, h.wc)
                xr = float(q[tq.argmax()]); zv = lo_ + (hi_ - lo_) * .36 + .05; m.box(xr - .4, xr + .4, y - .02, y + .02, zv, zv + (hi_ - lo_) * .32, DARK, c3('17120f'), bv=0); h.lvl < 2 and h.pan('koshi:c', y + s * .03, xr - .42, xr + .42, zv, zv + (hi_ - lo_) * .32, h.lt, s * math.pi / 2)
            if h.lvl == 0 or lh > 1.0: [h.pan(nm, y + s * .012, a, b, .36, .36 + lh * .92, h.lt, s * math.pi / 2) for a, b in zip(X[:-1], X[1:])]
    def back(h, top, z1):
        """Rear wall: posts, beams, boards and a few windows. Only the lower town shows its back."""
        m, w2, x, rg = h.m, h.w / 2, h.x0, h.rg; zt = float(top(x)) - .02; Y = np.linspace(-w2 + .06, w2 - .06, max(4, round(h.w / 1.9)) + 1); [m.box(x - .03, x + .03, y - .055, y + .055, .2, zt, WOOD, h.wc) for y in Y]; [m.box(x - .035, x + .03, -w2, w2, z, z + .15, WOOD, h.wc) for z in (.22, z1 - .1, zt - .15)]; nm = rg.choice(['clap', 'board:b', 'board:a'])
        for a, b in zip(Y[:-1], Y[1:]):
            q = rg.random(); h.pan(nm, x - .012, a, b, .36, .36 + (1.0 if q < .45 else 2.4), h.lt, math.pi)
            if q < .45: h.pan(f'shoji:{h.lit(.4)}', x - .03, a + .2, b - .2, 1.42, 2.5, None, math.pi)
            if rg.random() < .55 and zt - z1 > 1.0: h.pan(f'shoji:{h.lit(.4)}', x - .03, a + .25, b - .25, z1 + .25, min(zt - .25, z1 + 1.35), None, math.pi); rg.random() < .5 and h.pan('koshi:c', x - .06, a + .22, b - .22, z1 + .22, min(zt - .22, z1 + 1.38), None, math.pi)
    def frame(h, ys, z0, z1, x=None, t=.12):
        """Posts at ys, sill and beam across the front."""
        x = h.x1 if x is None else x; [h.wood(x - t, x, y - t / 2, y + t / 2, z0, z1) for y in ys]; h.wood(x - t * .9, x + .01, -h.w / 2, h.w / 2, z1 - .16, z1); h.wood(x - t * .8, x + .005, -h.w / 2, h.w / 2, z0, z0 + .1)
    def bays(h): n = max(5, round(h.w / .985)); return np.linspace(-h.w / 2 + .06, h.w / 2 - .06, n + 1)
    def lit(h, p=.45): return ('0.75' if h.rg.random() < .5 else '1.05') if h.rg.random() < max(p, h.show) else '0'
    def noren(h, x, ya, yb, z, l, col=None, ex=None, crest=None): c = np.array(CLOTHS[h.rg.choice([1, 1, 2, 3, 3, 5, 6, 8])]) * h.rg.uniform(.85, 1.25) if col is None else np.asarray(col); e = (h.rg.integers(1, 4) if c.max() < .5 else 0) if ex is None else ex; h.cl.hang(h.fr, x, ya, yb, z, l, c, e, h.lvl, crest=crest); h.lvl < 2 and h.m.tube([(x, ya - .08, z + .01), (x, yb + .08, z + .01)], .013, BAMBOO, BAMD, 6)
    def front_closed(h, Y, plan=None):
        """Ground floor of a home: a door, lattice windows, blinds. Y = bay lines."""
        rg, m, n = h.rg, h.m, len(Y) - 1; x = h.x1; z0, zt = .22, 2.2; k = int(rg.choice([0, n - 2, n // 2 - 1])); h.door = (Y[k] + Y[k + 2]) / 2; cuts = [Y[0], Y[-1], Y[k], Y[k + 2]]; h.wood(x - .11, x + .012, -h.w / 2, h.w / 2, zt, zt + .13); i = 0
        while i < n:
            if i == k:
                g = h.lit(.5); op = rg.random() < .35; a, b, c = Y[k], (Y[k] + Y[k + 2]) / 2, Y[k + 2]; m.box(x - .16, x - .13, a, c, .1, zt, DARK, c3('15100d'), bv=0); h.pan(f'door:{g}', x - .05, a + .04, b + .02, .24, zt, h.lt); h.pan(f'door:{g}', x - .09, (b - .02) if not op else (a + .16), (c - .04) if not op else (b + .14), .24, zt, h.lt); i += 2; h.lvl == 0 and h.P('step', (x + .28, h.door, 0), rg.normal(0, .03), sc=(1, 1.0, 1))
                if rg.random() < .75: h.noren(x + .03, a + .08, c - .08, zt - .02, rg.uniform(.55, .95))
                continue
            j = min(i + int(rg.choice([2, 2, 3])), k if i < k else n); j = n if n - j == 1 else j; a, b = Y[i], Y[j]; q = rg.random()
            if q < .42:           # lattice window that stands out from the wall
                p = .30; zb, zc = rg.choice([.24, .55]), zt - .02; v = rg.choice(['a', 'b', 'd', 'a']); h.wood(x, x + p, a + .05, b - .05, zc, zc + .06); h.wood(x, x + p, a + .05, b - .05, zb - .08, zb); m.box(x - .12, x - .02, a, b, .2, zt, PAPER, CREAM, ex=float(h.lit(.4)) * .55, bv=0); ns = max(1, round((b - a - .1) / 1.0)); q_ = np.linspace(a + .05, b - .05, ns + 1); [h.pan(f'koshi:{v}', x + p, c, e, zb, zc) for c, e in zip(q_[:-1], q_[1:])]; [h.pan(f'koshi:{v}', yy, x + .02, x + p, zb, zc, None, s * math.pi / 2) for yy, s in ((a + .05, -1), (b - .05, 1))]; h.wood(x - .02, x + p + .08, a, b, zc + .06, zc + .10, k=.8)
                if zb < .4 and rg.random() < .5 and h.lvl < 2: h.P('inuya', (x + p + .03, (a + b) / 2, 0), 0, sc=(.8, b - a - .1, .8), tint=0)
            elif q < .72:         # lattice flush with the wall
                m.box(x - .15, x - .125, a, b, .2, zt, PAPER, CREAM, ex=float(h.lit(.45)) * .6, bv=0); v = rg.choice(['a', 'b', 'c', 'd']); [h.pan(f'koshi:{v}', x - .02, c, e, z0 + .1, zt) for c, e in zip(Y[i:j], Y[i + 1:j + 1])]; h.lvl < 2 and rg.random() < .6 and h.P('inuya', (x + .02, (a + b) / 2, 0), 0, sc=(1, b - a - .06, 1))
            elif q < .87: g = h.lit(.6); [h.pan(f'shoji:{g}', x - (.05 if z % 2 else .085), c - .01, e + .01, z0 + .1, zt) for z, (c, e) in enumerate(zip(Y[i:j], Y[i + 1:j + 1]))]; h.lvl < 2 and rg.random() < .6 and h.P(f'sudare:{rg.integers(3)}', (x + .05, (a + b) / 2, zt - .02), 0, sc=(1, b - a - .1, rg.uniform(.8, 1.35)))
            else: h.pan(f"board:{rg.choice(['a', 'b'])}", x - .06, a, b, z0 + .1, zt); g = h.lit(.5); m.box(x - .07, x - .02, a + .3, b - .3, 1.25, 1.95, PAPER, CREAM, ex=float(g) * .7, bv=0); h.pan('koshi:c', x + .0, a + .28, b - .28, 1.22, 1.98)
            cuts += [a, b]; i = j
        h.frame(sorted(set(cuts)), .14, 2.92)
    def front_shop(h, goods=None):
        """Open front with goods, cloth and lanterns."""
        rg, m, P = h.rg, h.m, h.P; x, w2 = h.x1, h.w / 2; g = KINDS[rg.integers(9)] if goods is None else goods; h.goods = g; po = [-w2 + .07, w2 - .07] + ([0.0 + rg.uniform(-.4, .4)] if h.w > 8.2 else []); h.frame(po, .0, 2.92); h.wood(x - .10, x + .012, -w2, w2, 2.28, 2.42); e = -w2 + .12; f = w2 - .12
        if rg.random() < .45 and h.w > 7: b = e + rg.uniform(1.5, 2.0); m.box(x - .15, x - .12, e, b, .2, 2.28, PAPER, CREAM, ex=float(h.lit(.7)) * .6, bv=0); h.pan(f"koshi:{rg.choice(['a', 'b', 'd'])}", x - .02, e, b, .24, 2.28); h.wood(x - .12, x, b - .05, b + .05, .1, 2.3); e = b + .05
        m.box(h.xi, x + .05, -w2 + .1, w2 - .1, .02, .12, STONE, c3('7d7467'), bv=0); ln = f - e; ent = 1.15; nc = max(1, int((ln - ent) / 1.86)); sd = rg.random() < .5; sp = (ln - ent) / nc; h.ent = (f - ent / 2) if sd else (e + ent / 2); Yc = [(e if sd else e + ent) + (i + .5) * sp for i in range(nc)]
        for y in Yc: P(f'counter:{g}:{rg.integers(3 if h.lvl == 0 else 2)}', (x + rg.uniform(.02, .12), y, .02), rg.normal(0, .02), sc=(1, min(1.12, sp / 1.86), 1))
        if h.lvl < 2: ns = max(1, int((h.w - .4) / 1.85)); [P(f'shelf:{g}:{rg.integers(2)}', (h.xi + .22, y, .44), 0) for y in (np.arange(ns) - (ns - 1) / 2) * 1.85]; m.box(h.xi + .01, h.xi + .03, -w2 + .1, w2 - .1, .4, 2.7, PLASTER, P_OCHRE, bv=0)
        if h.lvl == 0: [P(f'pegs:{rg.integers(3)}', (x - 1.35, s * (w2 - .115), .12), -s * math.pi / 2) for s in (-1, 1)]; [h.pan('clap', s * (w2 - .11), h.xi, x - .1, .12, 1.15, h.lt, -s * math.pi / 2) for s in (-1, 1)]
        if h.lvl == 0: [h.P('lampl', (x - 1.5, y, 2.72), rg.uniform(0, 3), group='swing') for y in ((-w2 + 1.4, w2 - 1.4) if h.w > 7.5 else (0,))]; S = h.S; S.bulbs.append(tuple(rot(h.fr[0]) @ np.array([x - 1.35, 0, 2.05]) + h.fr[1]))
        c = np.array(CLOTHS[rg.choice([1, 1, 2, 3, 5, 6, 4, 7])]) * rg.uniform(.9, 1.25); a, b = (h.ent - ent / 2 + .06, h.ent + ent / 2 - .06); h.noren(x + .03, a, b, 2.27, rg.uniform(.75, 1.15), c)
        if rg.random() < .75: h.noren(x + .02, e + .02 if sd else b + .12, (a - .12) if sd else f - .02, 2.27, rg.uniform(.28, .42), c * .95, rg.choice([0, 6, 5, 3]), crest=1.0)
        if h.lvl < 2: P(f'sign:{rg.integers(2)}', (x + .62, rg.choice([-1, 1]) * (w2 - .5), h.he - .10 + .16), math.pi / 2 + rg.normal(0, .06), group='swing')
    def upper(h, kind, z1, zt, Y):
        """Upper floor front between z1 and zt."""
        rg, m = h.rg, h.m; x = h.xu; n = len(Y) - 1; hh = zt - z1; h.wood(x - .02, x + .035, -h.w / 2, h.w / 2, z1 - .02, z1 + .1); h.wood(x - .02, x + .035, -h.w / 2, h.w / 2, zt - .12, zt)
        if kind == 'mushi':
            za, zb = z1 + hh * .30, zt - max(.18, hh * .2); a, b = -h.w / 2 + rg.uniform(.6, 1.1), h.w / 2 - rg.uniform(.6, 1.1); k = 1 if b - a < 5.5 else 2; q = np.linspace(a, b, k + 1); g = .22 if k > 1 else 0; pt = {0: 1, 1: 1, 2: 2, 3: 3}[int(rg.integers(4))] + .5 if h.pc is None else h.pc
            for c, e in zip(q[:-1], q[1:]): c, e = c + g, e - g; m.box(x - .01, x + .055, c - .09, e + .09, za - .10, za, PLASTER, h.wall, bv=.02); m.box(x - .01, x + .055, c - .09, e + .09, zb, zb + .10, PLASTER, h.wall, bv=.02); [m.box(x - .01, x + .055, yy - .05, yy + .05, za, zb, PLASTER, h.wall, bv=.02) for yy in (c - .04, e + .04)]; ns = max(1, round(e - c)); r = np.linspace(c, e, ns + 1); m.box(x - .005, x + .004, c, e, za, zb, DARK, c3('17120f'), bv=0); [h.pan('mushi', x + .035, s, t_, za, zb, 0) for s, t_ in zip(r[:-1], r[1:])]
        elif kind in ('sudare', 'shoji', 'lattice'):
            za, zb = z1 + (.55 if kind != 'shoji' else .12), zt - .2; i = int(rg.integers(0, 2)); e = n - int(rg.integers(0, 2)); v = rg.choice(['a', 'd', 'b']); g = h.lit(.62); [h.wood(x - .02, x + .045, Y[q] - .05, Y[q] + .05, z1, zt) for q in {i, e, (i + e) // 2, 0, n}]; h.wood(x - .02, x + .06, Y[i], Y[e], za - .08, za); h.wood(x - .02, x + .06, Y[i], Y[e], zb, zb + .08)
            if kind == 'lattice': m.box(x + .0, x + .012, Y[i], Y[e], za, zb, PAPER, CREAM, ex=float(g) * .8, bv=0); [h.pan(f'koshi:{v}', x + .05, a, b, za, zb) for a, b in zip(Y[i:e], Y[i + 1:e + 1])]
            else: [h.pan(f'shoji:{h.lit(.3) if rg.random() < .3 else g}', x + (.04 if q % 2 else .012), a - .01, b + .01, za, zb) for q, (a, b) in enumerate(zip(Y[i:e], Y[i + 1:e + 1]))]
            if h.lvl < 2 and kind != 'lattice':
                c = rg.integers(3)
                for a in range(i, e, 2):
                    b = min(a + 2, e)
                    if rg.random() < .72: h.P(f'sudare:{c}', (x + .20, (Y[a] + Y[b]) / 2, zt - .12), 0, sc=(1, Y[b] - Y[a] - .08, (zt - za) * rg.uniform(.55, 1.0)))
                    elif rg.random() < .6: h.P('sudarer', (x + .18, (Y[a] + Y[b]) / 2, zt - .12), 0, sc=(1, Y[b] - Y[a] - .1, 1))
                rl = rg.choice(['a', 'b']); [h.pan(f'koran:{rl}', x + .30, a, b, za - .06, za + .56) for a, b in zip(Y[i:e:1], Y[i + 1:e + 1])]; h.wood(x, x + .36, Y[i], Y[e], za - .12, za - .05)
        elif kind == 'board':
            [h.pan(f'board:b', x + .01, a, b, z1 + .1, zt - .1) for a, b in zip(np.linspace(Y[0], Y[-1], 6)[:-1], np.linspace(Y[0], Y[-1], 6)[1:])]; g = h.lit(.6); c = rg.uniform(-.6, .6); q = min(1.1, h.w * .16); m.box(x + .02, x + .045, c - q, c + q, z1 + hh * .3, z1 + hh * .3 + .95, PAPER, CREAM, ex=float(g) * .8, bv=0); [h.pan('koshi:c', x + .075, a, b, z1 + hh * .3 - .03, z1 + hh * .3 + .98) for a, b in ((c - q, c), (c, c + q))]
    def gable_face(h, top, z1, Y, half=True):
        """Dressed gable wall: posts and beams standing in the plaster."""
        x, m = h.xw, h.m; ze = float(top(h.w / 2)); [h.wood(x - .02, x + .035, y - .05, y + .05, z1, float(top(y)) - .02) for y in Y[1:-1:2]]; [h.wood(x - .02, x + .04, -max(.1, (h.w / 2) * (h.zr - z) / max(h.zr - ze, .1)) + .05, max(.1, (h.w / 2) * (h.zr - z) / max(h.zr - ze, .1)) - .05, z - .09, z + .07) for z in (ze, ze + (h.zr - ze) * .5)]
    # ---- things standing in front
    def dress(h, shop):
        """Things in front of the house, all within a metre of the wall."""
        if h.lvl > 1: return
        rg, P = h.rg, h.P; x, w2 = h.x1, h.w / 2; av = [getattr(h, 'ent', None), getattr(h, 'door', None)]; av = [a for a in av if a is not None]; used = []
        def spot(half):
            for _ in range(14):
                y = rg.uniform(-w2 + half + .1, w2 - half - .1)
                if all(abs(y - a) > half + .75 for a in av) and all(abs(y - u) > half + v + .08 for u, v in used): used.append((y, half)); return y
        for y in (-w2 + .45, w2 - .45): rg.random() < .8 and h.lamp(rg.choice(['lampw', 'lampk', 'lampr', 'lampl']), (x + .86, y, h.he - .06))
        if shop:
            if rg.random() < .5: [h.lamp('lampr' if h.i % 3 == 0 else 'lampk' if h.i % 3 == 1 else 'lampw', (x + .88, y, h.he - .06)) for y in np.linspace(-w2 + 1.2, w2 - 1.2, max(2, round(h.w / 1.6)))]
            y = spot(.8) if h.lvl == 0 or rg.random() < .5 else None; y is not None and rg.random() < .7 and P('bench_:1', (x + .78, y, 0), rg.normal(0, .04))
            return
        for name, half, pr, dx in (('firetub', .45, .55, .5), ('bench_:1', .8, .3, .55), (f'pots:{rg.integers(4)}', .6, .8, .42), (f'pots:{rg.integers(4)}', .6, .5, .45), (f'crate:{rg.integers(4)}', .5, .4, .45), ('komay', 1.0, .35, .62), ('broom', .2, .4, .12), ('battari', .75, .25, .0), ('wood_:0', .85, .2, .32), ('tub', .3, .3, .42), ('komo', .95, .12, .4)):
            if rg.random() < pr:
                y = spot(half)
                if y is not None: P(name, (x + dx, y, 0), rg.normal(0, .05) if name not in ('komay', 'battari') else 0, sc=(1, 2, 1) if name == 'komay' else 1.0, tint=h.wt if name in ('komay', 'battari') else 0)

# ---------------------------------------------------------------- the different town houses
def townhouse(h, style, goods=None):
    rg, m, w2 = h.rg, h.m, h.w / 2; shop = h.kind == 1; Y = h.bays(); h.pc = None; Z1 = 3.05; h.wall = np.array([P_WHITE, P_CREAM, P_OCHRE, P_CREAM, P_WHITE][rg.integers(5)]) * rg.uniform(.88, 1.05)
    if style == 'kura': return kura(h)
    if style == 'bath': return bath(h)
    h.base(); lo = np.array([P_OCHRE, P_MUD, P_CREAM][rg.integers(3)])
    if style in ('mushiko', 'vent', 'udatsu'):
        if style == 'udatsu': h.wall = np.array(P_BLACK if h.i % 3 == 0 else P_WHITE) * 1.0
        low = style != 'udatsu'; ov = rg.uniform(.75, .95); p = rg.uniform(.40, .47); ze = (4.35 if low else 5.0) + rg.uniform(-.15, .35); top = h.side_roof(ze, p, ov, v=1 if low else 4, sd=.12); h.shell(top, Z1, h.wall, lo, shop); h.hisashi(Z1, rg.uniform(1.05, 1.25), rg.uniform(.32, .4)); h.upper('mushi', Z1 + .15, float(top(h.x1)) - .02, Y)
        if style == 'vent':
            yv, zv = rg.uniform(-w2 * .4, w2 * .4), h.zr + .62; h.P('vent', (h.xr, yv, h.zr + .12), 0); [h.slope((h.xr + s * .68, yv, zv), 0 if s > 0 else math.pi, 1.55, .68, .36, raft=False) for s in (1, -1)]; h.rline((h.xr, yv - .72, zv + .255), (h.xr, yv + .72, zv + .255), 0)
        if style == 'udatsu':
            tp = math.tan(p); xe = h.x1 + ov - .12
            for s in (-1, 1): y = s * (w2 - .02); O = [(-h.xr, h.zr - .3), (-h.xr, h.zr + .22), (-xe, ze + .34), (-xe, Z1 + .75), (-(h.x1 - .1), Z1 + .15), (-(h.x1 - .4), Z1 + .15)]; m.prism(O, .3, PLASTER, h.wall, R=rot(math.pi / 2), at=(0, y - .15, 0)); h.rline((xe + .06, y, ze + .36), (h.xr, y, h.zr + .26), 0, sc=1.05, caps=(1, 0))
    elif style in ('sudare', 'deck', 'tall', 'inn', 'cross', 'shingle'):
        gal = .95 if style == 'inn' else 0; ov = 1.15 if style == 'inn' else rg.uniform(.8, 1.0); p = rg.uniform(.38, .46) if style != 'shingle' else .30; ze = 5.0 + rg.uniform(-.1, .35) + (.3 if style == 'inn' else 0); kind = 'shingle' if style == 'shingle' else 'tile'
        if kind == 'shingle': h.rt = rg.integers(1, 4) + rg.uniform(.35, .7)
        top = h.side_roof(ze, p, ov, xr=rg.uniform(-.3, .3), v=2 if style != 'inn' else 4, kind=kind); h.shell(top, Z1, h.wall, lo, shop, gal); h.hisashi(Z1, rg.uniform(1.0, 1.2), .34, kind=kind); zt = float(top(h.x1)) - .02
        if style == 'inn':
            m.box(h.xu, h.x1 + .02, -w2, w2, Z1 - .02, Z1 + .12, WOOD, h.wc); h.upper('shoji', Z1 + .12, zt + .1, Y); [h.wood(h.x1 - .1, h.x1 + .02, y - .055, y + .055, Z1 + .1, zt) for y in Y[::2]]; h.wood(h.x1 - .1, h.x1 + .02, -w2, w2, zt - .14, zt); [h.pan('koran:b', h.x1 - .02, a, b, Z1 + .12, Z1 + .98) for a, b in zip(Y[:-1], Y[1:])]; h.lvl < 2 and [h.lamp('lampr' if j % 2 else 'lampw', (h.x1 - .04, y, zt - .14)) for j, y in enumerate((Y[:-1] + Y[1:])[::1] / 2)]
        else: h.upper(('lattice' if style in ('cross', 'shingle') else 'sudare') if rg.random() < .75 else 'shoji', Z1 + .15, zt, Y)
        if style == 'deck': deck(h)
        if style == 'tall':
            tw, x0, x1 = min(3.8, h.w * .55), h.xr - 1.5, h.xr + 1.3; zb = h.zr - .7; zt2 = h.zr + 1.95; m.box(x0, x1, -tw / 2, tw / 2, zb, zt2, PLASTER, h.wall, bv=0); g = h.lit(.8); q = np.linspace(-tw / 2 + .08, tw / 2 - .08, 4); [h.pan(f'shoji:{g}', x1 + .02, a, b, h.zr + .35, zt2 - .12) for a, b in zip(q[:-1], q[1:])]; [h.pan('koran:a', x1 + .28, a, b, h.zr + .25, h.zr + .85) for a, b in zip(q[:-1], q[1:])]; h.wood(x0 - .02, x1 + .34, -tw / 2 - .05, tw / 2 + .05, h.zr + .14, h.zr + .25)
            for s in (-1, 1): h.pan(f'shoji:{g}', s * (tw / 2 + .02), x0 + .5, x1 - .5, h.zr + .6, zt2 - .2, None, s * math.pi / 2)
            [h.wood(x - .05, x + .05, y - .05, y + .05, zb, zt2) for x in (x0, x1) for y in (-tw / 2, tw / 2)]; a, b = h.x0, h.x1; h.hip_roof(zt2 - .28, .42, .75, 1.0, 1, x0, x1, tw)
        if style == 'cross':
            gw = min(4.2, h.w * .5); yc = rg.choice([-1, 1]) * (w2 - gw / 2 - .1); xo = h.x1 + .1; zg = Z1 + .3; zr0 = h.zr; ze2 = ze + .45; m.box(h.xr, xo, yc - gw / 2, yc + gw / 2, Z1 - .1, ze2 + .1, PLASTER, h.wall, bv=0); tp = math.tan(.46); m.prism([(yc - gw / 2, ze2), (yc + gw / 2, ze2), (yc, ze2 + gw / 2 * tp)], h.xr - xo, PLASTER, h.wall, at=(xo, 0, 0)); h.gable_roof(ze2 - .1, .46, .7, 0, .22, 1, h.xr, xo, gw, yc, cap=(0, 1)); h.zr = zr0
            q = np.linspace(yc - gw / 2 + .5, yc + gw / 2 - .5, 4); g = h.lit(.7); [h.pan(f'shoji:{g}', xo + .03, a, b, Z1 + .55, ze2 - .1) for a, b in zip(q[:-1], q[1:])]; h.wood(xo, xo + .06, yc - gw / 2, yc + gw / 2, ze2 - .08, ze2 + .1); h.wood(xo, xo + .06, yc - .06, yc + .06, ze2, ze2 + gw / 2 * tp - .1); [h.pan('koran:b', xo + .24, a, b, Z1 + .5, Z1 + 1.1) for a, b in zip(q[:-1], q[1:])]; h.wood(xo, xo + .3, q[0], q[-1], Z1 + .42, Z1 + .52)
    elif style == 'gable':
        p = rg.uniform(.42, .5); ze = 4.5 + rg.uniform(-.1, .4); top = h.gable_roof(ze, p, .85, .4, .16); h.xr = 0; tz = float(top(w2)); xf = h.x1 - .14; h.xu = xf; h.shell(lambda x: tz, Z1, h.wall, lo, shop); m.prism([(-w2, tz - .1), (w2, tz - .1), (w2, tz), (0, float(top(0)) - .02), (-w2, tz)], -(xf - h.x0), PLASTER, h.wall, at=(xf, 0, 0)); h.hisashi(Z1, rg.uniform(1.0, 1.2), .34); h.gable_face(top, Z1 + .15, Y); h.upper(rg.choice(['lattice', 'sudare', 'board', 'mushi']), Z1 + .15, tz + .1, Y)
    elif style == 'hip':
        ze = 4.9 + rg.uniform(-.1, .3); h.xr = 0; h.hip_roof(ze, .46, .95, 1.9, 3); zt = ze + .95 * math.tan(.46) - .05; h.shell(lambda x: zt, Z1, h.wall, lo, shop); h.hisashi(Z1, 1.15, .34); h.upper(rg.choice(['shoji', 'sudare']), Z1 + .12, zt, Y)
    h.front_shop(goods) if shop else h.front_closed(Y); h.dress(shop)
def deck(h):
    """Drying platform over the ridge, with washing."""
    m, rg = h.m, h.rg; c = c3('8d7a64'); y0 = rg.uniform(-h.w / 2 + 1.8, h.w / 2 - 1.8); a, b = y0 - 1.5, y0 + 1.5; xa, xb, z = h.xr - 1.35, h.xr + 1.15, h.zr + .55; [m.beam((x, y, h.zr - .9), (x, y, z + (1.0 if x < h.xr else .85)), .09, .09, WOOD, c) for x in (xa, xb) for y in (a, y0, b)]; [m.box(x, x + .15, a - .1, b + .1, z, z + .035, WOOD, np.array(c) * rg.uniform(.85, 1.15)) for x in np.arange(xa - .1, xb, .17)]; [m.box(xa - .05, xb + .1, y - .04, y + .04, z - .12, z, WOOD, c) for y in (a, y0, b)]
    for zz in (.45, .85): m.box(xb - .03, xb + .03, a, b, z + zz - .03, z + zz + .03, WOOD, c); [m.box(xa, xb, y - .03, y + .03, z + zz - .03, z + zz + .03, WOOD, c) for y in (a, b)]
    [m.beam((h.xr, y, z), (h.xr, y, z + 2.0), .06, .06, WOOD, c) for y in (a + .1, b - .1)]; m.tube([(h.xr, a - .2, z + 2.0), (h.xr, y0, z + 1.96), (h.xr, b + .2, z + 2.0)], .022, BAMBOO, BAM, 6); wash(h.cl, h.fr, h.xr, a + .2, b - .2, z + 1.96, rg, h.lvl)
def wash(cl, fr, x, a, b, z, rg, lvl):
    """Washing over a pole along y at x: robes with spread sleeves and long cloths."""
    y = a
    while y < b - .3:
        c = np.array(CLOTHS[rg.choice([1, 1, 3, 3, 3, 2, 5, 6, 4])]) * rg.uniform(.9, 1.3); e = rg.choice([0, 0, 4, 5, 6])
        if rg.random() < .4 and b - y > 1.2: cl.hang(fr, x + .01, y, y + 1.2, z, .42, c, e, lvl, 1); cl.hang(fr, x + .015, y + .33, y + .87, z - .01, 1.15, c, e, lvl, 1); y += 1.3
        else: w = rg.uniform(.34, .5); cl.hang(fr, x, y, y + w, z, rg.uniform(.7, 1.25), c, e, lvl, 1); y += w + .06
def kura(h):
    """Storehouse: thick white plaster, black and white tiled skirt, heavy shutters."""
    rg, m, P, w2 = h.rg, h.m, h.P, h.w / 2; h.wall = np.array(P_WHITE) if h.i % 3 else np.array(P_BLACK); h.base(.3); p = .47; ze = 4.7 + rg.uniform(0, .4); top = h.gable_roof(ze, p, .55, .4, .2, 4); tz = float(top(w2)); x = h.x1 - .1; h.xr = 0; m.box(h.x0, x, -w2, w2, .1, tz, PLASTER, h.wall, bv=0); m.prism([(-w2, tz - .1), (w2, tz - .1), (w2, tz), (0, float(top(0)) - .02), (-w2, tz)], -(x - h.x0), PLASTER, h.wall, at=(x, 0, 0))
    zs = 1.9; G = lambda a, b: np.array([[a, b][0]]);
    for (p0, p1, nx) in (((x + .03, -w2 - .03), (x + .03, w2 + .03), 0), ((h.x0, w2 + .03), (x + .03, w2 + .03), 1), ((x + .03, -w2 - .03), (h.x0, -w2 - .03), 1)):
        a, b = np.array(p0), np.array(p1); l = np.linalg.norm(b - a); V = np.array([(*a, .28), (*b, .28), (*b, zs), (*a, zs)]); V = V if nx == 0 else V[[1, 0, 3, 2]]; U = np.array([(0, 0, .28), (0, l, .28), (0, l, zs), (0, 0, zs)]); m.add(V, [(0, 1, 2, 3)] if nx == 0 else [(0, 3, 2, 1)], None, NAMAKO, (1, 1, 1), U if nx == 0 else U[[1, 0, 3, 2]], smooth=False)
    m.box(x, x + .09, -w2 - .06, w2 + .06, zs, zs + .10, PLASTER, h.wall, bv=.02); [m.box(h.x0, x, s * (w2 + .03) - .04, s * (w2 + .03) + .04, zs, zs + .10, PLASTER, h.wall, bv=.02) for s in (-1, 1)]; [m.box(x - .0, x + .06, -w2, w2, z, z + .08, PLASTER, h.wall, bv=.02) for z in (tz - .1,)]
    dy = 1.15; m.box(x - .02, x + .10, -dy, dy, .1, 2.75, PLASTER, h.wall, bv=.03); m.box(x + .09, x + .105, -.72, .72, .3, 2.45, DARK, c3('1a1410'), bv=0); [h.pan('door:0', x + .12, a, b, .3, 2.45, 4.5) for a, b in ((-.72, .02), (-.02, .72))]
    for s in (-1, 1):
        for q in range(3): m.raw((x + .12 + .42 - .0, s * (.86 + .05 * q), 1.4), (.40 - .03 * q, .035, 1.08 - .04 * q), PLASTER, np.array(P_BLACK) * 1.2 if h.i % 2 else h.wall, R=rot(s * .25), bv=.012)
    wy = 1.0; zw = tz - .35
    for q in range(3): m.box(x, x + .05 + .035 * q, -.62 + .06 * q, .62 - .06 * q, zw - .1 + .05 * q, zw + 1.0 - .05 * q, PLASTER, h.wall, bv=.012)
    m.box(x + .12, x + .125, -.40, .40, zw + .08, zw + .82, DARK, c3('17120f'), bv=0); [m.box(x + .125, x + .15, y - .015, y + .015, zw + .08, zw + .82, IRON, IRONC) for y in (-.25, 0, .25)]
    for s in (-1, 1): m.raw((x + .27, s * .78, zw + .45), (.24, .05, .5), PLASTER, h.wall, R=rot(s * .5), bv=.02)
    h.hisashi(3.15, 1.0, .36, -1.7, 1.7, x); [m.tube([(x, y, 3.9), (x + .12, y, 3.86), (x + .12, y, 3.98)], .014, IRON, IRONC, 5) for y in (-w2 + .7, w2 - .7)]; P('step', (x + .5, 0, 0), 0, sc=(1.3, 1.3, 1.3)); h.door = 0.0; h.ent = 0.0
    if h.lvl < 2: P('sbarrel:0', (x + .5, w2 - .8, 0)); P('sbarrel:1', (x + .5, w2 - 1.45, 0)); P('sbarrel:2', (x + .5, w2 - 1.1, .57)); P('bales', (x + .5, -w2 + 1.35, 0), 0, sc=.9); h.lamp('lampb', (x + .85, 0, h.he - .02))
def bath(h):
    """Bath house: big hip roof, curved porch, tall chimney."""
    rg, m, P, w2 = h.rg, h.m, h.P, h.w / 2; h.wall = np.array(P_CREAM); h.pc = None; h.base(); Y = h.bays(); ze = 4.6; h.xr = 0; h.hip_roof(ze, .5, .9, 2.0, 4); zt = ze + .9 * math.tan(.5) - .05; h.shell(lambda x: zt, 3.05, h.wall, P_MUD, False); h.hisashi(3.05, 1.0, .34); h.upper('lattice', 3.2, zt, Y); x = h.x1; h.frame(Y[::2], .14, 2.92); m.box(x - .16, x - .13, -1.3, 1.3, .1, 2.3, DARK, c3('1c1511'), bv=0)
    for a, b in ((Y[0], -1.35), (1.35, Y[-1])): q = np.linspace(a, b, 3); m.box(x - .15, x - .12, a, b, .2, 2.2, PAPER, CREAM, ex=.6, bv=0); [h.pan('koshi:c', x - .02, c, e, .24, 2.2) for c, e in zip(q[:-1], q[1:])]
    h.wood(x - .1, x + .02, -w2, w2, 2.2, 2.34); u = np.linspace(-1, 1, 41); z = .95 * np.exp(-(2.0 * u) ** 2) + .13 * u * u; y = u * 1.9; X = np.linspace(x - .1, x + 1.75, 8); zb = 2.95; F = lambda dz, xs: np.stack([np.repeat(xs[:, None], 41, 1), np.repeat(y[None], len(xs), 0), np.repeat((zb + z + dz)[None], len(xs), 0)], -1); m.sheet(F(.16, X), SHINGLE, c3('7a6a5a'), None); m.sheet(F(0, X)[:, ::-1], WOOD, h.wc); f = np.stack([F(-.14, X[-1:])[0], F(.17, X[-1:])[0]]); m.sheet(f, WOOD, h.wc * 1.1); m.sheet(f[:, ::-1] - (.05, 0, 0), WOOD, h.wc)
    h.rline((x, 0, zb + 1.12), (x + 1.78, 0, zb + 1.12), 1, caps=(0, 1)); [h.wood(x + 1.45, x + 1.59, s * 1.55 - .07, s * 1.55 + .07, 0, zb + .05) for s in (-1, 1)]; h.wood(x + 1.45, x + 1.59, -1.75, 1.75, zb - .16, zb + .04); m.prism([(-1.2, zb), (1.2, zb), (.35, zb + .75), (-.35, zb + .75)], .04, WOOD, h.wc * .85, at=(x + 1.5, 0, 0)); h.cl.hang(h.fr, x + 1.44, -1.4, 1.4, zb - .17, 1.05, np.array(CLOTHS[1]) * 1.1, 1, h.lvl, 4, crest=1.4)
    P('chim', (h.x0 + 1.3, w2 - 1.2, 3.6), sc=(1, 1, 1.15)); P('step', (x + .6, 0, 0), 0, sc=(1.5, 1.8, 1)); h.door = 0.0; h.ent = 0.0; h.lvl < 2 and [h.lamp('lampb', (x + 1.52, s * 1.05, zb - .14)) for s in (-1, 1)]; P('wood_:1', (x + .3, -w2 + 1.0, 0)); P('wood_:2', (x + .3, w2 - 1.0, 0))

# ---------------------------------------------------------------- thatched houses
def _loop(A, B, r, ns, nl, nc=5):
    """Rounded rectangle, half sizes A (x) and B (y): points in order, the same count for every size."""
    r = min(r, A * .9, B * .9); out = []
    for (cx, cy, a0, L0, L1, n) in ((A - r, B - r, 0, (A, -(B - r)), (A, B - r), nl), (-(A - r), B - r, 90, (A - r, B), (-(A - r), B), ns), (-(A - r), -(B - r), 180, (-A, B - r), (-A, -(B - r)), nl), (A - r, -(B - r), 270, (-(A - r), -B), (A - r, -B), ns)):
        for t in np.linspace(0, 1, n, endpoint=False): out.append((L0[0] + (L1[0] - L0[0]) * t, L0[1] + (L1[1] - L0[1]) * t))
        for t in np.linspace(0, 90, nc, endpoint=False): a = math.radians(a0 + t); out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(out)
