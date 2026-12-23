"""Which seed balls are bare after the fall, from above. python src/meadow_heads.py <cache> out.jpg: white = full, orange = half, dark = bare; blue line = the chest"""
import sys, numpy as np, cv2; sys.path.insert(0, "src"); import meadow_field as F, skeleton as S
C, o = sys.argv[1:3]; L = F.clock_layers(); z = np.load(C + "/burst_heads.npz"); M = np.load(C + "/motion.npz")["M"]; cam = np.load(C + "/camera.npz")["pos"]; k = 42; im = np.full((int(9 * k), int(28 * k), 3), (40, 80, 50), np.uint8); px = lambda x, y: (np.round((np.asarray(y) - 52) * k).astype(int), np.round((np.asarray(x) + 5) * k).astype(int))
gone = z["frame"] < 1300; U, V = px(L.x, L.y)
for u, v, g, l, b in zip(U, V, gone, z["left"], L.bare):
    if 0 <= u < im.shape[1] and 0 <= v < im.shape[0] and b > .22: cv2.circle(im, (int(u), int(v)), 3, (245, 245, 245) if not g else ((60, 150, 240) if l > .3 else (20, 30, 20)), -1)
u, v = px(M[540:700, S.INDEX["chest"], 0, 3], M[540:700, S.INDEX["chest"], 1, 3]); cv2.polylines(im, [np.stack([u, v], -1)], False, (255, 120, 40), 2); u, v = px(cam[1330, 0], cam[1330, 1]); cv2.drawMarker(im, (int(u), int(v)), (0, 0, 255), 0, 20, 3); cv2.imwrite(o, im); print("camera at 1330", cam[1330].round(2), "full", int((~gone).sum()), "gone", int(gone.sum()))
