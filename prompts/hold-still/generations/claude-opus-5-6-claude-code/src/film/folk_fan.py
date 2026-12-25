"""the ride in and the ride out of 1913: nearest distances between the riders at every moment, and the smallest delays that keep them apart.  FOLK_NEW=1 blender -b -P src/folk_fan.py -- out/n1913.blend"""
import bpy, sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, folk, folk_1913 as F
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(a[0]) as (x, y): y.collections = ["folk_1913"]
fr = F.frame(); X, Y = fr[1], fr[2]; P = {}
for k in range(1, 10):
    V, Q, n, S = [], [], 0, []
    for o in bpy.data.collections[f"folk_1913_{k}"].all_objects:
        if o.type != "MESH" or not any(s in o.name for s in ("horse", "breeches", "legging", "stirrup", "shoes", "saddle")): continue
        v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); V.append(v); Q += [[i + n for i in g.vertices] for g in o.data.polygons]; S += ["horse" in o.name] * len(o.data.polygons); n += len(v)
    V = np.concatenate(V).astype(float); sp, M = F.spot(k); at = sp + M @ np.array([0, .62, 0]); at = at * [1, 1, 0]; P[k] = V, BVHTree.FromPolygons(V.tolist(), Q), V[::29], at, math.radians(F.R[k]["yaw"]), np.array([V[:, 0].mean(), V[:, 1].mean(), 0]), S, Q
print("ready", flush=True)
def rot(g): c, s = math.cos(g), math.sin(g); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
def place(k, r):
    if r is None: return np.eye(3), np.zeros(3)
    x, y, full, turn, e = r; at, yaw = P[k][3], P[k][4]; R = rot((math.radians(full) - yaw) * turn); return R, at + X * x - Y * y - R @ at
def gap(i, ri, j, rj, stop):
    Ri, ti = place(i, ri); Rj, tj = place(j, rj)
    if np.linalg.norm((Ri @ P[i][5] + ti - Rj @ P[j][5] - tj)[:2]) > 3.4: return 9.
    g = 9.
    for a_, Ra, ta, b_, Rb, tb in ((i, Ri, ti, j, Rj, tj), (j, Rj, tj, i, Ri, ti)):
        q = (P[a_][2] @ Ra.T + ta - tb) @ Rb; W = P[b_][0]; q = q[((q > W.min(0) - .05) & (q < W.max(0) + .05)).all(1)]
        for p in q:
            c, n, ix, e = P[b_][1].find_nearest(p, .3)
            if c is None: continue
            s = (p - np.array(c)) @ np.array(n); e = -e if s < 0 and e < .20 and P[b_][6][ix] else e; g = min(g, e)
            if g < stop: return g
    return g
def table(yaw, full, w, n=2400, st=.02):
    """way of a horse that rides where it looks: heading turns from yaw to full between w[0] and w[1] metres -> x, y, turn at every st metres"""
    e = np.arange(n) * st; q = np.array([float(folk.ss(w[0], w[1], v)) for v in e]); h = yaw + (full - yaw) * q; return np.r_[0, np.cumsum(np.sin(h[:-1]) * st)], np.r_[0, np.cumsum(np.cos(h[:-1]) * st)], q
ii = lambda T, e: (float(np.interp(e, np.arange(2400) * .02, T[0])), float(np.interp(e, np.arange(2400) * .02, T[1])), float(np.interp(e, np.arange(2400) * .02, T[2])))
w = (float(a[1]), float(a[2])); wi = (float(a[3]), float(a[4])); A = {k: math.radians(folk.OFF[0] + folk.OFF[1] * (k - 1)) for k in P}; TT = {k: table(P[k][4], A[k], w) for k in P}
def cross(i, ri, j, rj):
    """number of faces that really go through each other"""
    Ri, ti = place(i, ri); Rj, tj = place(j, rj)
    if np.linalg.norm((Ri @ P[i][5] + ti - Rj @ P[j][5] - tj)[:2]) > 3.4: return 0
    q = (P[j][0] @ Rj.T + tj - ti) @ Ri; W = P[i][0]
    if (q.min(0) > W.max(0)).any() or (q.max(0) < W.min(0)).any(): return 0
    return len(P[i][1].overlap(BVHTree.FromPolygons(q.tolist(), P[j][7])))
def out(k, t, d):
    u = t - folk.OUT - d
    if u <= 0: return None
    e = folk.SPEED * u * u / (u + .10); x, y, q = ii(TT[k], e); return x, y, math.degrees(A[k]), q, e
def worst(i, di, j, dj, stop=-9.):
    g = (9., 0)
    for t in np.arange(folk.OUT, folk.OUT + .42, 1 / 150):
        h = gap(i, out(i, t, di), j, out(j, t, dj), stop)
        if h < g[0]: g = (h, t)
        if g[0] < stop: break
    return g
def inn(k, t, step):
    u = folk.IN[0] + step * (k - 1) - t
    if u <= 0: return None
    e = folk.SPEED * u * u / (u + .07); return e, 0., -86., float(folk.ss(wi[0], wi[1], e)), e
if len(a) > 5 and a[5] == "charge":                                    # all at the same moment, side by side straight on, opening like a fan; the bodies turn once there is room
    import time, itertools; t0 = time.time(); OUT = 31.24; st = .02; n = 2400; best = (1e9,)
    def way(k, c0, p, b, lo, hi):
        e = np.arange(n) * st; full = math.radians(lo + (hi - lo) * (k - 1) / 8); q = np.array([float(folk.ss(p[0], p[1], v)) for v in e]); h = math.radians(c0) + (full - math.radians(c0)) * q; return np.r_[0, np.cumsum(np.sin(h[:-1]) * st)], np.r_[0, np.cumsum(np.cos(h[:-1]) * st)], np.array([float(folk.ss(b[0], b[1], v)) for v in e]), full
    def at_(T, e): x = np.arange(n) * st; return float(np.interp(e, x, T[0])), float(np.interp(e, x, T[1])), math.degrees(T[3]), float(np.interp(e, x, T[2])), e
    if len(a) > 8 and a[8] == "fine":                                   # the best fan with a hand-made row of delays (1..9), windows as given
        for spec in a[9:]:
            H9 = None
            if "/" in spec: spec, h9 = spec.split("/"); H9 = [float(x) for x in h9.split(",")]                # own last heading of every man
            c0, p0, p1, b0, b1, lo, hi, m0, m1, xl, xh, *D = [float(x) for x in spec.split(",")]; base = OUT; R_ = []; T_ = {}          # m0..m1 metres: all turn further to the right, the left one by xl, the right one by xh degrees
            for k in P:
                e = np.arange(n) * st; r_ = (k - 1) / 8; f1, f2 = lo + (hi - lo) * r_ if H9 is None else H9[k - 1], xl + (xh - xl) * r_; sm = lambda u, v: np.array([float(folk.ss(u, v, z)) for z in e]); h = np.radians(c0 + (f1 - c0) * sm(p0, p1) + f2 * sm(m0, m1)); yw = math.degrees(P[k][4]); body = yw + (f1 - yw) * sm(b0, b1) + f2 * sm(m0 + .5, m1 + .5); full = math.radians(f1 + f2)
                T_[k] = np.r_[0, np.cumsum(np.sin(h[:-1]) * st)], np.r_[0, np.cumsum(np.cos(h[:-1]) * st)], (np.radians(body) - P[k][4]) / (full - P[k][4]), full
            def g_(k, t):
                u = t - base - D[k - 1]
                return at_(T_[k], folk.SPEED * u * u / (u + .10)) if u > 0 else None
            for k in range(1, 9):
                for j in (k + 1, k + 2):
                    if j > 9: continue
                    L_ = [(cross(k, g_(k, t), j, g_(j, t)), round(float(t), 2)) for t in np.arange(base + min(D[k - 1], D[j - 1]) + .015, base + max(D[k - 1], D[j - 1]) + .60, 1 / (60 if j == k + 1 else 30))]; L_ = [x for x in L_ if x[0]]
                    if L_: R_.append((k, j, L_))
            print("FINE", spec, H9, "->", R_ or "FREE", round(time.time() - t0), "s", flush=True)
            import film; cam = []
            for k in P:
                q_ = []
                for t in np.arange(base, base + .9, 1 / 60):
                    g = g_(k, t); c_ = np.array(film.camera(t)[0]); yw, le = film.camera(t)[1], film.camera(t)[3]; R_k, t_k = place(k, g); p_ = R_k @ P[k][5] + t_k; v_ = (p_ - c_)[:2]; di = float(np.linalg.norm(v_)); az = (math.degrees(math.atan2(v_[0], v_[1])) - yw + 180) % 360 - 180; q_.append((di, round(float(t), 2), abs(az) < math.degrees(math.atan(18 / le)) + 6))
                cam.append((k, "nearest to the camera %.1f m at %.2f" % min(q_)[:2], "last seen %.2f" % max([x[1] for x in q_ if x[2]] or [0])))
            print("CAMERA", cam, flush=True)
        sys.exit()
    if len(a) > 8:                                                      # with a small delay from the right to the left
        K = list(itertools.product((-5., 0.), ((0., 3.), (1., 6.)), ((2.5, 9.), (4., 11.)), ((18., 47.), (10., 52.)), (.010, .018, .026)))
        for c in K[int(a[6])::int(a[7])]:
            T_ = {k: way(k, c[0], c[1], c[2], *c[3]) for k in P}; tot = 0; L_ = []; base = 31.24 - 3 * c[4]
            def g_(k, t):
                u = t - base - c[4] * (9 - k)
                return at_(T_[k], folk.SPEED * u * u / (u + .10)) if u > 0 else None
            for k in range(1, 9):
                m = sum(cross(k, g_(k, t), k + 1, g_(k + 1, t)) for t in np.arange(base + c[4] * (8 - k) + .02, base + c[4] * (9 - k) + .55, 1 / 40)); L_.append(m); tot += m
                if tot > best[0]: break
            if tot < best[0]: best = (tot, c, L_)
            print(tot, c, L_, round(time.time() - t0), "s", flush=True)
            if tot == 0: break
        print("BEST", best); sys.exit()
    C = list(itertools.product((-12., -5., 0.), ((0., 3.), (0., 5.), (.8, 7.)), ((.8, 4.), (1.5, 6.), (2.5, 9.)), ((18., 47.), (8., 52.)))); me, of = int(a[6]), int(a[7]); E_ = (.3, .7, 1.1, 1.6, 2.1, 2.7, 3.4, 4.2, 5.2, 6.5, 8., 10.)
    for c in C[me::of]:
        T_ = {k: way(k, c[0], c[1], c[2], *c[3]) for k in P}; tot = 0; L_ = []
        for k in range(1, 9):
            m = sum(cross(k, at_(T_[k], e), k + 1, at_(T_[k + 1], e)) for e in E_); L_.append(m); tot += m
            if tot > best[0]: break
        if tot < best[0]: best = (tot, c, L_)
        print(tot, c, L_, round(time.time() - t0), "s", flush=True)
        if tot == 0: break
    print("BEST", best); sys.exit()
if len(a) > 5 and a[5] == "search":                                    # every rider his own turn (metres from .. to) and delay, from the right to the left; real test of the faces at the end
    import time; t0 = time.time(); OUT = float(a[6]); W_ = [(0, .6), (0, 1.3), (0, 2.), (0, 3.5), (.6, 3.), (0, 6.), (1.2, 4.5), (2., 6.), (3., 9.)]; TB = {(k, w_): table(P[k][4], A[k], w_) for k in P for w_ in W_}; first = {6: 31.24 - OUT}
    def go(k, t, c):
        u = t - OUT - c[1]
        if u <= 0: return None
        e = folk.SPEED * u * u / (u + .10); x, y, q = ii(TB[k, c[0]], e); return x, y, math.degrees(A[k]), q, e
    def bad(i, ci, j, cj, stop):
        g = 9.
        for t in np.arange(OUT + min(ci[1], cj[1]) + .02, OUT + max(ci[1], cj[1]) + .30, 1 / 90):
            g = min(g, gap(i, go(i, t, ci), j, go(j, t, cj), stop))
            if g < stop: break
        return g
    N = {9: ((0, 2.), 0.)}
    for x_ in a[8:]: k, v = x_.split("="); v = [float(z) for z in v.split(":")]; N[int(k)] = ((v[0], v[1]), v[2]); TB[int(k), (v[0], v[1])] = table(P[int(k)][4], A[int(k)], (v[0], v[1]))
    for k in [int(x) for x in a[7]]:
        near_ = [j for j in N if abs(j - k) <= 2]; best = (-9., None); lo = max(first.get(k, 0.), min([N[j][1] for j in near_] or [0.]) - .03)
        for d in np.arange(lo, lo + .20, .010):
            for w_ in W_:
                g = min(bad(k, (w_, float(d)), j, N[j], max(best[0], -.3)) for j in near_)
                if g > best[0]: best = (g, (w_, float(d)))
                if g >= .02: break
            if best[0] >= .02: break
        N[k] = best[1]; print("rider", k, "turn", best[1][0], "delay %.3f" % best[1][1], "nearest %.2f m" % best[0], round(time.time() - t0), "s", flush=True)
    for k in range(1, 9): n = [(cross(k, go(k, t, N[k]), k + 1, go(k + 1, t, N[k + 1])), round(float(t), 2)) for t in np.arange(OUT + .02, OUT + .55, 1 / 60)]; print("faces", k, k + 1, [x for x in n if x[0]], flush=True)
    print("GO =", {k: (*N[k][0], round(N[k][1], 3)) for k in sorted(N)}); sys.exit()
if len(a) > 5:                                                         # all at once, each a little later than his right neighbour: steps to try
    for st in map(float, a[5].split(",")):
        G = []
        for k in range(1, 9): n = [(cross(k, out(k, t, st * (9 - k)), k + 1, out(k + 1, t, st * (8 - k))), round(float(t), 2)) for t in np.arange(folk.OUT + .03, folk.OUT + .40, 1 / 60)]; m = [x for x in n if x[0]]; G.append("%d-%d: %d pictures, most %d at %.2f" % (k, k + 1, len(m), *max(m)) if m else "%d-%d free" % (k, k + 1))
        print("step", st, w, G, flush=True)
    for k in range(1, 9) if a[5].startswith("0,") else (): n = [(cross(k, inn(k, t, folk.IN[1]), k + 1, inn(k + 1, t, folk.IN[1])), round(float(t), 2)) for t in np.arange(30.28 + .088 * (k - 1) - .25, 30.28 + .088 * k + .03, 1 / 60)]; m = [x for x in n if x[0]]; print("arriving", wi, k, k + 1, m, flush=True)
    sys.exit()
for k in range(1, 9):
    g = (9., 0)
    for t in np.arange(30.2, 31.05, 1 / 150):
        h = gap(k, inn(k, t, folk.IN[1]), k + 1, inn(k + 1, t, folk.IN[1]), -9.)
        if h < g[0]: g = (h, t)
    print(f"arriving {wi} {k}-{k + 1}: {g[0]:+.2f} m at {g[1]:.2f}", flush=True)
new = {9: 0.}
for k in range(8, 0, -1):
    for d in np.arange(max(0, new[k + 1] - .02), .20, .006):
        if all(worst(k, d, j, new[j], .03)[0] >= .03 for j in range(k + 1, min(k + 3, 10))): new[k] = float(d); break
    else:
        L_ = [(min(worst(k, d, j, new[j])[0] for j in range(k + 1, min(k + 3, 10))), d) for d in np.arange(max(0, new[k + 1] - .02), new[k + 1] + .06, .012)]; b = max(L_); new[k] = float(b[1]); print(k, "only %.2f m" % b[0])
    print("delay", k, round(new[k], 3), flush=True)
print("NEW", w, [round(new[k], 3) for k in range(1, 10)])
