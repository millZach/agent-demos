"""Flicker in a moving picture: every frame against the average of the frames around it, after shifting both along with the movement. python tools/shimmer.py <folder> [first] [last]
Only soft brightness changes count (what the eye sees as flicker). Real flicker goes up and down again in one frame, over a whole area; edges that appear or disappear also count a little, so compare the seconds with each other."""
import sys, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
D = sys.argv[1]; a, b = (int(v) for v in (sys.argv[2:4] if len(sys.argv) > 3 else (1, 1798))); W, H = 270, 480; cv2.setNumThreads(1)
def load(i): return cv2.resize(cv2.imread(f'{D}/f{i % 1800:04d}.png', 0), (W, H), interpolation=cv2.INTER_AREA)
def part(r):
    F = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); X, Y = np.meshgrid(np.arange(W, dtype='f4'), np.arange(H, dtype='f4')); out = []; p, c = load(r[0] - 1), load(r[0])
    for i in r:
        n = load(i + 1); w = [cv2.remap(q, X + f[..., 0], Y + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype('f4') for q in (p, n) for f in [F.calc(c, q, None)]]; c4 = c.astype('f4'); d0, d1 = c4 - w[0], c4 - w[1]
        h = cv2.GaussianBlur(np.where(d0 * d1 > 0, np.where(np.abs(d0) < np.abs(d1), d0, d1), 0), (0, 0), W / 60)[8:-8, 8:-8]; out.append((i, float(np.sqrt((h ** 2).mean())), float(np.abs(h).max()), float(h.mean()))); p, c = c, n
    return out
if __name__ == '__main__':
    R = np.arange(a, b + 1)
    with ProcessPoolExecutor(12) as ex: Q = np.array(sum(ex.map(part, [list(r) for r in np.array_split(R, max(1, len(R) // 30)) if len(r)]), []))
    s = Q[:, 0] // 60; print('soft flicker each second:', ' '.join(f'{Q[s == k, 1].mean():.2f}' for k in np.unique(s))); print('strongest frames (time s: whole picture, worst spot):', '  '.join(f'{q[0] / 60:.2f}: {q[1]:.2f}, {q[2]:.1f}' for q in Q[np.argsort(-Q[:, 1])[:12]]))
