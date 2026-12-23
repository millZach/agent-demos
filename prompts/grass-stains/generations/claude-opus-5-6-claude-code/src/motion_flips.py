"""Grass Stains: where does a limb turn suspiciously fast? python motion_flips.py [a b]: solves only the run (0 s to the trip) and lists the worst turns and reach misses."""
import numpy as np, sys
from motion_lib import *
def flips(M, t0=0., top=14, parts=None, lim=1500):
    out = []
    for p in parts or BIG:
        R = M[:, S.INDEX[p], :, :3]; w = np.degrees(np.linalg.norm(rotvec(tr(R[:-1]) @ R[1:]), axis=1)) * HZ; al = np.abs(np.diff(w)) * HZ
        while w.max() > lim: i = int(w.argmax()); out.append((round(float(w[i])), p, round(t0 + i / HZ, 2))); w[max(0, i - 14):i + 15] = 0
    return sorted(out, reverse=True)[:top]
if __name__ == "__main__":
    import motion_run as RU
    t, C, g, inf = RU.build(); root, L, miss = solve(C); M = fk(root, L); k = t < 19.03
    for q in flips(M[k]): print(*q, end=" | ")
    print()
    for nm, m in miss.items(): m = m * k; print(nm, "worst reach miss", round(float(m.max()), 3), "at", round(float(t[m.argmax()]), 2), "samples over 5 mm", int((m > .005).sum()))
    i = int(19.0 * HZ); hip = C["pel_p"] + ap(C["pel_R"], np.broadcast_to(PV["thigh_R"] - PV["pelvis"], (len(t), 3)))
    for j in (i - 6, i - 2, i, i + 2, i + 6, i + 12): p = C["pel_p"][j]; print("t %.3f pelvis %s above soil %.3f vel %s; hip to foot %s length %.3f of %.3f; foot above soil %.3f" % (t[j], np.round(p, 3), p[2] - TR.height(p[0], p[1]), np.round(g["v"][j], 2), np.round(C["foot_p_R"][j] - hip[j], 3), np.linalg.norm(C["foot_p_R"][j] - hip[j]), LEGMAX, C["foot_p_R"][j][2] - TR.height(*C["foot_p_R"][j][:2])))
    k = [k for k in g["plants"] if abs(k["on"] - 19) < .01][0]; print({a: (np.round(b, 3) if not isinstance(b, str) else b) for a, b in k.items()}, "lead leg yaw", inf["iT"])
    np.savez("run_tmp.npz", M=M[::SUB].astype(np.float32), ear=np.zeros((len(M[::SUB]), 2, 3)))
    import motion_view as V
    if len(sys.argv) > 1: V.sheets(M[::SUB].astype(float), None, [(range(118, 178, 3), "r1.jpg", "side"), (range(236, 296, 3), "r2.jpg", "side"), (range(118, 178, 3), "r3.jpg", "qf")], 190, 200, 10)
