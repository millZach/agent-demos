"""near_flash.py <data set> [from] [to] : balls and pieces that rush past the film camera so close that they become a streak over the picture (Astra 6.3 saw one at 54.45 s in the first version). Lists everything that covers more than a tenth of the picture's height (width of the thing) or runs over more than half of the picture within one shutter time (a quarter picture each way), with the pictures in which it is in view."""
import sys, numpy as np
run = sys.argv[1]; a, b = int(sys.argv[2]) if len(sys.argv) > 2 else 3000, int(sys.argv[3]) if len(sys.argv) > 3 else 3720; C = f'/root/work/ball/cache/{run}/'; z = np.load(C + 'cam.npz'); P, Q, L = z['pos'].astype(float), z['rot'].astype(float), z['lens'].astype(float)
def M(q): q = q / np.linalg.norm(q); w, x, y, s = q; return np.array([[1 - 2 * (y * y + s * s), 2 * (x * y - s * w), 2 * (x * s + y * w)], [2 * (x * y + s * w), 1 - 2 * (x * x + s * s), 2 * (y * s - x * w)], [2 * (x * s - y * w), 2 * (y * s + x * w), 1 - 2 * (x * x + y * y)]])
hit = {}
for f in range(a, b):
    d = np.load(C + f'balls/{f:05d}.npy', mmap_mode='r'); al = np.flatnonzero(d[:, 29] > .5); R = M(Q[f]); k = L[f] / 36 * 16 / 9                                  # units: picture heights
    X = [(np.array(d[al, i * 8:i * 8 + 3], float) - P[f]) @ R for i in (0, 1, 2)]; uv = [np.c_[x[:, 0] / -x[:, 2] * k, x[:, 1] / -x[:, 2] * k] for x in X]; dep = -X[1][:, 2]; near = dep > .008; r = .006 / np.maximum(dep, .008) * k * 2; run_ = np.linalg.norm(uv[2] - uv[0], axis=1); inn = near & (np.abs(uv[1][:, 0]) < .89 + r / 2) & (np.abs(uv[1][:, 1]) < .5 + r / 2) & (X[0][:, 2] < -.004) & (X[2][:, 2] < -.004)
    for j in np.flatnonzero(inn & ((r > .10) | (run_ > .5))): hit.setdefault(int(al[j]), []).append((f, round(float(r[j]), 2), round(float(run_[j]), 2), round(float(dep[j]) * 1000), round(float(uv[1][j, 0]), 2), round(float(uv[1][j, 1]), 2)))
S = sorted(hit.items(), key=lambda v: v[1][0][0]); print(len(S), 'balls come big or fast into view between', a, 'and', b)
for i, h in S:
    big = max(h, key=lambda t: t[1] * max(t[2], .05)); print(f'ball {i:5d} pictures {h[0][0]}-{h[-1][0]} ({len(h)}) | worst {big[0]} ({big[0] / 60:.2f} s): width {big[1]:.2f}, streak {big[2]:.2f} picture heights, {big[3]} mm away, at x {big[4]} y {big[5]}')
