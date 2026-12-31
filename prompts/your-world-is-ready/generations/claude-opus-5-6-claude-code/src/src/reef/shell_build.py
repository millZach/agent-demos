"""The laptop: a hinged scallop. ./W -m 2 -t 4 -p src/reef/shell_build.py  -> cache/reef/shell_*.npz
Shell frame: x = u (right), y = away from the hinge, z = out of the inner side. Both valves are built in this frame, the hinge is y = 0."""
import numpy as np

from lib import cell, fbm, grid_faces, join, normals, save, ss
from setting import OPEN

BX, BY = .2555, .1615                            # half size of the bed for the sheet, corners rounded (a square power curve)
SW, SH, YC = .469, .293, .165                    # the app, and its middle measured from the hinge


def outline(phi):
    """distance from the umbo to the edge for a direction phi (0 = straight away from the hinge)"""
    d = np.stack([np.sin(phi), np.cos(phi)], -1)
    r = np.full(phi.shape, .0)
    lo, hi = np.full(phi.shape, .05), np.full(phi.shape, .60)
    def inside(p):
        x, y = np.abs(p[..., 0]), p[..., 1]
        e = np.sqrt((x / .322)**2 + ((y - .212) / .236)**2) - 1
        ear = np.maximum(np.maximum((x - .272 - .02 * np.sin(np.clip(y, 0, .1) * 30)) / .3, (y - .085) / .3), (-.004 - y) / .3)
        k = .10
        h = np.maximum(k - np.abs(e - ear), 0) / k
        return np.minimum(e, ear) - h * h * k * .25
    for _ in range(40):
        m = (lo + hi) / 2
        q = inside(d * m[..., None])
        lo, hi = np.where(q < 0, m, lo), np.where(q < 0, hi, m)
    return (lo + hi) / 2


def valve(upper, seed, na=1500, nr=520):
    phi = np.linspace(-np.pi / 2 * 1.0, np.pi / 2 * 1.0, na)
    ro = outline(phi)
    x_edge, y_edge = ro * np.sin(phi), ro * np.cos(phi)
    disc = ss(.13, .22, y_edge) + ss(.03, .13, y_edge) * .0
    nrib = 23
    warp = phi / (np.pi / 2)
    m = 1 if upper else -1                       # the lower valve is turned by half a turn: mirrored ribs, so that the edges fit when it is shut
    rib = np.cos(warp * np.pi * nrib + .5 * np.sin(m * warp * 7 + 3)) * (.8 + .2 * np.sin(m * phi * 31 + 3))
    tau = np.linspace(0, 1, nr)
    tau = 1 - (1 - tau)**1.25
    T, Ph = np.meshgrid(tau, phi, indexing="ij")
    Rb, Di = np.broadcast_to(rib, T.shape), np.broadcast_to(disc, T.shape)
    rng = np.random.default_rng(seed)
    P0 = np.stack([T * x_edge, T * y_edge, np.full(T.shape, seed * 1.0)], -1)
    wob = fbm(P0, 1 / .09, seed, 3) * .004
    nib = 1 + (.006 * Rb * Di + .004 * fbm(P0, 1 / .02, seed + 3, 3)) * ss(.85, 1, T)      # scalloped edge
    X, Y = T * x_edge * nib, T * y_edge * nib - .004
    edge = ss(.80, 1.0, T)
    # inner side
    ingrow = ss(.70, 1.0, T) * Di
    lip = .010 * ss(.86, 1.0, T) - .007 * ss(.93, 1.0, T)
    wave = .0052 * Rb * ingrow * (1 if upper else -1)
    q = ((np.abs(X) / (BX + .0015))**8 + (np.abs(Y - YC) / (BY + .0015))**8)**.125
    if upper:
        zin = lip + wave + wob * ss(1.0, 1.25, q)
        zin = np.where(q < 1.0, .0006, .0006 * (1 - ss(1.0, 1.10, q)) + zin * ss(1.0, 1.10, q))
        zin -= .0028 * (1 - ss(.930, .970, q))                   # shallow bed: app and pearl sheet lie in it, the sheet runs out flush with the shell
    else:
        bowl = 1 - ss(.45, .97, T + .25 * (1 - Di))
        zin = lip * .5 + wave - .016 * bowl + wob * .6
    grow = np.zeros(T.shape)
    lines = np.sort(rng.uniform(.25, 1, 60))
    a = rng.uniform(.3, 1, 60)
    for l, k in zip(lines, a):
        grow += k * np.exp(-np.clip((T - l + .004 * np.sin(Ph * 9 + l * 40)) / .0022, 0, 9)) * (T >= l - .004 * np.sin(Ph * 9 + l * 40))
    zin += -grow * .00030 * (q > 1.02 if upper else 1) - .00012 * fbm(P0, 1 / .006, 7, 3)
    # outer side
    dome = (.060 if upper else .030) * (1 - np.abs(T * np.where(np.abs(phi) > 1.2, 1, 1))**2.2)**.62 * (.45 + .55 * Di)
    ribo = .0068 * Rb * Di * T**.8 * ss(0, .2, T) + .0018 * np.cos(warp * np.pi * 70) * (1 - Di) * T
    g2 = np.zeros(T.shape)
    for l in np.sort(rng.uniform(.12, 1, 46)):
        s = T - l + .006 * np.sin(Ph * 5 + l * 30)
        g2 += np.exp(-np.clip(s / .006, 0, 9)) * (s >= 0) * rng.uniform(.3, 1)
    zout = -(.0042 * (1 - .75 * edge) + dome) - ribo - g2 * .0009 - .0012 * fbm(P0, 1 / .012, 9, 4) - .003 * np.abs(fbm(P0, 1 / .05, 12, 3))
    zout = np.minimum(zout, zin - .0016 - .002 * (1 - edge))
    if not upper:
        zout = np.minimum(zout, zin - .003)
    A = np.stack([X, Y, zin], -1).reshape(-1, 3)
    B = np.stack([X, Y, zout], -1).reshape(-1, 3)
    n = na
    F = grid_faces(nr, na)
    FA = F[:, ::-1]
    FB = F + len(A)
    e0 = (nr - 1) * na + np.arange(na)
    rim = np.stack([e0[:-1], e0[1:], e0[1:] + len(A), e0[:-1] + len(A)], 1)
    V = np.concatenate([A, B])
    F = np.concatenate([FA, FB, rim]).astype(np.int32)
    N = normals(V, F)
    if N[(nr // 2) * na + na // 2, 2] < 0:
        F = F[:, ::-1]
    aux = np.concatenate([np.stack([T, Ph, np.zeros(T.shape), g], -1).reshape(-1, 4) for g in (grow,)] + [np.stack([T, Ph, np.ones(T.shape), g2], -1).reshape(-1, 4)])
    return V, F, aux, (X[:, ::8], Y[:, ::8], zin[:, ::8])


def pearl_sheet():
    """the thin sheet over the app: clear in the middle, mother-of-pearl towards its edge"""
    nx, ny = 700, 460
    x, y = np.linspace(-1, 1, nx), np.linspace(-1, 1, ny)
    X, Y = np.meshgrid(x, y, indexing="ij")
    q0 = np.maximum(np.abs(X), np.abs(Y))
    k = q0 / np.maximum((np.abs(X)**8 + np.abs(Y)**8)**.125, 1e-9)
    X, Y = X * k * BX, Y * k * BY
    P = np.stack([X, Y, 0 * X], -1)
    q = q0
    z = .0013 + (.00035 * fbm(P, 1 / .06, 3, 2) + .00006 * fbm(P, 1 / .012, 5, 2)) * (1 - ss(.86, .97, q))
    z -= .0013 * ss(.940, 1.02, q)
    ph = np.arctan2(X, Y + YC + .004)                            # the same growth coordinates as on the valve: its lines run on through the sheet
    T = np.hypot(X, Y + YC + .004) / outline(ph.ravel()).reshape(X.shape)
    return np.stack([X, Y + YC, z], -1).reshape(-1, 3), grid_faces(nx, ny), np.stack([X, Y, T, ph], -1).reshape(-1, 4)


def setting():
    """a thin raised lip of mother-of-pearl around the picture, like the setting of a gem. aux = along (metres), across (0 in .. 1 out), 0, 0"""
    a, b, yc, r = OPEN
    sx, sy = a - r, b - r
    c, d = [], []                                                # the line round the opening and its direction outwards
    for (cx, cy, a0), (lx, ly) in zip(((sx, sy, 0), (-sx, sy, 90), (-sx, -sy, 180), (sx, -sy, 270)), ((-2*sx, 0), (0, -2*sy), (2*sx, 0), (0, 2*sy))):
        w = np.radians(np.linspace(a0, a0 + 90, 61))
        o = np.stack([np.cos(w), np.sin(w)], 1)
        c.append([cx, cy] + r * o); d.append(o)
        k = np.linspace(0, 1, int(np.hypot(lx, ly) / .0010))[1:-1, None]
        c.append(c[-1][-1] + k * [lx, ly]); d.append(np.repeat(o[-1:], len(k), 0))
    c, d = np.concatenate(c), np.concatenate(d)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    # across: up out of the deep, a small round shoulder, a softly domed top, down to the outside into a fine joint
    w = np.linspace(0, np.pi / 2, 12)
    O = np.r_[0, 0, .0013 * (1 - np.cos(w)), np.linspace(.0013, .0058, 14)[1:-1], .0058 + .0013 * np.sin(w), .0071, .0071]
    Z = np.r_[-.0024, .0022, .0035 + .0013 * np.sin(w), .0048 + .0005 * np.sin(np.linspace(0, np.pi, 14))[1:-1], .0035 + .0013 * np.cos(w), .0010, -.0020]
    P = c[:, None] + d[:, None] * O[None, :, None]
    n, m = len(c), len(O)
    life = .00012 * fbm(np.stack([P[..., 0], P[..., 1], 0 * P[..., 0]], -1), 1 / .030, 4, 2)          # made by hand, not by a machine
    V = np.stack([P[..., 0], P[..., 1] + YC + yc, np.broadcast_to(Z, (n, m)) + life], -1)
    aux = np.stack([np.repeat(s[:, None], m, 1), np.repeat((O / O.max())[None], n, 0), 0 * life, 0 * life], -1)
    F = grid_faces(m, n, wrap_v=True)
    V, aux = V.transpose(1, 0, 2).reshape(-1, 3), aux.transpose(1, 0, 2).reshape(-1, 4)
    top = (len(O) // 2) * n + n // 3
    if normals(V, F)[top, 2] < 0:
        F = F[:, ::-1]
    return V, F, aux


def ball(n=18, m=26):
    a, b = np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, m, endpoint=False)
    A, B = np.meshgrid(a, b, indexing="ij")
    return np.stack([np.sin(A) * np.cos(B), np.sin(A) * np.sin(B), np.cos(A)], -1).reshape(-1, 3), grid_faces(n, m, wrap_v=True)


def keys(surface):
    """rows of blister pearls, larger ones at the ends of the rows, one long baroque pearl in front"""
    X, Y, Z = surface
    pts = np.stack([X.ravel(), Y.ravel()], 1)
    from scipy.spatial import cKDTree
    T = cKDTree(pts)
    zf = lambda x, y: Z.ravel()[T.query((x, y))[1]]
    S, F = ball()
    rng = np.random.default_rng(4)
    it, info = [], []
    for r, (y, n, w) in enumerate([(.070, 14, .020), (.098, 13, .0205), (.126, 12, .0215), (.154, 11, .0215)]):
        for i in range(n):
            x = (i - (n - 1) / 2) * w * 1.42 + (.004 if r % 2 else 0) + rng.normal(0, .0008)
            yy = y - .22 * x * x + rng.normal(0, .0007)
            sx, sy = w * .56 * rng.uniform(.93, 1.05), .0112 * rng.uniform(.93, 1.05)
            if i in (0, n - 1):
                sx *= 1.35; x += np.sign(x) * .005
            p = S * [sx, sy, .0068 * rng.uniform(.9, 1.1)]
            p = np.sign(p) * np.abs(p / [sx, sy, 1])**.88 * [sx, sy, 1]
            a = rng.normal(0, .06)
            p = np.stack([p[:, 0] * np.cos(a) - p[:, 1] * np.sin(a), p[:, 0] * np.sin(a) + p[:, 1] * np.cos(a), p[:, 2]], 1)
            p += .0006 * fbm(p + i * 3.1 + r, 1 / .012, 3, 2)[:, None] * S
            z = zf(x, yy)
            it.append((p + [x, yy, z + .0008], F, np.array([rng.random(), rng.random(), 2., 0])))
            info.append((x, yy, z + .0068))
    p = S * [.075, .0105, .0062]
    p[:, 1] += .004 * np.sin(p[:, 0] * 30); p += .0012 * fbm(p, 1 / .02, 5, 2)[:, None] * S
    it.append((p + [0, .186, zf(0, .186)], F, np.array([.4, .5, 2., 0])))
    V, F, A = join(it)
    return V, F, A, np.array(info)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["setting"]:
        V, F, aux = setting()
        save("shell_setting", V=V, F=F, aux=aux)
        sys.exit()
    for up, nm, seed in ((True, "upper", 3), (False, "lower", 8)):
        V, F, aux, surf = valve(up, seed)
        save("shell_" + nm, V=V, F=F, aux=aux)
        if not up:
            K = keys(surf)
            save("shell_keys", V=K[0], F=K[1], aux=K[2], info=K[3])
            from scipy.interpolate import griddata
            gx, gy = np.meshgrid(np.linspace(-.33, .33, 133), np.linspace(-.01, .46, 95), indexing="ij")
            z = griddata((surf[0].ravel(), surf[1].ravel()), surf[2].ravel(), (gx, gy), method="linear", fill_value=-.03)
            from scipy.spatial import cKDTree
            kd = K[3]
            for x, y, h in kd:
                m = ((gx - x) / .016)**2 + ((gy - y) / .013)**2 < 1
                z[m] = np.maximum(z[m], h)
            save("shell_height", z=z)
    V, F, aux = pearl_sheet()
    save("shell_sheet", V=V, F=F, aux=aux)
    V, F, aux = setting()
    save("shell_setting", V=V, F=F, aux=aux)
