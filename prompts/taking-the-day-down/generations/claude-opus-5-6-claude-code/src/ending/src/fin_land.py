"""The land for the whole ending: everything the camera sees anywhere on its way around the summit, as fine as in the two stills, and a coarse ground below all the rest, so that no light comes through from under it.
python fin_land.py      writes data/fin/land/<part>_v.npy ...  (night_*: the land, day_*: the same a hand higher where the strip of day lies, trees.npy, rock_*: the summit rock with its day copy). Reads the lead's files, writes only below data/fin."""
import os, shutil, sys, time
import numpy as np, warp as wp, cv2
from scipy.ndimage import gaussian_filter, maximum_filter, minimum_filter, label
from layout import *
from land import *
from noise import gnoise
from sheet import cloth_mesh
from fin_time import *

wp.config.quiet = True; wp.init(); dev = 'cuda:0'; t0 = time.time(); B = f'{DATA}/fin/land'; shutil.rmtree(B, ignore_errors=True); os.makedirs(B); L = land(dev); A = lambda a, t=float: wp.array(np.ascontiguousarray(a, np.float32), dtype=t, device=dev)
USE = (('peak', 1), ('village', 2), ('hero', 2), ('lake', 2), ('near', 1), ('mid', 1), ('far', 1)); PATH = [cam(t) for t in np.arange(FIRST, LAST + .01, .2)]; EARLY = [cam(t) for t in np.arange(FIRST, 22.5, .2)]


@wp.kernel
def sees(p: wp.array(dtype=wp.vec3), L: Land, eye: wp.vec3, R: wp.vec3, U: wp.vec3, F: wp.vec3, tx: float, ty: float, slack: float, o: wp.array(dtype=wp.uint8)):
    i = wp.tid()
    if o[i] > wp.uint8(0): return
    v = p[i] - eye; z = wp.dot(v, F); far = wp.length(v)
    if far > 60. and (z < 1. or wp.abs(wp.dot(v, R)) > z * tx or wp.abs(wp.dot(v, U)) > z * ty): return
    q = v / far; t = float(3.)
    for k in range(500):
        if t > far * .995 - 3.: break
        a = eye + q * t; h = a[2] - height(L, a[0], a[1])
        if h < -slack - .0025 * t: return          # a hill stands in between
        t = t + wp.max(2. + .0015 * t, .40 * h)
    o[i] = wp.uint8(1)


def seen(P, cams, slack=1.5):
    o = wp.zeros(len(P), dtype=wp.uint8, device=dev); p = A(P, wp.vec3)
    for c in cams: r, u, f = cam_axes(c); tx = 18 / c['lens'] * 1.05 + .02; wp.launch(sees, len(P), [p, L, *(wp.vec3(*[float(a) for a in v]) for v in (c['pos'], r, u, f)), tx, tx * 9 / 16 * 1.04 + .01, slack, o], device=dev)
    return o.numpy() > 0


# ---------- what lies on the ground (as prep.py for these two stills) ----------
COV = {n: dict(np.load(f'{DATA}/cover_{n}.npz')) for n, _ in USE}; TREES = np.load(f'{DATA}/trees.npz')['T']
for n in COV: x0, y0, d, nx, ny = grid(n); c = 24.; a, b = int(np.ceil(nx * d / c)), int(np.ceil(ny * d / c)); h_ = np.histogram2d(TREES[:, 1], TREES[:, 0], (b, a), ((y0, y0 + b * c), (x0, x0 + a * c)))[0].astype(np.float32); COV[n]['forest'] = COV[n]['forest'] * cv2.resize(np.clip(gaussian_filter(h_, .7) / 4., 0, 1), (nx, ny), interpolation=cv2.INTER_LINEAR)
def spot(n, x_, y_, w, k): x0, y0, d, nx, ny = grid(n); x, y = np.meshgrid(x0 + (np.arange(nx) + .5) * d, y0 + (np.arange(ny) + .5) * d); COV[n]['snow'] = np.maximum(COV[n]['snow'], np.exp(-(np.hypot(x - x_, y - y_) / w)**k)).astype(np.float32)
spot('peak', 460, 4424, 40, 6); spot('mid', -379, 12288, 95, 4); DIP = np.load(f'{DATA}/fin/peak_dip.npy').astype(np.float32); d = grid('peak')[2]
z_ = np.load(f'{DATA}/peak.npy').astype(np.float32) - DIP; gy_, gx_ = np.gradient(z_, d); drop = np.maximum(np.abs(np.diff(z_, axis=0, append=z_[-1:])), np.abs(np.diff(z_, axis=1, append=z_[:, -1:]))) / d; COV['peak']['snow'] = (COV['peak']['snow'] * (1 - gaussian_filter(maximum_filter((np.maximum(np.hypot(gx_, gy_), drop) > 2.).astype(np.float32), 3), .7))).astype(np.float32); lb_, n_ = label(COV['peak']['snow'] > .3); sz_ = np.bincount(lb_.ravel()) * d * d; COV['peak']['snow'] = COV['peak']['snow'] * gaussian_filter((sz_ > 14.)[lb_].astype(np.float32) * (lb_ > 0), .5).astype(np.float32); COV['village']['glow'] = np.load(f'{DATA}/village_glow.npy')
x0, y0, d, nx, ny = grid('hero'); z_ = np.load(f'{DATA}/hero.npy').astype(np.float32); n_ = int(70 / d); low = gaussian_filter(maximum_filter(minimum_filter(z_, n_), n_), 6 / d); x, y = np.meshgrid((x0 + (np.arange(nx) + .5) * d).astype(np.float32), (y0 + (np.arange(ny) + .5) * d).astype(np.float32)); less = np.clip(.62 + 1.9 * gnoise(x / 120., y / 120., 1207) + .7 * gnoise(x / 55., y / 55., 1208), 0, .97); LEVEL_ = np.clip(z_ - low - 3., 0, None) * less
print(f'cover {time.time()-t0:.1f} s', flush=True)


def full(lev, x, y, cut=.0): x0, y0, sx, sy, d = LEVELS[lev]; e = np.minimum(np.minimum(x - x0, x0 + sx - x), np.minimum(y - y0, y0 + sy - y)); return e > .05 * sx + cut


def put(name, x, y, z, cells, cov, down=0.):
    w = x.shape[1]; j, i = np.nonzero(cells)
    if not len(j): return 0
    a = j * w + i; f = np.stack([a, a + 1, a + w + 1, a + w], 1).astype(np.int32); used = np.zeros(x.size, bool); used[f.ravel()] = True; new = (np.cumsum(used) - 1).astype(np.int32); np.save(f'{B}/{name}_f.npy', new[f]); np.save(f'{B}/{name}_v.npy', np.stack([x.ravel()[used], y.ravel()[used], z.ravel()[used] - down], 1).astype(np.float32)); [np.save(f'{B}/{name}_{k}.npy', v.ravel()[used].astype(np.float32)) for k, v in cov.items()]; return len(f)


HOLE = {'hero': 6, 'lake': 6, 'peak': 6, 'village': 2, 'near': 20, 'mid': 130}; MINE = {'hero': -12, 'lake': -10, 'peak': -10, 'village': -4, 'near': -40, 'mid': -100, 'far': -1e9}; done, total = [], 0; grow = lambda k, n: cv2.dilate(k.astype(np.uint8), np.ones((2 * n + 1,) * 2, np.uint8)) > 0
for lev, s in USE:
    x0, y0, d, nx, ny = grid(lev); x, y = np.meshgrid((x0 + (np.arange(0, nx, s) + .5) * d).astype(np.float32), (y0 + (np.arange(0, ny, s) + .5) * d).astype(np.float32)); z = heights(L, x, y).reshape(x.shape); z = z - DIP if lev == 'peak' else z; z = z - LEVEL_[::s, ::s] if lev == 'hero' else z; mine = full(lev, x, y, MINE[lev])
    for o in done: mine &= ~full(o, x, y, HOLE[o])
    P = np.stack([x, y, z + .3], -1)[mine]; k = np.zeros(x.shape, bool); k[mine] = seen(P, PATH); e = np.zeros(x.shape, bool); e[mine] = seen(P, EARLY) if lev not in ('village', 'hero', 'lake') else False; k, e = grow(k, 3) & mine, grow(e, 3) & mine; cell = lambda k: k[:-1, :-1] | k[1:, 1:] | k[1:, :-1] | k[:-1, 1:]; cov = {q: v[::s, ::s] for q, v in COV[lev].items() if v.shape == (ny, nx)}; n = put(f'night_{lev}', x, y, z, cell(k), cov); m = 0
    if e.any(): day = np.load(f'{DATA}/day_band_{lev}.npy')[::s, ::s]; near = cv2.distanceTransform((day < .001).astype(np.uint8), cv2.DIST_L2, 5) * d * s < 900; m = put(f'day_{lev}', x, y, z + .06 + 3e-5 * np.hypot(x - 659, y - 4599), cell(e & near), {q: v for q, v in cov.items() if q != 'glow'})
    c = 0
    if lev in ('peak', 'near', 'mid', 'hero'): q = {'peak': 4, 'hero': 2, 'near': 4, 'mid': 6}[lev]; rest = mine & ~k & (np.hypot(x - S[0], y - S[1]) < 11000); lowest = minimum_filter(z, q + 1); c = put(f'night_{lev}_rest', x[::q, ::q], y[::q, ::q], lowest[::q, ::q], cell(cv2.resize(grow(rest, q // 2).astype(np.uint8), (x[::q, ::q].shape[1], x[::q, ::q].shape[0]), interpolation=cv2.INTER_NEAREST) > 0), {a: v[::q, ::q] for a, v in cov.items()}, .4 * d)
    total += n + m + c; print(f'{lev}: {n/1e6:.2f} M cells seen of {mine.sum()/1e6:.2f} M, {m/1e6:.2f} M by day, {c/1e6:.2f} M coarse below the rest, {time.time()-t0:.1f} s', flush=True); done.append(lev)

# every tree the camera can see
top = TREES[:, :3] + np.c_[TREES[:, 3] * 0, TREES[:, 3] * 0, TREES[:, 3] * .9]; ok = (TREES[:, 3] > 3.5); ok[ok] = seen(top[ok], PATH, 4.); np.save(f'{B}/trees.npy', TREES[ok].astype(np.float32)); print(f'trees: {ok.sum()} of {len(TREES)}, {time.time()-t0:.1f} s', flush=True)


# the summit rock, and which of it lies under the band
@wp.kernel
def above(m: wp.uint64, p: wp.array(dtype=wp.vec3), o: wp.array(dtype=float)): i = wp.tid(); o[i] = 1. if wp.mesh_query_ray(m, p[i] - wp.vec3(0., 0., 2.), wp.vec3(0., 0., 1.), 2600.).result else 0.


X = np.load(f'{DATA}/silk_band.npz')['X']; cloth = cloth_mesh(X, dev)[0]; tri = 0
for name in ('fine', 'mid', 'far'):
    q = np.load(f'{DATA}/fin/rock_{name}.npz'); V, F, up = q['V'], q['F'], .12 + .88 * q['snow']; o = wp.zeros(len(V), dtype=float, device=dev); wp.launch(above, len(V), [cloth.id, A(V, wp.vec3), o], device=dev); lit = o.numpy(); fl = lit[F].max(1) > 0; np.save(f'{B}/rock_{name}_v.npy', V); np.save(f'{B}/rock_{name}_f.npy', F); np.save(f'{B}/rock_{name}_up.npy', up.astype(np.float32)); tri += len(F)
    if fl.any(): f = F[fl]; used = np.zeros(len(V), bool); used[f] = True; new = np.cumsum(used) - 1; v = V[used].copy(); v[:, 2] += .05; np.save(f'{B}/rockday_{name}_v.npy', v); np.save(f'{B}/rockday_{name}_f.npy', new[f].astype(np.int32)); np.save(f'{B}/rockday_{name}_up.npy', up[used].astype(np.float32)); np.save(f'{B}/rockday_{name}_day.npy', lit[used].astype(np.float32)); print(f'  {fl.sum()} triangles of the {name} rock lie under the band')
print(f'land {total/1e6:.2f} M cells, rock {tri/1e6:.2f} M triangles, together {2*total/1e6 + tri/1e6:.1f} M triangles, {time.time()-t0:.1f} s\nfinished', flush=True)
