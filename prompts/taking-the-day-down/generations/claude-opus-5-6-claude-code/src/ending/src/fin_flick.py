"""Flicker with the movement taken out.   python fin_flick.py [dir=out/finale] [from=559] [to=840]      (CPU=1, no card)
Both neighbours of every picture are laid over it with the measured movement (optical flow); what is left over is grain, things coming into view, and flicker. The leftover is smoothed, so grain is gone; the worst places are listed with their square (row of 18, column of 32), and <dir>_flick.jpg shows the worst six."""
import sys, os
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
cv2.setNumThreads(1); kv = dict(a.split('=', 1) for a in sys.argv[1:]); d = kv.get('dir', 'out/finale'); a, b = int(kv.get('from', 559)), int(kv.get('to', 840)); W, H = 960, 540; ks = [k for k in range(a, b + 1) if os.path.exists(f'{d}/p_{k:04d}.png')]
read = lambda k: cv2.resize(cv2.imread(f'{d}/p_{k:04d}.png'), (W, H), interpolation=cv2.INTER_AREA)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
def one(k):
    if k - 1 not in S or k + 1 not in S: return None
    p = [read(j) for j in (k - 1, k, k + 1)]; g = [cv2.LUT(cv2.cvtColor(q, cv2.COLOR_BGR2GRAY), LIFT) for q in p]; f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); w = []
    for j in (0, 2): v = f.calc(g[1], g[j], None); w.append(cv2.remap(p[j], X + v[..., 0], Y + v[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32))
    m = p[1].astype(np.float32); e0, e1 = [cv2.GaussianBlur((m - q).mean(2), (0, 0), 5) for q in w]; r = np.where(np.sign(e0) == np.sign(e1), np.minimum(np.abs(e0), np.abs(e1)) * np.sign(e0), 0)          # only what differs from both in the same direction
    s = cv2.resize(np.abs(r), (32, 18), interpolation=cv2.INTER_AREA); return k, float(np.abs(r).mean()), float(s.max()), np.unravel_index(s.argmax(), s.shape), float((e0.mean() + e1.mean()) / 2), r
LIFT = (255 * (np.arange(256) / 255)**.5).astype(np.uint8); S = set(ks)
with ThreadPoolExecutor(12) as io: R = [r for r in io.map(one, ks) if r]
print(f'{len(R)} pictures compared with both neighbours. leftover (of 255): middle {np.median([r[1] for r in R]):.3f}, largest {max(r[1] for r in R):.3f}; worst square: middle {np.median([r[2] for r in R]):.2f}, largest {max(r[2] for r in R):.2f}')
L = sorted(R, key=lambda r: -r[2])
for r in L[:14]: print(f'   {r[0]} ({(r[0]-1)/30:.2f} s) square {tuple(int(v) for v in r[3])}: {r[2]:.2f}, whole picture {r[1]:.3f}')
sgn = {r[0]: r[4] for r in R}; alt = [k for k in sgn if k + 1 in sgn and k + 2 in sgn and sgn[k] * sgn[k + 1] < 0 and sgn[k + 1] * sgn[k + 2] < 0 and min(abs(sgn[k]), abs(sgn[k + 1]), abs(sgn[k + 2])) > .12]; print('whole picture brighter and darker by turns at:', alt[:30])
six = [np.vstack([read(r[0]), cv2.applyColorMap(np.clip(128 + r[5] * 12, 0, 255).astype(np.uint8), cv2.COLORMAP_TWILIGHT_SHIFTED)]) for r in L[:6]]; [cv2.putText(q, str(r[0]), (10, 40), 0, 1.2, (255, 255, 255), 2) for q, r in zip(six, L)]
cv2.imwrite(d.rstrip('/') + '_flick.jpg', cv2.resize(np.vstack([np.hstack(six[:3]), np.hstack(six[3:6])]) if len(six) == 6 else np.hstack(six), None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88]); print('finished')
