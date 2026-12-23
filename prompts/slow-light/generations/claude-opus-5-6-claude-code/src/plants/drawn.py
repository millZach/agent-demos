"""The height of the land exactly as it is drawn: the very triangle of the lead's meshes that lies under a place. System Python.
D = Drawn(); z = D(x, y)      -1e9 where no mesh lies. Meshes: ledge, near, far, and the rock walls with their tops. (The mesh called rest is hidden from the camera and does not count.)"""
import pathlib
import numpy as np
from scipy.spatial import cKDTree
ROOT = pathlib.Path(__file__).resolve().parent.parent
def _cells(R, C): i = np.arange(R * C, dtype="i4").reshape(R, C); return np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
class Drawn:
    def __init__(s, px="1"):
        s.parts = []
        for w in ("ledge", "near", "far"): z = np.load(ROOT / "tex" / f"mesh_{w}_{px}.npz"); co = z["co"]; s.add(w, co.reshape(-1, 3), z["quad"].astype("i4") if "quad" in z.files else _cells(*co.shape[:2]))
        z = np.load(ROOT / "tex" / f"mesh_walls_{px}.npz"); V, Q, n = [], [], 0
        for k in z.files:
            if k.startswith(("co", "lid")) and z[k].ndim == 3: c = z[k]; V.append(c.reshape(-1, 3)); Q.append(_cells(*c.shape[:2]) + n); n += c.shape[0] * c.shape[1]
        s.add("walls", np.concatenate(V), np.concatenate(Q))
    def add(s, name, V, Q):
        good = np.isfinite(V).all(1); Q = Q[good[Q].all(1)]; o = np.argsort(Q.ravel(), kind="stable"); owner = (o // 4).astype("i4"); count = np.bincount(Q.ravel(), minlength=len(V)); start = np.concatenate([[0], np.cumsum(count)]); use = np.flatnonzero(count); s.parts.append((name, V, Q, owner, start, use, cKDTree(V[use, :2], balanced_tree=False, compact_nodes=False)))
    def __call__(s, x, y, which=False):
        q = np.stack([np.asarray(x, float), np.asarray(y, float)], 1); top = np.full(len(q), -1e9); who = np.full(len(q), -1); step = 4000
        for p, (name, V, Q, owner, start, use, tree) in enumerate(s.parts):
            for a in range(0, len(q), step):
                b = q[a:a + step]; d, j = tree.query(b, k=14); far = d[:, 0] > .3 + .02 * np.hypot(b[:, 0], b[:, 1]); v = use[j]; c = start[v][..., None] + np.arange(4); ok = c < start[v + 1][..., None]; f = owner[np.minimum(c, len(owner) - 1)].reshape(len(b), -1); ok = ok.reshape(len(b), -1) & ~far[:, None]; best = np.full(len(b), -1e9)
                for t in ((0, 1, 2), (0, 2, 3)):
                    A, B, C = (V[Q[f][..., i]] for i in t); u, w, e = B[..., :2] - A[..., :2], C[..., :2] - A[..., :2], b[:, None] - A[..., :2]; D = u[..., 0] * w[..., 1] - u[..., 1] * w[..., 0]; D = np.where(np.abs(D) < 1e-12, np.nan, D); g = (e[..., 0] * w[..., 1] - e[..., 1] * w[..., 0]) / D; h = (u[..., 0] * e[..., 1] - u[..., 1] * e[..., 0]) / D; hit = ok & (g >= -1e-6) & (h >= -1e-6) & (g + h <= 1 + 1e-6); z = np.where(hit, A[..., 2] + np.nan_to_num(g) * (B[..., 2] - A[..., 2]) + np.nan_to_num(h) * (C[..., 2] - A[..., 2]), -1e9); best = np.maximum(best, z.max(1))
                m = best > top[a:a + step]; top[a:a + step] = np.where(m, best, top[a:a + step]); who[a:a + step] = np.where(m, p, who[a:a + step])
        return (top, np.array([n[0] for n in s.parts] + ["none"])[who]) if which else top
