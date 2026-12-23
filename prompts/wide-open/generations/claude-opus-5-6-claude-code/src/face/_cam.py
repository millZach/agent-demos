"""which turn of our eyes brings the stranger of the morning into the picture, and how fast it is. numpy only"""
import sys, math
sys.path[:0] = ["src"]
import numpy as np, eyes
R = eyes.ROOM_A[:]; HEAD = np.array([.954, .369, .828])
def run(name, rows):
    eyes.ROOM_A[:] = rows; eyes._paths.clear(); T = np.arange(2.6, 6.8, 1 / 60); M = np.array([eyes.eye(t)["m"][:3, :3] for t in T]); D = np.einsum("nji,njk->nik", M[:-1], M[1:]); w = np.degrees(np.arccos(np.clip((np.trace(D, axis1=1, axis2=2) - 1) / 2, -1, 1))) * 60; a = T[:-1] < 4.4
    print(name, "in %.0f deg/s, out %.0f at %.2f" % (w[a].max(), w[~a].max(), T[:-1][~a][w[~a].argmax()]))
    for t in (3.5, 3.6, 3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9, 5.0, 5.1):
        e = eyes.eye(t); q = np.linalg.inv(e["m"]) @ np.r_[HEAD, 1]; f = .5 / math.tan(math.radians(e["hfov"] / 2)); print(" %.1f:%.2f" % (t, .5 + f * q[0] / -q[2]), end="")
    print("   yaw at 4.3 %.0f, distance %.2f" % (eyes.eye(4.3)["yaw"], np.linalg.norm(HEAD - eyes.eye(4.3)["pos"])))
run("now", R)
swap = lambda new, a, b: sorted([r for r in R if not a < r[0] < b] + new)
z = lambda t, y, p, ro, fo: (t, y, p, ro, round(.010 * min(1, y / 50), 3), .045 - .01 * (t < 3.6), .821 if t > 3.6 else .843, 62, fo, 4)
for top, a in ((58, 0), (61, 0), (61, .06)):
    run(f"top {top} earlier in {a}", swap([z(3.22 - a, 14, 12, .3, 3.6), z(3.62 - a, .61 * top, 2.5, .9, 1.7), z(4.05 - a / 2, .94 * top, -3.5, 1.2, 1.0), z(4.45, top, -4, 1.1, 1.0), z(4.85, .78 * top, -3.7, .8, 1.5), z(5.27, .32 * top, -3, .3, 3.5)], 2.95, 5.5))
