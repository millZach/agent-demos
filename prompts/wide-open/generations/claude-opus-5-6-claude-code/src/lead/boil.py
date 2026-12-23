"""boil.py FOLDER EXT A B STEP x,y,w,h     Does a patch of the picture move, or does it boil? For every step the best shift by phase correlation, how well the patch then fits its neighbour (1 = same pattern, 0 = nothing in common), and how strong the pattern is (of 255). x,y,w,h are fractions of the picture."""
import sys, os, cv2, numpy as np
d, e, a, b, st = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); X, Y, W, H = map(float, sys.argv[6].split(","))
def get(f):
    p = f"{d}/{f:04d}.{e}"
    if not os.path.exists(p): return None
    m = cv2.imread(p); h, w = m.shape[:2]; k = 1280 / w; m = cv2.cvtColor(m, cv2.COLOR_BGR2GRAY).astype(np.float32)[int(Y * h):int((Y + H) * h), int(X * w):int((X + W) * w)]; m = cv2.resize(m, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else m
    return cv2.GaussianBlur(m, (0, 0), 1.2) - cv2.GaussianBlur(m, (0, 0), 14)
P = {f: get(f) for f in range(a, b + 1, st)}; R = []
for f in range(a, b + 1 - st, st):
    p, q = P[f], P[f + st]
    if p is None or q is None: continue
    n = np.outer(np.hanning(p.shape[0]), np.hanning(p.shape[1])).astype(np.float32); (dx, dy), _ = cv2.phaseCorrelate(p, q, n); c0 = float((p * q * n).sum() / np.sqrt((p * p * n).sum() * (q * q * n).sum())); best = (c0, 0, 0)
    r = cv2.matchTemplate(q, p[24:-24, 24:-24], cv2.TM_CCOEFF_NORMED); _, v, _, at = cv2.minMaxLoc(r); R.append((f, c0, v, at[0] - 24, at[1] - 24, p.std())); print(f"{f:5d} to {f + st:5d}: same place {c0:5.2f}, best fit {v:5.2f} at shift {at[0] - 24:4d}, {at[1] - 24:4d}, strength {p.std():4.1f}")
R = np.array(R); print("middle: same place %.2f, best fit %.2f, strength %.1f" % tuple(np.median(R[:, i]) for i in (1, 2, 5)))
