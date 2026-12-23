"""rise.py <data set> [way] : while the camera rises through the opening in the lid (4.2 to 7.3 s) it looks at the two balls and the tip of the arm instead of the hub, on the same route (RISE in campath.py, found by Astra 6.3: the balls were out of the picture from 5.5 to 6.3 s).
Outside pictures 252 to 438 the camera stays bit for bit as it was. Writes the set's cam.npz anew (never in place, the file may be shared with other sets)."""
import os, sys, numpy as np
sys.path.insert(0, '/root/work/ball/lead'); import campath as c
S = sys.argv[1]; way = sys.argv[2] if len(sys.argv) > 2 else 'd'; f = f'/root/work/ball/cache/{S}/cam.npz'; O = dict(np.load(f)); W = {'old': c.RISE}
import importlib
def cam(k):
    os.environ['RISE'] = k; m = importlib.reload(c); arm, r = m.load_arm(S); P, d, U, lens, fst, foc = m.path(arm, S); s = slice(60, -60); return m.look_at(d, U)[s], d[s], foc[s], P[s] + [0, 0, m.Z0], m.T[s]
q0, d0, f0, p0, T = cam('old'); q1, d1, f1, p1, _ = cam(way); assert np.abs(np.abs((q0 * O['rot']).sum(1)) - 1).max() < 1e-9 and np.abs(p0 - O['pos']).max() < 1e-9 and np.abs(p1 - p0).max() < 1e-12, 'this is not the film camera'
w = (c.ss(4.2, 4.6, T) * (1 - c.ss(6.9, 7.3, T))); k = np.flatnonzero(w > 0); q1 = q1 * np.sign((q1 * O['rot']).sum(1))[:, None]
for i in k:
    q = O['rot'][i] * (1 - w[i]) + q1[i] * w[i]; O['rot'][i] = q / np.linalg.norm(q); v = O['fwd'][i] * (1 - w[i]) + d1[i] * w[i]; O['fwd'][i] = v / np.linalg.norm(v); O['focus'][i] = np.exp(np.log(O['focus'][i]) * (1 - w[i]) + np.log(f1[i]) * w[i])
np.savez(f[:-4] + '_new.npz', **O); os.replace(f[:-4] + '_new.npz', f); Q = O['rot']; tr = np.degrees(2 * np.arccos(np.clip(np.abs((Q[1:] * Q[:-1]).sum(1)), 0, 1))) * 60
print('changed pictures', k.min(), 'to', k.max(), '| turning deg/s from 4 s on, every 5 pictures:', ' '.join(f'{v:.0f}' for v in tr[240:445:5]))
