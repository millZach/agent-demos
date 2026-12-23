"""Looks for steps in the seeds, on the processor: python src/meadow_steps.py <cache> first last. For every frame: seeds in the picture, the area they cover, how fast they move, and how many appear or vanish in view."""
import numpy as np, sys
from concurrent.futures import ProcessPoolExecutor
C, a, b = sys.argv[1], *map(int, (sys.argv[2:4] + [560, 1438])[:2]); cam = np.load(C + "/camera.npz"); cam = {k: cam[k] for k in ("pos", "R")}   # read whole: the workers must not share the open file
def look(f, F=None):
    F = f if F is None else F; z = np.load(f"{C}/burst/{f:04d}.npz"); q = (z["p"] - cam["pos"][F]) @ cam["R"][F]; d = -q[:, 2]; k = (d > .3) & (np.abs(q[:, 0]) < d * 18 / 26) & (np.abs(q[:, 1]) < d * 10.125 / 26); return z, d, k
def one(f):
    z, d, k = look(f); y, e, l = look(f + 1); i, m, n = np.intersect1d(z["id"], y["id"], return_indices=True); v = np.linalg.norm(y["p"][n] - z["p"][m], axis=1) * 30; j = k[m] & z["fly"][m]
    gone = np.setdiff1d(z["id"][k], y["id"]).size; new = np.setdiff1d(y["id"][l], z["id"]).size; near = k & (d < 25) & z["fly"]
    return f, int((k & z["fly"]).sum()), float(np.minimum(3000 / d[near] ** 2, 400).sum()), float(v[j].mean()) if j.any() else 0, float(np.percentile(v[j], 99)) if j.any() else 0, gone, new, float(np.linalg.norm(y["a"][n].astype(float) - z["a"][m], axis=1)[j].max()) if j.any() else 0
if __name__ == "__main__":
    with ProcessPoolExecutor(8) as p: R = np.array(list(p.map(one, range(a, b), chunksize=8)))
    print("frame  in view   cover   speed  99%   gone new  most turn"); [print("%5d %7d %8.0f %6.2f %6.2f %4d %4d %6.2f" % tuple(r)) for r in R[::30]]
    for n, c in (("in view", 1), ("cover", 2), ("speed", 3)):
        x = R[:, c]; s = np.abs(np.diff(x, 2)) / (np.convolve(x, np.ones(9) / 9, "same")[1:-1] + .02 * x.max()); i = np.argsort(-s)[:6]; print("sharpest changes in", n, [(int(R[j + 1, 0]), round(float(s[j]), 3)) for j in i])
    print("vanished in view", int(R[:, 5].sum()), "most", [(int(R[j, 0]), int(R[j, 5])) for j in np.argsort(-R[:, 5])[:5]], "appeared in view", int(R[:, 6].sum()), [(int(R[j, 0]), int(R[j, 6])) for j in np.argsort(-R[:, 6])[:5]])
