"""wrist.py [t0 t1] [all] : can a real arm do that? For both hands of both figures, straight from the keys, no Blender:
  bend   hand against forearm towards the palm (+) or the back of the hand (-); a palm strike reaches -70, relaxed is -35 to 40
  side   towards the thumb (+) or the little finger (-); real limits about 20 and 32
  roll   turn of the forearm from "thumb up": + palm up, - palm down; real limits about 85 each way, comfortable 60
prints the stretches outside of the comfortable range, worst value and when; `all` prints every picture. where(t) = share of the arm key that stands in the world"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motion import nz, FPS
D = 180 / np.pi
OK = dict(bend=(-50, 45), side=(-24, 16), roll=(-75, 75))
BAD = dict(bend=(-72, 65), side=(-34, 22), roll=(-92, 92))


def angles(A, M, pos, s):
    """bend, side, roll in degrees"""
    sg = 1 if s == 'l' else -1
    H = A.H
    sh, el, wr = pos['upperarm_' + s], pos['lowerarm_' + s], pos['hand_' + s]
    f = nz(wr - el)
    d0 = nz(H['middle_01_' + s] - H['hand_' + s])
    p0 = nz(np.cross(d0, H['index_01_' + s] - H['pinky_01_' + s])) * sg
    Mh = M['hand_' + s]
    d, p = Mh @ d0, Mh @ p0
    r = np.cross(p, d) * sg                                   # towards the thumb
    if r @ (Mh @ (H['index_01_' + s] - H['pinky_01_' + s])) < 0:
        r = -r
    bend = np.arctan2(-(f @ p), f @ d) * D
    side = -np.arcsin(np.clip(f @ r, -1, 1)) * D
    b = el - (sh + wr) / 2                                    # where the elbow points
    ax = nz(wr - sh)
    b = b - ax * (b @ ax)
    U = -b - f * (-b @ f)
    U = nz(U)
    out = np.cross(U, f) * sg                                 # away from the body's middle when the thumb points up
    # the turn of the hand without its bend: carry the thumb direction back to the forearm
    v = np.cross(d, f)
    sn, cs = np.linalg.norm(v), d @ f
    if sn > 1e-6:
        k = v / sn
        r = r * cs + np.cross(k, r) * sn + k * (k @ r) * (1 - cs)
    roll = np.arctan2(r @ out, r @ U) * D                     # thumb outward = palm up
    return bend, side, roll


def table(A, F):
    R = {s: [] for s in 'lr'}
    for f in F:
        M, pos = A.film(f)
        for s in 'lr':
            R[s].append(angles(A, M, pos, s))
    return {s: np.array(v) for s, v in R.items()}


if __name__ == '__main__':
    import fight
    a = [float(x) for x in sys.argv[1:] if x != 'all']
    t0, t1 = a[:2] if len(a) > 1 else (0, fight.END)
    H = fight.hero(); MA = fight.master(H)
    F = np.arange(int(round(t0 * FPS)), min(int(round(t1 * FPS)), int(fight.END * FPS) - 1) + 1)
    n = 0
    for who, A in (('hero', H), ('master', MA)):
        T = table(A, F)
        for s in 'lr':
            X = T[s]
            if 'all' in sys.argv:
                for f, x in zip(F, X):
                    print('%6.3f %-6s %s  bend %4.0f  side %4.0f  roll %4.0f' % (f / FPS, who, s, *x))
                continue
            for j, k in enumerate(('bend', 'side', 'roll')):
                x = X[:, j]
                e = np.maximum(OK[k][0] - x, x - OK[k][1])
                i = np.where(e > 0)[0]
                for g in (np.split(i, np.where(np.diff(i) > 1)[0] + 1) if len(i) else []):
                    w = g[np.argmax(e[g])]
                    hard = x[w] < BAD[k][0] or x[w] > BAD[k][1]
                    n += hard
                    print('%6.2f %6.2f  %-6s %s %-4s %5.0f at %6.2f  %s' % (F[g[0]] / FPS, F[g[-1]] / FPS, who, s, k, x[w], F[w] / FPS, '  IMPOSSIBLE' if hard else ''))
    print(n, 'stretches no real arm can do')
