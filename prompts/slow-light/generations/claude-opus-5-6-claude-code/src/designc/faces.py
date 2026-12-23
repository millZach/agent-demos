"""How a giant's face stands in the film, picture by picture: where the nearer eye is, how far it is, how many points of 1920 it smears while the picture is taken (under 5 sharp, over 10 no longer to be read), how the head is turned to us (0 = it points its nose at us), how open its fans are (1 = spread), and whether the nearer eye is turned to us.
  python designc/faces.py hero 285 326 1 ../prev1        (giant, first and last picture, step, folder of the film; about 10 s)"""
import sys, pathlib, numpy as np
from concurrent.futures import ProcessPoolExecutor
A = sys.argv[1:] + ["", "", "", "", ""]; NAME, F0, F1, STEP = A[0] or "hero", int(A[1] or 1), int(A[2] or 430), int(A[3] or 6); R = pathlib.Path(A[4] or pathlib.Path(__file__).resolve().parent.parent).resolve(); sys.path[:0] = [str(R), str(R / "src"), str(R / "take")]
import path
from giant import api as G
K = 2.0      # the film looks 90 degrees wide
def see(t, X): M = np.asarray(path.matrix(t), float); v = (X - M[:3, 3]) @ M[:3, :3]; z = -v[2]; return np.array([(v[0] / z / K + .5) * 1920, (.5 - v[1] / z / K * 16 / 9) * 1080]), z > .1
def one(F):
    g = G.Giant(NAME, body="mid", look="a") if G.LEVEL[NAME][0] == "near" else G.Giant(NAME); E = np.asarray(g.z["eyes"], float).reshape(2, -1); head = g.bones.index("head"); f = np.asarray(g.b["fh"], float); poll = np.asarray(g.b["poll"], float); V = np.vstack([E[:, :3], E[:, :3] + E[:, 4:7], poll, poll + f]).astype(np.float32); W = np.full((len(V), 1), head, np.int64); out = []
    for i in F:
        t = (i - 1) / 30; e = np.asarray(path.matrix(t), float)[:3, 3]; T = G.moments(g, t, e); k, r = g.mv.when(g.near(V, T)); P = g.mv.skin(k, r, V, W, np.ones((len(V), 1), np.float32)).astype(float); d = [np.linalg.norm(P[j] - e) for j in (0, 1)]; j = int(np.argmin(d)); u = lambda v: v / np.linalg.norm(v); ang = lambda a, b: np.degrees(np.arccos(np.clip(u(a) @ u(b), -1, 1)))
        def slide(s): k2, r2 = g.mv.when(g.near(V, G.moments(g, t + s, np.asarray(path.matrix(t + s), float)[:3, 3]))); return P[j]
        (p, ok), (a, _), (b, _) = see(t, P[j]), see(t - 1 / 120, P[j]), see(t + 1 / 120, P[j]); fan = [1 - float(np.ravel(g.mv.drive("fan" + q, k[:1], r[:1]))[0]) for q in "LR"]; out.append((i, t, *p, ok and 0 < p[0] < 1920 and 0 < p[1] < 1080, d[j], np.linalg.norm(b - a), ang(P[5] - P[4], e - P[4]), ang(P[2 + j] - P[j], e - P[j]), *fan, float(np.median(g.near(V, T)))))
    return out
if __name__ == "__main__":
    F = list(range(F0, F1 + 1, STEP))
    with ProcessPoolExecutor(6) as ex: Q = sorted(sum(ex.map(one, [F[k::6] for k in range(6) if F[k::6]]), []))
    print(f"{NAME}   picture  time   eye at        away   smear   head turned from us   eye turned from us   fans open L R   own time")
    for i, t, x, y, ok, d, s, h, q, l, r, own in Q: print(f"{'' if ok else '(outside) ':10s} {i:5d}  {t:5.2f}  {x:5.0f},{y:4.0f}  {d:5.1f} m  {s:4.0f}  {h:14.0f}  {q:19.0f}  {l:14.2f} {r:.2f} {own:10.2f}  {'#' * int(s / 2)}")
