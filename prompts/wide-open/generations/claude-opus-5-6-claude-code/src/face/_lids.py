"""Trial numbers: what the lids need so that they frame an iris that looks into the lens.   py/bin/python face/_lids.py hu hl"""
import sys; sys.argv, A = [sys.argv[0]], sys.argv
sys.path[:0] = ["face"]
from _gaze import *
hu, hl = [float(x) for x in A[1:3]]
def seen(t, M):
    C = path.cup(t)["m"][:3, 3]; k = .15 * g["drink"](t); u, v = np.array([1., 0, 0]), np.array([0, math.cos(k), -math.sin(k)]); O = path.CUP - np.array([0, 0, path.RB * 1.035 * math.sin(k)]); c, m = C - O, M - O; N = np.cross(u, v); S = np.zeros(2); ct, mt = np.array([c @ u, c @ v]), np.array([m @ u, m @ v]); cn, mn = c @ N, m @ N
    for _ in range(30):
        a, b = 1.33 / math.hypot(np.linalg.norm(S - ct), cn), 1 / math.hypot(np.linalg.norm(S - mt), mn); S = (a * ct + b * mt) / (a + b)
    P = O + u * S[0] + v * S[1]; d = P - M; return M + d * (1 + np.linalg.norm(C - P) / 1.33 / np.linalg.norm(d))
W = np.diag([1., .5, 1.]); B = np.array([[-3.59, 2.36, -.69], [-.99, -.68, 2.58]])
for f in (3320, 3336, 3345, 3354, 3366, 3380, 3390, 3398, 3402, 3404, 3406, 3408):
    t = f / 60; H = g["head"](t) @ acting.tip(t); P = (np.linalg.inv(H) @ np.r_[seen(t, H[:3, 3]), 1])[:3]; Q = (np.linalg.inv(H) @ np.r_[path.cup(t)["m"][:3, 3], 1])[:3]; el = math.degrees(math.atan2(P[2], P[1])); e2 = math.degrees(math.atan2(Q[2], Q[1])); v = acting.face("us", t); m = .5 * (v["smile_r"] + v["smile_l"]); b = .5 * (v["brow_r"] + v["brow_l"]); c = 12.4 * math.sin(math.radians(el))
    x0 = np.array([v.get("down", 0), v.get("wide", 0), v["squint"]]); r0 = np.array([3.6 - .13 * m + .68 * b, -5.65 + 2.53 * m]); now = r0 + B @ x0; want = np.array([c + hu, max(c - hl, -9.)]); x = x0 + W @ B.T @ np.linalg.solve(B @ W @ B.T, want - now)
    print(f"{f}: look {el:6.1f} (straight line {e2:6.1f}) | iris {c:5.1f} | lids now {now.round(1)} want {want.round(1)} | down {x0[0]:.2f}>{x[0]:.2f} wide {x0[1]:.2f}>{x[1]:.2f} squint {x0[2]:.2f}>{x[2]:.2f} smile {m:.2f}")
