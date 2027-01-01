"""rd30_kin.py: skeleton and movement of the two riders, numpy only (runs in Blender and outside). Everything in the bike frame (origin on the ground, +y forward, +x right, z up).
B = Body("woman"); P = B.solve(args)  -> dict bone matrices R (nb,3,3), p (nb,3): x' = R[b] (x - head[b]) + p[b];  B.skin(P, v, W) -> points"""
import os, numpy as np, math
LIB = "/root/collie/lib/"
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)
def nz(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)
def cr(a, b): return np.array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]])
def axang(ax, a):
    x, y, z = nz(ax); c, s = math.cos(a), math.sin(a); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])
def rlog(R):
    a = math.acos(max(-1.0, min(1.0, (R[0, 0] + R[1, 1] + R[2, 2] - 1) / 2))); w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a < 1e-6: return w / 2
    if a > 3.10:                                                           # close to a half turn
        S = (R + np.eye(3)) / 2; i = int(np.argmax(np.diag(S))); ax = S[:, i] / math.sqrt(max(S[i, i], 1e-9)); return ax * a * (1 if ax @ w >= 0 else -1)
    return w * a / (2 * math.sin(a))
def rexp(w): a = float(np.linalg.norm(w)); return np.eye(3) if a < 1e-9 else axang(w / a, a)
def sl(A, B, t): return A @ rexp(rlog(A.T @ B) * t)
def fr(d, a): d = nz(d); a = nz(a - d * (a @ d)); return np.stack([d, a, cr(d, a)], 1)
def twist_part(R, Rp, ax, f):
    """R relative to its parent Rp = swing x twist about the rest axis ax; keep only the part f of the twist"""
    Q = Rp.T @ R; ax = nz(ax); w = np.array([Q[2, 1] - Q[1, 2], Q[0, 2] - Q[2, 0], Q[1, 0] - Q[0, 1]]); qw = math.sqrt(max(0, 1 + Q[0, 0] + Q[1, 1] + Q[2, 2])) / 2; tw = 2 * math.atan2(float(w @ ax) / max(4 * qw, 1e-9), qw)
    if tw > math.pi: tw -= 2 * math.pi
    if tw < -math.pi: tw += 2 * math.pi
    return R @ axang(ax, -tw * (1 - f)), tw
def ik(a, b, l1, l2, pole):
    d = b - a; L = float(np.linalg.norm(d)); D = min(L, (l1 + l2) * .9985); n = d / L; x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = math.sqrt(max(l1 * l1 - x * x, 0)); p = nz(pole - n * float(pole @ n)); return a + n * x + p * h, L / (l1 + l2)
# puffs of laughter (start in film seconds, strength): the table of the face builder (fc30_act.PUFF, read off the recording), so that mouth, shoulders and arm shake together
PUFF = {"woman": [(41.18, .4), (41.53, 1.), (41.68, .8), (41.84, .6), (42.02, .4), (42.60, .25), (43.04, .3), (44.42, .7), (44.58, .7), (44.70, .8), (44.84, .7)], "man": [(41.30, .3), (41.75, .3), (42.15, .3), (42.52, .7), (42.70, 1.), (42.86, .6), (43.06, .9), (43.28, .5), (43.95, .25), (44.44, .4), (44.66, .6), (44.88, .8)]}
def puffs(who, t):
    """(jerk of every single ha, swell of the whole burst), both 0..about 1"""
    e = lambda x: x * x * (3 - 2 * x) if 0 < x < 1 else float(x >= 1); j = sum(a * e((t - c + .045) / .085) * (1 - e((t - c - .055) / .165)) for c, a in PUFF[who]); b = 1.0
    for c, a in PUFF[who]: b *= 1 - min(1.0, a) * .8 * e((t - c + .16) / .34) * (1 - e((t - c - .22) / .80))
    return min(j, 1.15), 1 - b
FAR = 1.172          # shoulder to grip centre against the length of the arm bones: softly not farther than this
BX, BR, BY, BZ, BT, OX, OZ, PX_, PZ_ = .080, .24, .20, .040, .08, -.22, 1.05, -.06, -.06          # bends: the trunk goes less far out than before, so that the outer elbow keeps room
BK = (.050, .030, .050, .060); BP = (-.22, .0, -.20)          # braking before the stop: hips back, hips down, chest and pelvis forward; elbows in and down
NEU = {"woman": ((-.208, .835, .58, .68), (-.292, 1.055, .54, .70), (-.185, .800, .50, .68)),          # hip back, hip height (or share of the leg), pelvis tilt, chest tilt: level pedals / pedalling / sprint
       "man": ((-.178, .845, .52, .60), (-.330, 1.085, .48, .62), (-.175, .810, .44, .59))}
ATT = {"woman": ((4.10, .30, .5), (6.95, .30, .55), (11.10, .35, .75), (26.25, .25, .5)), "man": ((3.65, .25, .45), (6.50, .30, .5), (10.66, .30, .65), (25.8, .25, .5))}          # moments with the chest low: film second, length, how much (ramp and landing come from the crouch itself)
GDEEP = {"woman": -.017, "man": -.021}; SIDE = .15; ROLL = -.15
PAIM = np.array([-.08, .0, -.55])                                           # he points this far beside the camera, so that the finger is seen in its length
AWAY = {"man": float(os.environ.get("AWAYM", 0)), "woman": float(os.environ.get("AWAYW", 0))}      # the film stands both this far back along the road in the end (draw30.py): the dog is that much further from them than ride.py says
PTF, PTY = float(os.environ.get("PTF", 15)), float(os.environ.get("PTY", 12))          # degrees
UARM = nz([.80, .56, -.20])                                                 # upper arm while he points: elbow raised, out to the side; the forearm then runs straight at the dog
def sm(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def wob(t, seed, f0, f1, n=5):
    """smooth restlessness, about -1..1"""
    r = np.random.default_rng(seed); f = r.uniform(f0, f1, n); p = r.uniform(0, 6.283, n); return float(np.sin(6.283 * f * t + p).sum()) / math.sqrt(n / 2) * .7
_WC = {}
SAD = ([-.548, -.525, -.46, -.36, -.255, -.235], [-.03, .050, .071, .040, .020, -.03], [.899, .898, .891, .881, .873, .873]); TUB = ([-.235, -.20, .0, .20, .26], [.021] * 5, [.735, .741, .805, .883, .91])      # measured on the finished bikes
def wobc(t, seed, f0, f1, n=5):
    q = _WC.get((seed, f0, f1, n))
    if q is None: r = np.random.default_rng(seed); q = _WC[(seed, f0, f1, n)] = (6.283 * r.uniform(f0, f1, n), r.uniform(0, 6.283, n), .7 / math.sqrt(n / 2))
    return float(np.sin(q[0] * t + q[1]).sum()) * q[2]
GRIP = np.array([.335, .32, 1.045]); BB = np.array([0, -.17, .34]); CR = .17; PX = .13; SOLE = .024; PTOP = .011; RG = .0160
GAX = nz([.9886, -.1225, .0872])                                                 # direction of the right grip, outwards (the bars sweep back a little)
class Body:
    def __init__(s, who):
        z = np.load(LIB + "rd30_body_%s.npz" % who); s.who = who; s.v, s.f4, s.W = z["v"].astype(float), z["f4"], z["W"].astype(float); s.bn = [str(b) for b in z["bones"]]; s.ix = {b: i for i, b in enumerate(s.bn)}; s.h, s.t = z["head"].astype(float), z["tail"].astype(float); s.marks = {k: z[k] for k in z.files if k.startswith("m_")}
        J = lambda b: s.h[s.ix[b]]; s.J = J; s.nb = len(s.bn); s.side = {}
        for q, sg in (("R", 1.0), ("L", -1.0)):
            d = {}; d["sg"] = sg; A, K, An = J("upperleg01." + q), J("lowerleg01." + q), J("foot." + q); d["l1"], d["l2"] = np.linalg.norm(K - A), np.linalg.norm(An - K); d["leg0"] = [fr(K - A, np.array([1.0, 0, 0])), fr(An - K, np.array([1.0, 0, 0]))]
            Sh, E, Wr = J("upperarm01." + q), J("lowerarm01." + q), J("wrist." + q); d["a1"], d["a2"] = np.linalg.norm(E - Sh), np.linalg.norm(Wr - E); n0 = cr(E - Sh, Wr - E); d["arm0"] = [fr(E - Sh, n0), fr(Wr - E, n0)]
            kn = np.stack([J("finger%d-1.%s" % (i, q)) for i in range(2, 6)]); X = nz(kn[3] - kn[0]); Y = nz(kn.mean(0) - Wr); Zr = nz(cr(X, Y)); tip = s.t[s.ix["finger3-3." + q]]; Zr = Zr if (tip - kn[1]) @ Zr < 0 else -Zr; X = nz(X - Zr * (X @ Zr)); Y = cr(Zr, X); Y = Y if Y @ (kn.mean(0) - Wr) > 0 else -Y
            d["hand0"] = np.stack([X, Y, Zr], 1); d["mcp0"] = kn.mean(0); d["wr0"] = Wr                    # X index -> little finger, Y wrist -> knuckles, Z back of the hand
            fo = s.v[(s.W[:, s.ix["foot." + q]] > .6) & (s.v[:, 2] < .03)]; d["heel0"], d["toe0"] = fo[:, 1].min(), fo[:, 1].max(); yb = d["heel0"] + .70 * (d["toe0"] - d["heel0"]); near = fo[np.abs(fo[:, 1] - yb) < .012]; d["ball0"] = np.array([(near[:, 0].min() + near[:, 0].max()) / 2, yb, 0.0]); d["ank0"] = An
            s.side[q] = d
        m = (s.W[:, [s.ix[b] for b in ("pelvis", "spine05", "upperleg01.R", "upperleg01.L")]].sum(1) > .5) & (np.abs(s.v[:, 0]) < .13) & (s.v[:, 2] < J("upperleg01.R")[2] + .03) & (s.v[:, 2] > J("upperleg01.R")[2] - .105); q = np.where(m)[0]; s.seat = s.v[q[:: max(1, len(q) // 160)]]
        s.hand_poses()
    # ---- hands: finger bends that close round the grip, found once on the resting mesh
    def hand_poses(s):
        for q in "RL":
            d = s.side[q]; X, Y, Z = d["hand0"].T; meta = [s.ix[b + "." + q] for b in ("wrist", "metacarpal1", "metacarpal2", "metacarpal3", "metacarpal4")]; pal = s.v[(s.W[:, meta].sum(1) > .55)]; rel = pal - d["mcp0"]; along, up = rel @ Y, rel @ Z
            # the grip lies across the palm just behind the knuckles
            b = GDEEP[s.who]; m = np.abs(along - b) < .008; under = up[m].min(); d["gc"] = d["mcp0"] + Y * b + Z * (under - RG - .0006)      # centre of the grip in the resting hand
            d["flex"] = {}
            for mode in ("grip", "brake", "point"):
                fl = {}
                for i in range(2, 6):
                    J = [s.J("finger%d-%d.%s" % (i, j, q)) for j in (1, 2, 3)] + [s.t[s.ix["finger%d-3.%s" % (i, q)]]]; m = s.W[:, [s.ix["finger%d-%d.%s" % (i, j, q)] for j in (2, 3)]].sum(1) > .8; pt = s.v[m]; ax = nz(J[3] - J[1]); rf = np.median(np.linalg.norm((pt - J[1]) - ((pt - J[1]) @ ax)[:, None] * ax, axis=1)); T = RG + rf + .0022; ang = []
                    seg = [J[j + 1] - J[j] for j in range(3)]; Ls = [math.hypot(float(q_ @ Y), float(q_ @ Z)) for q_ in seg]; ph = [math.atan2(float(q_ @ Z), float(q_ @ Y)) for q_ in seg]; g1, g2, g3 = np.meshgrid(np.arange(.2, 1.5, .04), np.arange(.3, 1.7, .05), np.arange(.2, 1.2, .06), indexing="ij"); st_ = J[0] - d["gc"]; py, pz = np.full(g1.shape, float(st_ @ Y)), np.full(g1.shape, float(st_ @ Z)); co = .00004 * ((g1 - .9) ** 2 + (g2 - 1.1) ** 2 + (g3 - .75) ** 2); acc = 0
                    for j, gg in enumerate((g1, g2, g3)):
                        acc = acc + gg; dy, dz_ = Ls[j] * np.cos(ph[j] - acc), Ls[j] * np.sin(ph[j] - acc)
                        for f_ in (.35, .6, .85): r_ = np.hypot(py + f_ * dy, pz + f_ * dz_) - T; co = co + np.where(r_ < 0, 6 * r_ ** 2, r_ ** 2) * (1.0 if j else .5)
                        py, pz = py + dy, pz + dz_
                    b_ = np.unravel_index(co.argmin(), co.shape); ang = [float(g1[b_]), float(g2[b_]), float(g3[b_])]
                    if mode == "brake" and i == 2: ang = [ang[0] * .42 + .02, .62, .30]
                    if mode == "point": ang = [ph[0] - .08, ph[1] - ph[0] + .27, ph[2] - ph[1] + .20] if i == 2 else [1.46 + .04 * (i - 3), 1.74, 1.05]
                    fl[i] = ang
                d["flex"][mode] = fl
            JT = [s.J("finger1-%d.%s" % (j, q)) for j in (1, 2, 3)] + [s.t[s.ix["finger1-3." + q]]]; seg = [JT[j + 1] - JT[j] for j in range(3)]; best = (9, None); axs = [nz(cr(nz(.55 * Z - .80 * X), sg_)) for sg_ in seg]      # the thumb closes until it lies on the grip
            rt = [np.median(np.linalg.norm((pt - JT[j]) - ((pt - JT[j]) @ nz(seg[j]))[:, None] * nz(seg[j]), axis=1)) for j in (1, 2) for pt in [s.v[s.W[:, s.ix["finger1-%d.%s" % (j + 1, q)]] > .7]]]
            for a1 in np.arange(-.1, .95, .07):
                R1 = axang(axs[0], a1); P2 = JT[0] + R1 @ seg[0]
                for a2 in np.arange(.05, 1.15, .08):
                    R2 = R1 @ axang(axs[1], a2); P3 = P2 + R2 @ seg[1]
                    for a3 in np.arange(.05, 1.0, .10):
                        R3 = R2 @ axang(axs[2], a3); co = .00002 * ((a1 - .3) ** 2 + (a2 - .5) ** 2 + (a3 - .4) ** 2)
                        for pp, r_ in ((P2 + .6 * (P3 - P2), rt[0]), (P3 + .3 * (R3 @ seg[2]), rt[1]), (P3 + .75 * (R3 @ seg[2]), rt[1])): z_ = pp - d["gc"]; e_ = math.hypot(float(z_ @ Y), float(z_ @ Z)) - RG - r_ - .0024; co += 5 * e_ * e_ if e_ < 0 else e_ * e_
                        if co < best[0]: best = (co, (float(a1), float(a2), float(a3)))
            # pointing: the thumb lies over the bent middle finger
            F = [s.J("finger3-%d.%s" % (j, q)) for j in (1, 2, 3)] + [s.t[s.ix["finger3-3." + q]]]; R_ = np.eye(3); Q = [F[0]]; ex_ = []
            for j in range(3): sg_ = F[j + 1] - F[j]; R_ = R_ @ axang(nz(cr(Z, nz(sg_))), d["flex"]["point"][3][j]); Q.append(Q[-1] + R_ @ sg_)
            a_, b_ = Q[1], Q[2]; pt = s.v[s.W[:, s.ix["finger3-2." + q]] > .7]; ax = nz(F[2] - F[1]); rm = float(np.median(np.linalg.norm((pt - F[1]) - ((pt - F[1]) @ ax)[:, None] * ax, axis=1))); G_ = a_ + .45 * (b_ - a_); out_ = nz(G_ - .5 * (Q[0] + Q[3])); G_ = G_ + out_ * (rm + rt[1] - .001); bp = (9, None)
            v1 = axs[0]; v2 = nz(cr(v1, nz(seg[0]))); c0 = np.array([.4, .0, .5, .4]); wd = np.array([.9, .9, .5, .5]); sm_ = [(Q[1], Q[2], rm), (Q[2], Q[3], rm), (F[0], F[0] + Y * .06, rm)]
            def dseg(p_, a, b): u = max(0.0, min(1.0, float((p_ - a) @ (b - a) / ((b - a) @ (b - a))))); return float(np.linalg.norm(p_ - a - u * (b - a)))
            for lev in range(6):                                              # from coarse to fine
                for m1 in (-1, -.5, 0, .5, 1):
                    for m2 in (-1, -.5, 0, .5, 1):
                        x1, x2 = c0[0] + m1 * wd[0], c0[1] + m2 * wd[1]; R1 = rexp(v1 * x1 + v2 * x2); P2 = JT[0] + R1 @ seg[0]
                        for m3 in (-1, 0, 1):
                            a2 = min(1.2, max(-.05, c0[2] + m3 * wd[2])); R2 = R1 @ axang(axs[1], a2); P3 = P2 + R2 @ seg[1]
                            for m4 in (-1, 0, 1):
                                a3 = min(1.2, max(-.05, c0[3] + m4 * wd[3])); R3 = R2 @ axang(axs[2], a3); pads = ((P3 + .55 * (R3 @ seg[2]), rt[1]), (P3, rt[0]), (P2 + .6 * (P3 - P2), rt[0])); c_ = float(np.sum((pads[0][0] - G_) ** 2)) + .00001 * (x1 * x1 + x2 * x2 + (a2 - .4) ** 2 + (a3 - .3) ** 2)
                                for pp, r_ in pads:
                                    for a_, b_, r2_ in sm_: c_ += 6 * max(0.0, r_ + r2_ - .003 - dseg(pp, a_, b_)) ** 2
                                if c_ < bp[0]: bp = (c_, (x1, x2, a2, a3), float(np.linalg.norm(pads[0][0] - G_)))
                c0 = np.array(bp[1]); wd = wd * .5
            d["thumb_off"] = bp[2] * 1000; d["thumb"] = {"grip": best[1], "brake": best[1], "point": (0.0, bp[1][2], bp[1][3])}; d["thumb_base"] = v1 * bp[1][0] + v2 * bp[1][1]; d["thumb_at"] = bp[1]
    def point_turn(s, q):
        """small turn of the hand that puts the stretched index finger exactly on the line"""
        d = s.side[q]
        if "pt" not in d:
            R = np.repeat(np.eye(3)[None], s.nb, 0); p = s.h.copy(); s.fingers(R, p, q, np.eye(3), [("point", 1.0)]); a, b = s.ix["finger2-1." + q], s.ix["finger2-3." + q]; f = d["hand0"].T @ nz(p[b] + R[b] @ (s.t[b] - s.h[b]) - p[a]); ax = cr(f, np.array([0, 1.0, 0])); d["pt"] = axang(ax, math.asin(min(1.0, float(np.linalg.norm(ax))))) if np.linalg.norm(ax) > 1e-6 else np.eye(3)
            fx, yw = np.radians(PTF), np.radians(PTY); d["pt"] = np.array([[math.cos(yw), -math.sin(yw), 0], [math.sin(yw), math.cos(yw), 0], [0, 0, 1.0]]) @ np.array([[1.0, 0, 0], [0, math.cos(fx), math.sin(fx)], [0, -math.sin(fx), math.cos(fx)]]) @ d["pt"]          # wrist bent a little down (PTF) and towards the thumb (PTY), so that the finger is seen in its length
        return d["pt"]
    def on_lever(s, q, RH, base):
        """bends of the index finger that lay its tip on the front of the brake lever (few Newton steps, smooth)"""
        d = s.side[q]; X, Y, Z = d["hand0"].T
        if "ixf" not in d:
            J = [s.J("finger2-%d.%s" % (j, q)) for j in (1, 2, 3)] + [s.t[s.ix["finger2-3." + q]]]; seg = [J[j + 1] - J[j] for j in range(3)]; m = s.W[:, s.ix["finger2-3." + q]] > .7; pt = s.v[m]; ax = nz(seg[2]); d["ixf"] = ([math.hypot(float(a @ Y), float(a @ Z)) for a in seg], [math.atan2(float(a @ Z), float(a @ Y)) for a in seg], float(np.median(np.linalg.norm((pt - J[2]) - ((pt - J[2]) @ ax)[:, None] * ax, axis=1))))
        (l1, l2, l3), (f1, f2, f3), rf = d["ixf"]
        if "ixt" not in d:                                                   # length and direction of the bent finger for every bend of its middle joint
            b = np.linspace(.04, 1.5, 120); vy = l1 * math.cos(f1) + l2 * np.cos(f2 - b) + .55 * l3 * np.cos(f3 - 1.5 * b); vz = l1 * math.sin(f1) + l2 * np.sin(f2 - b) + .55 * l3 * np.sin(f3 - 1.5 * b); d["ixt"] = (np.hypot(vy, vz)[::-1], b[::-1], np.unwrap(np.arctan2(vz, vy))[::-1])
        T = np.array([base[0], .3755 + rf + .0026, 1.0255]) - base; ty, tz = float(T @ (RH @ Y)), float(T @ (RH @ Z)); D = math.hypot(ty, tz); L, bb, ph = d["ixt"]; o = np.argsort(L); q_ = L[-1] - D; w_ = .006; Dc = L[-1] - .5 * (q_ + math.sqrt(q_ * q_ + w_ * w_)); b = float(np.interp(Dc, L[o], bb[o])); a = float(np.interp(b, bb[::-1], ph[::-1])) - math.atan2(tz, ty); a = -.30 + .5 * ((a + .30) + math.sqrt((a + .30) ** 2 + .01)); a = min(a, 1.2)
        return a, b, .5 * b, max(0.0, D - Dc)
    def fingers(s, R, p, q, RH, mix, idx=None):
        """mix: list of (mode, weight)"""
        d = s.side[q]; X, Y, Z = d["hand0"].T; ix, h = s.ix, s.h; w0 = ix["wrist." + q]
        for i in range(1, 5): b = ix["metacarpal%d.%s" % (i, q)]; R[b] = RH; p[b] = p[w0] + RH @ (h[b] - h[w0])
        for i in range(1, 6):
            Rp = RH; pb = ix["wrist.%s" % q] if i == 1 else ix["metacarpal%d.%s" % (i - 1, q)]; Zc = Z
            for j in range(1, 4):
                b = ix["finger%d-%d.%s" % (i, j, q)]; dv = nz(s.t[b] - h[b])
                if i == 1:
                    th = sum(w * d["thumb"][m][j - 1] for m, w in mix); ax = nz(cr(nz(.55 * Z - .85 * d["sg"] * 0 * X + .80 * X * -1), dv)); loc = axang(ax, th)
                    if j == 1:
                        wp_ = sum(w for m, w in mix if m == "point")
                        if wp_ > 0: loc = rexp(d["thumb_base"] * wp_) @ loc
                else: th = sum(w * (idx[j - 1] if idx is not None and i == 2 and m == "brake" else d["flex"][m][i][j - 1]) for m, w in mix); loc = axang(nz(cr(Z, dv)), th)
                p[b] = p[pb] + Rp @ (h[b] - h[pb]); Rp = Rp @ loc; R[b] = Rp; pb = b
    # ---- the plan: what the body does at this moment
    def plan(s, a):
        w = s.who == "woman"; t, tau = a["t"], a["tau"]; ped, sq, fly, stop, lean, c = a["ped"], a["squat"], a["fly"], a["stop"], a["lean"], a["crank"]; leg = s.side["R"]["l1"] + s.side["R"]["l2"]; ride_ = 1 - stop; lv = (min(1.0, a["speed"] / 6.0) if t > .1 else 1.0) * ride_
        g = lambda x, x0, x1, e=.35: sm((x - x0) / e + .5) * (1 - sm((x - x1) / e + .5))
        up = (g(t, -9, 2.3) + g(t, 7.9, 9.7)) if w else (g(t, -9, .15) + g(t, 2.0, 3.0) + g(t, 8.0, 9.9) + g(t, 32.8, 35.7))
        up = min(up, 1.0) * ped; sd = wob if False else wobc; k0 = 100 if w else 200; n = lambda i, f0, f1, m=5: sd(tau, k0 + i, f0, f1, m)
        cs, sn = math.cos(c), math.sin(c); lk = a["look"] * (1 - stop)
        # level pedals, attack position / pedalling low over the saddle / standing sprint
        y0, z0, tp0, tc0 = -.40, .47 + math.sqrt((.855 * leg) ** 2 - .23 ** 2), .80, 1.12
        y1, z1, tp1, tc1 = -.395, (1.075 if w else 1.105), .68, 1.00
        y2, z2, tp2, tc2 = -.265, .47 + .80 * leg, .60, .86
        N_ = 1.0 if stop < 1 else 0.0; e_ = sm(stop); bk = sm((t - 39.53) / .55) * N_; Q = NEU[s.who]; at = max(g(t, m - d / 2, m + d / 2, .34) * h_ for m, d, h_ in ATT[s.who]) * N_          # N_: the riding pose of 2026-12-31 (back upright, arms nearly long); from step 4890 on the pose of the end scene as it was
        (y0, z0, tp0, tc0), (y1, z1, tp1, tc1), (y2, z2, tp2, tc2) = [[u_ * (1 - N_) + v_ * N_ for u_, v_ in zip(o_, (q_[0], q_[1] if q_[1] > .9 else .47 + math.sqrt((q_[1] * leg) ** 2 - .23 ** 2 * (i_ == 0)), q_[2], q_[3]))] for i_, (o_, q_) in enumerate(zip(((y0, z0, tp0, tc0), (y1, z1, tp1, tc1), (y2, z2, tp2, tc2)), Q))]
        y, z, tp, tc = [x0 * (1 - ped) + ped * (x1 * (1 - up) + x2 * up) for x0, x1, x2 in ((y0, y1, y2), (z0, z1, z2), (tp0, tp1, tp2), (tc0, tc1, tc2))]
        x = 0.0
        # crouch and stretch
        jump = sq * (1 if abs(lean) < .05 else .5) * ride_; z -= (.120 if w else .145) * (1 - .80 * N_) * jump * leg / .85; y -= .105 * jump; tp += .10 * jump; tc += .16 * jump
        at_ = max(at, jump * N_); z -= .050 * at * leg / .85; y -= .030 * at_; tp += .10 * at_; tc += (.25 if w else .23) * at_ - .16 * jump * N_; pt = s.slope(tau) * N_; y -= BK[0] * bk; z -= BK[1] * bk * leg / .85; tc += BK[2] * bk; tp += BK[3] * bk; tc += .70 * pt; tp += .35 * pt; y += .22 * min(pt, 0.0) + .06 * max(pt, 0.0)
        st = (fly * (1 - N_) + s.calm(tau, 3) * N_) * (1 - sq) * ride_; z += .030 * st; y -= .035 * st; tp -= .10 * st; tc -= .10 * st
        # crank rhythm
        amp = ped * (.45 + .55 * up); x += .036 * cs * amp; z += (.012 + .010 * up) * math.cos(2 * c + .5) * ped; roll_p = -.075 * sn * amp; yaw_p = .070 * cs * amp; roll_c = .045 * sn * amp - .05 * cs * up * ped; yaw_c = -.055 * cs * amp; x_c = .012 * cs * amp
        # bends: the bike goes down, the body stays up
        x += .165 * lean * ride_ * (1 - .5 * ped); z += (.045 if w else .06) * min(1.0, abs(lean) / .4) * ped * (1 - up) * ride_; roll_p += .26 * lean * ride_; roll_c += .46 * lean * ride_; yaw_p += .10 * lean * ride_; yaw_c += .22 * lean * ride_; z -= .035 * abs(lean) / .6 * ride_ * (1 - N_) + BZ * abs(lean) / .6 * N_; tc -= BT * abs(lean) / .6 * N_; x -= BX * lean * ride_ * N_; roll_c -= BR * lean * ride_ * N_; yaw_c -= BY * lean * ride_ * N_
        # bumps: the bike jumps under the body, the body floats
        bump = (a["fork"] - .030) * .55 + (a["shock"] - .020) * .5; q = (1 - .45 * ped); hop = s.calm(tau) * N_; z -= hop * (1 - .25 * ped); live = 1.35 if w else 1.0; tc += N_ * live * lv * (.026 * n(14, .15, .55) + .10 * hop); y += N_ * live * lv * .010 * n(15, .15, .5); x += N_ * live * lv * .012 * n(16, .2, .7); roll_c += N_ * live * lv * .035 * n(17, .2, .7); yaw_c += N_ * live * lv * .045 * n(18, .2, .7); z += (-.45 * (1 - N_) * bump + .013 * (1 - .65 * N_) * n(1, 1.1, 3.2) * q + .006 * (1 - .65 * N_) * n(2, 3.5, 6.5) * q) * lv; y += .009 * n(3, .7, 2.4) * lv; x += .009 * n(4, .5, 1.9) * lv
        tp += .022 * n(5, .8, 2.6) * lv; tc += (.028 * n(6, .8, 3.0) + (.5 - .4 * N_) * bump) * lv; roll_c += .026 * n(7, .7, 2.6) * lv; yaw_c += .030 * n(8, .4, 1.6) * lv; roll_p += .020 * n(9, .6, 2.2) * lv
        # breathing (deep, about 38 breaths a minute)
        br = math.sin(6.283 * (.62 if w else .56) * tau + (0 if w else 1.3)); br = br + .25 * math.sin(2 * 6.283 * (.62 if w else .56) * tau); bre = br * (.55 + .45 * stop); tc -= .012 * bre * (1 + stop); clav_up = .035 * bre
        # looking back (the man)
        yaw_c += .42 * lk; yaw_p += .10 * lk; roll_c += -.06 * lk; x += -.010 * lk; tc -= .10 * abs(lk)
        # laughing
        la = (sm((t - 44.30) / .35) if w else sm((t - 42.75) / .5)) * stop; ha, sw = puffs(s.who, t); ha *= stop; sw *= stop; clav_up += (.070 if w else .062) * ha + .030 * sw
        # stopped: astride in front of the saddle, left foot on the ground
        ys, zs = (-.125, None); hp = {}; tps, tcs = (.16, .38) if w else (.10, .25); ys = -.055 if w else -.120; zs = .096 + math.sqrt((.992 * leg) ** 2 - (.115 if w else .125) ** 2) - .012; xs = -.070; ysw = 0.0
        sway = .022 * n(11, .16, .42) * stop; xs += sway; tcs += .035 * n(12, .15, .45) + (.020 if w else .022) * ha + (.075 if w else .105) * sw; call = sm((t - 43.30) / .25) * (1 - sm((t - 44.15) / .3)) * stop if w else 0.0; tcs += .155 * call * (1 + .14 * math.sin(6.283 * 3.4 * tau)); tcs -= .36 * la if w else -.05 * la; tps -= .12 * la if w else 0; clav_up += .05 * call
        gay = (.35 * sm((t - 41.0) / .7) + .65 * sm((t - (42.6 if w else 42.35)) / .6)) * stop      # how far they have given in to the laughing: he leans over the bar towards the dog, she tips to the side
        if w: tcs += .10 * gay * (1 - call) - .02; ys -= .012 * gay
        else: tcs += .27 * gay; tps += .05 * gay; ys -= .045 * gay
        rc = a["reach"]; yawr = .26 if w else -.36 + .30 * rc; rolr = (-.05 + SIDE * gay * (1 - .35 * call)) if w else -.03 - .13 * rc
        e = sm(stop); arc = math.sin(math.pi * e)
        pel = np.array([x * (1 - e) + xs * e, y * (1 - e) + ys * e, z * (1 - e) + zs * e + .02 * arc]); tp = tp * (1 - e) + tps * e; tc = tc * (1 - e) + tcs * e; roll_p = roll_p * (1 - e) + (.095 + .9 * sway) * e; roll_c = roll_c * (1 - e) + (rolr - .6 * sway) * e; yaw_p = yaw_p * (1 - e) + (.08 if w else -.13) * e; yaw_c = yaw_c * (1 - e) + (.03 * n(13, .2, .5) + yawr) * e
        return dict(pel=pel, tp=tp, tc=tc, roll_p=roll_p, roll_c=roll_c, yaw_p=yaw_p, yaw_c=yaw_c, x_c=x_c, up=up, clav=clav_up, br=bre, la=la, ha=ha, sw=sw, gay=gay, e=e, lv=lv, n=n, lk=lk, rc=rc, jump=jump, st=st, call=call, N_=N_ * (1 - e_), Nr=N_, bk=bk, at=at_)
    def calm(s, tau, i=1):
        """how far the bike hops up (+) or drops (-) against its own smooth way, metres: arms and legs take that, the chest does not"""
        if getattr(s, "_calm", None) is None:
            import ride
            A = [ride.args(s.who, k) for k in range(0, min(5000, ride.K_E), 3)]; T = np.array([q["tau"] for q in A]) + 1e-9 * np.arange(len(A)); C = np.array([q["M"][2, 3] + q["M"][2, 2] for q in A]); g_ = np.arange(0, T[-1], .02); at = lambda v: np.interp(g_, T, v)
            def low(v, w_): m = int(w_ * 200); f = np.exp(-.5 * (np.arange(-m, m + 1) * .02 / w_) ** 2); return np.convolve(np.pad(v, m, "edge"), f / f.sum(), "valid")
            z = at(C); air = np.clip(low(np.maximum(at(np.array([q["fly"] for q in A])) > .02, at(np.array([q["squat"] for q in A])) > .3).astype(float), .12) * 1.6, 0, 1); s._calm = (g_, .042 * np.tanh(.90 * (z - low(z, .24)) / .042) * (1 - air), .25 * np.tanh(low(at(np.array([q["pitch"] for q in A])), .10) / .25), low(at(np.array([q["fly"] for q in A])), .045))
        return float(np.interp(tau, s._calm[0], s._calm[i]))
    def slope(s, tau): return s.calm(tau, 2)
    def solve(s, a, grips=None, feet=None):
        """a: ride.args dictionary. Returns R, p for all bones plus H, N (bike frame) and a few numbers for checks"""
        a = dict(a); f_ = np.array([-math.sin(a["heading"]), math.cos(a["heading"]), 0.0]) * AWAY[s.who] * sm((a["t"] - 37.0) / 2.5); a["eye"] = np.asarray(a["eye"], float) + f_; a["target"] = np.asarray(a["target"], float) + f_; g = s.plan(a); ix, h, J = s.ix, s.h, s.J; R = np.repeat(np.eye(3)[None], s.nb, 0); p = np.zeros((s.nb, 3)); w = s.who == "woman"; e = g["e"]; M = a["M"]; Mi = M[:3, :3].T; ped, lean, c, tau, t = a["ped"], a["lean"], a["crank"], a["tau"], a["t"]; ck = {}
        Rp = rz(g["yaw_p"]) @ ry(g["roll_p"]) @ rx(-g["tp"]); Rc = rz(g["yaw_c"]) @ ry(g["roll_c"]) @ rx(-g["tc"])
        hipmid = (J("upperleg01.R") + J("upperleg01.L")) / 2; i0 = ix["pelvis"]; R[i0] = Rp; p[i0] = g["pel"] - Rp @ (hipmid - h[i0]); last = i0
        def foot(q):
            d = s.side[q]; sg = d["sg"]; cc = c if sg > 0 else c + math.pi; back = math.cos(cc) < 0; pdl = BB + np.array([sg * PX, CR * math.cos(cc), CR * math.sin(cc)])
            fp = (.16 * math.cos(cc - 2.3) - .06) * ped + (1 - ped) * (.10 if back else .16) - .10 * g["st"] * (1 if back else .3)          # foot pitch: + = heel down
            Rf = rz(-sg * (.10 + .03 * g["n"](30 + (sg > 0), .3, .9) * (1 - ped))) @ rx(fp); B = pdl + np.array([sg * .012, .004, PTOP + SOLE])
            if feet is not None and q in feet: B = feet[q][0] + np.array([sg * .012, .004, 0]) + feet[q][1] * (PTOP + SOLE)
            if q == "L" and e > 0:                                       # off the pedal in an arc, down to the ground
                gx, gy = (-.235, -.13) if w else (-.255, -.13); G = np.array([gx, gy, -(M[2, 0] * gx + M[2, 1] * gy) / M[2, 2] + SOLE + .002]); u = sm(e * 1.25); up_ = nz(Mi @ np.array([0, 0, 1.0])); B = B * (1 - u) + G * u + np.array([-.07, -.01, .05]) * math.sin(math.pi * u); Rf = sl(Rf, fr(up_, np.array([1.0, 0, 0])) @ fr(np.array([0, 0, 1.0]), np.array([1.0, 0, 0])).T @ rz(.20), u)
            return B, Rf
        ft = {q: foot(q) for q in "RL"}
        S_ = p[i0] + (s.seat - h[i0]) @ Rp.T; lift = 0.0                        # the seat stays on top of saddle and top tube (soft flesh and cloth may give a little)
        for ys_, hw_, zt_, give, far in ((SAD[0], SAD[1], SAD[2], .010, .13), (TUB[0], TUB[1], TUB[2], -.006, .045)): c_ = np.clip((np.interp(S_[:, 1], ys_, hw_) + .010 - np.abs(S_[:, 0])) / .030, 0, 1) * (np.abs(s.seat[:, 0]) < far); lift = max(lift, float((c_ * c_ * (3 - 2 * c_) * (np.interp(S_[:, 1], ys_, zt_) - give - S_[:, 2])).max()))
        p[i0, 2] += lift; ck["seat_lift"] = lift * 1000
        for _ in range(3):
            ov = 0.0
            for q in "RL":
                d = s.side[q]; r_ = float(np.linalg.norm(ft[q][0] + ft[q][1] @ rx(-.12 * (1 - e)) @ (d["ank0"] - d["ball0"]) - (p[i0] + Rp @ (J("upperleg01." + q) - h[i0])))) / (d["l1"] + d["l2"]) - (.925 + .055 * e); wd = .02 * (1 - .8 * e); ov = max(ov, .5 * (r_ + math.sqrt(r_ * r_ + wd * wd)))
            p[i0, 2] -= ov * (s.side["R"]["l1"] + s.side["R"]["l2"])
        N_ = g["N_"]
        for it_ in range(6 if N_ > 0 else 1):
            last = i0
            for b, f in (("spine05", .10), ("spine04", .32), ("spine03", .56), ("spine02", .82), ("spine01", 1.0)):
                i = ix[b]; R[i] = sl(Rp, Rc, f); p[i] = p[last] + R[last] @ (h[i] - h[last]); last = i
            if N_ <= 0 or it_ == 5: break
            ov = np.zeros(3)                                         # an arm that would be stretched pulls the whole trunk along a little
            for q in "RL":
                d = s.side[q]; to = GRIP * [d["sg"], 1, 1] - (p[last] + Rc @ (h[ix["upperarm01." + q]] - h[last])); r_ = float(np.linalg.norm(to)) / (d["a1"] + d["a2"]) - FAR; L_ = min(1.0, abs(lean) / .4); ov += nz(to) * [.4 + .6 * L_, 1.0, .35 + .65 * L_] * .5 * (r_ + math.sqrt(r_ * r_ + .0002)) * (d["a1"] + d["a2"]) * .46
            p[i0] = p[i0] + ov * N_; ck["pull"] = ck.get("pull", 0) + 1000 * float(np.linalg.norm(ov)) * N_
        sp1 = last
        # ---- head: looks along the trail, at the dog in the end
        nk0 = p[sp1] + Rc @ (h[ix["neck01"]] - h[sp1]); hd0 = nk0 + sl(Rc, np.eye(3), .55) @ (J("head") - J("neck01")); lk = g["lk"]; n = g["n"]; lv = g["lv"]
        yaw = lk * 1.62 + .50 * lean * (1 - e) + .045 * n(20, .25, .9) * lv; pit = -.10 - a["pitch"] * .75 - .10 * abs(lk) + .035 * n(21, .4, 1.6) * lv - .10 * g["jump"]; rol = .72 * lean * (1 - e) + .03 * n(22, .4, 1.3) * lv + .10 * lk - .03 * math.cos(c) * g["up"]
        d = Mi @ (a["eye"] - M[:3, 3]) - (hd0 + np.array([0, .06, .08])); ye, pe = math.atan2(-d[0], d[1]), math.atan2(d[2], math.hypot(d[0], d[1])); la = g["la"]
        if w: ye += .02 * n(23, .2, .7); pe += .02 * n(24, .2, .6) + .62 * la - .05 * g["ha"] + .05 * g["call"] * math.sin(6.283 * 3.4 * tau + 1); ro = .06 + (.13 if SIDE > 0 else -.19) * g["gay"] + .05 * la + .035 * n(25, .25, .7); pe -= .03 * g["sw"]
        else: ye += .20 * sm((t - 42.9) / .4) * math.sin(6.283 * 1.35 * (tau - 35.93)) * (1 - .35 * sm((t - 44.2) / .6)); pe += .05 * sm((t - 42.7) / .5) - .04 * g["ha"] + .015 * n(24, .2, .6); ro = -.05 + .05 * la - .06 * g["gay"] + .035 * n(25, .25, .7); pe += .05 * g["gay"]
        gz = sm((t - 39.6) / .9) if e > 0 or t > 39 else 0.0; dy = (ye - yaw + math.pi) % (2 * math.pi) - math.pi; yaw, pit, rol = yaw + dy * gz, pit * (1 - gz) + pe * gz, rol * (1 - gz) + ro * gz
        Rh = rz(yaw) @ rx(pit) @ ry(rol); last = sp1
        for b, f in (("neck01", .22), ("neck02", .50), ("neck03", .78), ("head", 1.0)):
            i = ix[b]; R[i] = sl(Rc, Rh, f * (1 - N_) + N_ * f ** 1.75); p[i] = p[last] + R[last] @ (h[i] - h[last]); last = i
        H = np.eye(4); H[:3, :3] = Rh; H[:3, 3] = p[last]; N = np.eye(4); N[:3, :3] = R[ix["neck01"]]; N[:3, 3] = p[ix["neck01"]]; ck["neck_turn"] = math.degrees(np.linalg.norm(rlog(Rc.T @ Rh)))
        # ---- legs
        for q in "RL":
            d = s.side[q]; sg = d["sg"]; A = p[i0] + Rp @ (J("upperleg01." + q) - h[i0]); B, Rf = ft[q]
            inside = max(0.0, -sg * lean) * (1 - e) / .6; pole = np.array([sg * (.22 * (1 - ped) + .10 * ped + .45 * inside + .10 * g["jump"]) , 1.0, .05])
            if q == "R": pole = pole * (1 - e) + np.array([.62, 1.0, 0]) * e
            else: pole = pole * (1 - e) + np.array([-.16, 1.0, 0]) * e
            for it in range(4):
                An = B + Rf @ (d["ank0"] - d["ball0"]); K, ratio = ik(A, An, d["l1"], d["l2"], pole); over = math.asin(max(-1, min(1, float(Rf[:, 1] @ nz(K - An))))) - .33
                if it == 3 or abs(over) < .004: break
                over = .5 * (over + math.sqrt(over * over + .0036)) if it == 0 else max(over, 0)
                Rf = Rf @ rx(-over * .75)
            K, ratio = ik(A, An, d["l1"], d["l2"], pole); th, sh = nz(K - A), nz(An - K) if ratio < .9985 else nz(K - A); An_ = K + nz(An - K) * d["l2"]; ax = cr(sh, th); ax = nz(ax) if np.linalg.norm(ax) > .05 else nz(cr(nz(pole), th)) ; ax = ax if ax[0] > 0 else -ax
            Rt = fr(th, ax) @ d["leg0"][0].T; Rs = fr(sh, ax) @ d["leg0"][1].T; i1, i2, i3, i4, i5 = [ix[b + "." + q] for b in ("upperleg01", "upperleg02", "lowerleg01", "lowerleg02", "foot")]
            R[i1], tw = twist_part(Rt, Rp, h[i3] - h[i1], .45); p[i1] = A; R[i2] = Rt; p[i2] = A + Rt @ (h[i2] - h[i1]); R[i3] = Rs; p[i3] = K; dz = nz(h[i5] - h[i4]); Rsf, twf = twist_part(Rf, Rs, dz, 0.0); R[i4] = Rs @ axang(dz, twf * .45); p[i4] = K + Rs @ (h[i4] - h[i3]); R[i5] = Rf; p[i5] = An_
            ck["leg_" + q] = ratio; ck["knee_" + q] = math.degrees(math.acos(max(-1, min(1, -th @ sh)))); ck["ankle_" + q] = math.degrees(math.asin(max(-1, min(1, float(Rf[:, 1] @ -sh))))); ck["foot_miss_" + q] = float(np.linalg.norm(An_ - An)); ck["tw_ankle_" + q] = math.degrees(twf); ck["tw_hip_" + q] = math.degrees(tw)
        # ---- arms
        for q in "RL":
            d = s.side[q]; sg = d["sg"]; G, ga = GRIP * [sg, 1, 1], GAX * [sg, 1, 1]
            if grips is not None: G, ga = grips[q]
            G = G + ga * (.005 * n(50 + (sg > 0), .25, .8) + .002 * g["ha"]) * e
            ic, ih, i1, i2, i3, i4, iw = [ix[b + "." + q] for b in ("clavicle", "shoulder01", "upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist")]
            S0 = p[sp1] + Rc @ (h[i1] - h[sp1]); to = G - S0; rel = Rc.T @ nz(to); reach = np.linalg.norm(to) / (d["a1"] + d["a2"] + .07); pro = .16 + .62 * max(0.0, reach - .76); el = .06 - (.07 + .05 * max(0.0, sg * lean) / .6) * N_ * (1 - e) - .10 * e - .05 * g["gay"] + g["clav"] + .10 * g["up"] * max(0, -sg * math.cos(c))
            Rcl = Rc @ rz(sg * pro) @ ry(-sg * el); R[ic] = Rcl; p[ic] = p[sp1] + Rc @ (h[ic] - h[sp1]); R[ih] = Rcl; p[ih] = p[ic] + Rcl @ (h[ih] - h[ic]); A = p[ih] + Rcl @ (h[i1] - h[ih])
            f0 = nz(G - A); perp = nz(f0 - ga * float(f0 @ ga)); pitch0 = math.atan2(-perp[2], math.hypot(perp[0], perp[1])); pit_ = max(-.10, min(.62, .30 + .42 * (pitch0 - .55))) + (.060 * n(52 + (sg > 0), .25, .9) + .030 * g["ha"]) * e; fwd = nz(np.array([0, 1.0, 0]) - ga * float(ga[1])); upv = nz(cr(ga, fwd)) * sg; upv = upv if upv[2] > 0 else -upv
            Y0 = fwd * math.cos(pit_) - upv * math.sin(pit_); Z = fwd * math.sin(pit_) + upv * math.cos(pit_); X0 = ga
            lam = lambda a_, b_: a_ * (1 - ped) + b_ * ped; inside = max(0.0, -sg * lean) * (1 - e) / .6; pole = np.array([sg * lam(.90, .72), lam(-.38, -.50), lam(.20, -.10 + .10 * g["up"]) + .25 * g["jump"] - .35 * inside]); 
            Nr = g["Nr"]
            if Nr > 0:                                              # neutral: out, back and a little down; attack: more out; in a bend the outer elbow up and out, the inner arm long
                o_ = max(0.0, sg * lean) / .6; hi = g["at"]; k_ = 60 + 4 * (sg > 0); lv_ = (1.3 if w else 1.0) * lv; po = np.array([sg * (.72 + PX_ * hi + OX * o_ + .10 * n(k_, .25, .9) * lv_), -.55 + .15 * hi + .10 * n(k_ + 1, .25, .9) * lv_, -.42 + PZ_ * hi - OZ * o_ + .16 * n(k_ + 2, .3, 1.1) * lv_]); po = po + np.array([sg * BP[0], BP[1], BP[2]]) * g["bk"]; pole = pole * (1 - Nr) + po * Nr
            pole = pole * (1 - e) + np.array([sg * (.42 if w else .34), -.80, -.55]) * e; mix = [("brake", 1.0)]; dl = .10
            for it in range(3):
                HF = np.stack([X0 * math.cos(dl) + Y0 * math.sin(dl), Y0 * math.cos(dl) - X0 * math.sin(dl), Z], 1); RH = HF @ d["hand0"].T; W_ = G + RH @ (d["wr0"] - d["gc"])
                if it == 2: break
                E_, _ = ik(A, W_, d["a1"], d["a2"], pole); fw = nz(W_ - E_); dl = .46 * math.tanh(.62 * math.atan2(-float(fw @ X0), float(fw @ Y0)) / .46)
            if q == "R" and g["rc"] > 0:                                # he points at the dog
                rc = g["rc"]; T = Mi @ (a["target"] + PAIM - M[:3, 3]); bo = .085 * g["ha"] - .055 * (1 - g["sw"]); ue = nz(UARM + np.array([.02 * n(40, .4, 1.1), .02 * n(42, .4, 1.1), .03 * n(41, .5, 1.4) + bo])); T = T + np.array([0, 0, .45 * bo]); E0 = A + ue * d["a1"]; Wp = E0 + nz(T - E0) * d["a2"]; Yp = nz(T - Wp); side = nz(cr(Yp, np.array([0, 0, 1.0]))); Zp = nz(cr(side, Yp)); Xp = side; ro_ = ROLL; Xq = Xp * math.cos(ro_) - Zp * math.sin(ro_); Zq = cr(Xq, Yp); HP = np.stack([Xq, Yp, Zq if Zq @ (Zp + .3 * Xp) > 0 else -Zq], 1); 
                if np.linalg.det(HP) * np.linalg.det(HF) < 0: HP[:, 0] *= -1
                ry_ = axang(HP[:, 0], 0.0); RP = HP @ s.point_turn(q) @ d["hand0"].T; u = sm(rc); RH = sl(RH, RP, u); W_ = W_ * (1 - u) + Wp * u + np.array([.05, -.10, .06]) * math.sin(math.pi * u); pole = pole * (1 - u) + ue * u; v_ = sm(rc * 2.2); mix = [("brake", 1 - v_), ("point", v_)]
            E, ratio = ik(A, W_, d["a1"], d["a2"], pole); ua, fa = nz(E - A), nz(W_ - E); nrm = cr(ua, fa); nrm = nz(nrm) if np.linalg.norm(nrm) > .03 else nz(cr(ua, -nz(pole)))
            Ru = fr(ua, nrm) @ d["arm0"][0].T; Rf = fr(fa, nrm) @ d["arm0"][1].T; W1 = E + fa * d["a2"]; R[i1], tw = twist_part(Ru, Rcl, h[i3] - h[i1], .35); p[i1] = A; R[i2] = Ru; p[i2] = A + Ru @ (h[i2] - h[i1]); R[i3] = Rf; p[i3] = E; ax = nz(h[iw] - h[i4]); _, twh = twist_part(RH, Rf, ax, 0.0); R[i3] = Rf @ axang(ax, twh * .12); R[i4] = Rf @ axang(ax, twh * .60); p[i4] = E + Rf @ (h[i4] - h[i3]); R[iw] = RH; p[iw] = W1
            b_ = ix["metacarpal1." + q]; idx = s.on_lever(q, RH, W1 + RH @ (h[ix["finger2-1." + q]] - h[iw])) if mix[0][1] > .01 else None; ck["lever_miss_" + q] = 1000 * idx[3] if idx else 0.0; s.fingers(R, p, q, RH, mix, idx); ck["arm_" + q] = ratio; ck["elbow_" + q] = math.degrees(math.acos(max(-1, min(1, -ua @ fa)))); hl = d["hand0"].T @ RH.T @ fa; ck["wr_flex_" + q] = math.degrees(math.atan2(hl[2], hl[1])); ck["wr_dev_" + q] = math.degrees(math.atan2(hl[0], hl[1])); ck["tw_fore_" + q] = math.degrees(twh); ck["tw_up_" + q] = math.degrees(tw); ck["grip_miss_" + q] = float(np.linalg.norm(W1 - W_))
        return dict(R=R, p=p, H=H, N=N, ck=ck, br=g["br"], g=g)
    def ramp(s, P, u):
        """the way from the resting pose (u 0) to P (u 1), all joints kept together"""
        ix = s.ix; par = {}; ch = ["pelvis", "spine05", "spine04", "spine03", "spine02", "spine01", "neck01", "neck02", "neck03", "head"]; par.update(zip(ch[1:], ch[:-1]))
        for q in ("." + x for x in "RL"):
            for c_ in (["pelvis", "upperleg01", "upperleg02", "lowerleg01", "lowerleg02", "foot"], ["spine01", "clavicle", "shoulder01", "upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist"]): c_ = [c_[0]] + [b + q for b in c_[1:]]; par.update(zip(c_[1:], c_[:-1]))
            for i in range(1, 5): par["metacarpal%d%s" % (i, q)] = "wrist" + q
            for i in range(1, 6): par["finger%d-1%s" % (i, q)] = "wrist" + q if i == 1 else "metacarpal%d%s" % (i - 1, q); par["finger%d-2%s" % (i, q)] = "finger%d-1%s" % (i, q); par["finger%d-3%s" % (i, q)] = "finger%d-2%s" % (i, q)
        R = np.array([sl(np.eye(3), r, u) for r in P["R"]]); p = np.zeros_like(P["p"]); done = {"pelvis"}; p[ix["pelvis"]] = s.h[ix["pelvis"]] * (1 - u) + P["p"][ix["pelvis"]] * u; todo = [b for b in s.bn if b != "pelvis"]
        while todo:
            for b in list(todo):
                if par[b] in done: i, j = ix[b], ix[par[b]]; p[i] = p[j] + R[j] @ (s.h[i] - s.h[j]); done.add(b); todo.remove(b)
        return dict(P, R=R, p=p)
    def skin(s, P, v=None, W=None, mats=False):
        v = s.v if v is None else v; W = s.W if W is None else W; off = P["p"] - np.einsum("bij,bj->bi", P["R"], s.h); A = (W @ P["R"].reshape(s.nb, 9)).reshape(-1, 3, 3); o = np.einsum("nij,nj->ni", A, v) + W @ off; return (o, A) if mats else o
def lerp_args(who, kf):
    import ride; k = int(math.floor(kf)); u = kf - k; a = ride.args(who, k)
    if u < 1e-6: return a
    b = ride.args(who, k + 1); return {q: (a[q] * (1 - u) + b[q] * u) if not isinstance(a[q], (int, np.integer)) else a[q] for q in a}
