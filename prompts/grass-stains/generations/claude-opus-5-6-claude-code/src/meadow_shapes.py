"""Quick look at the plant shapes without Blender: painter's drawing, side view. python src/meadow_shapes.py -> shapes.jpg"""
import numpy as np, cv2, meadow_geo as geo
COL = np.array([(60, 130, 45), (190, 160, 90), (170, 130, 100), (240, 200, 10), (235, 230, 215), (190, 70, 120), (150, 60, 40), (45, 110, 40), (110, 140, 60), (60, 45, 30), (80, 55, 35)], float)[:, ::-1]
W, H, PX = 300, 330, 480.0
def cell(g, label):
    im = np.full((H * 2, W * 2, 3), 245, np.uint8); V = g["V"]; F = [(q, m) for q, m in zip(g["Q"], g["MQ"])] + [(q, m) for q, m in zip(g["T"], g["MT"])]; dep = np.array([V[q, 0].mean() for q, _ in F]); L = np.array([.5, .4, .77])
    for i in np.argsort(dep):
        q, m = F[i]; P = V[q]; n = np.cross(P[1] - P[0], P[2] - P[0]); n = n / max(np.linalg.norm(n), 1e-12); s = .45 + .55 * abs(n @ L); c = COL[m] * s
        if m in (geo.BLADE, geo.LEAF): d = g["C"][q[0], 2]; c = c * (1 - d) + COL[1] * s * d
        cv2.fillPoly(im, [np.round(np.stack([W + P[:, 1] * PX * 2, H * 2 - 20 - P[:, 2] * PX * 2], -1) * 8).astype(np.int32)], c.tolist(), cv2.LINE_AA, 3)
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA); cv2.putText(im, label, (6, 16), 0, .45, (0, 0, 0), 1, cv2.LINE_AA); return im
R = [[cell(geo.tuft(1, k, bend=b), f"tuft {k} bend {b}") for k in range(5)] for b in (.15, .9)] + [[cell(geo.tuft(1, k, bend=.1, press=1.0, pdir=(0, 1)), f"tuft {k} pressed") for k in range(5)]] + [[cell(geo.heads(s, 0, bend=.3), f"heads {s}") for s in range(5)], [cell(geo.herb(s, bend=.3), f"herb {s}") for s in (0, 3, 5, 7, 10)], [cell(geo.flower(s, 0, bend=.3), f"flower {s}") for s in (0, 3, 5, 8, 10)], [cell(geo.patch(1, .15, 84, 1.45, 4, bend=.4), "patch 1"), cell(geo.patch(21, .3, 120, 2.7, 3, bend=.4), "patch 2"), cell(geo.clockstem(1, bend=.4), "clock stem"), cell(geo.clockstem(51, bend=.4, n=11, R=.2), "clock group"), cell(geo.heads(1, 1, bend=.3), "heads far")]]
cv2.imwrite("shapes.jpg", np.concatenate([np.concatenate(r, 1) for r in R]), [1, 88])
