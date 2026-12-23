"""Where every standing head is in our picture between 58.4 and 64 s. python lead/heads.py   u, v: 0 = left / top, 1 = right / bottom"""
import sys, math, numpy as np
sys.path.insert(0, "src"); import eyes
STAND = {5: (0, 3.55), 4: (1.10, 3.30), 3: (1.86, 2.50), 2: (2.02, 1.42), 6: (-.98, 3.30), 7: (-1.48, 2.92), 8: (-1.90, 1.55), 9: (-1.30, .20), "man": (.80, 1.42)}
Z = {5: (1.38, 1.60), "man": (1.52, 1.80)}
def uv(t, p):
    e = eyes.eye(t); m = np.array(e["m"], float); q = np.linalg.inv(m) @ np.array([*p, 1.]); f = .5 / math.tan(math.radians(e["hfov"]) / 2)
    return None if q[2] > -.05 else (.5 + f * q[0] / -q[2], .5 - f * 16 / 9 * q[1] / -q[2])
for t in (58.4, 58.7, 58.9, 59.5, 60.0, 60.5, 61.0, 61.5, 62.0, 62.5, 62.9, 63.1, 63.3, 63.5, 63.7, 63.9, 64.1, 64.3, 64.5):
    q = min(1, max(0, (t - 63.05) / 1.2)); q = q ** 3 * (q * (q * 6 - 15) + 10); STAND["man"] = (.80 + .257 * q, 1.42 - 1.018 * q); Z["man"] = (1.52 - .86 * q, 1.80 - .88 * q)
    e = eyes.eye(t); row = f"{t:5.1f} yaw {e['yaw']:5.1f} pitch {e['pitch']:5.1f} hfov {e['hfov']:4.0f} |"
    for k, (x, y) in STAND.items():
        lo, hi = Z.get(k, (1.46, 1.72)); a, b = uv(t, (x, y, lo)), uv(t, (x, y, hi))
        if a and b and -.02 < a[0] < 1.02:
            row += f" {k}: u {a[0]:.2f} chin {a[1]:.2f} top {b[1]:.2f}{'' if b[1] > 0 else ' CUT'} |"
    print(row)
