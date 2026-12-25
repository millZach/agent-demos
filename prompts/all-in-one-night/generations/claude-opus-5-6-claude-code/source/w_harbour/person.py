"""a fisherman in oilskins walking away along the pier with a lantern. Whole body rebuilt per pose with the same topology, poses become shape keys"""
from parts import *
VW, TW, ST = .74, 1.30, .62; STRIDE = VW * TW; AF = STRIDE * ST / 2; NP = 24
YEL, DYEL, NAVY, BOOT = (.50, .30, .035), (.36, .20, .022), (.045, .06, .10), (.035, .030, .028)
def foot(p):
    p = p % 1
    if p < ST: u = p / ST; r = max(0, (u - .62) / .38) ** 1.6; h = max(0, 1 - u / .16); return AF - 2 * AF * u, .10 + .085 * r, .55 * r - .24 * h * h
    u = (p - ST) / (1 - ST); e = u * u * (3 - 2 * u); return -AF + 2 * AF * e, .185 + (.10 - .185) * e + .085 * np.sin(pi * u), .55 + (-.24 - .55) * e
def two(a, b, l1, l2, d):
    v = b - a; L = min(np.linalg.norm(v), (l1 + l2) * .998); v = v / np.linalg.norm(v); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(max(l1 * l1 - x * x, 0)); d = d - v * (d @ v); return a + v * x + h * d / np.linalg.norm(d)
def limb(a, k, b, n=11):
    t = np.linspace(0, 1, n)[:, None]; P = np.where(t < .5, a + (k - a) * t * 2, k + (b - k) * (t * 2 - 1)); Q = P.copy(); Q[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4; return Q
def pose(ph, amp=1.0):
    G = Geo(); w = 2 * pi * ph; lean = .055 * amp; hip = np.array([.014 * np.sin(w) * amp, 0, .905 + .016 * np.cos(2 * w + 2.4) * amp]); legs = []
    for sd, off in ((-1, 0.0), (1, .5)):
        fy, fz, pt = foot(ph + off); fy, pt = fy * amp, pt * amp; fz = .10 + (fz - .10) * amp; an = np.array([sd * .095, fy, fz]); h = hip + [sd * .09, 0, 0]; k = two(h, an, .45, .44, np.array([sd * .05, 1.0, 0])); legs.append((h, k, an)); G.tube("cloth", limb(h, k, an), np.interp(np.linspace(0, 1, 11), [0, .5, 1], [.092, .070, .066]), 12, NAVY)
        R = Rx(-pt); B = np.array([[0, -.10, -.045], [0, -.075, -.04], [0, -.02, -.035], [0, .05, -.045], [0, .115, -.055], [0, .165, -.06], [0, .195, -.062]]) @ R.T + an; G.tube("cloth", B, [.022, .050, .058, .052, .047, .038, .014], 10, BOOT); G.tube("cloth", np.stack([an + (k - an) * q for q in (-.02, .18, .40, .42)]), [.064, .072, .080, .076], 12, BOOT)
    ly = lambda L, z: np.interp(z, [L[2][2], L[1][2], L[0][2]], [L[2][1], L[1][1], L[0][1]]); lx = lambda L, z: np.interp(z, [L[2][2], L[1][2], L[0][2]], [L[2][0], L[1][0], L[0][0]])
    zs = np.r_[.47, .455, .46, .55, .65, .76, .87, .97, 1.07, 1.18, 1.28, 1.37, 1.43, 1.475, 1.505, 1.52]; hx = np.interp(zs, [.45, .7, .97, 1.2, 1.36, 1.43, 1.475, 1.505, 1.52], [.255, .235, .205, .225, .232, .205, .145, .095, .085]); hy = np.interp(zs, [.45, .97, 1.25, 1.43, 1.505, 1.52], [.16, .135, .152, .125, .085, .075]); hx[0] = .05; hy[0] = .05; a = np.linspace(0, 2 * pi, 28, endpoint=False); P = []
    for i, z in enumerate(zs):
        yb = hip[1] + lean * (z - .9) / .5; f, b = yb + hy[i], yb - hy[i]; xr = hx[i]
        if z < .95 and i: f = max(f, max(ly(L, z) for L in legs) + .112); b = min(b, min(ly(L, z) for L in legs) - .112); xr = max(xr, max(abs(lx(L, z)) for L in legs) + .11)
        tw = .11 * np.sin(w) * amp * sm(.95, 1.4, z); fo = 1 + .035 * np.cos(7 * a + 1.1) * sm(1.05, .55, z) * (i > 0) if False else 1 + .035 * np.cos(7 * a + 1.1) * (1 - sm(.55, 1.05, z)) * (i > 0); x = hip[0] * .6 + xr * np.cos(a) * fo; y = (f + b) / 2 + (f - b) / 2 * np.sin(a) * fo; P.append(np.stack([x * np.cos(tw) - (y - yb) * np.sin(tw), yb + x * np.sin(tw) + (y - yb) * np.cos(tw), 0 * a + z + (.012 * np.sin(a * 3 + w) if 0 < i < 3 else 0)], -1))
    G.grid("cloth", np.stack(P, 1), YEL, close=True); ys = hip[1] + lean * 1.0; tw = .11 * np.sin(w) * amp; hands = []
    for sd in (-1, 1):
        s0 = np.array([sd * .195, ys + sd * .195 * np.sin(tw), 1.395 + hip[2] - .905]); th = (-.42 * np.sin(w) * amp + .05) if sd < 0 else .20 + .05 * np.sin(w) * amp; be = .30 + .14 * np.sin(w) * amp * (sd < 0) if sd < 0 else .42; ab = .16 if sd < 0 else .30; d1 = np.array([sd * np.sin(ab), np.sin(th), -np.cos(th) * np.cos(ab)]); d1 /= np.linalg.norm(d1); e = s0 + d1 * .30; d2 = np.array([sd * np.sin(ab * .55), np.sin(th + be), -np.cos(th + be)]); d2 /= np.linalg.norm(d2); hnd = e + d2 * .265; G.tube("cloth", limb(s0 - d1 * .02, e, hnd), np.interp(np.linspace(0, 1, 11), [0, .15, .5, 1], [.07, .084, .070, .064]), 12, YEL); G.blob("cloth", hnd + d2 * .055, (.047, .052, .068), (.24, .05, .035), 8); hands.append(hnd + d2 * .10)
    hd = np.array([hip[0] * .5, ys + .035, 1.64 + hip[2] - .905]); G.blob("cloth", hd, (.092, .11, .125), (.20, .12, .08), 10); b = np.linspace(0, 2 * pi, 20); G.tube("cloth", np.stack([.098 * np.cos(b), ys + .012 + .098 * np.sin(b), 1.525 + .012 * np.sin(b * 2) + hip[2] - .905 + 0 * b], -1), .042, 9, (.36, .03, .025))
    with G.push(Rx(-.16), hd + [0, 0, .035]):
        r_ = np.array([.02, .07, .108, .121, .124, .135, .19, .195, .13]); z_ = np.array([.135, .122, .085, .035, .0, -.012, -.035, -.045, -.02]); c, s_ = np.cos(a), np.sin(a); back = 1 + .42 * np.clip(-s_, 0, 1) ** 2; Q = np.stack([np.stack([r * c, r * s_ * (back if r > .13 else 1), z - (.05 * np.clip(-s_, 0, 1) ** 2 if r > .15 else 0 * s_)], -1) for r, z in zip(r_, z_)], 1); G.grid("cloth", Q[:, ::-1], DYEL, close=True)
    return G, hands[1], hd
def people(W, mt, path, t0, t1, zg):
    """walk from path[0] to path[1] (x, y) between t0 and t1; returns the object, hand and head tracks"""
    p0, p1 = np.array(path, float); L = np.linalg.norm(p1 - p0); ts = np.linspace(t0, t1, 2000); sp = sm(t0, t0 + .8, ts) * (1 - sm(t1 - 1.1, t1, ts)); ds = np.cumsum(sp); ds = ds / ds[-1] * L; P = [pose(i / NP) for i in range(NP)] + [pose(.06, .12)]; o = P[0][0].build(W, mt, "H fisherman ")["cloth"]; o.shape_key_add(name="Basis"); co = [np.concatenate(g.b["cloth"]["V"]) * S for g, _, _ in P]; ks = [o.shape_key_add(name=f"p{i}") for i in range(NP + 1)]
    for k, c in zip(ks, co): k.data.foreach_set("co", c.astype(np.float32).ravel()); k.value = 0
    dist = lambda t: np.interp(t, ts, ds); when = lambda d: np.interp(d, ds + np.arange(2000) * 1e-9, ts); n = int(L / STRIDE * NP); dstop = (n - 5) / NP * STRIDE; ev = {i: {} for i in range(NP + 1)}
    for j in range(n + 1):
        t = float(when(j / NP * STRIDE)); st = float(sm(dstop, L, j / NP * STRIDE))
        for q in range(NP): ev[q][t] = (1 - st) * (1.0 if q == j % NP else 0.0)
        ev[NP][t] = st
    for i, k in enumerate(ks):
        it = sorted(ev[i].items()); keep = [it[0]] + [it[m] for m in range(1, len(it) - 1) if it[m][1] or it[m - 1][1] or it[m + 1][1]] + [it[-1]]
        for t, v in keep: k.value = v; k.keyframe_insert("value", frame=t * FPS)
    for la in o.data.shape_keys.animation_data.action.layers:
        for st_ in la.strips:
            for bag in st_.channelbags:
                for fc in bag.fcurves:
                    for q in fc.keyframe_points: q.interpolation = "LINEAR"
    a = math.atan2(p1[1] - p0[1], p1[0] - p0[0]) - pi / 2; o.rotation_euler = (0, 0, a); d = (p1 - p0) / L
    def track(t):
        s_ = float(dist(t)); f = s_ / STRIDE * NP; i = int(f); u = f - i; g = lambda q: P[i % NP][q] * (1 - u) + P[(i + 1) % NP][q] * u; st = float(sm(dstop, L, s_)); mix = lambda q: Rz(a) @ (g(q) * (1 - st) + P[NP][q] * st) + np.r_[p0 + d * s_, zg]; return np.r_[p0 + d * s_, zg], mix(1), mix(2)
    for t in np.arange(t0, t1 + .01, 1 / 12): o.location = track(min(t, t1))[0] * S; o.keyframe_insert("location", frame=t * FPS)
    return o, track
