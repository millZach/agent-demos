"""Quick look from above: python shade.py level out.png [x0 x1 y0 y1]"""
import sys
import numpy as np, cv2
from layout import *
lev, out = sys.argv[1:3]; z = np.load(f'{DATA}/{lev}.npy'); x0, y0, d, nx, ny = grid(lev.split('_')[0])
if len(sys.argv) > 3:
    a, b, c, e = map(float, sys.argv[3:7]); z = z[int((c - y0) / d):int((e - y0) / d), int((a - x0) / d):int((b - x0) / d)]; x0, y0 = a, c
gy, gx = np.gradient(z, d); n = np.dstack([-gx, -gy, np.ones_like(z)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
L = np.array([-.62, .45, .64]); s = np.clip(n @ (L / np.linalg.norm(L)), 0, 1); t = np.clip((z - z.min()) / (np.ptp(z) + 1e-6), 0, 1)
img = np.dstack([.35 + .5 * t, .42 + .45 * t, .40 + .5 * t]) * (.15 + .95 * s[..., None]); img = img[::-1]
k = 1100 / max(img.shape[:2]); img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
cv2.imwrite(out, (np.clip(img, 0, 1) * 255).astype(np.uint8))
