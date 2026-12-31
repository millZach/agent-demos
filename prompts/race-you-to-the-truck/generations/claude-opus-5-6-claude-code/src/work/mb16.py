"""mb16.py IN OUT FIRST LAST S [IN2:OUT2]     like mb15.py, but the shutter opens and closes softly (bell-shaped weight, no hard ends of the streaks; S = .45 has the width of .28 before): natural blur of running past things: raw/IN (rough pictures at 48 a second, from 1) -> raw/OUT, blurred along the real movement (S = share of one step to each side); IN2 = class pictures (png) that get the same blur"""
import sys, os, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
n, o, fa, fb, S = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]); R = "/root/collie/raw/"; os.makedirs(R + o, exist_ok=True); M = 41; MAXL = float(os.environ.get("MAXL", 90)); A2 = sys.argv[6].split(":") if len(sys.argv) > 6 else None
if A2: os.makedirs(R + A2[1], exist_ok=True)
def rd(k): p = R + n + "/%04d.jpg" % k; return cv2.imread(p) if os.path.exists(p) else None
def one(k):
    cv2.setNumThreads(1); x = rd(k)
    if x is None: return k
    h, w = x.shape[:2]; sm = lambda y: cv2.cvtColor(cv2.resize(y, (w // 2, h // 2), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY); g = sm(x); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); F = []
    for s, q in ((1, k + 1), (-1, k - 1)):
        y = rd(q)
        if y is not None: F.append(s * dis.calc(g, sm(y), None))
    fl = sum(F) / len(F); fl = np.stack([cv2.medianBlur(fl[..., c].astype(np.float32), 5) for c in (0, 1)], -1); fl = cv2.GaussianBlur(fl, (0, 0), 6); fl = cv2.resize(fl, (w, h), interpolation=cv2.INTER_LINEAR) * 2; L = np.linalg.norm(fl, axis=-1, keepdims=True); fl = fl * np.minimum(1, MAXL / np.maximum(L, 1e-3))
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); lin = (x.astype(np.float32) / 255) ** 2.2; z = cv2.imread(R + A2[0] + "/%04d.png" % k) if A2 else None; lin = np.dstack([lin, z.astype(np.float32) / 255]) if z is not None else lin; acc = np.zeros_like(lin)
    TT = np.linspace(-S, S, M + 2)[1:-1]; W = .5 + .5 * np.cos(np.pi * TT / S); W /= W.sum()
    for t, wt in zip(TT, W):
        mx, my = X - fl[..., 0] * float(t), Y - fl[..., 1] * float(t); acc[..., :3] += float(wt) * cv2.remap(lin[..., :3], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if z is not None: acc[..., 3:] += float(wt) * cv2.remap(lin[..., 3:], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if z is not None: cv2.imwrite(R + A2[1] + "/%04d.png" % k, np.clip(acc[..., 3:] * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 3])
    cv2.imwrite(R + o + "/%04d.jpg" % k, np.clip(acc[..., :3] ** (1 / 2.2) * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 96]); return None
if __name__ == "__main__":
    with ProcessPoolExecutor(int(os.environ.get("N", 16))) as ex: bad = [r for r in ex.map(one, range(fa, fb + 1), chunksize=4) if r is not None]
    print(o, fa, fb, "missing", bad)
