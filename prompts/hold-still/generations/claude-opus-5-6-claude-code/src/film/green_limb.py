"""Hold Still, green: how the big limb of January 2006 falls (used by green_grow.crown)"""
import numpy as np
T_CRACK, T_FREE = 32.45, 32.80                  # the first crack; the moment it comes free
STEM = np.array([-1.75, -1.75, 39.9])                    # where it sits on the trunk
T_HIT = 34.80                                # second in which the limb of 2006 hits the ground


ELBOW = np.array([-7.6, -7.6, 40.2])                                        # where the limb bends, on the tree
LAND, ALONG, STUB, LIFT = np.array([-7.2, -9.3]), 342., 79., .40                       # where the bend hits the ground, compass of the long part, compass of the torn end that points up


def _turn(elev):
    u = np.array([np.sin(np.radians(ALONG)) * np.cos(np.radians(elev)), np.cos(np.radians(ALONG)) * np.cos(np.radians(elev)), np.sin(np.radians(elev))]); c = (1 - LIFT * LIFT) ** .5; b = np.array([np.sin(np.radians(STUB)) * c, np.cos(np.radians(STUB)) * c, LIFT]); b -= u * (b @ u); b /= np.linalg.norm(b)
    r = -np.array([-.7071, -.7071, 0]); z = np.array([0, 0, 1.]); A = np.stack([r, z, np.cross(r, z)], 1); B = np.stack([b, u, np.cross(b, u)], 1); return B @ A.T


def _part(R, f):
    """the share f of a turn"""
    a = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)); k = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * np.sin(a) + 1e-9); a = a * f; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def limb(year, t):
    """the limb of January 2006: it breaks, turns over while it falls, its bend hits first, then the long part drops flat. -> (3x3, place) or None when it is gone. t = second of the film"""
    if t is None: return (np.eye(3), np.zeros(3)) if year < 2006.02 else None
    import ground
    zg = float(ground.height(*LAND)) + .75; R1 = _turn(17.)
    if t <= T_CRACK: return np.eye(3), np.zeros(3)
    c = min((t - T_CRACK) / (T_HIT - T_CRACK), 1.)
    if t < T_HIT:                                                               # it cracks and sags at the torn end for a moment, then it comes free; seen from 84 m the fall lasts 2 s instead of 3
        s = min((t - T_CRACK) / (T_FREE - T_CRACK), 1.); f = max(t - T_FREE, 0.) / (T_HIT - T_FREE); g_ = .045 * s ** 2.2; R = _part(R1, g_ + (1 - g_) * f ** 1.35 if f > 0 else g_); q = _part(R1, g_)
        d = STEM - ELBOW; hang = STEM - q @ d - ELBOW if f <= 0 else STEM - _part(R1, .045) @ d - ELBOW                  # while it hangs it turns about the place where it sits on the trunk
        a = ELBOW + hang; v = .35; p = np.array([*(a[:2] + (LAND - a[:2]) * f), a[2] - (a[2] - zg) * (v * f * f * .5 + (1 - v * .5) * f * f)])
    else:
        w = min((t - T_HIT) / .30, 1.); R = _turn(17. - 13.5 * w * w); p = np.array([*LAND, zg])
        if t > ROT[1]: return None
    return R, p - R @ ELBOW


ROT = (35.08, 35.50)                                                        # seconds in which the lying limb rots away (thirteen years)
def rot(t): k = min(max((t - ROT[0]) / (ROT[1] - ROT[0]), 0.), 1.) if t is not None else 0.; return k * k * (3 - 2 * k)


def squash(t):
    """the needles and the thin wood give way when the limb strikes: pressed together over the ground, a short spring back, then they lie. -> 4x4 in the world"""
    Q = np.eye(4); u = -1. if t is None else t - (T_HIT - .05)
    if u <= 0: return Q
    import ground
    f = 1 - .50 * (1 - np.exp(-7. * u) * np.cos(12. * u)); w = 1 + .10 * (1 - f) / .5; zg = float(ground.height(*LAND)); Q[:3, :3] = np.diag([w, w, f]); Q[:3, 3] = np.array([LAND[0] * (1 - w), LAND[1] * (1 - w), zg * (1 - f)]); return Q


def sunk(P, thin=0.):
    """where points of the limb (in its own place on the tree) end up when it has rotted: flat on the ground under them"""
    import ground
    R, p = limb(2006.06, T_HIT + .30); W = P @ R.T + p; W[:, 2] = ground.height(W[:, 0], W[:, 1]) - .10 + thin; return (W - p) @ R


def limb_soups(w, seed=5):
    """the limb close up: one bark skin along its whole way, the torn end, and the thinner wood. -> soup, uv, soup, soup"""
    import green_mesh as G, green_trees as T, green_fork as K
    from green_mesh import nrm
    g = np.random.default_rng(seed); a = np.radians(228.); h = np.array([np.sin(a), np.cos(a), 0]); u = np.linspace(0, 1, 40)[:, None]; q = np.clip((u - .16) / .84, 0, 1); way = h * (1.9 + 9.5 * np.minimum(1, u * 2.3) ** .8 + 2.2 * u) + np.array([0, 0, 1.]) * (39.8 + 1.2 * u + 21. * q * q * (3 - 2 * q));          # the way of green_crown.limb2006
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]; H = L[-1]; s = np.linspace(0, H, 160); P = np.stack([np.interp(s, L, way[:, k]) for k in range(3)], 1); k = np.exp(-.5 * (np.arange(-14, 15) / 6.) ** 2); k /= k.sum(); E = np.concatenate([2 * P[0] - P[14:0:-1], P, 2 * P[-1] - P[-2:-16:-1]]); P = np.stack([np.convolve(E[:, j], k, 'valid') for j in range(3)], 1); D = nrm(np.gradient(P, s, axis=0))
    a = np.zeros_like(P); a[0] = nrm(np.cross(D[0], [0, 0, 1.]))
    for i in range(1, len(P)): a[i] = nrm(a[i - 1] - D[i] * (a[i - 1] @ D[i]))
    b = np.cross(D, a); r = lambda q: 1.02 * (1 - q / H * .999) ** .55 * (1 - .25 * q / H) + .05 + .10 * np.exp(-q / 1.2)
    n0 = 26; z = np.linspace(0, H, 60); th = np.linspace(0, 2 * np.pi, n0 + 1); sw = 1 + .05 * np.sin(2 * th[None] + z[:, None] * .35) + .035 * np.sin(3 * th[None] - z[:, None] * .6 + 1); v = np.stack([np.cos(th)[None] * r(z)[:, None] * sw, np.sin(th)[None] * r(z)[:, None] * sw, np.repeat(z[:, None], n0 + 1, 1)], -1); tr = dict(v=v.reshape(-1, 3)); m, uv = T.giant_bark(tr, n0, True, seed, .34, .75, 0.); q = np.asarray(m['v'], float); jag = .10 + .55 * np.abs(np.sin(np.arctan2(q[:, 1], q[:, 0]) * 3.5 + 1)) ** 3 + .22 * np.abs(np.sin(np.arctan2(q[:, 1], q[:, 0]) * 11.)) ** 2; q[:, 2] = np.where(q[:, 2] < 1.2, q[:, 2] - jag * (1 - np.clip(q[:, 2], 0, 1.2) / 1.2), q[:, 2])
    at = lambda q: np.stack([np.interp(q[:, 2], s, P[:, j]) + q[:, 0] * np.interp(q[:, 2], s, a[:, j]) + q[:, 1] * np.interp(q[:, 2], s, b[:, j]) for j in range(3)], 1) + np.minimum(q[:, 2:], 0) * D[0]; ax = q * [.05, .05, 1.]; m['v'] = at(q).astype(np.float32); m['sunk'] = sunk(at(ax * [0, 0, 1.]), .0) + (at(ax) - at(ax * [0, 0, 1.]))
    nr, nt = 70, 260; u = np.linspace(0, 1, nr)[:, None]; t2 = np.linspace(0, 2 * np.pi, nt + 1)[None]; R0 = r(0.) * .93; X, Y = u * R0 * np.cos(t2), u * R0 * np.sin(t2)

    def cells(size):
        """uneven bundles of fibres: every bundle breaks at its own length"""
        n = int(4.6 / size ** 2); c = g.uniform(-1.15, 1.15, (n, 2)); Z = np.stack([X.ravel(), Y.ravel()], 1).astype(np.float32); c = c.astype(np.float32); d, j = [], []
        for i in range(0, len(Z), 2000): e = np.hypot(Z[i:i + 2000, None, 0] - c[None, :, 0], Z[i:i + 2000, None, 1] - c[None, :, 1]); o = np.argpartition(e, 1, 1)[:, :2]; f = np.take_along_axis(e, o, 1); k = np.argsort(f, 1); d.append(np.take_along_axis(f, k, 1)); j.append(np.take_along_axis(o, k, 1))
        d, j = np.concatenate(d), np.concatenate(j); return g.random(n)[j[:, 0]].reshape(X.shape), np.clip((d[:, 1] - d[:, 0]) / size, 0, 1).reshape(X.shape)
    (c1, e1), (c2, e2), (c3, e3) = cells(.30), cells(.10), cells(.045); h = .95 * c1 ** 2.2 * (.4 + .6 * e1) + .50 * c2 ** 2 * (.3 + .7 * e2) + .16 * c3 * e3; h = h * np.clip((1 - u) * 9, 0, 1) - .22 * np.clip(u * 9 - 8, 0, 1) - .10; Q = np.stack([X, Y, -h], -1).reshape(-1, 3); k = np.arange(nr - 1)[:, None] * (nt + 1) + np.arange(nt)[None]; f = np.stack([k, k + nt + 1, k + nt + 2, k + 1], -1).reshape(-1, 4); f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); col = np.zeros((len(Q), 4)); col[:, 0] = np.clip(.25 + .8 * h, 0, 1).ravel(); col[:, 1] = np.broadcast_to(np.clip((u - .80) * 7, 0, 1), X.shape).ravel(); torn = G.soup(at(Q), f, col); import green_dead as DW; sp = G.join([DW.needles_of_wood(P[0], nrm(-D[0] + g.normal(0, .17, 3)), .85, g, 14, .34) for _ in range(4)]); sp['c'][:, 0] = .7; sp['c'][:, 1] = .1; torn = G.join([torn, sp]); torn['sunk'] = sunk(P[0] + .05 * (np.asarray(torn['v'], float) - P[0]))
    W = w['wood']; first = 39 * 3 * 18; keep = (W['f'] >= first).all(1); rest = dict(v=W['v'][first:], f=W['f'][keep] - first, c=W['c'][first:]); return m, uv, torn, rest
