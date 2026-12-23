"""The lifted foot over one step, in numbers: angles between shank, foot and toes, and how far heel, ball and toe tips are above the ground.   python designb/swing.py [F|H] [rows]"""
import math, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "designb"), str(ROOT / "giant"), str(ROOT)]
import gait; from reacher import Reacher
R = Reacher(); M = gait.mover(R, 2); W = gait.Way([(0, 0), (0, 40)], start=8.0); b = R.rig.b; s = gait.Stroll(M, W)
def bend(A, B):
    """Turn of B against A about the sideways axis, + = folded back (heel towards the shank)."""
    Q = A[:3, :3].T @ B[:3, :3]; return -math.degrees(math.atan2(-Q[1, 2], Q[2, 2]))
def row(q, t):
    P = M.pose(t, s.state(t), s); g = M.legs[q]; lo, fo, to = P.D["lo" + q], P.D["foot" + q], P.D["toes" + q]; f = s.track.at(q, t); pad = g["a"] + (0, -.44 if q[0] == "F" else -.40, -g["a"][2] + .03); tip = np.array(b["toes" + q]["tail"]) * (1, 1, 0) + (0, .10, .02)
    z = [P.world(P.at(n + q, p)[None])[0][2] - W.h(0, 0) for n, p in (("foot", pad), ("foot", g["ball"] * (1, 1, 0)), ("toes", tip))]; shank = -math.degrees(math.atan2(-lo[1, 2], lo[2, 2])); return dict(e=f["e"], shank=shank, foot=-math.degrees(math.atan2(-fo[1, 2], fo[2, 2])), ankle=bend(lo, fo), toes=bend(fo, to), heel=z[0], ball=z[1], tip=z[2], reach=P.soft["reach"][q], az=P.world(P.at("foot" + q, g["a"])[None])[0][2])
if __name__ == "__main__":
    for q in ("FL", "HL"):
        if len(sys.argv) > 1 and q[0] not in sys.argv[1]: continue
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 26; T0 = 3.1 * (M.beat[q] + 1); L = [row(q, T0 + e * 3.1) for e in np.linspace(.30, 1.02, n)]; print(q, "  e   shank   foot | foot-shank toes-foot | heel  ball  toe tip above ground | ankle height, reach")
        for r in L: print(f"   {r['e']:.3f} {r['shank']:6.1f} {r['foot']:6.1f} | {r['ankle']:6.1f} {r['toes']:6.1f} | {r['heel']:5.2f} {r['ball']:5.2f} {r['tip']:5.2f} | {r['az']:.2f} {r['reach']:.2f}")
        V = np.array([(lambda P: P.world([P.at("toes" + q, b["toes" + q]["tail"]), P.at("foot" + q, M.legs[q]["ball"]), P.at("foot" + q, M.legs[q]["a"] + (0, -.4, -.7)), P.at("lo" + q, M.legs[q]["k"])]))(M.pose(t, s.state(t), s)) for t in T0 + np.arange(0, 3.1, .02)]); v = np.linalg.norm(np.diff(V, axis=0), axis=2) / .02; print("   fastest (m/s, size 1): toe tip, ball, heel, knee", v.max(0).round(2))
        A = [row(q, T0 + e * 3.1) for e in np.linspace(0, 1, 90)]; print("   ankle bend", round(min(r["ankle"] for r in A), 1), "to", round(max(r["ankle"] for r in A), 1), " toes", round(min(r["toes"] for r in A), 1), "to", round(max(r["toes"] for r in A), 1), " lowest point", round(min(min(r["heel"], r["ball"], r["tip"]) for r in A), 3))
