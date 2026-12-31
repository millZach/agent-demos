"""The spire on the highest tower of the ridge: the rock the silk gets caught on. It stays inside the room the silk was moved round (thorns.py, and the land), but it is carved out of the same cracked blocks as the rest of the ridge (rocks.py) and grows out of its tower. As a smooth horn with a skin of its own it looked glued on.
DEV=cpu python spire.py [cell=.3]     writes data/spire.npz: V, F, up, gone (middle x, y, radius, height: old rock that goes), landcut (middle x, y, radii, depth: the land steps back under it)"""
import sys, os, time
import numpy as np, warp as wp
from scipy.ndimage import gaussian_filter
from layout import *
import thorns
import rocks as K
from rocks import block, soft, out, rot
from land import Lev, bil

GONE = np.array([-61., 580.5, 34., 152.]); LANDCUT = np.array([-60.5, 583., 33., 20., 26.])
wp.config.quiet = True; wp.init(); dev = os.environ.get('DEV', 'cuda:0')


@wp.struct
class Horn:
    a: wp.array(dtype=wp.vec3)
    z0: float
    dz: float
    top: float
    k: float
    slab: wp.array(dtype=wp.vec4)          # broken faces: each a plane (normal, distance) ...
    span: wp.array(dtype=wp.vec2)          # ... from one height to another


@wp.func
def middle(H: Horn, z: float):
    t = (z - H.z0) / H.dz; i = wp.clamp(int(wp.floor(t)), 0, H.a.shape[0] - 2); u = wp.clamp(t - float(i), 0., 1.); return H.a[i] * (1. - u) + H.a[i + 1] * u


@wp.func
def whole(h: Lev, nz: Lev, H: Horn, p: wp.vec3):
    """How far outside the rock a point lies: the tower and the horn on it, grown together where they meet."""
    c = middle(H, p[2]); b = (wp.length(wp.vec2(p[0] - c[0], p[1] - c[1])) - c[2]) * .97 + wp.max(H.z0 - p[2], 0.) * .6; b = wp.max(b, p[2] - H.top)
    for i in range(H.slab.shape[0]):
        q_ = H.slab[i]; r = H.span[i]; b = wp.max(b, p[0] * q_[0] + p[1] * q_[1] + p[2] * q_[2] - q_[3] - 2.2 * wp.max(p[2] - r[1], 0.) - 1.1 * wp.max(r[0] - p[2], 0.))
    a = out(h, nz, p); q = wp.max(H.k - wp.abs(a - b), 0.) / H.k; return wp.min(a, b) - q * q * H.k * .25


@wp.kernel
def carve(f: wp.array3d(dtype=float), h: Lev, nz: Lev, H: Horn, o: wp.vec3, d: float, M: wp.mat33, Mi: wp.mat33, bold: float, core: float, crag: float, keepcore: float):
    i, j, k = wp.tid(); p = o + wp.vec3(float(i), float(j), float(k)) * d; S = whole(h, nz, H, p)
    if S > 3. or S < -16.: f[i, j, k] = wp.clamp(S + .6, -3., 3.); return
    c = middle(H, p[2]); up = wp.smoothstep(196., 226., p[2]); deep = 1. - up + up * wp.clamp(c[2] / 13. * bold, .16, 1.)          # a thin spire loses thin slabs, a tower thick ones
    if crag > 1.: high = wp.smoothstep(250., 262., p[2]); deep = deep * (1. - high) + high * wp.clamp(c[2] / 13. * bold * crag, .19 * crag, 1.)          # the part that sticks out of the silk is broken just as deep: with thin slabs only it looked as smooth as a pencil on the gold
    w = M * (p + wp.vec3(soft(p / 19., 71), soft(p / 19., 72), soft(p / 19., 73)) * 2.2 + wp.vec3(soft(p / 5., 74), soft(p / 5., 75), soft(p / 5., 76)) * .45)
    c1, e1 = block(w, 15., 1.9, 11); a = c1 + (w - c1) * .30; m = a + (w - a) * .52; c2, e2 = block(m, 6.2, 1.7, 23); b = c2 + (m - c2) * .34; m2 = b + (w - b) * .30; c3, e3 = block(m2, 2.5, 1.35, 37); g = c3 + (m2 - c3) * .42
    V = whole(h, nz, H, p + Mi * (g - w) * deep) + deep * ((e1[1] - .5) * 3.0 + (e2[1] - .5) * 1.9 + (e3[1] - .5) * .7 + 1.7 * wp.exp(-e1[0] / .55) + .9 * wp.exp(-e2[0] / .35)) + (.16 * soft(p / 1.6, 79) + .08 * soft(p / .8, 80)) * wp.max(deep, .4)
    v = wp.max(S + .6 - .35 * up, V + 1.5 * deep); r = wp.length(wp.vec2(p[0] - c[0], p[1] - c[1])) - core * c[2] * (1. - .45 * wp.smoothstep(250., 262., p[2]) * wp.min(crag, 1.) * keepcore); r = wp.max(r, p[2] - H.top + .8)
    if up > 0.: v = wp.min(v, r)
    f[i, j, k] = wp.clamp(v, -3., 3.)


def slabs(seed, n=13, spurs=0, sseed=0):
    """Where slabs have broken off the spire: long flat faces, each of its own height and lean, so its edges run straight although the room the silk leaves it is bent like a horn. The side the hem is pulled against stays full, there it has to touch."""
    g = np.random.default_rng(seed); H = thorns.horn(0)[1]; z0 = thorns.horn(0)[0][2]; N, S = [], []
    def face(az, a, b, qa, qb, turn=0., free=0.):
        c = np.array([np.cos(az), np.sin(az), 0.]); lean = max(0., -float(c[:2] @ thorns.WAY))**.7 * (1 - free); qa, qb = (1 - (1 - q) * (1 - .82 * lean) for q in (qa, qb)); P, Q = (thorns.axis(0, h) + c * q * float(thorns.thick(0, h)) for h, q in ((a, qa), (b, qb))); t = np.array([-np.sin(az), np.cos(az), turn]); n = np.cross(Q - P, t); n /= np.linalg.norm(n); n *= np.sign(n @ c); N.append([*n, n @ P]); S.append([z0 + a, z0 + b + (30 if b > H - 1 else 0)])
    first = g.uniform(0, 2 * np.pi)
    for i in range(5): face(first + 2 * np.pi * (i + g.uniform(-.28, .28)) / 5, g.uniform(26, 40), H, g.uniform(.66, .86), g.uniform(.40, .75), g.uniform(-.12, .12))          # up to the point
    for i in range(5): face(first + .6 + 2 * np.pi * (i + g.uniform(-.3, .3)) / 5, g.uniform(-14, 4), g.uniform(34, 52), g.uniform(.74, .92), g.uniform(.66, .88), g.uniform(-.10, .10))          # the shaft
    for i in range(n - 10): h = g.uniform(8, 58); face(g.uniform(0, 2 * np.pi), h, h + g.uniform(9, 20), g.uniform(.55, .74), g.uniform(.55, .74), g.uniform(-.3, .3))          # smaller scars
    g = np.random.default_rng(100 + int(sseed)); az = g.uniform(0, 2 * np.pi)
    for i in range(int(spurs)): az += 2.4 + g.uniform(-.35, .35); h = 49 + 22 * ((i * .618) % 1.) + g.uniform(-1.5, 1.5); face(az, h, h + g.uniform(4., 11.), g.uniform(.58, .84), g.uniform(.50, .80), g.uniform(-.55, .55), 1.)          # the part that sticks out of the silk: short slanted breaks all round, also towards us
    c = thorns.tip(0); a = first + 1.; m = np.array([.62 * np.cos(a), .62 * np.sin(a), .78]); m /= np.linalg.norm(m); N.append([*m, m @ (c - [0, 0, 1.3])]); S.append([z0 + H - 14, z0 + H + 40]); return np.array(N, np.float32), np.array(S, np.float32)


def lower(v, q):
    """The land under the spire steps back so far that none of it shows between the blocks: on walls as steep as these it had stood out as a smooth dark pyramid."""
    t = np.clip((q[2] - np.hypot(v[:, 0] - q[0], v[:, 1] - q[1])) / (q[2] - q[3]), 0, 1); v = v.copy(); v[:, 2] -= (q[4] * t * t * (3 - 2 * t)).astype(v.dtype); return v


def build(cell=.3, bold=1., core=.5, k=11., seed=3., rub=5., crag=1., spurs=0, sseed=0, name=''):
    t0 = time.time(); x0, y0, d, nx, ny = grid('hero'); z = np.load(f'{DATA}/hero.npy').astype(np.float32); zs = gaussian_filter(z, 2.4); gy, gx = np.gradient(zs, d); nz = (1 / np.sqrt(1 + gx * gx + gy * gy)).astype(np.float32)
    def pack(a): L = Lev(); L.h = wp.array(a, dtype=float, device=dev); L.x0, L.y0, L.d, L.on = x0, y0, d, 1; return L
    A, B = thorns.table(); H = Horn(); H.a = wp.array(A[0], dtype=wp.vec3, device=dev); H.z0, H.dz, H.top, H.k = float(B[0, 0]), float(B[0, 1]), float(B[0, 2]), k; q1, q2 = slabs(int(seed), spurs=spurs, sseed=sseed); H.slab, H.span = wp.array(q1, dtype=wp.vec4, device=dev), wp.array(q2, dtype=wp.vec2, device=dev); M = rot('x', 13) @ rot('y', -9) @ rot('z', 34); R = GONE[2] + 3; o = np.array([GONE[0] - R, GONE[1] - R, GONE[3] - 6]); n = int(2 * R / cell) + 1; m = int((H.top + 2 - o[2]) / cell) + 1; f = wp.zeros((n, n, m), dtype=float, device=dev)
    wp.launch(carve, (n, n, m), [f, pack(z), pack(nz), H, wp.vec3(*o), cell, wp.mat33(*M.ravel()), wp.mat33(*M.T.ravel()), bold, core, crag, 1. if spurs else 0.], device=dev); print(f'  carved {n}x{n}x{m}, {time.time() - t0:.1f} s', flush=True); v, t = wp.MarchingCubes.extract_surface_marching_cubes(f, threshold=0.); V = v.numpy() * cell + o; F = t.numpy().reshape(-1, 3).astype(np.int64)
    key = np.round(V / .004).astype(np.int64); key = (key[:, 0] - key[:, 0].min()) * 4_000_003 * 1_000_003 + (key[:, 1] - key[:, 1].min()) * 1_000_003 + key[:, 2] - key[:, 2].min(); _, first, inv = np.unique(key, return_index=True, return_inverse=True); V = V[first]; F = inv.ravel()[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; c = V[F].mean(1); F = F[goes(c)]; used, F = np.unique(F, return_inverse=True); V = V[used].astype(np.float32); F = F.reshape(-1, 3).astype(np.int32)
    from scipy.sparse import csr_matrix; from scipy.sparse.csgraph import connected_components          # loose crumbs that float in the air go
    e = np.r_[F[:, [0, 1]], F[:, [1, 2]]]; _, lab = connected_components(csr_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), (len(V),) * 2), directed=False); big = np.bincount(lab).argmax(); F = F[(lab == big)[F].all(1)]; used, F = np.unique(F, return_inverse=True); V = V[used]; F = F.reshape(-1, 3).astype(np.int32)
    i, j = np.r_[F[:, 0], F[:, 1], F[:, 2]], np.r_[F[:, 1], F[:, 2], F[:, 0]]; A = csr_matrix((np.ones(2 * len(i), np.float32), (np.r_[i, j], np.r_[j, i])), (len(V),) * 2); A.data[:] = 1; deg = np.maximum(np.asarray(A.sum(1)), 1)          # the steps of the grid it was carved in are rubbed off, its edges stay
    for q in [.55, -.58] * int(rub): V = V + q * ((A @ V) / deg - V)
    V = V.astype(np.float32)
    from filmprep import how_level
    np.savez(f'{DATA}/spire{name}.npz', V=V, F=F, up=how_level(V, F, 8), gone=GONE, landcut=LANDCUT); print(f'spire: {len(V)/1e6:.2f} M points, {len(F)/1e6:.2f} M triangles, top {V[:, 2].max():.1f} m, {time.time() - t0:.1f} s', flush=True)


def goes(c, q=GONE): return (np.hypot(c[:, 0] - q[0], c[:, 1] - q[1]) < q[2]) & (c[:, 2] > q[3])


if __name__ == '__main__': kv = {k: v if k == 'name' else float(v) for k, v in (a.split('=') for a in sys.argv[1:])}; build(**kv)
