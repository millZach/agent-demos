"""OMP_NUM_THREADS=1 taskset -c 282-293 nice py/bin/python tools/jump.py <zone> [t0 t1 every]   largest movement of any point between two pictures (1/60 s), and whose it is"""
import sys; sys.path[:0] = ['/work/crash/src', '/work/crash/frac']
import numpy as np, clock as ck, move
from multiprocessing import Pool
z = move.Zone(sys.argv[1]); a, b, e = [float(x) for x in sys.argv[2:5]] if len(sys.argv) > 4 else (1.5, 47.6, .1); O = z.J['objects']; m = np.nonzero(z.cls < 3)[0]; F = z.frag[m]          # outside faces only: faces between pieces are folded away until the crack is there
def one(t):
    r = []
    for q in (t, t + 1 / 60, t + 2 / 60): r.append(z.at(q, False)); r[-1] = r[-1][0][m]
    v1, v2 = r[1] - r[0], r[2] - r[1]; s = np.linalg.norm(v1, axis=1); c = np.linalg.norm(v2 - v1, axis=1); i, j = int(s.argmax()), int(c.argmax()); big = np.bincount(F, c > .03, z.n) > 0
    return t, s[i], O[z.obj[F[i]]]['name'], c[j], O[z.obj[F[j]]]['name'], int(big.sum()), float(z.rad[big].max()) if big.any() else 0., bool(np.isfinite(r[0]).all())
if __name__ == '__main__':
    with Pool(int(sys.argv[5]) if len(sys.argv) > 5 else 12) as p: R = p.map(one, np.arange(a, b, e), chunksize=2)
    print(sys.argv[1], 'finite', all(r[-1] for r in R)); print(' fastest:', *[f'{r[0]:.2f}s {r[1] * 1000:.0f}mm {r[2]}' for r in sorted(R, key=lambda r: -r[1])[:6]], sep='\n   ')
    print(' most sudden (change of speed from one picture to the next):', *[f'{r[0]:.2f}s {r[3] * 1000:.0f}mm {r[4]}; {r[5]} pieces over 30 mm, largest radius {r[6]:.2f} m' for r in sorted(R, key=lambda r: -r[3])[:10]], sep='\n   ')
