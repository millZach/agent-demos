"""flat.py: just below the right shoulder seam the simulated front piece keeps a pointed crease, 16 mm high; from behind (7.7 to 8.0) it stands on the outline like a little ear.
A smooth sheet through its surroundings is laid in there in every picture, resting on her body as they do (until 8.3 s; it goes back to the old cloth by 8.6, when nobody sees this place any more. KEEP of the crease stays, a thick jersey is never like paper). What was there before is kept in flat_before.npz.
  ./W -p -m 2 -t 4 src/woman/flat.py [try]        try: only says what it would do"""
import os, sys, time
for _k in ("OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"): os.environ.setdefault(_k, "1")
sys.path.insert(0, "/root/worlds/src")
from woman import env, take, body, shoulder
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra
D = f"{env.CACHE}/take"; AT, R, KEEP, SINK = tuple(float(x) for x in os.environ.get("AT", ".108,.680").split(",")), float(os.environ.get("R", ".056")), .12, float(os.environ.get("SINK", "0"))


def patch(F, C, nm, n):
    P = np.full((n, 2), 9.)
    for k in ("F", "B"): m = C[:, 0, 5] == nm.index(k); u, v = C[m][:, :, 0].ravel(), C[m][:, :, 1].ravel(); P[F[m].ravel()] = np.stack([u, 2 * shoulder.seam(u) - v if k == "F" else v], 1)          # one sheet: the front goes on over the seam
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1.; L = sp.diags(np.asarray(A.sum(1)).ravel()) - A
    X = np.load(f"{D}/hoodie_take.npy", mmap_mode="r")[100] * 3.2e-5; g = A.tocoo(); g = sp.csr_matrix((np.linalg.norm(X[g.row] - X[g.col], axis=1), (g.row, g.col)), (n, n)); far = dijkstra(g, indices=int(np.linalg.norm(P - np.array(AT), axis=1).argmin()), limit=.12)          # way along the cloth, also over the seam into the hood: the crease runs into it
    i = np.flatnonzero((far < R) & (P[:, 0] < 9)); L2 = (L @ L).tocsr()[i]; b = np.setdiff1d(np.unique(L2.indices), i); Li, Lb, g = L[i][:, i].toarray(), L[i][:, b].toarray(), L.diagonal()[i][:, None]; return i, b, L2[:, i].toarray(), L2[:, b], np.linalg.solve(Li, -Lb), Li / g, Lb / g


def lay(X, i, b, K, B, H, Li, Lb, J):
    """the sheet of least bending through the rim that does not go deeper into her than 2 mm outside, or than the rim itself where that is deeper"""
    L, r = body.prims(J); at = lambda P: body.at(P * 1e3, L, r); lev = np.minimum(2., H @ at(X[b])) - SINK; g = -(B @ X[b]); Y = np.linalg.solve(K, g); on = np.zeros(len(i))
    for _ in range(16):
        d = at(Y); n = np.stack([at(Y + e) - at(Y - e) for e in np.eye(3) * 1e-3], 1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; on = np.clip(.5 * on + .5 * np.clip((lev + .6 - d) / .6, 0, 1), 0, 1); aim = Y + n * np.maximum(lev - d, -.6)[:, None] * 1e-3            # softly: from picture to picture the same places must rest on her
        Y = .4 * Y + .6 * np.linalg.solve(K + np.diag(on * 60.), g + 60. * on[:, None] * aim)
    for q in (.5, -.53) * 14: Y -= q * (Li @ Y + Lb @ X[b])                                # and no jagged triangles; to and fro, so that it does not shrink into her
    return Y, at(X[i]) - lev, at(Y) - lev


def piece(q):
    f0, f1 = q; O = np.load(f"{D}/hoodie_take.npz"); Q = np.load(f"{D}/hoodie_take.npy", mmap_mode="r"); a, unit, mid = int(O["first"]), float(O["unit"]), O["mid"]; keep = f"{D}/flat_before.npz"; i, b, K, B, H, Li, Lb = patch(O["f"], O["c"], [str(x) for x in O["names"]], Q.shape[1]); k = np.load(keep) if os.path.exists(keep) else None; out = []
    for f in range(f0, f1):
        X = Q[f].astype(float) * unit + mid
        if k is not None: X[k["i"]] = k["q"][f].astype(float) * unit + mid                                                       # a second run starts from the crease again
        Y, u, v = lay(X, i, b, K, B, H, Li, Lb, take.at((f + a) / 60)); out.append((X[i], Y, u.min(), v.min()))
    return i, out


def main(trying):
    from multiprocessing import get_context
    t0 = time.time(); O = np.load(f"{D}/hoodie_take.npz"); p = f"{D}/hoodie_take.npy"; Q = np.load(p); a, unit, mid = int(O["first"]), float(O["unit"]), O["mid"]; end = int(8.6 * 60) - a + 1; cut = np.linspace(0, end, 4 * 3 + 1).astype(int)
    with get_context("spawn").Pool(int(os.environ.get("CUT", 4))) as w: R = w.map(piece, list(zip(cut[:-1], cut[1:])), 1)
    i = R[0][0]; X, Y = (np.array([o[k] for r in R for o in r[1]]) for k in (0, 1)); u, v = (np.array([o[k] for r in R for o in r[1]]) for k in (2, 3)); S = (1 - KEEP) * (Y - X); w = np.hanning(13)[1:-1]; w /= w.sum(); G = np.pad(S, ((5, 5), (0, 0), (0, 0)), mode="edge"); S = sum(w[k] * G[k:k + len(S)] for k in range(11)); g = 1 - shoulder.ss(8.3, 8.6, (np.arange(end) + a) / 60); S *= g[:, None, None]; g = g == 1; u, v = u[g], v[g]; far = np.linalg.norm(S, axis=2)
    print(f"flat: {len(i)} points, moved at most {far.max(1).min() * 1e3:.1f} to {far.max() * 1e3:.1f} mm; largest change of that from one picture to the next {np.linalg.norm(np.diff(S, axis=0), axis=2).max() * 1e3:.2f} mm; deepest under the wanted distance to her body: before {u.min():.1f}, after {v.min():.1f} mm; {time.time() - t0:.0f} s")
    if trying: return
    if os.path.exists(f"{D}/flat_before.npz"): k = np.load(f"{D}/flat_before.npz"); Q[:len(k["q"]), k["i"]] = k["q"]          # also what an earlier, larger patch had moved goes back
    old = np.round((X - mid) / unit).astype(Q.dtype); np.savez(f"{D}/part_{os.getpid()}.npz", i=i, q=old); os.replace(f"{D}/part_{os.getpid()}.npz", f"{D}/flat_before.npz"); Q[:end, i] = np.round((X + S - mid) / unit).clip(-32767, 32767); np.save(f"{D}/part_{os.getpid()}.npy", Q); os.replace(f"{D}/part_{os.getpid()}.npy", p); print(f"written, {time.time() - t0:.0f} s")


if __name__ == "__main__": main("try" in sys.argv)
