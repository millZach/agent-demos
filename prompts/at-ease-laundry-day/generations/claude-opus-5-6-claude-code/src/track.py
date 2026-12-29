"""Where is the sock in the picture, how big, and is something in front of it? Numbers for every tenth of a second (python3, no Blender)."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = os.environ.get('ATEASE', '/work/atease')
from curve import Curve
p = R + '/flow/camera_clip.json'; C = json.load(open(p if os.path.exists(p) else R + '/flow/camera.json')); S = Curve([c['t'] for c in C], [[*c['pos'], *c['target'], c['lens']] for c in C])
d = np.load(R + '/sock/flight.npz'); P, T = d['P'].astype(float), d['T']
def proj(Q, t):
    q = S(t); p, f = q[:3], q[3:6] - q[:3]; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, f)
    L = Q - p; z = L @ f
    return np.stack([1280 + L @ r / z * q[6] / 36 * 2560, 720 - L @ u / z * q[6] / 36 * 2560, z], -1)
prev = None
for t in np.arange(20, 25.01, .1):
    k = int(round((t - T[0]) * 60)); a = proj(P[k], t); lo, hi = a[:, :2].min(0), a[:, :2].max(0)
    b = proj(P[k + 1], t + 1 / 60)
    print(f'{t:5.1f} centre {a[:,0].mean():6.0f} {a[:,1].mean():6.0f}  size {hi[0]-lo[0]:4.0f} x {hi[1]-lo[1]:4.0f}  distance {a[:,2].mean():5.2f}  moves {np.hypot(*(b-a)[:,:2].mean(0)):5.1f} px a picture', 'OUTSIDE' if lo.min() < 0 or hi[0] > 2560 or hi[1] > 1440 else '')
