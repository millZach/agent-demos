"""What comes through the shirt in the late scene: points of the trousers and the skin against the shirt.   py/bin/python face/_through.py [margin mm]"""
import sys, numpy as np
from scipy.spatial import cKDTree
D = np.load([a for a in sys.argv[1:] if a.endswith("npz")][0] if any(a.endswith("npz") for a in sys.argv) else "out/face/man_late.npz"); T = D["T"]; mm = 0.
sys.path[:0] = ['/root/work/wideopen/face']
from man import MAN
J = MAN.J
def normals(v, f):
    n = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]]); N = np.zeros_like(v)
    for i in range(4): np.add.at(N, f[:, i], n)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
Xs = {n: D[n + "_x"] for n in ("shirt", "trousers", "armR", "armL", "handR", "handL")}; sf = D["shirt_f"]; r = D["trousers_r"]; sr = D["shirt_r"]
print("shirt rest z %.3f to %.3f, trousers rest z %.3f to %.3f" % (sr[:, 2].min(), sr[:, 2].max(), r[:, 2].min(), r[:, 2].max()))
sg = None; ever = {n: np.zeros(Xs[n].shape[1], bool) for n in Xs}; under = np.ones(len(r), bool); cov = np.zeros(len(r)); K = 0
for t in list(np.arange(57.5, 64., .5)) + list(np.arange(64., 71.2, .4)):
    j = int(np.argmin(np.abs(T - t))); S = Xs["shirt"][j] * 1e-4; N = normals(S, sf); 
    if sg is None: c = S.mean(0); sg = np.sign(((S - c) * N).sum(1).mean()) or 1
    N = N * sg; tr = cKDTree(S); line = f"{T[j]:.2f}"; K += 1
    for n in Xs:
        if n == "shirt": continue
        P = Xs[n][j] * 1e-4; d, i = tr.query(P, workers=4); q = P - S[i]; h = (q * N[i]).sum(1); side = np.sqrt(np.maximum(d ** 2 - h ** 2, 0)); near = side < .011
        out = near & (h > -mm / 1000) & (h < .03); ever[n] |= out
        if n == "trousers":
            cov += near & (h < 0); line += f" | trousers out {out.sum():4d}" + (f" rest z {r[out, 2].min():.2f}..{r[out, 2].max():.2f}, world {P[out].mean(0).round(2)}" if out.any() else "")
        elif t > 63.2 and n[:3] == "arm":
            a, b = [{"R": A, "L": B}[n[3]] for A, B in ((J["armR"], J["armL"]), (J["handR"], J["handL"]))]; e = (b - a) / np.linalg.norm(b - a); s = (D[n + "_r"] - a) @ e; o = out & (s > .15); line += f" | {n} below the sleeve {o.sum()}" + (f" at {s[o].min():.2f}..{s[o].max():.2f}" if o.any() else "")
    print(line)
for lo in np.arange(.70, 1.12, .03):
    m = (r[:, 2] >= lo) & (r[:, 2] < lo + .03); print(f"trousers rest z {lo:.2f}: {m.sum():4d} points, ever through {ever['trousers'][m].sum():4d}, covered in {cov[m].mean() / K if m.any() else 0:.2f} of the frames")
