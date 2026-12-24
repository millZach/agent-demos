"""HIT=_k py/bin/python tools/lens.py <first s> <last s> [step]   which pieces hang large and blurred in front of the lens? One line per piece: number, when, how near, how large, how blurred, where in the picture"""
import sys; sys.path[:0] = ['src', 'frac']
import numpy as np, clock as ck, cam, move
from multiprocessing import Pool
a, b, st = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else .2; Z = {k: move.Zone(k) for k in ('glass', 'wood', 'ice')}
def one(t):
    c, q, lens, fd, fs = cam.state(t); f = (q - c) / np.linalg.norm(q - c); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); out = []
    for k, z in Z.items():
        d = z.pose(t)[0] - c; w = d @ f; W = np.maximum(w, .02); x, y = .5 + d @ r / W * lens / 36, .5 - d @ u / W * lens / 36 * 16 / 9; size = 2 * z.rad / W * lens / 36; blur = (lens / 1000) ** 2 / (fs * (fd - lens / 1000)) * np.abs(w - fd) / W / .036
        for i in np.nonzero((w > .02) & (x > -.04) & (x < 1.04) & (y > -.06) & (y < 1.06) & (size > .025) & (blur > .005))[0]: out.append((k, int(i), round(float(t), 2), float(w[i]), float(size[i]), float(blur[i]), float(x[i]), float(y[i])))
    return out
if __name__ == '__main__':
    rec = {}
    with Pool(10) as p:
        for o in p.imap(one, np.arange(a, b, st)):
            for k, i, *v in o: rec.setdefault((k, i), []).append(v)
    for (k, i), v in sorted(rec.items(), key=lambda e: -max(q[2] * min(q[3] / .01, 1.5) for q in e[1]) * len(e[1])):
        m = v[len(v) // 2]; g = max(v, key=lambda e: e[2]); h = 'planned past the lens' if Z[k].vh is not None and np.abs(Z[k].vh[i]).sum() > 0 else ''; print(f'{k} {i:6d}  {v[0][0]:5.1f} to {v[-1][0]:5.1f} s ({len(v)})  nearest {min(e[1] for e in v):.2f} m  largest {g[2] * 100:4.1f} % at {g[0]:.1f} s  blur {max(e[3] for e in v) * 100:.1f} %  first ({v[0][4]:.2f}, {v[0][5]:.2f}) middle ({m[4]:.2f}, {m[5]:.2f}) last ({v[-1][4]:.2f}, {v[-1][5]:.2f}) {h}')
