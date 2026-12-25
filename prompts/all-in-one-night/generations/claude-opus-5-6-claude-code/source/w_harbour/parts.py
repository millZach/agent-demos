"""houses, boats, lighthouse, small things. All in real metres"""
from geo import *
WHITE = (.62, .62, .58); GREYW = (.16, .145, .13); TIMB = (.13, .095, .065); RED = (.30, .032, .020); OCHRE = (.46, .25, .065); GREEN = (.055, .13, .085); BLUE = (.07, .13, .20); CREAM = (.58, .50, .34); TAR = (.028, .022, .018)
smokes = []; trees = []
def window(G, c, yaw, w, h, lit=1.0, trim=WHITE, cols=2, rows=2, snow=True, style=None):
    """c = middle of the window on the wall surface, yaw 0 looks to -y"""
    with G.push(Rz(yaw), c):
        f = .09; G.boxes("trim", [[-w/2, -.05, 0], [w/2, -.05, 0], [0, -.06, h/2 + .02], [0, -.09, -h/2 - .02]], [[f/2, .05, h/2 + .06], [f/2, .05, h/2 + .06], [w/2 + .12, .065, f/2 + .01], [w/2 + .13, .10, .035]], None, .012, trim)
        for k in range(1, cols): G.box("trim", (-w/2 + w*k/cols, -.045, 0), (.05, .05, h), None, .008, trim)
        for k in range(1, rows): G.box("trim", (0, -.045, -h/2 + h*k/rows), (w, .045, .045), None, .008, trim)
        u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9), indexing="ij"); G.grid("pane", np.stack([(u - .5) * w, 0*u - .025, (v - .5) * h], -1), np.stack([0*u + lit, v, u], -1).reshape(-1, 3))
        if style is None: style = rng.choice(["", "", "", "star", "arch", "plant"]) if lit > .3 else ""
        if style == "star": a_ = np.arange(10)*pi/5 + pi/2; q_ = np.where(np.arange(10) % 2 == 0, .27, .12)*min(1, w/.85); G.add("bulb", np.r_[np.stack([q_*np.cos(a_), 0*a_ - .034, q_*np.sin(a_) + h*.10], -1), [[0, -.040, h*.10]]], [[i, (i + 1) % 10, 10] for i in range(10)], (.15, .050, .014), None, False)
        if style == "arch": [(G.blob("bulb", (w*.075*k_, -.038, -h*.44 + .30*(1 - abs(k_)/3.6)), (.020, .010, .032), (.9, .55, .22), 4), G.box("wood", (w*.075*k_, -.034, -h*.47 + .13*(1 - abs(k_)/3.6)), (.016, .010, .27*(1 - abs(k_)/3.6)), None, .003, TIMB)) for k_ in range(-3, 4)]
        if style == "plant": [G.blob("fir", (w*q_, -.034, -h*.33), (.10, .010, .13 + .05*(q_ > 0)), (.02, .03, .015), 7, .4, 3, 4) for q_ in (-.2, .22)]
        if snow: G.slab((-w/2 - .12, -.20, -h/2 + .01), (w + .24, 0, 0), (0, .17, 0), .10 + .08*rng.random(), .07, int(rng.integers(99)))
def wreath(G, c, yaw, r=.28):
    with G.push(Rz(yaw), c):
        n = 170; a = rng.uniform(0, 2*pi, n); q = rng.uniform(0, 2*pi, n); d = np.stack([np.cos(a)*np.cos(q), np.sin(q), np.sin(a)*np.cos(q)], -1) + np.stack([-np.sin(a), 0*a, np.cos(a)], -1)*.5; p = np.stack([np.cos(a)*r, 0*a - .06, np.sin(a)*r], -1); t = np.cross(d, rng.normal(size=(n, 3))); t *= .035 / np.linalg.norm(t, axis=1)[:, None]
        G.add("fir", np.stack([p - t, p + t, p + d*.12], 1).reshape(-1, 3), np.arange(3*n).reshape(-1, 3), (.03, .07, .03), None, False); G.blob("cloth", (0, -.13, -r), (.09, .05, .07), (.5, .02, .015), 6); [G.blob("bulb", (np.cos(b)*r, -.13, np.sin(b)*r), .022, (1, .55, .2), 4) for b in np.arange(6)*1.05]
def door(G, c, yaw, w=.95, h=2.0, col=GREEN, wr=True):
    with G.push(Rz(yaw), c):
        k = 6; x = (np.arange(k) - (k-1)/2) * w/k; G.boxes("paint", np.stack([x, 0*x - .03, 0*x + h/2], -1), [w/k/2 - .006, .035, h/2], None, .01, col); G.boxes("trim", [[-w/2 - .06, -.05, h/2], [w/2 + .06, -.05, h/2], [0, -.06, h + .06]], [[.06, .06, h/2 + .06], [.06, .06, h/2 + .06], [w/2 + .16, .08, .07]], None, .012, WHITE); G.box("iron", (w*.38, -.10, h*.5), (.12, .05, .04)); G.box("wood", (0, -.45, -.08), (w + .5, .9, .14), None, .02, GREYW); G.slab((-w/2 - .2, -.88, 0), (w + .4, 0, 0), (0, .75, 0), .10, .1)
        if wr: wreath(G, (0, -.06, h*.72), 0)
def siding(G, p0, p1, z0, top, col, bw=.21, mat="paint", horiz=False):
    """boards on a wall from p0 to p1 (outside is to the right hand of the walk), top(t) gives the height"""
    p0, p1 = np.array(p0, float), np.array(p1, float); L = np.linalg.norm(p1 - p0); d = (p1 - p0) / L; o = np.array([d[1], -d[0]]); n = max(3, int(L / bw)); bw = L / n; R = np.stack([np.r_[d, 0], np.r_[-o, 0], [0, 0, 1.0]], 1)
    if not horiz:
        t = (np.arange(n) + .5) * bw; h = np.array([top(q) for q in t]); off = rng.uniform(.0, .022, n); C = np.stack([p0[0] + d[0]*t + o[0]*off, p0[1] + d[1]*t + o[1]*off, (z0 + h)/2 - rng.uniform(0, .05, n)], -1); G.boxes(mat, C, np.stack([0*t + bw/2 - .008, 0*t + .03, (h - z0)/2], -1), R, .012, col)
    else:
        m = int((top(L/2) - z0) / .19); zz = z0 + (np.arange(m) + .5) * .19; w = np.array([sum(top(q) > z for q in np.linspace(0, L, 60)) / 60 * L for z in zz]); ok = w > .25; zz = zz[ok]; w = w[ok]; G.boxes(mat, np.stack([0*zz + (p0[0]+p1[0])/2, 0*zz + (p0[1]+p1[1])/2, zz], -1) + np.r_[o, 0]*.01, np.stack([w/2, 0*w + .032, 0*w + .10], -1), R @ Rx(-.10), .012, col)
def roofsnow(G, w, d, zr, tp, T, seed, clue=False, bare=None, res=.11):
    """snow over both slopes; ridge along x at height zr, half depth d, slope tp"""
    if clue: res = .055
    nu, nv = int(w / res), int(2 * d / res); u = np.linspace(-1, 1, nu); v = np.linspace(-1, 1, nv); u = np.sign(u) * (1 - (1 - np.abs(u)) ** 1.25); v = np.sign(v) * (1 - (1 - np.abs(v)) ** 1.25); U, Vv = np.meshgrid(u, v, indexing="ij"); x, y = U * w/2, Vv * d; e = lambda q, p: np.clip(1 - np.abs(q) ** p, 0, 1) ** .42
    n = fbm(x*.42 + seed*9.1, y*.42 + seed*4.3, 5, seed); h = T * e(U, 26) * e(Vv, 13) * (.58 + .84 * n) + .05 * np.exp(-((np.abs(Vv) - .9) / .08) ** 2)
    if bare is not None:
        for bx, by, br in bare: h = h * sm(br*.55, br*1.25, np.hypot(x - bx, y - by) + .5*(n - .5))
    if clue:                                                       # the two runner lines: begin and end in the middle of the front slope
        a = np.radians(7.0); sy = (-y) / np.cos(np.arctan(tp)); s0 = sy - d * .60; t = x * np.cos(a) + s0 * np.sin(a) - .2; q = -x * np.sin(a) + s0 * np.cos(a); on = sm(-5.2, -4.5, t) * (1 - sm(4.4, 5.0, t)) * (y < 0)
        cg = 0 * h
        for o in (-.86, .86): gm_ = on * np.exp(-((q - o) / .185) ** 4); cg = np.maximum(cg, gm_); h = h - gm_ * .50 + on * .10 * (np.exp(-((q - o - .34) / .10) ** 2) + np.exp(-((q - o + .34) / .10) ** 2)) * (.5 + n)
        h = np.maximum(h, .05 * e(Vv, 13) * e(U, 26))
    z = zr - (np.sqrt(y*y + .12) - .30) * tp + h - .09 * (1 - sm(.0, .05, h)) * (np.abs(Vv) < .97) * (np.abs(U) < .97); drop = sm(.965, 1.0, np.abs(Vv)); z = z - .10 * drop; G.grid("snow", np.stack([x, y + np.sign(y) * .05 * drop, z], -1), (.9, .9, .9) if not clue else (np.array((.9, .9, .9)) * (1 - cg[..., None]) + np.array((.25, .32, .43)) * cg[..., None]).reshape(-1, 3))
def chimney(G, x, y, z, h=1.5, smoke=1.0, s=.62):
    nz = int(h / .16); C, H, c = [], [], []
    for k in range(nz):
        for sx, sy, hx, hy in ((0, -1, .5, .12), (0, 1, .5, .12), (-1, 0, .12, .5), (1, 0, .12, .5)):
            for q in (-.5, .5):
                o = (.06 if k % 2 else -.06); C.append((x + (sx*(s/2 - .06) if sx else q*s/2 + o*.5), y + (sy*(s/2 - .06) if sy else q*s/2 + o*.5), z + (k + .5)*.16)); H.append((s/4 - .01 if not sx else .07, s/4 - .01 if not sy else .07, .07))
    G.boxes("stone", C, H, None, .012, np.array([[.23, .085, .05]]) * rng.uniform(.6, 1.35, (len(C), 1))); G.box("stone", (x, y, z + h/2), (s*.8, s*.8, h), None, .01, (.12, .11, .10)); G.box("stone", (x, y, z + h + .05), (s + .16, s + .16, .10), None, .02, (.2, .19, .18)); G.lathe
    for a in range(4): G.slab(np.array([x, y, z + h + .1]) + np.array([-s/2 - .06 if a != 1 else s/2 - .12, -s/2 - .06 if a != 3 else s/2 - .12, 0]), (.2 if a < 2 else s + .1, 0, 0), (0, s + .1 if a < 2 else .2, 0), .16, .06, a)
    if smoke: A, b = G.st[-1]; smokes.append((A @ np.array([x, y, z + h + .1]) + b, smoke))
def house(G, x, y, z, yaw, w, d, h, tp, col, trim=WHITE, stilts=None, chim=(.2,), dorm=(), lit=1.0, floors=1, seed=1, balcony=False, side_door=False, horiz=False, clue=False, dcol=GREEN, T=.55, bare=(), wins=None, shed=False, mat="paint"):
    """ridge along local x, front to local -y. tp = tan of the roof slope"""
    with G.push(Rz(yaw), (x, y, z)):
        W, D = w/2, d/2; zr = h + D*tp; G.box("trim", (0, 0, h/2 + .05), (w - .10, d - .10, h - .1), None, .01, (.03, .025, .02)); g = lambda q: h + min(q, d - q) * tp - .05; b = .30 if shed else .2
        siding(G, (-W, -D), (W, -D), 0, lambda q: h, col, b, mat, horiz); siding(G, (W, D), (-W, D), 0, lambda q: h, col, b, mat, horiz); siding(G, (W, -D), (W, D), 0, g, col, b, mat, horiz); siding(G, (-W, D), (-W, -D), 0, g, col, b, mat, horiz)
        P = np.array([[-W + .06, -D + .06, .05], [W - .06, -D + .06, .05], [W - .06, D - .06, .05], [-W + .06, D - .06, .05], [-W + .06, 0, .05], [W - .06, 0, .05]]); V = np.concatenate([P[:4], P[:4] + [0, 0, h - .1], [[-W + .06, 0, zr - .15], [W - .06, 0, zr - .15]]]); G.add("trim", V, [np.array([[4, 7, 6, 5]]), np.array([[4, 5, 9, 8], [6, 7, 8, 9]]), np.array([[7, 4, 8], [5, 6, 9]])], (.03, .025, .02), None, False)
        if not shed: G.boxes("trim", [[a*W, s_*D, h/2] for a in (-1, 1) for s_ in (-1, 1)], [.085, .085, h/2], None, .015, trim)
        G.boxes("wood", [[0, -D - .02, .02], [0, D + .02, .02], [-W - .02, 0, .02], [W + .02, 0, .02]], [[W + .06, .06, .12], [W + .06, .06, .12], [.06, D, .12], [.06, D, .12]], None, .015, TIMB)
        ov, og = .42, .38; L = np.hypot(D + ov, (D + ov)*tp); an = np.arctan(tp)
        for s_ in (-1, 1):
            R = Rx(-s_ * an); G.boxes("wood", [[0, s_*(D + ov)/2, zr - (D + ov)*tp/2 + .06]], [[W + og, L/2, .05]], R, .015, GREYW); nr = int(w / .8); xr = np.linspace(-W - .2, W + .2, nr); G.boxes("wood", np.stack([xr, 0*xr + s_*(D + ov*.45), 0*xr + zr - (D + ov*.45)*tp - .06], -1), [.045, ov*.75, .06], R, .012, TIMB)
            for e in (-1, 1): G.boxes("trim", [[e*(W + og), s_*(D + ov)/2, zr - (D + ov)*tp/2 + .03]], [[.035, L/2, .11]], R, .015, trim if not shed else GREYW)
            n = int((w + .7) / .17); xi = np.sort(rng.uniform(-W - .3, W + .3, n)); cl = fbm(xi*.8 + seed, xi*0 + s_, 3, seed); G.icicles(np.stack([xi, 0*xi + s_*(D + ov + rng.normal(0, .02, n)), 0*xi + zr - (D + ov)*tp + .06], -1), .10 + 1.15*np.clip(cl - .32, 0, 1)*rng.uniform(.3, 1.25, n), rng.uniform(.022, .05, n))
        roofsnow(G, w + 2*og + .12, D + ov + .07, zr + .12, tp, T, seed, clue, [(q*w/2, -.9 if D > 2 else 0, .75) for q in chim] + list(bare))
        for q in chim: chimney(G, q*w/2, -.9 if D > 2 else 0, zr - .9*tp - .25, 1.55 + .9*tp, 1.0)
        # windows, door
        if wins is None:
            nw = max(2, int(w / 2.0)); dx = rng.integers(0, nw) if not side_door else -1
            for f in range(floors):
                for k in range(nw):
                    X = (k + .5) / nw * w - W
                    if f == 0 and k == dx: door(G, (X, -D - .03, .05), 0, col=dcol); G.box("trim", (X, -D - .5, 2.55), (1.5, 1.0, .07), Rx(.22), .01, trim); G.slab((X - .75, -D - 1.0, 2.50), (1.5, 0, 0), (0, .95, .21), .28, .08, k); continue
                    window(G, (X, -D - .03, 1.45 + f*2.45), 0, .92, 1.15, lit * (rng.random() < .72) * rng.uniform(.5, 1.25), trim)
            for e in (-1, 1):
                for yy in ((-D*.45, D*.45) if d > 4.5 else (0,)): window(G, (e*(W + .03), yy, 1.45), e*pi/2, .85, 1.1, lit * (rng.random() < .6), trim)
                if tp > .6 or floors > 1: window(G, (e*(W + .03), 0, h + .55 if floors == 1 else 3.9), e*pi/2, .8, .95, lit * (rng.random() < .75), trim)
        else:
            for a in wins: window(G, *a)
        for q in dorm:                                               # a small house of its own on the front slope
            X = q*w/2; dw, zd = .85, h + .25; yf = -D + .35; yb = -max(.2, D - (1.95 + .25)/tp - .4); siding(G, (X - dw, yf), (X + dw, yf), zd - .2, lambda t: zd + 1.25 + min(t, 2*dw - t)*.8, col, .17, mat); G.box("trim", (X, (yf + yb)/2 + .06, zd + .6), (2*dw - .06, yb - yf - .02, 1.3), None, .02, tuple(.8*np.array(col))); window(G, (X, yf - .03, zd + .68), 0, .85, .95, lit, trim)
            for s_ in (-1, 1): R = Ry(s_*np.arctan(.8)); G.boxes("wood", [[X + s_*(dw + .2)/2, (yf + yb)/2 - .1, zd + 1.25 + dw*.8 - (dw + .2)*.4 + .03]], [[(dw + .2)*.64, (yb - yf)/2 + .15, .04]], R, .012, GREYW)
            with G.push(Rz(pi/2), (X, (yf + yb)/2 - .1, 0)): roofsnow(G, yb - yf + .45, dw + .3, zd + 1.25 + dw*.8 + .08, .8, .42, seed + 5)
            xi = rng.uniform(-1, 1, 5); G.icicles(np.stack([X + np.sign(xi)*(dw + .24), yf + rng.uniform(-.2, .6, 5), 0*xi + zd + 1.18], -1), rng.uniform(.1, .4, 5), .03)
        if balcony:
            zb = 2.62; G.box("wood", (0, -D - .65, zb), (w*.62, 1.3, .1), None, .015, GREYW); xb = np.arange(-w*.31, w*.31 + .01, .16); G.boxes("trim", np.stack([xb, 0*xb - D - 1.25, 0*xb + zb + .5], -1), [.035, .02, .45], None, .008, trim); G.boxes("trim", [[0, -D - 1.25, zb + .98], [-w*.31, -D - .65, zb + .98], [w*.31, -D - .65, zb + .98]], [[w*.31 + .06, .05, .035], [.04, .62, .035], [.04, .62, .035]], None, .01, trim); G.slab((-w*.31, -D - 1.31, zb + 1.01), (w*.62, 0, 0), (0, .13, 0), .13, .05); G.slab((-w*.31, -D - 1.2, zb + .05), (w*.62, 0, 0), (0, 1.1, 0), .22, .12)
            for e in (-1, 1): G.beam("wood", (e*w*.29, -D - 1.2, zb), (e*w*.29, -D - 1.2, -.3), .13, TIMB)
            xi = rng.uniform(-w*.3, w*.3, 14); G.icicles(np.stack([xi, 0*xi - D - 1.28, 0*xi + zb - .04], -1), rng.uniform(.1, .6, 14), .03)
        if stilts is not None:
            G.boxes("wood", [[0, yy, -.14] for yy in np.linspace(-D, D, 4)], [W + .1, .11, .13], None, .02, TIMB)
            for xx in np.linspace(-W + .2, W - .2, max(3, int(w / 2.3))):
                for yy in (-D + .1, 0, D - .1): post(G, (xx, yy, -.2), stilts - z, .15)
            for xx in np.linspace(-W + .2, W - .2, max(3, int(w / 2.3)))[:-1]: G.beam("wood", (xx, -D + .02, -.3), (xx + w/max(3, int(w/2.3))*.95, -D + .02, WL - z + .5), .09, GREYW)
def post(G, p, zb, r=.15, top=False):
    """round pier post with ice collar at the water line and shells below it. zb is local z of the foot"""
    A, b = G.st[-1]; x, y, z = p; n = max(6, int((z - zb) / .5)); t = np.linspace(0, 1, n); k = rng.normal(0, .06, 2); G.tube("wood", np.stack([x + k[0]*t, y + k[1]*t, z + (zb - z)*t], -1), r*(1 + .12*(noise(t*9, t*0 + x*7) - .5)), 9, TIMB); wz = WL - b[2]
    if z > wz > zb:
        G.blob("icicle", (x, y, wz + .16), (r + .13, r + .13, .22), (.7, .8, .9), 8, .25, 1.4, int(rng.integers(99))); m = 22; a = rng.uniform(0, 2*pi, m); zz = wz - rng.uniform(.3, min(4, wz - zb), m) ** 1.0
        for i in range(m): q = rng.uniform(.05, .11); G.blob("stone", (x + np.cos(a[i])*r, y + np.sin(a[i])*r, zz[i]), (q, q, q*1.6), (.035, .045, .075) if rng.random() < .7 else (.45, .42, .36), 4)
    if top: G.blob("snow", (x, y, z - .02), (r + .05, r + .05, .26), (.9, .9, .9), 8, .15, 1, 3, flat=0)
def hull(L, B, fb, n=56, ns=9, off=0.0, tmin=0.0):
    s = np.linspace(0, 1, n); f = np.where(s > .5, 1 - np.clip((s - .5)/.5, 0, 1) ** 2.4, .74 + .26*np.sin(np.clip(s/.5, 0, 1)*pi/2)); sh = fb*(1 + .95*np.clip((s - .4)/.6, 0, 1) ** 2 + .28*np.clip((.35 - s)/.35, 0, 1) ** 2); ke = -.95 + .75*np.clip((s - .78)/.22, 0, 1) ** 2 + .25*np.clip((.2 - s)/.2, 0, 1); rows, tt = [], []
    for k in range(ns):
        for q in (0, .97): t = tmin + (1 - tmin)*(k + q)/ns; o = .035*(1 - q) + off; y = (B/2*f*np.sin(t*pi/2) ** (.62 + .5*np.clip((s - .6)/.4, 0, 1)*(1 - t)) + o*(f > .02)); zz = ke + (sh - ke)*(1 - np.cos(t*pi/2)*(1 - .18*t)); xx = (s - .5)*L + L*.075*np.clip((s - .72)/.28, 0, 1) ** 2*t*1.4 - L*.03*np.clip((.12 - s)/.12, 0, 1)*t; rows.append(np.stack([xx, np.maximum(y, .035), zz], -1)); tt.append((t, k))
    return np.stack(rows, 1), tt, s, sh
def boat(G, L=10.5, B=3.3, fb=1.05, col=WHITE, stripe=BLUE, cab=WHITE, lit=1.0, tree=False, seed=1, sail=True, house_at=.24, bottom=(.17, .03, .022), nets=True):
    r = np.random.default_rng(seed); P, tt, s, sh = hull(L, B, fb); c = np.zeros((*P.shape[:2], 3))
    for j, (t, k) in enumerate(tt): zz = P[:, j, 2]; c[:, j] = np.where((zz < .12)[:, None], bottom, stripe if k == 8 else col)
    for m in (1, -1): Q = P*[1, m, 1]; G.grid("hull", Q if m < 0 else Q[:, ::-1], (c if m < 0 else c[:, ::-1]).reshape(-1, 3), .5)
    T = P[0]; T2 = T*[1, -1, 1]; k = len(T); G.add("hull", np.concatenate([T, T2]), np.array([[i, i + 1, k + i + 1, k + i] for i in range(k - 1)]), np.concatenate([c[0], c[0]]), .4, False)
    I, _, _, _ = hull(L, B, fb, tmin=.55, off=-.12)
    for m in (1, -1): Q = I*[1, m, 1]; G.grid("hull", Q if m > 0 else Q[:, ::-1], (.30, .27, .22), .6)
    zd = sh - .58; b_ = np.maximum(P[:, -1, 1] - .16, .02); v = np.linspace(-1, 1, 13); D = np.stack([np.repeat(P[:, -1, 0][:, None], 13, 1) - .05, b_[:, None]*v, zd[:, None] + .06*(1 - v**2)], -1); G.grid("wood", D[1:-1], GREYW)
    ds = .06 + .30*fbm(D[..., 0]*.9 + seed*5, D[..., 1]*.9, 4, seed)*(1 + .9*np.abs(v)**3); ds *= sm(0, .06, s)[:, None]*(1 - sm(.93, 1, s))[:, None]; G.grid("snow", D[1:-1] + np.stack([0*ds, 0*ds, ds], -1)[1:-1], (.9, .9, .9))
    for m in (1, -1):
        rail = P[:, -1]*[1, m, 1] + [0, -m*.05, .03]; G.tube("trim", rail, .065, 7, (.20, .12, .06)); G.tube("trim", P[:, 12]*[1, m, 1] + [0, m*.03, 0], .05, 6, (.12, .075, .04)); q = rail[3:-3] + np.stack([0*rail[3:-3, 0], 0*rail[3:-3, 0], .06 + .05*noise(rail[3:-3, 0]*2 + seed, 0*rail[3:-3, 0] + m)], -1); G.tube("snow", q, .075 + .03*noise(q[:, 0]*3, q[:, 0]*0 + 2 + seed), 7, (.9, .9, .9))
        for xk in (.22, .42, .62): i = int(xk*55); p = P[i, -1]*[1, m, 1]; G.lathe; G.blob("rope", p + [0, m*.17, -.45], (.13, .13, .28), (.16, .12, .08), 7); G.rope("rope", p, p + [0, m*.15, -.2], .02, 0, 4)
        n = 26; xi = r.integers(3, 52, n); G.icicles(P[xi, -1]*[1, m, 1] + np.stack([r.uniform(-.1, .1, n), 0*xi + m*.05, 0*xi - .02], -1), r.uniform(.06, .42, n), .024)
    st = P[-1]; G.tube("trim", st + [[.04, 0, .0]] , .09, 7, (.13, .08, .045)); G.beam("wood", st[-1] + [-.02, 0, -.2], st[-1] + [.05, 0, .42], .15, TIMB); G.blob("snow", st[-1] + [.05, 0, .42], (.13, .13, .15), (.9, .9, .9), 7)
    i = int(house_at*55); xh = P[i, -1, 0]; z0 = zd[i]; hl, hb, hh = L*.21, B*.56, 2.05
    with G.push(None, (xh, 0, z0)):
        siding(G, (-hl/2, -hb/2), (hl/2, -hb/2), 0, lambda q: hh, cab, .17); siding(G, (hl/2, hb/2), (-hl/2, hb/2), 0, lambda q: hh, cab, .17); siding(G, (hl/2, -hb/2), (hl/2, hb/2), 0, lambda q: hh + .08, cab, .17); siding(G, (-hl/2, hb/2), (-hl/2, -hb/2), 0, lambda q: hh, cab, .17); G.box("trim", (0, 0, hh/2), (hl - .08, hb - .08, hh - .04), None, .01, (.03, .03, .03)); G.box("trim", (0, 0, hh + .05), (hl + .35, hb + .3, .08), None, .03, stripe); G.slab((-hl/2 - .15, -hb/2 - .13, hh + .09), (hl + .3, 0, 0), (0, hb + .26, 0), .42, .08, seed)
        for sd in (0, pi):
            for q in (-.27, .27): c_ = Rz(sd) @ np.array([q*hl, -hb/2 - .04, hh*.70]); window(G, c_, sd, hl*.36, .62, lit, (.24, .14, .07), 1, 1, True, "")
        for q in (-.3, 0, .3): window(G, (hl/2 + .04, q*hb, hh*.72), pi/2, hb*.26, .62, lit, (.24, .14, .07), 1, 1, False, "")
        G.icicles(np.stack([r.uniform(-hl/2, hl/2, 16), np.where(r.random(16) < .5, -1, 1)*(hb/2 + .14), 0*np.arange(16) + hh + .02], -1), r.uniform(.05, .35, 16), .024); G.tube("iron", [(-.2, .3, hh), (-.2, .3, hh + 1.1)], .09, 9); G.blob("snow", (-.2, .3, hh + 1.1), (.13, .13, .1), (.9, .9, .9), 6); G.tube("iron", [(.3, 0, hh), (.3, 0, hh + 1.5)], .025, 6); G.blob("bulb", (.3, 0, hh + 1.5), .05, (1, .75, .45), 6)
    im = int(.60*55); xm = P[im, -1, 0]; hm = L*.80; zt = zd[im] + hm; G.tube("wood", [(xm, 0, zd[im] - .1), (xm - .02, 0, zd[im] + hm*.5), (xm - .06, 0, zt)], [.12, .10, .055], 9, (.24, .15, .08)); G.blob("trim", (xm - .06, 0, zt + .05), .085, WHITE, 6); zb = zd[im] + 1.95; e = np.array([xm - L*.36, .12, zb + .55]); G.tube("wood", [(xm, 0, zb), e], [.075, .05], 8, (.24, .15, .08))
    if sail: t = np.linspace(.04, .96, 40); Q = np.array([xm, 0, zb])*(1 - t)[:, None] + e*t[:, None] + [0, 0, .17]; G.tube("cloth", Q, .15 + .05*np.sin(t*62) + .05*noise(t*14, 0*t + seed), 10, (.33, .16, .09) if seed % 2 else (.42, .38, .30)); G.tube("snow", Q + [0, 0, .11], .10 + .06*noise(t*9, 0*t + seed + 4), 7, (.9, .9, .9)); [G.tube("rope", np.stack([0*a_ + Q[k_, 0], Q[k_, 1] + .2*np.cos(a_), Q[k_, 2] - .06 + .24*np.sin(a_)], -1), .018, 4) for k_ in (4, 11, 18, 25, 32, 37) for a_ in [np.linspace(0, 2*pi, 12)]]
    top = np.array([xm - .06, 0, zt - .1]); rc = (.10, .085, .07); G.rope("rope", top, st[-1] + [0, 0, .3], .018, .06, 12, 4, rc); G.rope("rope", top, P[1, -1]*[1, 0, 1], .018, .10, 12, 4, rc); G.rope("rope", top - [0, 0, .5], e, .015, .03, 8, 4, rc)
    for m in (1, -1):
        f = [P[im + o, -1]*[1, m, 1] for o in (-4, -1, 2)]
        for q in f: G.rope("rope", top - [0, 0, L*.12], q, .017, .02, 8, 4, rc)
        for t in np.linspace(.08, .72, 11): G.rope("rope", f[0]*(1 - t) + (top - [0, 0, L*.12])*t, f[2]*(1 - t) + (top - [0, 0, L*.12])*t, .012, .015, 5, 4, rc)
    G.beam("wood", (xm - .1, -L*.075, zd[im] + hm*.72), (xm - .1, L*.075, zd[im] + hm*.72), .08, (.2, .13, .07)); G.box("wood", (xm + L*.11, 0, zd[im] + .28), (1.0, .9, .5), None, .03, TIMB); G.slab((xm + L*.11 - .5, -.45, zd[im] + .53), (1.0, 0, 0), (0, .9, 0), .30, .08, seed + 2)
    if nets: netheap(G, (xm - L*.16, .1, zd[im] + .12), (.75, .62, .55), seed)
    if tree:                                                          # the fir at the mast top, with its lights
        trees.append((G, np.array([xm - .06, 0, zt - .35]), 2.5))
    return dict(mast=(xm - .06, 0, zt), bow=st[-1], stern=P[0, -1], beam=B)
def netheap(G, c, r, seed=1, col=(.10, .15, .13)):
    q = np.random.default_rng(seed + 40); G.blob("rope", c, r, tuple(.35*np.array(col)), 12, .3, 1.6, seed, flat=-.05)
    for k in range(34):
        t = np.linspace(0, 2*pi*q.uniform(.3, .8), 22) + q.uniform(0, 7); el = q.uniform(.15, 1.35) + .18*np.sin(t*3 + k); R = 1.02 + .08*q.random(); G.tube("rope", np.stack([np.cos(t)*np.cos(el)*r[0]*R, np.sin(t)*np.cos(el)*r[1]*R, np.sin(el)*r[2]*R], -1) + c, .022, 4, col)
    for k in range(9): a = q.uniform(0, 7); el = q.uniform(.1, 1.2); G.blob("paint", np.array(c) + [np.cos(a)*np.cos(el)*r[0]*1.1, np.sin(a)*np.cos(el)*r[1]*1.1, np.sin(el)*r[2]*1.08], (.09, .09, .075), (.45, .16, .04), 6)
def netwall(G, p, q, h, cell=.22, sag=.35, col=(.12, .14, .12)):
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); n = int(L/cell); m = int(h/cell); u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"); s_ = sag*np.abs(np.sin(u*pi*3)); P = p + (q - p)*u[..., None]; P[..., 2] -= v*h*(1 - .22*np.abs(np.sin(u*pi*3))) + s_*(1 - v)*.6; o = np.cross((q - p)/L, [0, 0, 1.0]); P += o*(.14*np.sin(u*21 + v*3)*(.3 + v))[..., None]
    for i in range(n): G.tube("rope", P[i], .011, 3, col, False)
    for j in range(m): G.tube("rope", P[:, j], .011 if j else .03, 3, col, False)
    for i in range(0, n, 3): G.blob("paint", P[i, 0], (.07, .07, .055), (.5, .2, .05), 5)
def barrel(G, p, h=.9, r=.32, col=TIMB, snow=True):
    with G.push(Rz(rng.uniform(0, 6)), p):
        t = np.linspace(-1, 1, 9); G.lathe("wood", [(0, .01)] + [(r*(1 - .16*q*q), h*(q + 1)/2) for q in t] + [(r*.78, h), (r*.78, h - .05), (0, h - .05)], 18, col, .04); [G.lathe("iron", [(r*(1 - .16*q*q) + .012, h*(q + 1)/2 - .03), (r*(1 - .16*q*q) + .014, h*(q + 1)/2 + .03)], 18) for q in (-.75, -.3, .3, .75)]
        if snow: G.blob("snow", (0, 0, h - .06), (r*.86, r*.86, .26), (.9, .9, .9), 9, .1, 1, 5, flat=0)
def crate(G, p, s=(.9, .6, .5), yaw=0, col=GREYW, snow=True):
    with G.push(Rz(yaw), p):
        n = max(2, int(s[2]/.16)); z = (np.arange(n) + .5)*s[2]/n
        for sx, sy, L, a in ((0, -1, s[0], 0), (0, 1, s[0], 0), (-1, 0, s[1], pi/2), (1, 0, s[1], pi/2)): G.boxes("wood", np.stack([0*z + sx*s[0]/2, 0*z + sy*s[1]/2, z], -1), [L/2, .018, s[2]/n/2 - .012], Rz(a), .008, col)
        G.boxes("wood", [[a*s[0]/2*.95, b*s[1]/2*.95, s[2]/2] for a in (-1, 1) for b in (-1, 1)], [.035, .035, s[2]/2], None, .01, col); G.box("wood", (0, 0, s[2]*.45), (s[0]*.94, s[1]*.94, s[2]*.8), None, .01, tuple(.5*np.array(col)))
        if snow: G.slab((-s[0]/2, -s[1]/2, s[2]*.86), (s[0], 0, 0), (0, s[1], 0), .24, .07, int(rng.integers(99)))
def coil(G, p, r=.33, n=5, col=(.30, .23, .13)):
    t = np.linspace(0, 2*pi*n, 26*n); G.tube("rope", np.stack([p[0] + r*np.cos(t)*(1 - .02*np.sin(t*.7)), p[1] + r*np.sin(t), p[2] + .035 + .065*t/(2*pi)], -1), .035, 5, col); G.blob("snow", (p[0], p[1], p[2] + .02), (r*.9, r*.9, .2), (.9, .9, .9), 8, .2, 1, 2, flat=0)
def rail(G, pts, h=1.0, col=GREYW):
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); n = max(1, round(L/1.7))
        for k in range(n + 1): q = a + (b - a)*k/n; G.beam("wood", q - [0, 0, .1], q + [rng.normal(0, .02), rng.normal(0, .02), h], .09, col); G.blob("snow", q + [0, 0, h], (.085, .085, .10), (.9, .9, .9), 6, .1, 1, k)
        for hh in (h - .06, h*.5): G.beam("wood", a + [0, 0, hh], b + [0, 0, hh], .06, col, .09)
        t = np.linspace(.01, .99, max(6, int(L/.18)))[:, None]; q = a + (b - a)*t + [0, 0, h + .01]; G.tube("snow", q, .045 + .035*noise(q[:, 0]*2.1, q[:, 1]*2.1 + 5), 6, (.9, .9, .9))
def stairs(G, a, b, w=1.1, rails=True):
    a, b = np.array(a, float), np.array(b, float); d = b - a; n = max(3, int(abs(d[2])/.19)); hd = np.array([d[0], d[1], 0]); hd /= np.linalg.norm(hd); sd = np.array([-hd[1], hd[0], 0]); R = np.stack([sd, hd, [0, 0, 1.0]], 1); t = (np.arange(n) + .5)/n; P = a + d*t[:, None]; run = np.linalg.norm(d[:2])/n; G.boxes("wood", P, [w/2, run*.56, .03], R, .01, GREYW)
    for p in P: G.slab(p - sd*w/2 - hd*run*.5 + [0, 0, .03], sd*w, hd*run*.95, .13, .12, int(rng.integers(50)))
    for e in (-1, 1):
        G.beam("wood", a + sd*e*w/2 - [0, 0, .12], b + sd*e*w/2 - [0, 0, .12], .06, TIMB, .22)
        if rails: G.beam("wood", a + sd*e*w/2 + [0, 0, .9], b + sd*e*w/2 + [0, 0, .9], .06, GREYW); [G.beam("wood", a + d*q + sd*e*w/2 - [0, 0, .1], a + d*q + sd*e*w/2 + [0, 0, .9], .07, GREYW) for q in np.linspace(.02, .98, max(2, int(n/5) + 1))]; q = a + d*np.linspace(0, 1, 16)[:, None] + sd*e*w/2 + [0, 0, .95]; G.tube("snow", q, .05 + .02*noise(q[:, 0]*3, q[:, 1]*3), 6, (.9, .9, .9))
def codrack(G, c, yaw, w=5.0, h=2.9, seed=3):
    with G.push(Rz(yaw), c):
        for x in np.linspace(-w/2, w/2, 3):
            for e in (-1, 1): G.beam("wood", (x, e*1.0, 0), (x + rng.normal(0, .05), -e*.15, h + .3), .10, GREYW)
        lv = [(0, h), (-.42, h*.72), (.42, h*.72)]
        for y, z in lv:
            G.tube("wood", [(-w/2 - .4, y, z), (0, y, z - .04), (w/2 + .4, y, z)], .05, 6, GREYW); q = np.stack([np.linspace(-w/2 - .35, w/2 + .35, 30), 0*np.arange(30) + y, 0*np.arange(30) + z + .05], -1); G.tube("snow", q, .045 + .02*noise(q[:, 0]*3, q[:, 0]*0 + z), 6, (.9, .9, .9))
            for x in np.arange(-w/2 + .1, w/2, .155):
                for e in (-1, 1): L = rng.uniform(.5, .72); t = np.linspace(0, 1, 8); r = .068*np.array([.35, .25, .55, .85, 1.0, .95, .7, .15]); G.tube("rope", np.stack([x + rng.normal(0, .012) + .02*np.sin(t*3), y + e*(.05 + .05*t), z - .03 - L*t], -1), r, 5, np.array((.33, .28, .20))*rng.uniform(.6, 1.25)); G.add("rope", [(x - .07, y + e*.05, z + .03), (x + .07, y + e*.05, z + .03), (x, y + e*.05, z - .12)], [[0, 1, 2]], (.3, .25, .18))
def laundry(G, a, b, seed=2):
    a, b = np.array(a, float), np.array(b, float); G.rope("rope", a, b, .014, .22, 18, 4, (.4, .38, .33)); q = np.random.default_rng(seed); d = (b - a); L = np.linalg.norm(d); d = d/L; o = np.cross(d, [0, 0, 1.0]); x = .35
    while x < L - .8:
        w = q.uniform(.45, .95); h = q.uniform(.6, 1.15); t = np.linspace(0, 1, 10); u, v = np.meshgrid(t, np.linspace(0, 1, 12), indexing="ij"); sg = .22*4*((x + u*w)/L)*(1 - (x + u*w)/L); P = a + d*(x + u*w)[..., None] + np.stack([0*u, 0*u, -sg - v*h], -1) + o*((.05*np.sin(u*9 + x) + q.normal(0, .08)*v)*(.3 + v))[..., None]; P[..., 2] += .03*np.sin(u*13)*v
        c = [(.55, .55, .52), (.42, .05, .04), (.12, .18, .30), (.55, .5, .4), (.5, .5, .5)][q.integers(5)]; G.grid("cloth", P, c); xi = a + d*(x + q.uniform(0, 1, 4)*w)[:, None]; xi[:, 2] = P[..., -1, 2].mean() + .03; G.icicles(xi, q.uniform(.05, .22, 4), .016); x += w + q.uniform(.08, .3)
def sledge(G, p, yaw, tilt=0, gifts=True):
    with G.push(Rz(yaw) @ Rx(tilt), p):
        for e in (-1, 1): t = np.linspace(0, 1, 16); G.tube("wood", np.stack([-.8 + 1.7*t, 0*t + e*.26, .03 + .35*np.clip((t - .72)/.28, 0, 1)**2], -1), .028, 6, (.25, .12, .05)); [G.beam("wood", (x, e*.26, .04), (x, e*.24, .28), .04, (.25, .12, .05)) for x in (-.6, 0, .45)]
        G.boxes("wood", [[-.1, y, .30] for y in np.linspace(-.26, .26, 5)], [.72, .045, .015], None, .006, (.32, .16, .07))
        if gifts:
            for x, y, w, d, h, c in ((-.45, 0, .42, .4, .34, (.40, .03, .025)), (.1, .02, .5, .36, .26, (.05, .16, .09)), (-.1, .0, .3, .3, .52, (.42, .30, .10))): G.box("cloth", (x, y, .32 + h/2), (w, d, h), Rz(x), .02, c); G.box("cloth", (x, y, .32 + h/2), (w + .012, .05, h + .012), Rz(x), .006, (.7, .62, .45)); G.box("cloth", (x, y, .32 + h/2), (.05, d + .012, h + .012), Rz(x), .006, (.7, .62, .45))
def cat(G, p, yaw, col=(.035, .03, .028)):
    with G.push(Rz(yaw), p):
        G.blob("rope", (0, 0, .16), (.12, .15, .18), col, 10, .06); G.blob("rope", (0, -.08, .37), (.085, .09, .08), col, 9); [G.add("rope", [(e*.03, -.09, .42), (e*.085, -.08, .41), (e*.065, -.075, .50), (e*.055, -.04, .42)], [[0, 1, 2], [1, 3, 2], [3, 0, 2]], col, None, False) for e in (-1, 1)]; t = np.linspace(0, 1, 14); G.tube("rope", np.stack([.10 + .16*np.sin(t*3), .05 - .22*t, .05 - .30*t**2], -1), .028, 6, col)
def gull(G, p, yaw):
    with G.push(Rz(yaw), p): G.blob("trim", (0, 0, .23), (.24, .11, .11), (.62, .62, .62), 10, R=Ry(-.18)); G.blob("trim", (-.05, 0, .28), (.27, .115, .07), (.22, .24, .27), 9, R=Ry(-.12)); G.blob("trim", (.2, 0, .37), (.085, .07, .075), (.65, .65, .65), 8); G.tube("trim", [(.26, 0, .37), (.37, 0, .345)], [.025, .008], 6, (.6, .35, .05)); [G.tube("trim", [(.02, e*.04, .14), (.02, e*.04, 0)], .010, 5, (.6, .4, .1)) for e in (-1, 1)]; G.add("trim", [(-.25, -.05, .24), (-.25, .05, .24), (-.44, 0, .21)], [[0, 1, 2]], (.05, .05, .05))
def fir(h, seed, name, c, mats, lights=False):
    """a small fir with snow on its boughs; origin at the foot"""
    G = Geo(); q = np.random.default_rng(seed); G.tube("wood", [(0, 0, -.2), (0, 0, h*.5), (0, 0, h)], [h*.022, h*.014, .01], 7, TIMB); nw = int(9 + h*2.2); N_ = []
    for k in range(nw):
        f = k/nw; z = h*(.08 + .90*f**.93); R = h*.27*(1 - f)**.82 + .05; nb = max(5, int(11 - 5*f)); a0 = q.uniform(0, 7)
        for b in range(nb):
            a = a0 + 2*pi*b/nb + q.normal(0, .14); L = R*q.uniform(.78, 1.12); d = np.array([np.cos(a), np.sin(a), 0]); t = np.linspace(0, 1, 7); dr = (.10 + .30*(1 - f))*L; B = d*(L*t)[:, None]; B[:, 2] = z - dr*t**1.3 + .12*L*t**3; G.tube("wood", B, np.linspace(.02, .006, 7)*h/5, 4, TIMB); n = int(26 + 34*(1 - f)*min(1.6, h/4)); u = q.uniform(.08, 1, n)**.8; p = np.stack([np.interp(u, t, B[:, i]) for i in range(3)], -1); sd = np.array([-d[1], d[0], 0])*np.where(q.random(n) < .5, -1, 1)[:, None]; ln = L*.30*(1.12 - u*.75)*q.uniform(.7, 1.2, n); dd = sd*q.uniform(.5, 1, n)[:, None] + d*q.uniform(.35, .9, n)[:, None] + np.stack([0*u, 0*u, q.uniform(-.35, .12, n)], -1); dd /= np.linalg.norm(dd, axis=1)[:, None]; w = np.cross(dd, [0, 0, 1.0]); w /= np.linalg.norm(w, axis=1)[:, None]; w = w*(ln*.17)[:, None]; e = p + dd*ln[:, None]; m = p + dd*ln[:, None]*.45; up_ = np.array([0, 0, 1])*(ln*.07)[:, None]
            G.add("fir", np.stack([p, m + w, e, m - w, m + up_], 1).reshape(-1, 3), (np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])[None] + (np.arange(n)*5)[:, None, None]).reshape(-1, 3), (.03, .07, .03), np.repeat(q.random(n), 5), False)
            if q.random() < .8: s0 = q.uniform(.25, .5); s1 = q.uniform(.8, 1.0); tt = np.linspace(s0, s1, 7); g = np.stack([np.interp(tt, t, B[:, i]) for i in range(3)], -1); wd = L*.17*np.sin(np.linspace(.35, 2.8, 7)); [G.blob("snow", g[i] + [0, 0, .015*h/3], (wd[i]*q.uniform(.8, 1.2) + .02, wd[i] + .02, .05 + wd[i]*.30), (.9, .9, .9), 5, .22, 1.6, int(q.integers(99))) for i in range(1, 7, 2)]
            if lights and q.random() < .55: G.blob("bulb", B[5] + [0, 0, -.05], .055, [(1, .55, .2), (1, .12, .05), (.25, .8, .35), (1, .7, .35), (.3, .5, 1)][q.integers(5)], 6)
    G.blob("snow", (0, 0, h*.985), (.05*h/3, .05*h/3, .12*h/3), (.9, .9, .9), 6)
    if lights: st = np.array([[np.cos(a)*(.20 if i % 2 == 0 else .08), 0, np.sin(a)*(.20 if i % 2 == 0 else .08) + h + .12] for i, a in enumerate(np.arange(10)*pi/5 + pi/2)]); G.add("bulb", np.concatenate([st, [[0, -.05, h + .12], [0, .05, h + .12]]]), [[i, (i + 1) % 10, 10] for i in range(10)] + [[(i + 1) % 10, i, 11] for i in range(10)], (1, .62, .25), None, False)
    return G
