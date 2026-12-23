"""The seeds as dots from the real camera, without Blender. python src/meadow_dots.py <cache> out.jpg columns frame frame ...  (THIN = every how many seeds the simulation kept)"""
import numpy as np, cv2, sys, os
C, o, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); cam = np.load(C + "/camera.npz"); W, H = 640, 360; th = float(os.environ.get("THIN", 1)); L = []; M = np.load(C + "/motion.npz")["M"]
for f in map(int, sys.argv[4:]):
    z = np.load(f"{C}/burst/{f:04d}.npz"); R, c = cam["R"][f], cam["pos"][f]; pr = lambda P: (P - c) @ R; q = pr(z["p"]); d = -q[:, 2]; k = d > .15; x = W / 2 + 26 / 36 * W * q[k, 0] / d[k]; y = H / 2 - 26 / 36 * W * q[k, 1] / d[k]; im = np.zeros((H, W), np.float32); fly = z["fly"][k]; d = d[k]; a = (.0085 * 26 / 36 * W / d) ** 2 * 3.14 * .30
    i = (x >= 1) & (x < W - 1) & (y >= 1) & (y < H - 1); np.add.at(im, (y[i].astype(int), x[i].astype(int)), np.minimum(a[i], 3) * th * np.where(fly[i], 1, .35)); im = cv2.GaussianBlur(im, (0, 0), .8); g = np.clip(np.array([25, 60, 45])[None, None] + im[..., None] * 200, 0, 255).astype(np.uint8)
    p = pr(M[f, :, :, 3]); p = p[-p[:, 2] > .1]
    for a_, b_ in zip(W / 2 + 26 / 36 * W * p[:, 0] / -p[:, 2], H / 2 - 26 / 36 * W * p[:, 1] / -p[:, 2]): cv2.circle(g, (int(np.clip(a_, -99, 999)), int(np.clip(b_, -99, 999))), 2, (60, 120, 255), -1)
    cv2.putText(g, f"{f} {f / 30:.1f}s air {int(fly.sum() * th)}", (6, 16), 0, .45, (255, 255, 255), 1, cv2.LINE_AA); L.append(g)
while len(L) % n: L.append(L[-1] * 0)
cv2.imwrite(o, np.concatenate([np.concatenate(L[i:i + n], 1) for i in range(0, len(L), n)]), [1, 88])
