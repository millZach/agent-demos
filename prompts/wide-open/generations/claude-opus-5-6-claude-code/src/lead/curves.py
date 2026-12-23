"""Picture curves of a finished version, one line per film frame. On the farm:
  nice -n 10 py/bin/python lead/curves.py out/rough1_done out/curves_rough1.csv [first last]        STEP=2 in front: only every second picture is there
light, colour: mean brightness and saturation (0 to 1). step: how much differs from the next frame (mean, 0 to 255). odd: step against the middle of its eight neighbours (1 = even; a stutter is far above or below, or alternates).
glide, rush: movement of the picture in picture widths a second (median, fastest tenth). dx, dy, zoom, turn: the movement as one shift, growth (per second) and rotation (degrees a second). kick: how far this frame's shift and growth
jump out of the line of their neighbours, in widths a second. new: how much is different .3 s later (0 same, 1 nothing in common). Then prints the places that stand out."""
import csv, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src')); import film
import cv2
import numpy as np
from multiprocessing import Pool
d, out = sys.argv[1], sys.argv[2]; a, b = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, film.LAST); W, H = 320, 180; S = int(os.environ.get('STEP', 1)); a = -(-a // S) * S
name = lambda f: f"{d}/{f:04d}.jpg"
_c = {}


def load(f):
    if f not in _c:
        if len(_c) > 40: _c.clear()
        g = cv2.imread(name(f)); _c[f] = None if g is None else cv2.resize(g, (W, H), interpolation=cv2.INTER_AREA)
    return _c[f]


def one(f):
    cv2.setNumThreads(1); x, y, z = load(f), load(f + S), load(f + 18); r = [np.nan] * 11
    if x is None: return r
    hsv = cv2.cvtColor(x, cv2.COLOR_BGR2HSV); r[0], r[1] = cv2.cvtColor(x, 6).mean() / 255, hsv[..., 1].mean() / 255
    if y is not None:
        X, Y = cv2.cvtColor(x, 6), cv2.cvtColor(y, 6); r[2] = float(np.abs(cv2.GaussianBlur(x, (0, 0), 1).astype(np.float32) - cv2.GaussianBlur(y, (0, 0), 1)).mean())
        fl = cv2.calcOpticalFlowFarneback(X, Y, None, .5, 4, 21, 3, 7, 1.5, 0); ed = cv2.magnitude(cv2.Sobel(X, cv2.CV_32F, 1, 0), cv2.Sobel(X, cv2.CV_32F, 0, 1)); m = ed > max(12, np.percentile(ed, 50)); m = m if m.sum() > 400 else np.ones_like(m)
        v = fl[m]; s = np.hypot(v[:, 0], v[:, 1]) / W * 60 / S; r[3], r[4] = np.median(s), np.percentile(s, 90)
        yy, xx = np.nonzero(m); px, py = (xx - W / 2) / W, (yy - H / 2) / W; u, w = v[:, 0] / W * 60 / S, v[:, 1] / W * 60 / S; k = np.ones(len(u), bool)
        for _ in range(4):                                           # shift, growth, turn: least squares, twice without the places that do not follow
            n = k.sum(); A = np.zeros((2 * n, 4)); A[:n, 0] = 1; A[n:, 1] = 1; A[:n, 2], A[n:, 2] = px[k], py[k]; A[:n, 3], A[n:, 3] = -py[k], px[k]; q = np.linalg.lstsq(A, np.r_[u[k], w[k]], rcond=None)[0]
            e = np.hypot(q[0] + q[2] * px - q[3] * py - u, q[1] + q[2] * py + q[3] * px - w); k = e <= np.percentile(e, 65)
        r[5:9] = q[0], q[1], q[2], np.degrees(q[3])
    if z is not None:
        p, q = (cv2.GaussianBlur(i, (0, 0), 3).astype(np.float32) for i in (x, z)); p -= p.mean((0, 1)); q -= q.mean((0, 1)); r[9] = 1 - float((p * q).sum() / (np.sqrt((p * p).sum() * (q * q).sum()) + 1e-6))
    return r


if __name__ == "__main__":
    F = list(range(a, b + 1, S))
    with Pool(14) as pool: t = np.array(pool.map(one, F, chunksize=24), float)
    n = len(F); st = t[:, 2]; odd = np.full(n, np.nan); kick = np.full(n, np.nan)
    for i in range(4, n - 5):
        near = np.r_[st[i - 4:i], st[i + 1:i + 5]]; odd[i] = st[i] / max(.25, np.median(near)); v = t[:, [5, 6, 7]] * [1, 1, .35]; kick[i] = np.hypot(*(v[i] - (v[i - 2] + v[i - 1] + v[i + 1] + v[i + 2]) / 4)[:2]) + abs((v[i] - (v[i - 2] + v[i - 1] + v[i + 1] + v[i + 2]) / 4)[2])
    with open(out, "w", newline="") as h:
        w = csv.writer(h); w.writerow("frame second light colour step odd glide rush dx dy zoom turn kick new".split())
        for i, f in enumerate(F): w.writerow([f, f"{f / 60:.3f}"] + [("" if np.isnan(x) else f"{x:.4g}") for x in (t[i, 0], t[i, 1], st[i], odd[i], t[i, 3], t[i, 4], t[i, 5], t[i, 6], t[i, 7], t[i, 8], kick[i], t[i, 9])])
    print("frames", n); order = lambda x: [i for i in np.argsort(-np.nan_to_num(x)) if x[i] > 0]

    def places(x, k=14, gap=20):
        got = []
        for i in order(x):
            if all(abs(i - j) > gap for j in got): got.append(i)
            if len(got) == k: break
        return got
    print("largest kick (widths/s):", "  ".join(f"{F[i]}={F[i] / 60:.2f}s:{kick[i]:.2f}" for i in places(kick)))
    print("step far above its neighbours:", "  ".join(f"{F[i]}={F[i] / 60:.2f}s:{odd[i]:.2f}" for i in places(np.where(st > .8, odd, 0))))
    low = np.where(np.nan_to_num(np.array([np.median(st[max(0, i - 4):i + 5]) for i in range(n)])) > 1.2, 1 / np.maximum(odd, .02), 0)
    print("step far below its neighbours:", "  ".join(f"{F[i]}={F[i] / 60:.2f}s:{odd[i]:.2f}" for i in places(low)))
    alt = np.full(n, 0.0)
    for i in range(8, n - 9): q = st[i - 8:i + 8]; alt[i] = abs(q[0::2].mean() - q[1::2].mean()) / max(.3, q.mean())
    print("every second step different (in-betweens):", "  ".join(f"{F[i]}={F[i] / 60:.2f}s:{alt[i]:.2f}" for i in places(alt)))
    sm = lambda x, k: np.convolve(np.pad(np.nan_to_num(x), k // 2, mode="edge"), np.ones(k) / k, "valid")[:n]
    q = sm(t[:, 9], 31); print("quietest stretches, share of new picture:", "  ".join(f"{F[i] / 60:.1f}s:{q[i]:.2f}" for i in places(1 / np.maximum(q, .005), 14, 60)))
