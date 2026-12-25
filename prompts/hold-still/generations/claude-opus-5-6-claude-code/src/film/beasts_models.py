"""py/bin/python beasts_models.py -> share/beasts.npz: bear (skin, claws, fur) and two cattle bodies (lean, long horns) with their weights. Models and credits: notes/sources.md"""
import numpy as np, os, sys
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import beasts_rig as R
sm, unit = R.sm, R.unit; rng = np.random.default_rng(1924); OUT = {}


def normals(v, F):
    fn = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]); n = np.zeros_like(v)
    for q in range(3): np.add.at(n, F[:, q], fn)
    return unit(n)


def tube(P, r, ns=10):
    """round tube along points P with radius r, closed at the tip"""
    P = np.asarray(P, float); T = unit(np.gradient(P, axis=0)); a = unit(np.cross(T, [0.13, .21, .97])); b = np.cross(T, a); w = np.arange(ns) * 2 * np.pi / ns; v = (P[:, None] + (a[:, None] * np.cos(w)[None, :, None] + b[:, None] * np.sin(w)[None, :, None]) * np.asarray(r)[:, None, None]).reshape(-1, 3); k = len(P); i, j = np.meshgrid(np.arange(k - 1), np.arange(ns), indexing="ij"); A, B = i * ns + j, i * ns + (j + 1) % ns; F = np.concatenate([np.stack([A, B, B + ns], -1).reshape(-1, 3), np.stack([A, B + ns, A + ns], -1).reshape(-1, 3)]); return v, F


def curve(pts, n):
    """smooth curve through a few points"""
    from scipy.interpolate import CubicSpline
    pts = np.array(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; return CubicSpline(s, pts)(np.linspace(0, s[-1], n))


def add(v, F, W, K, parts):
    """hang stiff pieces on bones: (points, triangles, number of the bone, kind)"""
    for a, f, b, k in parts: F = np.r_[F, f + len(v)]; v = np.r_[v, a]; W = np.r_[W, np.repeat(np.eye(W.shape[1], dtype=np.float32)[b][None], len(a), 0)]; K = np.r_[K, np.full(len(a), k)]
    return v, F, W, K


def melt(v, F, it, k=.5):
    e = R.edges(F); a, b = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]; d = np.maximum(np.bincount(a, minlength=len(v)), 1)[:, None]
    for _ in range(it): v = v + k * (np.stack([np.bincount(a, v[b, j], len(v)) for j in range(3)], 1) / d - v)
    return v


def bear():
    d = np.load("tmp/b_bear.npz"); v, F, mat = d["v"].astype(float), d["F"], d["mat"]; W, isl = R.weights("bear", v, F); B = [b[0] for b in R.bones("bear")]; ix = {n: i for i, n in enumerate(B)}; ids, c = np.unique(isl, return_counts=True); eye = np.isin(isl, ids[c < .02 * len(v)]); K = np.where(eye, 2, 0); print("bear small pieces", c[c < .02 * len(v)][:12], "eyes at", v[eye].mean(0).round(2) if eye.any() else None)
    nose = (v[:, 1] < -1.005) & (v[:, 2] > .80); K[nose & (K == 0)] = 1; n = normals(v, F)
    #   heavier paws' ends, slimmer face: a clear step between forehead and nose
    h = sm(-.86, -.96, v[:, 1]) * (K != 2); v[:, 0] *= 1 - .10 * h; dish = np.exp(-((v[:, 1] + .905) / .05) ** 2) * sm(.93, 1.0, v[:, 2]) * np.exp(-(v[:, 0] / .07) ** 2); v[:, 2] -= .018 * dish
    parts = []
    for s in (1, -1):
        for leg, xs, y0, z0, L, r in (("F", (.225, .275, .335, .395, .445), -.375, .055, .095, .0085), ("H", (.255, .305, .35, .395, .44), .375, .05, .050, .007)):
            for i, x in enumerate(xs):
                yy = y0 + (.035 if i in (0, 4) else 0) + (.012 if i in (1, 3) else 0); P = curve([(x, yy + .03, z0 + .004), (x, yy - .3 * L, z0 + .008), (x + .004 * (i - 2), yy - .75 * L, z0 - .016), (x + .006 * (i - 2), yy - L, z0 - .046 if leg == "F" else z0 - .035)], 9) * [s, 1, 1]; a, f = tube(P, r * np.array([1, 1.05, 1, .92, .8, .66, .48, .28, .05]), 8); parts.append((a, f if s > 0 else f[:, ::-1], ix[f"{leg}{'L' if s > 0 else 'R'}2"], 3))
    #   fur: strands on the skin, laid along the body, in locks
    N = 170000; A = np.linalg.norm(np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]), axis=1) / 2; c0 = v[F].mean(1); w = W[F].mean(1); leg = w[:, [i for i, q in enumerate(B) if q[:2] in R.LEGS]].sum(1); low = w[:, [i for i, q in enumerate(B) if q[:2] in R.LEGS and q[2] != "0"]].sum(1); paw = w[:, [i for i, q in enumerate(B) if q[:2] in R.LEGS and q[2] == "2"]].sum(1); head = w[:, ix["head"]]; bad = (K[F] > 0).any(1); nz = unit(np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]])); sole = (c0[:, 2] < .03) & (nz[:, 2] < -.5)
    ear = (np.abs(c0[:, 0]) > .13) & (c0[:, 2] > 1.10) & (c0[:, 1] < -.6) & (c0[:, 1] > -.74); e2 = np.min([np.linalg.norm(c0 - np.array([s * .098, -.885, .99]), axis=1) for s in (1, -1)], 0)
    face = sm(-.70, -.98, c0[:, 1]); hump = np.exp(-((c0[:, 1] + .16) / .26) ** 2) * sm(1.0, 1.2, c0[:, 2]); back = sm(.95, 1.15, c0[:, 2]); bel = sm(.60, .42, c0[:, 2]) * (1 - low)
    ln = .070 + .042 * hump + .012 * back + .030 * bel; ln = ln * (1 - low) + low * .058; ln = ln * (1 - paw) + paw * .024; ln = ln * (1 - sm(-.56, -.74, c0[:, 1])) + .034 * sm(-.56, -.74, c0[:, 1]); ln = ln * (1 - face) + .017 * face; ln[ear] = .026; ln *= sm(.010, .06, e2) * .9 + .1
    p = A * (1 + 3.2 * face + .7 * back + .8 * ear + 1.1 * low) * ~bad * ~sole; j = rng.choice(len(F), N, p=p / p.sum()); q = rng.random((N, 2)); q = np.where((q.sum(1) > 1)[:, None], 1 - q, q); bc = np.c_[1 - q.sum(1), q]; root = (v[F[j]] * bc[:, :, None]).sum(1); nn = unit((normals(v, F)[F[j]] * bc[:, :, None]).sum(1)); wr = (W[F[j]] * bc[:, :, None]).sum(1)
    side = np.abs(nn[:, 0]); fl = np.stack([np.zeros(N), np.ones(N), -.12 - .55 * side * sm(1.15, .7, root[:, 2])], 1); dn = np.stack([.0 * side, .25 + 0 * side, -np.ones(N)], 1); l_ = np.clip(leg[j] * 1.1, 0, 1)[:, None] * sm(.85, .55, root[:, 2])[:, None]; fl = unit(fl) * (1 - l_) + unit(dn) * l_; hd = head[j][:, None]; fl = fl * (1 - hd) + hd * unit(np.stack([.35 * np.sign(root[:, 0]) * side, np.ones(N), .15 + 0 * side], 1)); up_ = ear[j][:, None]; fl = np.where(up_, np.array([0, .25, 1.]), fl)
    lock = cKDTree(root[:N // 14]); dq, li = lock.query(root); nl = N // 14; jit = rng.normal(size=(nl, 3)); wob = np.stack([np.sin(root @ k + s) for k, s in zip(rng.normal(size=(6, 3)) * 14, rng.random(6) * 6)], 1); wo = np.stack([wob[:, :2].sum(1), wob[:, 2:4].sum(1), wob[:, 4:].sum(1)], 1); fl = unit(fl + .16 * wo + .20 * jit[li] + .10 * rng.normal(size=(N, 3))); fl = unit(fl - nn * (fl * nn).sum(1, keepdims=True)); L = ln[j] * (rng.uniform(.62, 1.12, N)) * (1 + .22 * jit[li, 0].clip(-1, 1)); L[rng.random(N) < .05] *= 1.25
    k = 5; u = np.linspace(0, 1, k)[None, :, None]; lift = (.62 + .10 * rng.normal(size=N) + .10 * jit[li, 1]).clip(.25, 1.0)[:, None, None]; S = root[:, None] - nn[:, None] * .004 + L[:, None, None] * (fl[:, None] * (u * (1 - .16 * lift) + .12 * u * u) + nn[:, None] * lift * (u - .55 * u * u)); tip = S[li] - root[li][:, None]; near = np.exp(-(dq / .02) ** 2)[:, None, None] * .55; S = S + near * u ** 1.5 * ((root[li][:, None] + tip * (L / np.maximum(L[li], .004)).clip(.3, 2)[:, None, None]) - S); S[..., 2] += (-.010 * u[..., 0] ** 2 * (L / .08)[:, None]); S[..., 2] = np.maximum(S[..., 2], .004)
    grey = sm(-.6, .2, wo.sum(1) * .25 + .6 * jit[li, 2] * .5 + hump[j] * .9 + back[j] * .5 - 1.1 * low[j] - .3 * head[j] * 0 - .15); tone = np.clip(.12 + .75 * grey * rng.uniform(.6, 1.2, N) * (1 - .55 * head[j]) + .10 * head[j] + .14 * ear[j], 0, 1)
    rad = np.where(L < .02, .00050, .00062) * rng.uniform(.8, 1.25, N); v, F, W, K = add(v, F, W, K, parts); OUT.update(bear_v=v, bear_F=F, bear_W=W, bear_k=K, fur_p=S.astype(np.float32), fur_w=wr.astype(np.float32), fur_t=tone.astype(np.float32), fur_r=rad.astype(np.float32)); print("bear", len(F), "triangles,", N, "hairs of", k, "points, length", L.min().round(3), L.mean().round(3), L.max().round(3))


def cow(n, horns, udder, lean=.86, tail=None):
    d = np.load(f"tmp/b_{n}.npz"); v, F = d["v"].astype(float), d["F"]
    if n == "cowa": cut = (v[:, 2] > 1.372) & (np.abs(v[:, 0]) > .142) & (v[:, 1] < -.80); cut |= (np.abs(v[:, 0]) > .15) & (v[:, 2] > 1.355) & (v[:, 1] < -.875); F = F[~cut[F].any(1)]; use = np.unique(F); m = np.full(len(v), -1); m[use] = np.arange(len(use)); v, F = v[use], m[F]
    if n == "cowb": v[:, 2] = np.where((v[:, 1] < .1) & (v[:, 2] < .35), v[:, 2] - .028 * sm(.35, .03, v[:, 2]), v[:, 2])                                                  # its front hooves hung in the air
    W, isl = R.weights(n, v, F, its=20); B = [b[0] for b in R.bones(n)]; ix = {q: i for i, q in enumerate(B)}; ids, c = np.unique(isl, return_counts=True); eye = np.isin(isl, ids[(c < .02 * len(v))]) & (v[:, 1] < -.5) & (v[:, 2] > 1.0) & (np.abs(v[:, 0]) < .20); K = np.where(eye, 2, 0); print(n, "small pieces", [(int(q), v[isl == i].mean(0).round(2).tolist()) for i, q in zip(ids, c) if q < .02 * len(v)][:12])
    y0, y1, x1, z1, zk = udder; u = sm(y0, y0 + .06, v[:, 1]) * sm(y1, y1 - .06, v[:, 1]) * sm(x1, x1 - .05, np.abs(v[:, 0])) * sm(z1 + .02, z1 - .05, v[:, 2]); v[:, 2] = v[:, 2] + u * (z1 - .02 - v[:, 2]) * zk
    tr = W[:, :3].sum(1); mid = tr * sm(-.45, -.1, v[:, 1]) * sm(1.0, .5, v[:, 1]); v[:, 0] *= 1 - (1 - lean) * tr; b = sm(.95, .55, v[:, 2]) * mid; v[:, 2] += b * (.95 - v[:, 2]) * .20; v = np.where((tr > .3)[:, None], v * .5 + .5 * melt(v, F, 3), v)          # lean flanks, tucked belly
    parts = []
    for s in (1, -1):
        P = curve(horns, 18) * [s, 1, 1]; r = np.interp(np.linspace(0, 1, 18), [0, .12, .5, .85, 1], [.040, .036, .027, .013, .003]); a, f = tube(P, r, 10); parts.append((a, f if s > 0 else f[:, ::-1], ix["head"], 4))
    K[(v[:, 2] < .075) & (K == 0)] = 3; K[(v[:, 1] < R.B0[n]["nose"][1] + .055) & (K == 0)] = 1
    J = R.B0[n]; t2, t3 = np.array(J["tail2"], float), np.array(J["tail3"], float); a, f = tube(np.linspace(t2 + (t3 - t2) * .72, t3 + (t3 - t2) * .28, 8), [.012, .024, .034, .037, .034, .026, .015, .002], 9); parts.append((a, f, ix["tail2"], 5)); v, F, W, K = add(v, F, W, K, parts); OUT.update({n + "_v": v, n + "_F": F, n + "_W": W, n + "_k": K}); print(n, len(F), "triangles")


bear(); cow("cowa", [(.09, -.875, 1.385), (.20, -.87, 1.405), (.40, -.90, 1.40), (.58, -1.0, 1.47), (.64, -1.06, 1.66)], (.60, 1.0, .20, .70, .85)); cow("cowb", [(.07, -.835, 1.30), (.18, -.83, 1.325), (.36, -.84, 1.37), (.50, -.90, 1.50), (.52, -.98, 1.66)], (.45, .90, .17, .72, .75), .84); np.savez("tmp/beasts_new.npz", **{k: (a.astype(np.float32) if a.dtype == np.float64 else a) for k, a in OUT.items()}); os.replace("tmp/beasts_new.npz", "../share/beasts.npz"); print("share/beasts.npz", round(os.path.getsize("../share/beasts.npz") / 1e6, 1), "MB")
