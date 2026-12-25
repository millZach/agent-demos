"""corals, plants and animals below the surface"""
from base import *
def branchy(G, mat, p, d, r0, L, depth, r, col, tip, spread=.62, up=.35, shrink=.74, kids=(2, 4), sides=7):
    """a branching coral: every branch bends upward and splits, pale round tips"""
    Q = [np.asarray(p, float)]; d = unit(d); k = 5
    for i in range(k): d = unit(d + r.normal(0, .10, 3) + [0, 0, up * .16]); Q.append(Q[-1] + d * L / k)
    Q = np.array(Q); last = depth == 0; R_ = np.linspace(r0, r0 * (.62 if last else .80), k + 1) * (1 + .10 * r.normal(size=k + 1)); 
    if last: Q = np.r_[Q, [Q[-1] + d * r0 * .45]]; R_ = np.r_[R_, r0 * .22]
    V, F = polytube(Q, R_, sides); f = np.repeat(np.linspace(0, 1, len(Q)), sides)[:, None] ** 2.2 * (1 if last else .10); G.add(mat, V, F, np.asarray(col) * (1 - f) + np.asarray(tip) * f, .5)
    if last: return
    n = int(r.integers(*kids)); X = unit(np.cross(d, [.3, .2, 1])); Y = np.cross(d, X); a0 = r.uniform(0, 6.3)
    for i in range(n): a = a0 + 2 * pi * i / n + r.normal() * .3; s = spread * r.uniform(.6, 1.15); branchy(G, mat, Q[-1] - d * r0 * .3, d * np.cos(s) + (X * np.cos(a) + Y * np.sin(a)) * np.sin(s) + [0, 0, up * .35], r0 * shrink, L * r.uniform(.72, .98), depth - 1, r, col, tip, spread, up, shrink, kids, sides)
PV = []
def protos(c, mt):
    """one object per kind and colour; returns the lists of indices per family. All about 1 m wide, standing at z = 0"""
    K = {}; names = []
    def done(fam, G): i = len(names); V_ = np.concatenate([np.concatenate(d_['V']) for d_ in G.b.values()]); PV.append(V_[np.unique(np.r_[np.argsort(-np.linalg.norm(V_ * [1, 1, .7], axis=1))[:len(V_) // 3][::max(1, len(V_) // 700)], [V_[:, a_].argmax() for a_ in (0, 1, 2)], [V_[:, a_].argmin() for a_ in (0, 1)]])]); nm = f"p{i:02d} "; names.append(nm); [o for o in G.build(c, mt, nm).values()]; K.setdefault(fam, []).append(i)
    r = np.random.default_rng(21)
    for i, col in enumerate(((.50, .30, .045), (.16, .27, .085), (.60, .15, .055))): G = Geo(); G.blob("brain", (0, 0, .16), (.52, .50, .42), col, 44, .09, 1.5, i, flat=-.22); done("brain", G)
    for i, (col, tip) in enumerate((((.36, .19, .055), (.95, .80, .50)), ((.13, .16, .50), (.55, .70, .98)), ((.52, .08, .26), (.98, .60, .80)), ((.50, .13, .03), (.98, .60, .30)))):
        G = Geo(); [branchy(G, "polyp", (.10 * np.cos(a), .10 * np.sin(a), -.05), (np.cos(a) * .75, np.sin(a) * .75, .8), .044, .23, 3, r, col, tip) for a in np.arange(7) * .9 + i]; done("stag", G)
    for i, (col, tip) in enumerate((((.34, .20, .11), (.88, .68, .46)), ((.42, .24, .05), (.95, .78, .36)), ((.40, .16, .26), (.95, .66, .72)))):
        G = Geo(); G.tube("polyp", curve([[0, 0, -.1], [.03, 0, .12], [0, .02, .36]], 10), np.linspace(.13, .20, 10), 14, col); a = np.linspace(0, 2 * pi, 72, endpoint=False); t = np.linspace(0, 1, 22); ed = .56 * (1 + .20 * (noise(np.cos(a) * 2.2 + i * 3, np.sin(a) * 2.2, 7 + i) - .5) + .06 * np.sin(a * 11)); rr = np.outer(ed, t); w = .05 * np.sin(np.outer(a * 3, t * 2) + i) * t ** 2
        for z0, sg in ((.40, 1), (.335, -1)): P = np.stack([rr * np.cos(a)[:, None], rr * np.sin(a)[:, None], z0 + .09 * t ** 1.7 + w + sg * .012 * (1 - t)], -1); P = P if sg > 0 else P[:, ::-1]; f = (t if sg > 0 else t[::-1])[None, :, None] ** 6; G.grid("polyp", P, (np.asarray(col) * (1 - f) + np.asarray(tip) * f * np.ones((72, 1, 1))).reshape(-1, 3), close=True)
        q = np.sqrt(r.random(420)); b = r.uniform(0, 2 * pi, 420); e = np.interp(b, np.r_[a, 2 * pi], np.r_[ed, ed[0]]) * q; [G.tube("polyp", [(x_, y_, z_), (x_ * 1.03, y_ * 1.03, z_ + h_)], [.017, .011], 5, np.asarray(col) * .72 + np.asarray(tip) * .28) for x_, y_, z_, h_ in zip(e * np.cos(b), e * np.sin(b), .395 + .09 * q ** 1.7, r.uniform(.025, .060, 420))]; done("table", G)
    for i, (col, tip) in enumerate((((.44, .33, .10), (.92, .84, .45)), ((.40, .14, .20), (.95, .62, .60)))):
        G = Geo()
        for _ in range(17): a = r.uniform(0, 6.3); q = .34 * np.sqrt(r.random()); h = (.75 - q * 1.1) * r.uniform(.7, 1.2); Q = curve([[q * np.cos(a), q * np.sin(a), -.1], [q * 1.15 * np.cos(a), q * 1.15 * np.sin(a), h * .5], [q * 1.3 * np.cos(a), q * 1.3 * np.sin(a), h]], 12); V, F = polytube(np.r_[Q, [Q[-1] + [0, 0, .045]]], np.r_[.062 * (1 + .16 * r.normal(size=12)), .020], 12); f = np.repeat(np.linspace(0, 1, 13), 12)[:, None] ** 3; G.add("polyp", V, F, np.asarray(col) * (1 - f) + np.asarray(tip) * f)
        done("pillar", G)
    for i, col in enumerate(((.42, .10, .50), (.80, .50, .03), (.70, .10, .055))):
        G = Geo()
        for _ in range(9): a = r.uniform(0, 6.3); q = .24 * np.sqrt(r.random()); h = r.uniform(.35, .95); Q = curve([[q * np.cos(a) * .6, q * np.sin(a) * .6, -.1], [q * np.cos(a), q * np.sin(a), h * .5], [q * 1.5 * np.cos(a), q * 1.5 * np.sin(a), h]], 12); ro = .070 * r.uniform(.8, 1.3); Q2 = np.r_[Q, Q[::-1][:7] - [0, 0, .004]]; R2 = np.r_[ro * (.8 + .3 * np.linspace(0, 1, 12)) * (1 + .06 * r.normal(size=12)), ro * np.array([.86, .84, .80, .75, .7, .6, .4])]; V, F = polytube(Q2, R2, 16, False); f = np.repeat(np.r_[np.ones(12), np.linspace(.5, .06, 7)], 16)[:, None]; G.add("sponge", V, F, np.asarray(col) * f)
        done("tube", G)
    for i, col in enumerate(((.55, .06, .42), (.80, .20, .035), (.72, .52, .06))):
        G = Geo()
        def fan(p, a, L, rad, k):
            q = np.array(p) + L * np.array([np.sin(a), 0, np.cos(a)]); m = (np.array(p) + q) / 2 + [r.normal() * L * .05, r.normal() * .012, 0]; G.tube("sponge", curve([p, m, q], 5), np.linspace(rad, rad * .8, 5), 5, np.asarray(col) * r.uniform(.8, 1.2))
            if k: [fan(q, a + s * r.uniform(.16, .46), L * r.uniform(.78, .97), rad * .76, k - 1) for s in (-1, 1)]
        for a in (-.55, -.18, .20, .58): fan((a * .05, 0, -.05), a, .22, .020, 6)
        done("fan", G)
    for i, (col, tip) in enumerate((((.52, .17, .045), (.98, .66, .34)), ((.46, .05, .22), (.98, .55, .78)), ((.60, .06, .07), (.98, .52, .42)))):
        G = Geo()
        for k in range(7): a0 = k * 2.4; a = np.linspace(a0, a0 + r.uniform(1.6, 2.8), 40); t = np.linspace(0, 1, 12); q = .10 + .06 * k + np.outer(.9 + .22 * np.sin(a * 5 + k), t) * .30; h = .06 + .30 * t ** 1.3 + .03 * k * 0; P = np.stack([q * np.cos(a)[:, None], q * np.sin(a)[:, None], h[None] + .04 * np.sin(a * 7)[:, None] * t], -1); f = t[None, :, None] ** 5; cc = (np.asarray(col) * (1 - f) + np.asarray(tip) * f * np.ones((40, 1, 1))).reshape(-1, 3); G.grid("polyp", P, cc); G.grid("polyp", (P - [0, 0, .018])[:, ::-1], cc.reshape(40, 12, 3)[:, ::-1].reshape(-1, 3))
        done("plate", G)
    G = Geo()
    for k, (x, y, s) in enumerate(((0, 0, 1), (.36, .10, .72), (-.30, .16, .8), (.08, -.34, .6))): a = np.linspace(0, 2 * pi, 80, endpoint=False); t = np.linspace(0, 1, 22); q = np.interp(t, [0, .35, .5, .8, .95, 1], [.07, .075, .16, .34, .33, .02]) * s; h = np.interp(t, [0, .35, .5, .8, .95, 1], [-.1, .16, .22, .28, .33, .27]) * s; ru = 1 + .20 * np.sin(a * 7 + k)[:, None] * np.exp(-((t - .82) / .14) ** 2); P = np.stack([x + q * ru * np.cos(a)[:, None], y + q * ru * np.sin(a)[:, None], h[None] + .05 * s * np.sin(a * 7 + k)[:, None] * np.exp(-((t - .82) / .14) ** 2)], -1); G.grid("sponge", P, (.52, .40, .22), close=True)
    done("mush", G)
    for i, col in enumerate(((.85, .10, .20), (.85, .42, .10), (.62, .16, .70))):
        G = Geo(); r2 = np.random.default_rng(80 + i); T = []
        def tree(p, d, L, rad, k):
            q = p + unit(d) * L; G.tube("tent", [p, (p + q) / 2, q], [rad, rad * .9, rad * .8], 7, np.asarray(col) * .5 + .42); 
            if k == 0: T.append(q); return
            for _ in range(4): tree(q - unit(d) * L * .1, unit(d) + r2.normal(0, .62, 3) + [0, 0, .15], L * .68, rad * .62, k - 1)
        tree(np.zeros(3) - [0, 0, .05], np.array([0, 0, 1.0]), .26, .060, 3)
        for q in T: v = unit(r2.normal(size=(9, 3))); leafs(G, "tent", np.repeat(q[None], 9, 0), v, .042, .013, (0, .1, 1), 0, np.asarray(col) * r2.uniform(.8, 1.25), .5, 3)
        done("soft", G)
    for i, col in enumerate(((.10, .02, .03), (.025, .02, .06))): G = Geo(); G.blob("shiny", (0, 0, .10), (.16, .16, .12), col, 12); v = unit(r.normal(size=(230, 3)) + [0, 0, .5]); [G.tube("shiny", [np.array([0, 0, .10]) + d_ * .12, np.array([0, 0, .10]) + d_ * r.uniform(.34, .52)], [.0085, .0015], 4, col, False) for d_ in v if d_[2] > -.25]; done("urchin", G)
    for i, col in enumerate(((.12, .24, .035), (.24, .16, .03), (.30, .06, .05))): G = Geo(); n = 90; a = r.uniform(0, 6.3, n); q = .28 * np.sqrt(r.random(n)); leafs(G, "weed", np.stack([q * np.cos(a), q * np.sin(a), 0 * a - .03], -1), np.stack([np.cos(a) * .4 + r.normal(0, .2, n), np.sin(a) * .4 + r.normal(0, .2, n), 1 + 0 * a], -1), r.uniform(.25, .65, n), .020, (0, -1, .2), .05, np.asarray(col) * r.uniform(.6, 1.4, (n, 1)), .3, 5); done("turf", G)
    G = Geo(); [G.blob("polyp", (.34 * np.sqrt(u) * np.cos(b), .34 * np.sqrt(u) * np.sin(b), .03 + .09 * (1 - u)), s, (.60, .24, .16), 9, .1, 2, k) for k, (u, b, s) in enumerate(zip(r.random(46), r.uniform(0, 6.3, 46), r.uniform(.05, .10, 46)))]; done("bubble", G)
    return K
def place(K, c, src, clear):
    """where which coral grows. clear: list of (x, y, radius) that stay free"""
    r = np.random.default_rng(7); P, Z, S_, Kd, Ro = [], [], [], [], []
    def nrm(x, y): e = .25; gx = (land0(x + e, y) - land0(x - e, y)) / (2 * e); gy = (land0(x, y + e) - land0(x, y - e)) / (2 * e); return unit(np.array([-gx, -gy, 1.0]))
    def put(fam, x, y, s, sink=.04, tilt=.55, i=None, face=None):
        kd = int(r.choice(K[fam])) if i is None else K[fam][i]; b_ = r.uniform(-.5, .5) if fam == "fan" else r.uniform(0, 6.3); xv = np.array([[np.cos(b_), np.sin(b_), 0]])
        for k in range(60 if i is not None else 5):
            z = float(land0(x, y)); p = np.array([x, y, z - sink * s]); tl_ = {'table': .12, 'pillar': .22, 'tube': .30, 'mush': .30}.get(fam, tilt); n = unit(nrm(x, y) * tl_ + np.array([0, 0, 1 - tl_])); n = unit(np.array([0, -.25, 1])) if fam == "fan" else n
            if np.linalg.norm(p) > RG - .32: x, y = x * .975, y * .975; continue
            R3 = frames(n[None], xv)[0]
            if np.linalg.norm(PV[kd] * s @ R3.T + p, axis=1).max() < RG - .07: P.append(p); Ro.append(R3); S_.append(s); Kd.append(kd); return True
            if i is None or k % 4 == 0: s *= .86 if i is None else .95
            else: x, y = x * .975, y * .975
        if i is not None: print("left out", fam, x, y)
        return False
    # by hand: the big ones in front
    for fam, x, y, s, i in (("table", 5.9, -6.6, 2.5, 0), ("stag", 4.6, -7.4, 1.7, 1), ("brain", 7.4, -5.6, 1.9, 0), ("table", 7.9, -4.2, 2.1, 1), ("fan", 6.9, -7.0, 1.55, 0), ("stag", -4.9, -6.9, 1.9, 0), ("brain", -6.9, -5.6, 2.1, 1), ("table", -7.9, -4.3, 2.3, 2), ("fan", -6.2, -7.2, 1.6, 1), ("tube", -3.6, -7.6, 1.3, 0), ("soft", -5.6, -7.9, 1.1, 0), ("pillar", 3.4, -7.9, 1.2, 0), ("tube", 5.6, -8.0, 1.2, 1), ("plate", -2.7, -8.2, 1.3, 1), ("brain", 3.0, -9.0, 1.0, 2), ("soft", 4.3, -8.6, .9, 2), ("fan", -8.4, -5.0, 1.4, 2), ("fan", 8.7, -4.6, 1.3, 1), ("mush", -4.2, -8.6, 1.2, None), ("plate", 6.6, -6.0, 1.5, 0)): put(fam, x, y, s, i=i)
    fams = ["stag", "brain", "table", "pillar", "plate", "soft", "mush", "tube", "fan", "bubble"]; pr = np.array([.21, .13, .10, .10, .13, .11, .05, .07, .05, .05]); pr = pr / pr.sum(); taken = [(p[0], p[1], s * .42) for p, s in zip(P, S_)] + list(clear)
    for _ in range(9000):
        a = r.uniform(-pi * 1.10, pi * .10); q = r.uniform(.42, 1.0) * 12.2; x, y = q * np.cos(a), q * np.sin(a); d = -float(shore(x, y)); ch = float(chute(x))
        zz_ = float(land0(x, y)); flat_ = zz_ < ZF + .7
        if d < 1.35 or r.random() < ch * (1.4 if flat_ else .45) or fbm(x * .5, y * .5, 2, 90) < .24 + .06 * r.random(): continue
        s = (.55 + 1.15 * r.random() ** 1.5) * (.70 if d < 2.2 else 1.0)
        if any((x - u) ** 2 + (y - v) ** 2 < (w + s * .27) ** 2 for u, v, w in taken): continue
        if float(land0(x, y)) + s * .75 > WL - .22: s = max(.2, (WL - .22 - float(land0(x, y))) / .8)
        if put(str(r.choice(fams, p=pr)), x, y, s): taken.append((x, y, s * .27))
        if len(P) > 420: break
    big = len(P)
    for _ in range(12000):
        a = r.uniform(-pi * 1.10, pi * .10); q = r.uniform(.40, 1.0) * 12.4; x, y = q * np.cos(a), q * np.sin(a); d = -float(shore(x, y)); ch = float(chute(x))
        if d < 1.2 or r.random() < ch * (1.2 if float(land0(x, y)) < ZF + .7 else .4) + .05 or any((x - u) ** 2 + (y - v) ** 2 < w ** 2 for u, v, w in clear): continue
        put(str(r.choice(["turf", "bubble", "stag", "pillar", "plate", "soft", "turf"])), x, y, r.uniform(.16, .46), .02, .8)
    for x, y in ((.4, -8.6), (2.2, -7.6), (-1.0, -8.9), (-1.6, -6.9), (3.6, -6.5), (1.4, -9.2), (-6.0, -8.3), (5.3, -8.7)): put("urchin", x + r.normal() * .1, y, r.uniform(.45, .7), .0)
    print("corals", big, "small", len(P) - big); return instancer("L corals", np.array(P) * S, np.array(Ro), np.array(S_), np.array(Kd), src, c)
def fish(B, L, hi, wd, cf, tail=.24, fork=.6, mat="fish", dors=1.0, seed=0):
    """a fish along +y, head in front, middle at the origin. cf(t along 0..1, v height -1..1) gives the colour; alpha = t for the wiggle"""
    t = np.linspace(0, 1, 26); a = np.linspace(0, 2 * pi, 16, endpoint=False); pr = np.interp(t, [0, .03, .10, .25, .42, .62, .80, .93, 1], [.03, .28, .58, .93, 1.0, .82, .46, .24, .20]); y = L * (.5 - t * .86); X = np.outer(np.cos(a), wd * L * pr * np.interp(t, [0, .3, 1], [1, 1, .5])); Z = np.outer(np.sin(a), hi * L * pr); v = np.sin(a)[:, None] * np.ones(26); T = np.broadcast_to(t, (16, 26)); C = cf(T, v); d0 = lambda P, c, al: B.add(mat, P, [[0, 1, 2]] if len(P) == 3 else [[0, 1, 2, 3]], c, al, False)
    B.grid(mat, np.stack([X, np.broadcast_to(y, X.shape), Z], -1)[:, ::-1], C[:, ::-1].reshape(-1, 3), T[:, ::-1].ravel(), close=True); ye = L * (.5 - .86); h = hi * L; ct = cf(np.array([[1.05]]), np.array([[0.0]]))[0, 0]; cd = cf(np.array([[.5]]), np.array([[1.2]]))[0, 0]
    for s in (-1, 1): d0(np.array([[0, ye + .03 * L, s * h * .12], [0, ye - tail * L, s * h * (.55 + fork * .6)], [0, ye - tail * L * (1 - fork * .7), 0], [0, ye + .02 * L, 0]]), ct, np.array([.95, 1.25, 1.12, .95]))
    u = np.linspace(.20, .82, 9); yy = L * (.5 - u * .86); zz = np.interp(u, t, hi * L * pr) * .94; e = hi * L * .42 * dors * np.sin(np.linspace(.35, pi - .2, 9)) ** .7
    for s, k0 in ((1, 0), (-1, 4)): V = np.concatenate([np.stack([0 * yy, yy, s * zz], -1), np.stack([0 * yy, yy - .05 * L, s * (zz + e)], -1)])[:, :]; B.add(mat, V, [[k, k + 1, k + 10, k + 9] for k in range(k0, 8)], cd, np.tile(u, 2), False)
    for s in (-1, 1): d0(np.array([[s * wd * L * .92, L * .20, -.02 * L], [s * (wd + .13) * L, L * .09, .05 * L], [s * (wd + .12) * L, L * .06, -.07 * L]]), ct * .9 + .05, np.array([.3, .36, .36])); B.blob("shiny", (s * wd * L * .60, L * .425, hi * L * .16), L * .026, (.006, .006, .008), 7, seed=0)
def sm3(a, b, v): return sm(a, b, v)[..., None]
def c_school(t, v): c = np.array([.012, .13, .50]) * (1 - sm3(.1, .7, -v)) + np.array([.62, .76, .84]) * sm3(.1, .7, -v); y_ = sm3(.10, .22, .32 - np.abs(v - .25)); c = c * (1 - y_ * .9) + np.array([.98, .74, .04]) * y_ * .9; k = sm3(.84, .95, t); return c * (1 - k) + np.array([.98, .70, .03]) * k
def c_angel(t, v): c = np.array([.95, .74, .06]) * np.ones(t.shape + (1,)); b = np.clip(sm3(.05, .02, np.abs(t - .13 - .03 * v) - .02) + sm3(.05, .02, np.abs(t - .48 - .06 * v) - .055) + sm3(.05, .02, np.abs(t - .84) - .05), 0, 1); w = np.clip(sm3(.05, .02, np.abs(t - .30) - .07), 0, 1); c = c * (1 - w) + .92 * w; return c * (1 - b) + np.array([.012, .012, .02]) * b
def c_clown(t, v): c = np.array([.98, .27, .015]) * np.ones(t.shape + (1,)); w = np.clip(sm3(.03, .01, np.abs(t - .24) - .045) + sm3(.03, .01, np.abs(t - .54 - .03 * v) - .055) + sm3(.03, .01, np.abs(t - .88) - .03), 0, 1); return c * (1 - w) + .93 * w
def c_tang(t, v): c = np.array([.02, .10, .80]) * np.ones(t.shape + (1,)); b = sm3(.12, .05, np.abs(v - .30 + .5 * (t - .5)) - .12) * sm3(.2, .3, t) * (1 - sm3(.80, .86, t)); c = c * (1 - b) + np.array([.008, .010, .03]) * b; k = sm3(.90, .97, t); return c * (1 - k) + np.array([.98, .74, .03]) * k
def c_anthias(t, v): return np.array([.98, .30, .12]) * (1 - sm3(-.2, .9, -v)) + np.array([.95, .45, .60]) * sm3(-.2, .9, -v)
def turtle(W, mt, root):
    """green sea turtle, 1.45 m, nose along +y. Shell, head and four flippers that beat"""
    B = Geo(); a = np.linspace(0, 2 * pi, 56, endpoint=False); t = np.linspace(0, 1, 20); ox = .44 * (1 + .05 * np.cos(a * 2)) ; oy = np.where(np.sin(a) > 0, .50, .60); q = np.sin(t * pi / 2); z = .235 * np.cos(t * pi / 2) ** .9
    P = np.stack([np.outer(np.cos(a) * ox, q), np.outer(np.sin(a) * oy, q), np.broadcast_to(z, (56, 20)) + .010 * np.cos(np.outer(a * 12, 0 * t + 1)) * (t > .8)], -1); c = np.array([.115, .105, .035]) * (1 + .7 * (noise(P[..., 0] * 9, P[..., 1] * 9, 4)[..., None] - .5)) + np.array([.12, .07, .015]) * sm3(.55, .75, noise(P[..., 0] * 16, P[..., 1] * 5, 8)); B.grid("turtle", P, c.reshape(-1, 3), close=True)
    P2 = np.stack([np.outer(np.cos(a) * ox, q) * .97, np.outer(np.sin(a) * oy, q) * .97, np.broadcast_to(-.10 * np.cos(t * pi / 2) ** .6, (56, 20)) + .012], -1); B.grid("turtle", P2[:, ::-1], (.72, .64, .40), close=True)
    B.blob("turtle", (0, .665, .045), (.082, .125, .078), (.20, .19, .085), 16, .03, 2); V, F = polytube([(0, .42, .02), (0, .52, .025), (0, .60, .035)], [.095, .075, .070], 14); B.add("turtle", V, F, (.42, .38, .22)); [B.blob("shiny", (s * .070, .715, .070), .017, (.006, .006, .006), 8) for s in (-1, 1)]; [o.__setattr__("parent", root) for o in B.build(W, mt, "L turtle ").values()]; out = []
    for s in (-1, 1):
        for front in (1, 0):
            L = .66 if front else .30; u = np.linspace(0, 1, 18); w = (np.interp(u, [0, .15, .4, .75, 1], [.075, .115, .105, .065, .008]) if front else np.interp(u, [0, .3, .7, 1], [.06, .085, .08, .01])); bend = -.30 * u ** 1.6 if front else -.12 * u ** 1.5; b = np.linspace(0, 2 * pi, 14, endpoint=False); P = np.stack([s * np.outer(0 * b + 1, u * L), np.outer(np.cos(b), w) + bend[None] * L * 1.2, np.outer(np.sin(b), w * .20 + .004)], -1); cc = np.array([.17, .155, .065]) * (1 + .8 * (noise(P[..., 0] * 14 + 3, P[..., 1] * 14, 9)[..., None] - .5)); G2 = Geo(); G2.grid("turtle", P if s < 0 else P[:, ::-1], cc.reshape(-1, 3), close=True); o = list(G2.build(W, mt, f"L flipper {s} {front} ").values())[0]; o.parent = root; o.location = np.array([s * (.30 if front else .30), .34 if front else -.44, -.015]) * S; out.append((o, s, front))
    return out
def anemone(G, p, R_, seed, col=(.62, .50, .30), tip=(.72, .28, .62)):
    r = np.random.default_rng(seed); G.blob("sponge", p + [0, 0, .02], (R_ * .75, R_ * .75, .13), (.45, .16, .22), 14, .1, 2)
    for _ in range(230):
        a = r.uniform(0, 6.3); q = np.sqrt(r.random()); b = p + [q * R_ * .7 * np.cos(a), q * R_ * .7 * np.sin(a), .12 * (1 - q * q) + .02]; d = unit(np.array([np.cos(a) * q * 1.1, np.sin(a) * q * 1.1, 1.0]) + r.normal(0, .22, 3)); L = R_ * r.uniform(.42, .72); Q = np.array([b + d * L * u + np.array([0, 0, -.10 * L * u * u * q]) for u in np.linspace(0, 1, 7)]); Q = np.r_[Q, [Q[-1] + d * .012]]; V, F = polytube(Q, np.r_[np.linspace(.017, .012, 6), .021, .010], 6); u = np.repeat(np.r_[np.linspace(0, 1, 7), 1.0], 6); f = (sm(.80, .95, u))[:, None]; G.add("tent", V, F, np.asarray(col) * (1 - f) + np.asarray(tip) * f, u * .5)
def clam(G, p, yaw, s=1.0):
    """giant clam, open, with a blue mantle"""
    with G.push(Rz(yaw) @ Rx(-.35) * s, p):
        u = np.linspace(-1, 1, 70); wv = .085 * np.sin(u * 10.5) * (1 - u ** 4); 
        for sg in (-1, 1): t = np.linspace(0, 1, 16); X = np.outer(u, .10 + .40 * np.sin(t * pi / 2) ** .7) ; Yb = sg * (.02 + .27 * np.sin(t * pi * .62) * np.ones((70, 1)) * (1 - .35 * u[:, None] ** 2) + wv[:, None] * t ** 2 * sg * -1); Z = -.22 + .46 * t[None] * (1 - .30 * u[:, None] ** 4) + .03 * np.sin(u * 10.5)[:, None] * t ** 3; P = np.stack([X, Yb, Z], -1); G.grid("shell", P if sg > 0 else P[:, ::-1], (.60, .52, .42)); G.grid("shell", (P * [.97, .9, 1])[:, ::-1] if sg > 0 else P * [.97, .9, 1], (.75, .70, .62))
        for sg in (-1, 1): t = np.linspace(0, 1, 12); X = np.outer(u * .485, 0 * t + 1) * (1 - .1 * t); Y = sg * (.255 * (1 - .35 * u[:, None] ** 2) * (1.06 - t)) - wv[:, None] * (1 - t); Z = .235 * (1 - .30 * u[:, None] ** 4) + .035 * np.sin(t * pi)[None] + .02 * np.sin(u * 10.5)[:, None] * (1 - t); c = np.where((np.sin(X * 90 + Y * 70) * np.cos(Y * 110) > .35)[..., None], (.10, .75, .62), (.02, .10, .62)); G.grid("shiny", np.stack([X, Y, Z], -1) if sg < 0 else np.stack([X, Y, Z], -1)[:, ::-1], c.reshape(-1, 3))
def octopus(G, p, s=1.25, col=(.72, .13, .045)):
    """a small octopus that has taken a red ball out of the chest"""
    r = np.random.default_rng(9); col = np.asarray(col)
    with G.push(Rz(-.15) * s, p):
        G.blob("tent", (0, .04, .33), (.155, .17, .215), col, 18, .06, 2.2, 1); G.st[-1]; d = G.b["tent"]; d["C"][-1][:, 3] = .10; G.blob("tent", (0, -.02, .16), (.125, .125, .10), col * .9, 14, .05, 2, 2); d["C"][-1][:, 3] = .04; [G.blob("shiny", (sx * .085, -.105, .235), (.034, .026, .036), (.90, .78, .42), 9) for sx in (-1, 1)]; [G.blob("shiny", (sx * .087, -.130, .237), (.022, .008, .009), (.01, .01, .01), 7) for sx in (-1, 1)]
        for i in range(8):
            a = -pi / 2 + (i + .5) * 2 * pi / 8; o = np.array([np.cos(a), np.sin(a), 0]); sd = np.array([-np.sin(a), np.cos(a), 0]) * (1 if i % 2 else -1)
            if i == 7: P = np.array([[.08, -.06, .12], [.24, -.16, .12], [.36, -.20, .30], [.34, -.20, .50], [.22, -.20, .56]]); up_ = .35
            else: L_ = r.uniform(.42, .62); P = np.array([o * .08 + [0, 0, .12], o * .20 + [0, 0, .09], o * L_ * .72 + sd * .04 + [0, 0, .035], o * L_ + sd * .12 + [0, 0, .045], o * L_ * .92 + sd * .24 + [0, 0, .09], o * L_ * .78 + sd * .22 + [0, 0, .12]]); up_ = .08
            Q = curve(P, 26); V, F = polytube(Q, np.linspace(.058, .010, 26), 9); t = np.repeat(np.linspace(0, 1, 26), 9)[:, None]; G.add("tent", V, F, col * (1 - .25 * t) + np.array([.90, .55, .35]) * .25 * t, (t[:, 0] ** 1.5) * up_)
        G.blob("bauble", (.33, -.245, .60), .105, (.75, .015, .02), 16); G.tube("metal", [(.33, -.245, .70), (.33, -.245, .74)], .022, 8, (.75, .55, .2))
def chest(G, p, yaw, r):
    """an old sea chest full of tree balls"""
    with G.push(Rz(yaw) @ Ry(.10) @ Rx(-.10), p):
        for i in range(4): z = .06 + .105 * i; G.boxes("wood", [[0, -.24, z], [0, .24, z]], [[.42, .025, .050]], None, .008, (.17, .10, .055)); G.boxes("wood", [[-.41, 0, z], [.41, 0, z]], [[.025, .24, .050]], None, .008, (.17, .10, .055))
        G.box("wood", (0, 0, .02), (.80, .46, .04), None, .006, (.12, .08, .05))
        for x in (-.30, .30): G.box("metal", (x, -.272, .22), (.055, .014, .46), None, .004, (.30, .20, .09))
        with G.push(Rx(1.05), (0, .26, .44)):
            a = np.linspace(0, pi, 9)
            for i in range(8): m = (a[i] + a[i + 1]) / 2; G.box("wood", (0, -.24 + .235 * np.cos(m), .02 + .20 * np.sin(m)), (.86, .100, .032), Rx(pi / 2 + m) if False else Rx(m - pi / 2 + pi / 2 + pi / 2), .006, (.17, .10, .055))
            for x in (-.30, .30): G.tube("metal", np.stack([0 * a + x, -.24 + .262 * np.cos(a), .02 + .225 * np.sin(a)], -1), .022, 6, (.30, .20, .09))
        cols = [(.80, .02, .02), (.85, .55, .10), (.05, .45, .15), (.05, .15, .75), (.80, .80, .85), (.70, .05, .40)]
        for i in range(34): q = r.uniform(-1, 1, 2); G.blob("bauble", (q[0] * .33, q[1] * .16, .36 + .13 * (1 - max(abs(q))) + .04 * r.random()), r.uniform(.055, .085), cols[i % 6], 12)
        for i in range(5): G.blob("bauble", (r.uniform(-.7, .6), -.36 - .22 * r.random(), .04), r.uniform(.055, .075), cols[(i * 5 + 1) % 6], 12)
def anchor(G, p, R_):
    with G.push(R_, p):
        c = (.20, .11, .07); G.tube("husk", [(0, 0, 0), (0, 0, 1.55)], [.060, .042], 9, c); a = np.linspace(-1.15, 1.15, 18); G.tube("husk", np.stack([.62 * np.sin(a), 0 * a, .55 - .62 * np.cos(a) + .02], -1), .045 + .018 * np.cos(a), 9, c); [G.blob("husk", (s * .60, 0, .34), (.115, .035, .16), c, 9) for s in (-1, 1)]; G.tube("husk", [(0, -.55, 1.36), (0, .55, 1.36)], .034, 8, c); b = np.linspace(0, 2 * pi, 20); G.tube("husk", np.stack([.10 * np.cos(b), 0 * b, 1.65 + .10 * np.sin(b)], -1), .020, 7, c)
