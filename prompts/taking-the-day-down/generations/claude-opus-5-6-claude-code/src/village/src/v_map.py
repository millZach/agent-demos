"""Map of the hem (and of the lines 60 and 200 m in from it) seen from above, over the houses.   python src/v_map.py <movement> out.jpg 13.2 13.6 ...   [clock=...]"""
import sys, cv2, numpy as np
from layout import *
tag, out = sys.argv[1:3]; ts = [float(a) for a in sys.argv[3:]]; rf, vl = np.load(f'{DATA}/roofs_village.npy'), np.load(f'{DATA}/village.npy'); gx, gy, d, nx, ny = grid('village'); S = 1.; x0, x1, y0, y1 = -350, 700, 1600, 3100
P = lambda p: np.int32(np.stack([(np.asarray(p)[..., 0] - x0) * S * 16, (y1 - np.asarray(p)[..., 1]) * S * 16], -1)); ims = []
from village import *
bk = np.load(f'{DATA}/pull/{tag}/meta.npz')['back']
for t in ts:
    im = np.full((int((y1 - y0) * S), int((x1 - x0) * S), 3), 30, np.uint8); m = (rf > vl + .35).astype(np.uint8) * 255; m = cv2.resize(m[::-1], None, fx=d * S, fy=d * S, interpolation=cv2.INTER_AREA); Y = int((y1 - (gy + ny * d)) * S); X_ = int((gx - x0) * S); im[Y:Y + m.shape[0], X_:X_ + m.shape[1]] = np.maximum(im[Y:Y + m.shape[0], X_:X_ + m.shape[1]], m[..., None] // 2 + 20)
    X = np.load(f'{DATA}/pull/{tag}/x_{int(round(t * 30)) * 2:04d}.npy')
    for r in range(0, 700, 4): cv2.polylines(im, [P(X[r])], False, (70, 60, 40) if r else (60, 200, 255), 1, cv2.LINE_AA, 4)
    for c in range(0, X.shape[1], 40): cv2.polylines(im, [P(X[:700, c])], False, (60, 90, 50), 1, cv2.LINE_AA, 4); cv2.putText(im, str(c), tuple(int(v) for v in P(X[0, c]) // 16), 0, .35, (200, 200, 200), 1)
    cv2.polylines(im, [P(X[0])], False, (60, 200, 255), 2, cv2.LINE_AA, 4); c = flight(t); f = cam_axes(c)[2]; tx = 18 / c['lens']; r_ = cam_axes(c)[0]; e = np.array(c['pos']); [cv2.line(im, *[tuple(int(v) for v in P(q) // 16) for q in (e, e + (np.array(f) + s * tx * np.array(r_)) * 700)], (255, 160, 60), 1, cv2.LINE_AA) for s in (-1, 1)]
    cv2.circle(im, tuple(int(v) for v in P([252., 2388.]) // 16), 5, (0, 0, 255), 2); cv2.putText(im, f'{t:.2f}', (12, 34), 0, 1., (255, 255, 255), 2); ims.append(im)
n = min(4, len(ims)); ims += [ims[0] * 0] * (-len(ims) % n); cv2.imwrite(out, np.vstack([np.hstack(ims[a:a + n]) for a in range(0, len(ims), n)]), [1, 85]); print('written', out)
