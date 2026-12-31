"""The lake that the silk has just left: waves behind the dragging hem, calmer and calmer towards us, and a few boulders that stand in it.
python water.py       writes data/water_night.npz and water_day.npz (surface as the camera needs it), data/waves.npy (height every 20 cm) and data/boulders.npz"""
import sys, time
import numpy as np
from scipy import fft
from scipy.ndimage import gaussian_filter, map_coordinates
from layout import *
from noise import fbm, gnoise
from cover import lake_dist, ramp

AREA = (-640., 1240., 1200., 560., .2)          # x0, y0, size, size, cell


def waves(H, side, X_):
    """Water ploughed by the hem as it is drawn away from us: the steady waves behind anything that moves over deep water. H: the hem, x y z. side: the edge of the cloth that runs on from its right end."""
    from silks import HEAVY, DRAG, PULL
    x0, y0, sx, sy, d = AREA; nx, ny = int(sx / d), int(sy / d); X, Y = np.meshgrid((x0 + (np.arange(nx) + .5) * d).astype(np.float32), (y0 + (np.arange(ny) + .5) * d).astype(np.float32)); hem = H[:, :2]; m = day_mask(x0, y0, sx, sy, nx, np.vstack([hem, side, [(hem[0, 0] - 900, side[-1, 1])]]), 2, True)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(hem, axis=0), axis=1))]; t = np.arange(0, s[-1], .1); q = np.stack([np.interp(t, s, H[:, k]) for k in range(3)], 1); n = lambda l, k: gnoise((t / l).astype(np.float32), (0 * t + .6).astype(np.float32), k); w = np.exp(-(np.maximum(q[:, 2] - .08, 0) / .25)**2) * np.clip(.10 + .16 * n(8., 971) + .12 * n(2.6, 972), 0, 1)          # where the hem flies there is no wave
    for p, a in zip(HEAVY, DRAG): i = int(np.argmin(np.hypot(q[:, 0] - p[0], q[:, 1] - p[1]))); w += a * np.exp(-((t - t[i]) / 2.4)**2)
    src = np.zeros((ny, nx), np.float32); j, i = ((q[:, 1] - y0) / d).astype(int), ((q[:, 0] - x0) / d).astype(int); k = (j >= 0) & (i >= 0) & (j < ny) & (i < nx); np.add.at(src, (j[k], i[k]), w[k]); src = gaussian_filter(src, 1.15 / d); F = fft.rfft2(src, workers=8); kx, ky = fft.rfftfreq(nx, d).astype(np.float32)[None] * 2 * np.pi, fft.fftfreq(ny, d).astype(np.float32)[:, None] * 2 * np.pi; k = np.hypot(kx, ky) + 1e-6; along = kx * PULL[0] + ky * PULL[1]; Q = 0
    for U, a, damp in ((4.7, 1., .050), (3.3, .30, .060)): Q = Q + a * k / (9.81 * k + .000074 * k**3 - (U * along + 1j * damp)**2)
    eta = fft.irfft2(F * Q * np.exp(-(k * .14)**2), s=(ny, nx), workers=8).astype(np.float32); eta -= gaussian_filter(eta[::4, ::4], 24 / d / 4).repeat(4, 0).repeat(4, 1)[:ny, :nx]; eta *= gaussian_filter(1 - m, .5 / d); r = np.min([np.hypot(X[::4, ::4] - p[0], Y[::4, ::4] - p[1]) for p in HEAVY[4:9]], 0); eta *= .21 / np.percentile(np.abs(eta[::4, ::4][(r > 5) & (r < 45) & (m[::4, ::4] < .1)]), 97)
    # the wind that lifts the hem gets under it and roughens the water there and a little way out before it. Where the cloth lies on the water it stays smooth
    from scipy.ndimage import distance_transform_edt, binary_closing, zoom; c4 = lambda a: np.pad(a, ((0, ny - a.shape[0]), (0, nx - a.shape[1])), mode='edge'); up = np.zeros((ny // 4, nx // 4), bool); P = X_[(X_[..., 2] > .7) & (X_[..., 2] < 40)]; jj, ii = ((P[:, 1] - y0) / d / 4).astype(int), ((P[:, 0] - x0) / d / 4).astype(int); kk = (jj >= 0) & (ii >= 0) & (jj < ny // 4) & (ii < nx // 4); up[jj[kk], ii[kk]] = True; up = binary_closing(up, iterations=3) & (lake_dist(X[2::4, 2::4], Y[2::4, 2::4])[:ny // 4, :nx // 4] < -1); far = distance_transform_edt(~up) * d * 4 if up.any() else np.full(up.shape, 1e3); lies = (m[2::4, 2::4][:ny // 4, :nx // 4] > .5) & ~up; wind = gaussian_filter(np.where(lies, 0, np.exp(-(far / 26.)**1.5)).astype(np.float32), 1.3) * np.where(lies, 0, 1); wind = c4(zoom(wind, 4, order=1))
    u, v = X * PULL[0] + Y * PULL[1], X * PULL[1] - Y * PULL[0]; bend = 1.4 * gnoise(v / 11., u / 11., 921); gust = np.clip(.62 + .75 * gnoise(v / 19., u / 11., 906), .12, 1.3); short = sum(a * gnoise(v / (w * 2.6) + 7 * i, (u + bend) / w + 3 * i, 907 + i) for i, (w, a) in enumerate(((2.3, .20), (1.25, .105), (.7, .048), (.42, .020)))); chop = short * wind * gust; print(f'ripples under the lifted hem: slope {np.abs(np.gradient(chop, d, axis=0))[wind > .9].mean() if (wind > .9).any() else 0:.3f} over {int((wind > .9).sum() * d * d)} square metres', flush=True)
    calm = .0011 * gnoise(X / 3.1 + 40, Y / 1.7, 903) + .0042 * gnoise(X / 13., Y / 6.2, 904); eta = np.where(m > .5, .5 * calm - .06, np.clip(eta, -.45, .45) + calm) + chop; return eta * ramp(-lake_dist(X, Y), .0, 5), m


def ball(n):
    """Evenly divided cube blown up to a ball: points and quads."""
    a = np.tan(np.linspace(-1, 1, n) * np.pi / 4); u, v = np.meshgrid(a, a); V, F = [], []
    for i in range(3):
        for s in (-1, 1): p = np.zeros((n * n, 3)); p[:, i] = s; p[:, (i + 1) % 3] = u.ravel() * s; p[:, (i + 2) % 3] = v.ravel(); q = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)[None]).ravel(); F.append(np.stack([q, q + 1, q + n + 1, q + n], 1) + len(V) * n * n); V.append(p)
    V = np.vstack(V); V /= np.linalg.norm(V, axis=1, keepdims=True); key = np.round(V * 1e5).astype(np.int64); _, a, b = np.unique(key, axis=0, return_index=True, return_inverse=True); return V[a], b.ravel()[np.vstack(F)]


def boulders():
    g = np.random.default_rng(3); V, F, n = [], [], 0; B, Q = ball(74)
    for x, y, r in ((55, 1391, 4.2), (62.5, 1395.5, 2.5), (49.4, 1387.2, 1.5), (66.5, 1390.0, 1.1), (45.6, 1390.4, .7), (108, 1440, 2.7), (113.4, 1443.6, 1.4), (103.2, 1437.4, .9), (178, 1497, 2.9), (184, 1501, 1.6), (24, 1384.5, .9), (21.6, 1386.2, .5), (226, 1536, 2.4), (231, 1540, 1.3)):
        P = B * np.array([1., g.uniform(.75, 1.05), g.uniform(.62, .85)]); a = g.uniform(0, 6.28)
        for _ in range(17): d = g.normal(size=3); d /= np.linalg.norm(d); h = g.uniform(.52, .82); o = np.maximum(P @ d - h, 0); P = P - o[:, None] * d * .94          # split along its cracks
        q = P * 1.7 + 10 * g.random(3); w = lambda s, k: gnoise((q[:, 0] * s + q[:, 2] * .7 * s).astype(np.float32), (q[:, 1] * s - q[:, 2] * .6 * s).astype(np.float32), k); P = P * (1 + .050 * w(1.3, 911) + .030 * w(3.1, 912) + .016 * w(7., 913) + .009 * w(15., 914))[:, None]; P = P @ np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]); V.append(P * r + [x, y, r * g.uniform(.02, .22)]); F.append(Q + n); n += len(P)
    np.savez(f'{DATA}/boulders.npz', v=np.vstack(V).astype(np.float32), f=np.vstack(F).astype(np.int32)); return n


def main():
    t0 = time.time(); X = np.load(f'{DATA}/silk{TAG}.npz')['X']; H = X[0].astype(float); H = H[H[:, 0] > -1500]; S_ = X[1:, -1, :2].astype(float); eta, m = waves(H, S_[S_[:, 1] < 3500][::4], X[:900]); np.save(f'{DATA}/waves.npy', eta.astype(np.float32)); c = CAM; x0, y0, sx, sy, d = AREA; print(f'waves up to {np.percentile(eta, 99.9):.2f} m, {time.time()-t0:.1f} s', flush=True)
    half = np.degrees(np.arctan(18 / c['lens'])); az = np.radians(c['yaw'] + np.linspace(-half - 1.5, half + 1.5, 2700)); lo = c['pitch'] - np.degrees(np.arctan(18 / c['lens'] * 9 / 16)) - 3.; dep = np.radians(np.linspace(-lo, np.degrees(np.arctan(c['pos'][2] / 830.)), 1350)); R = (c['pos'][2] / np.tan(dep))[:, None]; x, y = c['pos'][0] + R * np.sin(az)[None], c['pos'][1] + R * np.cos(az)[None]
    high = np.zeros_like(m); q = H[(H[:, 0] > x0) & (H[:, 0] < x0 + sx) & (H[:, 1] < y0 + sy)]; j, i = ((q[:, 1] - y0) / d).astype(int), ((q[:, 0] - x0) / d).astype(int); np.maximum.at(high, (j, i), np.maximum(q[:, 2], .01).astype(np.float32)); wt = gaussian_filter((high > 0).astype(np.float32), 14 / d); high = gaussian_filter(high, 14 / d) / np.maximum(wt, 1e-5); soft = gaussian_filter(m, 3.2 / d); mix = ramp(high, .6, 7.) * ramp(wt, 1e-5, 1e-3); under = ramp(gaussian_filter(m, .8 / d), .90, .995); m = under * (1 - mix) + soft * mix          # the higher the hem, the softer the edge of its daylight on the water. Where the hem lies on the lake its daylight begins a step behind it, or a bright strip of water would show in front of the cloth
    look = lambda a: map_coordinates(a, [(y - y0) / d - .5, (x - x0) / d - .5], order=1, mode='nearest'); z = look(eta); dl = lake_dist(x.astype(np.float32), y.astype(np.float32)); day = look(m); w = x.shape[1]; say = []
    for side in ('night', 'day'):
        ok = (dl < 2.5) & ((day < .999) if side == 'night' else (day > .001)); k = ok[:-1, :-1] | ok[1:, 1:] | ok[1:, :-1] | ok[:-1, 1:]; k &= (dl < 3.5)[:-1, :-1]; j, i = np.nonzero(k); a = j * w + i; f = np.stack([a, a + 1, a + w + 1, a + w], 1); used = np.zeros(x.size, bool); used[f] = True; new = np.cumsum(used) - 1; np.savez(f'{DATA}/water_{side}.npz', v=np.stack([x, y, z + (.012 if side == 'day' else 0.)], -1).reshape(-1, 3)[used].astype(np.float32), f=new[f][:, ::-1].astype(np.int32), day=day.ravel()[used].astype(np.float32)); say.append(f'{side} {len(f)/1e6:.2f} M')
    n = boulders(); print(f'water squares: {", ".join(say)}; boulders {n/1e3:.0f} k points, {time.time()-t0:.1f} s', flush=True)


if __name__ == '__main__': main()
