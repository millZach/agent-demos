"""Quick look at the giant, no Blender: the globe exactly as the soap film shows it in still 2, plain ring, plain light.
WHO=planck LIGHT=1 gpu env PYTHONPATH=lib py/bin/python giant/view.py run=a [w=1920] [name=a] [crop=L,B,width in degrees]...   -> look/giant/<name>.jpg, <name>_near.jpg (the lit middle, enlarged), <name>_map.jpg"""
import os, sys, time, cv2, numpy as np, cupy as cp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paint import *
A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a); run = A.get("run", "a"); name = A.get("name", run); t0 = time.time(); os.makedirs(f"{ROOT}/look/giant", exist_ok=True); unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
SUN_L, SUN_B, TURN, SEE = np.radians(83), np.radians(5), np.radians(19), np.radians(3)
ball = lambda L, B: np.array([np.cos(B) * np.cos(L), np.cos(B) * np.sin(L), np.sin(B)])
def rays(w, h, cx, cy, rad, ss, TURN=TURN):
    """for every point of the picture its direction in the planet's own axes, seen from 3.7 radii away as in the soap film; up is turned 19 degrees to the left"""
    x = (cp.arange(w * ss, dtype=F4) + .5) / ss; y = (cp.arange(h * ss, dtype=F4) + .5) / ss; x, y = cp.meshgrid((x - cx) / rad, -(y - cy) / rad); c, s = np.cos(TURN), np.sin(TURN); a, b = x * c + y * s, -x * s + y * c; q = .2757; k = 4 + (a * a + b * b) * q * q
    F = ball(0, SEE); E = np.array([0, 1, 0.]); N = np.cross(F, E); d = [-F[i] * (4 - (a * a + b * b) * q * q) / k + (E[i] * a + N[i] * b) * 4 * q / k for i in range(3)]; return cp.stack(d, -1).astype(F4), cp.asarray(F * 3.7, F4), cp.sqrt(x * x + y * y)
def shade(W, w, h, cx, cy, rad, ss=2, ring=True, rows=510, turn=TURN):
    out = []; prof = np.load(f"{ROOT}/out/ring/profile.npy") if os.path.exists(f"{ROOT}/out/ring/profile.npy") else None; sun = cp.asarray(ball(SUN_L, SUN_B), F4)
    D, O, R = rays(w, h, cx, cy, rad, ss, turn); H = D.shape[0]
    for a in range(0, H, rows):
        d = D[a:a + rows]; b = d @ O; disc = b * b - O @ O + 1; hit = disc > 0; t = -b - cp.sqrt(cp.maximum(disc, 0)); p = O + d * t[..., None]; p /= cp.linalg.norm(p, axis=-1, keepdims=True); L, B = cp.arctan2(p[..., 1], p[..., 0]), cp.arcsin(cp.clip(p[..., 2], -1, 1)); c, rel = W.lit(L, B, sun, 1 / rad)
        m0 = p @ sun; mu = cp.clip(-(p * d).sum(-1), .02, 1); lit = .5 * (m0 + cp.sqrt(m0 * m0 + .075 ** 2)) - .0025; lit = cp.maximum(lit, 0); sh = cp.stack([lit ** .84, lit ** .92, lit ** .99], -1); sh = sh * (mu ** .30 * (1 + (rel - 1) * S(m0, -.02, .10)))[..., None]
        if ring:
            s_ = -p[..., 2] / sun[2]; q = p + sun * s_[..., None]; r = cp.sqrt(q[..., 0] ** 2 + q[..., 1] ** 2); tau = cp.interp(r, cp.asarray(prof[0]), cp.asarray(prof[1]), left=0, right=0).astype(F4); sh = sh * cp.where((s_ > 0)[..., None], cp.exp(-tau * 5)[..., None] * .92 + .08, 1)
        haze = (1 - mu) ** 4 * lit * .20; c = c * sh * 1.05 + haze[..., None] * cp.asarray((.66, .74, .86), F4); c = c + cp.asarray((.0010, .0009, .0009), F4); c = cp.where(hit[..., None], c, 0)
        rr = R[a:a + rows]; glow = cp.exp(-cp.clip(rr - 1, 0, 1) / .0045) * (~hit); T = d * (-b)[..., None] + O; T /= cp.linalg.norm(T, axis=-1, keepdims=True); c = c + (glow * cp.clip(T @ sun + .1, 0, 1) * .34)[..., None] * cp.asarray((.70, .78, .90), F4)
        if ring:
            s_ = -O[2] / d[..., 2]; q = O + d * s_[..., None]; r = cp.sqrt(q[..., 0] ** 2 + q[..., 1] ** 2); on = (s_ > 0) & (~hit | (s_ < t)); tau = cp.interp(r, cp.asarray(prof[0]), cp.asarray(prof[1]), left=0, right=0) * on; al = 1 - cp.exp(-tau / cp.maximum(cp.abs(d[..., 2]), .02) * .5); k = q @ sun; far = cp.sqrt(cp.maximum((q * q).sum(-1) - k * k, 0)); dark = cp.where(k < 0, S(far, .985, 1.015), 1); e = .30 * dark * (.75 + .25 * tau / .8); c = c * (1 - al)[..., None] + (al * e)[..., None] * cp.asarray((1., .92, .80), F4)
        out.append(cp.asnumpy(c.reshape(c.shape[0] // ss, ss, w, ss, 3).mean((1, 3)).astype(F4)))
    return np.concatenate(out)
def film(c): c = np.clip(c, 0, None); y = 1 - np.exp(-1.12 * c - .55 * c ** 2); return np.where(y < .0031308, 12.92 * y, 1.055 * np.clip(y, 1e-9, 1) ** (1 / 2.4) - .055)
def save(file, a, q=94): cv2.imwrite(f"{ROOT}/look/giant/{file}.jpg", (np.clip(a[..., ::-1], 0, 1) * 255 + np.random.default_rng(0).uniform(0, 1, a.shape)).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])
# how the film leaves the storm (giant/FROM_SKIN.md): second, radius of the planet in pixels of 2560, what lies in the middle (longitude, latitude), how far up is turned to the left
WAY = {16.0: (19700, 32.1, 5.3, 40), 16.2: (15750, 32.1, 5.3, 38.5), 16.4: (11660, 32.1, 5.3, 37), 16.6: (8490, 31.8, 5.3, 36.5), 16.8: (6420, 30.6, 5.3, 36), 17.0: (5340, 29, 5.2, 35), 17.4: (4150, 21, 5, 32), 18.0: (2760, 4, 4, 27), 19.2: (580, None, None, 19)}
def shot(W, t, w=2560, ss=2):
    """the picture of the film at second t, as far as the planet goes"""
    rad, L, B, up = WAY[t]; k = w / 2560; h = w * 9 // 16; up = np.radians(up)
    if L is None: return film(shade(W, w, h, 1030 * k, 677 * k, rad * k, ss, turn=up))
    F = ball(0, SEE); E = np.array([0, 1, 0.]); N = np.cross(F, E); d = unit(ball(np.radians(L), np.radians(B)) - 3.7 * F); q = 2 / ((1 - F @ d) * .2757); a, b = (E @ d) * q, (N @ d) * q; x, y = a * np.cos(up) - b * np.sin(up), a * np.sin(up) + b * np.cos(up); return film(shade(W, w, h, w / 2 - x * rad * k, h / 2 + y * rad * k, rad * k, ss, t > 17.2, turn=up))
if __name__ == "__main__":
    W = Weather(run, near={"0": False}.get(A.get("near"), A.get("near", True)), fine=A.get("fine", "1") == "1", round_=A.get("round"), parts=tuple(A.get("parts", "w0,o1").split(",")))
    if "way" in A:                                               # way=1: a sheet of all nine; way=16.0,16.8: these seconds, one picture each, full size
        if A["way"] == "1": g = [shot(W, t, 1280, 2) for t in WAY]; save(name + "_way", np.concatenate([np.concatenate(g[i:i + 3], 1) for i in (0, 3, 6)]), 92)
        else: [save(f"{name}_{t}", shot(W, float(t), int(A.get("w", 2560)), 2)) for t in A["way"].split(",")]
        print(f"way {name}: {time.time() - t0:.1f} s"); sys.exit()
    w = int(A.get("w", 1920)); k = w / 2560; a = film(shade(W, w, w * 9 // 16, 1030 * k, 677 * k, 580 * k, 3)); save(name, a)
    b = film(shade(W, 1600, 1000, -150, 700, 1450, 2)); save(name + "_near", b)
    b = film(shade(W, 1600, 1000, -2114, 1816, 4700, 2, False)); save(name + "_storm", b); m = lambda p, x, y, r: tuple((p[y - r:y + r + 1, x - r:x + r + 1].reshape(-1, 3).mean(0) * 255).round().astype(int)); print("eye from its middle to its rim, wanted (26, 38, 54) to (62, 84, 104):", *[m(b, x, y, 5) for x, y in ((800, 510), (720, 510), (660, 510), (900, 560), (800, 400))]); g = a[int(330 * k * 4 / 3):int(460 * k * 4 / 3), int(900 * k * 4 / 3):int(1160 * k * 4 / 3)].reshape(-1, 3) * 255; print("lit clouds, middle and brightest of 255:", np.median(g, 0).round(), np.percentile(g, 99, 0).round())
    b = film(shade(W, 1600, 900, 500, 1500, 1450, 2, False)); save(name + "_north", b)
    L, B = cp.meshgrid((cp.arange(2400, dtype=F4) + .5) / 2400 * 2 * np.pi - np.pi, np.pi / 2 - (cp.arange(1200, dtype=F4) + .5) / 1200 * np.pi); c, z = W.colour(L, B); save(name + "_map", cp.asnumpy(srgb(c)), 90); print(f"view {name}: {time.time() - t0:.1f} s, mean of the map {np.round(cp.asnumpy(srgb(c)).mean((0, 1)), 2)}")
