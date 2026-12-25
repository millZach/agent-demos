"""puts the burning forest behind the seed (blurred exactly as the lens would) and finishes the picture.  py/bin/python src/seed_finish.py in.exr env.npy out.jpg [exposure= ...]"""
import sys, os, json, numpy as np, cv2, OpenEXR
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import finish
P = [x for x in sys.argv[1:] if "=" not in x]; k = {n: float(v) for n, v in (x.split("=", 1) for x in sys.argv[1:] if "=" in x)}; I = json.load(open(os.path.splitext(P[0])[0] + ".json"))
with OpenEXR.File(P[0]) as f: c = {a: v.pixels for q in f.parts for a, v in q.channels.items()}
rgba = next(c[a] for a in c if a.endswith(".Combined")).astype(np.float32); h, w = rgba.shape[:2]; E = np.load(P[1]).astype(np.float32); H, W = E.shape[:2]; R = np.float32(I["rot"]); L = I["lens"] / 36. * w; pad = int(w * .06)
yy, xx = np.mgrid[-pad:h + pad, -pad:w + pad].astype(np.float32); D = np.stack([(xx + .5 - w / 2) / L, -(yy + .5 - h / 2) / L, -np.ones_like(xx)], -1) @ R.T; D /= np.linalg.norm(D, axis=-1, keepdims=True); az = np.degrees(np.arctan2(D[..., 0], D[..., 1])); el = np.degrees(np.arcsin(D[..., 2])); u = ((az / 360 + .25) % 1) * W - .5; v = (90 - el) / 180 * H - .5
bg = cv2.remap(E, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); ap, dist = I["ap"], I["dist"]; blur = lambda z: ap * abs(1 / dist - 1 / z) * L / 2          # radius of the blurred disc in points for something z mm away


def disc(r, soft=1.2, rimlight=.22, blades=9, turn=.3):
    n = int(np.ceil(r + soft + 2)); y, x = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32); q = np.hypot(x, y); a = np.arctan2(y, x) + turn; s = np.pi / blades; edge = r * (.93 + .07 * np.cos(s) / np.cos((a + s) % (2 * s) - s)); m = np.clip((edge - q) / soft + .5, 0, 1); m *= 1 + rimlight * np.clip((q / r - .72) / .28, 0, 1); return m


def lens_blur(img, K):
    """each point becomes the disc K (its middle stays in place)"""
    kh, kw = K.shape; q = np.zeros(img.shape[:2], np.float32); q[:kh, :kw] = K; q = np.fft.rfft2(np.roll(q, (-(kh // 2), -(kw // 2)), (0, 1))); return np.stack([np.fft.irfft2(np.fft.rfft2(img[..., i]) * q, s=img.shape[:2]) for i in range(3)], -1)


r = blur(1e6); K = disc(r, max(1.2, r * .05)); K /= K.sum(); bg = np.maximum(lens_blur(bg, K)[pad:pad + h, pad:pad + w], 0).astype(np.float32) * k.pop("bg", 1.)
# sparks: glowing crumbs near and far, each as big as the lens makes it
rng = np.random.default_rng(int(k.get("seed", 0)) + 3); front = np.zeros((h, w, 3), np.float32); n = int(k.pop("sparks", 60)); s = w / 2560.
for i in range(n):
    near = False; z = rng.uniform(4.2, 6.5) if near else 10 ** rng.uniform(1.25, 3.2); x, y = rng.uniform(-.02, 1.02) * w, h * (rng.uniform(0, 1) if near else np.clip(rng.normal(.55, .3), -.02, 1.02)); e = 10 ** rng.uniform(-.5, .75) * (.16 if near else .55); size = rng.uniform(.05, .22) / z * L; rr = np.hypot(max(blur(z), .8), size / 2); m = disc(rr, max(1.2, rr * .06), .30, turn=rng.uniform(0, 1)); col = np.float32([1., rng.uniform(.22, .36), rng.uniform(.02, .06)]) * e * (.4 + 40 * s * s / rr ** 1.3); t = front if near else bg; n2 = m.shape[0] // 2; x0, y0 = int(x) - n2, int(y) - n2; a0, b0, a1, b1 = max(0, y0), max(0, x0), min(h, y0 + m.shape[0]), min(w, x0 + m.shape[1])
    if a1 > a0 and b1 > b0: t[a0:a1, b0:b1] += m[a0 - y0:a1 - y0, b0 - x0:b1 - x0, None] * col
a = rgba[..., 3:4]; img = rgba[..., :3] + bg * (1 - a) + front
y = finish.finish(img, None, I, **k); cv2.imwrite(P[2], y[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95]); print(P[2], y.shape, "mean", round(float(y.mean()), 1), "blur of the forest", round(r, 1))
