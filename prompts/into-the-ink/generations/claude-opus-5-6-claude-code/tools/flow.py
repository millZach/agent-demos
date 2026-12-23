"""How the picture moves and whether it moves on the beat. python tools/flow.py <folder> [first beat] [last beat]
Measures the movement between frames, then compares the moment after every landing with the moment before it."""
import sys, os, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
D = sys.argv[1]; F = sorted(f for f in os.listdir(D) if f.endswith('.png') and 'tmp' not in f); T = np.array([int(f[1:5]) for f in F]) / 60.; dt = T[1] - T[0]; cv2.setNumThreads(1)
with ThreadPoolExecutor(12) as ex: G = list(ex.map(lambda f: cv2.cvtColor(cv2.resize(cv2.imread(f'{D}/{f}'), (180, 320), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), F))
Y, X = np.mgrid[:320, :180].astype('f4'); X -= 89.5; Y -= 159.5; R = np.hypot(X, Y) + 1e-3; M = R > 14
def one(i):
    f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(G[i], G[(i + 1) % len(G)], None) / dt; rad = (f[..., 0] * X + f[..., 1] * Y) / R; tan = (f[..., 1] * X - f[..., 0] * Y) / R
    return np.median((rad / R)[M]), np.median((tan / R)[M]), np.hypot(f[..., 0], f[..., 1])[M].mean()
with ThreadPoolExecutor(12) as ex: V = np.array(list(ex.map(one, range(len(G)))))
t = T + dt / 2; print('each beat: speed of the picture (width/s) .20 s before the landing, and .0-.15, .15-.3 and .3-.45 s after it; outward growth /s and turn /s the same way')
def m(a, b, k): s = (t >= a) & (t < b); return V[s, k].mean() if s.any() else 0
for b in range(int(sys.argv[2]) if len(sys.argv) > 2 else 0, (int(sys.argv[3]) if len(sys.argv) > 3 else 47) + 1):
    h = .5 + .625 * b; W = [(h - .2, h), (h, h + .15), (h + .15, h + .3), (h + .3, h + .425)]; print(f'{h:6.2f}', ' '.join(f'{m(*w, 2) / 180:5.2f}' for w in W), '  grow', ' '.join(f'{m(*w, 0):5.2f}' for w in W), '  turn', ' '.join(f'{m(*w, 1):5.2f}' for w in W))
