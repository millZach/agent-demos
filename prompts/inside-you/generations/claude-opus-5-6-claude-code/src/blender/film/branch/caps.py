"""is every cut face closed right? area of the cut faces in out/cut against the area of membrane in the field, for every slice. python caps.py"""
import sys; sys.argv = ['cuts.py']; import numpy as np, cuts, glob, os, path
def areas(y): d, b, _ = cuts.section(y, 2.); a = 4e-4; return float(((d > 0) & (d < 7) & (b < -11)).sum() * a), float(((b > -11) & (b < 0)).sum() * a)
def cap(D, k):
    if k + '.f' not in D.files: return 0.
    f = D[k + '.f'][D[k + '.m'] == 1]; v = D[k + '.v']; return float(np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1).sum() / 2) if len(f) else 0.
if __name__ == '__main__':
    for p in sorted(glob.glob(cuts.OUT + '/y_*.npz'), reverse=True):
        D = np.load(p); y = int(os.path.basename(p)[2:-4]) / 1e4; i, o = areas(min(y, 1e-5)); ci, co = cap(D, 'inner'), cap(D, 'outer'); print('%s inner cut %.3f field %.3f  outer cut %.3f field %.3f %s' % (os.path.basename(p), ci, i, co, o, 'WRONG' if abs(ci - i) > .06 * i + .05 or abs(co - o) > .06 * o + .05 else ''))
