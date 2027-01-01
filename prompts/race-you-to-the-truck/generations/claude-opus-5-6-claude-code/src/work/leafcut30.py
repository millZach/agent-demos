"""outlines of the scanned leaves (ambientCG LeafSets, CC0): python leafcut30.py -> cache/leafcut30.npz"""
import cv2, numpy as np, sys
D = "/root/collie/dl/leaf/LeafSet%s/LeafSet%s_2K-JPG_%s.jpg"; out = {}; k = 0
for st, cm in (("021", 15.), ("027", 14.), ("028", 9.), ("011", 9.), ("030", 11.)):
    o = cv2.imread(D % (st, st, "Opacity"), 0); h, w = o.shape; m = (o > 110).astype(np.uint8); n, lab, stat, cen = cv2.connectedComponentsWithStats(m, connectivity=8); big = [i for i in range(1, n) if stat[i, 4] > 5000]; med = np.median([max(stat[i, 2], stat[i, 3]) for i in big])
    for i in big:
        q = (lab == i).astype(np.uint8); x, y, bw, bh, ar = stat[i]; sz = max(bw, bh); d = cv2.distanceTransform(q, cv2.DIST_L2, 5); c, _ = cv2.findContours(q, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(c, key=len); c = cv2.approxPolyDP(c, .0075 * sz, True)[:, 0].astype(float)
        body = cv2.morphologyEx(q, cv2.MORPH_OPEN, np.ones((int(.05 * sz) | 1,) * 2, np.uint8)); by, bx = np.nonzero(body); g = sz / 9; gx, gy = np.meshgrid(np.arange(x + g / 2, x + bw, g), np.arange(y + g / 2, y + bh, g)); gx, gy = gx.ravel(), gy.ravel(); ins = d[gy.astype(int).clip(0, h - 1), gx.astype(int).clip(0, w - 1)] > .035 * sz; P = np.stack([gx[ins], gy[ins]], 1); cx, cy = bx.mean(), by.mean(); ys, xs = np.nonzero(q); far = np.argmax((xs - cx) ** 2 + (ys - cy) ** 2) if body.any() else 0; sv = np.array([xs[far] - cx, ys[far] - cy])
        s = cm / 100 / med; T = lambda a: np.stack([(a[:, 0] - cx) * s, -(a[:, 1] - cy) * s], 1); uv = lambda a: np.stack([a[:, 0] / w, 1 - a[:, 1] / h], 1); out.update({"c%d" % k: T(c), "cu%d" % k: uv(c), "p%d" % k: T(P), "pu%d" % k: uv(P), "s%d" % k: np.array([sv[0], -sv[1]]) / np.hypot(*sv), "t%d" % k: st}); print(st, k, "outline", len(c), "inside", len(P), "%.0f cm" % (sz * s * 100)); k += 1
np.savez("/root/collie/cache/leafcut30.npz", n=k, **out)
