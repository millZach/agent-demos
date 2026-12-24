"""gauntlets: teal plates from elbow to finger tips, glowing core, three vents that open"""
from kit import *
from torso import gsurf, buckle, dot, region
GM = dict(teal=0, dark=1, brass=2, leather=3, core=4, vent=5, chip=6, light=7, glove=8)

def frame_hand():
    o = H('hand_l'); k = H('middle_01_l'); ax = unit(k - o); d = 0
    for f in ('index', 'middle', 'ring', 'pinky'):
        a = unit(T_(f + '_01_l') - H(f + '_01_l')); c = unit(T_(f + '_03_l') - H(f + '_03_l')); d = d - (c - a)
    n = np.cross(H('index_01_l') - o, H('pinky_01_l') - o); n = unit(n); n = n if n @ d > 0 else -n
    n = unit(n - (n @ ax) * ax); return o, ax, n, np.cross(ax, n)

def forearm(dor):
    e, w = H('lowerarm_l'), H('hand_l'); a = unit(w - e); L = np.linalg.norm(w - e); d = unit(dor - (dor @ a) * a); s = np.cross(a, d)
    def S(u, v, h=0.):
        """u metres from the elbow, v radians from the back of the arm"""
        u, v, h = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float), np.asarray(h, float))
        R = interp(u, [-.07, -.02, .03, .09, .16, .22, .27], [.066, .064, .0625, .060, .0535, .0465, .044]); p = 2.7
        r = R / (np.abs(np.cos(v)) ** p + np.abs(np.sin(v)) ** p) ** (1 / p) * (1 - .05 * np.cos(2 * v)) + h
        return e + a * u[..., None] + d * (np.cos(v) * r)[..., None] + s * (np.sin(v) * r)[..., None]
    return S, e, a, d, s, L

def scratches(S, u0, u1, v0, v1, h, n, seed, C, vs=.05):
    """small drawn marks: thin light slivers on a plate"""
    g = np.random.default_rng(seed); out = []
    for _ in range(n):
        u, v = g.uniform(u0, u1), g.uniform(v0, v1); l = g.uniform(.006, .017); an = g.uniform(-.5, .5) + .6; w = g.uniform(.00035, .0008); k = np.linspace(-1, 1, 6)
        du, dv = l * np.cos(an) * k / 2, l * np.sin(an) * k / 2 / vs; ww = w * (1 - k ** 2) + 5e-5
        A_ = S(u + du - ww * np.sin(an), v + dv + ww * np.cos(an) / vs, h + .0005); B = S(u + du + ww * np.sin(an), v + dv - ww * np.cos(an) / vs, h + .0005)
        m = grid(np.stack([A_, B]), C=C); m.set('lw', 0); out.append(m)
    return join(out)
def chips(S, u, v0, v1, h, n, seed, C, side=1, vs=.05):
    """bright nicks on an edge that runs along v at u"""
    g = np.random.default_rng(seed); out = []
    for _ in range(n):
        v = g.uniform(v0, v1); l = g.uniform(.003, .008) / vs; k = np.linspace(-1, 1, 5); d = g.uniform(.0012, .0032) * (1 - np.abs(k) ** 1.5) + 2e-4
        m = grid(np.stack([S(np.full(5, u), v + k * l / 2, h + .0005), S(u + side * d, v + k * l / 2, h + .0005)]), C=C); m.set('lw', 0); out.append(m)
    return join(out)

def smooth_line_(P, n):
    for _ in range(n): P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
    return P
def gauntlet(b):
    """left gauntlet; returns the mesh and the offsets of shape key `vents`"""
    o, ax, D, Sd = frame_hand(); S, e, a, d, s, L = forearm(D); out = []; pi = np.pi; B = 'lowerarm_l'; cl = lambda m, w=.8, deg=32: crease_lines(m, deg, w)
    add = lambda m, bone=B, lw=.8, ln=.75, deg=32: (m.rigid(bone), m.set('lw', lw), out.append(crease_lines(m, deg, ln) if ln else m))[0]
    # inner shell with an open, thick rim at the elbow
    v = np.arange(28) * 2 * pi / 28; us = np.array([.085, .045, .0, -.028, -.030, -.024, .0, .06, .12, .18, .236, .240, .239, .228]); hs = np.array([-.036, -.012, -.009, -.008, -.003, .0, .0, .0, .0, .0, .0, -.006, -.014, -.027])
    m = grid(np.array([S(np.full(28, q), v, np.full(28, x)) for q, x in zip(us, hs)]), False, True, GM['dark']); add(orient(m), ln=0)
    # main plate over the back of the arm, running out into an elbow point
    pt = lambda S_, T_q: (S_ - (1 - S_) ** 3 * .52 * (1 - (2 * np.abs(T_q - .5)) ** 1.5) + 0, T_q)
    main = panel(S, .004, .172, -1.12, 1.12, .0085, .0032, 14, 18, shape=pt, bm=(1, .06), C=0); add(main, ln=.9)
    # brass edge along the elbow side of the main plate
    tt = np.linspace(.0, 1, 31); s2, _ = pt(np.zeros(31), tt); P = S(.004 + .168 * s2, -1.12 + 2.24 * tt, np.full(31, .0078)); add(tube(P, rrect(.0075, .0062, .0022, 1), up=P - e - a * ((P - e) @ a)[:, None], C=2), ln=0, lw=.7)
    # raised spine plate with the three vents
    add(panel(S, .020, .166, -.46, .46, .0135, .003, 10, 8, bm=(1, .06), C=0, shape=lambda p, q: (p, .5 + (q - .5) * (1 - .16 * p))), ln=.85)
    flaps = []
    for k in range(3):
        c = .056 + k * .036; w = .40 - .03 * k
        fr_ = panel(S, c - .0125, c + .0125, -w * .92, w * .92, .0150, .0016, 2, 8, bm=(1, .06), C=1); add(fr_, ln=.5, lw=.6)
        g = panel(S, c - .0085, c + .0085, -w * .78, w * .78, .0157, .0008, 2, 6, bm=(1, .06), C=GM['vent']); add(g, ln=0, lw=.4)
        # flap: covers two thirds when shut, lifts round its front edge
        f = panel(S, c - .0095, c + .0060, -w * .84, w * .84, .0192, .0014, 2, 8, bm=(1, .06), C=0, base=.0150); add(f, ln=.7, lw=.7); i0 = sum(len(x.V) for x in out[:-1])
        hinge = S(np.array([c + .0060]), np.array([0.]), np.array([.0165]))[0]; R = np.array(Matrix.Rotation(math.radians(60), 3, Vector(s))); q = (R @ (f.V - hinge).T).T
        if ((q - (f.V - hinge)) @ d).mean() < 0: q = (R.T @ (f.V - hinge).T).T
        flaps.append((i0, hinge + q - f.V))
    # side plates, two each, overlapping
    for sg in (1, -1):
        lo, hi = (1.16, 2.16); r = (lo, hi) if sg > 0 else (-hi, -lo)
        add(panel(S, .100, .226, *r, .0055, .0026, 8, 8, bm=(1, .055), C=0), ln=.8); add(panel(S, -.012, .118, *r, .0085, .003, 8, 8, bm=(1, .06), C=0, shape=lambda p, q: (p + .0 * q, q)), ln=.8)
        for u_, v_ in ((.004, 1.34), (.004, 1.98), (.102, 1.34), (.102, 1.98), (.214, 1.36), (.214, 1.9)): add(dot(lambda x, y, h=0.: S(x, v_ * sg + (y - 0) / .055, h), u_, 0, .0036, .0085 if u_ < .15 else .0055, 2), ln=0, lw=.4)
    # wrist lames and brass cuff
    add(panel(S, .166, .206, -1.10, 1.10, .0068, .0024, 4, 16, bm=(1, .05), C=0), ln=.8); add(panel(S, .198, .232, -1.06, 1.06, .0046, .0022, 4, 16, bm=(1, .048), C=1), ln=.7)
    v = np.arange(32) * 2 * pi / 32; P = S(np.full(32, .238), v, np.full(32, .0022)); add(tube(P, rrect(.0105, .0075, .0025, 1), up=a, closed=True, C=2), ln=0, lw=.7)
    # straps and buckles on the inside of the arm
    for u_ in (.050, .150):
        add(panel(S, u_ - .011, u_ + .011, 1.98, 2 * pi - 1.98, .0072 if u_ > .1 else .0104, .0018, 3, 16, bm=(1, .055), C=3), ln=.55, lw=.7)
        Sm = lambda x, y, h=0.: S(x, pi + np.asarray(y) / .055, h); h_ = .0072 if u_ > .1 else .0104
        add(buckle(Sm, u_, .006, .030, .024, .0026, False, h_ + .001), ln=0, lw=.6); add(tube(Sm(np.full(3, u_), np.array([-.007, .006, .018]), h_ + np.array([.002, .004, .002])), circ(.002, 6), C=2), ln=0, lw=.5)
        for k in range(3): add(dot(Sm, u_, -.018 - k * .010, .0016, h_ + .0003, 1), ln=0, lw=.2)
    out.append(scratches(S, .02, .15, -1.0, -.52, .0086, 4, 3, GM['chip']).rigid(B)); out.append(scratches(S, .02, .15, .52, 1.0, .0086, 5, 5, GM['chip']).rigid(B)); out.append(scratches(S, .01, .10, 1.25, 2.0, .0086, 4, 9, GM['chip']).rigid(B)); out.append(scratches(S, .01, .10, -2.0, -1.25, .0086, 4, 11, GM['chip']).rigid(B))
    out.append(chips(S, .1655, -.40, .40, .0136, 3, 2, GM['chip'], -1).rigid(B)); out.append(chips(S, .1700, .5, 1.05, .0086, 2, 21, GM['chip'], -1).rigid(B)); out.append(chips(S, .1700, -1.05, -.5, .0086, 2, 22, GM['chip'], -1).rigid(B))

    # ---------- hand ----------
    HL = np.linalg.norm(H('middle_01_l') - o); bi, bp = H('index_01_l') - o, H('pinky_01_l') - o; xi, xp = bi @ Sd, bp @ Sd; sg = 1 if xi > xp else -1; h0 = (H('middle_01_l') - o) @ D
    mid = (xi + xp) / 2
    def Hs(u, x, h=0.):
        """back of the hand: u metres from the wrist, x metres across (towards the index finger)"""
        u, x, h = np.broadcast_arrays(np.asarray(u, float), np.asarray(x, float), np.asarray(h, float)); t = u / HL
        z = interp(t, [-.1, .15, .5, .9, 1.2], [.021, .024, .0255, .0215, .015]) - 5.2 * x ** 2 - 60 * np.abs(x) ** 3 + h0 * np.clip(t, 0, 1.2) * .5
        n = unit(D[None] + Sd[None] * (sg * 10.4 * x).reshape(-1, 1)).reshape(*x.shape, 3)
        return o + ax * u[..., None] + Sd * (sg * x + mid * np.clip(t, 0, 1.2))[..., None] + D * z[..., None] + n * h[..., None]
    hb = 'hand_l'
    add(panel(Hs, -.012, .040, -.036, .036, .0042, .0022, 5, 10, C=1, base=-.006), hb, ln=.7)
    add(panel(Hs, .018, HL + .001, -.047, .047, .0080, .003, 9, 12, C=0, base=-.010, shape=lambda p, q: (p - .09 * (2 * np.abs(q - .5)) ** 2 * p, .5 + (q - .5) * (.80 + .20 * sm(p, 0, .6)))), hb, ln=.95)
    # side guard along the little finger edge and the thumb side
    for q0, q1 in ((-.052, -.040), (.040, .052)): add(panel(Hs, .024, HL * .84, q0, q1, .0052, .002, 6, 3, C=1, base=-.018), hb, ln=.6)
    # core with brass ring
    cu = .056; k = 28; an = np.arange(k) * 2 * pi / k; P = Hs(cu + .0205 * np.cos(an), .0205 * np.sin(an), np.full(k, .0088)); add(tube(P, rrect(.0085, .0075, .0022, 1), up=D, closed=True, C=2), hb, ln=0, lw=.8)
    P = Hs(cu + .0262 * np.cos(an), .0262 * np.sin(an), np.full(k, .0076)); add(tube(P, circ(.0022, 6), up=D, closed=True, C=1), hb, ln=0, lw=.5)
    rows = [Hs(cu + .0178 * q * np.cos(an), .0178 * q * np.sin(an), np.full(k, .0085 + .0085 * math.sqrt(1 - q * q))) for q in (1, .92, .78, .58, .32, .0)]; add(orient(weld(grid(np.array(rows), False, True, GM['core']), 1e-6)), hb, ln=0, lw=.4)
    for q in range(4): t_ = q * pi / 2 + pi / 4; add(dot(Hs, cu + .0300 * math.cos(t_), .0300 * math.sin(t_), .0030, .0078, 2), hb, ln=0, lw=.4)
    out.append(scratches(lambda u, v, h: Hs(u, v, h), .030, HL * .9, -.040, -.028, .0081, 3, 31, GM['chip'], 1.).rigid(hb)); out.append(scratches(lambda u, v, h: Hs(u, v, h), .030, HL * .9, .028, .040, .0081, 3, 37, GM['chip'], 1.).rigid(hb))
    # ---------- fingers ----------
    tips = {}
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        r0 = dict(index=.0112, middle=.0118, ring=.0112, pinky=.0100, thumb=.0125)[f]; bs = [f'{f}_0{i}_l' for i in (1, 2, 3)]
        if f == 'thumb':
            pc = o + ax * HL * .6; mt = H(bs[1]); dd = mt - pc; Df = unit(dd * .55 + D * .035)
        else: Df = D
        for i, bn in enumerate(bs):
            p0, p1 = H(bn), T_(bn); 
            if i < 2: p1 = H(bs[i + 1])
            if i == 2: p1 = p0 + (p1 - p0) * 1.12
            t = unit(p1 - p0); l = np.linalg.norm(p1 - p0); dn = unit(Df - (Df @ t) * t); sd = np.cross(t, dn); r = r0 * (1 - .07 * i)
            if i == 0 and f != 'thumb': p0 = p0 + t * .004
            def Fs(u, v, h=0., p0=p0, t=t, dn=dn, sd=sd, r=r, l=l, i=i):
                u, v, h = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float), np.asarray(h, float)); p = 3.6
                rr = r / (np.abs(np.cos(v)) ** p + np.abs(np.sin(v)) ** p) ** (1 / p) * (1.04 - .06 * u / max(l, 1e-6))
                if i == 2: rr = rr * np.sqrt(np.clip(1 - np.clip((u / l - .55) / .62, 0, 1) ** 2.4, .02, 1))
                return p0 + t * u[..., None] + dn * (np.cos(v) * (rr + h))[..., None] + sd * (np.sin(v) * (rr + h))[..., None]
            v = np.arange(14) * 2 * pi / 14; us = np.linspace(-.12, 1.10, 6) * l if i < 2 else np.array([-.12, .2, .55, .8, .98, 1.10, 1.17]) * l
            m = grid(np.array([Fs(np.full(14, q), v, 0.) for q in us]), False, True, GM['dark']); n_ = len(us); m.F += [tuple(range(14)), tuple(range((n_ - 1) * 14, n_ * 14))[::-1]]; m.C += [1, 1]
            m = orient(m); m.C = [8] * len(m.F); add(m, bn, ln=0, lw=.7)
            u0, u1 = (.10, .93) if i < 2 else (.08, 1.02)
            add(panel(Fs, u0 * l, u1 * l, -1.42, 1.42, .0036, .0014, 5, 10, bm=(1, r), C=0, shape=(lambda p, q: (p + .16 * (1 - (2 * np.abs(q - .5)) ** 2) * (1 - p) * -1 * (1 if i else 0), q))), bn, ln=.75, lw=.75)
            # knuckle cap over the joint
            if f != 'thumb' or i > 0:
                big = 1.5 if i == 0 else 1.0; c = H(bn) + (dn * (r * .35) if i else dn * (r * .30)); R = r * (1.22 if i == 0 else 1.08) + .003; th = np.linspace(0, 1, 6); an = np.arange(14) * 2 * pi / 14; rows = []
                for q in th:
                    w_ = math.sin(q * 1.5) ** .72; z_ = math.cos(q * 1.5) ** .62 * .90
                    sq = 1 / (np.abs(np.cos(an)) ** 3.6 + np.abs(np.sin(an)) ** 3.6) ** (1 / 3.6); rows.append(c + t * (np.cos(an) * R * .82 * w_ * sq)[:, None] + sd * (np.sin(an) * R * .98 * w_ * sq)[:, None] + dn * (R * z_ * .98))
                cap_ = orient(weld(grid(np.array(rows), False, True, GM['brass'] if i == 0 else 0), 1e-6)); add(cap_, hb if i == 0 and f != 'thumb' else bn, ln=0, lw=.75)
        tips[f] = p1
    # ---------- glove: the hand itself under the plates ----------
    g = region(b, (((b.V - e) @ a / L) > .72) & (b.V[:, 0] > .3) & (b.V[:, 2] < 1.2) & (wsum(b, 'hand_l', 'thumb_01_l', 'lowerarm_l', 'index_01_l', 'middle_01_l', 'ring_01_l', 'pinky_01_l') > .35)); g = subdiv(g); g.V += g.normals() * .0035; g.C = [8] * len(g.F); g.set('lw', .8); out.append(g)
    # strap across the palm, and the drawn lines of the palm
    bv = g.bvh(); hv = lambda u, x: o + ax * u + Sd * (sg * x + mid * min(max(u / HL, 0), 1)) - D * .12
    def pal(u, x, h):
        q, nn, *_ = bv.ray_cast(Vector(hv(u, x)), Vector(D)); return None if q is None else np.array(q) + np.array(nn) * h
    xs = np.linspace(-.043, .043, 23); rows = []
    for du, h in ((-.0085, -.001), (-.0082, .0022), (-.006, .003), (.006, .003), (.0082, .0022), (.0085, -.001)):
        r = [pal(.052 + du + .10 * abs(x) ** 1.0 * .3, x, h) for x in xs]; ok = [q for q in r if q is not None]; r = [q if q is not None else min(ok, key=lambda w: np.linalg.norm(w - hv(.052, x))) for q, x in zip(r, xs)]; rows.append(smooth_line_(np.array(r), 6))
    st = grid(np.array(rows), C=3); st = st.flip() if (st.normals() @ D).mean() > 0 else st; add(st, hb, ln=.6, lw=.7, deg=20)
    for L in (((.092, -.036), (.084, -.010), (.088, .018), (.100, .036)), ((.078, .040), (.062, .012), (.030, -.002))):
        P = [pal(u, x, .0005) for u, x in catmull(np.array(L), 8)]; P = np.array([q for q in P if q is not None])
        if len(P) > 4: out.append(polyline(P, .7, .5, src=g))
    n = [0]; 
    for x in out: n.append(n[-1] + len(x.V))
    G = join(out); key = np.zeros((len(G.V), 3))
    for i0, dv in flaps: key[i0:i0 + len(dv)] = dv
    return G, key
