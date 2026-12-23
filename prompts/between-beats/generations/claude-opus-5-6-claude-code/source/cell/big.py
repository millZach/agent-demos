"""The large soft bodies of the cell as npz meshes (units of 10 nm). py/bin/python cell/big.py mito er wall sacs"""
import numpy as np, sys, os, time
from scipy import ndimage as nd
from scipy.spatial import Delaunay, cKDTree
from skimage import measure
O = "/root/work/beats/assets/cell"; os.makedirs(O, exist_ok=True)
RN, CN = 300.0, np.array([0, 0, 12.0 - 300.0])                  # the nucleus: radius and centre

def field(shape, cell, seed):
    """smooth noise volume, about -1..1, cell = size of a lump in voxels"""
    rng = np.random.default_rng(seed); s = [int(np.ceil(n / cell)) + 4 for n in shape]; g = rng.standard_normal(s).astype(np.float32)
    out = nd.affine_transform(g, np.full(3, 1 / cell), offset=1.3, output_shape=shape, order=3, mode="nearest"); return out / out.std() * .5

def save(name, v, f, **k):
    np.savez(f"{O}/{name}.npz", v=np.asarray(v, np.float32), f=np.asarray(f, np.int32), **{a: np.asarray(b, np.float32) for a, b in k.items()}); print(name, len(v), "points", len(f), "faces", np.round(np.ptp(v, axis=0), 1), flush=True)

def bend(v, L, seed):
    """a straight body along z onto a soft curve"""
    r = np.random.default_rng(seed); s = np.linspace(-L * .7, L * .7, 200); a, b, p, q = r.uniform(.20, .32), r.uniform(.10, .18), r.uniform(0, 6), r.uniform(0, 6)
    cx = a * L * np.sin(s / L * 3.0 + p); cy = b * L * np.sin(s / L * 4.4 + q); c = np.stack([cx - cx.mean(), cy - cy.mean(), s], 1); t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    n = np.cross(t, [0, 1, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; m = np.cross(t, n); z = v[:, 2]; I = lambda A: np.stack([np.interp(z, s, A[:, i]) for i in range(3)], 1)
    return I(c) - v[:, :1] * I(n) - v[:, 1:2] * I(m)

def mito():
    for k, (L, R) in enumerate([(210, 23), (260, 20), (165, 25), (330, 21)]):
        vx = 1.05; nx = int(2 * (R * 1.3 + 14) / vx); nz = int((L + 2 * R + 34) / vx); sh = (nx, nx, nz); X, Y, Z = np.meshgrid(*[(np.arange(n) - n / 2) * vx for n in sh], indexing="ij", sparse=True)
        lump = field(sh, 30, 10 + k) * 6.5 + field(sh, 12, 30 + k) * 1.8; zz = np.clip(Z, -L / 2 + R, L / 2 - R); waist = 1 + .12 * np.sin(Z / L * 11 + k * 2) + .1 * np.sin(Z / L * 23 + k)
        d = R * waist - np.sqrt(X * X + Y * Y + (Z - zz) ** 2) + lump                 # depth under the outer skin
        v, f, n, _ = measure.marching_cubes(nd.gaussian_filter(d.astype(np.float32), .8), 0); v = (v - np.array(sh) / 2) * vx; save(f"mito{k}_skin", bend(v, L, k), f[:, ::-1])
        # inner skin: a body cut by thin folds that reach in from the side, each from another direction, wandering
        w = field(sh, 14, 50 + k) * 5.0 + field(sh, 7, 60 + k) * 1.2; sp = 4.9; ph = (Z + w) / sp; i = np.floor(ph); u = np.abs(ph - i - .5) * sp; rng = np.random.default_rng(k); an = rng.uniform(0, 6.283, 400); de = rng.uniform(-.95, .1, 400); j = (i.astype(int) + 200) % 400
        # stacked thin leaves, each cut off somewhere else, with a few lumps between them
        reach = X * np.cos(an[j]) + Y * np.sin(an[j]) + (1.05 - .6 * rng.random(400)[j]) * R; hole = field(sh, 9, 70 + k); leaf = np.minimum(np.minimum(1.15 + .25 * field(sh, 8, 80 + k) - u, reach * .35), (.62 - hole) * 3.0)
        b = np.minimum(d - 3.4, leaf); v, f, n, _ = measure.marching_cubes(nd.gaussian_filter(b.astype(np.float32), .5), 0)
        dep = nd.map_coordinates(d.astype(np.float32), v.T, order=1); v = (v - np.array(sh) / 2) * vx; save(f"mito{k}_in", bend(v, L, k), f[:, ::-1], cav=1 - np.clip((dep - 3.2) / 9, 0, 1))

def clear(z):                                                    # the empty way down the axis, for large things
    return np.maximum(46, 24 + .30 * np.maximum(z, 0))

def er():
    vx = 3.1; ext = np.array([[-470, 470], [-400, 400], [-190, 420]], float); sh = tuple(((ext[:, 1] - ext[:, 0]) / vx).astype(int)); X, Y, Z = np.meshgrid(*[ext[i, 0] + np.arange(sh[i]) * vx for i in range(3)], indexing="ij", sparse=True)
    s = np.sqrt(X * X + Y * Y + (Z - CN[2]) ** 2).astype(np.float32); W = field(sh, 30, 1) * 26 + field(sh, 13, 2) * 5; ph = (s + W - RN) / 21; i = np.floor(ph); d = np.abs(ph - i - .5) * 21
    M = field(sh, 34, 3) + .35 * field(sh, 9, 4); M = M + .75 * np.exp(-((X + 240) ** 2 + (Y - 180) ** 2 + (Z - 110) ** 2) / 150 ** 2) + .5 * np.exp(-((X - 250) ** 2 + (Y + 40) ** 2 + (Z - 140) ** 2) / 120 ** 2); band = np.minimum(s - RN - 10, 150 - (s - RN))
    sheet = np.minimum(np.minimum(2.5 - d, (M - .12) * 22), band * .5); holes = field(sh, 7, 5); sheet = np.minimum(sheet, (.95 - holes) * 7)
    a, b = field(sh, 15, 6), field(sh, 15, 7); tube = (2.3 - np.sqrt(a * a + b * b) * 26); tube = np.minimum(tube, (M + .55) * 20); tube = np.minimum(tube, (s - RN - 12) * .5)
    f = np.maximum(sheet, tube); f = np.minimum(f, (np.sqrt(X * X + Y * Y) - clear(Z)) * .5)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import layout; XX = np.stack(np.broadcast_arrays(X, Y, Z), -1).reshape(-1, 3).astype(np.float32); f = np.minimum(f, (layout.dist(XX).reshape(sh) - 6) * .5)
    f = nd.gaussian_filter(f, .75); f[[0, -1]] = f[:, [0, -1]] = -1; f[:, :, [0, -1]] = -1
    v, fa, n, _ = measure.marching_cubes(f, 0); v = v * vx + ext[:, 0]
    # drop crumbs
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    m, lab = connected_components(coo_matrix((np.ones(len(fa) * 2), (np.r_[fa[:, 0], fa[:, 1]], np.r_[fa[:, 1], fa[:, 2]])), shape=(len(v),) * 2)); big = np.bincount(lab)[lab] > 700; keep = big[fa[:, 0]]; u, inv = np.unique(fa[keep], return_inverse=True); v = v[u]; fa = inv.reshape(-1, 3)[:, ::-1]
    save("er", v, fa); fn = np.cross(v[fa[:, 1]] - v[fa[:, 0]], v[fa[:, 2]] - v[fa[:, 0]]); A = np.linalg.norm(fn, axis=1); fn /= A[:, None] + 1e-9; rng = np.random.default_rng(5); c = v[fa].mean(1)
    # ribosomes in curls and patches on the sheets
    pick = rng.choice(len(fa), 40000, p=A / A.sum()); p, n = c[pick], fn[pick]; g = np.sin(p[:, 0] / 9 + 2 * np.sin(p[:, 1] / 13)) * np.sin(p[:, 1] / 8 + 2 * np.sin(p[:, 2] / 11)); ok = g > -.25; p, n = p[ok], n[ok]; t = cKDTree(p); alive = np.ones(len(p), bool)
    for i, nb in enumerate(t.query_ball_point(p, 2.9)):
        if alive[i]:
            alive[[q for q in nb if q > i]] = False
    p, n = p[alive], n[alive]; np.savez(f"{O}/er_ribo.npz", p=p + n * 1.15, n=n); print("ribosomes", len(p))

def sph(q):
    """flat equal-area map -> the nucleus' sphere; q = 0 is the pole that looks at us (z = 12)"""
    r = np.linalg.norm(q, axis=1); th = 2 * np.arcsin(np.clip(r / (2 * RN), 0, 1)); k = np.where(r > 1e-6, np.sin(th) / np.maximum(r, 1e-6), 1 / RN); n = np.stack([q[:, 0] * k, q[:, 1] * k, np.cos(th)], 1); return n

def wall():
    rng = np.random.default_rng(12); Rm = 330; G = [np.zeros(2)]                    # gates: poisson, 22 to 40 apart, a little clustered
    for _ in range(60000):
        r = Rm * np.sqrt(rng.random()); a = rng.random() * 6.283; p = np.array([r * np.cos(a), r * np.sin(a)]); need = 16.5 + 11 * (.5 + .5 * np.sin(p[0] / 37 + 1) * np.sin(p[1] / 31 + 2))
        if min(np.hypot(*(np.array(G) - p).T)) > need: G.append(p)
    G = np.array(G); print("gates", len(G)); r1 = 5.6; Q = []
    for rad, m in ((r1, 44), (5.75, 44), (6.0, 44), (6.4, 44), (7.0, 40), (7.9, 36), (9.2, 32)):
        a = np.arange(m) / m * 6.283 + rad; Q.append((G[:, None] + rad * np.stack([np.cos(a), np.sin(a)], 1)[None]).reshape(-1, 2))
    ring = np.vstack(Q); fill = []; x = rng.uniform(-Rm - 12, Rm + 12, (900000, 2)); keepd = rng.random(len(x)) < np.clip(1.0 / (1 + np.hypot(*x.T) / 60) ** 1.2, .1, 1); x = x[keepd]; T = cKDTree(G); x = x[(T.query(x)[0] > 9.9) & (np.hypot(*x.T) < Rm + 12)]
    sp = .95 * (1 + np.hypot(*x.T) / 110); kt = cKDTree(x); alive = np.ones(len(x), bool)
    for i, nb in enumerate(kt.query_ball_point(x, sp)):
        if alive[i]:
            alive[[q for q in nb if q != i]] = False
    q = np.vstack([ring, x[alive]]); tri = Delaunay(q).simplices; mid = q[tri].mean(1); dd = T.query(mid)[0]; tri = tri[(dd > r1 - .02) & (np.hypot(*mid.T) < Rm)]
    e1 = q[tri[:, 1]] - q[tri[:, 0]]; e2 = q[tri[:, 2]] - q[tri[:, 0]]; fl = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] < 0; tri[fl] = tri[fl][:, ::-1]
    d = T.query(q)[0]; dip = -1.6 * np.clip(1 - np.sqrt(np.clip(1 - np.clip((7.4 - d) / (7.4 - r1), 0, 1) ** 2, 0, 1)), 0, 1)
    import cv2                                                                    # slow swells between the gates
    sw = 1.5 * np.sin(q[:, 0] / 17 + 1.7 * np.sin(q[:, 1] / 23)) * np.sin(q[:, 1] / 15 + 1.3 * np.sin(q[:, 0] / 29)) * np.clip((d - 7) / 12, 0, 1); n = sph(q); H = dip + sw
    save("wall_out", CN + n * (RN + H)[:, None], tri, cav=np.clip((9.5 - d) / 4, 0, 1)); save("wall_in", CN + n * (RN - 3.2 - H * .9)[:, None], tri[:, ::-1])
    gn = sph(G); np.savez(f"{O}/gates.npz", p=CN + gn * (RN - 1.6)[None] if 0 else CN + gn * (RN - 1.6), n=gn)
    # ribosomes on the outer skin
    y = rng.uniform(-Rm, Rm, (26000, 2)); y = y[(np.hypot(*y.T) < Rm) & (T.query(y)[0] > 9)]; g = np.sin(y[:, 0] / 7 + 2 * np.sin(y[:, 1] / 9)) * np.sin(y[:, 1] / 6.5); y = y[g > .1]; kt = cKDTree(y); alive = np.ones(len(y), bool)
    for i, nb in enumerate(kt.query_ball_point(y, 3.0)):
        if alive[i]: alive[[k for k in nb if k != i]] = False
    y = y[alive]; n = sph(y); sw = 1.5 * np.sin(y[:, 0] / 17 + 1.7 * np.sin(y[:, 1] / 23)) * np.sin(y[:, 1] / 15 + 1.3 * np.sin(y[:, 0] / 29)) * np.clip((T.query(y)[0] - 7) / 12, 0, 1); np.savez(f"{O}/wall_ribo.npz", p=CN + n * (RN + sw + 1.15)[:, None], n=n); print("wall ribosomes", len(y))

for n in sys.argv[1:]:
    t = time.time(); globals()[n](); print(n, f"{time.time() - t:.0f} s", flush=True)
