"""real little fires: a 2D gas simulation (hot gas rises, pulls air in, curls, burns out) -> one sheet of 8 x 8 pictures per seed: share/flame_<n>.exr (R = how hot, G = soot). py/bin/python src/flame_make.py <seed> <low|tall>"""
import numpy as np, sys, OpenEXR
from scipy.ndimage import map_coordinates, gaussian_filter
seed, kind = int(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "low"; rng = np.random.default_rng(seed); W, H = 256, 256; dx = 1. / W; dt = 1 / 60.; N = 64; warm, total = 90, 90 + 2 * (N + 12)
u = np.zeros((H, W), np.float32); v = np.zeros_like(u); Y = np.zeros_like(u); S = np.zeros_like(u); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); kx = 2 * np.pi * np.fft.rfftfreq(W, dx); ky = 2 * np.pi * np.fft.fftfreq(2 * H, dx); K2 = kx[None] ** 2 + ky[:, None] ** 2; K2[0, 0] = 1
def adv(q, s): return map_coordinates(q, [yy - s * v / dx, xx - s * u / dx], order=1, mode="nearest")
def adv2(q):                                                               # there and back again: keeps edges sharp
    a = adv(q, dt); b = map_coordinates(a, [yy + dt * v / dx, xx + dt * u / dx], order=1, mode="nearest"); c = map_coordinates(q + .5 * (q - b), [yy - dt * v / dx, xx - dt * u / dx], order=1, mode="nearest"); lo = np.minimum(q, a) * 0; return np.clip(c, 0, max(q.max(), 1e-6))
x = xx[0] / W; nf = [(rng.uniform(1.5, 9), rng.uniform(0, 6.28), rng.uniform(-5, 5)) for _ in range(9)]; life, lift, base = dict(low=(.30, 5.2, .24), tall=(.48, 7.5, .20))[kind]; out = []
for i in range(total):
    t = i * dt; f = sum(np.sin(2 * np.pi * a * x + p + w * t) for a, p, w in nf) / 3.; env = np.clip(1 - ((x - .5) / base) ** 2, 0, 1); src = np.clip(env * (1.05 + .75 * f), 0, 1); m = np.exp(-((yy - 5) / 3.2) ** 2) * src[None]; Y = np.maximum(Y, m); v += .55 * m * dt * 60 * .02
    v += dt * lift * Y; w = np.gradient(v, axis=1) / dx - np.gradient(u, axis=0) / dx; aw = np.abs(w); gy, gx = np.gradient(aw); n = np.sqrt(gx * gx + gy * gy) + 1e-5; eps = .00085; u += dt * eps * (gy / n) * w / dx * 1.2; v -= dt * eps * (gx / n) * w / dx * 1.2; u += dt * rng.normal(0, .9) * .25 * (yy / H)
    d = np.gradient(u, axis=1) / dx + np.gradient(v, axis=0) / dx; D = np.concatenate([d, d[::-1]]); p = np.fft.irfft2(-np.fft.rfft2(D) / K2, s=(2 * H, W))[:H]; u -= np.gradient(p, axis=1) / dx; v -= np.gradient(p, axis=0) / dx; v[0] = 0; u, v, Y, S = adv(u, dt) * .998, adv(v, dt) * .998, adv2(Y), adv(S, dt); Y = np.clip(Y - dt / life * (.35 + .9 * (1 - Y) + .25 * (yy / H)), 0, 1); S = np.clip(S * .985 + dt * 1.6 * ((Y > .02) & (Y < .25)), 0, 1); edge = np.clip(np.minimum(xx, W - 1 - xx) / 18, 0, 1) * np.clip((H - 1 - yy) / 26, 0, 1); Y *= .2 + .8 * edge if False else np.where(edge < 1, edge, 1); S *= np.where(edge < 1, edge, 1)
    if i >= warm and (i - warm) % 2 == 0: out.append((Y.copy(), S.copy()))
A = [np.stack(q) for q in zip(*out)]; r = []
for q in A:
    a = q[:N].copy()
    for k in range(12): c = (k + 1) / 13.; a[k] = q[k] * c + q[N + k] * (1 - c)                    # the end runs into the beginning
    r.append(a)
R = np.zeros((8 * H, 8 * W, 3), np.float16)
for k in range(N): r0, c0 = divmod(k, 8); R[r0 * H:(r0 + 1) * H, c0 * W:(c0 + 1) * W, 0] = r[0][k][::-1]; R[r0 * H:(r0 + 1) * H, c0 * W:(c0 + 1) * W, 1] = r[1][k][::-1]
with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGB": R}) as f: f.write(f"/root/work/holdstill/share/flame_{seed}.exr")
import cv2
h = r[0]; c = np.stack([np.clip(h * 1.1, 0, 1) ** 2.6, np.clip(h * 1.1, 0, 1) ** 1.35, np.clip(h * 1.7, 0, 1) ** .8], -1); cv2.imwrite(f"out/flame_{seed}.jpg", (np.concatenate([np.concatenate([c[k * 8 + j][::-1] for j in range(4)], 1) for k in range(2)], 0) * 255).astype(np.uint8)); print("height reached", (h.max(2) > .1).sum(1).mean() / H, "hot", h.mean())
