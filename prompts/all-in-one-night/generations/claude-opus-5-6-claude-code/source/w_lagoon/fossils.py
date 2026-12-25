# ---- what the glass shows in the cut sand: an amphora, the skeleton of a big fish, shells, roots, stones. Runs inside build.py ----
rf_ = np.random.default_rng(31); FOS = Geo()
def spot(x, z): return np.array([x, -math.sqrt(max((RG - .03) ** 2 - x * x - z * z, 0)), z])
def stick(p):
    """axes on the glass at p: right, up along the glass, outwards"""
    o = unit(p); rt = unit(np.cross([0, 0, 1.0], o)); rt = rt if rt[0] > 0 else -rt; up = np.cross(o, rt); return np.stack([rt, up if up[2] > 0 else -up, o], 1)
def bend(P2, h, p, R_): Q = p + P2[:, :1] * R_[:, 0] + P2[:, 1:2] * R_[:, 1]; Q = unit(Q) * (RG - .085 + .8 * np.asarray(h).reshape(-1, 1)); return Q
def both(V, C): FOS.grid("bone", V, C.reshape(-1, 3)); FOS.grid("bone", V[:, ::-1], C[:, ::-1].reshape(-1, 3))
def snail(p, r0, tw, col):
    R_ = stick(p); t = np.linspace(0, 1, 90); a = tw + t * 2 * pi * 2.6; rr = r0 * (.06 + .94 * t ** 1.25); w = r0 * (.045 + .30 * t ** 1.2); C = np.stack([rr * np.cos(a), rr * np.sin(a)], -1) * .8; b = np.linspace(-pi / 2, pi / 2, 7); V = np.array([bend(C[k] + np.outer(np.sin(b) * w[k], C[k] / (np.linalg.norm(C[k]) + 1e-9)), np.cos(b) * min(w[k], .09) * .80 + .004, p, R_) for k in range(90)]); both(V, np.asarray(col) * (.80 + .20 * np.sin(a * 9))[:, None, None] * np.ones((90, 7, 1)))
def scallop(p, r0, tw, col):
    R_ = stick(p); a = np.linspace(-1.15, 1.15, 31); t = np.linspace(0, 1, 8); X = np.outer(np.sin(a), t) * r0; Y = (np.outer(np.cos(a), t) - .5) * r0; P2 = np.stack([X * np.cos(tw) - Y * np.sin(tw), X * np.sin(tw) + Y * np.cos(tw)], -1); h = .075 * np.sin(np.clip(t, .02, .98) * pi)[None] ** .6 * (1 + .30 * np.cos(a * 14))[:, None]; both(bend(P2.reshape(-1, 2), h.reshape(-1), p, R_).reshape(31, 8, 3), np.asarray(col) * (.80 + .20 * np.cos(a * 14))[:, None, None] * np.ones((31, 8, 1)))
def bone(p, R_, Q, w, col=(1.0, .96, .86), h0=.052): Q = np.asarray(Q, float); n = len(Q); b = np.linspace(0, 2 * pi, 7, endpoint=False); T = unit(np.gradient(Q, axis=0)); N2 = np.stack([-T[:, 1], T[:, 0]], -1); w = np.broadcast_to(w, n); V = np.array([bend(Q[k] + np.outer(np.cos(b) * w[k], N2[k]), h0 + np.sin(b) * min(w[k], .04), p, R_) for k in range(n)]); FOS.grid("bone", V.transpose(1, 0, 2), col, close=True)
# the fish skeleton, 3.6 m, nose to the left
FX_, FZ_ = 2.1, -10.95; p = spot(FX_, FZ_); R_ = stick(p); u = np.linspace(-1.35, 1.35, 34); sp_y = lambda x: .07 * np.sin(x * 1.3 + .5); bone(p, R_, np.stack([u, sp_y(u)], -1), .034 + .018 * np.abs(np.sin(np.arange(34) * 1.57)))
for i, x in enumerate(np.linspace(-1.15, 1.10, 22)):
    L_ = .46 * math.sin(np.clip((x + 1.55) / 2.75, .03, .97) * pi) ** .8
    for s_ in (-1, 1): t = np.linspace(0, 1, 8); bone(p, R_, np.stack([x + .30 * L_ * t + .22 * L_ * t ** 2, sp_y(x) + s_ * L_ * (1.05 if s_ < 0 else .82) * t], -1), np.linspace(.021, .009, 8))
for s_ in (-1, 1): [bone(p, R_, np.stack([1.34 + .46 * t, sp_y(1.34) + s_ * (.05 + (.10 + .33 * k) * t)], -1), np.linspace(.018, .008, 8)) for k in (0, .35, .7, 1.0) for t in [np.linspace(0, 1, 8)]]
a = np.linspace(0, 2 * pi, 26); hd = np.stack([-1.62 + .36 * np.cos(a) - .10 * (np.cos(a) < 0) * np.abs(np.cos(a)), sp_y(-1.4) + .25 * np.sin(a)], -1); bone(p, R_, hd, .034); bone(p, R_, np.stack([-1.70 + .062 * np.cos(a), sp_y(-1.4) + .075 + .062 * np.sin(a)], -1), .022); t = np.linspace(0, 1, 10); bone(p, R_, np.stack([-2.04 + .50 * t, sp_y(-1.4) - .04 - .10 * t], -1), .018); [bone(p, R_, np.stack([-1.40 + .04 * np.sin(t * pi) - .02 * k, sp_y(-1.4) - .20 + .42 * t], -1), .016) for k in (0, 5)]
# amphora, whole, lying in its hollow behind the glass
Ra = stick(AMP); ax = np.stack([Ra[:, 1] * math.cos(1.12) + Ra[:, 0] * math.sin(1.12)], 0)[0]; bx = unit(np.cross(ax, Ra[:, 2])); cx_ = np.cross(bx, ax); pa = AMP - Ra[:, 2] * .335
with FOS.push(np.stack([bx, -np.cross(ax, bx) * -1 if False else np.cross(ax, bx), ax], 1), pa):
    pr = np.array([[.02, -.98], [.05, -.96], [.07, -.86], [.16, -.62], [.30, -.28], [.375, .02], [.365, .22], [.25, .42], [.125, .54], [.095, .66], [.095, .80], [.14, .84], [.145, .89], [.10, .90], [.07, .86]]); q = np.linspace(0, 14, 70); k_ = np.arange(15); pf = np.stack([np.interp(q, k_, pr[:, 0]), np.interp(q, k_, pr[:, 1])], -1); zc_ = pf[:, 1]; cl_ = np.where((np.abs(zc_ - .06) < .10)[:, None], (.16, .07, .045), np.where((np.abs(np.abs(zc_ - .06) - .15) < .022)[:, None], (.16, .07, .045), (.70, .33, .16))); FOS.lathe("bone", pf, 44, cl_, .05, 3); 
    a = np.linspace(0, 2 * pi, 90); FOS.tube("bone", np.stack([(.382 - .01) * np.cos(a), .372 * np.sin(a), .06 + .050 * np.sin(a * 12)], -1), .012, 5, (.86, .70, .48))
    for s_ in (-1, 1): FOS.tube("bone", curve([[s_ * .09, 0, .74], [s_ * .24, 0, .74], [s_ * .29, 0, .58], [s_ * .24, 0, .40]], 16), .030, 9, (.66, .31, .15))
# roots of the sea grass, hanging down from the sea floor
for i in range(34):
    az_ = -pi / 2 + rf_.uniform(-1.0, 1.0); zt = None
    for z in np.arange(-8.2, -10.6, -.04):
        m = math.sqrt(max((RG - .05) ** 2 - z * z, 0)); q = np.array([m * math.cos(az_), m * math.sin(az_), z])
        if float(land(np.array(q[0]), np.array(q[1]))) > z + .02: zt = z; break
    if zt is None: continue
    p = unit(q) * (RG - .03); R_ = stick(p)
    def root(o, a_, L_, w, k):
        n = 12; Q = [np.array(o, float)]
        for j in range(n): a_ += rf_.normal() * .22; Q.append(Q[-1] + L_ / n * np.array([math.sin(a_), -math.cos(a_)]))
        bone(p, R_, Q, np.linspace(w, w * .25, n + 1), (.40, .25, .13), .04)
        if k: [root(Q[j], a_ + sg * rf_.uniform(.4, .9), L_ * rf_.uniform(.35, .6), w * .55, k - 1) for j, sg in ((4, 1), (7, -1))]
    root((0, .02), rf_.normal() * .3, rf_.uniform(.45, 1.35), rf_.uniform(.016, .032), 1)
used = [(spot(FX_ + d, FZ_), .5) for d in (-1.9, -1.2, -.5, .2, .9, 1.6)] + [(AMP + d * ax, .55) for d in (-.8, -.3, .3, .8)]; nf = 0
for i in range(700):
    z = rf_.uniform(-11.35, -8.6); m = math.sqrt(max((RG - .1) ** 2 - z * z, 0)); a_ = rf_.uniform(-1.02, 1.02); x = m * math.sin(a_); yv = -m * math.cos(a_); r0 = rf_.choice([.34, .24, .16, .10], p=[.10, .2, .3, .4]); q = np.array([x, yv, z])
    if float(land(np.array(x), np.array(yv))) - z < r0 * 1.1 + .12 or any(math.dist(q, w_) < r0 * 1.6 + g_ for w_, g_ in used): continue
    used.append((q, r0 * 1.6)); p = unit(q) * (RG - .03); nf += 1; col = [(.92, .84, .74), (.88, .62, .48), (.80, .70, .84), (.95, .80, .56), (.90, .72, .66)][i % 5]
    if i % 5 == 0: snail(p, r0, rf_.uniform(.1, 6.2), col)
    elif i % 5 in (1, 2, 3): scallop(p, r0, rf_.uniform(-.9, .9) + pi * (i % 2), col)
    else: rr = r0 * .75; FOS.blob("bone", unit(q) * (RG - .03 - rr * .78), (rr * 1.25, rr, rr * .8), [(.34, .30, .27), (.46, .36, .28), (.60, .55, .48)][i // 5 % 3], 10, .16, 1.6, i)
for k, v in FOS.b.items():
    d = G.b.setdefault(k, dict(V=[], F=[], C=[], S=[], n=0)); d["F"] += [f + d["n"] for f in v["F"]]; d["V"] += v["V"]; d["C"] += v["C"]; d["S"] += v["S"]; d["n"] += v["n"]
print("things in the sand", nf)
