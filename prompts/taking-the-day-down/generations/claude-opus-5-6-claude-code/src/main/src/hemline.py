"""The hem from above at several moments, with the horns.  python hemline.py <movement> [t=0,.5,1,..]     writes out/roll/<movement>_hem.png"""
import sys, os
import numpy as np, cv2
from layout import *
import thorns

tag = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); T = [float(v) for v in kv.get('t', '-3,-2.25,-1.5,-.75,0,.6,1.2,1.6,2,2.6,3.2,3.8,4.2,4.8,5.4,6').split(',')]; x0, y0, x1, y1 = [float(v) for v in kv.get('box', '-700,-350,700,1200').split(',')]; k = .7; W, H = int((x1 - x0) * k), int((y1 - y0) * k); rows = []
z = np.load(f'{DATA}/hero.npy'); hx, hy, d, nx, ny = grid('hero'); X, Y = np.meshgrid(x0 + (np.arange(W) + .5) / k, y1 - (np.arange(H) + .5) / k); i, j = np.clip(((X - hx) / d).astype(int), 0, nx - 1), np.clip(((Y - hy) / d).astype(int), 0, ny - 1); g = z[j, i]; base = np.clip(40 + g * .45, 0, 150).astype(np.uint8); base = np.dstack([base] * 3); at = lambda p: (int((p[0] - x0) * k), int((y1 - p[1]) * k))
for t in T:
    f = f'{DATA}/pull/{tag}/{"x" if t >= 0 else "n"}_{abs(int(round(t * 60))):04d}.npy'
    if not os.path.exists(f): continue
    P = np.load(f); im = base.copy()
    for r, c in ((40, (90, 120, 160)), (12, (110, 170, 230)), (0, (120, 230, 255))): cv2.polylines(im, [np.array([at(p) for p in P[r]], np.int32)], False, c, 1 if r else 2, cv2.LINE_AA)
    cv2.polylines(im, [np.array([at(p) for p in P[:, -1]], np.int32)], False, (120, 230, 255), 2, cv2.LINE_AA)
    for m in range(len(thorns.HORNS)): cv2.circle(im, at(thorns.tip(m)), 4, (60, 60, 255), -1, cv2.LINE_AA)
    cv2.putText(im, f'{t:.2f} s', (12, 30), 0, .9, (255, 255, 255), 2, cv2.LINE_AA); rows.append(im)
n = 4; rows += [rows[0] * 0] * (-len(rows) % n); cv2.imwrite(f'{OUT}/roll/{tag}_hem.png', np.vstack([np.hstack(rows[a:a + n]) for a in range(0, len(rows), n)])[::2, ::2] if kv.get('small') else np.vstack([np.hstack(rows[a:a + n]) for a in range(0, len(rows), n)])); print('hem drawn')
