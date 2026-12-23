"""One standing or sitting head, cut out of rough frames, on one sheet. On the farm: py/bin/python lead/facecrop.py /tmp/x.jpg out/rough1/room man 3520-3790:18 [half width in pixels at 1280]"""
import sys, os, math, cv2, numpy as np
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")]; import eyes
STAND = {5: (0, 3.55, 1.49), 4: (1.10, 3.30, 1.59), 3: (1.86, 2.50, 1.59), 2: (2.02, 1.42, 1.59), 6: (-.98, 3.30, 1.59), 7: (-1.48, 2.92, 1.59), 8: (-1.90, 1.55, 1.59), 9: (-1.30, .20, 1.59)}
def spot(who, t):
    if who != "man": return STAND[int(who)]
    q = min(1, max(0, (t - 63.05) / 1.2)); q = q ** 3 * (q * (q * 6 - 15) + 10); return .80 + .257 * q, 1.42 - 1.018 * q, 1.66 - .87 * q
out, d, who, r = sys.argv[1:5]; half = int(sys.argv[5]) if len(sys.argv) > 5 else 90; a, _, s = r.partition(":"); lo, hi = map(int, a.split("-")); cells = []
for f in range(lo, hi + 1, int(s or 2)):
    p = f"{d}/{f:04d}.jpg"
    if not os.path.exists(p): continue
    t = f / 60; e = eyes.eye(t); m = np.array(e["m"], float); q = np.linalg.inv(m) @ np.array([*spot(who, t), 1.]); k = .5 / math.tan(math.radians(e["hfov"]) / 2)
    if q[2] > -.05: continue
    im = cv2.imread(p); h, w = im.shape[:2]; u, v = (.5 + k * q[0] / -q[2]) * w, (.5 - k * 16 / 9 * q[1] / -q[2]) * h
    if not (-half * .3 < u < w + half * .3): continue
    b = cv2.copyMakeBorder(im, 400, 400, 400, 400, cv2.BORDER_CONSTANT); x, y = int(u) + 400, int(v) + 400; x = min(max(x, half), b.shape[1] - half); y = min(max(y, half), b.shape[0] - half); c = cv2.resize(b[y - half:y + half, x - half:x + half], (400, 400), interpolation=cv2.INTER_CUBIC)
    cv2.putText(c, f"{f}  {t:.1f} s", (8, 22), 0, .6, (0, 0, 0), 4); cv2.putText(c, f"{f}  {t:.1f} s", (8, 22), 0, .6, (120, 255, 255), 1); cells.append(c)
n = 5; cells += [np.zeros((400, 400, 3), np.uint8)] * (-len(cells) % n); cv2.imwrite(out, np.vstack([np.hstack(cells[i:i + n]) for i in range(0, len(cells), n)]), [1, 88]); print(len(cells))
