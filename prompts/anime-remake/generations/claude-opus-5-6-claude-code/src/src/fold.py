"""fold.py [t0 t1] [degrees] : elbows and knees that are folded tighter than flesh and gauntlets let them (inner angle under so many degrees: 42 for elbows, 32 for knees), with the hand's place in the frame of the chest"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fight
a = [float(x) for x in sys.argv[1:]]
t0, t1 = (a + [0, 41])[:2] if len(a) >= 2 else (0, 41)
H = fight.hero(); M = fight.master(H)
def ang(a, b, c):
    u, v = a - b, c - b
    return np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
for A in (H, M):
    R = {}
    for f in range(int(t0 * 24), min(984, int(t1 * 24) + 1)):
        _, P = A.film(f)
        for s in 'lr':
            R.setdefault(('elbow ' + s, 42), []).append((f, ang(P['upperarm_' + s], P['lowerarm_' + s], P['hand_' + s]), np.linalg.norm(P['hand_' + s] - P['upperarm_' + s])))
            R.setdefault(('knee ' + s, 32), []).append((f, ang(P['thigh_' + s], P['calf_' + s], P['foot_' + s]), np.linalg.norm(P['foot_' + s] - P['thigh_' + s])))
    for (n, lim), L in R.items():
        run = []
        for q in L + [(99999, 999, 0)]:
            if q[1] < lim:
                run.append(q)
            elif run:
                w = min(run, key=lambda z: z[1])
                print('%6.2f %6.2f  %-6s %-8s inner angle %2.0f at %.2f, end to end %.2f m' % (run[0][0] / 24, run[-1][0] / 24, A.kind, n, w[1], w[0] / 24, w[2])); run = []
