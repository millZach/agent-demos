"""Is the way of the camera free from 21.25 s on? Nearest thing in the picture, as a share of the distance to the target (0.25 wanted). python check_view.py"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
import sys, json; HERE = os.path.dirname(os.path.abspath(__file__)); M_ = '/root/work/insideyou/mito'; sys.path[:0] = [HERE, '/root/work/insideyou/film', M_ + '/pylib']
import numpy as np, path, motion; from scipy.spatial.transform import Rotation as Ro
O = HERE + '/out'; import over; motion.load(O)
mem = np.concatenate([np.load(f'{O}/m/{k}.npz')['v'] for k in ('hi_m', 'hi_p')]); mem = mem[mem[:, 1] > 0]; PR = M_ + '/out/prot'; st = np.r_[np.load(PR + '/atp_stator.npz')['v'][::3], np.load(PR + '/atp_rotor.npz')['v'][::3]]; m = motion.D['motors']; m = m[np.linalg.norm(m[:, :3] - path.MOTOR, axis=1) < 3]; mo = np.concatenate([Ro.from_quat(m[:, 3:]).apply(x) + m[:, :3] for x in st]); mo = mo[mo[:, 1] > 0]; bad = 0; last = None
F = dict(gdh='gdh', fumarase='fumarase', citsyn='citsyn', aconitase='aconitase', mdh='mdh', respirasome='respirasome', complex2='complex2', cytc='cytc', pdc='pdc', hsp60='hsp60', ribosome='ribosome')
for t in np.arange(21.25, 26.26, .25):
    c = path.camera(t); v = (c['target'] - c['pos']) / c['d']; r = np.cross(v, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, v); out = []
    P = dict(membrane=mem, motors=mo)
    for k, f in F.items(): a = motion.rows(k, t, True, 0.); a = a[(a[:, 7] > 0) & (np.linalg.norm(a[:, :3] - c['pos'], axis=1) < 1.5 * c['d'])]; w = np.load(f'{PR}/{f}.npz')['v'][::4]; P[k] = np.concatenate([Ro.from_quat(a[:, 3:7]).apply(x) + a[:, :3] for x in w]) if len(a) else np.zeros((0, 3))
    for k, p in P.items(): q = p - c['pos']; z = q @ v; s = (z > 0) & (np.abs(q @ r) < z * .50) & (np.abs(q @ u) < z * .29); out.append((np.linalg.norm(q[s], axis=1).min() / c['d'] if s.any() else 9, k))
    a = min(out); bad += a[0] < .25; print('%.2f s  d %.2f  nearest %.2f d: %s   (membrane %.2f, motors %.2f)  camera y %.2f' % (t, c['d'], a[0], a[1], out[0][0], out[1][0], c['pos'][1]))
print('TOO NEAR' if bad else 'FREE')
