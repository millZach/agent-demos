"""As filmprep.py, for the village: the big movement with the fine piece of cloth (drape.py) let into it, the land sorted into always day / always night / changing, the houses, the chimneys, the trees that bend.
python vprep.py <big movement> fine=<name> [as=vil] [since=13.2] [until=16.9] [step=1]     writes data/film_<as>/
python vprep.py <big movement> shapes=1 as=vil     afterwards, without the card"""
import json, os, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import get_context
import numpy as np, cv2, warp as wp
from scipy.ndimage import maximum_filter
from layout import *
from land import *
from sheet import faces, normals
from cover import lake_dist, ramp
import filmprep as FP, packed, tooth, vcloth, vane as VN
from iron import iron
from spread import Spread, tops
from drape import Big

own = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a)
NEAR = (-500., 1700., 1536., 1344., 1.)
REACH, EVERY, UP = 1200., 2, 600.
USE = (('village', 1), ('hero', 4), ('peak', 3), ('lake', 1), ('near', 1), ('mid', 1), ('far', 1))


@wp.kernel
def top_of(m: wp.uint64, p: wp.array(dtype=wp.vec3), o: wp.array(dtype=float), side: wp.array(dtype=float)):
    """How high the silk hangs over a point (-1: none above it), and, where there is none, whether some lies under it."""
    i = wp.tid(); r = wp.mesh_query_ray(m, p[i] - wp.vec3(0., 0., 6.), wp.vec3(0., 0., 1.), 600.); o[i] = -1.
    if r.result: o[i] = r.t - 6.


@wp.kernel
def pokes(m: wp.uint64, p: wp.array(dtype=wp.vec3), far: float, n: wp.array(dtype=int), where: wp.array(dtype=wp.vec4)):
    """A corner of a house with no silk above it but silk close below: it sticks out. Its place, how far, and which square of the cloth."""
    i = wp.tid()
    if wp.mesh_query_ray(m, p[i], wp.vec3(0., 0., 1.), 600.).result: return
    r = wp.mesh_query_ray(m, p[i], wp.vec3(0., 0., -1.), far)
    if r.result: k = wp.atomic_add(n, 0, 1); where[wp.min(k, where.shape[0] - 1)] = wp.vec4(p[i][0], p[i][1], r.t, float(r.face))


def over(Y, found, n1, reach=1.7, room=.10, wide=8):
    """The cloth raised softly round every corner that stuck out."""
    up = np.zeros(Y.shape[:2], np.float32)
    for px, py, deep, face in found:
        c = int(face) // 2; j, i = c // (n1 - 1), c % (n1 - 1); a, b, l, r = max(j - wide + 1, 0), j + wide + 1, max(i - wide + 1, 0), i + wide + 1; q = Y[a:b, l:r]; h = np.clip(1.25 - np.hypot(q[..., 0] - px, q[..., 1] - py) / reach, 0, 1); up[a:b, l:r] = np.maximum(up[a:b, l:r], (deep + room) * h * h * (3 - 2 * h))
    Y[..., 2] += up


class Cock:
    """The weathercock, as it stands at a moment before the silk hangs from it: the cloth lies over it, nothing sticks out."""
    def __init__(s, grab, slip, dev): VN.CATCH, VN.SLIP = grab, slip; m = np.load(f'{DATA}/village_meshes.npz'); s.ax = np.load(f'{DATA}/village_lights.npz')['vane']; V = np.concatenate([m[k + '_v'] for k in ('gold', 'iron') if k + '_v' in m.files]); s.r = V[(V[:, 2] > s.ax[2] - .5) & (np.hypot(V[:, 0] - s.ax[0], V[:, 1] - s.ax[1]) < 6)] - s.ax; s.dev = dev; s.grab = grab

    def at(s, t): a = np.radians(VN.turned(t)); r = s.r; return (s.ax + np.stack([r[:, 0] * np.cos(a) + r[:, 1] * np.sin(a), -r[:, 0] * np.sin(a) + r[:, 1] * np.cos(a), r[:, 2]], 1)).astype(np.float32)

    def cover(s, Y, t, mesh, pts):
        """mesh, pts: the fine cloth as a mesh, already at Y. Gives Y back, raised where needed, and by how much something stuck out."""
        most = 0.
        if t >= s.grab: return Y, most
        P = wp.array(s.at(t), dtype=wp.vec3, device=s.dev)
        for r in range(5):
            n, wh = wp.zeros(1, dtype=int, device=s.dev), wp.zeros(8192, dtype=wp.vec4, device=s.dev); wp.launch(pokes, len(P), [mesh.id, P, 6., n, wh], device=s.dev); c = min(int(n.numpy()[0]), 8192)
            if not c: break
            w = wh.numpy()[:c]; most = max(most, float(w[:, 2].max())); Y = Y.copy(); over(Y, w, Y.shape[1], reach=3.2, room=.12, wide=14); pts.assign(Y.reshape(-1, 3)); mesh.refit()
        return Y, most


def cock_only(name):
    """Afterwards, on a film that is ready: only the weathercock, only the pictures before the catch, no card."""
    wp.config.quiet = True; wp.init(); B = f'{DATA}/film_{name}'; q = np.load(f'{B}/film.npz'); K = Cock(float(q['grab']), float(q['slip']), 'cpu'); t0 = time.time()
    for k, t in enumerate(q['times']):
        if t >= K.grab: break
        f = f'{B}/f_{k + 1:04d}.npy'; Y = np.load(f); d = np.hypot(Y[..., 0] - K.ax[0], Y[..., 1] - K.ax[1]) < 30; jj, ii = np.nonzero(d)
        if not len(jj): continue
        b = (slice(max(jj.min() - 2, 0), jj.max() + 3), slice(max(ii.min() - 2, 0), ii.max() + 3)); S = Y[b].copy(); pts = wp.array(S.reshape(-1, 3), dtype=wp.vec3, device='cpu'); mesh = wp.Mesh(points=pts, indices=wp.array(faces(*S.shape[:2]).astype(np.int32), dtype=int, device='cpu')); S2, m = K.cover(S, float(t), mesh, pts)
        if m > 0: Y[b] = S2; np.save(f + '.new.npy', Y); os.replace(f + '.new.npy', f); print(f'{t:.2f} s: stuck out by {m:.2f} m, the cloth raised by up to {(S2 - S)[..., 2].max():.2f} m', flush=True)
    print(f'done {time.time() - t0:.0f} s')


def sunk(X, L, spot, R=60, r=20, leave=7.):
    """The spot of the cloth that hung from the ridge stays standing in the big movement like a tent without a pole, 90 to 160 m high, all the way over the lake and the meadow. Here it sinks: what stands higher than the cloth around it (a rounded lower envelope) is let down to `leave` metres over that; the sideways places stay."""
    j0, i0 = spot; b = (slice(max(j0 - R, 0), j0 + R + 1), slice(max(i0 - R, 0), i0 + R + 1)); q = X[b]; g = heights(L, q[..., 0].ravel().astype(np.float32), q[..., 1].ravel().astype(np.float32)).reshape(q.shape[:2]); a = q[..., 2] - g; y, x = np.mgrid[-r:r + 1, -r:r + 1]; disk = (np.hypot(y, x) <= r).astype(np.uint8)
    low = cv2.GaussianBlur(cv2.morphologyEx(a.astype(np.float32), cv2.MORPH_OPEN, disk, borderType=cv2.BORDER_REPLICATE), (0, 0), 5); e = np.maximum(a - low, 0); down = e - leave * (1 - np.exp(-e / leave)); jj, ii = np.mgrid[b[0].start:b[0].start + q.shape[0], b[1].start:b[1].start + q.shape[1]]; m = 1 - ramp(np.hypot(jj - j0, ii - i0), .6 * R, .95 * R); X = X.copy(); X[b][..., 2] -= down * m; return X, float((down * m).max())


def soft(job):
    """The cloth without its folds, for how closed it looks: worked out on the big net, asked at the points of the fine one."""
    src, dst, i0, cols, rows = job; cv2.setNumThreads(2); X = packed.load(src); S = cv2.GaussianBlur(X, (145, 145), 18. * (X.shape[0] - 1) / 2048, borderType=cv2.BORDER_REPLICATE); n = normals(S).astype(np.float32); u, v = np.meshgrid(2 * i0 + np.arange(4 * cols + 1, dtype=np.float32) / 2, np.arange(4 * rows + 1, dtype=np.float32) / 2); nf = cv2.remap(n, u, v, cv2.INTER_LINEAR); nf /= np.linalg.norm(nf, axis=2, keepdims=True); f = np.load(src.replace('/x_', '/f_')); wet = lambda q: np.round(ramp(-lake_dist(q[..., 0], q[..., 1]), 1, 12) * 255).astype(np.uint8).ravel()
    np.savez_compressed(dst, n=np.round(np.concatenate([n.reshape(-1, 3), nf.reshape(-1, 3)]) * 32767).astype(np.int16), wet=np.concatenate([wet(X), wet(f)])); return 1


def shapes(name):
    t0 = time.time(); B = f'{DATA}/film_{name}'; q = np.load(f'{B}/film.npz'); a = [int(v) for v in q['piece']]
    with get_context('spawn').Pool(10) as pool: pool.map(soft, [(str(p), f'{B}/shape_{k + 1:04d}.npz', *a) for k, p in enumerate(q['files'])], chunksize=4)
    print(f'{len(q["files"])} calm shapes, {time.time()-t0:.1f} s', flush=True)


RATE = int(os.environ.get('FPS', 30))          # 60 for the final film: then the movements are the ones with the odd sixtieths too (tools/between.py)


def main(tag, fine, name, since, until, step):
    wp.config.quiet = True; wp.init(); dev = os.environ.get('DEV', 'cuda:0'); t0 = time.time(); B = f'{DATA}/film_{name}'; shutil.rmtree(B, ignore_errors=True); os.makedirs(B); say = lambda *a: print(*a, f'{time.time()-t0:.1f} s', flush=True); io = ThreadPoolExecutor(8); jobs = []
    Z = np.load(f'{DATA}/pull/{fine}/fine.npz'); i0, cols, rows = (int(Z[k]) for k in ('i0', 'cols', 'rows')); par = json.loads(str(Z['par'])); big = Big(tag, i0, cols, rows, par['clock']); Q = dict(np.load(f'{DATA}/pull/{tag}/meta.npz')); kn = Q['back'].shape[0]; N2 = 2 * kn - 1; WHEN = [k / RATE for k in range(int(round(since * RATE)), int(round(until * RATE)) + 1, step)]; files = [f'{B}/x_{k + 1:04d}.npy' for k in range(len(WHEN))]
    L = land(dev); FLOOR = land(dev, pre='canopy_', dilate=dict(village=1)); band = np.float32(Z['band']); band = band * band * (3 - 2 * band); nb = wp.array(band, dtype=float, device=dev); fn0, fn1 = band.shape

    # ---------- the cloth, big and fine, clear of the ground, the roofs and the treetops ----------
    srcs = []
    for t in WHEN: f = f"{DATA}/pull/{tag}/x_{int(round(t * 60)):04d}.npy"; srcs.append(f); assert os.path.exists(f) and not par['clock'], f
    x, o = wp.zeros((kn, kn), dtype=wp.vec3, device=dev), wp.zeros((N2, N2), dtype=wp.vec3, device=dev); a, b = (wp.zeros((N2, N2), dtype=float, device=dev) for _ in range(2)); y, s2 = wp.zeros((fn0, fn1), dtype=wp.vec3, device=dev), wp.zeros((fn0, fn1), dtype=wp.vec3, device=dev); c, e = (wp.zeros((fn0, fn1), dtype=float, device=dev) for _ in range(2)); worst = [0., 0.]
    vm = np.load(f'{DATA}/village_meshes.npz'); vx, vy, vz = np.load(f'{DATA}/village_lights.npz')['vane']; V = np.concatenate([vm[k] for k in vm.files if k.endswith('_v') and not k.startswith('ice')]); V = V[~((V[:, 2] > vz - .5) & (np.hypot(V[:, 0] - vx, V[:, 1] - vy) < 6))]; HP = wp.array(np.ascontiguousarray(V, np.float32), dtype=wp.vec3, device=dev); fpts = wp.zeros(fn0 * fn1, dtype=wp.vec3, device=dev); fmesh = None; stuck = [0, 0., 0]
    from drape import twice

    @wp.kernel
    def join(y: wp.array2d(dtype=wp.vec3), s: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float)): j, i = wp.tid(); y[j, i] = y[j, i] * (1. - w[j, i]) + s[j, i] * w[j, i]

    @wp.kernel
    def lift_in(y: wp.array2d(dtype=wp.vec3), up: wp.array2d(dtype=float), n0: int, n1: int): j, i = wp.tid(); k = wp.min(float(wp.min(wp.min(i, n1 - 1 - i), n0 - 1 - j)) / 6., 1.); y[j, i] = y[j, i] + wp.vec3(0., 0., up[j, i] * k)

    # the silk by the lake is spread out (spread.py) and freed of a knot (iron.py), and over the tooth on the summit it stands like a small tent (tooth.py): the same here, or it jumps where the parts melt into each other. The fine piece goes along with the big one
    calm = float(own.get('calm', 1)); H = tops() if calm else None; SP = Spread(np.broadcast_to(Q['along'], (kn, kn))) if calm else None; fj, fi = np.arange(4 * rows + 1, dtype=np.float32) / 4, i0 + np.arange(4 * cols + 1, dtype=np.float32) / 4; aside = 0.
    spot = [int(v) for v in own.get('spot', '353:673').split(':')]; spike = beak = 0.; cock = Cock(float(par['grab']), float(par['slip']), dev)
    for k, t in enumerate(WHEN):
        X_ = np.load(srcs[k]); D_ = None
        if calm: Z_ = SP.at(X_, H, t); D_ = cv2.remap((Z_ - X_).astype(np.float32), *np.meshgrid(fi, fj), cv2.INTER_LINEAR); aside = max(aside, float(np.abs(D_).max())); X_ = iron(Z_)
        X_, dn = sunk(X_, L, spot) if spot[0] else (X_, 0.); srcs[k] = f'{B}/n_{k + 1:04d}.npy'; np.save(srcs[k], X_); spike = max(spike, dn); x.assign(X_); wp.launch(FP.finer, (N2, N2), [x, o], device=dev)
        for r in range(3): a.zero_(); wp.launch(FP.under, (N2 - 1, N2 - 1), [o, FLOOR, .22, a], device=dev); wp.launch(FP.widen, (N2, N2), [a, b], device=dev); wp.launch(FP.widen, (N2, N2), [b, a], device=dev); r or worst.__setitem__(0, max(worst[0], float(a.numpy().max()))); wp.launch(FP.lift, (N2, N2), [o, a], device=dev)
        O = o.numpy()
        if calm: O, _ = tooth.over(O); o.assign(O)
        part = wp.array(np.ascontiguousarray(O[:2 * rows + 1, 2 * i0:2 * (i0 + cols) + 1]), dtype=wp.vec3, device=dev); wp.launch(twice, (fn0, fn1), [part, s2], device=dev); f_ = np.load(f'{DATA}/pull/{fine}/f_{int(round(t * 60)):04d}.npy'); y.assign(f_ if D_ is None else (f_ + D_).astype(f_.dtype)); wp.launch(join, (fn0, fn1), [y, s2, nb], device=dev)
        for r in range(4): c.zero_(); wp.launch(FP.under, (fn0 - 1, fn1 - 1), [y, FLOOR, .12, c], device=dev); wp.launch(FP.widen, (fn0, fn1), [c, e], device=dev); r or worst.__setitem__(1, max(worst[1], float(c.numpy().max()))); wp.launch(lift_in, (fn0, fn1), [y, e, fn0, fn1], device=dev)
        for r in range(4):
            Y = y.numpy(); fpts.assign(Y.reshape(-1, 3))
            if fmesh is None: fmesh = wp.Mesh(points=fpts, indices=wp.array(faces(fn0, fn1).astype(np.int32), dtype=int, device=dev))
            fmesh.refit(); n_, wh = wp.zeros(1, dtype=int, device=dev), wp.zeros(8192, dtype=wp.vec4, device=dev); wp.launch(pokes, len(V), [fmesh.id, HP, 1.5, n_, wh], device=dev); c_ = min(int(n_.numpy()[0]), 8192)
            if not c_: break
            w_ = wh.numpy()[:c_]; stuck = [stuck[0] + (r == 0), max(stuck[1], float(w_[:, 2].max())), stuck[2] + c_ * (r == 0)]; Y = Y.copy(); over(Y, w_, fn1); y.assign(Y)
        Y, m_ = cock.cover(y.numpy(), t, fmesh, fpts) if t < cock.grab else (None, 0.)
        if m_ > 0: y.assign(Y); beak = max(beak, m_)
        while len(jobs) > 8: jobs.pop(0).result()
        jobs += [io.submit(packed.save, files[k], O, srcs[k]), io.submit(np.save, f'{B}/f_{k + 1:04d}.npy', y.numpy().copy())]
    [j.result() for j in jobs]; jobs = []; np.save(f'{B}/base.npy', np.array(srcs)); say(f'the fine piece went aside with the big one by up to {aside:.1f} m') if calm else None; say(f'cloth refined: {N2} x {N2} and {fn0} x {fn1}; lifted by up to {worst[0]:.2f} and {worst[1]:.2f} m; corners of houses stuck out in {stuck[0]} pictures ({stuck[2]} points, by up to {stuck[1]:.2f} m) and were covered; the spike at {spot} let down by up to {spike:.0f} m; the weathercock stuck out by up to {beak:.1f} m before the catch and was covered')
    # one mesh to ask, the big net without the piece and the piece
    idx = np.arange(kn - 1)[:, None] * kn + np.arange(kn - 1)[None]; hole = np.zeros((kn - 1, kn - 1), bool); hole[:rows, i0:i0 + cols] = True; p_ = idx[~hole]; F1 = np.stack([p_, p_ + 1, p_ + kn + 1, p_, p_ + kn + 1, p_ + kn], -1).reshape(-1); FA = np.r_[F1, faces(fn0, fn1) + kn * kn].astype(np.int32)
    ask_at = lambda k: np.concatenate([packed.load(files[k])[::2, ::2].reshape(-1, 3), np.load(f'{B}/f_{k + 1:04d}.npy').reshape(-1, 3)]); X0, XE = packed.load(files[0]), packed.load(files[-1]); pts = wp.array(ask_at(0), dtype=wp.vec3, device=dev); mesh = wp.Mesh(points=pts, indices=wp.array(FA, dtype=int, device=dev)); ring = FP.outside(X0, 140., XE)

    # ---------- the land of the whole part (as filmprep.py) ----------
    cams = [flight(t) for t in WHEN]; halfs = [18 / c_['lens'] for c_ in cams]; half = max(halfs); COV = {n_: dict(np.load(f'{DATA}/cover_{n_}.npz')) for n_, _ in USE}; COV['village']['glow'] = np.load(f'{DATA}/village_glow.npy'); pick = cams[::8] + cams[-1:]; at = [np.array(c_['pos'][:2]) for c_ in pick]; ways = [np.radians(c_['yaw']) for c_ in pick]; NEARCUT = -20.

    def seen(X, Y, extra=3.):
        s = np.zeros(X.shape, bool)
        for (cx, cy), w in zip(at, ways): dx, dy = X - cx, Y - cy; along = dx * np.sin(w) + dy * np.cos(w); across = dx * np.cos(w) - dy * np.sin(w); s |= ((np.abs(np.degrees(np.arctan2(across, along))) < np.degrees(np.arctan(half)) + extra) & (along > 0)) | (np.hypot(dx, dy) < 40)
        return s

    def full(lev, X, Y, cut=.0): x0, y0, sx, sy, d = LEVELS[lev]; q = np.minimum(np.minimum(X - x0, x0 + sx - X), np.minimum(Y - y0, y0 + sy - Y)); return q > .05 * sx + cut

    parts, done = [], []
    for lev, s in USE:
        mine = {'hero': -12, 'lake': -10, 'peak': -10, 'village': -4, 'near': -40, 'mid': -100, 'far': -1e9}[lev]; cut = [(q, {'hero': 6, 'lake': 6, 'peak': 6, 'village': 2, 'near': 20, 'mid': 130}[q]) for q in done]
        parts.append((lev, lev, s, lambda X, Y, lev=lev, mine=mine, cut=cut: seen(X, Y, 6 if lev in FINE else 3) & (~np.logical_or.reduce([full(q, X, Y, c_) for q, c_ in cut]) if cut else True) & full(lev, X, Y, mine))); done.append(lev)
    cx, cy = at[len(at) // 2]; near_by = [n_ for n_, _ in USE if n_ in FINE and np.hypot(LEVELS[n_][0] + LEVELS[n_][2] / 2 - cx, LEVELS[n_][1] + LEVELS[n_][3] / 2 - cy) < 1500]
    for n_ in near_by: parts.append((n_ + '_out', n_, 4, lambda X, Y, n_=n_: ~seen(X, Y, 5) & full(n_, X, Y, -12) & ~np.logical_or.reduce([full(q, X, Y, 6) for q in near_by[:near_by.index(n_)]] or [np.zeros(X.shape, bool)])))
    parts.append(('near_out', 'near', 4, lambda X, Y: ~seen(X, Y, 2) & ~np.logical_or.reduce([full(q, X, Y, 14) for q in near_by] or [np.zeros(X.shape, bool)]) & full('near', X, Y, -40)))
    parts.append(('mid_out', 'mid', 6, lambda X, Y: ~seen(X, Y, 2) & ~full('near', X, Y, 60) & full('mid', X, Y, -100) & (np.hypot(X - cx, Y - cy) < 11000)))
    plots = []
    for name_, lev, s, keep in parts:
        x0, y0, d, nx, ny = grid(lev); gx, gy = np.meshgrid((x0 + (np.arange(0, nx, s) + .5) * d).astype(np.float32), (y0 + (np.arange(0, ny, s) + .5) * d).astype(np.float32)); k = keep(gx, gy); k = k[:-1, :-1] | k[1:, 1:] | k[1:, :-1] | k[:-1, 1:]
        if not k.any(): continue
        z = heights(L, gx, gy).reshape(gx.shape); out = (day_mask(x0, y0, nx * d, ny * d, nx, ring, 3 if lev in ('near', *FINE) else 4, True)[::s, ::s] > .5); v = np.stack([gx, gy, z], 2).astype(np.float32); plots.append(dict(name=name_, lev=lev, s=s, d=d * s, k=k, v=v, out=out, p=wp.array(v.reshape(-1, 3), dtype=wp.vec3, device=dev), bits=wp.zeros(gx.size, dtype=int, device=dev)))
    say(f'{len(plots)} pieces of land, {sum(q["k"].sum() for q in plots)/1e6:.1f} M cells')
    T = np.load(f'{DATA}/trees.npz')['T']; T = T[seen(T[:, 0], T[:, 1], 8) | (np.hypot(T[:, 0] - cx, T[:, 1] - cy) < 700)]; TP = wp.array(np.concatenate([T[:, :3] + [0, 0, 1.], T[:, :3] + np.c_[T[:, 3] * 0, T[:, 3] * 0, T[:, 3] * .95]]).astype(np.float32), dtype=wp.vec3, device=dev); tb = wp.zeros(2 * len(T), dtype=int, device=dev); foot = wp.array(T[:, :3].astype(np.float32), dtype=wp.vec3, device=dev); room = wp.full(len(T), 1e6, dtype=float, device=dev)
    q = np.load(f'{DATA}/village_lights.npz'); ch = q['smoke']; CP = wp.array(ch[:, :3].astype(np.float32), dtype=wp.vec3, device=dev); ctop = wp.zeros(len(ch), dtype=float, device=dev); ttop = wp.zeros(len(T), dtype=float, device=dev); none = wp.zeros(max(len(T), len(ch)), dtype=float, device=dev); TT = wp.array((T[:, :3] + np.c_[T[:, 3] * 0, T[:, 3] * 0, T[:, 3]]).astype(np.float32), dtype=wp.vec3, device=dev); chim, tree = [], []

    # ---------- every picture: where is silk straight above? ----------
    x0, y0, sx, sy, d = NEAR; near = wp.zeros((int(sy / d), int(sx / d)), dtype=float, device=dev); mx0, my0, md_, mnx, mny = grid('mid'); mid = wp.zeros((mny // 2, mnx // 2), dtype=float, device=dev); always = cv2.resize(day_mask(mx0, my0, mnx * md_, mny * md_, mnx, FP.outside(X0, 25., XE), 4, True), (mnx // 2, mny // 2), interpolation=cv2.INTER_AREA)
    for k in range(len(files)):
        pts.assign(ask_at(k)); mesh.refit(); wp.launch(FP.roof, near.shape, [mesh.id, L, x0, y0, d, d, 2, UP, near], device=dev); wp.launch(FP.roof, mid.shape, [mesh.id, L, mx0, my0, md_ * 2, md_ * 2, 2, UP, mid], device=dev)
        jobs.append(io.submit(cv2.imwrite, f'{B}/near_{k + 1:04d}.png', np.round(cv2.GaussianBlur(near.numpy(), (0, 0), .8)[::-1] * 255).astype(np.uint8))); jobs.append(io.submit(cv2.imwrite, f'{B}/mid_{k + 1:04d}.png', np.round(np.maximum(mid.numpy(), always)[::-1] * 255).astype(np.uint8)))
        if k % EVERY == 0 or k == len(files) - 1: r, _, f = cam_axes(cams[k]); a_ = [mesh.id, wp.vec3(*cams[k]['pos']), wp.vec3(*f), wp.vec3(*r), halfs[k] * 1.04, REACH, UP]; [wp.launch(FP.ask, q['p'].shape[0], [q['p'], q['bits'], *a_], device=dev) for q in plots]; wp.launch(FP.ask, 2 * len(T), [TP, tb, *a_], device=dev)
        wp.launch(FP.headroom, len(T), [mesh.id, foot, UP, room], device=dev); wp.launch(top_of, len(ch), [mesh.id, CP, ctop, none], device=dev); wp.launch(top_of, len(T), [mesh.id, TT, ttop, none], device=dev); chim.append(ctop.numpy().copy()); tree.append(ttop.numpy().copy())
    fx0, fy0, fd, fnx, fny = grid('far'); np.save(f'{B}/day_far.npy', day_mask(fx0, fy0, fnx * fd, fny * fd, fnx, FP.outside(X0, 25., XE), 4, True)); [j.result() for j in jobs]; say(f'{len(files)} pictures asked')

    # ---------- sorted ----------
    count = {}
    for q in plots:
        b_ = q['bits'].numpy().reshape(q['out'].shape); b_ = np.where(q['out'], 1, b_); r = 1 + int(np.ceil(12. / q['d'])); both = (maximum_filter((b_ & 1).astype(np.uint8), 2 * r + 1) > 0) & (maximum_filter((b_ & 2).astype(np.uint8), 2 * r + 1) > 0); zone = np.where(both, 2, np.where(b_ & 1, 0, 1)).astype(np.uint8); w = zone.shape[1]; c4 = np.stack([zone[:-1, :-1], zone[:-1, 1:], zone[1:, 1:], zone[1:, :-1]], 2); cell = np.where((c4 == 0).all(2), 0, np.where((c4 == 1).all(2), 1, 2)); cov = COV[q['lev']]; s = q['s']
        for z_, n_ in enumerate('ANC'):
            j, i = np.nonzero(q['k'] & (cell == z_))
            if not len(j): continue
            p_ = j * w + i; F = np.stack([p_, p_ + 1, p_ + w + 1, p_ + w], 1).astype(np.int32); used = np.zeros(zone.size, bool); used[F.ravel()] = True; new = (np.cumsum(used) - 1).astype(np.int32); stem = f'{B}/land_{n_}_{q["name"]}'; np.save(stem + '_v.npy', q['v'].reshape(-1, 3)[used]); np.save(stem + '_f.npy', new[F]); [np.save(f'{stem}_{k_}.npy', cov[k_][::s, ::s].ravel()[used].astype(np.float32)) for k_ in cov]; count[n_] = count.get(n_, 0) + len(F)
    say('land, millions of cells: ' + ', '.join(f'{k} {v/1e6:.2f}' for k, v in sorted(count.items())))
    b_ = tb.numpy().reshape(2, -1); lm = LEVELS['mid']; out = day_mask(*lm[:4], 2048, ring, 2, True)[np.clip(((T[:, 1] - lm[1]) / lm[3] * 2048).astype(int), 0, 2047), np.clip(((T[:, 0] - lm[0]) / lm[2] * 2048).astype(int), 0, 2047)] > .5; b_ = np.where(out, 1, b_[0] | b_[1]); room = room.numpy(); h = np.minimum(T[:, 3], (room - .5) / 1.02); short = h < T[:, 3] - .01; T[:, 4] *= h / T[:, 3]; T[:, 3] = h; ok = h > 3.5
    tree = np.stack(tree); had = tree >= 0; ever = had.any(0) & ~had[-1]; last = np.where(ever, len(files) - had[::-1].argmax(0), 0); left = np.where(ever, WHEN[0] + (last - .5) * step / RATE, np.where(had.any(0), 1e3, -1e3)).astype(np.float32)          # the film second at which the hem leaves this tree
    for n_, k in (('A', b_ == 1), ('N', b_ == 2), ('C', b_ == 3)): np.save(f'{B}/trees_{n_}.npy', T[ok & k]); np.save(f'{B}/trees_{n_}_left.npy', left[ok & k]); print(f'  trees {n_}: {(ok & k).sum()}', flush=True)
    print(f'  {short.sum()} trees cut to fit under the silk at its lowest, by up to {(1 - h[short & ok] / T[short & ok, 3]).max() if (short & ok).any() else 0:.2f}, {(~ok).sum()} left out; the silk leaves {ever.sum()} trees in this part', flush=True)
    chim = np.stack(chim); had = chim >= 0; ever = had.any(0) & ~had[-1]; last = len(files) - had[::-1].argmax(0); left = np.where(ever, WHEN[0] + (last - .5) * step / RATE, np.where(had[-1], 1e3, -1e3)); np.savez(f'{B}/smoke.npz', at=ch, left=left); print('  the silk leaves the chimneys at ' + ' '.join(f'{v:.2f}' for v in np.sort(left)), flush=True)
    q = np.load(f'{DATA}/village_meshes.npz'); high = np.load(f'{DATA}/village_lights.npz')['vane'][2] - .5; vx, vy, _ = np.load(f'{DATA}/village_lights.npz')['vane']; n_f = 0
    for m in sorted({k.rsplit('_', 1)[0] for k in q.files}):          # the houses are there twice in all of this part; the weathercock is a thing of its own
        V, F, uv, tone = (q[f'{m}_{k}'] for k in ('v', 'f', 'uv', 'tone')); up = (V[F][..., 2].min(1) > high) & (np.hypot(V[F][..., 0].mean(1) - vx, V[F][..., 1].mean(1) - vy) < 6) if m in ('gold', 'iron') else np.zeros(len(F), bool)
        for stem, k in (('vil', ~up), ('vane', up)):
            if k.any(): f = F[k]; used = np.zeros(len(V), bool); used[f] = True; new = (np.cumsum(used) - 1).astype(np.int32); np.savez(f'{B}/{stem}_C_{m}.npz', v=V[used], f=new[f], wu=uv[used, 0], wv=uv[used, 1], tone=tone[used]); n_f += len(f)
    print(f'  houses: {n_f/1e3:.0f} k faces', flush=True)

    # ---------- what stays the same in the cloth ----------
    g_ = np.linspace(0, kn - 1, N2, dtype=np.float32); gi, gj = np.meshgrid(g_, g_); v, u = np.linspace(0, 1, N2)[:, None] * np.ones(N2), np.ones(N2)[:, None] * np.linspace(0, 1, N2); mine = {k: cv2.remap(np.broadcast_to(Q[k], (kn, kn)).astype(np.float32), gi, gj, cv2.INTER_LINEAR) for k in ('back', 'side', 'along')}; mine['fade'] = np.clip((1 - v) / .05, 0, 1) * np.clip(u / .02, 0, 1); of_fine = dict(back=Z['back'], side=Z['side'], along=Z['along'], fade=np.ones((fn0, fn1)))
    for k in mine: np.save(f'{B}/silk_{k}.npy', np.concatenate([mine[k].ravel(), of_fine[k].ravel()]).astype(np.float32))
    j, i = np.meshgrid(np.arange(N2 - 1), np.arange(N2 - 1), indexing='ij'); k = ~((j < 2 * rows) & (i >= 2 * i0) & (i < 2 * (i0 + cols))); p_ = (j * N2 + i)[k]; f1 = np.stack([p_, p_ + 1, p_ + N2 + 1, p_ + N2], 1); p_ = (np.arange(fn0 - 1)[:, None] * fn1 + np.arange(fn1 - 1)[None]).ravel(); f2 = np.stack([p_, p_ + 1, p_ + fn1 + 1, p_ + fn1], 1) + N2 * N2; np.save(f'{B}/silk_f.npy', np.concatenate([f1, f2]).astype(np.int32))
    np.savez(f'{B}/film.npz', files=np.array(files), near=np.array(NEAR), pos=np.array([c_['pos'] for c_ in cams]), yaw=np.array([c_['yaw'] for c_ in cams]), pitch=np.array([c_['pitch'] for c_ in cams]), lens=np.array([c_['lens'] for c_ in cams]), net=np.array([N2, N2]), piece=np.array([i0, cols, rows]), fps=RATE / step, t0=WHEN[0], times=np.array(WHEN), grab=float(par['grab']), slip=float(par['slip'])); say('ready')


if __name__ == '__main__': kv = dict(a.split('=', 1) for a in sys.argv[2:]); shapes(kv.get('as', 'vil')) if 'shapes' in kv else cock_only(kv.get('as', 'vil')) if 'cock' in kv else main(sys.argv[1], kv['fine'], kv.get('as', 'vil'), float(kv.get('since', 13.2)), float(kv.get('until', 16.9)), int(kv.get('step', 1)))
