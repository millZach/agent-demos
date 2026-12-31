"""chk19.py NEW OLD A B: brightness and colour steps of the finished pictures A-6..B+6 in both versions, and the small window round the pickup: does anything flicker that did not before"""
import sys, cv2, numpy as np
from multiprocessing import Pool
n, o, A, B = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); R = "/root/collie/raw/"; P = {int(t[0]): t for t in np.load("/root/collie/cache/trkpos.npy")}; M = {int(m[0]): m for m in np.load("/root/collie/cache/trkcurve.npy")}
def one(f):
    cv2.setNumThreads(1); r = []
    for d in (n, o):
        x = cv2.imread(R + d + "/%04d.jpg" % (f + 1)).astype(np.float32); w = [np.nan] * 3
        if f in P and f in M: t, m = P[f], M[f]; W, H = t[3] - t[1], t[4] - t[2]; cx, cy = (t[1] + t[3]) / 2 + m[1], (t[2] + t[4]) / 2 + m[2]; q = x[int(max(0, cy - .55 * H)):int(cy + .55 * H), int(max(0, cx - .6 * W)):int(cx + .6 * W)]; w = q.reshape(-1, 3).mean(0).tolist()
        r += [x.mean()] + w
    x, y = cv2.imread(R + n + "/%04d.jpg" % (f + 1)).astype(int), cv2.imread(R + o + "/%04d.jpg" % (f + 1)).astype(int); df = np.abs(x - y).max(-1); k = df > 24; ys, xs = np.nonzero(k); return [f, *r, k.mean() * 100, xs.min() if len(xs) else -1, xs.max() if len(xs) else -1, ys.min() if len(ys) else -1, ys.max() if len(ys) else -1]
with Pool(14) as p: T = np.array(p.map(one, range(A - 6, B + 7)), float)
sn, so = np.abs(np.diff(T[:, 1])), np.abs(np.diff(T[:, 5])); print("whole picture, largest step new %.2f old %.2f" % (sn.max(), so.max()))
a = np.nanmax(np.abs(np.diff(T[:, 2:5], axis=0)), 1); b = np.nanmax(np.abs(np.diff(T[:, 6:9], axis=0)), 1); d2 = lambda v: np.abs(v[2:] - 2 * v[1:-1] + v[:-2]); L, K = T[:, 2:5].mean(1), T[:, 6:9].mean(1)
print("truck window, back-and-forth of the brightness: new mean %.2f max %.2f (picture %d) | old mean %.2f max %.2f (picture %d)" % (np.nanmean(d2(L)), np.nanmax(d2(L)), T[1 + int(np.nanargmax(d2(L))), 0], np.nanmean(d2(K)), np.nanmax(d2(K)), T[1 + int(np.nanargmax(d2(K))), 0]))
print("pictures that differ outside the change:", [int(t[0]) for t in T if t[9] > 0 and not (A <= t[0] <= B)]); print("largest changed share of a picture %.2f %% (picture %d)" % (T[:, 9].max(), T[int(T[:, 9].argmax()), 0]))
for f in (812, 850, 880, 900, 915): t = T[f - A + 6]; print(int(t[0]), "changed x %d-%d y %d-%d, %.2f %%" % (t[10], t[11], t[12], t[13], t[9]))
