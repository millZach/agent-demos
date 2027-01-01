"""boil2.py DIR A B: shimmer split by size: each picture is moved onto the next one by its own movement, what is left is split into bands (points of the full picture).  Values in steps of 255, only slow places away from strong edges"""
import sys, cv2, numpy as np; from multiprocessing import Pool
D, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); R = "/root/collie/raw/"; BD = (0, 1, 2, 4, 8, 16, 32)
def rd(n): return cv2.imread(R + "%s/%04d.jpg" % (D, n), 0)
def g(x, s): return x if s == 0 else cv2.GaussianBlur(x, (0, 0), s)
def one(n):
    cv2.setNumThreads(2); a, b = rd(n), rd(n + 1)
    if a is None or b is None: return None
    h, w = a.shape; s = lambda x: cv2.resize(x, (w // 2, h // 2), interpolation=cv2.INTER_AREA); f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(s(b), s(a), None); f = cv2.GaussianBlur(f, (0, 0), 6); f = cv2.resize(f, (w, h), interpolation=cv2.INTER_LINEAR) * 2; gy, gx = np.mgrid[0:h, 0:w].astype(np.float32); m = cv2.remap(a, gx + f[..., 0], gy + f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); b = b.astype(np.float32); d = b - m
    e = np.abs(b - g(b, 3.0)); ok = (np.hypot(f[..., 0], f[..., 1]) < 14) & (cv2.blur(e, (15, 15)) < 6) & (b > 20) & (b < 235); o = []
    for i in range(len(BD) - 1): q = g(d, BD[i]) - g(d, BD[i + 1]); o.append(float(q[ok].std()) if ok.mean() > .01 else np.nan)
    return o + [float(g(d, 32)[ok].std()) if ok.mean() > .01 else np.nan, float(ok.mean())]
with Pool(6) as P: Q = [q for q in P.map(one, range(A, B)) if q]
Q = np.nanmedian(np.array(Q), 0); print("%s %d-%d | " % (D, A, B) + "  ".join("%s-%s: %.2f" % (BD[i], BD[i + 1], Q[i]) for i in range(len(BD) - 1)) + "  over 32: %.2f | share %.0f %%" % (Q[-2], 100 * Q[-1]))
