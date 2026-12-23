"""Numbers on the moments that must hit a beat: python butterfly/beats.py. For each frame: wing angle, how far each upper side faces our eyes (1 = straight on, minus = we see the brown side), share of the picture the wings cover, middle of the wings in the picture."""
import math, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), "src")]
import numpy as np, eyes, perform
for name, t in (("opens", [6.85, 6.9, 6.917, 6.933, 6.95, 6.967, 6.983, 7.0, 7.017, 7.033, 7.05, 7.083, 7.117, 7.133, 7.167, 7.2, 7.25, 7.33, 7.5, 7.88, 8.3, 8.76]), ("our brow", [23.5, 23.6, 23.7, 23.8, 23.85, 23.9, 23.95, 24.0, 24.033, 24.05, 24.067, 24.083, 24.1, 24.133, 24.167, 24.2, 24.25, 24.3, 24.35, 24.4, 24.45, 24.5]), ("morning opens", [63.6, 63.7, 63.8, 63.9, 63.94, 64.0, 64.05, 64.2]), ("takes off", [67.7, 67.8, 67.9, 68.0, 68.1, 68.2, 68.25, 68.267, 68.283, 68.3, 68.317, 68.333, 68.35, 68.367, 68.383, 68.4, 68.45, 68.5, 68.55, 68.6, 68.7, 68.8])):
    print(name)
    for x in t:
        q = perform.pose(x); e = eyes.eye(x); E = np.linalg.inv(e["m"]); h = math.tan(math.radians(e["hfov"] / 2)); face, c, area = [], [], 0
        for sd, m in (("R", 1), ("L", -1)):
            for k, pt, a in (("F", (34, 10), .00145), ("H", (25, -24), .0014)):
                M = q["root"] @ q["parts"][f"{k}_{sd}"]; p = (M @ np.array([pt[0] * m * .001, pt[1] * .001, 0, 1]))[:3]; v = e["pos"] - p; d = np.linalg.norm(v); f = float(M[:3, 2] @ v / d); face.append(f); w = (E @ np.r_[p, 1])[:3]; z = max(-w[2], .02); c.append((w[0] / z / h, w[1] / z / h)); area += abs(f) * a / z**2 / (4 * h * h * .5625)
        c = np.mean(c, 0); print(f"  {x:7.3f}  wings {q['phi']:6.1f}   faces us: right {face[0]:5.2f} {face[1]:5.2f}  left {face[2]:5.2f} {face[3]:5.2f}   covers {min(area, 9.99) * 100:4.0f} %   at {c[0]:5.2f} {c[1]:5.2f}")
