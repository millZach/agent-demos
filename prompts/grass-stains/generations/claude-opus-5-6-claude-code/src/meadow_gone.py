"""Where do seeds vanish? Height over the ground and distance to the camera of every seed that is in the picture in one frame and missing in the next. python src/meadow_gone.py <cache> <src of the film>"""
import sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "src"); from meadow_steps import look
import terrain
h = getattr(terrain, "height", None) or getattr(terrain, "z", None)
def one(f):
    z, d, k = look(f); y = np.load(f"{sys.argv[1]}/burst/{f + 1:04d}.npz")["id"]; g = k & ~np.isin(z["id"], y); p = z["p"][g].astype(float); return np.column_stack([p[:, 2] - h(p[:, 0], p[:, 1]), d[g], np.full(g.sum(), f), z["fly"][g]]) if g.any() else np.zeros((0, 4))
if __name__ == "__main__":
    with ProcessPoolExecutor(8) as p: R = np.concatenate(list(p.map(one, range(560, 1438), chunksize=8)))
    print(len(R), "vanish in the picture; height", np.percentile(R[:, 0], [1, 10, 50, 90, 99, 100]).round(3), "distance", np.percentile(R[:, 1], [1, 10, 50, 90]).round(1)); b = (R[:, 0] > .06) & (R[:, 1] < 12); print("above 6 cm and nearer than 12 m:", int(b.sum()), "of these flying", int(R[b, 3].sum()), "frames", np.unique(R[b, 2].astype(int) // 60 * 60, return_counts=True))
