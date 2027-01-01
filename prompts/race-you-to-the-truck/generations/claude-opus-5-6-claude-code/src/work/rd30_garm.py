"""rd30_garm.py: cuts the clothes. Outside Blender: distance fields round the resting body -> raw surface (cache/rd30/raw_*.npz).  venv/bin/python rd30_garm.py woman jacket"""
import sys, os; sys.path.insert(0, "/root/collie/work"); import numpy as np, cv2, rd30_kin as K; from scipy.spatial import cKDTree, ConvexHull; from scipy.ndimage import gaussian_filter1d, gaussian_filter; from skimage.measure import marching_cubes
OUT = "/root/collie/cache/rd30/"; os.makedirs(OUT, exist_ok=True); who, what = sys.argv[1:3]; B = K.Body(who); w = who == "woman"; J = B.J; ix = B.ix
def wsum(*n): return B.W[:, [i for b, i in ix.items() if any(b.startswith(q) for q in n)]].sum(1)
arm = wsum("upperarm", "lowerarm", "wrist", "meta", "finger"); leg = wsum("upperleg", "lowerleg", "foot"); head = wsum("head", "neck02", "neck03")
def sub(v, f):                                                             # finer points on the body with normals
    a, b, c, d = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]], v[f[:, 3]]; n = np.cross(c - a, d - b); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; P, N, I = [], [], []
    for s in (.125, .375, .625, .875):
        for t in (.125, .375, .625, .875): P.append((1 - s) * (1 - t) * a + s * (1 - t) * b + s * t * c + (1 - s) * t * d); N.append(n); I.append(np.arange(len(f)))
    return np.concatenate(P), np.concatenate(N), np.concatenate(I)
P0, N0, I0 = sub(B.v, B.f4); fa, fl, fh = arm[B.f4].mean(1)[I0], leg[B.f4].mean(1)[I0], head[B.f4].mean(1)[I0]
if ((P0 - B.v.mean(0)) * N0).sum() < 0: N0 = -N0
def body_sdf(X, keep, band=.09):
    t = cKDTree(P0[keep]); d, i = t.query(X, k=6, workers=6, distance_upper_bound=band); ok = np.isfinite(d); i = np.where(ok, i, 0); s = ((X[:, None] - P0[keep][i]) * N0[keep][i]).sum(-1); wt = np.where(ok, 1 / (d + 1e-4) ** 2, 0); m = wt.sum(1) > 0; o = np.full(len(X), band); o[m] = (s * wt).sum(1)[m] / wt.sum(1)[m]; sg = np.sign(o); o = np.where(m, sg * np.minimum(np.abs(o) if False else np.where(np.isfinite(d[:, 0]), d[:, 0], band), band), band); return o
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def limb(a, b, sel, n=12):
    d = b - a; L = np.linalg.norm(d); d = d / L; t = (B.v[sel] - a) @ d / L; r = np.linalg.norm(B.v[sel] - a - ((B.v[sel] - a) @ d)[:, None] * d, axis=1); c = np.linspace(0, 1, n); return c, np.array([np.percentile(r[np.abs(t - q) < .06], 80 if what == 'jacket' else 58) if (np.abs(t - q) < .06).sum() > 5 else np.nan for q in c])
def cone(X, a, b, tt, rr):
    """distance to a limb tube whose radius follows rr over tt (0..1 along a->b, may run past the ends)"""
    d = b - a; L = np.linalg.norm(d); d = d / L; t = np.clip((X - a) @ d / L, tt[0], tt[-1]); return np.linalg.norm(X - a - (t * L)[:, None] * d, axis=1) - np.interp(t, tt, rr)
def slices(z0, z1, sel, ease, dz=.01, squash=None):
    """hull of the trunk per height, blown up by ease(z), as distance on the grid"""
    zs = np.arange(z0, z1, dz); R = .0025; wx, wy = int(.9 / R), int(.8 / R); F = []
    for z in zs:
        p = B.v[sel & (np.abs(B.v[:, 2] - z) < .022)][:, :2]
        if len(p) < 8: F.append(F[-1]); continue
        h = p[ConvexHull(p).vertices]; im = np.zeros((wy, wx), np.uint8); cv2.fillPoly(im, [np.round((h + [.45, .4]) / R).astype(np.int32)], 1); F.append((cv2.distanceTransform(1 - im, cv2.DIST_L2, 5) - cv2.distanceTransform(im, cv2.DIST_L2, 5)) * R)
    F = gaussian_filter1d(np.stack(F), 2.0, axis=0, mode="nearest")
    def f(X):
        c = [np.clip((X[:, 2] - z0) / dz, 0, len(zs) - 1), np.clip((X[:, 1] + .4) / R, 0, wy - 1), np.clip((X[:, 0] + .45) / R, 0, wx - 1)]; o = np.empty(len(X), np.float32)
        i = np.floor(c[0]).astype(int); u = c[0] - i; i1 = np.minimum(i + 1, len(zs) - 1); a, b = np.round(c[1]).astype(int), np.round(c[2]).astype(int); return F[i, a, b] * (1 - u) + F[i1, a, b] * u - ease(X)
    return f
h = .006
def grid(lo, hi): ax = [np.arange(l, u, h) for l, u in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing="ij"), -1); return G.reshape(-1, 3), G.shape[:3], np.array(lo)
trunk = (arm < .3) & (leg < .55) & (head < .5)
if what == "jacket":
    zp, zs = J("pelvis")[2], J("upperarm01.R")[2]; hem = zp + (.052 if w else .010); X, sh, lo = grid((-.66, -.30, hem - .10), (.66, .34, J("neck03")[2] + .06)); et = .019 if w else .020
    arp = zs - .10
    ease = lambda X: et + .004 * np.clip((-X[:, 1] - .02) / .08, 0, 1) - (.012 if w else .018) * np.clip((X[:, 2] - arp) / .12, 0, 1) + .012 * np.clip((.02 - X[:, 1]) / .08, 0, 1) * np.clip((arp + .06 - X[:, 2]) / .10, 0, 1) + .006 * np.clip((hem + .10 - X[:, 2]) / .10, 0, 1) + (.020 if w else .010) * np.exp(-((X[:, 2] - zp - .19) / .075) ** 2)
    F = slices(hem - .11, zs + .02, trunk, ease)(X); F = F + np.clip((X[:, 2] - zs + .01), 0, None) * 1.2
    bd = body_sdf(X, (fa < .6) & (fh < .4) & (fl < .5)); F = smin(F, bd - (.010 if w else .014), .035)
    for q in "RL":
        S0, E, W_ = J("upperarm01." + q), J("lowerarm01." + q), J("wrist." + q); m1, m2 = wsum("upperarm01." + q, "upperarm02." + q) > .5, wsum("lowerarm01." + q, "lowerarm02." + q) > .5; t1, r1 = limb(S0, E, m1); t2, r2 = limb(E, W_, m2); r1, r2 = [np.interp(t, t[np.isfinite(r)], r[np.isfinite(r)]) for t, r in ((t1, r1), (t2, r2))]
        if q == "R": print(who, "arm radii", r1.round(3), r2.round(3))
        e1, e2 = ((.004, .011), (.0125, .0115)) if w else ((.005, .017), (.019, .0145)); rs1 = np.maximum(r1, r1[4]) + np.interp(t1, [0, 1], e1); rs2 = r2 + np.interp(t2, [0, .5, 1], [e2[0], e2[0], e2[1]]); rs1[-3:] = np.linspace(rs1[-3], rs2[0], 3); rs1[0] = min(rs1[0], rs1[4]) - .016; rs1[1] = rs1[4] - .004; rs1[2] = rs1[4]; u = cone(X, S0, E, t1, rs1); l = cone(X, E, W_, np.append(t2, 1.35), np.append(rs2, rs2[-1])); F = smin(F, smin(u, l, .03), .045)
    a, b = J("neck01"), J("neck03"); ax = K.nz(b - a); nk = (wsum("neck") > .4) & (arm < .1); rn = np.percentile(np.linalg.norm(B.v[nk] - a - ((B.v[nk] - a) @ ax)[:, None] * ax, axis=1), 70) + (.009 if w else .008); print("collar radius", round(rn, 3)); rel = X - a - [0, .008, 0]; tt = rel @ ax; c = np.linalg.norm((rel - tt[:, None] * ax) * [1, .92, 1], axis=1) - rn - .002 - .07 * np.clip(tt, 0, .05); c = np.maximum(c, -.02 - tt); F = smin(F, c, .010)
    # openings
    top = a + ax * (.044 if w else .043); cutn = K.nz(ax + np.array([.05, -.05 if w else .09, 0])); C = [(top, cutn)]; 
    for q in "RL": f = K.nz(J("wrist." + q) - J("lowerarm01." + q)); C.append((J("wrist." + q) + f * .012, f))
    hemf = lambda P: hem - .055 * np.clip((-P[:, 1] + .02) / .14, 0, 1)
else:
    zp = J("pelvis")[2]; kz = J("lowerleg01.R")[2]; waist = zp + (.165 if w else .13); low = trunk | ((leg >= .55) & (B.v[:, 2] > zp - .12)); X, sh, lo = grid((-.36, -.30, (kz + .06) if w else kz - .10), (.36, .32, waist + .05)); C = []
    if w:                                                                  # tight cycling shorts: skin plus a little, the furrow bridged
        bd = body_sdf(X, (fa < .2)); F = smin(bd - .0025, slices(zp - .07, waist + .06, (arm < .3) & (head < .5), lambda X: -.012 - .03 * np.clip((zp - .02 - X[:, 2]) / .05, 0, 1))(X) + np.clip(zp - .06 - X[:, 2], 0, None) * 3, .02); hemz = kz + .105
    else:
        F = slices(zp - .06, waist + .06, (arm < .3) & (head < .5), lambda X: .012 + .004 * np.clip((zp + .03 - X[:, 2]) / .06, 0, 1))(X); F = F + np.clip(zp - .045 - X[:, 2], 0, None) * 1.6
        for q in "RL":
            A, Kn = J("upperleg01." + q), J("lowerleg01." + q); m = wsum("upperleg01." + q, "upperleg02." + q) > .5; t, r = limb(A, Kn, m); r = np.interp(t, t[np.isfinite(r)], r[np.isfinite(r)]); print("thigh", r.round(3)); r = np.maximum(r, r[-1] + .006); t = np.append(t, [1.12, 1.3]); r = np.append(r, [r[-1] + .004, r[-1] + .006]) + np.interp(t, [0, .5, 1.1], [.016, .023, .021]); r[:4] = np.minimum(r[:4], [.045, .078, .102, .120]); F = smin(F, cone(X, A + [(-.004 if q == "L" else .004), 0, 0], Kn, t, r), .045)
        F = smin(F, body_sdf(X, (fa < .2) & (fl < 2)) - .010, .02); hemz = kz - .022
F = F.reshape(sh).astype(np.float32); Fs = gaussian_filter(F, 3.2 if what == "jacket" else 1.0 if w else 2.6); F = gaussian_filter(F, 1.0)
if what == "jacket": gx = np.abs(X[:, 0]).reshape(sh); gz = X[:, 2].reshape(sh); u = np.clip((gx - .20) / .08, 0, 1) if w else np.clip((gx - .25) / .09, 0, 1); nr = np.linalg.norm(X[:, :2] - J("neck01")[:2], axis=1).reshape(sh); u = np.maximum(u, np.clip((gz - J("neck01")[2] + .045) / .035, 0, 1) * np.clip((.16 - nr) / .04, 0, 1)); F = (Fs - .003) * (1 - u) + F * u
else: F = Fs
V, T, _, _ = marching_cubes(F, 0.0, spacing=(h,) * 3); V = V + lo
cm = V[T].mean(1); keep = np.ones(len(T), bool)
if what == "jacket":
    for p, n in C[:1]: keep &= (cm - p) @ n < 0
    for (p, n), sg in zip(C[1:], (1, -1)): keep &= ~(((cm - p) @ n > 0) & (np.linalg.norm(cm - p, axis=1) < .16))
    keep &= cm[:, 2] > hemf(cm)
else: keep &= (cm[:, 2] < waist) & (cm[:, 2] > hemz)
np.savez(OUT + "raw_%s_%s.npz" % (who, what), v=V, t=T, keep=keep, cuts=np.array([np.concatenate([p, n]) for p, n in C]) if C else np.zeros((0, 6)), hem=hem if what == "jacket" else hemz, waist=0 if what == "jacket" else waist)
T_ = T[keep]; ar = np.linalg.norm(np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]]), axis=1).sum() / 2; print(who, what, "raw", len(V), len(T_), "area %.3f m2" % ar)
