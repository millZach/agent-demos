"""pops.py [t0 t1] : does anything jump from one picture to the next? Straight from the keys, needs no Blender.
  flip   an elbow or knee swings round although its hand or foot hardly moves
  jerk   a hand, foot, head or hip changes its speed far more than in the pictures around it, away from blows and cuts"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fight
FPS = 24
HITS = [7.26, 9.21, 9.22, 11.40, 11.76, 13.56, 14.90, 14.92, 16.14, 16.76, 19.52, 19.68, 22.60, 25.50, 27.20, 28.30, 28.70, 29.12, 29.88, 31.58, 33.12]
H = fight.hero(); M = fight.master(H)
t0, t1 = (float(x) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (0, fight.END)
F = np.arange(int(t0 * FPS), int(t1 * FPS) + 1)
out = []
for who, A in (('hero', H), ('master', M)):
    P = [A.film(f)[1] for f in F]
    g = lambda b: np.array([np.asarray(p[b], float) for p in P])
    cuts = [c for c in A.cuts]
    far = lambda t, L, d: all(abs(t - x) > d for x in L)
    for s in '_l', '_r':
        for nm, a, b, c in (('elbow', 'upperarm', 'lowerarm', 'hand'), ('knee', 'thigh', 'calf', 'foot')):
            S, E_, W = g(a + s), g(b + s), g(c + s)
            de = np.linalg.norm(np.diff(E_ - S, axis=0), axis=1); dw = np.linalg.norm(np.diff(W - S, axis=0), axis=1)
            for i in np.where((de > .09) & (de > 1.6 * dw))[0]:
                t = F[i + 1] / FPS
                if far(t, cuts, .06):
                    out.append((t, who, nm + s, 'flip', de[i] * 100, dw[i] * 100))
    for b in ('pelvis', 'head', 'hand_l', 'hand_r', 'foot_l', 'foot_r'):
        p = g(b)
        acc = np.linalg.norm(p[2:] - 2 * p[1:-1] + p[:-2], axis=1)
        for i in range(len(acc)):
            t = F[i + 1] / FPS
            lo = acc[max(0, i - 5):i + 6]
            if acc[i] > .16 and acc[i] > 4.0 * np.median(lo) and far(t, cuts, .09) and far(t, HITS, .10):
                out.append((t, who, b, 'jerk', acc[i] * 100, np.median(lo) * 100))
out.sort()
for r in out:
    print('%6.2f %-7s %-8s %-5s %5.0f cm  (%.0f)' % r)
print(len(out), 'places')
