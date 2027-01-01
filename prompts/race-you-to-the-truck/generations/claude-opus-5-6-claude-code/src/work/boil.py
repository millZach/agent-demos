"""boil.py DIR N0 N1 [STEP]: does the picture shimmer? each picture is moved onto the next one by its own movement (optical flow); what is left of fine detail (under about 6 points) in slow places is noise that boils. Values in steps of 255, whole picture and worst of 8x5 tiles"""
import sys, cv2, numpy as np; from multiprocessing import Pool
D, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ST = int(sys.argv[4]) if len(sys.argv) > 4 else 1; R = "/root/collie/raw/"
def rd(n): return cv2.imread(R + "%s/%04d.jpg" % (D, n), 0)
def one(n):
    cv2.setNumThreads(2); a, b = rd(n), rd(n + ST)
    if a is None or b is None: return None
    h, w = a.shape; s = lambda x: cv2.resize(x, (w // 2, h // 2), interpolation=cv2.INTER_AREA); f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(s(b), s(a), None); f = cv2.resize(f, (w, h), interpolation=cv2.INTER_LINEAR) * 2; gy, gx = np.mgrid[0:h, 0:w].astype(np.float32); m = cv2.remap(a, gx + f[..., 0], gy + f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); b = b.astype(np.float32); d = b - m; d = d - cv2.GaussianBlur(d, (0, 0), 3.0); sp = np.hypot(f[..., 0], f[..., 1]); e = b - cv2.GaussianBlur(b, (0, 0), 3.0)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)); edge = cv2.dilate((np.abs(e) > float(__import__("os").environ.get("EDGE", 14))).astype(np.uint8), k) > 0; ok = (sp < 14) & ~edge; T = []
    for i in range(5):
        for j in range(8):
            q = (slice(i * h // 5, (i + 1) * h // 5), slice(j * w // 8, (j + 1) * w // 8)); o = ok[q]; T.append(float(d[q][o].std()) if o.mean() > .15 else np.nan)
    return n, float(d[ok].std()) if ok.any() else np.nan, float(e[ok].std()) if ok.any() else np.nan, T, float(ok.mean())
with Pool(6) as P: Q = [q for q in P.map(one, range(A, B)) if q]
T = np.nanmedian(np.array([q[3] for q in Q]), 0); print("%s %d-%d: boiling %.2f (fine detail itself %.2f), slow share %.0f %%; worst tiles %s; tiles (rows from the top):" % (D, A, B, np.nanmedian([q[1] for q in Q]), np.nanmedian([q[2] for q in Q]), 100 * np.median([q[4] for q in Q]), np.round(np.sort(T[~np.isnan(T)])[-3:], 2))); print(np.round(T.reshape(5, 8), 1))
