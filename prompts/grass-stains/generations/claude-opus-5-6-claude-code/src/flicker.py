"""Finds flicker and popping between neighbouring pictures. python src/flicker.py <dir> <from> <to> <out.jpg>
Follows the movement (optical flow) and shows what is left: a middle picture that differs from both neighbours. Prints the level per picture, saves the worst places as crops of three neighbours in a row."""
import sys, os, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
d, a, b, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; cv2.setNumThreads(2)
def one(f):
    I = [cv2.imread(f"{d}/{k:04d}.png") for k in (f - 1, f, f + 1)]
    if any(i is None for i in I): return None
    G = [cv2.cvtColor(i, cv2.COLOR_BGR2GRAY) for i in I]; h, w = G[1].shape; o = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); yy, xx = np.mgrid[0:h, 0:w].astype("f4"); W = []
    for k in (0, 2): F = o.calc(G[1], G[k], None); W.append(cv2.remap(G[k], xx + F[..., 0], yy + F[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype("f4"))
    m = G[1].astype("f4"); lo, hi = np.minimum(*W), np.maximum(*W); r = np.maximum(np.maximum(lo - m, m - hi), 0); s = cv2.blur(r, (48, 48)); s[:40] = s[-40:] = 0; s[:, :40] = s[:, -40:] = 0; y, x = np.unravel_index(s.argmax(), s.shape)
    return f, float(r.mean()), float(np.percentile(s, 99.5)), float(s.max()), int(x), int(y), abs(float(G[2].mean()) - float(G[0].mean()))
if __name__ == "__main__":
    with ProcessPoolExecutor(8) as ex: R = [q for q in ex.map(one, range(a + 1, b - 1)) if q]
    v = np.array([q[1] for q in R]); print(f"{len(R)} pictures, left over on average {v.mean():.2f} of 255 (from {v.min():.2f} to {v.max():.2f}); brightness step at most {max(q[6] for q in R) / 2:.2f}")
    worst = sorted(R, key=lambda q: -q[3])[:5]; rows = []
    for f, m, p, s, x, y, _ in worst:
        print(f"picture {f}: place {x},{y} level {s:.1f}"); q = []
        for k in (f - 1, f, f + 1): i = cv2.imread(f"{d}/{k:04d}.png"); h, w = i.shape[:2]; x0, y0 = min(max(x - 120, 0), w - 240), min(max(y - 80, 0), h - 160); c = cv2.resize(i[y0:y0 + 160, x0:x0 + 240], (480, 320), interpolation=cv2.INTER_CUBIC); cv2.putText(c, str(k), (8, 22), 0, .7, (255, 255, 255), 2); q.append(c)
        rows.append(np.hstack(q))
    cv2.imwrite(out, np.vstack(rows), [1, 86])
