"""Does the moving silk go through anything? Asked in every picture: against the land at sixteen places of every square of the net, against every point of the carved rock, against every treetop.
python filmcheck.py <movement> [every=1]     ends with "all clear" or with what is wrong"""
import glob, os, sys, time
import numpy as np, warp as wp
from layout import *
from land import *
from sheet import faces
import packed

wp.config.quiet = True; wp.init(); dev = os.environ.get('DEV', 'cuda:0'); tag = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); B = f'{DATA}/film_{tag}'; t0 = time.time(); SHOOT = np.load(f'{B}/film.npz'); files = [str(f) for f in SHOOT['files']]; L = land(dev); every = int(kv.get('every', 1))


@wp.kernel
def gap(x: wp.array2d(dtype=wp.vec3), L: Land, low: wp.array(dtype=float), bad: wp.array(dtype=int), where: wp.array(dtype=wp.vec4)):
    j, i = wp.tid(); a = x[j, i]; b = x[j, i + 1]; c = x[j + 1, i]; d = x[j + 1, i + 1]; m = float(1e9); at = wp.vec3(0., 0., 0.)
    for v in range(4):
        for u in range(4): s = float(u) * .25; t = float(v) * .25; p = (a * (1. - s) + b * s) * (1. - t) + (c * (1. - s) + d * s) * t; g = p[2] - height(L, p[0], p[1]); at = p if g < m else at; m = wp.min(m, g)
    wp.atomic_min(low, 0, m)
    if m < 0.: k = wp.atomic_add(bad, 0, 1); where[wp.min(k, where.shape[0] - 1)] = wp.vec4(at[0], at[1], at[2], m)


@wp.kernel
def stands(m: wp.uint64, p: wp.array(dtype=wp.vec3), far: float, n: wp.array(dtype=int), worst: wp.array(dtype=float), where: wp.array(dtype=wp.vec4)):
    """A point with no silk above it but silk close below it sticks out through the cloth."""
    i = wp.tid()
    if wp.mesh_query_ray(m, p[i], wp.vec3(0., 0., 1.), 600.).result: return
    r = wp.mesh_query_ray(m, p[i], wp.vec3(0., 0., -1.), far)
    if r.result: k = wp.atomic_add(n, 0, 1); wp.atomic_max(worst, 0, r.t); where[wp.min(k, where.shape[0] - 1)] = wp.vec4(p[i][0], p[i][1], p[i][2], r.t)


X = packed.load(files[0]); n0, n1 = X.shape[:2]; x = wp.array(X, dtype=wp.vec3, device=dev); pts = wp.array(X.reshape(-1, 3), dtype=wp.vec3, device=dev); mesh = wp.Mesh(points=pts, indices=wp.array(faces(n0, n1), dtype=int, device=dev)); wrong = {}
R = np.concatenate([np.load(p) for p in sorted(glob.glob(f'{B}/rock_*_v.npy')) if 'thorns' not in p] or [np.float32([[9e5, 9e5, -9e3]])]) + np.float32([0, 0, .02]); T = np.concatenate([np.load(p) for p in sorted(glob.glob(f'{B}/trees_[ANC].npy'))]); T = T[:, :3] + np.c_[T[:, 3] * 0, T[:, 3] * 0, T[:, 3]]; things = {'rock': (wp.array(R, dtype=wp.vec3, device=dev), 8.), 'treetops': (wp.array(T.astype(np.float32), dtype=wp.vec3, device=dev), 25.)}; lowest = 1e9; times = SHOOT['times'] if 'times' in SHOOT.files else np.arange(len(files)) / 60.
HORN = f'{B}/rock_C_thorns_v.npy'          # the rock the hem hangs on: it may stand out through the cloth only while it holds it (HELD=from,to in film seconds)
if os.path.exists(HORN): things['horn'] = (wp.array(np.load(HORN)[::3].astype(np.float32) + np.float32([0, 0, .02]), dtype=wp.vec3, device=dev), 8.); HELD = [float(v) for v in os.environ.get('HELD', '5.18,7.62').split(',')]
if os.path.exists(f'{B}/spire'): q = np.load(HORN); things['foot of the spire'] = (wp.array(q[q[:, 2] < 232.][::3].astype(np.float32) + np.float32([0, 0, .02]), dtype=wp.vec3, device=dev), 8.)          # its foot never goes through the silk, not even while the tip does
for k in range(int(kv.get('from', 1)) - 1, min(int(kv.get('to', len(files))), len(files)), every):
    X = packed.load(files[k]); x.assign(X); pts.assign(X.reshape(-1, 3)); mesh.refit(); low, bad, where = wp.full(1, 1e9, dtype=float, device=dev), wp.zeros(1, dtype=int, device=dev), wp.zeros(4096, dtype=wp.vec4, device=dev); wp.launch(gap, (n0 - 1, n1 - 1), [x, L, low, bad, where], device=dev); lowest = min(lowest, float(low.numpy()[0])); b = int(bad.numpy()[0])
    if b: w = where.numpy()[:b]; q = w[w[:, 3].argmin()]; wrong.setdefault('land', []).append((k + 1, b, float(-q[3]), q[:3].round(0).tolist()))
    for name, (p, far) in things.items():
        if name == 'horn' and HELD[0] <= float(times[k]) <= HELD[1]: continue
        n, worst, where = wp.zeros(1, dtype=int, device=dev), wp.zeros(1, dtype=float, device=dev), wp.zeros(4096, dtype=wp.vec4, device=dev); wp.launch(stands, len(p), [mesh.id, p, far, n, worst, where], device=dev); c = int(n.numpy()[0])
        if c: w = where.numpy()[:c]; q = w[w[:, 3].argmax()]; wrong.setdefault(name, []).append((k + 1, c, float(worst.numpy()[0]), q[:3].round(0).tolist()))
print(f'{len(range(int(kv.get("from", 1)) - 1, min(int(kv.get("to", len(files))), len(files)), every))} pictures, {(n0-1)*(n1-1)/1e6:.1f} M squares, {len(R)/1e6:.2f} M rock points and {len(T)} trees each; the silk is never closer than {lowest:.2f} m to the land; {time.time()-t0:.0f} s')
for name, w in wrong.items(): q = max(w, key=lambda a: a[2]); print(f'  {name}: in {len(w)} pictures, most {max(a[1] for a in w)} places at once, worst {q[2]:.2f} m in picture {q[0]} at {q[3]}; pictures {[a[0] for a in w][:12]} ...')
[print(f'  {n_}: ' + ', '.join(f'{a[0]}: {a[1]} places, {a[2]:.2f} m' for a in w_[:40])) for n_, w_ in wrong.items() if 'all' in kv]; print('all clear' if not wrong else 'WRONG: ' + ', '.join(wrong))
