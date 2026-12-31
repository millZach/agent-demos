"""Turns land and silk into meshes for Blender, split exactly along the hem: day under the silk, night where it has gone.
SHOT=ridge python prep.py [tag=_t] [q=1]   q: 1 full detail, 2 half, 4 quarter. Writes data/build<tag>/*.npy"""
import os, sys, time, shutil
import numpy as np, warp as wp
from scipy.ndimage import gaussian_filter
from layout import *
from land import *
from sheet import *
from cover import lake_dist, ramp as ramp_

wp.config.quiet = True; wp.init(); dev = 'cuda:0'; kv = dict(a.split('=') for a in sys.argv[1:]); tag = kv.get('tag', TAG); q = int(kv.get('q', 1)); t0 = time.time()
B = f'{DATA}/build{tag}'; shutil.rmtree(B, ignore_errors=True); os.makedirs(B)

# What each still needs: land levels, finest first, with the step between points (1: every point), and which carved rock
NEEDS = {
    'ridge': dict(land=(('hero', 1), ('village', 4), ('lake', 2), ('peak', 4), ('near', 1), ('mid', 1), ('far', 1)), rocks=('rocks',)),
    'lake': dict(land=(('village', 3), ('hero', 4), ('peak', 4), ('lake', 1), ('near', 1), ('mid', 1), ('far', 1)), rocks=()),
    'village': dict(land=(('village', 1), ('hero', 4), ('peak', 3), ('lake', 1), ('near', 1), ('mid', 1), ('far', 1)), rocks=()),
    'band': dict(land=(('peak', 1), ('near', 1), ('mid', 1), ('far', 1)), rocks=('rocks_peak', 'rocks_horn')),
    'moon': dict(land=(('peak', 1), ('village', 2), ('hero', 2), ('lake', 2), ('near', 1), ('mid', 1), ('far', 1)), rocks=('rocks_peak', 'rocks_horn', 'rocks')),
}[SHOT]
if 'rocks_horn' in NEEDS['rocks']: import horn; horn.build()
have = lambda n: os.path.exists(f'{DATA}/{n}.npy'); USE = [(n, s) for n, s in NEEDS['land'] if have(n)]; L = land(dev); silkfile = f'{DATA}/silk{tag}.npz'; Q = np.load(silkfile) if os.path.exists(silkfile) else None
X = Q['X'] if Q is not None else None; mesh = cloth_mesh(X, dev)[0] if X is not None else None; UP = 2600. if SHOT == 'band' else 600.


@wp.kernel
def roof(m: wp.uint64, L: Land, x0: float, y0: float, d: float, n: int, up: float, o: wp.array2d(dtype=float)):
    """Is there silk straight above this spot? Asked at n x n points per cell."""
    j, i = wp.tid(); s = float(0.)
    for b in range(n):
        for a in range(n):
            x = x0 + (float(i) + (float(a) + .5) / float(n)) * d; y = y0 + (float(j) + (float(b) + .5) / float(n)) * d
            if wp.mesh_query_ray(m, wp.vec3(x, y, height(L, x, y) - 4.), wp.vec3(0., 0., 1.), up).result: s = s + 1.
    o[j, i] = s / float(n * n)


@wp.kernel
def above(m: wp.uint64, p: wp.array(dtype=wp.vec3), up: float, o: wp.array(dtype=float)): i = wp.tid(); q = wp.mesh_query_ray(m, p[i] - wp.vec3(0., 0., 2.), wp.vec3(0., 0., 1.), up); o[i] = q.t - 2. if q.result else -1.


def roof_over(p):
    if mesh is None: return np.full(len(p), -1., np.float32)
    o = wp.zeros(len(p), dtype=float, device=dev); wp.launch(above, len(p), [mesh.id, wp.array(p.astype(np.float32), dtype=wp.vec3, device=dev), UP, o], device=dev); return o.numpy()


def settle(X):
    """The last centimetres: the cloth lies on the crests of the waves and on the snow of the roofs, never in them."""
    global mesh
    if SHOT == 'lake':
        from scipy.ndimage import maximum_filter, map_coordinates
        x0, y0, _, _, d = -640., 1240., 1200., 560., .2; top = maximum_filter(np.load(f'{DATA}/waves.npy'), 5); on = lake_dist(X[..., 0], X[..., 1]) < 0; x, y = X[on][:, 0], X[on][:, 1]; z = map_coordinates(top, [(y - y0) / d - .5, (x - x0) / d - .5], order=1, mode='nearest') + .03; low = X[on][:, 2] < z; print(f'laid on the waves: {low.sum()} points, by up to {(z - X[on][:, 2]).max():.2f} m', flush=True); X[on, 2] = np.maximum(X[on][:, 2], z)
        from noise import gnoise          # it rides on the swell its own drag has raised, crests along the hem, calm at the hem itself and where the wind holds it up
        e, al, ce = (np.broadcast_to(Q[k_] if Q[k_].ndim == 2 else Q[k_][None], X.shape[:2]).astype(np.float32) for k_ in ('back', 'along', 'cell')); n = lambda w, l, sd: gnoise((al / l + .25 * e / w).astype(np.float32), (e / w).astype(np.float32), sd); row = np.linalg.norm(np.diff(X, axis=0, append=X[-2:-1]), axis=2); sw = .22 * n(19., 110., 992) * ramp_(row, 6.5, 3.) + .42 * n(46., 230., 993); amp = .35 + .65 * np.clip(.5 + 1.1 * n(70., 130., 994), 0, 1); lies = gaussian_filter(((X[..., 2] < .8) & (lake_dist(X[..., 0], X[..., 1]) < -4)).astype(np.float32), 5); up_ = np.maximum(sw + .30, 0) * amp * ramp_(lies, .75, 1.) * ramp_(e, 9, 42) * ramp_(-lake_dist(X[..., 0], X[..., 1]), 6, 60); X[..., 2] += up_; print(f'riding on the swell: up to {up_.max():.2f} m', flush=True)
    if SHOT == 'village':
        from scipy.spatial import cKDTree
        q = np.load(f'{DATA}/village_meshes.npz'); C = q['snow_v'][q['snow_f']]; P = np.concatenate([C.reshape(-1, 3), C.mean(1), ((C + np.roll(C, 1, 1)) / 2).reshape(-1, 3)])
        for k in range(6):
            o = roof_over(P); bad = P[(o > -.5) & (o < .03) & (o != -1)]; print(f'snow within 3 cm of the silk or through it: {len(bad)} points', flush=True)
            if not len(bad): break
            i, j = np.nonzero((X[..., 0] > bad[:, 0].min() - 4) & (X[..., 0] < bad[:, 0].max() + 4) & (X[..., 1] > bad[:, 1].min() - 4) & (X[..., 1] < bad[:, 1].max() + 4)); n = cKDTree(X[i, j, :2]).query(bad[:, :2], k=5)[1]
            for m in range(5): np.maximum.at(X[..., 2], (i[n[:, m]], j[n[:, m]]), bad[:, 2] + .05)
            mesh = cloth_mesh(X, dev)[0]
    mesh = cloth_mesh(X, dev)[0]; return X


if X is not None and SHOT in ('lake', 'village'): X = settle(np.array(X, np.float32))


def outside():
    """Day that lies outside the sheet: left of it and past its far end."""
    R_, L_, T_ = X[:, -1, :2], X[:, 0, :2], X[-1, :, :2]; past = HEM[HEM[:, 1] > R_[-1, 1] + 500]; b0 = X[0, 0, :2]
    left = [(-3e5, -1e4), (-1500, -420), (-1000, -90)] if SHOT == 'ridge' else [(-3e5, b0[1] - 4000), (b0[0] - 900, b0[1] - 60)]
    return np.vstack([R_[-1:], past, [(-3e5, past[-1, 1] + 1e5)], left, L_[::8] + [25, 0], T_[::8] - [0, 25]])


DAY = {}; COV = {n: dict(np.load(f'{DATA}/cover_{n}.npz')) for n, _ in USE}; ring = None; DIP = f'{DATA}/peak_dip.npy'
import cv2
if SHOT in ('moon', 'band'):          # from the summit we also look at land where no tree was planted: forest floor only where trees stand
    T_ = np.load(f'{DATA}/trees.npz')['T']
    for n in COV: x0, y0, d, nx, ny = grid(n); c = 24.; a, b = int(np.ceil(nx * d / c)), int(np.ceil(ny * d / c)); h_ = np.histogram2d(T_[:, 1], T_[:, 0], (b, a), ((y0, y0 + b * c), (x0, x0 + a * c)))[0].astype(np.float32); COV[n]['forest'] = COV[n]['forest'] * cv2.resize(np.clip(gaussian_filter(h_, .7) / 4., 0, 1), (nx, ny), interpolation=cv2.INTER_LINEAR)
if SHOT in ('moon', 'band') and 'peak' in COV: x0, y0, d, nx, ny = grid('peak'); x, y = np.meshgrid(x0 + (np.arange(nx) + .5) * d, y0 + (np.arange(ny) + .5) * d); COV['peak']['snow'] = np.maximum(COV['peak']['snow'], np.exp(-(np.hypot(x - 460, y - 4424) / 40)**6)).astype(np.float32)          # snowed under: this one bare rock below the summit looked like an animal from above
if SHOT == 'band' and 'mid' in COV: x0, y0, d, nx, ny = grid('mid'); x, y = np.meshgrid(x0 + (np.arange(nx) + .5) * d, y0 + (np.arange(ny) + .5) * d); COV['mid']['snow'] = np.maximum(COV['mid']['snow'], np.exp(-(np.hypot(x + 379, y - 12288) / 95)**4)).astype(np.float32)          # one bare spot on a white hill looked like a hole
if SHOT in ('moon', 'band') and 'peak' in COV:          # walls are too steep for snow, and it ends a step before their brim: a triangle that runs down a wall must not carry it
    DIP = f'{DATA}/peak_dip{TAG}.npy'; DIP = DIP if os.path.exists(DIP) else f'{DATA}/peak_dip.npy'          # how far the ground steps back under the carved rock
    from scipy.ndimage import maximum_filter; z_ = np.load(f'{DATA}/peak.npy').astype(np.float32) - np.load(DIP).astype(np.float32); gy_, gx_ = np.gradient(z_, d); drop = np.maximum(np.abs(np.diff(z_, axis=0, append=z_[-1:])), np.abs(np.diff(z_, axis=1, append=z_[:, -1:]))) / d; COV['peak']['snow'] = (COV['peak']['snow'] * (1 - gaussian_filter(maximum_filter((np.maximum(np.hypot(gx_, gy_), drop) > 2.).astype(np.float32), 3), .7))).astype(np.float32); from scipy.ndimage import label; lb_, n_ = label(COV['peak']['snow'] > .3); sz_ = np.bincount(lb_.ravel()) * d * d; COV['peak']['snow'] = COV['peak']['snow'] * gaussian_filter((sz_ > 14.)[lb_].astype(np.float32) * (lb_ > 0), .5).astype(np.float32); print(f'snow on the peak: {n_} patches, {(sz_ <= 14).sum()} scraps swept off', flush=True)
if 'village' in COV and os.path.exists(f'{DATA}/village_glow.npy'): COV['village']['glow'] = np.load(f'{DATA}/village_glow.npy')
if X is not None: ring = np.vstack([X[:, 0, :2], X[::-1, -1, :2]])[::2] if SHOT == 'band' else outside()
for n in dict.fromkeys([n for n, _ in USE] + ['mid', 'far']):
    x0, y0, d, nx, ny = grid(n); m = np.zeros((ny, nx), np.float32)
    if X is not None:
        o = wp.zeros((ny, nx), dtype=float, device=dev)
        if n != 'far' and SHOT != 'band': wp.launch(roof, (ny, nx), [mesh.id, L, x0, y0, d, 3 if n in FINE else 2, UP, o], device=dev)
        m = np.maximum(o.numpy(), day_mask(x0, y0, nx * d, ny * d, nx, ring, 3 if n in ('near', *FINE) else 4, True))
    DAY[n] = gaussian_filter(m, 1.6 if n == 'hero' else .8) if n in FINE else m; np.save(f'{DATA}/day{tag}_{n}.npy', DAY[n])
print(f'day and night {time.time()-t0:.1f} s', flush=True)

cx, cy = CAM['pos'][:2]; half = np.degrees(np.arctan(18 / CAM['lens'])); count = 0; vx, vy = np.sin(np.radians(CAM['yaw'])), np.cos(np.radians(CAM['yaw'])); NEARCUT = {'ridge': 60., 'lake': 5., 'village': 10.}.get(SHOT, -60.)


def silks_nose(): from silks import BAND; return BAND['nose']


LEVEL_ = None
if SHOT == 'moon' and have('hero'):          # from up here the towers of the first still stand in a row like tents: some of them are taken down, so that the line breaks
    from scipy.ndimage import maximum_filter, minimum_filter; from noise import gnoise
    x0, y0, d, nx, ny = grid('hero'); z_ = np.load(f'{DATA}/hero.npy').astype(np.float32); n_ = int(70 / d); low = gaussian_filter(maximum_filter(minimum_filter(z_, n_), n_), 6 / d); x, y = np.meshgrid((x0 + (np.arange(nx) + .5) * d).astype(np.float32), (y0 + (np.arange(ny) + .5) * d).astype(np.float32)); less = np.clip(.62 + 1.9 * gnoise(x / 120., y / 120., 1207) + .7 * gnoise(x / 55., y / 55., 1208), 0, .97); LEVEL_ = np.clip(z_ - low - 3., 0, None) * less; print(f'towers taken down by up to {LEVEL_.max():.0f} m', flush=True)

LAKEBED = lambda x, y: 2.2 * ramp_(-lake_dist(x, y), .0, 7)       # the ground under the water, once the water has a surface of its own


def trodden(x, y):
    """Lanes and trails lie a little deeper than the snow beside them."""
    from scipy.ndimage import map_coordinates; q_ = np.load(f'{DATA}/village_trod.npz'); a = q_['area']; c = q_['coarse']; return map_coordinates(c, [(y - a[1]) / a[3] * c.shape[0] - .5, (x - a[0]) / a[2] * c.shape[1] - .5], order=1, mode='constant').astype(np.float32)


def land_mesh(name, lev, s, keep):
    """keep(x, y) -> cells wanted. Splits into day and night, no points left over."""
    global count
    x0, y0, d, nx, ny = grid(lev); xs = (x0 + (np.arange(0, nx, s) + .5) * d).astype(np.float32); ys = (y0 + (np.arange(0, ny, s) + .5) * d).astype(np.float32); x, y = np.meshgrid(xs, ys); k = keep(x, y); k = k[:-1, :-1] | k[1:, 1:] | k[1:, :-1] | k[:-1, 1:]
    if not k.any(): return
    z = heights(L, x, y).reshape(x.shape); dip = DIP if lev == 'peak' else f'{DATA}/{lev}_dip.npy'; z = z - np.load(dip)[::s, ::s] if carved.get(lev) and os.path.exists(dip) else z; z = z - LEVEL_[::s, ::s] if LEVEL_ is not None and lev == 'hero' else z; z = z - trodden(x, y) if SHOT == 'village' and lev == 'village' else z; m = (DAY[lev] if SHOT != 'band' else np.where(cv2.distanceTransform((DAY[lev] < .001).astype(np.uint8), cv2.DIST_L2, 5) * d < 900, .5, 0.).astype(np.float32))[::s, ::s]; w = x.shape[1]; hi = np.maximum(np.maximum(m[:-1, :-1], m[1:, 1:]), np.maximum(m[1:, :-1], m[:-1, 1:])); lo = np.minimum(np.minimum(m[:-1, :-1], m[1:, 1:]), np.minimum(m[1:, :-1], m[:-1, 1:]))
    for side, cells in (('day', k & (hi > .001)), ('night', k & (lo < .999))):
        j, i = np.nonzero(cells)
        if not len(j): continue
        a = j * w + i; f = np.stack([a, a + 1, a + w + 1, a + w], 1).astype(np.int32); used = np.zeros(x.size, bool); used[f.ravel()] = True; new = (np.cumsum(used) - 1).astype(np.int32); f = new[f]
        v = np.stack([x.ravel()[used], y.ravel()[used], z.ravel()[used] - (LAKEBED(x.ravel()[used], y.ravel()[used]) if SHOT == 'lake' else 0.) + ((.06 + 3e-5 * np.hypot(x.ravel()[used] - cx, y.ravel()[used] - cy)) if side == 'day' else 0.)], 1).astype(np.float32); np.save(f'{B}/land_{side}_{name}_v.npy', v); np.save(f'{B}/land_{side}_{name}_f.npy', f); np.save(f'{B}/land_{side}_{name}_day.npy', m.ravel()[used].astype(np.float32)); [np.save(f'{B}/land_{side}_{name}_{k_}.npy', COV[lev][k_][::s, ::s].ravel()[used].astype(np.float32)) for k_ in COV[lev]]; count += len(f)


def full(lev, x, y, cut=.0):
    x0, y0, sx, sy, d = LEVELS[lev]; e = np.minimum(np.minimum(x - x0, x0 + sx - x), np.minimum(y - y0, y0 + sy - y)); return e > .05 * sx + cut


def seen(x, y, extra=3.):
    dx, dy = x - cx, y - cy; along = dx * vx + dy * vy; across = dx * vy - dy * vx; return (np.abs(np.degrees(np.arctan2(across, along))) < half + extra) & (along > NEARCUT) | (np.hypot(dx, dy) < 90) & (NEARCUT < 0)


carved = {'hero': 'rocks' in NEEDS['rocks'], 'peak': 'rocks_peak' in NEEDS['rocks']}; done = []
for lev, s in USE:
    d = LEVELS[lev][4]; mine = {'hero': -12, 'lake': -10, 'peak': -10, 'village': -4, 'near': -40, 'mid': -100, 'far': -1e9}[lev]; hole = [(o, {'hero': 6, 'lake': 6, 'peak': 6, 'village': 2, 'near': 20, 'mid': 130}[o]) for o in done]
    free_ = lambda x, y: ~np.logical_or.reduce([full(o, x, y, c) for o, c in hole]) if hole else np.ones(x.shape, bool)
    land_mesh(lev, lev, s * q, lambda x, y: seen(x, y, 6 if lev in FINE else 3) & free_(x, y) & full(lev, x, y, mine) & ((lake_dist(x, y) > -14) if SHOT == 'lake' else True)); done.append(lev)
# Outside the picture, only there to throw shadows and light into it
if X is not None:
    fine = [n for n, _ in USE if n in FINE and np.hypot(LEVELS[n][0] + LEVELS[n][2] / 2 - cx, LEVELS[n][1] + LEVELS[n][3] / 2 - cy) < 1500]
    for n in fine: land_mesh(n + '_out', n, 4, lambda x, y: ~seen(x, y, 5) & full(n, x, y, -12) & ~np.logical_or.reduce([full(o, x, y, 6) for o in fine[:fine.index(n)]] or [np.zeros(x.shape, bool)]))
    land_mesh('near_out', 'near', 4, lambda x, y: ~seen(x, y, 2) & ~np.logical_or.reduce([full(o, x, y, 14) for o in fine] or [np.zeros(x.shape, bool)]) & full('near', x, y, -40))
    land_mesh('mid_out', 'mid', 6, lambda x, y: ~seen(x, y, 2) & ~full('near', x, y, 60) & full('mid', x, y, -100) & (np.hypot(x - cx, y - cy) < 11000))


if X is not None:
    s = q; Y = X[::s, ::s]; n0, n1 = Y.shape[:2]; v = np.linspace(0, 1, n0)[:, None] * np.ones(n1); u = np.ones(n0)[:, None] * np.linspace(0, 1, n1); fade = 1 - .30 * ramp_(np.log(np.maximum(Q['back'][::s, ::s] - silks_nose(), 1.)), np.log(1800.), np.log(46000.)) if SHOT == 'band' else np.clip((1 - v) / .05, 0, 1) * np.clip(u / .02, 0, 1)          # far out the band melts into the last light it comes from
    if SHOT == 'band': hole = horn.tear(Y.astype(np.float64))[0]; fade = fade * hole; k_ = np.nonzero(hole < .5); print(f'tear around the horn: {len(k_[0])} points, {np.ptp(Y[k_], axis=0).round(2)} m', flush=True)
    Sm = np.dstack([gaussian_filter(X[..., k], 18, mode='nearest') for k in range(3)])[::s, ::s]; np.save(f'{B}/silk_smooth_n.npy', normals(Sm).reshape(-1, 3))
    a = (np.arange(n0 - 1)[:, None] * n1 + np.arange(n1 - 1)[None]).ravel(); F_ = np.stack([a, a + 1, a + n1 + 1, a + n1], 1); F_ = F_[(hole.ravel()[F_] > 0).any(1)] if SHOT == 'band' else F_; np.save(f'{B}/silk_f.npy', F_.astype(np.int32)); np.save(f'{B}/silk_v.npy', Y.reshape(-1, 3))
    for k, val in dict(back=Q['back'][::s, ::s], side=Q['side'][::s, ::s], along=np.broadcast_to(Q['along'][None, ::s] if Q['along'].ndim == 1 else Q['along'][::s, ::s], (n0, n1)), fade=fade).items(): np.save(f'{B}/silk_{k}.npy', np.ascontiguousarray(val, np.float32).ravel())
    wet = ramp_(-lake_dist(Y[..., 0], Y[..., 1]), 1, 12)
    if SHOT == 'lake': wet = ramp_(-lake_dist(Y[..., 0], Y[..., 1]), -.5, 2) * ramp_(Y[..., 2], .55, .12)
    np.save(f'{B}/silk_wet.npy', wet.astype(np.float32).ravel())
    if SHOT == 'lake': from noise import gnoise; n = lambda w, sd: gnoise((Y[..., 0] / w).astype(np.float32), (Y[..., 1] / w * 1.6).astype(np.float32), sd); np.save(f'{B}/silk_gilt.npy', ramp_(-lake_dist(Y[..., 0], Y[..., 1]) + 80 * n(95., 996) + 30 * n(28., 997), 15, 330).astype(np.float32).ravel())          # snow and ice of the shore still show through for a while
    if SHOT == 'lake': np.save(f'{B}/silk_over.npy', ramp_(-lake_dist(Y[..., 0], Y[..., 1]), 0, 55).astype(np.float32).ravel())          # over open water: sheer, smooth and glossy
    if SHOT == 'lake': v_ = np.load(f'{DATA}/water_day.npz')['v']; n = lambda w, sd: gnoise((v_[:, 0] / w).astype(np.float32), (v_[:, 1] / w * 1.6).astype(np.float32), sd); np.save(f'{B}/water_ice.npy', ((1 - ramp_(-lake_dist(v_[:, 0], v_[:, 1]) + 80 * n(95., 996) + 30 * n(28., 997) + 8 * n(7., 998), 15, 150)) * ramp_(v_[:, 1], 1700, 1850)).astype(np.float32))          # a margin of ice and snow along the far shore, broken into tongues
    if SHOT == 'lake': from soak import soak; np.save(f'{B}/silk_soak.npy', soak(Y, Q['back'][::s, ::s].astype(np.float32), np.broadcast_to(Q['along'][None, ::s] if Q['along'].ndim == 1 else Q['along'][::s, ::s], (n0, n1)).astype(np.float32)).ravel())

def loose_threads(n=11):
    """At the snag the outermost threads have already let go: some still run taut beside the band, some have snapped and trail."""
    from scipy.ndimage import gaussian_filter1d as sm
    g = np.random.default_rng(12); paths, radius = [], []; row = np.linalg.norm(np.diff(X.mean(1), axis=0), axis=1); at = np.r_[0, np.cumsum(row)]; wind = np.array([-.36, .90, .12])
    for k in range(n):
        up = g.random() < .60; e = 0 if up else -1; taut = g.random() < .34; s0 = silks_nose() + (g.uniform(1.5, 9) if taut else g.uniform(5, 40) if g.random() < .7 else g.uniform(30, 160)); ln = g.uniform(16, 70) if taut else g.uniform(5, 22); m = max(24, int(ln / .6)); a = np.linspace(0, 1, m); i = np.interp(s0 + a * ln, at, np.arange(len(at))); i0 = np.minimum(i.astype(int), len(X) - 2); f = (i - i0)[:, None]; near = lambda c: X[i0, c] * (1 - f) + X[i0 + 1, c] * f
        P = near(e); o = P - near(12 if up else -13); o /= np.linalg.norm(o, axis=1, keepdims=True); P = sm(P, 5, axis=0, mode='nearest'); o = sm(o, 5, axis=0, mode='nearest'); o[:, 2] = np.abs(o[:, 2]) if up else o[:, 2]
        if taut: P = P + o * (.08 + g.uniform(.15, .95) * np.sin(np.pi * a)**.7)[:, None]                                                                       # let go of the cloth, still held at both ends
        else:                                                                                                                                                    # snapped: lifts off and trails with the pull
            b = a**g.uniform(1.3, 2.6) * ln * (g.uniform(.02, .16) if g.random() < .8 else -g.uniform(.0, .08)); c1, c2 = g.uniform(2.5, 9), g.uniform(0, 6); P = P + o * (.08 + b * (1 if up else .45))[:, None] + (wind if up else wind * .3 - np.array([0, 0, 1.25])) * (a**(2 if up else 1.6) * ln * .12)[:, None] + (o * np.sin(a * c1 + c2)[:, None] + np.array([0, 0, 1.]) * np.cos(a * c1 * 1.3 + c2)[:, None]) * (a**1.5 * g.uniform(.3, 1.) * (1 if g.random() < .6 else 2.6))[:, None]
        paths.append(P); radius.append(g.uniform(.016, .030))
    whole, ang, gap = horn.tear(X[:260].astype(np.float64)); j, i = np.nonzero((gap > .06) & (gap < .40) & (X[:260, :, 2] > horn.place()[0][2] - 4)); pull = np.array([*horn.place()[1], 0.])          # the edge of the tear: short ends that stand and hang around the horn
    for a0 in np.linspace(-np.pi, np.pi, 26, endpoint=False) + g.uniform(-.1, .1, 26):
        if not len(j): break
        k = np.argmin(np.abs((ang[j, i] - a0 + np.pi) % (2 * np.pi) - np.pi) + g.random(len(j)) * .15); p0 = X[j[k], i[k]].astype(float); a1 = ang[j[k], i[k]]; o_ = np.array([np.cos(a1), np.sin(a1), 0.]); ln = g.uniform(.7, 3.4); a = np.linspace(0, 1, 16)[:, None]; b = g.uniform(-.5, .9); P = p0 + o_ * ln * .45 * a + np.array([0, 0, 1.]) * ln * (b * a - .5 * a**2.2) + pull * ln * .55 * a**1.6 + (o_[[1, 0, 2]] * [-1, 1, 0]) * ln * .22 * np.sin(a * g.uniform(2, 6)) * g.choice([-1, 1]); paths.append(P); radius.append(g.uniform(.011, .021))
    n = len(paths)
    o = np.empty(n, object); o[:] = paths; np.savez(f'{B}/threads.npz', paths=o, radius=np.array(radius)); print(f'{n} loose threads', flush=True)


if SHOT == 'band': loose_threads()

# Carved rock
for rock in NEEDS['rocks']:
    fine_ = rock == 'rocks_peak' and os.path.exists(f'{DATA}/{rock}{TAG}.npz'); rk = np.load(f'{DATA}/{rock}{TAG if fine_ else ""}.npz'); RV, RF = rk['V'], rk['F']          # as fine as this camera sees it (crag.py)
    soft_ = None
    if rock == 'rocks_peak' and not fine_:          # the carving leaves steps along slanting edges, and snow would lie on them like on a ladder: whether snow holds is decided on a smoothed copy
        from scipy.sparse import csr_matrix, diags
        e_ = np.vstack([RF[:, [0, 1]], RF[:, [1, 2]], RF[:, [2, 0]]]); A = csr_matrix((np.ones(2 * len(e_), np.float32), (np.r_[e_[:, 0], e_[:, 1]], np.r_[e_[:, 1], e_[:, 0]])), (len(RV), len(RV))); from scipy.sparse.csgraph import connected_components; part = connected_components(A, directed=False)[1]; x0, y0, d, nx, ny = grid('peak'); foot = np.full(part.max() + 1, 99.); np.minimum.at(foot, part, RV[:, 2] - heights(L, RV[:, 0], RV[:, 1]) + np.load(f'{DATA}/peak_dip.npy')[np.clip(((RV[:, 1] - y0) / d - .5).round().astype(int), 0, ny - 1), np.clip(((RV[:, 0] - x0) / d - .5).round().astype(int), 0, nx - 1)]); loose = ((foot > -.4) & (np.bincount(part) < 60000))[part]; RF = RF[~loose[RF].any(1)]; print(f'{loose.sum()} points of rock crumbs that hung in the air taken away', flush=True); A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
        soft_ = RV.astype(np.float32)
        for k_ in range(14): soft_ = (soft_ + .6 * (A @ soft_ - soft_)).astype(np.float32); RV = soft_ if k_ == 0 else RV
    if SHOT == 'moon' and rock == 'rocks':          # the towers of the first still, seen from 4 km away: points closer than 1.6 m become one
        key = np.floor(RV / 1.6).astype(np.int64) + 5000; _, at, inv = np.unique(key[:, 0] * 10**8 + key[:, 1] * 10**4 + key[:, 2], return_index=True, return_inverse=True); n_ = np.bincount(inv.ravel()); RV = np.stack([np.bincount(inv.ravel(), RV[:, k]) / n_ for k in range(3)], 1).astype(np.float32); RF = inv.ravel()[RF]; x0, y0, d, nx, ny = grid('hero'); from scipy.ndimage import map_coordinates; RV[:, 2] -= map_coordinates(LEVEL_, [(RV[:, 1] - y0) / d - .5, (RV[:, 0] - x0) / d - .5], order=1, mode='nearest'); RF = RF[(RF[:, 0] != RF[:, 1]) & (RF[:, 1] != RF[:, 2]) & (RF[:, 0] != RF[:, 2])]
    if SHOT in ('band', 'moon'): c_ = RV if soft_ is None else soft_; fn = np.cross(c_[RF[:, 1]] - c_[RF[:, 0]], c_[RF[:, 2]] - c_[RF[:, 0]]); vn = np.stack([np.bincount(RF.ravel(), np.repeat(fn[:, k], 3), len(c_)) for k in range(3)], 1); up_ = (vn[:, 2] / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)).astype(np.float32)
    if fine_: up_ = (.12 + .88 * rk['snow']).astype(np.float32)          # there the snow is a surface of its own
    if rock == 'rocks_horn':          # snow bridges the hairlines of the tooth, it does not draw them
        from scipy.sparse import csr_matrix, diags; e_ = np.vstack([RF[:, [0, 1]], RF[:, [1, 2]], RF[:, [2, 0]]]); H_ = csr_matrix((np.ones(2 * len(e_), np.float32), (np.r_[e_[:, 0], e_[:, 1]], np.r_[e_[:, 1], e_[:, 0]])), (len(RV), len(RV))); H_ = diags(1 / np.maximum(np.asarray(H_.sum(1)).ravel(), 1)) @ H_
        for k_ in range(60): up_ = (.3 * up_ + .7 * (H_ @ up_)).astype(np.float32)
        up_ = up_ - .06
    lit = (roof_over(RV) > 0).astype(np.float32) * (rock != 'rocks_horn'); fl = lit[RF]; stem = rock.replace('rocks', 'rock')          # the tooth itself stands in the night, what light it gets comes from the cloth beside it
    for side, pick in (('day', fl.max(1) > 0), ('night', fl.min(1) < 1)):
        f_ = RF[pick]
        if not len(f_): continue
        used = np.zeros(len(RV), bool); used[f_] = True; new = np.cumsum(used) - 1; v_ = RV[used].copy(); v_[:, 2] += .05 if side == 'day' else 0; np.save(f'{B}/{stem}_{side}_v.npy', v_); np.save(f'{B}/{stem}_{side}_f.npy', new[f_].astype(np.int32)); np.save(f'{B}/{stem}_{side}_day.npy', lit[used]); SHOT in ('band', 'moon') and np.save(f'{B}/{stem}_{side}_up.npy', up_[used]); print(f'  {side} rock {len(f_)/1e6:.2f} M triangles', flush=True)

# Every tree: day if there is silk above it, and never taller than the silk allows
T = np.load(f'{DATA}/trees.npz')['T']; vis = seen(T[:, 0], T[:, 1], 8) | (np.hypot(T[:, 0] - cx, T[:, 1] - cy) < 700); T = T[vis]; room = roof_over(T[:, :3]); under = room > 0; h = np.where(under, np.minimum(T[:, 3], (room - .5) / 1.02), T[:, 3]); T[:, 4] *= h / T[:, 3]; short = (h < T[:, 3] - .01).sum(); T[:, 3] = h; ok = h > 3.5; far_day = np.zeros(len(T), bool)
if X is not None and SHOT != 'band':
    lm = LEVELS['mid']; R_ = X[:, -1, :2]; past = HEM[HEM[:, 1] > R_[-1, 1] + 500]; dm = DAY['mid']; far_day = ~under & (day_mask(*lm[:4], 2048, ring, 2, True)[np.clip(((T[:, 1] - lm[1]) / lm[3] * 2048).astype(int), 0, 2047), np.clip(((T[:, 0] - lm[0]) / lm[2] * 2048).astype(int), 0, 2047)] > .5)
np.save(f'{B}/trees_day.npy', T[ok & (under | far_day)]); np.save(f'{B}/trees_night.npy', T[ok & ~under & ~far_day]); print(f'trees: {(ok & under).sum()} under the silk ({short} cut to fit, {(~ok).sum()} left out), {(ok & ~under).sum()} in the night', flush=True)

# The village, once it is built
if os.path.exists(f'{DATA}/village_meshes.npz') and SHOT in ('lake', 'village', 'moon'):
    from village import split_for
    split_for(B, roof_over, SHOT)
    if mesh is not None: x0, y0, d, nx, ny = grid('village'); o = wp.zeros((ny * 2, nx * 2), dtype=float, device=dev); wp.launch(roof, (ny * 2, nx * 2), [mesh.id, L, x0, y0, d / 2, 2, UP, o], device=dev); np.save(f'{B}/vil_mask.npy', np.maximum(o.numpy(), day_mask(x0, y0, nx * d, ny * d, nx * 2, ring, 2, True)))
print(f'silk {0 if X is None else (n0-1)*(n1-1)/1e6:.2f} M faces, land {count/1e6:.2f} M faces, {time.time()-t0:.1f} s', flush=True)
