"""Which place in the body decides at what moment a point is seen.
Slow light shows every point at its own moment (api.moments). Taken point by point, the near and the far side of a swinging thigh would be some 10 ms apart, and at 10 m/s against the body that shears the leg by up to 10 cm: its inside comes out.
So every slice across a limb shares one moment, that of the point on the limb's middle line. The trunk keeps its own: there nothing moves fast against its neighbours. Then all of it is averaged over sigma metres, so that a thigh and the flank beside it are seen at nearly the same moment.
when(z) -> A, mean for every point of runner/cache/wrap.npz. dress.py works them out, build.py stores them, api.image() uses them."""
import pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import gait
def _lbs(R, J, W, M): B = np.einsum("nk,nkij->nij", W, M[J][:, :, :3]); return np.einsum("nij,nj->ni", B[:, :, :3], R) + B[:, :, 3]
def spread(R, X, sigma, cell=.022):
    """X averaged over everything within about sigma in the standing body: parts that touch then share nearly the same moment."""
    from scipy.spatial import cKDTree
    k = np.floor(R / cell).astype(np.int64); _, i, c = np.unique(k[:, 0] * 10 ** 8 + k[:, 1] * 10 ** 4 + k[:, 2], return_inverse=True, return_counts=True); i = i.ravel(); mean = lambda v: np.stack([np.bincount(i, v[:, q]) for q in range(3)], 1) / c[:, None]; P, V = mean(R), mean(X); B = np.empty_like(V)
    for a in range(0, len(P), 1500): d2 = ((P[a:a + 1500, None] - P[None]) ** 2).sum(-1); w = np.exp(-d2 / (2 * sigma ** 2)); B[a:a + 1500] = w @ V / w.sum(1, keepdims=True)
    d, j = cKDTree(P).query(R, 6); w = 1 / (d + .004) ** 2; w /= w.sum(1, keepdims=True); return np.einsum("nk,nkj->nj", w, B[j])
def near_legs(z, sigma=.075):
    """How much the flesh at every point follows each of the four legs (N, 4): all of it on the leg, less on flank, rump and shoulder beside it."""
    bones = [str(b) for b in z["bones"]]; R, J, W = z["R"].astype(float), z["J"].astype(int), z["W"].astype(float); ns = int(z["parts"][0][1]); w = np.stack([(np.isin(J[:ns], [bones.index(b + k) for b in ("up", "lo", "mt", "to", "tp")]) * W[:ns]).sum(1) for k in gait.FEET], 1); o = np.zeros((len(R), 4), np.float32); m = lambda v: v * v * (3 - 2 * v)
    for a in (0, 2): q = np.concatenate([w[:, a:a + 2], np.zeros((ns, 1))], 1); o[:ns, a:a + 2] = np.maximum(m(np.clip(spread(R[:ns], q, sigma)[:, :2] * 2.4, 0, 1)), m(np.clip(w[:, a:a + 2] * 1.6, 0, 1)))
    return o / np.maximum(o.sum(1, keepdims=True), 1)
def when(z, n=26, sigma=.12):
    """(A, mean): for every point the middle of its slice in the standing body, and where that middle is on average over the stride."""
    from scipy.sparse import coo_matrix
    bones = [str(b) for b in z["bones"]]; R, J, W = z["R"].astype(float), z["J"].astype(int), z["W"].astype(float); parts = {str(k): tuple(int(q) for q in v) for k, v in zip(z["part_names"], z["parts"])}; ns = parts["skin"][1]; S = gait.standing(); on = {k: np.isin(J[:ns], [bones.index(b + k) for b in ("up", "lo", "mt", "to", "tp")]) * W[:ns] for k in gait.LEGS}; leg = np.stack([on[k].sum(1) for k in gait.LEGS], 1); A = R.copy()
    for k in ("eyeR", "eyeL"): q = slice(*parts[k]); A[q] = R[q].mean(0)
    axis = A.copy()
    for i, k in enumerate(gait.LEGS):
        s = np.flatnonzero(leg[:, i] > .02); H, K, An = (np.asarray(q, float) for q in S["J"][k][:3]); foot = s[(on[k][s] * np.isin(J[s], [bones.index("to" + k), bones.index("tp" + k)])).sum(1) > .9]; C = R[foot].mean(0); L = np.array([H, K, An, C]); d, p = [], []
        for a, b in zip(L[:-1], L[1:]): t = np.clip(((R[s] - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None]; q = a + (b - a) * t; p.append(q); d.append(np.linalg.norm(R[s] - q, axis=1))
        d = np.stack(d, 1); w = np.exp(-(d - d.min(1, keepdims=True)) / .015); w /= w.sum(1, keepdims=True); axis[s] = np.einsum("ns,snj->nj", w, np.stack(p)); axis[foot] = C                       # the middle of the limb beside every point; a foot is one piece
    w = np.clip(leg.max(1) * 1.15 - .08, 0, 1)[:, None]; w = w * w * (3 - 2 * w); A[:ns] = A[:ns] * (1 - w) + axis[:ns] * w
    F = z["F"]; F = F[(F < ns).all(1)]; e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e = np.concatenate([e, e[:, ::-1]]); G = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(ns, ns)).tocsr(); G.data[:] = 1; G = G.multiply(1 / np.maximum(np.asarray(G.sum(1)), 1)).tocsr(); free = (w[:ns, 0] > .003)[:, None] * 1.0; X = A[:ns]
    for _ in range(30): X = X + .6 * free * (G @ X - X)
    if sigma > 0:
        low = np.clip((np.isin(J[:ns], [bones.index(b + k) for b in ("lo", "mt", "to", "tp") for k in gait.LEGS]) * W[:ns]).sum(1) * 1.6, 0, 1)[:, None]; change = (spread(R[:ns], X, sigma) - X) * (1 - low)
        for _ in range(12): change = change + .6 * (G @ change - change)
        X = X + change
    A[:ns] = X
    N = np.linalg.inv(np.stack([S["M"][b] for b in bones])); mean = np.mean([_lbs(A, J, W, np.stack([gait.moment(q * gait.T / n)["M"][b] for b in bones]) @ N) for q in range(n)], 0); return A.astype(np.float32), mean.astype(np.float32)
if __name__ == "__main__":
    z = np.load(HERE / "cache/wrap.npz"); A, m = when(z); print("slices: middle of a slice lies up to %.1f cm from its points, typical %.1f" % (np.linalg.norm(A - z["R"], axis=1).max() * 100, np.median(np.linalg.norm(A - z["R"], axis=1)) * 100))
