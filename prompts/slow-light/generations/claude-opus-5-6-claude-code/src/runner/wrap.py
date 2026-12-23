"""One skin for the whole stride. Builds the runner once standing, then lays that same net of points over the solid at every moment of the gait, so muscles bulge and slide under a skin whose points keep their place.
    python runner/wrap.py voxel=.0095 head=.0055 n=52 jobs=10          -> runner/cache/wrap.npz        (farm; a few minutes)
Saved: R rest (N,3), F quads, bones, J and W (N,5) bones and weights, D (n,N,3) what must be added to plain skinning at each phase, parts (skin, fans, eyes, whiskers), uv for the fans, ao, cav, bump."""
import multiprocessing as mp, os, pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE))
a = dict(voxel=".0095", head=".0055", n="52", out="runner/cache/wrap.npz", jobs="10", steps="14", cut="1.30"); a.update(x.split("=", 1) for x in sys.argv[1:] if "=" in x)
os.environ.setdefault("NUMBA_NUM_THREADS", str(max(1, 24 // int(a["jobs"]))))
import numpy as np
import gait
BONES = gait.BONES; BI = {b: i for i, b in enumerate(BONES)}; NB = len(BONES); sm = gait.smooth
def seg_dist(P, A, B): d = B - A; t = np.clip(((P - A) @ d) / max(d @ d, 1e-12), 0, 1); return np.linalg.norm(P - A - t[:, None] * d, axis=1)
def vecw(w): v = np.zeros(NB); [v.__setitem__(BI[k], x) for k, x in w.items()]; return v / v.sum()
def capsules():
    """The bones of the legs: lines with a radius and what moves them."""
    C = []; J = gait.standing()["J"]; add = lambda A, B, r, **w: C.append((np.asarray(A, float), np.asarray(B, float), r, vecw(w)))
    for l in gait.FEET:
        q = gait.side(l); a_, b, c, d = J[l]; f = l[0] == "f"; k = np.array([q, 1, 1]); g = d * (1, 1, 0)
        if f: o = np.array(gait.OFF["f"]); add(np.array([.072, .345, 1.35]) * k + o, np.array([.128, .53, 1.16]) * k + o, .052, **{"sc" + l: 1}); add(np.array([.128, .53, 1.16]) * k + o, a_, .055, **{"sc" + l: .6, "up" + l: .4})
        else: add(a_ + (0, .05, .05), a_ + (0, -.03, -.03), .070, pf=.5, **{"up" + l: .5})
        add(gait.lerp(a_, b, .16), gait.lerp(a_, b, .97), .070 if f else .088, **{"up" + l: 1}); add(gait.lerp(b, c, .05), gait.lerp(b, c, .97), .046 if f else .050, **{"lo" + l: 1}); add(gait.lerp(c, d, .04), gait.lerp(c, d, .94), .036, **{"mt" + l: 1}); add(g + (0, 0, .045), g + (0, gait.KNUCKLE - .02, .045), .055, **{"to" + l: 1}); add(g + (0, gait.KNUCKLE + .02, .035), g + (0, .30, .020), .060, **{"tp" + l: 1})
    return C
def lbs(R, J, W, M):
    """Linear skinning: rest points, bone indices and weights (N,k), bone matrices moved from standing."""
    B = np.einsum("nk,nkij->nij", W, M[J][:, :, :3]); return np.einsum("nij,nj->ni", B[:, :, :3], R) + B[:, :, 3]
_N = {b: np.linalg.inv(m) for b, m in gait.standing()["M"].items()}
def moved(m): return np.stack([m["M"][b] @ _N[b] for b in BONES])
def between(m, s): D, J = gait.skeleton(gait.between(m["p"], s)); return dict(M=D, J=J)
def uneven(X, E, L0, n):
    """How far the net is stretched or squeezed round every point (0: as at rest)."""
    r = np.abs(np.log(np.maximum(np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1), 1e-5) / L0)); c = np.bincount(E.ravel(), minlength=n); return (np.bincount(E[:, 0], r, n) + np.bincount(E[:, 1], r, n)) / np.maximum(c, 1)
def lay(S, X, F, go, e, limit, times=1):
    """Bring the skin onto the solid where it faces outwards with it. Where a closing fold has swallowed it, it faces the other way: there it stays inside and is tucked a little under, instead of being dragged out inside first."""
    import sculpt
    for _ in range(times): N = sculpt.normals(X, F)[go]; g = S.grad(X[go], e); d = g[:, 3:4]; q = (g[:, :3] ** 2).sum(1, keepdims=True); w = sm(((N * g[:, :3]).sum(1, keepdims=True) / np.sqrt(np.maximum(q, 1e-9)) - .02) / .38); X[go] -= np.clip((w * d + (1 - w) * np.maximum(d + .014, 0)) / np.maximum(q, .15), -limit, limit) * g[:, :3]
    return X
_S = {}
def one(i):
    """The net laid over the solid at phase i. It goes there from the standing pose in small steps, so that no point ever has to jump to the other side of a limb; where the skin is pulled apart or pushed together it slides until it lies evenly."""
    import form, sculpt
    if not _S:
        z = np.load(HERE / "cache/base.npz"); _S.update({k: z[k] for k in z.files}); F = _S["F"]; e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1); e = np.unique(e, axis=0); _S["E"] = e; _S["L0"] = np.maximum(np.linalg.norm(_S["R"][e[:, 0]] - _S["R"][e[:, 1]], axis=1), 1e-4)
    n, steps = int(a["n"]), int(a["steps"]); m = gait.moment(i * gait.T / n); F, R, J, W, E, L0, free, fold = (_S[k] for k in ("F", "R", "J", "W", "E", "L0", "free", "fold")); ns = len(R); h = float(a["voxel"]); X = R.copy(); P = X.copy(); go = free > 0
    for s in np.linspace(0, 1, steps + 1)[1:]:
        ms = between(m, s); S = form.Body(ms).sculpt(); Q = lbs(R, J, W, moved(ms)); X = X + Q - P; P = Q; X = lay(S, X, F, go, h * .5, .03)
        for _ in range(2): w = sm((uneven(X, E, L0, ns) - .22) / .5) * free; X = sculpt.average(X, F, .6 * w, 4)
        X = lay(S, X, F, np.flatnonzero(w > 0), h * .5, .02)
    P0 = lbs(R, J, W, moved(m)); D = sculpt.average(X - P0, F, .5 * free, 3); X = P0 + D
    for _ in range(3): X = lay(S, X, F, go, h * .35, .02); w = sm((uneven(X, E, L0, ns) - .3) / .5) * free; X = sculpt.average(X, F, .5 * w, 3)
    X = lay(S, X, F, go, h * .35, .01, 2); X = P0 + (X - P0) * free[:, None]; g = S.grad(X, h * .3); bad = np.where(g[:, 3] > -.008, (sculpt.normals(X, F) * sculpt.unit(g[:, :3])).sum(1), 1); deep = g[:, 3] < -.008; X = sculpt.average(X, F, .5 * fold, 6); return i, (X - P0).astype(np.float32), int((bad[go] < 0).sum()), float(np.abs(g[go, 3])[~deep[go]].max()), int(deep[go].sum())
def settle(D, R, J, W, C, free, even):
    """Smooth the corrections in time, then let the flesh lag behind the bones and ring after every footfall (worked out exactly for an endlessly repeated stride, so it never needs a run-up)."""
    n = len(D); f = np.fft.rfftfreq(n, 1 / n); G = np.fft.rfft(D, axis=0) * np.exp(-(f / 19) ** 6)[:, None, None]; P = np.stack([lbs(R, J, W, moved(gait.moment(i * gait.T / n))) for i in range(n)]).astype(np.float32)
    S0 = [np.array(q, float) for q in ((0, .46, 1.36), (0, .06, 1.37), (0, -.30, 1.27), (0, -.70, 1.13), (0, -1.6, .97))] + [np.array(q, float) for q in ((0, .62, 1.33), (0, 1.0, 1.43), (0, 1.46, 1.59))]; bone_ = np.min([seg_dist(R, x, y) for x, y in zip(S0[:4], S0[1:5])] + [seg_dist(R, x, y) for x, y in zip(S0[5:7], S0[6:8])] + [seg_dist(R, x, y) for x, y, *_ in C], 0); soft = sm((bone_ - .058) / .13) * free; w = 2 * np.pi * f / gait.T; soft = even(soft[:, None], 14)[:, 0] * free; w0 = 2 * np.pi * (11.5 - 4.5 * soft); z = .20
    A = -(w ** 2)[:, None, None] * np.fft.rfft(P, axis=0); H = 1 / (w0[None] ** 2 - w[:, None] ** 2 + 2j * z * w0[None] * w[:, None]); Y = -A * (H * soft[None] * .75 * np.exp(-(w[:, None] / (2 * np.pi * 26)) ** 4))[:, :, None]; Y[0] = 0; shake = np.fft.irfft(Y, n, axis=0); size = np.linalg.norm(shake, axis=2, keepdims=True); shake *= .034 / (.034 + size) * 1.35; shake = np.stack([even(q, 5) for q in shake]) * free[None, :, None]; print("flesh shakes by up to %.1f cm, typical %.1f" % (np.abs(shake).max() * 100, 100 * np.linalg.norm(shake, axis=2).max(0)[soft > .5].mean())); return (np.fft.irfft(G, n, axis=0) + shake).astype(np.float32)
def flutter(uv, N, W, n):
    """The folded fans stream in the wind: small waves that run from the ear to the tips, only ever away from the neck."""
    c, s = uv[:, 0], uv[:, 1]; amp = .003 + .024 * s ** 2.2; o = []
    for i in range(n): t = i / n; k = .5 * np.sin(2 * np.pi * (3 * t - 1.5 * s + .11 * c)) + .3 * np.sin(2 * np.pi * (5 * t - 2.4 * s + .27 * c + .2)) + .2 * np.sin(2 * np.pi * (8 * t - 3.5 * s - .4 * c)); M = moved(gait.moment(t * gait.T)); A = np.einsum("nb,bij->nij", W, M)[:, :3, :3]; o.append(np.einsum("nij,nj->ni", A, N) * (amp * (.5 + .5 * k))[:, None])
    return np.stack(o).astype(np.float32)
if __name__ == "__main__":
    import form, sculpt, numba as nb; from scipy.sparse import coo_matrix; t0 = time.time(); h, hh, n, cut = float(a["voxel"]), float(a["head"]), int(a["n"]), float(a["cut"]); (HERE / "cache").mkdir(exist_ok=True); nb.set_num_threads(nb.config.NUMBA_NUM_THREADS)
    b = form.Body(); S = b.sculpt(); V, F = S.mesh(h, say=True); V = b.skin(V, F, h); keep = ~(V[F][:, :, 1] > cut).all(1); F = F[keep]; V1, F1 = S.mesh(hh, box=((0, 1.75, 1.50), .47), say=True); V1 = V1 + (sculpt.average(V1, F1, .5, 12) - V1) * b.soft(V1)[:, None]; F1 = F1[(V1[F1][:, :, 1] > cut - .012).all(1)]; F = np.concatenate([F, F1 + len(V)]); V = np.concatenate([V, V1]); use = np.unique(F); m = np.full(len(V), -1); m[use] = np.arange(len(use)); V, F = V[use], m[F].astype(np.int32); ns = len(V); N = sculpt.normals(V, F); print(f"skin: {ns} points, {len(F)} quads, {time.time() - t0:.1f} s", flush=True)
    T_ = sculpt.Sculpt(); b.trunk(T_); b.neck(T_); C = capsules(); d0 = np.maximum(T_.field(V), -.030); d = np.stack([seg_dist(V, A, B) - r for A, B, r, w in C], 1); near = d.min(1); spine_ = gait.along_w(V[:, 1]); leg = near < d0; W = np.where(leg[:, None], np.stack([w for *_, w in C])[d.argmin(1)], spine_); foot = np.zeros(ns); [foot.__iadd__(W[:, BI[k + l]]) for l in gait.FEET for k in ("to", "tp")]
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e = np.concatenate([e, e[:, ::-1]]); A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(ns, ns)).tocsr(); A.data[:] = 1; A = A.multiply(1 / np.maximum(np.asarray(A.sum(1)), 1)).tocsr(); W0 = W.copy(); far = 1 - .75 * sm(foot * 1.2)
    for _ in range(int(round((.055 / h) ** 2 * 2))): W = W + (.6 * far)[:, None] * (A @ W - W)
    hip = np.max([1 - sm((np.linalg.norm(V - (gait.standing()["J"][l][0] + np.array([0, -.05, -.05])), axis=1) - .24) / .16) for l in ("hR", "hL")], 0)          # slow light swings the thigh further back than the gallop does: round the hip its pull fades over twice the distance, so the fold under the buttock stays shallow
    for _ in range(int(round((.055 / h) ** 2 * 6))): W = W + (.6 * hip)[:, None] * (A @ W - W)
    keep = sm((near - np.maximum(d0, 0) - .10 - .07 * hip) / .08)[:, None]; W = W * (1 - keep) + spine_ * keep                       # away from the legs the skin goes exactly with the spine
    def even(q, k):
        for _ in range(k): q = .4 * q + .6 * (A @ q)
        return q
    foot = np.zeros(ns); [foot.__iadd__(W[:, BI[k + l]]) for l in gait.FEET for k in ("to", "tp")]; free = (1 - sm((V[:, 1] - 1.22) / .12)) * (1 - sm((foot - .25) / .5)); free = np.where(free < .02, 0, free); fold = b.soft(V) * (1 - sm((V[:, 1] - 1.22) / .12)); J = np.argsort(-W, 1)[:, :5]; w5 = np.take_along_axis(W, J, 1); w5 /= w5.sum(1, keepdims=True); np.savez(HERE / "cache/base.npz", F=F, R=V, J=J, W=w5, free=free, fold=fold); print(f"weights {time.time() - t0:.1f} s", flush=True); ao = S.shade(V, N, (.02, .05, .12, .3)); cav = S.field(V - N * .010) / -.010; bump = S.field(V + N * .012) / .012
    with mp.get_context("spawn").Pool(int(a["jobs"])) as p: r = sorted(p.imap_unordered(one, range(n)), key=lambda x: x[0])
    D = settle(np.stack([x[1] for x in r]), V, J, w5, C, free, even); print("points facing inwards at the surface per phase", [x[2] for x in r], "worst distance from the solid %.4f" % max(x[3] for x in r), "swallowed by folds", [x[4] for x in r]); parts, P, Q, JJ, WW, DD, UV = [("skin", 0, ns)], [V], [F], [J], [w5], [D], [np.zeros((ns, 4))]; c = ns
    def put(name, v, f, w, d, uv): global c; j = np.argsort(-w, 1)[:, :5]; k = np.take_along_axis(w, j, 1); parts.append((name, c, c + len(v))); P.append(v); Q.append(f + c); JJ.append(j); WW.append(k / k.sum(1, keepdims=True)); DD.append(d); UV.append(uv); c += len(v)
    for q, nm in ((1, "fanR"), (-1, "fanL")): v, f, uv, nn = b.sheet(q); w = gait.along_w(v[:, 1]); put(nm, v, f, w, flutter(uv, nn, w, n), uv)
    ex = b.extras(24, 36); eyes = [x for x in ex if np.ndim(x[2])]; wh = [x for x in ex if not np.ndim(x[2])]; hw = lambda k: np.tile(vecw(dict(head=1)), (k, 1)); [put(nm, x[0], x[1], hw(len(x[0])), np.zeros((n, len(x[0]), 3), np.float32), np.column_stack([np.repeat(np.linspace(0, 1, 25), 36)] + [x[0] * 0])) for nm, x in zip(("eyeR", "eyeL"), eyes)]; v = np.concatenate([x[0] for x in wh]); o = np.cumsum([0] + [len(x[0]) for x in wh]); f = np.concatenate([x[1] + k for x, k in zip(wh, o)]); along = np.concatenate([np.repeat(np.linspace(0, 1, len(x[0]) // 6), 6) for x in wh]); k = np.repeat(np.arange(len(wh)), [len(x[0]) for x in wh]); w = hw(len(v)); hd = [moved(gait.moment(i * gait.T / n))[BI["head"]][:3, :3] for i in range(n)]; put("whiskers", v, f, w, np.stack([(along[:, None] ** 2 * np.stack([.004 * np.sin(2 * np.pi * (4 * i / n + k * .37)), 0 * k - .012, .006 * np.sin(2 * np.pi * (3 * i / n + k * .61))], 1)) @ hd[i].T for i in range(n)]).astype(np.float32), np.column_stack([along] + [v * 0]))
    P, J, W, D = np.concatenate(P), np.concatenate(JJ), np.concatenate(WW), np.concatenate(DD, 1); np.savez(ROOT / a["out"], R=P.astype(np.float32), F=np.concatenate(Q).astype(np.int32), J=J.astype(np.int16), W=W.astype(np.float32), D=D, bones=BONES, uv=np.concatenate(UV).astype(np.float32), parts=np.array([p[1:] for p in parts]), part_names=[p[0] for p in parts], ao=ao.astype(np.float32), cav=cav.astype(np.float32), bump=bump.astype(np.float32), free=free.astype(np.float32)); print("wrapped", D.shape, parts, "largest correction %.3f m" % np.abs(D).max(), f"{time.time() - t0:.1f} s")
