"""boots with sole, straps, buckles and the wrap above the ankle"""
from kit import *
from torso import gsurf, buckle, dot
BM_ = dict(boot=0, sole=1, leather=2, brass=3, wrap=4)
def sections():
    """closed rings of 32 points from the top of the shaft round the heel to the toe; point 0 = front or top"""
    X = .2; n = 32; an = np.arange(n) * 2 * np.pi / n; R = []
    def el(c, up, wd, a_f, a_b, w, pf=2.2, pb=2.4):
        co, si = np.cos(an), np.sin(an); p = np.where(co > 0, pf, pb); r = 1 / (np.abs(co) ** p + np.abs(si) ** p) ** (1 / p)
        return c + np.outer(co * r * np.where(co > 0, a_f, a_b), up) + np.outer(si * r * w, wd)
    side = A(1, 0, 0)
    for z, y, f, bk, w in ((.236, .006, .062, .058, .060), (.215, .004, .061, .056, .059), (.190, .002, .060, .053, .057), (.165, -.001, .061, .053, .055)): R.append(el(A(X - .002, y, z), A(0, -1, 0), side, f, bk, w))
    pv = A(X, -.092, .150)
    for al, D_, d0, w in ((4, .150, .026, .0530), (18, .158, .022, .0515), (34, .172, .020, .0495), (50, .176, .018, .0480), (66, .160, .017, .0465), (80, .142, .016, .0460)):
        t = math.radians(al); dr = A(0, math.cos(t), -math.sin(t)); m_ = (D_ + d0) / 2; h = (D_ - d0) / 2; R.append(el(pv + dr * m_, -dr, side, h, h, w, 2.1, 2.3 + 1.2 * al / 80))
    for y, top, w, x in ((-.098, .128, .0465, 0), (-.122, .113, .0490, .001), (-.148, .099, .0520, .002), (-.174, .088, .0535, .002), (-.200, .080, .0525, .001), (-.224, .073, .0485, -.001), (-.244, .064, .0410, -.003), (-.258, .053, .0300, -.005), (-.266, .040, .0140, -.006)):
        zb = .018; c = (top * .42 + zb * .58); R.append(el(A(X + x, y, c), A(0, 0, 1), side, top - c, c - zb, w, 2.25, 4.0))
    return np.array(R)
def boot_w(m):
    """skin: shin, foot, toes"""
    y, z = m.V[:, 1], m.V[:, 2]; m.W = np.zeros((len(m.V), len(BONES)), np.float32)
    c = sm(z + .25 * (y + .04), .085, .165); t = sm(-y, .125, .172) * (1 - c)
    m.W[:, BI['calf_l']] = c; m.W[:, BI['ball_l']] = t; m.W[:, BI['foot_l']] = 1 - c - t; return m
def boots():
    R = sections(); k0, n = R.shape[:2]
    # finer rows
    P = np.stack([catmull(R[:, j], 4) for j in range(n)], 1); S = gsurf(P, False, True); out = []; K = len(P); kk = lambda i: i * 4 / (K - 1)
    # drawn folds at the ankle
    m = grid(P, False, True, 0); m = orient_open(m, P); u = m.a['u'] * (K - 1) / 4; v = m.a['v']; fr = np.cos(v * 2 * np.pi)
    f = sum(h * np.exp(-((u - c - .5 * np.abs(np.sin(v * 2 * np.pi)) * s) / .34) ** 2) for c, h, s in ((4.3, .0045, 1), (5.7, .005, -.6), (7.1, .0045, -1.2), (2.7, .003, 1))) * sm(np.abs(np.sin(v * 2 * np.pi)) + .25 * fr, .15, .8)
    m.V += m.normals() * f[:, None]; m = subdiv(m); m.F.append(tuple(border(m, -1))); m.C.append(0); m.set('lw', 1.05); out.append(m); body_ = m
    # toe cap, a second skin with an edge; heel counter
    ang = lambda a: a / 360.
    out.append(crease_lines(panel(lambda a, b_, h: S(a, b_, h), kk(13.0), kk(17.9), ang(-112), ang(112), .0035, .0016, 10, 20, bm=(.6, .3), C=2, base=-.001, shape=lambda s, t: (s - (1 - s) * .16 * (1 - (2 * np.abs(t - .5)) ** 2), t)), 34, .7))
    out.append(crease_lines(panel(lambda a, b_, h: S(a, b_, h), kk(4.8), kk(9.0), ang(118), ang(242), .0032, .0016, 10, 12, bm=(.6, .3), C=2, base=-.001), 34, .6))
    # straps: two over the instep, one round the shaft
    def strap(k, wd, a0, a1, h=.0055, bk=62, tail=None, skew=0.):
        q = lambda a: k + skew * np.sin(a * 2 * np.pi); half = wd / 2
        L = np.linalg.norm(S(np.array([kk(k + .5)]), np.array([.25])) - S(np.array([kk(k - .5)]), np.array([.25]))); hh = half / max(L, .008)
        Sk = lambda u_, v_, h_=0.: S(np.clip(kk(q(np.asarray(v_)) + np.asarray(u_)), 0, 1), v_, h_)
        out.append(crease_lines(panel(Sk, -hh, hh, ang(a0), ang(a1), h, .0014, 3, 30, bm=(L, .3), C=2, base=-.002), 34, .6))
        c = ang(bk); g = np.linalg.norm(S(np.array([kk(k)]), np.array([c + .02])) - S(np.array([kk(k)]), np.array([c - .02]))) / .04
        Sm = lambda x, y, h_=0.: Sk(np.asarray(y) / L, c + np.asarray(x) / g, h_)
        out.append(buckle(Sm, 0, 0, .027, wd * 1.42, .0027, False, h + .001, C=3)); out.append(tube(Sm(np.array([-.013, -.003, .009]), np.zeros(3), h + np.array([.001, .0035, .0025])), circ(.002, 6), C=3))
        out.append(crease_lines(panel(Sk, -hh * 1.25, hh * 1.25, c + .020 / g, c + .028 / g, h + .0025, .0012, 2, 4, bm=(L, .3), C=2), 34, .5))
        for i in range(3): out.append(dot(lambda x, y, h_=0.: Sm(x, y, h_), -.024 - .010 * i, 0, .0016, h + .0002, 3))
    strap(10.6, .021, -104, 104, bk=66); strap(7.0, .021, -142, 142, bk=78); strap(1.75, .023, -180, 180, bk=86)
    # rolled top edge
    top = P[1]; out.append(tube(top, circ(.0052, 8), closed=True, C=2))
    # tongue seam and side seam
    for a in (34, -34): out.append(polyline(S(np.linspace(kk(8.6), kk(12.7), 24), np.full(24, ang(a)) - .012 * a / 34 * np.linspace(0, 1, 24), .0006), .8, .12))
    out.append(polyline(S(np.full(30, kk(13.45)) - .16 * (kk(17.9) - kk(13)) * (1 - np.linspace(-1, 1, 30) ** 2), np.linspace(ang(-100), ang(100), 30), .0042), .5, .1))
    # sole: outline from the footprint
    low = [(p[:, 0].min(), p[:, 0].max(), p[:, 1].mean()) for p in R[10:]]
    ys = np.array([.059, .053, .038, .010, -.030, -.070] + [q[2] for q in low] + [-.274]); w = np.array([.010, .030, .041, .0435, .0415, .0420] + [(q[1] - q[0]) / 2 for q in low] + [.004]); cx = np.array([.2] * 6 + [(q[0] + q[1]) / 2 for q in low] + [.194])
    L_ = catmull(np.stack([cx + w, ys], 1), 5); R_ = catmull(np.stack([cx - w, ys], 1), 5)[::-1]; O = np.concatenate([L_, R_]); O = resample(O, 120, True); c = O.mean(0); d = np.gradient(np.concatenate([O[-2:], O, O[:2]]), axis=0)[2:-2]; nn = unit(np.stack([d[:, 1], -d[:, 0]], 1)); nn *= np.sign((nn * (O - c)).sum(1).mean())
    notch = (np.arange(120) % 6 < 2).astype(float); y = O[:, 1]; spring = .012 * sm(-y, .20, .275) ; arch = .010 * sm(np.abs(y + .035), .040, .022)
    def rg(off, z, nt=0.): q = O + nn * (off - nt * notch)[:, None]; return np.concatenate([q, (z + spring + (arch if False else 0))[:, None]], 1)
    f0 = np.full(120, 1.); rows = [rg(-.014 * f0, .030 * f0), rg(.0015 * f0, .0275 * f0), rg(.0050 * f0, .024 * f0), rg(.0065 * f0, .0145 * f0), rg(.0045 * f0, .0125 * f0), rg(.0055 * f0, .0115 * f0, .005), rg(.0050 * f0, .0005 + arch, .006), rg(-.006 * f0, 0 * f0 + arch)]
    s = grid(np.array(rows), False, True, 1); s.F += [tuple(range(7 * 120, 8 * 120))]; s.C.append(1); s = orient(s); s.C = [1 if (np.mean([f[0] // 120, f[2] // 120]) > .5) else 0 for f in s.F]; s.C[-1] = 1; out.append(crease_lines(s, 38, .7))
    for x in out: boot_w(x)
    # wrap above the ankle: overlapping turns of cloth
    th = np.arange(36) * 2 * np.pi / 36; ctr = lambda z: A(interp(z, [.07, .51], [.2, .154]), interp(z, [.07, .2, .35, .51], [-.006, .003, .006, -.02])); wr = []
    for i in range(4):
        z0 = .214 + i * .0235; til = .010 * (-1) ** i + .004; rows = []
        for q, r in ((-.016, .0525), (-.0155, .0572), (-.006, .0590), (.008, .0588), (.016, .0560), (.0165, .0520)):
            z = z0 + q + til * np.cos(th + .6 * i); C_ = np.array([np.append(ctr(zz), zz) for zz in z]); rr = r + .0012 * i + .0010 * np.sin(5 * th + i * 2); rows.append(C_ + np.stack([np.cos(th) * rr, np.sin(th) * rr * 1.04, 0 * th], 1))
        m = orient(grid(np.array(rows), False, True, 4)); wr.append(crease_lines(m, 40, .5)); t = np.linspace(0, 1, 26); a0 = 1.3 * i + 3.6
        for j in range(3):
            aa = a0 + j * 2.0 + t * .9; zz = z0 + til * np.cos(aa + .6 * i) + .006 * (j - 1) + .004 * (t - .5); C_ = np.array([np.append(ctr(z), z) for z in zz]); wr.append(polyline(C_ + np.stack([np.cos(aa), np.sin(aa) * 1.04, 0 * aa], 1) * (.0596 + .0012 * i), .5, .5))
    for x in wr: x.rigid('calf_l')
    return join(out + wr), P
def border(m, k):
    L = loops(m); z = [m.V[l][:, 2].mean() for l, c in L]; i = int(np.argmin(z)); return L[i][0][::-1]
def orient_open(m, P):
    c = np.repeat(P.mean(1), P.shape[1], 0); return m.flip() if ((m.V - c) * m.normals()).sum() < 0 else m
def resample(P, n, closed=False):
    Q = np.concatenate([P, P[:1]]) if closed else P; d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); keep = np.concatenate([[True], np.diff(d) > 1e-9]); s = np.linspace(0, d[-1], n + 1)[:-1] if closed else np.linspace(0, d[-1], n)
    return interp(s, d[keep], Q[keep])
