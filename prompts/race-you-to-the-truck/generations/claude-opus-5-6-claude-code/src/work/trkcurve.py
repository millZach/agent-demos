"""trkcurve.py: per film picture: how far the film lies from the 3D scene around the pickup (whole surroundings compared), tones of the old truck and colour of the haze, smoothed -> cache/trkcurve.npy"""
import cv2, json, numpy as np, sys
from multiprocessing import Pool
import trkmeas as T
R = "/root/collie/raw/"; LUM = T.LUM; F = sorted(T.J); PO = {int(t[0]): t for t in np.load("/root/collie/cache/trkpos.npy")}
def hp(x): g = (x.astype(np.float32) @ LUM); g = cv2.GaussianBlur(g, (0, 0), 1.6); return g - cv2.GaussianBlur(g, (0, 0), 22)
def reg(f):
    cv2.setNumThreads(1); t = PO[f]; cx, cy = (t[1] + t[3]) / 2, (t[2] + t[4]) / 2; k = 2 * f + 1; g = cv2.imread(R + ("gs18f" if f < 904 else "gs23f") + "/%04d.jpg" % k); g = cv2.resize(g, (1920, 1088), interpolation=cv2.INTER_CUBIC); p = cv2.imread(R + "v18b_h/%04d.jpg" % f)
    W, H, S = 520, 300, 32; x0 = int(np.clip(cx - W / 2, S, 1920 - W - S)); y0 = int(np.clip(cy - H * .55, S, 1088 - H - S)); a = hp(g[y0:y0 + H, x0:x0 + W]); b = hp(p[y0 - S:y0 + H + S, x0 - S:x0 + W + S]); a = np.clip(a, -40, 40); b = np.clip(b, -40, 40); m = cv2.matchTemplate(b, a, cv2.TM_CCOEFF_NORMED); _, v, _, (mx, my) = cv2.minMaxLoc(m)
    # finer than a point
    def sub(c, i): return 0. if i <= 0 or i >= len(c) - 1 else float((c[i - 1] - c[i + 1]) / (2 * (c[i - 1] - 2 * c[i] + c[i + 1]) - 1e-9))
    q = p[max(0, int(t[2] - .5 * (t[4] - t[2]))):int(t[2] + .55 * (t[4] - t[2])), :].astype(np.float32); w = t[3] - t[1]; q = np.concatenate([q[:, max(0, int(t[1] - 1.1 * w)):int(t[1] - .35 * w)].reshape(-1, 3), q[:, int(t[3] + .35 * w):int(t[3] + 1.1 * w)].reshape(-1, 3)]); hz = np.median(q, 0) if len(q) else np.array([200., 200, 200])
    return [f, mx - S + sub(m[my], mx), my - S + sub(m[:, mx], my), v, *hz]
def sm(v, w, s): x = np.arange(len(v)); d = (x[:, None] - x[None]) / s; k = np.exp(-d * d / 2) * w[None]; return (k * np.nan_to_num(v)[None]).sum(1) / k.sum(1)
if __name__ == "__main__":
    with Pool(14) as p: G = np.array(p.map(reg, F), float)
    m = np.load("/root/collie/cache/trkmeas.npy"); ok = np.isfinite(m[:, 5]); med = lambda v, k=5: np.array([np.nanmedian(v[max(0, i - k):i + k + 1]) for i in range(len(v))]); wg = np.clip(G[:, 3] - .15, .01, 1) ** 2; dx, dy = med(G[:, 1], 2), med(G[:, 2], 2); dx, dy = sm(dx, wg, 1.6), sm(dy, wg, 1.6); D = sm(med(m[:, 9], 3), ok * 1., 4); W = sm(med(m[:, 10], 3), ok * 1., 4); D = np.minimum.accumulate(D); hz = np.stack([sm(med(G[:, 4 + i], 3), wg * 0 + 1, 4) for i in range(3)], 1)
    np.save("/root/collie/cache/trkcurve.npy", np.c_[G[:, 0], dx, dy, D, W, hz]); print("frame | surroundings shift x y (fit) | old truck against 3D: middle, foot, width share | used x y | dark bright haze")
    for i in range(0, len(F), 5): print("%4d | %6.1f %6.1f (%.2f) | %6.1f %6.1f %5.2f | %6.1f %6.1f | %4.0f %4.0f  %3.0f %3.0f %3.0f" % (F[i], *G[i, 1:4], m[i, 5] - m[i, 1], m[i, 6] - m[i, 2], m[i, 7] / m[i, 3], dx[i], dy[i], D[i], W[i], *hz[i]))
