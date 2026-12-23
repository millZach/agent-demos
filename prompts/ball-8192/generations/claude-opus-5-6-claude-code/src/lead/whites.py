"""whites.py <run> <picture folder> [from to step] : finds balls that a card drew wrong (white or see-through): every ball in the picture must have about its own colour at its place"""
import sys, os, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, '/root/work/ball'); import geo
run, D = sys.argv[1], sys.argv[2]; a, b, s = (int(x) for x in (sys.argv[3:6] if len(sys.argv) > 5 else (0, 3720, 1))); R = f'/root/work/ball/cache/{run}/'; C = dict(np.load(R + 'cam.npz'))
def look(f):
    p = next((f'{D}/{f:05d}.{e}' for e in ('jpg', 'png') if os.path.exists(f'{D}/{f:05d}.{e}')), None)
    if p is None: return None
    I = cv2.imread(p).astype(int); H, W = I.shape[:2]; w, x, y, z = C['rot'][f]; M = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
    B = np.load(R + f'balls/{f:05d}.npy'); P = (B[:, 8:11] - C['pos'][f]) @ M; d = -P[:, 2]; k = W * C['lens'][f] / 36; ok = (d > .05) & (B[:, 29] > .5); u = W / 2 + k * P[:, 0] / np.where(ok, d, 1); v = H / 2 - k * P[:, 1] / np.where(ok, d, 1); r = k * .006 / np.where(ok, d, 1); ok &= (u > r) & (u < W - r) & (v > r) & (v < H - r) & (r > 2.5)
    mv = np.hypot(*(((B[:, 16:19] - B[:, 0:3]) @ M)[:, :2]).T) * k / np.where(ok, d, 1); n = 0; big = []
    for i in np.flatnonzero(ok & (mv < r * .4)):
        q = max(1, int(r[i] * .5)); x0, y0 = int(u[i]), int(v[i]); c = I[y0 - q:y0 + q + 1, x0 - q:x0 + q + 1]
        if c.min() >= 252: big.append((int(i), x0, y0))
        n += 1
    return f, n, big
if __name__ == '__main__':
    with ProcessPoolExecutor(16) as ex: L = [x for x in ex.map(look, range(a, b, s), chunksize=4) if x]
    bad = [x for x in L if x[2]]; print('looked at', len(L), 'pictures;', len(bad), 'with white balls')
    for f, n, g in bad: print(f, 'balls', n, 'white', len(g), g[:4])
