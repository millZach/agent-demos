"""Hand-planned low-poly cage over the sculpt. Pure numpy, so it runs (and is checked) outside Blender.
Body = a 24-sided tube from snout to tail tip. The mouth line runs along the tube's side edges and across the snout
cap, so opening it leaves loops round the lips. Eye and leg holes are 3x3 patches (12 edges) with rings grafted on."""
import sys; sys.path.insert(0, '/path/to/gecko/work')
import numpy as np, gecko_sdf as G
from gecko_sdf import P, norm, rotz
N = 24; SKIN = lambda p: G.smax(G.features(p, G.smin(G.body_nolegs(p), G.legs(abs_x(p)), .030), slit=False), .0012 - p[:, 2], .006)
def abs_x(p): q = p.copy(); q[:, 0] = np.abs(q[:, 0]); return q
V, F, TAG = [], [], []                      # TAG: (part, ring, column)
def add(p, *tag): V.append(np.asarray(p, float)); TAG.append(tag); return len(V) - 1
def cast(fn, c, d, tmax=.55, n=260):
    """outermost surface hit along rays c + t d"""
    c = np.broadcast_to(c, d.shape); t = np.linspace(tmax, 0, n); inside = np.array([fn(c + d * s) < 0 for s in t])
    k = inside.argmax(0); hi = t[np.maximum(k - 1, 0)]; lo = t[k]
    for _ in range(18): m = (hi + lo) / 2; i = fn(c + d * m[:, None]) < 0; lo = np.where(i, m, lo); hi = np.where(i, hi, m)
    return c + d * ((hi + lo) / 2)[:, None]

# ---------- mouth curve on the skin, centre to corner ----------
K = 8
def mouth_curve():
    a = np.linspace(0, np.pi * .75, 160); c0 = np.array([0, -(.375 + G.HF), 0]); r = np.linspace(.26, 0, 320)
    d = np.stack([np.sin(a), -np.cos(a), 0 * a], 1); p = (c0 + d[:, None] * r[None, :, None]).reshape(-1, 3); p[:, 2] = G.mouth_z(p[:, 0], -p[:, 1])
    v = G.chunked(SKIN, p).reshape(160, 320); k = (v < 0).argmax(1); out = p.reshape(160, 320, 3)[np.arange(160), k]; s = -out[:, 1]; n = (s > G.MC_F + G.HF).sum(); out = out[:n + 1]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]
    return out, L
MC, ML = mouth_curve()
def on_mouth(t): return np.array([np.interp(t * ML[-1], ML, MC[:, i]) for i in range(3)])
# spacing: three edges across the half snout, then five rings back to the corner
MT = np.array([0, .145, .285, .415, .55, .675, .79, .90, 1.0])

# ---------- head and body rings ----------
rings = []
def arc_ring(top, side, bot, tag):
    """24 verts: eased quarter arcs top->side->bottom, mirrored"""
    c = np.array([0, (top[1] + bot[1]) / 2, side[2]]); ids = []; pts = []
    for j in range(N):
        a = 2 * np.pi * j / N; s = 1 if j <= 12 else -1; jj = j if j <= 12 else 24 - j
        th = jj / 6 * np.pi / 2; up, dn = (top if jj <= 6 else bot) - c, side - c
        q = c + up * abs(np.cos(th)) + dn * np.sin(th); q[0] *= s; pts.append(q)
    pts = np.array(pts); fix = [6, 18]; keep = pts[fix].copy()
    d = pts - c; L = np.linalg.norm(d, axis=1, keepdims=True); pts = G.project(SKIN, c + d * 1.02, 6)
    pts[fix] = keep; ids = [add(p, 'skin', tag, j) for j, p in enumerate(pts)]; rings.append(ids)
def surf(f, z0, up): return cast(SKIN, P(0, f, z0), np.array([[0, 0, 1. if up else -1.]]))[0]
HR = [  # top station, mouth parameter, bottom station
    (.497, MT[3], .500), (.468, MT[4], .474), (.434, MT[5], .444), (.400, MT[6], .412), (.366, MT[7], .378), (.332, MT[8], .342)]
for i, (ft, t, fb) in enumerate(HR): arc_ring(surf(ft, .27, True), on_mouth(t), surf(fb, .24, False), i)
# body rings: straight cuts, leaning with the neck
ST = [(.298, .262, .010), (.262, .245, .012), (.228, .230, .014), (.192, .215, .012), (.150, .200, .006), (.106, .192, 0), (.062, .190, 0), (.014, .190, 0),
      (-.034, .190, 0), (-.078, .186, 0), (-.122, .180, 0), (-.164, .174, -.002)]
def tube_ring(c, up, tag, fn=G.body_nolegs):
    a = 2 * np.pi * np.arange(N) / N; d = np.sin(a)[:, None] * np.array([1., 0, 0]) + np.cos(a)[:, None] * up
    rings.append([add(p, 'skin', tag, j) for j, p in enumerate(cast(fn, c, d))])
for f, z, lean in ST: tube_ring(P(0, f, z), norm([0, lean * 8, 1]), len(rings))
# tail: one ring in every crease and one on every roll
S0 = .070; TS = [.012, .040]
for k in range(8): TS += [S0 + G.RING * k, S0 + G.RING * (k + .5)]
TS = [s for s in TS if s < G.TAIL_S[-1] - .055]
def tail_at(s):
    c = P(0, np.interp(s, G.TAIL_S, G.TAIL_D[:, 0]), np.interp(s, G.TAIL_S, G.TAIL_D[:, 1])); return c
def tail_frame(s):
    t = norm(tail_at(s + .01) - tail_at(s - .01)); return tail_at(s), norm(np.cross(t, [-1., 0, 0])) * np.sign(np.cross(t, [-1., 0, 0])[2])
TAILRING0 = len(rings)
for s in TS: c, up = tail_frame(s); tube_ring(c, up, len(rings))
def quad_ring(a, b, n=None):
    n = len(a)
    for j in range(n): F.append((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
def in_hole(i, j, holes): return any(r0 <= i < r0 + 3 and (j - c0) % N < 3 for r0, c0 in holes)
EYE_H = [(1, 2), (1, 19)]; LEG_F, LEG_B = [(9, 6), (9, 15)], [(14, 6), (14, 15)]
holes = EYE_H + LEG_F + LEG_B
for i in range(len(rings) - 1):
    a, b = rings[i], rings[i + 1]
    for j in range(N):
        if not in_hole(i, j, holes): F.append((a[j], a[(j + 1) % N], b[(j + 1) % N], b[j]))
# tail tip: 24 -> 12 -> 6 -> point
def halve(ring, s, tag, r=None):
    c, up = tail_frame(s); m = len(ring) // 2; a = 2 * np.pi * np.arange(m) / m
    d = np.sin(a)[:, None] * np.array([1., 0, 0]) + np.cos(a)[:, None] * up; q = [add(p, 'skin', tag, 2 * j * (N // len(ring))) for j, p in enumerate(cast(G.body_nolegs, c, d, .2))]
    n = len(ring)
    for j in range(m):
        a0, a1, a2 = ring[2 * j], ring[2 * j + 1], ring[(2 * j + 2) % n]; b0, b1 = q[j], q[(j + 1) % m]
        F.append((a0, a1, b0)); F.append((a1, a2, b1, b0))
    return q
L = G.TAIL_S[-1]; t1 = halve(rings[-1], L - .034, len(rings)); t2 = halve(t1, L - .006, len(rings) + 1)
tipd = norm(tail_at(L) - tail_at(L - .02)); tip = add(tail_at(L) + tipd * G.TAIL_D[-1, 2] * .95, 'skin', len(rings) + 2, 0)
for j in range(6): F.append((t2[j], t2[(j + 1) % 6], tip))

# ---------- snout cap: 7x7 grid inside ring 0, the middle row on the mouth ----------
def cap():
    r = rings[0]; g = -np.ones((7, 7), int)              # g[row from top, col from right(-x) to left(+x)]
    per = [(0, 3 + k) for k in range(4)] + [(k, 6) for k in range(1, 7)] + [(6, 6 - k) for k in range(1, 7)] + [(6 - k, 0) for k in range(1, 7)] + [(0, k) for k in range(1, 3)]
    for j, (a, b) in enumerate(per): g[a, b] = r[j]
    B = lambda a, b: V[g[a, b]]
    for a in range(1, 6):
        for b in range(1, 6):
            u, w = b / 6, a / 6
            p = (1 - u) * B(a, 0) + u * B(a, 6) + (1 - w) * B(0, b) + w * B(6, b) - ((1 - w) * ((1 - u) * B(0, 0) + u * B(0, 6)) + w * ((1 - u) * B(6, 0) + u * B(6, 6)))
            if a == 3: p = on_mouth(MT[abs(b - 3)]); p[0] *= np.sign(b - 3)
            else:
                p = p + np.array([0, -.03, 0]); p = G.project(SKIN, p[None], 8)[0]
            g[a, b] = add(p, 'skin', -1, (a, b))
    for a in range(6):
        for b in range(6): F.append((g[a, b], g[a + 1, b], g[a + 1, b + 1], g[a, b + 1]))
    return g
g = cap()

# ---------- open the mouth ----------
path = [rings[i][18] for i in range(5, 0, -1)] + [g[3, b] for b in range(7)] + [rings[i][6] for i in range(1, 6)]      # right corner ... left corner
PIN = {}
def split_mouth():
    global F
    n = len(path); up = dict(); fc = np.array([np.mean([V[i] for i in f], axis=0) for f in F])
    low = {v: add(V[v], 'skin', TAG[v][1], TAG[v][2]) for v in path[1:-1]}
    pset = set(path[1:-1]); NF = []
    for f, c in zip(F, fc):
        if pset & set(f):
            below = any((t[2][0] > 3) if t[1] == -1 else 6 < t[2] < 18 for t in (TAG[i] for i in f if i not in path))
            if below: f = tuple(low.get(i, i) for i in f)
        NF.append(f)
    F = NF; globals()['LOWV'] = list(low.values())
    top = path; bot = [path[0]] + [low[v] for v in path[1:-1]] + [path[-1]]
    ang = lambda v: norm(np.array([V[v][0], V[v][1] + .375, 0]))           # outward in plan
    loopT, loopB = [], []
    base = [V[v].copy() for v in path]
    for k in range(n):
        o = norm(np.array([base[k][0] * 1.1, base[k][1] + .34, 0]))
        if k in (0, n - 1):                                    # corners: the old vertex steps back, a new one sits in the corner
            s = 1 if k else -1; c = add(base[k] + np.array([-.002 * s, 0, .0005]), 'lip', 'c', k); V[path[k]] = G.project(SKIN, (base[k] + np.array([.004 * s, .016, .004]))[None], 6)[0]
            loopT.append(c); loopB.append(c); PIN[path[k]] = 1; continue
        loopT.append(add(base[k] - o * .0015 + [0, 0, .0036], 'lip', 't', k)); loopB.append(add(base[k] - o * .0015 - [0, 0, .0036], 'lip', 'b', k))
        for v, s in ((top[k], 1), (bot[k], -1)): V[v] = G.project(SKIN, (base[k] + np.array([0, 0, s * .0145]))[None], 5)[0]; PIN[v] = 1
    for k in range(n - 1):
        F.append((top[k], loopT[k], loopT[k + 1], top[k + 1])); F.append((loopB[k], bot[k], bot[k + 1], loopB[k + 1]))
    # inside: lip roll, then a bag that widens and closes at the throat
    prevT, prevB = loopT, loopB; cen = np.array([0, -(.355 + G.HF), 0])
    for lev, (sc, back, hz) in enumerate(((.915, .002, .0050), (.80, .012, .0120), (.55, .030, .0140))):
        T, Bm = [], []
        for k in range(n):
            b = base[k]; q = np.array([b[0] * sc, -(-b[1] - (G.MC_F + G.HF)) * (sc if lev else .955) - (G.MC_F + G.HF) + back, b[2]])
            if k in (0, n - 1): c = add(q + [0, back * .3, -.003 * lev], 'in', 'c', (lev, k)); T.append(c); Bm.append(c); continue
            w = np.sin(np.pi * k / (n - 1)) ** .6
            T.append(add(q + [0, 0, .0036 + (hz - .0036) * w], 'in', 't', (lev, k))); Bm.append(add(q - [0, 0, .0036 + (hz * 1.6 - .0036) * w], 'in', 'b', (lev, k)))
        for k in range(n - 1):
            F.append((prevT[k], T[k], T[k + 1], prevT[k + 1])); F.append((Bm[k], prevB[k], prevB[k + 1], Bm[k + 1]))
        prevT, prevB = T, Bm
    for k in range(n - 1):
        q = (prevT[k], prevB[k], prevB[k + 1], prevT[k + 1]); q = tuple(dict.fromkeys(q)); F.append(q)
split_mouth()
F = [tuple(dict.fromkeys(f)) for f in F]

# ---------- eye rings ----------
def hole_loop(h):
    r, c = h; C = lambda i, j: rings[i][j % N]
    return [C(r, c + k) for k in range(3)] + [C(r + k, c + 3) for k in range(3)] + [C(r + 3, c + 3 - k) for k in range(3)] + [C(r + 3 - k, c) for k in range(3)]
def eye(h, side):
    lp = hole_loop(h); M = G.eye_frame(side); c = G.EYE_C * [side, 1, 1]; q = np.array([V[i] for i in lp]) - c; a = np.arctan2(q @ M[:, 1], q @ M[:, 0])
    a = np.unwrap(a); step = 2 * np.pi / 12 * np.sign(a[-1] - a[0]); a = (a - step * np.arange(12)).mean() + step * np.arange(12)
    # where the lid sphere leaves the skin, all the way round: that is where the socket rim belongs
    side_d = np.cos(a)[:, None] * M[:, 0] + np.sin(a)[:, None] * M[:, 1]; pol = np.radians(np.linspace(150, 45, 211)); LR = G.EYE_R + .0026          # just under the lids, so they rise cleanly out of the skin
    pts = c + LR * (np.cos(pol)[:, None, None] * M[:, 2] + np.sin(pol)[:, None, None] * side_d); out = SKIN(pts.reshape(-1, 3)).reshape(211, 12) > 0
    pol = pol[out.argmax(0)]; pol = (np.roll(pol, 1) + 2 * pol + np.roll(pol, -1)) / 4
    ringp = lambda dp, r: c + r * (np.cos(pol + dp)[:, None] * M[:, 2] + np.sin(pol + dp)[:, None] * side_d)
    rim = G.project(SKIN, ringp(np.radians(1.0), LR + .001), 4); nn = G.grad(SKIN, rim); nn /= np.linalg.norm(nn, axis=1, keepdims=True); tuck = rim - nn * .010 + (c - rim) * .10
    # two rows step away from the rim along the skin; toward the upper lip there is little room, so they share the gap
    away = side_d - (side_d * nn).sum(1, keepdims=True) * nn; away /= np.linalg.norm(away, axis=1, keepdims=True); step = np.full(12, .033); prev = lp; lipcol = 6 if side > 0 else 18
    for k, i in enumerate(lp):
        r = next(r for r in range(h[0], h[0] + 4) for c_ in range(N) if rings[r][c_] == i); lipv = V[rings[r][lipcol]]
        if i == rings[r][(lipcol - 1) if side > 0 else (lipcol + 1)]: away[k] = norm(lipv - rim[k]); step[k] = min(.030, np.linalg.norm(lipv - rim[k]) * .62)
    outer = G.project(SKIN, rim + away * (step * .45)[:, None], 4); holep = G.project(SKIN, rim + away * step[:, None], 4)
    for k, i in enumerate(lp): V[i] = holep[k]; PIN[i] = .9
    pinned = range(12)
    for lev, p in enumerate((outer, rim, tuck)):
        ids = [add(x, 'socket', lev, k) for k, x in enumerate(p)]
        if lev >= 1:
            for i in ids: PIN[i] = 1
        else:
            for k in pinned: PIN[ids[k]] = .92
        for k in range(12): F.append((prev[k], prev[(k + 1) % 12], ids[(k + 1) % 12], ids[k]))
        prev = ids
eye(EYE_H[0], 1); eye(EYE_H[1], -1)

# ---------- legs and feet ----------
SPOKE = np.radians([-108, -81, -54, -27, 0, 27, 54, 81, 108, 144, 180, 216])        # four toes take two spokes each, the heel three
def leg(h, pts, foot_c, yaw, s, side, name):
    rad = (.070, .053, .037) if 'arm' in name else (.092, .062, .038)
    m = np.array([side, 1, 1]); fold = lambda p: p * m; lp = hole_loop(h); S, E, W = pts
    # stations up the leg: (centre, tangent)
    st = []; ab, bc = norm(E - S), norm(W - E); La, Lb = np.linalg.norm(E - S), np.linalg.norm(W - E); mid = norm(ab + bc)
    st = [(E - ab * .034, norm(ab * .8 + bc * .2)), (E + (bc - ab) * .003, mid), (E + bc * .034, norm(ab * .15 + bc * .85)), (E + bc * Lb * .68, bc), (W + (bc * .4 - np.array([0, 0, .6])) * .004, norm(bc + [0, 0, -.9]))]
    if 'leg' in name: st.pop(3)                                            # short fat shin: one ring fewer, or the ankle crumples
    spoke = SPOKE.copy(); uni = np.radians(-108 + 30 * np.arange(12)) + np.radians(-6)
    down = np.array([0, 0, -1.]); T = down; R = np.eye(3); ringsL = []
    for lev, (c, t) in enumerate(st[::-1]):
        ax = np.cross(T, t); sn = np.linalg.norm(ax); cs = T @ t
        if sn > 1e-6:
            ax = ax / sn; Kx = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); R = (np.eye(3) + sn * Kx + (1 - cs) * Kx @ Kx) @ R
        T = t; w = min(1, (lev + 1) / 3); a = spoke * (1 - w) + uni * w
        d = np.array([rotz(yaw + x) @ [0, -1., 0] for x in a]) @ R.T; p = cast(lambda q: G.limb(q, pts, rad, .03), c, d, .11)
        ringsL.append(G.project(SKIN, p, 3))
    ids = [[add(fold(x), name, 'leg', ((4 - lev) if lev == 0 or len(ringsL) == 5 else 3 - lev, k)) for k, x in enumerate(r)] for lev, r in enumerate(ringsL)]     # ids[0] = wrist
    for r in ids[:len(ids) - 1]:
        for i in r: PIN[i] = .8
    # join to the body hole: pick the turn with the least twist
    A = np.array([V[i] for i in lp]) * m; B = ringsL[-1]; best = None
    for rev in (1, -1):
        for o in range(12):
            idx = [(o + rev * k) % 12 for k in range(12)]; a = A - A.mean(0); b = B[idx] - B.mean(0); c = (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1)); e = -((a * b).sum(1) / c).sum()
            if best is None or e < best[0]: best = (e, idx)
    top = [ids[-1][i] for i in best[1]]
    midr = [add((V[a] * .45 + V[b] * .55), name, 'leg', (-1, k)) for k, (a, b) in enumerate(zip(lp, top))]
    for k in range(12): F.append((lp[k], lp[(k + 1) % 12], midr[(k + 1) % 12], midr[k])); F.append((midr[k], midr[(k + 1) % 12], top[(k + 1) % 12], top[k]))
    for a, b in zip(ids[1:], ids[:-1]): quad_ring(a, b)
    # foot
    dirs = np.array([rotz(yaw + x) @ [0, -1., 0] for x in SPOKE]); fc = foot_c.copy(); web = np.array([1, 0, 1, 0, 1, 0, 1, 0, 1, 1, 1, 1], bool)
    rt = np.where(web, .037, .043) * s; rt[9:] = .040 * s; topp = fc + dirs * rt[:, None]; topp[:, 2] = np.where(web, .021, .0265); topp[9:, 2] = .020
    botp = fc + dirs * (rt * np.where(web, 1.04, 1.0))[:, None]; botp[:, 2] = .0016
    topp = G.project(SKIN, topp, 2); T_ = [add(fold(x), name, 'palm', ('t', k)) for k, x in enumerate(topp)]; B_ = [add(fold(x), name, 'palm', ('b', k)) for k, x in enumerate(botp)]
    quad_ring(ids[0], T_)
    for k in (8, 9, 10, 11): F.append((T_[k], T_[(k + 1) % 12], B_[(k + 1) % 12], B_[k]))
    cen = add(fold(np.r_[fc[:2], .0016]), name, 'palm', ('s', 0))
    for k in range(0, 12, 2): F.append((cen, B_[k], B_[k + 1], B_[(k + 2) % 12]))
    for i in ids[0] + T_ + B_ + [cen]: PIN[i] = 1
    for t in range(4):
        a = yaw + G.TOE_ANG[t]; dr = rotz(a) @ [0, -1., 0]; sd = rotz(a) @ [1., 0, 0]        # sd = toward the next toe
        k = 2 * t; prev = [T_[k], T_[k + 1], T_[k + 2], B_[k + 2], B_[k + 1], B_[k]]; TL = G.TOE_LEN * s
        PR = .0285 * s * 1.05                                                      # pad disc, a touch wide to make up for the facets
        def pad(o): h = np.sqrt(max(0, 1 - (o / PR) ** 2)); return (TL + o, PR * h, .0135 + .0152 * h)
        for lev, (r, hw, ht) in enumerate(((.044 * s, .0165, .0300), pad(-.013 * s), pad(.0075 * s), pad(.0225 * s))):
            c = np.r_[fc[:2], 0] + dr * r; nose = dr * (.0055 * s if lev == 3 else 0); zs = .0135 + (ht - .0135) * .62
            q = np.array([c - sd * hw * .90 + [0, 0, zs], c + nose + [0, 0, ht], c + sd * hw * .90 + [0, 0, zs], c + sd * hw * .88 + [0, 0, .0034], c + nose + [0, 0, .0016], c - sd * hw * .88 + [0, 0, .0034]])
            if lev == 0: q[[0, 1, 2]] = G.project(SKIN, q[[0, 1, 2]], 3)
            ids2 = [add(fold(x), name, 'toe', (t, lev, k2)) for k2, x in enumerate(q)]
            for i in ids2: PIN[i] = 1
            quad_ring(prev, ids2); prev = ids2
        F.append((prev[0], prev[1], prev[4], prev[5])); F.append((prev[1], prev[2], prev[3], prev[4]))
for side, k in ((1, 0), (-1, 1)):
    leg(LEG_F[k], (G.SHO, G.ELB, G.WRI), G.HAND, G.HAND_YAW, 1.0, side, 'armL' if side > 0 else 'armR')
    leg(LEG_B[k], (G.HIP, G.KNE, G.ANK), G.FOOT, G.FOOT_YAW, 1.06, side, 'legL' if side > 0 else 'legR')

# drop the unused verts inside the cut holes
use = sorted(set(i for f in F for i in f)); rm = {o: n for n, o in enumerate(use)}
V = [V[i] for i in use]; TAG = [TAG[i] for i in use]; PIN = {rm[i]: w for i, w in PIN.items() if i in rm}
F = [tuple(rm[i] for i in f) for f in F]; rings = [[rm.get(i, -1) for i in r] for r in rings]; LOWV = set(rm[i] for i in LOWV)

# ---------- relax: slide verts evenly over the sculpt, features pinned ----------
V = np.array(V)
for i, t in enumerate(TAG):
    if t[0] in ('lip', 'in'): PIN[i] = 1
    if t[0] == 'skin' and isinstance(t[1], int) and t[1] >= TAILRING0 + 1: PIN[i] = 1
pin = np.array([PIN.get(i, 0.) for i in range(len(V))])
nb = [set() for _ in V]
for f in F:
    for a, b in zip(f, f[1:] + f[:1]): nb[a].add(b); nb[b].add(a)
mxl = max(map(len, nb)); NBI = np.array([list(s) + [i] * (mxl - len(s)) for i, s in enumerate(nb)]); CNT = np.array([len(s) for s in nb])
free = pin < 1; idx = np.where(free)[0]; lam = .5 * (1 - pin[idx])
V[idx] = G.project(SKIN, V[idx], 5)
for it in range(45):
    m = (V[NBI].sum(1) - V * (mxl - CNT)[:, None]) / CNT[:, None]; d = (m - V)[idx] * lam[:, None]
    n = G.grad(SKIN, V[idx]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6); d -= (d * n).sum(1, keepdims=True) * n
    V[idx] = G.project(SKIN, V[idx] + d, 2)
# keep it exactly mirror-symmetric
from scipy.spatial import cKDTree
d, mi = cKDTree(V).query(V * [-1, 1, 1]); print('mirror pairs off by up to', d.max().round(4)); ok = d < .02; V[ok] = (V[ok] + V[mi[ok]] * [-1, 1, 1]) / 2

# ---------- outward faces and checks ----------
from collections import Counter
adj = {}
for k, f in enumerate(F):
    for a, b in zip(f, f[1:] + f[:1]): adj.setdefault(frozenset((a, b)), []).append((k, a, b))
flip = [None] * len(F); flip[0] = False; stack = [0]
while stack:
    k = stack.pop(); f = F[k]
    for a, b in zip(f, f[1:] + f[:1]):
        for k2, c, e in adj[frozenset((a, b))]:
            if k2 != k and flip[k2] is None: flip[k2] = flip[k] ^ ((a, b) == (c, e)); stack.append(k2)
F = [f[::-1] if flip[k] else f for k, f in enumerate(F)]
vol = sum(np.dot(V[f[0]], np.cross(V[f[i]], V[f[i + 1]])) for f in F for i in range(1, len(f) - 1))
if vol < 0: F = [f[::-1] for f in F]
cnt = Counter(len(v) for v in adj.values()); tris = sum(len(f) - 2 for f in F)
print('verts', len(V), 'faces', len(F), 'tris', tris, 'edge use', dict(cnt), 'unreached', flip.count(None), 'sizes', Counter(map(len, F)))
used = set(i for f in F for i in f); print('loose verts', len(V) - len(used))
# ---------- separate shells: eyeballs, lids, tongue ----------
V = [v for v in V]; NBODY = len(V); FPART = ['mouth' if all(TAG[i][0] in ('lip', 'in') for i in f) else 'tuck' if sum(TAG[i][0] == 'socket' and TAG[i][1] == 2 for i in f) else 'body' for f in F]
def shell(v, f, part, tags):
    b = len(V); V.extend(v); TAG.extend(tags); F.extend(tuple(b + i for i in q) for q in f); FPART.extend([part] * len(f))
def eyeball(side, nu=16, pol=(17, 34, 54, 77, 102)):
    M = G.eye_frame(side); c = G.EYE_C * [side, 1, 1]; v = [(0, 0, 1)]; f = []; tg = [('eye', side, (0, 0))]
    for a in np.radians(pol):
        for j in range(nu): b = 2 * np.pi * j / nu; v.append((np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a))); tg.append(('eye', side, tuple(np.degrees(a) / 102 * np.array([np.cos(b), np.sin(b)]))))
    for j in range(nu):
        k = (j + 1) % nu; f.append((0, 1 + j, 1 + k))
        for i in range(len(pol) - 1): o = 1 + i * nu; f.append((o + j, o + nu + j, o + nu + k, o + k))
    if side < 0: f = [q[::-1] for q in f]
    shell(c + np.array(v) * G.EYE_R @ M.T, f, 'eyeL' if side > 0 else 'eyeR', tg)
LID = dict(up=(46, 204, .0062), lo=(50, 122, .0056), bow=24)
def lid(side, up, nu=10):
    M = G.eye_frame(side); c = G.EYE_C * [side, 1, 1]; o, back, lift = LID['up' if up else 'lo']; s = 1 if up else -1; name = 'lid' + ('U' if up else 'D') + ('L' if side > 0 else 'R')
    # the lower lid thins and drops back toward the inner corner, so its rim stays under the skin there
    inner = lambda u: 0. if up else float(np.clip((-np.cos(u) - .50) / .38, 0, 1)) ** 1
    R = G.EYE_R + lift; nb_ = 5 if up else 3; v = [(R, 0, 0), (-(R if up else G.EYE_R + .0004), 0, 0)]; tg = [(name, 'pole', 0), (name, 'pole', 1)]; f = []
    us = np.pi * (np.arange(1, nu) - .0) / nu; us = np.pi / 2 + (us - np.pi / 2) * 1.06
    for i, u in enumerate(us):
        n = inner(u); R = G.EYE_R + lift * (1 - n) + .0012 * n; t_ = 1 - .85 * n
        e = np.radians(o + LID['bow'] * (1 - np.sin(u)) ** 1.5 * (1 - .6 * n) + 2 * n); rows = [(G.EYE_R - .001, e + .10), (R + .0004 * t_, e - .035), (R + .0032 * t_, e + .055), (R + .0002, e + .20)]
        b = np.radians(back); rows += [(R, e + .20 + (b - e - .20) * k / nb_) for k in range(1, nb_ + 1)]
        for k, (r, a) in enumerate(rows): v.append((r * np.cos(u), s * r * np.sin(u) * np.sin(a), r * np.sin(u) * np.cos(a))); tg.append((name, k, i))
    m = 4 + nb_; I = lambda i, k: 2 + i * m + k
    for k in range(m - 1):
        f.append((0, I(0, k), I(0, k + 1))); f.append((1, I(nu - 2, k + 1), I(nu - 2, k)))
        for i in range(nu - 2): f.append((I(i, k), I(i + 1, k), I(i + 1, k + 1), I(i, k + 1)))
    if (side > 0) == (not up): f = [q[::-1] for q in f]
    f = [q[::-1] for q in f]
    shell(c + np.array(v) @ M.T, f, name, tg)
def tongue():
    st = [(.330, .018, .0055), (.365, .027, .0068), (.405, .033, .0072), (.445, .035, .0068), (.476, .032, .0055), (.493, .021, .0042), (.5010, .0065, .0012)]; v = []; f = []; tg = []; ne = len(st) - 1
    for i, (fr, w, h) in enumerate(st):
        z = G.mouth_z(np.zeros(1), np.array([fr + G.HF]))[0] - .0115 + .0035 * (i / ne) ** 2 + .0030 * max(0, (i - 3) / (ne - 3))
        for k in range(8):
            a = 2 * np.pi * k / 8; v.append(P(w * np.sin(a), fr + G.HF, z + h * np.cos(a) - (.0022 if k == 0 else 0))); tg.append(('tongue', i, k))
    for i in range(ne):
        for k in range(8): f.append((i * 8 + k, i * 8 + (k + 1) % 8, i * 8 + 8 + (k + 1) % 8, i * 8 + 8 + k))
    for o in (0, ne * 8):
        q = [(o + 7, o, o + 1), (o + 6, o + 7, o + 1, o + 2), (o + 5, o + 6, o + 2, o + 3), (o + 5, o + 3, o + 4)]; f += [t[::-1] for t in q] if o else q
    f = [t[::-1] for t in f]
    shell(np.array(v), f, 'tongue', tg)
for sd in (1, -1): eyeball(sd); lid(sd, True); lid(sd, False)
tongue(); V = np.array(V)
def outward(part, centre):
    n = 0
    for f, p in zip(F, FPART):
        if p == part: q = V[list(f)]; n += np.sign(np.dot(np.cross(q[1] - q[0], q[2] - q[0]), q.mean(0) - centre))
    return n / FPART.count(part)
for sd, L_ in ((1, 'L'), (-1, 'R')):
    for nme in ('eye', 'lidU', 'lidD'): print(nme + L_, 'faces outward', round(outward(nme + L_, G.EYE_C * [sd, 1, 1]), 2), end=' | ')
print('tongue', round(outward('tongue', P(0, .44 + G.HF, .237)), 2)); print('TOTAL TRIS', sum(len(f) - 2 for f in F), {p: sum(len(f) - 2 for f, q in zip(F, FPART) if q == p) for p in dict.fromkeys(FPART)})
if __name__ == '__main__':
    import pickle; pickle.dump(dict(LOW=LOWV, FPART=FPART, NBODY=NBODY, V=V, F=F, TAG=TAG, rings=rings, TS=TS, TAILRING0=TAILRING0), open('/path/to/gecko/work/retopo.pkl', 'wb'))
