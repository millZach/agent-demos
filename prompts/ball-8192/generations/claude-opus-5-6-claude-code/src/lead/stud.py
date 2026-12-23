"""stud.py <data set> [bolt] : the lower half of bolt 0 (nut and broken stud, B_00n) stays inside its hole until the rim has swept past it.
In the simulation the loose halves of the bolts do not touch the brass rim. This one is in front of the camera, and at 40.0 to 40.15 s its stud came out through the solid edge of the rim (found by Astra 6.3).
Its way outwards, measured from the hole, now ends 3.4 mm from the middle, so the stud stays behind the edge. Height and turning stay as simulated. As soon as the rim has overtaken it, it is on its simulated way again."""
import sys, os, math, numpy as np
sys.path.insert(0, '/root/work/ball'); sys.path.insert(0, '/root/work/ball/breaking'); import geo, metal
C = f'/root/work/ball/cache/{sys.argv[1]}/'; k = int(sys.argv[2]) if len(sys.argv) > 2 else 0; f = C + 'pieces.npz'; Z = dict(np.load(f)); W = np.load(C + 'wall.npz'); w = W['w']; ff = int(Z['first_frame']); assert ff == int(W['first_frame'])
i = [str(a) for a in Z['names']].index(f'B_{k:02d}n'); A, B = 2384 - ff, 2440 - ff; MOST, SOFT = .0034, .0010
b = np.array([[(360 - (k + .5) * 30) * metal.D2T, .0145, .0275], [(360 - (k + .5) * 30) * metal.D2T, .0220, .0275]]); H = np.stack([metal.wall_vertices(w[n], b) for n in range(A - 1, B + 2)]); hole = H[:, 0]; out = H[:, 1] - H[:, 0]; out /= np.linalg.norm(out, axis=1)[:, None]; T = np.arange(A - 1, B + 2, dtype=float)
at = lambda V, t: np.stack([np.interp(t, T, V[:, c]) for c in range(3)], -1)
least = lambda a, m, s: -s * np.logaddexp(-a / s, -m / s)                                  # the smaller of two numbers, without a corner
rest = Z['x'][A, i].astype(float); away = float((rest - np.array([0, 0, geo.Z0]) - at(hole, A)) @ at(out, A)); ch = []
def move(x, t):
    e = at(out, t); d = float((x - np.array([0, 0, geo.Z0]) - at(hole, t)) @ e) - away; n = float(least(d, MOST, SOFT)); s = n - d if d > 1e-6 else 0.; s *= min(1, max(0, d - .0006) / .0010); return x + e * s, s
for n in range(A, B):
    p, s = move(Z['x'][n, i].astype(float), n); Z['x'][n, i] = p
    for j, dt in enumerate((-.25, 0, .25)): Z['x3'][n, j, i] = move(Z['x3'][n, j, i].astype(float), n + dt)[0]
    if abs(s) > 2e-5: ch.append((n + ff, round(s * 1000, 2)))
np.savez(C + 'pieces_new.npz', **Z); os.replace(C + 'pieces_new.npz', f); print(f'B_{k:02d}n moved in pictures', ch[0][0], 'to', ch[-1][0], '| most', min(c[1] for c in ch), 'mm |', ch)
