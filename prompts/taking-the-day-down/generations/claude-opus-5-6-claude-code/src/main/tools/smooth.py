"""Does the joined film run smoothly? For every pair of pictures: how much changes, what is left over once the movement is taken out (a jump, a flash, a cut), how bright it is. Prints every spot that sticks out from its neighbours, and every stretch in which hardly anything moves.
python tools/smooth.py stills/film/rough [from] [to]"""
import os as _o; [_o.environ.setdefault(k, "1") for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")]
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
cv2.setNumThreads(1); d = sys.argv[1]; a, b = int(sys.argv[2]) if len(sys.argv) > 2 else 1, int(sys.argv[3]) if len(sys.argv) > 3 else 840; W, H = 640, 360; FPS = float(_o.environ.get('FPS', 30))
load = lambda k: cv2.resize(cv2.imread(f'{d}/f_{k:04d}.png'), (W, H), interpolation=cv2.INTER_AREA)


def pair(k):
    p, q = load(k), load(k + 1); g, h = (cv2.cvtColor(v, cv2.COLOR_BGR2GRAY) for v in (p, q)); f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(h, g, None); y, x = np.mgrid[0:H, 0:W].astype(np.float32); back = cv2.remap(p, x + f[..., 0], y + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); inside = (x + f[..., 0] > 1) & (x + f[..., 0] < W - 2) & (y + f[..., 1] > 1) & (y + f[..., 1] < H - 2)
    r = np.abs(q.astype(np.float32) - back).mean(2); s = np.hypot(f[..., 0], f[..., 1]) * 3; return k, np.abs(q.astype(np.float32) - p).mean(), r[inside].mean(), np.percentile(s, 50), np.percentile(s, 95), q.mean() - p.mean()


with ThreadPoolExecutor(10) as io: R = np.array(list(io.map(pair, range(a, b))))
k, change, rest, mid, fast, light = R.T; near = lambda v, i, m=7: np.median(np.r_[v[max(i - m, 0):i], v[i + 1:i + 1 + m]])
print('film second: movement of the picture (points of 1920, middle and fastest), left over, brighter'); [print(f'{(k[i]-1)/FPS:5.1f} s  {mid[i]:5.1f} {fast[i]:6.1f}   {rest[i]:4.2f}   {light[i]:+5.2f}') for i in range(0, len(k), 15)]
odd = [(int(k[i]), rest[i], near(rest, i)) for i in range(len(k)) if rest[i] > 1.55 * near(rest, i) + .12]; print('sticks out (left over / usual there):', [f'{q}->{q+1} ({(q-1)/FPS:.2f} s) {u:.2f}/{v:.2f}' for q, u, v in odd] or 'nothing')
flash = [(int(k[i]), light[i], near(light, i)) for i in range(len(k)) if abs(light[i] - near(light, i)) > .45]; print('steps of light:', [f'{q}->{q+1} ({(q-1)/FPS:.2f} s) {u:+.2f}/{v:+.2f}' for q, u, v in flash] or 'nothing')
hop = [(int(k[i]), mid[i], near(mid, i)) for i in range(len(k)) if abs(mid[i] - near(mid, i)) > .35 * near(mid, i) + 1.2]


def sure(q):          # in the dark the flow is often wrong: ask again by laying the whole lower part of the pictures over each other
    g = [cv2.cvtColor(cv2.imread(f'{d}/f_{j:04d}.png'), cv2.COLOR_BGR2GRAY).astype(np.float32)[400:1080] for j in range(max(q - 2, a), min(q + 4, b + 1))]; w = cv2.createHanningWindow((g[0].shape[1], g[0].shape[0]), cv2.CV_32F); v = [np.hypot(*cv2.phaseCorrelate(g[j], g[j + 1], w)[0]) for j in range(len(g) - 1)]; i = q - max(q - 2, a); return abs(v[i] - np.median(v)) > .12 * np.median(v) + 1.


hop = [h for h in hop if sure(h[0])]; print('jumps in speed:', [f'{q}->{q+1} ({(q-1)/FPS:.2f} s) {u:.1f}/{v:.1f}' for q, u, v in hop] or 'nothing')
still = fast < .8 * 30 / FPS; print('hardly moves:', [f'{(q-1)/FPS:.2f} s' for q in k[still]][:20] or 'nowhere')
