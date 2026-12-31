"""glare2.py IN OUT FRAMES|A-B     softer glare on the wet trail and road: only the brightness of large areas of the wet ground goes down; streaks and grain keep their contrast, so it stays wet.
env: CL class pictures (c18s), MR riders (mr18), CN = mean brightness of an area near us at most (.42), CF = far away (.85), KNEE (.55), VN (.40), S = strength (1), SIG = size of an area in points (46), CO = extra contrast where it was darkened (.25), N programs"""
import sys, os, cv2, numpy as np; from multiprocessing import Pool
E = os.environ.get; R = "/root/collie/raw/"; a_, o_ = sys.argv[1], sys.argv[2]; os.makedirs(R + o_, exist_ok=True)
fs = list(range(int(sys.argv[3].split("-")[0]), int(sys.argv[3].split("-")[1]) + 1)) if "-" in sys.argv[3] else [int(x) for x in sys.argv[3].split(",")]
CL, MR = E("CL", "c18s"), E("MR", "mr18"); CN, CF, KN, VN, S, SIG, CO = float(E("CN", .42)), float(E("CF", .85)), float(E("KNEE", .55)), float(E("VN", .40)), float(E("S", 1)), float(E("SIG", 46)), float(E("CO", .25)); LUM = np.array([.114, .587, .299], np.float32)
def top(f):          # row where the ground begins (share of the height)
    c = cv2.imread(R + CL + "/%04d.png" % (2 * f + 1))
    if c is None: return np.nan
    g = cv2.resize(c[..., 1], (240, 136), interpolation=cv2.INTER_AREA); n = np.nonzero((g > 110).sum(1) >= 5)[0]; return n[0] / 136 if len(n) else np.nan
def one(t):
    f, y0 = t; cv2.setNumThreads(1); x = cv2.imread(R + a_ + "/%04d.jpg" % f); d = R + o_ + "/%04d.jpg" % f; c = cv2.imread(R + CL + "/%04d.png" % (2 * f + 1))
    if x is None: return 0
    if c is None or not np.isfinite(y0): cv2.imwrite(d, x, [1, 97]); return 0
    h, w = x.shape[:2]; s = (w // 4, h // 4); g = cv2.resize(c[..., 1], s, interpolation=cv2.INTER_AREA).astype(np.float32) / 255; m = cv2.imread(R + MR + "/%04d.png" % (2 * f + 1))
    if m is not None: q = cv2.resize(m, s, interpolation=cv2.INTER_AREA).max(-1).astype(np.float32) / 255; g = g * (1 - cv2.GaussianBlur(cv2.dilate(q, np.ones((5, 5), np.uint8)), (0, 0), 1.5).clip(0, 1))
    a = x.astype(np.float32) / 255; L = (a @ LUM); l4 = cv2.resize(L, s, interpolation=cv2.INTER_AREA); z = SIG / 4; b = cv2.GaussianBlur(l4 * g, (0, 0), z) / (cv2.GaussianBlur(g, (0, 0), z) + 1e-3)          # mean brightness of the ground around every point
    v = ((np.arange(s[1], dtype=np.float32) / s[1] - y0) / max(.05, VN * (1 - y0))).clip(0, 1); cap = (CF + (CN - CF) * v ** .7)[:, None]; k = cap * KN; Z = np.where(b > k, k + (cap - k) * (1 - np.exp(-(b - k) / (cap - k))), b); G = Z / np.maximum(b, 1e-3)
    ms = cv2.GaussianBlur(g, (0, 0), 3) * S; G = 1 + (G - 1) * ms; up = lambda q_: cv2.resize(q_, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]; G, B = up(G), up(np.maximum(Z, 1e-3)); y = a * G; l = (y @ LUM)[..., None]; e = CO * (1 - G) / .4          # darker gaps between the streaks
    y = y * ((np.maximum(l, 1e-3) / np.maximum(B, .05)).clip(.3, 1.0) ** e); y = y * (1 + (np.array([.945, 1.0, .985], np.float32) - 1) * ((1 - G) / .35).clip(0, 1)); cv2.imwrite(d, (y * 255 + .5).clip(0, 255).astype(np.uint8), [1, 97]); return 1, float((G[..., 0][::8, ::8] * ms[::2, ::2]).sum() / (ms[::2, ::2].sum() + 1e-3)) if ms.max() > .2 else 1.0, float(ms.mean())
if __name__ == "__main__":
    with Pool(int(E("N", 14))) as p:
        F = list(range(min(fs) - 6, max(fs) + 7)) if len(fs) > 30 else fs; T = np.array(p.map(top, F), float)
        if len(fs) > 30: ok = np.isfinite(T); T2 = np.interp(np.arange(len(T)), np.nonzero(ok)[0], T[ok]); k = np.hanning(11)[1:-1]; k /= k.sum(); T = np.where(ok, np.convolve(np.pad(T2, 4, mode="edge"), k, "valid"), np.nan)
        D = dict(zip(F, T)); r = p.map(one, [(f, D[f]) for f in fs], chunksize=4); g = np.array([x[1] * x[2] + (1 - x[2]) if isinstance(x, tuple) else 1.0 for x in r]); st = np.abs(np.diff(g)); print(o_, "softened", sum(isinstance(x, tuple) for x in r), "of", len(fs), " whole picture darker by at most %.3f" % (1 - g.min()), " largest steps", [(fs[i + 1], round(float(st[i]), 4)) for i in np.argsort(-st)[:8]] if len(fs) > 30 else "")
