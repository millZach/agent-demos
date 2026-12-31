"""Downy hair on her face, ears, neck and forearms (standard since 30 December, 15:20; WOMAN_DOWN=0 leaves it out; made, for the final at 2560x1440). Real skin against a lamp never has a hard edge: it carries a short pale down of half a millimetre to
three, 0.02 mm thick. The hairs ride on their triangle, so they follow jaw, neck and wrist. The same hairs sit on both nets of the head (closed and open mouth): nothing jumps when the nets change."""
import numpy as np
U = np.array([0., .33, .67, 1.])


def bell(p, c, r): return np.exp(-(((p - np.array(c)) / np.array(r)) ** 2).sum(1))


def face(r, z1, z2, F, n, seed=5):
    """on the closed net, all in head space (mm): x to her side (+-), y forward, z up -> places, directions, lengths in mm"""
    T = r[F]; c = T.mean(1); a = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(a, axis=1) / 2; nn = a / (2 * ar[:, None] + 1e-12); A = np.c_[np.abs(c[:, 0]), c[:, 1], c[:, 2]]
    side = bell(A, (66, -34, -30), (16, 24, 40)); jaw = bell(A, (48, -6, -84), (24, 40, 16)); lip = bell(A, (14, 30, -52), (16, 14, 8)); ear = (A[:, 0] > 66) & (c[:, 1] < -55) & (c[:, 1] > -112) & (c[:, 2] < 28) & (c[:, 2] > -48); nape = (c[:, 1] < -60) & (c[:, 2] < -40) & ~ear; brow = c[:, 2] > 14
    s = z1[F].mean(1); w = (s[:, 1] < .08) & (s[:, 2] < .30) & (z2[F][:, :, 2].mean(1) < .05) & (c[:, 2] > -150); eye = bell(A, (31, 14, -2), (17, 16, 12))
    d = w * (.45 + 1.0 * side + .55 * jaw + .5 * lip + .5 * ear + .5 * nape) * (1 - .9 * eye) * np.where(bell(A, (0, 30, -28), (13, 14, 20)) > .4, .35, 1.)
    L = (.75 + 1.35 * side + .55 * jaw + .45 * lip + .15 * ear + .9 * nape)
    sg = np.sign(c[:, :1]); D = np.concatenate([.30 * sg, np.full_like(sg, -.55), np.full_like(sg, -.80)], 1); D[brow] = np.concatenate([.8 * sg, np.full_like(sg, -.25), np.full_like(sg, .35)], 1)[brow]; D[nape] = (0, -.2, -1); D[ear] = np.concatenate([1.0 * sg, np.full_like(sg, -.5), np.full_like(sg, .25)], 1)[ear]
    rn = np.random.default_rng(seed); p = d * ar; i = rn.choice(len(F), n, p=p / p.sum()); b = rn.random((n, 2)); o = b.sum(1) > 1; b[o] = 1 - b[o]; b = np.c_[1 - b.sum(1), b]
    return dict(p=np.einsum("nk,nkc->nc", b, T[i]), d=D[i] + rn.normal(0, .28, (n, 3)), l=L[i] * np.exp(rn.normal(0, .32, n)), f=i, b=b, el=rn.uniform(.30, .75, n), n=nn[i], area=float((ar * (d > .05)).sum() / 100))


def arm(v, m1, up, F, n, axis, seed=6):
    """forearm and back of the hand. v in metres (rest of the hand), up: metres from the wrist towards the elbow, axis: from the elbow to the fingers"""
    r = v * 1000; T = r[F]; c = T.mean(1); a = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(a, axis=1) / 2; nn = a / (2 * ar[:, None] + 1e-12); dor = m1[F][:, :, 0].mean(1); u = up[F].mean(1); fore = np.clip((u - .005) / .05, 0, 1)
    d = np.clip(dor - .15, 0, 1) * (.35 + .65 * fore) * (u > -.075); L = .9 + 3.6 * fore; rn = np.random.default_rng(seed); p = d * ar; i = rn.choice(len(F), n, p=p / p.sum()); b = rn.random((n, 2)); o = b.sum(1) > 1; b[o] = 1 - b[o]; b = np.c_[1 - b.sum(1), b]
    across = np.cross(nn[i], axis); D = np.asarray(axis)[None] + .55 * across + rn.normal(0, .22, (n, 3)); return dict(p=np.einsum("nk,nkc->nc", b, T[i]), d=D, l=L[i] * np.exp(rn.normal(0, .35, n)), f=i, b=b, el=rn.uniform(.22, .60, n), n=nn[i], area=float((ar * (d > .05)).sum() / 100))


def move_to(h, r, F):
    """the same hairs on another net of the same skin: nearest triangle (Blender's own search tree)"""
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromPolygons(r.tolist(), F.tolist()); q = [t.find_nearest(x) for x in h["p"].tolist()]; i = np.array([x[2] if x[2] is not None else 0 for x in q]); far = np.array([x[3] if x[3] is not None else 9. for x in q]); P = np.array([tuple(x[0]) if x[0] is not None else (0, 0, 0) for x in q]); T = r[F[i]]; e1, e2, w = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0], P - T[:, 0]; a, b, c, d, e = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1), (w * e1).sum(1), (w * e2).sum(1); m = a * c - b * b + 1e-20; s, u = (c * d - b * e) / m, (a * e - b * d) / m; ok = far < 3.; return dict(h, f=i, b=np.clip(np.c_[1 - s - u, s, u], 0, 1), ok=ok)


def ride(h, r, F, P):
    """-> function of the second: the hairs' points in metres. P(t): the net's points at t"""
    g = F[h["f"]]; b = h["b"][..., None].astype(np.float32); T = r[g]; nn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-20; e = T[:, 1] - T[:, 0]; e /= np.linalg.norm(e, axis=1)[:, None] + 1e-20; d = h["d"] - nn * (h["d"] * nn).sum(1)[:, None]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-20; x, y = (d * e).sum(1), (d * np.cross(nn, e)).sum(1); l = h["l"] * 1e-3 * h.get("ok", 1.)
    along = l[:, None] * np.cos(h["el"])[:, None] * U; high = l[:, None] * np.sin(h["el"])[:, None] * U * (1 - .42 * U) - 6e-5; k1, k2, k0 = ((x[:, None] * along)[..., None].astype(np.float32), (y[:, None] * along)[..., None].astype(np.float32), high[..., None].astype(np.float32))
    def at(t):
        q = P(t).astype(np.float32)[g]; e1 = q[:, 1] - q[:, 0]; n = np.cross(e1, q[:, 2] - q[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-20; e1 /= np.linalg.norm(e1, axis=1)[:, None] + 1e-20; return ((q * b).sum(1)[:, None] + n[:, None] * k0 + e1[:, None] * k1 + np.cross(n, e1)[:, None] * k2).reshape(-1, 3)
    return at
