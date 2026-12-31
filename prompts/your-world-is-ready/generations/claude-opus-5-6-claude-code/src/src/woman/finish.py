"""Settled cloth -> finished hoodie: evened out, every triangle in four (Loop), corner data for the material, loose fibres on the outside.
  cache/woman/cloth_<key>.npz -> hoodie_<key>.npz      ./W -p -m 2 -t 1 src/woman/finish.py up"""
import sys
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from woman import nets
from woman.pattern import LEN as LEN_


def loop(x, T, C):
    """one step of Loop subdivision. C: corner data [t, 3, k]"""
    n = len(x); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); opp = np.r_[T[:, 2], T[:, 0], T[:, 1]]; s = np.sort(e, 1); u, inv, c = np.unique(s[:, 0].astype(np.int64) * n + s[:, 1], return_inverse=True, return_counts=True); A, B = u // n, u % n; o = np.zeros((len(u), 3))
    for k in range(3): o[:, k] = np.bincount(inv, x[opp, k], len(u))
    mid = np.where((c == 2)[:, None], .375 * (x[A] + x[B]) + .125 * o, .5 * (x[A] + x[B])); s1 = np.zeros((n, 3)); d = np.bincount(A, minlength=n) + np.bincount(B, minlength=n); sb = np.zeros((n, 3)); db = np.zeros(n); b = c == 1
    for k in range(3): s1[:, k] = np.bincount(A, x[B, k], n) + np.bincount(B, x[A, k], n); sb[:, k] = np.bincount(A[b], x[B[b], k], n) + np.bincount(B[b], x[A[b], k], n)
    db = np.bincount(A[b], minlength=n) + np.bincount(B[b], minlength=n); be = (.625 - (.375 + .25 * np.cos(2 * np.pi / np.maximum(d, 3))) ** 2) / np.maximum(d, 1); y = x * (1 - d * be)[:, None] + be[:, None] * s1; y = np.where((db == 2)[:, None], .75 * x + .125 * sb, y); nt = len(T); m = inv.reshape(3, nt) + n; a, b_, c_ = T.T; p, q, r = m
    T2 = np.concatenate([np.stack(t, 1) for t in ((a, p, r), (p, b_, q), (r, q, c_), (p, q, r))]); ca, cb, cc = C[:, 0], C[:, 1], C[:, 2]; P, Q, R = (ca + cb) / 2, (cb + cc) / 2, (cc + ca) / 2; return np.concatenate([y, mid]), T2, np.concatenate([np.stack(t, 1) for t in ((ca, P, R), (P, cb, Q), (R, Q, cc), (P, Q, R))])


def make(key, seed=9, tag=""):
    rng = np.random.default_rng(seed); d = np.load(f"{env.CACHE}/cloth_{key}{tag}.npz"); x, T = d["x"].astype(float), d["tri"].copy(); nm = list(d["names"]); pan = d["panel"]; rib = np.isin(pan, [nm.index(k) for k in ("H", "CR", "CL")]).astype(float); hood = np.isin(pan, [nm.index(k) for k in ("OR", "OL")]).astype(float); C = np.concatenate([d["uv"], d["seam"][..., None], d["free"][..., None], np.repeat(rib[:, None, None], 3, 1), np.repeat(pan[:, None, None], 3, 1)], 2).astype(float); f = d["flip"]; T[f] = T[f][:, ::-1]; C[f] = C[f][:, ::-1]
    A = nets.neighbours(len(x), T); w = np.asarray(A.sum(1)).ravel()[:, None]; e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, c = np.unique(e, axis=0, return_counts=True); edge = np.zeros(len(x), bool); edge[u[c == 1].ravel()] = True
    for a in (.5, -.52) * 3: L = A @ x / w - x; L[edge] = 0; x = x + a * L                                      # takes out the crumbs of single points, keeps the folds
    # seam lines run calmly: what wriggles along them is taken out, and the cloth beside them goes with it
    import scipy.sparse as sp
    ce = np.concatenate([C[:, [0, 1], 2], C[:, [1, 2], 2], C[:, [2, 0], 2]]); ed = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); on = np.unique(np.sort(ed[(ce < 1e-6).all(1)], 1), axis=0); B = sp.coo_matrix((np.ones(len(on)), (on[:, 0], on[:, 1])), (len(x), len(x))).tocsr(); B = B + B.T; dg = np.asarray(B.sum(1)).ravel(); mid_ = dg == 2; y = x.copy()
    for _ in range(26): L = np.zeros_like(y); L[mid_] = (B @ y)[mid_] / 2 - y[mid_]; y += .5 * L
    mv = y - x; g = mv.copy(); fix = dg > 0
    for _ in range(14): g = np.where(fix[:, None], mv, .96 * (A @ g) / w)
    print("seams moved", f"{np.linalg.norm(mv[mid_], axis=1).mean() * 1e3:.2f} mm in the middle, {np.linalg.norm(mv, axis=1).max() * 1e3:.1f} at most"); x = x + g
    x, T, C = loop(x, T, C); n = nets.normals(x, T)
    # fibres: they stand off a little and lie over
    q = x[T]; ar = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1); i = rng.choice(len(T), 230000, p=ar / ar.sum()); b = rng.random((len(i), 2)); m = b.sum(1) > 1; b[m] = 1 - b[m]; b = np.c_[1 - b.sum(1), b]; p = (x[T[i]] * b[..., None]).sum(1); nn = (n[T[i]] * b[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None]; r = rng.normal(0, 1, (len(i), 3)); r -= nn * (r * nn).sum(1)[:, None]; r /= np.linalg.norm(r, axis=1)[:, None]; r2 = np.cross(nn, r); l = rng.gamma(2.6, .00040, len(i)) + .0004; t = np.linspace(0, 1, 6); a = rng.uniform(.25, 1.1, len(i)); k = rng.normal(0, 1.4, len(i))
    P = p[:, None] + l[:, None, None] * (nn[:, None] * (np.sin(a)[:, None] * t * (1 - .45 * t) * 1.15)[..., None] + r[:, None] * (np.cos(a)[:, None] * np.sin(1.2 * t)[None])[..., None] + r2[:, None] * (k[:, None] * t ** 2 * .5)[..., None]) - nn[:, None] * .0001
    # kangaroo pocket: a second layer on the front; drawstrings: along the front, a little off it
    pi = C[:, 0, 5]; F_ = nm.index("F"); uv = C[:, :, :2].mean(1); au, av = np.abs(uv[:, 0]), uv[:, 1]; slope = np.clip((av - .075) / .12, 0, 1); m = (pi == F_) & (av > .012) & (av < .205) & (au < .165 - .060 * slope); PT = T[m]; PC = C[m].copy(); used, inv = np.unique(PT, return_inverse=True); PV = x[used] + n[used] * .0030; PC[:, :, 2] = np.minimum(.205 - PC[:, :, 1], PC[:, :, 1] - .012); PC[:, :, 2] = np.clip(np.minimum(PC[:, :, 2], .165 - .060 * np.clip((PC[:, :, 1] - .075) / .12, 0, 1) - np.abs(PC[:, :, 0])), .0006, 1)
    fm = pi == F_; pu = C[fm][:, :, :2].reshape(-1, 2); pt = T[fm].ravel(); cords = []
    for g in (-1, 1):
        L = []
        for a in np.linspace(0, 1, 34): q = np.array([g * (.020 + .020 * a ** .5 + .006 * np.sin(a * 5 + g)), LEN_ - .088 - .004 - (.185 + .022 * g) * a]); j = pt[np.argmin(((pu - q) ** 2).sum(1))]; L.append(x[j] + n[j] * (.0045 + .003 * np.sin(a * 7) ** 2))
        L = np.array(L); [L.__setitem__(slice(1, -1), .25 * L[:-2] + .5 * L[1:-1] + .25 * L[2:]) for _ in range(6)]; cords.append(L)
    env.save(f"{env.CACHE}/hoodie_{key}{tag}.npz", pv=PV.astype("f4"), pf=inv.reshape(-1, 3).astype("i4"), pc=PC.astype("f4"), cords=np.array(cords).astype("f4"), v=x.astype("f4"), f=T.astype("i4"), c=C.astype("f4"), names=np.array(nm), fuzz=P.astype("f4")); print("finished", key, len(x), "points", len(T), "triangles")


if __name__ == "__main__":
    for k in sys.argv[1:]: make(k)
