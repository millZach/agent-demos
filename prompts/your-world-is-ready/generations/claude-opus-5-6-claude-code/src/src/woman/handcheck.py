"""the real hands alone against mug, table, keys and each other, for trying changes in take.py quickly.  ./W -p -m 1 -t 1 src/woman/handcheck.py"""
import sys; sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from scipy.spatial import cKDTree
from woman import take, pose, touch
D = f"{env.CACHE}/take"; B = pose.skel.BONES; rest = pose.HR.rest(); inv = {q: np.linalg.inv(rest[q]) for q in B}; hd = {}
for s in "RL": d = np.load(f"{env.CACHE}/hand/W{s}.npz"); l = np.load(f"{D}/low_hand{s}_0.160.npz"); i = l["i"]; hd[s] = (d["v"][i].astype(float), [((d["wv"][i] * (d["wi"][i] == k)).sum(1)) for k in range(len(B))], l["f"][:, ::-1] if s == "L" else l["f"], np.diag([-1., 1, 1, 1]) if s == "L" else np.eye(4), d["wi"][i][np.arange(len(i)), d["wv"][i].argmax(1)])


def nrm(v, f): q = v[f]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); N = np.stack([np.bincount(f.ravel(), np.repeat(n[:, c], 3), len(v)) for c in range(3)], 1); return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-20)
def skin(J, s):
    v, W, f, mir, _ = hd[s]; o = np.zeros_like(v); A = J["arm" + s]
    for q, w in zip(B, W):
        if q in A and w.any(): i = np.flatnonzero(w > 1e-3); M = A[q] @ mir @ inv[q]; o[i] += w[i, None] * (v[i] @ M[:3, :3].T + M[:3, 3])
    return o
def table(P): return touch.boxd(P, np.array([0, .03, .725]), np.eye(3), np.array([.70, .42, .015]))
def worst(P, d, s, n=1): i = d.argmin(); return f"{d[i] * 1e3:6.1f} {B[hd[s][4][i]]:5s} {P[i].round(3).tolist()}"
def deck(P): m = (np.abs(P[:, 0]) < .177) & (P[:, 1] > -.278) & (P[:, 1] < -.04) & (P[:, 2] > .70) & (P[:, 2] < .85); return np.where(m, touch.deck(P), 9.)
def between(PR, PL): N = nrm(PL, hd["L"][2]); d, j = cKDTree(PL).query(PR, distance_upper_bound=.012); ok = np.isfinite(d); s = np.full(len(PR), 9.); s[ok] = ((PR[ok] - PL[j[ok]]) * N[j[ok]]).sum(1); return s


if __name__ == "__main__":
    for t in (5.9, 6.0, 6.4, 6.75, 7.1, 7.3, 7.7, 8.1, 8.5): J = take.at(t); P = {s: skin(J, s) for s in "RL"}; print(f"{t:.2f}", " | ".join(f"{s} table {worst(P[s], table(P[s]), s)} deck {worst(P[s], deck(P[s]), s)}" for s in "RL"), "elbows", J["elR"].round(3).tolist(), J["elL"].round(3).tolist())
    for t in (8.86, 8.9, 8.93, 8.96, 9.0, 9.03, 9.06, 9.1, 9.2, 9.45, 9.7, 9.86, 9.9, 9.94, 9.98): J = take.at(t); P = {s: skin(J, s) for s in "RL"}; b = between(P["R"], P["L"]); print(f"{t:.2f} hands in each other", worst(P["R"], b, "R"), "points deeper than 2 mm", int((b < -.002).sum()))
    for t in (10.7, 10.75, 10.8, 10.84, 10.88, 10.92, 11.0): J = take.at(t); P = skin(J, "L"); print(f"{t:.2f} mug", worst(P, touch.mug(P), "L"))
