"""Fill a texture-sized map with triangle index and barycentrics, so paint can work per texel in 3D."""
import numpy as np, pickle
W = '/path/to/gecko/work'
def load():
    D = pickle.load(open(f'{W}/retopo.pkl', 'rb')); uv = np.load(f'{W}/uv.npz')['uv'].astype(float); ISL = pickle.load(open(f'{W}/isl.pkl', 'rb')); T, L, FI = [], [], []; o = 0
    for k, f in enumerate(D['F']):
        for i in range(1, len(f) - 1): T.append((f[0], f[i], f[i + 1])); L.append((o, o + i, o + i + 1)); FI.append(k)
        o += len(f)
    return D, uv, ISL, np.array(T), np.array(L), np.array(FI)
def raster(S, uv, L):
    tri = -np.ones((S, S), np.int32); bc = np.zeros((S, S, 3), np.float32); hits = np.zeros((S, S), np.uint8)
    for t, l in enumerate(L):
        q = uv[l] * S - .5; lo = np.maximum(np.floor(q.min(0)).astype(int), 0); hi = np.minimum(np.ceil(q.max(0)).astype(int), S - 1)
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); e0, e1 = q[1] - q[0], q[2] - q[0]; d = e0[0] * e1[1] - e0[1] * e1[0]
        if abs(d) < 1e-12: continue
        px, py = x - q[0, 0], y - q[0, 1]; b = (px * e1[1] - py * e1[0]) / d; c = (e0[0] * py - e0[1] * px) / d; a = 1 - b - c; m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
        hits[y[m], x[m]] += ((a > .02) & (b > .02) & (c > .02))[m]; tri[y[m], x[m]] = t; bc[y[m], x[m]] = np.stack([a, b, c], -1)[m]
    return tri, bc, hits                         # row 0 = v 0 (bottom of the image)
if __name__ == '__main__':
    D, uv, ISL, T, L, FI = load(); tri, bc, hits = raster(1024, uv, L); print('covered', (tri >= 0).mean().round(3), 'overlapping texels', int((hits > 1).sum()))
    if (hits > 1).any():
        from collections import Counter; print(Counter(ISL[FI[t]] for t in tri[hits > 1]))
