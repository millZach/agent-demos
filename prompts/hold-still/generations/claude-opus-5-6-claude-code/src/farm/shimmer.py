"""shimmer.py   (farm, in lead/) do even and odd pictures, drawn by different programs, alternate in light? The manager's test (kit/shimmer), on out/fnf, over complete stretches. 576 fields; per half second: fields that surely alternate / largest amount in levels of 255 @ field | the same test with period 4 as control. More than 3 fields or .6 levels wants a look."""
import cv2, os, numpy as np
from multiprocessing.pool import ThreadPool as T
cv2.setNumThreads(1); N = 2892
def one(n):
    q = cv2.imread(f"out/fnf/{n:06d}.jpg", cv2.IMREAD_REDUCED_GRAYSCALE_8) if os.path.exists(f"out/fnf/{n:06d}.jpg") else None
    return None if q is None else q.astype(np.float32).reshape(18, 10, 32, 10).mean((1, 3))
A = T(24).map(one, range(N)); bad = []; m = 0
for i in range(0, N - 29, 30):
    if any(A[k] is None for k in range(max(i - 2, 0), min(i + 32, N))): continue
    m += 1; lo = max(i, 2); hi = min(i + 30, N - 2); b = lambda o: np.stack([A[k + o] for k in range(lo, hi)]); d = (b(-2) - 4 * b(-1) + 6 * b(0) - 4 * b(1) + b(2)) / 16; k = np.arange(lo, hi)
    def test(sign):
        x = d * sign[:, None, None]; mu = x.mean(0); ok = (np.abs(mu) / (x.std(0) / np.sqrt(len(x)) + 1e-3) > 8) & (np.abs(mu) > .1); p = np.unravel_index(np.where(ok, np.abs(mu), 0).argmax(), mu.shape); return int(ok.sum()), float(np.abs(mu)[ok].max()) if ok.any() else 0., p
    c, a, p = test((-1.) ** k); c4, _, _ = test(np.array([1., 1., -1., -1.])[k % 4]); print(f"{i / 60:5.1f} s: {c:3d} / {a:.2f} @ row {p[0]} column {p[1]} | {c4}{'   <--' if c > 3 or a > .6 else ''}"); bad += [i] if c > 3 or a > .6 else []
print(m, "half seconds tested,", len(bad), "to look at:", [b / 60 for b in bad])
