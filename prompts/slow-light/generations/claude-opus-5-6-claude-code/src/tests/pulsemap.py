"""Where does it pulse? Draws the block pulses of tests/flicker.py over the picture. python tests/pulsemap.py <png folder> <frame> <out.jpg> [limit]"""
import pathlib, sys
import numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import flicker as K
d, i, out = pathlib.Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; top = float(sys.argv[4]) if len(sys.argv) > 4 else 6.
f = [K.load(d, j) for j in (i - 1, i, i + 1)]; c = f[1]; h, w = c["h"], c["w"]; u, v = np.meshgrid((np.arange(w) + .5) / w - .5, .5 - (np.arange(h) + .5) / h); D = np.stack([u * c["k"], v * c["k"] * h / w, -np.ones_like(u)], -1); D = (D / np.linalg.norm(D, axis=-1, keepdims=True)).astype("f4") @ c["M"].T
(Ia, oa), (Ib, ob) = K.pull(f[0], c, dict(dirs=D)), K.pull(f[2], c, dict(dirs=D)); ok = cv2.erode((oa & ob).astype("u1"), np.ones((3, 3), "u1")) > 0; e = np.where(ok, c["C"] - (Ia + Ib) / 2, 0); B = 8; H, W = h // B * B, w // B * B
n = ok[:H, :W].reshape(H // B, B, W // B, B).sum((1, 3)); m = np.where(n > B * B * .6, e[:H, :W].reshape(H // B, B, W // B, B).sum((1, 3)) / np.maximum(n, 1), 0); big = cv2.resize(np.abs(m).astype("f4"), (W, H), interpolation=cv2.INTER_NEAREST)
g = np.repeat(c["I"][:H, :W, None] * .45, 3, -1); a = np.clip(big / top, 0, 1)[..., None]; q = np.where(a > .12, g * (1 - a) + a * np.array([60, 60, 255.]), g); q[~ok[:H, :W]] = q[~ok[:H, :W]] * .6 + np.array([60, 25, 0]); cv2.imwrite(out, np.clip(q, 0, 255).astype("u1"))
for s in (.5, 1, 1.5, 2, 3, 5): print(f"blocks above {s}: {100 * (np.abs(m) > s).sum() / max((n > B * B * .6).sum(), 1):.1f} %")
for (y0, y1) in ((0, .2), (.2, .45), (.45, .7), (.7, 1)):
    s = np.abs(m[int(y0 * m.shape[0]):int(y1 * m.shape[0])]); print(f"rows {y0:.2f}-{y1:.2f}: 99 % below {np.percentile(s, 99):.2f}, mean {s.mean():.2f}")
