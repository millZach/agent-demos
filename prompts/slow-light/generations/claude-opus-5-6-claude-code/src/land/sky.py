"""The sky, sunlight and haze of a place where light moves at 4 m/s. System Python: python land/sky.py
Every bit of air is seen as it was when its light left. Instead of searching for that moment, walk through the moments since sunrise and
place each one at the distance where we see it now: r = C * age / (1 + travel(theta) . view). Writes tex/sky.exr, tex/light.npz, look/land/sky.jpg"""
import math, os, pathlib, sys, time
os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2, numpy as np
from numba import njit, prange
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "src")); import world
# Air of our own: it scatters more blue into the eye than ours, but tints the sun like ours.
BR, BS, BM = np.array([5.2e-6, 13.0e-6, 34.0e-6]) * 3.6, np.array([5.8e-6, 12.5e-6, 24.0e-6]) * 1.15, 7.0e-6; HR, HM = 8000.0, 1300.0; G = 0.74
C, RATE, AZ = world.C, world.RATE, math.radians(world.SUN_AZ)
@njit(cache=True)
def airmass(th): return 1.0 / (math.sin(math.radians(max(th, 0.0))) + 0.50572 * (max(th, 0.0) + 6.07995) ** -1.6364)
@njit(cache=True)
def sun_through(th, z, k):
    if th <= -0.6: return 0.0
    f = 1.0 if th > 0 else 1.0 + th / 0.6
    return f * math.exp(-(BS[k] * HR * math.exp(-max(z, 0) / HR) + BM * 1.1 * HM * math.exp(-max(z, 0) / HM)) * airmass(th))
@njit(parallel=True, cache=True)
def glow(U, now, dmax, n=1400):
    """Light scattered to the eye by the air along each direction U, out to dmax[i], with the sun now at height `now` degrees."""
    out = np.zeros((len(U), 3)); last = (now + 0.6) / RATE
    if last <= 0: return out
    cz, sz = math.cos(AZ), math.sin(AZ)
    for i in prange(len(U)):
        ux, uy, uz = U[i]; uh = ux * sz + uy * cz; r0 = 0.0
        for j in range(1, n + 1):
            q = j / n; age = last * (0.12 * q + 0.88 * q ** 5) if q < 1 else last
            th = now - RATE * age; a = math.radians(th); m = uh * math.cos(a) - uz * math.sin(a)      # travel . view = -cos(angle from the sun)
            den = 1.0 + m; r1 = min(C * age / den if den > 1e-9 else 1e9, 2.0e5); lo, hi = (r0, r1) if r1 > r0 else (r1, r0); r0 = r1
            hi = min(hi, dmax[i])
            if hi <= lo: continue
            steps = 1 + int((hi - lo) / 1500.0); ds = (hi - lo) / steps; mu = -m
            pr = 0.0596831 * (1 + mu * mu); pm = 0.1193662 * (1 - G * G) * (1 + mu * mu) / ((2 + G * G) * (1 + G * G - 2 * G * mu) ** 1.5)
            for s in range(steps):
                r = lo + (s + .5) * ds; z = r * uz + r * r / 1.27e7
                if z < -50: break
                er, em = math.exp(-max(z, 0) / HR), math.exp(-max(z, 0) / HM); tr = min(r, HR * (1 - math.exp(-r * abs(uz) / HR)) / max(abs(uz), 1e-4)); tm = min(r, HM * (1 - math.exp(-r * abs(uz) / HM)) / max(abs(uz), 1e-4))
                for k in range(3):
                    out[i, k] += ds * math.exp(-(BR[k] * tr + BM * 1.1 * tm)) * sun_through(th, z, k) * (BR[k] * er * (pr * 1.0 + 0.012) + BM * em * (pm + 0.008))
    return out
def dirs(az, el): return np.stack([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)], -1)
if __name__ == "__main__":
    t0 = time.time(); (ROOT / "tex").mkdir(exist_ok=True)
    top = 5.2 / sun_through(30.0, 0.0, 0)                      # brightness above the air, so that the red part is 5.2 on the ground here
    W, H = 1024, 512; az = (np.arange(W) + .5) / W * 2 * np.pi - np.pi; el = np.pi / 2 - (np.arange(H) + .5) / H * np.pi; A, E = np.meshgrid(az, el)
    U = dirs(A, E).reshape(-1, 3); up = U[:, 2] > -0.02; S = np.zeros((W * H, 3)); S[up] = glow(U[up], 30.0, np.full(up.sum(), 2e5)) * top
    S = S.reshape(H, W, 3); np.save(ROOT / "tex" / "sky_front.npy", S.astype("f4"))
    # Blender's equirectangular map: its middle column looks along +X and turning left moves left (checked with tests/sky_dir.py)
    ub = (np.arange(W) + .5) / W; ang = (ub - .5) * 2 * np.pi; bx, by = np.cos(ang), -np.sin(ang); a2 = np.arctan2(bx, by); col = ((a2 + np.pi) / (2 * np.pi) * W - .5) % W; i0 = np.floor(col).astype(int) % W; f = (col - np.floor(col))[None, :, None]
    B = S[:, i0] * (1 - f) + S[:, (i0 + 1) % W] * f
    hz = B[H // 2 - 3:H // 2 - 1].mean(0, keepdims=True); gl = np.array([.60, .50, .40]) * .13; B[H // 2:] = hz * .25 + gl * .55     # below the horizon: light bouncing off the land
    ok = cv2.imwrite(str(ROOT / "tex" / "sky.exr"), B[..., ::-1].astype("f4"))
    th = np.linspace(-6, 36, 169); sun = np.array([[sun_through(t, 0.0, k) for k in range(3)] for t in th]) * top
    el2 = (np.arange(24) + .5) / 24 * np.pi / 2; az2 = (np.arange(48) + .5) / 48 * 2 * np.pi; A2, E2 = np.meshgrid(az2, el2); U2 = dirs(A2, E2).reshape(-1, 3); w = (np.cos(E2) * np.sin(E2)).ravel() * (np.pi / 2 / 24) * (2 * np.pi / 48)
    amb = np.array([(glow(U2, t, np.full(len(U2), 2e5), 500) * w[:, None]).sum(0) for t in th]) * top                                   # light from the whole sky on level ground
    dd = np.geomspace(10, 12000, 96); ph = np.radians(np.linspace(-180, 180, 73)); D3, P3 = np.meshgrid(dd, ph, indexing="ij"); U3 = dirs(P3.ravel() + AZ, np.full(P3.size, .05))
    haze = (glow(U3, 30.0, D3.ravel(), 1000) * top).reshape(96, 73, 3); trans = np.exp(-(BR + BM * 1.1)[None] * dd[:, None])
    np.savez(ROOT / "tex" / "light.npz", theta=th, sun=sun, amb=amb, dist=dd, phi=np.degrees(ph), haze=haze, trans=trans)
    print("exr", ok, "| sun at 30, 10, 5, 2, 0 deg", *[np.round(sun[np.argmin(abs(th - q))], 3) for q in (30, 10, 5, 2, 0)]); print("sky light on ground at 30, 10, 3, 0", *[np.round(amb[np.argmin(abs(th - q))], 3) for q in (30, 10, 3, 0)])
    g = lambda a, e: np.round(S[int((90 - e) / 180 * H), int((a + 180) / 360 * W) % W], 4); print("zenith", g(0, 88), "ahead 12", g(0, 12), "ahead 20", g(0, 20), "left 12", g(-60, 12), "right 12", g(60, 12), "behind 40", g(-155, 40))
    T = S[: H // 2] * 1.4; J = np.clip(T / (1 + T), 0, 1) ** (1 / 2.2); cv2.imwrite(str(ROOT / "look/land/sky.jpg"), (J[..., ::-1] * 255).astype("u1")); print(f"{time.time() - t0:.0f} s")
