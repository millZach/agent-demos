"""Our hand in numbers (no Blender): joint angles, height of the fingertips over the water, where palm and tips are in the picture, reach of the arm.   python space/check_hand.py"""
import sys; sys.path[:0] = ["space", "src"]
import numpy as np, sphand as S
P = S.P
for t in np.arange(31.95, 33.95, .15):
    p = S.pose(t); M = P.hand_matrix(t); w = S.wrist(t)[:3, 3]; q = lambda x: tuple(round(float(v), 2) for v in P.project(t, x)[:2]); s, x = P.along(t), float(P._x(t)); sh = P.frame_on_river(s - .015, x + .20, float(P._h(t)) - .19)[:3, 3]
    print(f"{t:.2f} knuckle bend {[round(p[f'pp{i}'][0]) for i in (2, 3, 4, 5)]}  tips mm {[round(S.tip(t, i)[2] * 1000) for i in (2, 3, 4, 5)]}  wrist {q(w)} palm {q(M[:3, 3])} tips {q(P.frame_on_river(*S.tip(t, 2))[:3, 3])} {q(P.frame_on_river(*S.tip(t, 5))[:3, 3])}  shoulder {q(sh)} arm {np.linalg.norm(sh - w):.2f}")
