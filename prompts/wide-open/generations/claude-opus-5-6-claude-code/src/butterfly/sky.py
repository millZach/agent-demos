"""Paints what shines inside the giant's wings: butterfly/tex/deep_clouds.png (star clouds with dust lanes) and deep_stars.png (stars and spiral galaxies). Linear light stored as its square root.
  py/bin/python butterfly/sky.py        (one thread, under a minute)"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
cv2.setNumThreads(1); N = 3072; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex"); r = np.random.default_rng(8)


def octave(seed, cells, n):
    """Tiling smooth noise from small random grids, 0-mean."""
    q = np.random.default_rng(seed); out = np.zeros((N, N), np.float32)
    for k in range(n):
        c = min(cells * 2**k, N); g = q.normal(0, 1, (c, c)).astype(np.float32); g = np.pad(g, 2, "wrap"); s = N / c; M = np.float32([[1 / s, 0, 2 - .5 + .5 / s], [0, 1 / s, 2 - .5 + .5 / s]])
        out += cv2.warpAffine(g, M, (N, N), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP) * .56**k
    return out / out.std()


def warp(a, dx, dy):
    y, x = np.mgrid[0:N, 0:N].astype(np.float32); return cv2.remap(a, (x + dx) % N, (y + dy) % N, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def save(name, a):
    cv2.imwrite(f"{OUT}/{name}", (np.sqrt(np.clip(a, 0, 1)) * 255 + r.uniform(-.5, .5, a.shape)).clip(0, 255).astype(np.uint8)[..., ::-1])


if __name__ == "__main__":
    t0 = time.time(); w1, w2 = octave(1, 5, 5) * 90, octave(2, 5, 5) * 90; big = warp(octave(3, 4, 7), w1, w2); mid = warp(octave(4, 9, 7), w2, w1); lane = np.abs(warp(octave(5, 5, 7), w1 * 1.4, -w2 * 1.4)); hue = octave(6, 4, 4)
    raw = np.maximum((big * .8 + .6 * mid + .95) / 3.3, 0) ** 1.7; glow = raw / (1 + raw ** 3) ** (1 / 3); dust = np.clip((lane - .07) / .42, 0, 1) ** .8; dust = np.clip(dust + .25 * (mid > .9), .04, 1); body = (glow * dust)[..., None]
    c = [np.array(x, np.float32) for x in ((.05, .20, .95), (.10, .62, 1.0), (.95, .34, .62), (1.0, .72, .38))]; k1 = np.clip(glow * 1.6, 0, 1)[..., None]; col = c[0] * (1 - k1) + c[1] * k1; k2 = np.clip((hue - .55) / 1.1, 0, 1)[..., None]; col = col * (1 - k2) + c[2] * k2; k3 = (np.clip((glow - .66) / .5, 0, 1) * (.6 + .4 * np.clip(mid, -1, 1)))[..., None]; col = col * (1 - k3) + c[3] * k3; rim = np.clip(1 - np.abs(lane - .12) / .06, 0, 1)[..., None] * glow[..., None]
    save("deep_clouds.png", body * col * .85 + rim * np.array([.75, .30, .16]) * .20)
    S = np.zeros((N, N, 3), np.float32); n = 60000; x, y = r.uniform(0, N, n), r.uniform(0, N, n); keep = r.uniform(0, 1, n) < .30 + .9 * glow[y.astype(int) % N, x.astype(int) % N]; x, y = x[keep], y[keep]; m = np.minimum(r.pareto(1.25, len(x)) * .035 + .03, 1.2); temp = r.uniform(0, 1, len(x)); tint = np.where(temp[:, None] < .6, [.62, .80, 1.0], np.where(temp[:, None] < .85, [1.0, .86, .66], [1.0, .60, .46]))
    for a, b, q, t in zip(x.astype(int), y.astype(int), m, tint):
        S[b, a] = np.maximum(S[b, a], q * t)
    soft = cv2.GaussianBlur(S, (0, 0), 1.1) * 5.0 + cv2.GaussianBlur(np.where(S > .35, S, 0), (0, 0), 4.5) * 14
    fine = octave(9, 160, 3)
    # spiral galaxies, each tilted its own way, with a warm heart, blue arms, pink knots and dust on the inside of the arms
    for i in range(26):
        R = [330, 250, 210, 180][i] if i < 4 else r.uniform(26, 120); cx, cy = r.uniform(0, N, 2); h = int(R * 1.5); yy, xx = np.mgrid[-h:h, -h:h].astype(np.float32); a, tilt, arms, wind = r.uniform(0, 6.28), r.uniform(.32, .95), 2 if i % 3 else 3, r.uniform(2.3, 3.4) * r.choice([-1, 1]); u, v = xx * np.cos(a) + yy * np.sin(a), (-xx * np.sin(a) + yy * np.cos(a)) / tilt
        n1 = mid[:2 * h, :2 * h] if 2 * h <= N else 0; q = np.hypot(u, v) / R; th = np.arctan2(v, u) + .16 * n1; ph = arms * th - wind * arms * np.log(q + .06); arm = (.5 + .5 * np.cos(ph)) ** 2.2; lane2 = np.clip(1 - .85 * np.exp(-((np.angle(np.exp(1j * (ph - .95)))) / .42) ** 2), .1, 1); fall = np.exp(-q * 3.1) * np.clip(1.4 - q, 0, 1); disc = fall * (.22 + 1.5 * arm * (1 + .35 * n1)) * lane2; heart = np.exp(-(np.hypot(u, v * tilt / max(tilt, .55)) / R / .085) ** 1.1)
        knots = np.clip(fine[:2 * h, :2 * h] - 1.1, 0, 2); g = disc[..., None] * (np.array([.30, .58, 1.0]) * np.clip(q * 2.2, 0, 1)[..., None] + np.array([1.0, .78, .52]) * np.clip(1 - q * 2.2, 0, 1)[..., None]) * 1.5 + (disc * knots)[..., None] * np.array([1.0, .32, .55]) * 1.3 + heart[..., None] * np.array([1.0, .80, .55]) * 1.05
        iy, ix = (np.arange(-h, h) + int(cy)) % N, (np.arange(-h, h) + int(cx)) % N; S2 = soft[np.ix_(iy, ix)]; soft[np.ix_(iy, ix)] = S2 * (1 - np.clip(heart, 0, .8)[..., None]) + g * (1.0 if i < 4 else r.uniform(.45, .95))
    save("deep_stars.png", soft); v = np.sqrt(np.clip((body * col * 1.05) + soft, 0, 1)); cv2.imwrite("/root/work/wideopen/look/butterfly/sky.jpg", (cv2.resize(v.astype(np.float32), (1200, 1200), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8)[..., ::-1]); print("sky", f"{time.time() - t0:.0f} s")
