"""Which spot of `time`'s petal lies where on our first closed petal, in the picture where they hand over to us (2522). Laptop or farm, no Blender: python worlds/joinuv.py [check.jpg]
Writes tex/worlds/cover_join.npy (nv, nu, 2) = place in assets/time/lotus.png (x across, y from the foot) for every point of the cover's mesh. Run again if `time` moves its bud or its camera, or if cover_pose, EDGE or the first camera change."""
import math, os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/src", H + "/worlds", H + "/time"]
A = sys.argv[1:]; sys.argv = sys.argv[:1]
import opening as O, numpy as np
from scipy.interpolate import griddata, RBFInterpolator
F = O.F; import lotus, tm_path
F0 = 2522; ASP = 16 / 9
SIZE, AX = 6.4, np.array([.02, -.60, .80]); AX = AX / np.linalg.norm(AX); FACE = np.array([.02, -1.0, 0]); FACE = FACE - AX * (FACE @ AX); FACE /= np.linalg.norm(FACE); BASE = tm_path.BUD - AX * SIZE * .52; R = np.stack([FACE, np.cross(AX, FACE), AX], 1)       # as in tm_bud.py


def bud_open(t):
    import clock; s = clock.smooth; return .05 + .07 * s(40.7, 41.3, t) + .025 * math.sin(2 * math.pi * t / clock.BEAT) * s(40.6, 41.0, t) * (1 - s(41.5, 41.8, t)) + .42 * clock.smoother(41.45, 42.60, t)


def screen(P, pos, m, hfov):
    """-1..1 across the picture, and up in the same unit; depth."""
    X = (P - pos) @ m; d = -X[..., 2]; f = 1 / math.tan(math.radians(hfov) / 2); return X[..., 0] / d * f, X[..., 1] / d * f, d


def theirs(f, ring=0, i=0, nu=161, nv=301):
    t = f / 60; p = tm_path.path(t); P, U, Q = lotus.petal(ring, i, bud_open(t), nu, nv); m = np.array(p["m"])[:3, :3]; return (*screen(P @ R.T + BASE, np.array(p["pos"]), m, p["hfov"]), U, Q)


def ours(f, u, v):
    t = f / 60; a, k = F.cover_pose(F.cover_time(t)); S = sum(np.interp(a, F.STAGES, np.eye(len(F.STAGES))[s]) * F.sheet(u, v, x, 77, True) for s, x in enumerate(F.STAGES)) * F.SC; q0 = F.sheet(np.array([0.]), np.array([.6]), 3.0, 77, True)[0] * F.SC; c, s = math.cos(-.75 * k), math.sin(-.75 * k)
    X = np.stack([S[:, 0], c * S[:, 1] - s * S[:, 2], s * S[:, 1] + c * S[:, 2]], 1); X = np.stack([X[:, 1], -X[:, 0] + q0[0] - 1.3 * k, X[:, 2] + 1.16 - q0[2] - .3 * k], 1); P = np.stack([X[:, 0], -X[:, 2], X[:, 1]], 1)
    pos, (yaw, pit, rol) = O.camera(t); y, p, r = np.radians([yaw, pit, rol]); fw = np.array([math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)]); rt = np.array([math.cos(y), -math.sin(y), 0]); up = np.cross(rt, fw); rt, up = rt * math.cos(r) - up * math.sin(r), up * math.cos(r) + rt * math.sin(r); return screen(P, pos, np.stack([rt, up, -fw], 1), 74 + 6 * O.smooth(43.2, 44.9, t))


def join_map(u, v):
    """Their petal's (u -1..1, q 0..1) for every point of ours. In the first picture exactly what they show there; outside it the veins run on along our own petal: up to its tip, where they meet, and down to its foot."""
    x, y, d = ours(F0, u.ravel(), v.ravel()); X, Y, D, U, Q = theirs(F0, 0, 0, 241, 801); ok = (D > .05) & (abs(X) < 1.5) & (abs(Y) < .95) & (Q < .97); g = griddata((X[ok], Y[ok]), np.stack([U[ok], Q[ok]], 1), (x, y))
    good = np.isfinite(g[:, 0]) & (d > .05) & (abs(x) < 1.25) & (abs(y) < .85); p = np.stack([u.ravel(), 2 * v.ravel()], 1); k = np.where(good)[0]; k = k[:: max(1, len(k) // 1400)]; fit = RBFInterpolator(p[k], g[k], kernel="thin_plate_spline", smoothing=1e-7); far = fit(p); full = np.where(good[:, None], g, far)
    e = np.clip(np.maximum(abs(x) / 1.25, abs(y) / .85), 0, 9); w = np.clip((e - .86) / .14, 0, 1); w = (w * w * (3 - 2 * w))[:, None]; full = full * (1 - w) + far * w                     # from what they show to the smooth continuation
    lo, hi = .57, .82; at = lambda c: fit(np.stack([u.ravel(), np.full(u.size, 2 * c)], 1)); V = v.ravel(); s3 = lambda a, b, z: (lambda q: q * q * (3 - 2 * q))(np.clip((z - a) / (b - a), 0, 1)); up, dn = s3(hi, .97, V)[:, None], s3(lo, .46, V)[:, None]
    A, B = at(hi), at(lo); A[:, 1] = A[:, 1] + (1.0 - A[:, 1]) * np.clip((V - hi) / (1 - hi), 0, 1) * .8; B[:, 1] = B[:, 1] * np.clip(V / lo, 0, 1); full = full * (1 - up) + A * up; full = full * (1 - dn) + B * dn; return full.reshape(*u.shape, 2), good.reshape(u.shape), x.reshape(u.shape), y.reshape(u.shape)


if __name__ == "__main__":
    u, v = F.cover_grid(); m, good, x, y = join_map(u, v); os.makedirs(H + "/tex/worlds", exist_ok=True); np.save(H + "/tex/worlds/cover_join.npy", np.stack([m[..., 0] * .5 + .5, m[..., 1]], -1).astype(np.float32)); inside = (abs(x) < 1) & (abs(y) < 1 / ASP); print("points in the first picture", inside.sum(), "of them straight from their petal", (inside & good).sum())
    du = np.diff(m[..., 0], axis=1)[80:, 4:-4]; print("the pattern never folds back:", bool((du > 0).all()), f"u {m[80:, :, 0].min():.2f}..{m[80:, :, 0].max():.2f} q {m[80:, :, 1].min():.2f}..{m[80:, :, 1].max():.2f}")
