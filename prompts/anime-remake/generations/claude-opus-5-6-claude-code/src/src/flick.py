"""flick.py [t0 t1] : hands that whip round too fast. Change of bend, side and roll of every wrist from one picture to the next, straight from the keys, no Blender.
A real wrist does about 1000 degrees a second in a blow (40 per picture), the forearm turns at up to 1500 (60 per picture). Also lists hands that tremble: bend or roll going to and fro within three pictures"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fight, wrist
from motion import FPS
MOST = dict(bend=34, side=20, roll=52)
a = [float(x) for x in sys.argv[1:]]
t0, t1 = a[:2] if len(a) > 1 else (0, fight.END)
H = fight.hero(); MA = fight.master(H)
F = np.arange(int(round(t0 * FPS)), min(int(round(t1 * FPS)), int(fight.END * FPS) - 1) + 1)
n = 0
for who, A in (('hero', H), ('master', MA)):
    T = wrist.table(A, F)
    cut = [any(f0 / FPS < c + 1e-6 and f1 / FPS >= c - 1e-6 for c in A.cuts) for f0, f1 in zip(F[:-1], F[1:])]
    for s in 'lr':
        X = np.diff(T[s], axis=0)
        X[:, 2] = (X[:, 2] + 180) % 360 - 180
        X[np.array(cut)] = 0
        for j, k in enumerate(('bend', 'side', 'roll')):
            i = np.where(np.abs(X[:, j]) > MOST[k])[0]
            for g in (np.split(i, np.where(np.diff(i) > 1)[0] + 1) if len(i) else []):
                n += 1
                print('%6.2f %6.2f  %-6s %s %-4s %s' % (F[g[0]] / FPS, F[g[-1] + 1] / FPS, who, s, k, ' '.join('%.0f' % v for v in T[s][max(0, g[0] - 1):g[-1] + 4, j])))
            b = np.where((X[:-1, j] * X[1:, j] < 0) & (np.minimum(abs(X[:-1, j]), abs(X[1:, j])) > (9 if j < 2 else 14)))[0]
            for q in b:
                n += 1
                print('%6.2f         %-6s %s %-4s to and fro %s' % (F[q + 1] / FPS, who, s, k, ' '.join('%.0f' % v for v in T[s][max(0, q - 1):q + 5, j])))
print(n, 'places')
