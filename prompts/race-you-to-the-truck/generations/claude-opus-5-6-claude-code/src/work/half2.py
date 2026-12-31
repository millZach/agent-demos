"""half2.py NAME OUT FIRST A B [S]     raw/NAME (double rate, from 0) -> raw/OUT by film frame FIRST + k, only film frames A..B; adds the missing half of the motion blur along the real movement (S = share of one double step, .5)"""
import sys, os, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
n, o, a, fa, fb = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); S = float(sys.argv[6]) if len(sys.argv) > 6 else .3; R = "/root/collie/raw/"; os.makedirs(R + o, exist_ok=True); M = 15
def rd(k): p = R + n + "/%04d.jpg" % k; return cv2.imread(p) if os.path.exists(p) else None
def one(f):
    cv2.setNumThreads(1); k = 2 * (f - a); x = rd(k)
    if x is None: return f
    h, w = x.shape[:2]; g = cv2.cvtColor(cv2.resize(x, (w // 3, h // 3), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); F = []
    for s, q in ((1, k + 1), (-1, k - 1)):
        y = rd(q)
        if y is not None: F.append(s * dis.calc(g, cv2.cvtColor(cv2.resize(y, (w // 3, h // 3), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), None))
    fl = sum(F) / len(F); fl = cv2.GaussianBlur(fl, (0, 0), 3); fl = cv2.resize(fl, (w, h), interpolation=cv2.INTER_LINEAR) * 3; L = np.linalg.norm(fl, axis=-1, keepdims=True); fl = fl * np.minimum(1, 70 / np.maximum(L, 1e-3))
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); lin = (x.astype(np.float32) / 255) ** 2.2; acc = np.zeros_like(lin)
    for t in np.linspace(-S, S, M): acc += cv2.remap(lin, X - fl[..., 0] * float(t), Y - fl[..., 1] * float(t), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    cv2.imwrite(R + o + "/%04d.jpg" % f, np.clip((acc / M) ** (1 / 2.2) * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 97]); return None
if __name__ == "__main__":
    with ProcessPoolExecutor(20) as ex: bad = [r for r in ex.map(one, range(fa, fb + 1)) if r is not None]
    print(o, fa, fb, "missing", bad)
