"""rd30_tuck.py who [step] : shorts under the jacket are drawn in where they would show through it -> lib/rd30_cloth_<who>_shorts.npy; copies the jacket; numbers before and after"""
import sys, time, os, numpy as np; sys.path.insert(0, "/root/collie/work"); os.environ.get("KIN") and sys.path.insert(0, os.environ["KIN"]); import warp as wp, ride, rd30_kin as K; wp.config.quiet = True; wp.init(); wp.set_device("cpu")
who = sys.argv[1]; step = int(sys.argv[2]) if len(sys.argv) > 2 else 1; D, LIB = "/root/collie/cache/rd30/", os.environ.get("LIBO", "/root/collie/lib/"); B = K.Body(who); v3 = wp.vec3
J, S = np.load(D + "simx_%s_jacket.npy" % who, mmap_mode="r"), np.load(D + "simx_%s_shorts.npy" % who, mmap_mode="r"); ZJ, ZS = [dict(np.load(D + "bind_%s_%s.npz" % (who, g))) for g in ("jacket", "shorts")]
tri = lambda f: np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); hw = B.W[:, [i for b, i in B.ix.items() if b.startswith(("upperarm", "lowerarm", "wrist", "finger", "meta"))]].sum(1); armb = [i for b, i in B.ix.items() if b.startswith(("upperarm", "lowerarm", "wrist", "finger", "meta"))]; aw = (np.isin(ZJ["wi"], armb) * ZJ["ww"]).sum(1); jt = tri(ZJ["f4"]); jt = jt[(aw[jt] < .5).all(1)].astype(np.int32)
v = ZJ["v"]; fn = np.cross(v[jt[:, 1]] - v[jt[:, 0]], v[jt[:, 2]] - v[jt[:, 0]]); c = v[jt].mean(1); out = 1 if ((c - [0, .02, 0])[:, :2] * fn[:, :2]).sum() > 0 else -1; nJ, nS = J.shape[1], S.shape[1]
zone = np.where(ZS["v"][:, 2] > B.J("pelvis")[2] - .16)[0]; e = ZS["e"]; e = np.r_[e, e[:, ::-1]]; deg = np.bincount(e[:, 0], minlength=nS)[:, None] + 1e-9; M_ = .0065
@wp.kernel
def near(x: wp.array(dtype=v3), m: wp.uint64, d: wp.array(dtype=float), n: wp.array(dtype=v3), N: wp.array(dtype=v3), sg: float):
    i = wp.tid(); q = wp.mesh_query_point_no_sign(m, x[i], .05); d[i] = -1.0
    if q.result:
        c = wp.mesh_eval_position(m, q.face, q.u, q.v); a = wp.mesh_get_index(m, q.face * 3); b = wp.mesh_get_index(m, q.face * 3 + 1); e = wp.mesh_get_index(m, q.face * 3 + 2); nn = wp.normalize(N[a] * q.u + N[b] * q.v + N[e] * (1.0 - q.u - q.v)) * sg; r = x[i] - c; h = wp.dot(r, nn); lat = wp.length(r - nn * h)
        if lat < .35 * wp.abs(h) + .0025: d[i] = h; n[i] = nn
import scipy.sparse as sps; tau = np.array([ride.args(who, k)["tau"] for k in range(ride.N)]); PS = {}
def frame(f):
    if f not in PS: a = K.lerp_args(who, float(np.interp(f / 30, tau, np.arange(ride.N)))); a["tau"] = f / 30; P = B.solve(a); PS[f] = (P["R"], P["p"] - np.einsum("bij,bj->bi", P["R"], B.h))
    return PS[f]
ej = ZJ["e"]; A_ = sps.coo_matrix((np.ones(2 * len(ej)), (np.r_[ej[:, 0], ej[:, 1]], np.r_[ej[:, 1], ej[:, 0]])), (nJ, nJ)).tocsr(); SMO = float(os.environ.get("SMO", ".7")); SM = sps.identity(nJ) * (1 - SMO) + sps.diags(SMO / np.maximum(np.asarray(A_.sum(1)).ravel(), 1)) @ A_; QJ = np.load(D + "sim_%s_jacket.npy" % who); OJ = np.stack([SM @ (q / 200000.) for q in QJ]).astype(np.float32)
def jworld(f): R, o = frame(f); A = np.einsum("nk,nkij->nij", ZJ["ww"], R[ZJ["wi"]]); return (np.einsum("nij,nj->ni", A, ZJ["v"] + OJ[f]) + np.einsum("nk,nkj->nj", ZJ["ww"], o[ZJ["wi"]])).astype(np.float32)
print("jacket against the simulation without smoothing: mean %.2f mm, at most %.1f" % tuple(q(np.linalg.norm(jworld(500) - J[500], axis=1)) * 1000 for q in (np.mean, np.max)), flush=True)
m = wp.Mesh(points=wp.array(J[0], dtype=v3), indices=wp.array(jt.ravel(), dtype=int)); dd, nn = wp.zeros(len(zone), dtype=float), wp.zeros(len(zone), dtype=v3); F = range(0, len(J), step); res = np.array(S[::step]) ; bef, aft, deep = [], [], []; t0 = time.time()
st = tri(ZS["f4"]); a_ = np.cross(ZS["v"][st[:, 1]] - ZS["v"][st[:, 0]], ZS["v"][st[:, 2]] - ZS["v"][st[:, 0]]); cs = ZS["v"][st].mean(1); outS = 1 if ((cs - [0, .02, 0])[:, :2] * a_[:, :2])[cs[:, 2] > B.J("pelvis")[2]].sum() > 0 else -1
def snorm(x): t = x[st]; a = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n = np.stack([sum(np.bincount(st[:, j], a[:, c], nS) for j in range(3)) for c in range(3)], 1); return outS * n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
def look(x, N): wp.launch(near, len(zone), [wp.array(x[zone], dtype=v3), m.id, dd, nn, N, float(out)]); d, n = dd.numpy().copy(), nn.numpy().copy(); d[(d > .030) | ((SN[zone] * n).sum(1) < .25)] = -1; return d, n
for i, f in enumerate(F):
    y = jworld(f); m.points.assign(y); m.refit(); t = y[jt]; a = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); N = np.stack([sum(np.bincount(jt[:, j], a[:, c], nJ) for j in range(3)) for c in range(3)], 1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; N = wp.array(N, dtype=v3); x = res[i]; SN = snorm(x); d, n = look(x, N); bef.append((d > 0).sum()); deep.append(d.max())
    for r in range(3):
        p = np.where(d > -M_, np.minimum(d + M_, .04), 0); w = np.zeros((nS, 3)); w[zone] = -n * p[:, None]
        if r < 2:
            for _ in range(5): av = np.stack([np.bincount(e[:, 0], w[e[:, 1], c], nS) for c in range(3)], 1) / deg; big = np.linalg.norm(av, axis=1) > np.linalg.norm(w, axis=1); w[big] = av[big] * .93
        x += w.astype(np.float32); d, n = look(x, N)
    aft.append((d > 0).sum())
bef, aft, deep = map(np.array, (bef, aft, deep)); print(who, "shorts points outside the jacket: before mean %.1f max %d (picture %d), pictures with any %d of %d; after mean %.2f max %d; deepest %.1f mm; %.0f s" % (bef.mean(), bef.max(), F[int(bef.argmax())], (bef > 0).sum(), len(bef), aft.mean(), aft.max(), deep.max() * 1000, time.time() - t0)); mv = np.linalg.norm(res - S[::step], axis=2).max(1); print("largest move mm", (mv.max() * 1000).round(1), "95 %", (np.percentile(mv, 95) * 1000).round(1))
if step == 1:
    of = np.empty((len(res), nS, 3), np.float32)
    for f in range(len(res)):
        R_, o = frame(f); A = np.einsum("nk,nkij->nij", ZS["ww"], R_[ZS["wi"]]); xs = np.einsum("nij,nj->ni", A, ZS["v"]) + np.einsum("nk,nkj->nj", ZS["ww"], o[ZS["wi"]]); of[f] = np.linalg.solve(A, (res[f] - xs)[..., None])[..., 0]
    old = np.load(D + "sim_%s_shorts.npy" % who, mmap_mode="r"); q = np.round(np.clip(of, -.16, .16) * 200000).astype(np.int16); df = np.abs(q.astype(int) - old).max(2) / 200; still = np.linalg.norm(res - S, axis=2) < 1e-6; print("same place where nothing was moved: largest difference mm", df[still].max().round(3)); np.save(LIB + "rd30_cloth_%s_shorts.npy" % who, q); np.save(LIB + "rd30_cloth_%s_jacket.npy" % who, np.round(OJ * 200000).astype(np.int16)); print("written %.0f s" % (time.time() - t0))
