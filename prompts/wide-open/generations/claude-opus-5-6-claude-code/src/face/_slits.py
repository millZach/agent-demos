"""Where trousers or skin show through the shirt, seen by the film's camera: trousers magenta, arms green, shirt grey. Processor, about 2 s a picture.
  py/bin/python face/_slits.py file.npz 3944,3954,... tag [width]"""
import math, sys, types
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/face", f"{HERE}/src"]
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
for m in ("bpy", "mathutils", "look", "build"): sys.modules[m] = types.ModuleType(m)
sys.modules["build"].G = sys.modules["build"].material = None
import eyes, quick, folds, manbody
B = np.load(sys.argv[1]); T = manbody.data("late")["T"]; w = int(sys.argv[4]) if len(sys.argv) > 4 else 960; h = w * 9 // 16; COL = dict(trousers=(1., .05, .8), armR=(.1, .9, .2), armL=(.1, .9, .2), handR=(.1, .9, .2), handL=(.1, .9, .2), footR=(.8, .8, .1), footL=(.8, .8, .1)); out = []
B = {k: B[k] for k in B.files}
for f in [int(x) for x in sys.argv[2].split(",")]:
    t = f / 60; i = int(np.argmin(np.abs(T - t))); e = eyes.eye(t); m = np.array(e["m"], float); p, r, u, fw = m[:3, 3], m[:3, 0], m[:3, 1], -m[:3, 2]; A = np.stack([r, u, fw]); k = w / 2 / math.tan(math.radians(e["hfov"]) / 2); img = np.zeros((h, w, 3)) + .02; zb = np.full((h, w), 99.)
    proj = lambda q: (lambda e: np.stack([w / 2 + k * e[..., 0] / np.maximum(e[..., 2], .02), h / 2 - k * e[..., 1] / np.maximum(e[..., 2], .02), e[..., 2]], -1))((q - p) @ A.T)
    for n in [str(x) for x in B["names"] if str(x) != "bust"]:
        if n in ("armL", "handL") and t > manbody.SWAP: continue
        X, F = B[n + "_x"][i:i + 1].astype("f4") * 1e-4, B[n + "_f"]
        if n in ("shirt", "trousers", "sleeveR", "sleeveL"):
            rest = B[n + "_r"].astype("f4"); more = folds.finer(np.stack([np.zeros(len(rest)), folds.rims(rest, F)[1], np.zeros(len(rest))], 1)[None].astype("f4"), F)[0][0][:, 1] if n == "shirt" else None; X, F2 = folds.finer(X, F); rest = folds.finer(rest[None], F)[0][0]; F = F2
            if n == "shirt": X = folds.shirt(X, F, rest, T[[i]], *folds.poses(B, np.array([i])), more)
        F = np.asarray(F, np.int64); F = np.concatenate([F, F[:, 2:]], 1) if F.shape[1] == 3 else F; P = X[0].astype(float) + np.array(manbody.MOVED["late"]); q = proj(P); ok = (q[F][:, :, 2] > .05).all(1); N = quick.normals(P, F); c = COL.get(n, (.55, .55, .6)); quick.tris(q, .25 + .75 * np.abs(N @ np.array([.5, -.4, .77])), np.tile(c, (len(P), 1)).astype(float), F[ok], img, zb)
    mag = (img[..., 0] > 2.5 * img[..., 1]) & (img[..., 2] > 2 * img[..., 1]); grey = (np.abs(img[..., 0] - img[..., 1]) < .03) & (img[..., 0] > .05); lab, nl = ndimage.label(mag); s = []
    for j in range(1, nl + 1):
        a = lab == j; ring = ndimage.binary_dilation(a, iterations=2) & ~a; share = grey[ring].mean()
        if share > .6 and a.sum() > 3: ys, xs = np.nonzero(a); s.append((int(a.sum()), int(xs.mean() * 1280 / w), int(ys.mean() * 1280 / w)))
    print(f, "trousers inside the shirt (size, x, y at 1280):", s or "none"); q = Image.fromarray((np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)); ImageDraw.Draw(q).text((8, 8), str(f), fill=(255, 255, 255)); out.append(q)
n = min(3, len(out)); S = Image.new("RGB", (w * n, h * ((len(out) + n - 1) // n))); [S.paste(q, (i % n * w, i // n * h)) for i, q in enumerate(out)]; S.save(f"{HERE}/look/face/slits_{sys.argv[3]}.jpg", quality=88)
