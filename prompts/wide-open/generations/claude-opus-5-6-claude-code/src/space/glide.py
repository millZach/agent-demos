"""Numbers only: how fast the land moves through the picture (picture widths a second: median, fastest tenth), from the flight alone.  python space/glide.py [from to]
Rays through the lower part of the picture are laid on the treetops (TOP metres over the water) and followed for one frame."""
import sys; sys.path[:0] = ["src", "space"]
import math, numpy as np, sppath as P
TOP = 24.0; GX, GY = np.meshgrid(np.linspace(-.97, .97, 48), np.linspace(-.97, .97, 40) * 9 / 16)
def flow(t, dt=1 / 60, top=TOP):
    A, B = P.eye(t), P.eye(t + dt); h = math.tan(math.radians(A["hfov"]) / 2); d = np.stack([GX * h, GY * h, -np.ones_like(GX)], -1).reshape(-1, 3) @ A["m"][:3, :3].T; o = A["pos"] + P.O; k = (P.WATER + top - o[2]) / np.where(np.abs(d[:, 2]) < 1e-6, -1e-6, d[:, 2]); land = (k > 0) & (k < 6000); far = np.where(land, k, 6000.); p = A["pos"] + d * far[:, None]; q = (p - B["pos"]) @ B["m"][:3, :3]; h2 = math.tan(math.radians(B["hfov"]) / 2); x, y = q[:, 0] / -q[:, 2] / h2, q[:, 1] / -q[:, 2] / h2; s = np.hypot(x - GX.ravel(), y - GY.ravel()) / 2 / dt; v = np.stack([(x - GX.ravel()), (y - GY.ravel())], 1) / 2 / dt; return s, v, land
if __name__ == "__main__":
    a, b = (int(v) for v in (sys.argv[1:3] or (1932, 2012)))
    for f in range(a, b + 1, 4):
        t = f / 60; s, v, land = flow(t); w = s[land] if land.sum() > 60 else s; p = P._pos(t) + P.O; vel = np.linalg.norm(P._pos(t + 1 / 240) - P._pos(t - 1 / 240)) * 120
        print(f, "land %3.0f%%" % (100 * land.mean()), "land: middle %.2f, fast tenth %.2f" % (np.median(w), np.percentile(w, 90)), "| all: middle %.2f fast tenth %.2f" % (np.median(s), np.percentile(s, 90)), "| speed %4.0f height %3.0f at %s" % (vel, p[2] - P.WATER, np.round(p[:2])), "gaze %.1f" % math.degrees(math.asin(-P.eye(t)["m"][2, 2])))
