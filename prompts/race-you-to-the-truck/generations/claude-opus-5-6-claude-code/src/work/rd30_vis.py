"""rd30_vis.py who [step] : which covered points of the body can the camera of the film really see?  (from rd30_all.py) the whole film once: does body show through the clothes, do clothes go through the bike, how near is the other rider"""
import sys, time; sys.path.insert(0, "/root/collie/work"); import os; os.environ.get("KIN") and sys.path.insert(0, os.environ["KIN"]); import numpy as np, warp as wp, ride, rd30_kin as K; from scipy.spatial import cKDTree; wp.config.quiet = True; wp.init(); wp.set_device("cpu")
who = sys.argv[1]; step = int(sys.argv[2]) if len(sys.argv) > 2 else 20; import os; L, D = os.environ.get("RD30_NEW", "/root/collie/lib/"), "/root/collie/cache/rd30/"
class R:
    def __init__(s, w):
        s.w = w; s.B = K.Body(w); z = np.load(L + "rd30_%s.npz" % w); nm = [str(q).split("_", 2)[2] for q in z["names"]]; s.p = {n: slice(z["start"][i], z["start"][i + 1]) for i, n in enumerate(nm)}; s.v, s.wi, s.ww = z["v"].astype(float), z["wi"], z["ww"].astype(float); s.cl = {g: np.load(L + "rd30_cloth_%s_%s.npy" % (w, g), mmap_mode="r") for g in ("jacket", "shorts")}; s.cl["fine"] = np.load(L + "rd30_fine_%s.npy" % w, mmap_mode="r"); s.J = {q: z[q] for q in ("jk_v", "jk_wi", "jk_ww", "jk_idx", "jk_wt", "jk_f4", "jk_sg")}; s.kn = z["kn_dv"] if "kn_dv" in z.files else None; s.li = z["leg_in"] if "leg_in" in z.files else None
    def cloth(s, g, tau): c = s.cl[g]; f = tau * 30; i = int(np.floor(f)); u = f - i; q = [c[min(max(i + d, 0), len(c) - 1)].astype(float) for d in (-1, 0, 1, 2)]; return (q[1] + .5 * u * (q[2] - q[0] + u * (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3] + u * (3 * (q[1] - q[2]) + q[3] - q[0])))) / (10000 if g == "fine" else 200000)
    def at(s, k):
        a = ride.args(s.w, k); P = s.B.solve(a); o = P["p"] - np.einsum("bij,bj->bi", P["R"], s.B.h); X = {}
        for n in ("legs", "shirt", "gloveR", "gloveL", "jacket", "shorts"):
            if n == "jacket":
                J = s.J; A = np.einsum("nk,nkij->nij", J["jk_ww"], P["R"][J["jk_wi"]]); y = np.einsum("nij,nj->ni", A, J["jk_v"] + s.cloth(n, a["tau"])) + np.einsum("nk,nkj->nj", J["jk_ww"], o[J["jk_wi"]]); o_ = sum(J["jk_wt"][:, c:c + 1] * y[J["jk_idx"][:, c]] for c in range(J["jk_idx"].shape[1])); f = J["jk_f4"]; c = np.cross(o_[f[:, 2]] - o_[f[:, 0]], o_[f[:, 3]] - o_[f[:, 1]]); nn = np.stack([np.bincount(f.T.ravel(), np.tile(c[:, i], 4), len(o_)) for i in range(3)], 1); nn *= float(J["jk_sg"]) / (np.linalg.norm(nn, axis=1)[:, None] + 1e-12); X[n] = o_ + nn * s.cloth("fine", a["tau"])[:, None]; continue
            q = s.p[n]; A = np.einsum("nk,nkij->nij", s.ww[q], P["R"][s.wi[q]]); v = s.v[q] + (s.cloth(n, a["tau"]) if n in s.cl else 0) + (s.li * P["g"].get("N_", 0) if n == "legs" and s.li is not None else 0); X[n] = np.einsum("nij,nj->ni", A, v) + np.einsum("nk,nkj->nj", s.ww[q], o[s.wi[q]])
        return a, X
me = R(who); ot = R("man" if who == "woman" else "woman"); tri = lambda f: np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); G = {}
@wp.kernel
def q1(x: wp.array(dtype=wp.vec3), m: wp.uint64, far: float, d: wp.array(dtype=float), f: wp.array(dtype=int)):
    i = wp.tid(); r = wp.mesh_query_point_no_sign(m, x[i], far); d[i] = -9.0; f[i] = -1
    if r.result: c = wp.mesh_eval_position(m, r.face, r.u, r.v); n = wp.mesh_eval_face_normal(m, r.face); e = x[i] - c; h = wp.dot(e, n); f[i] = r.face; d[i] = wp.length(e) * wp.sign(h)
@wp.kernel
def q2(x: wp.array(dtype=wp.vec3), m: wp.uint64, far: float, d: wp.array(dtype=float), f: wp.array(dtype=int)):
    i = wp.tid(); r = wp.mesh_query_point_sign_winding_number(m, x[i], far, 2.0, 0.5); d[i] = 9.0; f[i] = -1
    if r.result: c = wp.mesh_eval_position(m, r.face, r.u, r.v); d[i] = r.sign * wp.length(x[i] - c); f[i] = r.face
def run(kn, x, m, far): d, f = wp.zeros(len(x), dtype=float), wp.zeros(len(x), dtype=int); wp.launch(kn, len(x), [wp.array(x, dtype=wp.vec3), m.id, far, d, f]); return d.numpy(), f.numpy()
for g in ("jacket", "shorts"):
    Z = np.load(D + "bind_%s_%s.npz" % (who, g)) if g == "shorts" else dict(f4=me.J["jk_f4"], border=np.where(np.load(D + "up_%s.npz" % who)["border"], 0, -1), lc=[0]); v = me.v[me.p[g]]; T = tri(Z["f4"]); fn = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]); c = v[T].mean(1); T = T if ((c - [0, .02, 0])[:, :2] * fn[:, :2])[(np.abs(c[:, 0]) < .2)].sum() > 0 else T[:, ::-1]; lp = [np.where(Z["border"] == i)[0] for i in range(len(Z["lc"]))]; ed = cKDTree(np.concatenate([v[l] for l in lp if len(l) > 12])).query(v)[0]; G[g] = dict(T=T, ed=ed, m=wp.Mesh(points=wp.array(v, dtype=wp.vec3), indices=wp.array(T.ravel().astype(np.int32), dtype=int)))
cov = {}
for n, g in (("shirt", "jacket"), ("gloveR", "jacket"), ("gloveL", "jacket"), ("legs", "shorts"), ("shirt", "shorts")):   # what lies under the cloth at rest
    d, f = run(q1, me.v[me.p[n]], G[g]["m"], .12); ok = (f >= 0) & (d < 0); ok &= G[g]["ed"][G[g]["T"][np.maximum(f, 0)]].min(1) > .022; cov[n, g] = np.where(ok)[0]
print(who, "points under cloth at rest", {k: len(q) for k, q in cov.items()})

@wp.kernel
def ray(e: wp.vec3, x: wp.array(dtype=wp.vec3), a: wp.uint64, b: wp.uint64, o: wp.array(dtype=int)):
    i = wp.tid(); d = x[i] - e; l = wp.length(d); u = d / l; r = wp.mesh_query_ray(a, e, u, l - 0.0002); q = wp.mesh_query_ray(b, e, u, l - 0.0002); o[i] = 1
    if r.result or q.result: o[i] = 0
z_ = np.load(L + "rd30_%s.npz" % who); out = {}
for k in range(0, 5400, step):
    a, X = me.at(k); M = a["M"]; cm, ln = ride.camera(k); h_ = a["heading"]; away = getattr(K, "AWAY", {who: 0})[who] * float(np.clip((k - 4440) / 300, 0, 1)); eye = M[:3, :3].T @ (np.asarray(cm)[:3, 3] + np.array([-np.sin(h_), np.cos(h_), 0]) * away - M[:3, 3])
    for g in G: G[g]["m"].points.assign(X[g].astype(np.float32)); G[g]["m"].refit()
    if k == 0: nk_ = me.B.J("neck01"); sv_ = me.v[me.p["shirt"]]; cov = {(p, g): (q[~(((np.linalg.norm(sv_[q][:, :2] - nk_[:2], axis=1) < .075) & (sv_[q][:, 2] > nk_[2] - .03)) | ((np.abs(sv_[q][:, 0]) < .05) & (sv_[q][:, 1] > .0) & (sv_[q][:, 2] > nk_[2] - .16)))] if p == "shirt" else q) for (p, g), q in cov.items()}      # the undershirt in the open collar is meant to be seen
    for n in ("shirt", "gloveR", "gloveL", "legs"):
        i = np.unique(np.concatenate([q for (p, g), q in cov.items() if p == n])); o = wp.zeros(len(i), dtype=int); wp.launch(ray, len(i), [wp.vec3(*map(float, eye)), wp.array(X[n][i], dtype=wp.vec3), G["jacket"]["m"].id, G["shorts"]["m"].id, o]); o = o.numpy() > 0; g_ = "shorts" if n == "legs" else "jacket"; d_, f__ = run(q1, X[n][i], G[g_]["m"], .035); d2_ = run(q1, X[n][i], G["shorts"]["m"], .035)[0] if n == "shirt" else d_ * 0 - 9; o &= (d_ > .0004) & (f__ >= 0) & ~(d2_ > -8.9) if n == "shirt" else (d_ > .0004) & (f__ >= 0);      # seen AND outside of the cloth: only that is a hole
        v = me.v[me.p[n]][i[o]]; out.setdefault(n, []).append((k, int(o.sum()), np.round(np.median(v, 0), 2).tolist() if o.any() else None, float(np.linalg.norm(eye))))
for n, q in out.items(): c = np.array([u[1] for u in q]); w_ = [u for u in q if u[1] > 0]; print("VIS", who, n, "comes through where the camera sees it at %d of %d steps, at most %d points;" % (len(w_), len(q), c.max()), "worst", [u[:3] for u in sorted(w_, key=lambda u: -u[1])[:6]])
