"""The waistband of the trousers came through the shirt when he sits (frames 3800 to 4270). Two steps on the finished bake:
1. trousers that lie deep under the shirt go away (nobody ever sees them), 2. what is left near the hem goes at least 9 mm under the shirt.
Called at the end of sleeve.py; by hand:   py/bin/python face/waist.py      out/face/man_late.npz -> itself, about 15 s. The one before stays as man_late_1930.npz"""
import os, sys, time
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/face"]
import numpy as np
from scipy.spatial import cKDTree

UP, GAP = .950, .009                                # rest height from which trousers are always under the shirt (its hem is at .88), and how far under it the rest has to be


def normals(v, f):
    n = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]]); N = np.zeros_like(v)
    for i in range(4):
        np.add.at(N, f[:, i], n)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def tuck(D):
    F, R, X = D["trousers_f"], D["trousers_r"], D["trousers_x"].astype(np.float32) * 1e-4; keep = (R[F][:, :, 2] < UP).any(1); used = np.unique(F[keep]); new = -np.ones(len(R), int); new[used] = np.arange(len(used)); F, R, X = new[F[keep]].astype(np.int32), R[used], X[:, used]
    S, sf = D["shirt_x"].astype(np.float32) * 1e-4, D["shirt_f"]; N = normals(S[0], sf); sg = np.sign(((S[0] - S[0].mean(0)) * N).sum(1).mean()); top = np.flatnonzero(R[:, 2] > .80); most = 0; push = np.zeros((len(X), len(top), 3), np.float32)
    for j in range(len(X)):
        N = normals(S[j], sf) * sg; d, i = cKDTree(S[j]).query(X[j, top], k=4, workers=4); w = 1 / (d + 1e-3) ** 2; w /= w.sum(1, keepdims=True); q = X[j, top] - (S[j][i] * w[..., None]).sum(1); n = (N[i] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        h = (q * n).sum(1); side = np.sqrt(np.maximum((q ** 2).sum(1) - h ** 2, 0)); k = np.clip((.022 - side) / .010, 0, 1) * (h < .045); m = np.maximum(0, h + GAP) * k; most = max(most, float(m.max())); push[j] = -m[:, None] * n
    g = push.copy(); g[1:-1] = .5 * push[1:-1] + .25 * (push[:-2] + push[2:]); X[:, top] += g                # calm in time
    print(f"waist: {len(used)} of {len(D['trousers_r'])} points stay, pushed in by up to {most * 1000:.0f} mm", flush=True); D["trousers_f"], D["trousers_r"], D["trousers_x"] = F, R, np.clip(np.round(X * 1e4), -32767, 32767).astype(np.int16); return D


if __name__ == "__main__":
    import shutil
    t0 = time.time(); p = f"{HERE}/out/face/man_late.npz"; old = f"{HERE}/out/face/man_late_1930.npz"
    if not os.path.exists(old):
        shutil.copy2(p, old)
    d = np.load(old); D = tuck({k: d[k] for k in d.files}); t = f"{HERE}/out/face/.man_late.npz"; np.savez(t, **D); os.replace(t, p if "go" in sys.argv else f"{HERE}/out/face/man_late_try.npz"); print(f"{time.time() - t0:.0f} s")
