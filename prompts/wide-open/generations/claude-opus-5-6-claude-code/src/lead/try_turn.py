"""Compare versions of the turn to the stranger (3 to 5.7 s): speed of the turn and where his head stands in the picture. Laptop, numpy only."""
import sys, os, math, numpy as np
H = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [H + "/src"]
import eyes
HEAD = np.array([float(x) for x in (sys.argv[1].split(",") if len(sys.argv) > 1 else ("1.02", ".33", ".80"))])
V = {
 "now": None,
 "face": [(3.22, 14, 12, .3, .003, .035, .843, 62, 3.6, 4), (3.62, 35.4, 2.5, .9, .007, .045, .821, 62, 1.7, 4), (4.05, 54.5, -3.5, 1.2, .010, .045, .821, 62, 1.0, 4), (4.45, 58, -4, 1.1, .010, .045, .821, 62, 1.0, 4), (4.85, 45.2, -3.7, .8, .009, .045, .821, 62, 1.5, 4), (5.27, 18.6, -3, .3, .004, .045, .821, 62, 3.5, 4)],
 "even": [(3.125, 9.5, 16, .2, .002, .024, .852, 62, 4.2, 4), (3.51, 29.5, 7, .7, .006, .040, .833, 62, 2.0, 4), (3.895, 49.5, -1.5, 1.05, .009, .045, .823, 62, 1.1, 4), (4.26, 58, -4, 1.1, .010, .045, .821, 62, 1.0, 4), (4.42, 58, -4, 1.1, .010, .045, .821, 62, 1.0, 4), (4.78, 48.5, -3.8, .85, .009, .045, .821, 62, 1.5, 4), (5.14, 27.5, -3.3, .45, .005, .045, .821, 62, 3.0, 4), (5.50, 6.5, -2.8, .1, .001, .045, .820, 62, 3.6, 4)],
 "soft": [(3.18, 13.5, 13, .3, .003, .032, .846, 62, 3.6, 4), (3.60, 35, 3.5, .8, .007, .043, .826, 62, 1.7, 4), (4.02, 53.5, -3, 1.1, .010, .045, .821, 62, 1.0, 4), (4.38, 58.5, -4, 1.1, .010, .045, .821, 62, 1.0, 4), (4.80, 46.5, -3.8, .8, .009, .045, .821, 62, 1.5, 4), (5.26, 20.5, -3.1, .3, .004, .045, .821, 62, 3.5, 4)],
}
def rows(v):
    if v is None: return eyes.ROOM_A
    return [r for r in eyes.ROOM_A if r[0] < (2.8 if v[0][0] < 3.15 else 3.2)] + v + ([(5.86, -3.2, -2.8, 0, 0, .046, .820, 62, 3.6, 4)] if v[-1][0] > 5.4 else []) + [r for r in eyes.ROOM_A if r[0] > (6 if v[-1][0] > 5.4 else 5.31)]
for n, v in V.items():
    p = eyes._Path(rows(v)); T = np.arange(2.6, 6.4, 1 / 60); a = np.array([p.at(t)[:3] for t in T]); w = np.hypot(np.gradient(a[:, 0], 1 / 60) * np.cos(np.radians(a[:, 1])), np.gradient(a[:, 1], 1 / 60)); acc = np.abs(np.gradient(w, 1 / 60))
    print(n, f"fastest {w.max():.0f} deg/s at {T[w.argmax()]:.2f} s, hardest start {acc.max():.0f}", " ".join(f"{t:.1f}:{w[int((t - 2.6) * 60 + .5)]:.0f}" for t in np.arange(2.8, 6.3, .2)))
    out = []
    for t in np.arange(3.8, 5.21, .1):
        q = p.at(t); d = HEAD - np.array(q[3:6]); yaw = math.degrees(math.atan2(d[0], d[1])) - q[0]; out.append(f"{t:.1f}:{.5 + .5 * math.tan(math.radians(yaw)) / math.tan(math.radians(q[6] / 2)):.2f}")
    print("   head at", " ".join(out))
