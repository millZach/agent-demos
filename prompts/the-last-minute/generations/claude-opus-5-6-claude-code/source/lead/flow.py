"""py/bin/python lead/flow.py <folder> <fps> : how the picture moves from frame to frame. A smooth camera gives a smooth curve; a jump or a jerk gives a spike.
For every pair of frames: middle speed of the picture (screen widths a second) and how well the one frame, moved along, matches the next. Prints a curve and the places that stand out"""
import sys, os, glob, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor as TP
cv2.setNumThreads(1); d, fps = sys.argv[1], float(sys.argv[2]); F = sorted(glob.glob(d + '/*.jpg')); N = [int(os.path.basename(f)[:5]) for f in F]
def rd(f): return cv2.resize(cv2.imread(f, 0), (320, 180), interpolation=cv2.INTER_AREA)
with TP(8) as P: I = list(P.map(rd, F))
def one(i):
    if N[i + 1] != N[i] + 1: return None
    D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); f = D.calc(I[i], I[i + 1], None); y, x = np.mgrid[0:180, 0:320].astype(np.float32); w = cv2.remap(I[i + 1], x + f[..., 0], y + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return np.median(f[..., 0]) * fps / 320, np.median(f[..., 1]) * fps / 320, np.median(np.hypot(f[..., 0], f[..., 1])) * fps / 320, np.abs(w.astype(float) - I[i]).mean(), I[i].mean()
with TP(8) as P: R = list(P.map(one, range(len(F) - 1)))
T = np.array([n / fps for n in N[:-1]]); ok = np.array([r is not None for r in R]); A = np.array([r or (np.nan,) * 5 for r in R]); s = A[:, 2]
print('speed of the picture, widths a second, every quarter second:'); q = max(1, round(fps / 4)); print(' '.join(f'{T[i]:.2f}:{np.nanmedian(s[i:i + q]):.2f}' for i in range(0, len(s) - q, q) if ok[i:i + q].any()))
bad = []
for i in range(3, len(s) - 3):
    if not ok[i - 3:i + 4].all(): continue
    k = np.r_[A[i - 3:i, :2], A[i + 1:i + 4, :2]]; j = np.hypot(*(A[i, :2] - k.mean(0))); m = np.median(np.r_[A[i - 3:i, 3], A[i + 1:i + 4, 3]]); b = abs(A[i, 4] - np.r_[A[i - 3:i, 4], A[i + 1:i + 4, 4]].mean())
    if j > .25 + .35 * s[i - 3:i + 4].max() or A[i, 3] > 3.0 * m + 5 or b > 6: bad.append((T[i], j, A[i, 3], m, b))
print(f'{len(bad)} places stand out (time: jump in widths/s, mismatch against its neighbours, change of brightness)'); print('  '.join(f'{t:.2f}: {j:.2f}, {a:.0f}/{m:.0f}, {b:.0f}' for t, j, a, m, b in bad[:60]))
