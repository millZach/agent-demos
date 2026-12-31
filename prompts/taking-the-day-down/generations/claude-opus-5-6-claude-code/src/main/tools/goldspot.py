"""One crumple of silk above the lake mirrored the pale sky and looked like a hole (5.1 to 5.8 s): there the finished pictures get the colour of the silk around it. For the final the cause goes: silk that hangs metres above the water must not count as wet (src/filmprep.py soft_shape, src/scene.py wet).   python tools/goldspot.py <folder> <new folder> <first> <last>     works at any size; FPS=60 for the final"""
import os as _o; [_o.environ.setdefault(k, "1") for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")]
import sys, os, numpy as np, cv2
src, dst, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); os.makedirs(dst, exist_ok=True); FPS = float(os.environ.get('FPS', 30)); odd = lambda v: 2 * int(round(v / 2)) + 1
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
for k in range(a, b + 1):
    p = f'{src}/p_{k:04d}.png'
    if not os.path.exists(p): continue
    im = cv2.imread(p); z = im.shape[1] / 1920; X0, X1, Y0, Y1 = (int(round(v * z)) for v in (985, 1125, 425, 545)); c = im[Y0:Y1, X0:X1].astype(np.float32) / 255; lin = c**2.2; ratio = c[..., 0] / np.maximum(c[..., 2], .02); w = ss(ratio, .58, .72); w = np.minimum(cv2.GaussianBlur(cv2.dilate(w, np.ones((odd(5 * z),) * 2, np.uint8)), (0, 0), 1.2 * z) * 1.1, 1); seed = cv2.dilate((ratio > .72).astype(np.float32), np.ones((odd(13 * z),) * 2, np.uint8)); w = w * cv2.GaussianBlur(seed, (0, 0), 2. * z) * float(ss(n30 := (k - 1) * 30 / FPS + 1, 148, 152) * (1 - ss(n30, 174, 178))); h, wd = w.shape; y, x = np.mgrid[:h, :wd]; edge = ss(np.minimum(np.minimum(x, wd - 1 - x), np.minimum(y, h - 1 - y)).astype(np.float32), 2 * z, 16 * z); w = w * edge
    if w.max() < .05: continue
    keep = np.clip(1 - 1.6 * w, 0, 1); near = np.dstack([cv2.GaussianBlur(lin[..., i] * keep, (0, 0), 9 * z) for i in range(3)]) / np.maximum(cv2.GaussianBlur(keep, (0, 0), 9 * z), 1e-3)[..., None]; L = lin @ np.float32([.07, .72, .21]); Ln = near @ np.float32([.07, .72, .21]); new = near * np.clip(.55 + .45 * L / np.maximum(Ln, 1e-3), .5, 1.35)[..., None] * .93; out = lin * (1 - w[..., None]) + new * w[..., None]
    im[Y0:Y1, X0:X1] = np.round(np.clip(out, 0, 1)**(1 / 2.2) * 255).astype(np.uint8); t = f'{dst}/part_{k}.png'; cv2.imwrite(t, im); os.replace(t, f'{dst}/p_{k:04d}.png'); print(k, f'{(w > .3).sum()} pixels')
