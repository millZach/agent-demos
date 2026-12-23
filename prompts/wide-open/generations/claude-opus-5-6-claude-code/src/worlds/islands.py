"""Where does a petal poke through its neighbour, as our eyes see it? Laptop, no Blender: python worlds/islands.py [first last step]. Draws who is in front in every point of the picture; a small spot of one petal that lies inside another petal is a poke.
Prints own frame, size of the spot (points of a 480 wide picture), where (parts of the picture), which petal (ring, i) shows inside which."""
import math, os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/src", H + "/worlds", H + "/time"]
import cuts; cuts.stub()
import numpy as np, cv2, bloom as B, flower as F, drawcam
W, HH = 480, 270; U, V = np.meshgrid(np.linspace(-1, 1, 161), np.linspace(.005, 1, 300)); su, sv = U.ravel(), V.ravel()


def look(f, rings=9):
    t = f / 60; g, hf = drawcam.cam(t); s = W / 2 / math.tan(math.radians(hf) / 2); zb = np.full(HH * W, 1e9); ident = np.full(HH * W, -1); PL = [p for p in F.petal_list() if p["ring"] < rings]
    for n, p in enumerate(PL):
        a = F.age(p["ring"], t)
        if a < -.3 or F.reach(a) > 9: continue
        q = F.sheet(su, sv, max(F.shape_age(p["ring"], t, p["i"]), 0) * F.LATE[p["var"]], 4 * p["ring"] + p["var"], p["lay"]); M = np.asarray(F.petal_matrix(p, t)); X = q @ M[:3, :3].T + M[:3, 3]; X = (np.stack([X[:, 0], -X[:, 2], X[:, 1]], 1) - g[:3, 3]) @ g[:3, :3]
        z = X[:, 1]; ok = z > .02; x = np.round(W / 2 + s * X[:, 0] / np.maximum(z, .02)).astype(int); y = np.round(HH / 2 - s * X[:, 2] / np.maximum(z, .02)).astype(int); ok &= (x >= 0) & (x < W) & (y >= 0) & (y < HH); k, zz = (y * W + x)[ok], z[ok]; best = np.full(HH * W, 1e9); np.minimum.at(best, k, zz)
        b = cv2.erode(best.reshape(HH, W).astype(np.float32), np.ones((3, 3))).ravel(); c = cv2.dilate((best < 1e8).reshape(HH, W).astype(np.uint8), np.ones((3, 3))); c = cv2.erode(c, np.ones((3, 3))).ravel() > 0; best = np.where(best < 1e8, best, np.where(c, b, 1e9)); m = best < zb; zb[m] = best[m]; ident[m] = n
    I = ident.reshape(HH, W); out = []
    for n in np.unique(I):
        if n < 0: continue
        N, L, st, ce = cv2.connectedComponentsWithStats((I == n).astype(np.uint8), connectivity=8)
        for c in range(1, N):
            if st[c, 4] < 5 or st[c, 4] > 1500: continue
            ring = (cv2.dilate((L == c).astype(np.uint8), np.ones((5, 5))) > 0) & (L != c); v, k = np.unique(I[ring], return_counts=True); j = k.argmax()
            if v[j] >= 0 and k[j] > .93 * k.sum(): out.append((int(st[c, 4]), round(ce[c][0] / W, 2), round(ce[c][1] / HH, 2), (PL[n]["ring"], PL[n]["i"]), (PL[v[j]]["ring"], PL[v[j]]["i"])))
    return f, sorted(out, reverse=True)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    A = [int(a) for a in sys.argv[1:]] or [2440, 2610, 3]
    with ProcessPoolExecutor(8) as e: R = list(e.map(look, range(*A)))
    for f, o in R:
        if o: print(f, o[:5])
    print("all spots", sum(x[0] for _, o in R for x in o), "in", sum(bool(o) for _, o in R), "of", len(R), "pictures")
