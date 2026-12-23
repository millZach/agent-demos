"""ftstep.py <folder with png> a b      step between neighbouring finished frames: mean difference, brightness, share of dark, sharpness. Finds joins and flicker."""
import sys, os
import cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor as T
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
def rd(f):
    p = f"{d}/{f:04d}.png"
    return cv2.imread(p).astype(np.float32) if os.path.exists(p) else None
with T(6) as x: im = dict(zip(range(a, b + 1), x.map(rd, range(a, b + 1))))
last = None
for f in range(a, b + 1):
    i = im[f]
    if i is None: print(f, "missing"); last = None; continue
    g = cv2.cvtColor(i, cv2.COLOR_BGR2GRAY); s = f"{f} mean {i.mean():6.2f} dark {np.percentile(g, 5):5.1f} light {np.percentile(g, 99.5):5.1f} sharp {cv2.Laplacian(g, cv2.CV_32F).std():6.2f}"
    if last is not None: s += f" step {np.abs(i - last).mean():6.3f} small-scale {np.abs(cv2.resize(i, None, fx=1/8, fy=1/8, interpolation=cv2.INTER_AREA) - cv2.resize(last, None, fx=1/8, fy=1/8, interpolation=cv2.INTER_AREA)).mean():6.3f}"
    print(s); last = i
