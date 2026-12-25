"""heights of the ways the eight of 1905 take over the roots: highest bark or ground under their feet -> share/folk_y1905_path.npz (k: rows of share of the way, x, y, z of the footing)"""
import numpy as np, sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film as FM, ground, folk, folk_past as P
from folk_tack import tree; from mathutils import Vector
ss = folk.ss; d = np.load("/root/work/holdstill/folk/out/led05_mesh.npz"); V, F = d["V"], d["F"]; m = (V[F].mean(1)[:, 2] < 4.5); u, G = np.unique(F[m], return_inverse=True); T = tree(V[u].astype(float), G.reshape(-1, 3)); out = {}
for k, (a, b, c, e, off) in folk.Y05.items():
    q = P.Y1905[k]; at = np.array(q["at"](), float); az, r = math.degrees(math.atan2(*at)), float(np.hypot(*at)); R = []; top = q["support"] + .25
    for s in np.linspace(0, 1, 401):
        p = FM.polar(az + off * float(ss(.08, 1.3, s) / ss(.08, 1.3, 1)), r + (6.6 - r) * float(ss(0, .32, s))); z = []
        for i, j in ((0, 0), (.09, 0), (-.09, 0), (0, .09), (0, -.09)): h = T.ray_cast(Vector((p[0] + i, p[1] + j, top)), Vector((0, 0, -1)), 6.); z.append(max(h[0][2] if h[0] is not None else -9., float(ground.height(p[0] + i, p[1] + j))))
        z = float(np.sort(z)[3]); top = max(top - .02, z + .7); R.append((s, *p, z))
    R = np.array(R); z = R[:, 3].copy()
    for _ in range(6): z[1:-1] = np.maximum(z[1:-1], 0 * z[1:-1] - 9) * .5 + .25 * (z[2:] + z[:-2])
    R[:, 3] = z; D = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R[:, 1:], axis=0), axis=1))]; out[str(k)] = np.c_[R, D / D[-1]]; print("WAY", k, "length %.1f" % D[-1], "height of the footing over the ground:", [round(float(x[3] - ground.height(x[1], x[2])), 2) for x in R[::20]])
np.savez("/root/work/holdstill/share/folk_y1905_path.npz", **out)
