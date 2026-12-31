"""Looks at the finished pictures as a film.   python fin_film.py [dir=out/finale] [from=559] [to=840]
For each picture: how different it is from the one before (whole, and the most changed square), and how far it falls out of the middle of its two neighbours: a flash, a jump or a lamp that switches shows there. Prints the outliers and draws out/<..>_curves.png. No card needed."""
import sys, os
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
kv = dict(a.split('=', 1) for a in sys.argv[1:]); d = kv.get('dir', 'out/finale'); a, b = int(kv.get('from', 559)), int(kv.get('to', 840)); ks = [k for k in range(a, b + 1) if os.path.exists(f'{d}/p_{k:04d}.png')]
def read(k): p = cv2.imread(f'{d}/p_{k:04d}.png').astype(np.float32) / 255; return cv2.resize(p, (480, 270), interpolation=cv2.INTER_AREA), p.mean((0, 1)), float(cv2.Laplacian(cv2.cvtColor(p, cv2.COLOR_BGR2GRAY), cv2.CV_32F).std())
with ThreadPoolExecutor(12) as io: R = dict(zip(ks, io.map(read, ks)))
sq = lambda x: cv2.resize(np.abs(x).mean(2), (32, 18), interpolation=cv2.INTER_AREA); step, odd, big, mean, sharp = ({} for _ in range(5))
for k in ks:
    mean[k], sharp[k] = R[k][1], R[k][2]
    if k - 1 in R: step[k] = np.abs(R[k][0] - R[k - 1][0]).mean()
    if k - 1 in R and k + 1 in R:
        x = R[k][0] - .5 * (R[k - 1][0] + R[k + 1][0]); odd[k] = np.abs(x).mean(); s = sq(cv2.GaussianBlur(x, (0, 0), 3)); big[k] = s.max(), np.unravel_index(s.argmax(), s.shape)
gone = [k for k in range(a, b + 1) if k not in R]; print(f'{len(ks)} pictures, missing: {gone if len(gone) < 40 else len(gone)}; black: {[k for k in ks if mean[k].max() < .01]}')
def odd_ones(q, name, f=1.7):
    v = {k: (x[0] if isinstance(x, tuple) else x) for k, x in q.items()}; out = []
    for k in v: near = [v[j] for j in range(k - 5, k + 6) if j in v and abs(j - k) > 1]; m = np.median(near) if near else v[k]; (v[k] > f * m + .0006) and out.append((k, f'{(k - 1) / 30:.2f} s', f'{v[k]:.4f} against {m:.4f}', *( [f'square {q[k][1]}'] if isinstance(q[k], tuple) else [])))
    print(f'{name}: {len(out)} outliers'); [print('  ', *o) for o in out[:25]]
odd_ones(step, 'step to the picture before'); odd_ones(odd, 'out of the middle of its neighbours'); odd_ones(big, 'the same, worst square', 2.2)
br = {k: float(mean[k].mean()) for k in ks}; jump = [(k, br[k] - .5 * (br[k - 1] + br[k + 1])) for k in ks if k - 1 in br and k + 1 in br]; jump.sort(key=lambda q: -abs(q[1])); print('brightness out of the middle of its neighbours, largest:', [(k, round(v, 5)) for k, v in jump[:8]]); print('stillest moments (step):', sorted([(round(v, 4), k) for k, v in step.items()])[:8])
W, H = 1400, 620; im = np.full((H, W, 3), 255, np.uint8); X = lambda k: int(50 + (k - a) / max(b - a, 1) * (W - 70))
for row, (q, name) in enumerate(((step, 'step'), (odd, 'out of the middle'), (br, 'brightness'), (sharp, 'sharpness'))):
    v = [(k, x) for k, x in q.items()]; m = max([x for _, x in v] + [1e-9]); y0 = 145 + row * 152; pts = np.array([(X(k), y0 - x / m * 125) for k, x in v], np.int32); cv2.polylines(im, [pts], False, (160, 90, 20), 2, cv2.LINE_AA); cv2.putText(im, f'{name}, largest {m:.4f}', (56, y0 - 128), 0, .5, (30, 30, 30), 1, cv2.LINE_AA)
for s in range(19, 29): x = X(s * 30 + 1); cv2.line(im, (x, 10), (x, H - 14), (215, 215, 215), 1); cv2.putText(im, str(s), (x + 3, H - 6), 0, .45, (90, 90, 90), 1, cv2.LINE_AA)
cv2.imwrite(d.rstrip('/') + '_curves.png', im); print('finished')
