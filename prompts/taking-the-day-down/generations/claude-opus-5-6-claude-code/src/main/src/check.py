"""Does the silk go through anything? Measured between its points too, not only at them. Land, rock, trees, houses, water.
SHOT=village python check.py [tag=_village]       ends with "all clear" or with what is wrong"""
import os, sys
import numpy as np, warp as wp
from layout import *
from land import *
from sheet import *
from cover import lake_dist

wp.config.quiet = True; wp.init(); dev = 'cuda:0'; tag = dict(a.split('=') for a in sys.argv[1:]).get('tag', TAG); B = f'{DATA}/build{tag}'; X = np.load(f'{DATA}/silk{tag}.npz')['X']; X = np.load(f'{B}/silk_v.npy').reshape(X.shape); L = land(dev); m, _ = cloth_mesh(X, dev); a, b, c, d = X[:-1, :-1], X[:-1, 1:], X[1:, :-1], X[1:, 1:]; wrong = []
for n, (u, v) in {'middle of each square': (.5, .5), 'along threads': (.5, 0), 'across threads': (0, .5), 'quarter points': (.25, .25), 'three quarters': (.75, .75)}.items():
    P = a * (1 - u) * (1 - v) + b * u * (1 - v) + c * (1 - u) * v + d * u * v; g = P[..., 2] - heights(L, P[..., 0], P[..., 1]); k = g < 0; print(f'{n:22s} lowest {g.min():6.2f} m, under ground {k.sum()} of {k.size}' + (f', deepest at x {P[k][g[k].argmin()][0]:.0f} y {P[k][g[k].argmin()][1]:.0f}' if k.any() else '')); wrong += [n] * bool(k.any())


@wp.kernel
def up(m: wp.uint64, p: wp.array(dtype=wp.vec3), o: wp.array(dtype=float)): i = wp.tid(); q = wp.mesh_query_ray(m, p[i], wp.vec3(0., 0., 1.), 2600.); r = wp.mesh_query_ray(m, p[i], wp.vec3(0., 0., -1.), 60.); o[i] = q.t if q.result else (-r.t if r.result else 1e6)


def room(P): o = wp.zeros(len(P), dtype=float, device=dev); wp.launch(up, len(P), [m.id, wp.array(P.astype(np.float32), dtype=wp.vec3, device=dev), o], device=dev); return o.numpy()


def through(name, P, far):
    """A point with no silk above it but silk close below it sticks out through the cloth."""
    if not len(P): return
    s = room(P); k = (s < 0) & (s > -far); print(f'{name} standing through the silk: {k.sum()} of {len(P)}' + (f', by up to {-s[k].min():.2f} m, e.g. {P[k][s[k].argmin()].round(1)}' if k.any() else '')); wrong.extend([name] * bool(k.any()))


for rock in {'ridge': ['rocks'], 'band': ['rocks_peak']}.get(SHOT, []): through('rock points', np.load(f'{DATA}/{rock}{TAG}.npz' if os.path.exists(f'{DATA}/{rock}{TAG}.npz') else f'{DATA}/{rock}.npz')['V'] + [0, 0, .02], 8)
for side, name in (('day', 'treetops'), ('night', 'treetops in the night')): T = np.load(f'{B}/trees_{side}.npy'); through(name, T[:, :3] + np.c_[T[:, 7] * 0, T[:, 7] * 0, T[:, 3]], 25)
if SHOT == 'lake': through('boulder points', np.load(f'{DATA}/boulders.npz')['v'], 8)
if SHOT in ('lake', 'village'):
    q = np.load(f'{DATA}/village_meshes.npz'); names = [k[:-2] for k in q.files if k.endswith('_f') and k[:-2] not in ('lit', 'dark', 'ice')]; high = np.load(f'{DATA}/village_lights.npz')['vane'][2] - .6          # the weathercock itself stands clear above the hem that hangs on it
    for k in names: C = q[k + '_v'][q[k + '_f']]; P = np.concatenate([C.reshape(-1, 3), C.mean(1), ((C + np.roll(C, 1, 1)) / 2).reshape(-1, 3)]); through(f'village, {k}:', P[P[:, 2] < high], 6)
    from scipy.ndimage import map_coordinates
    eta = np.load(f'{DATA}/waves.npy'); M = np.concatenate([X.reshape(-1, 3), ((a + b + c + d) / 4).reshape(-1, 3)]); M = M[lake_dist(M[:, 0], M[:, 1]) < -1]
    if len(M) and SHOT == 'lake': s = M[:, 2] - map_coordinates(eta, [(M[:, 1] - 1240.) / .2 - .5, (M[:, 0] + 640.) / .2 - .5], order=1, mode='nearest') - .012; print(f'over the lake the silk is never closer than {s.min():.3f} m to the water, {(s < 0).sum()} of {len(s)} points under it'); wrong += ['water'] * bool((s < 0).any())
print('all clear' if not wrong else 'WRONG: ' + ', '.join(dict.fromkeys(wrong)))
