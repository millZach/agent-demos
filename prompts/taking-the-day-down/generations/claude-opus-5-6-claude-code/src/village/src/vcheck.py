"""Does the silk go through anything in the village? Asked in every picture: every point of every house, of the church, of the turning weathercock and every treetop, and the ground at sixteen places of every square of the fine cloth.
python vcheck.py <film name> [every=1]     ends with "all clear" or with what is wrong and where"""
import os, sys, time
import numpy as np, warp as wp
from layout import *
from land import *
import packed, vane as VN

wp.config.quiet = True; wp.init(); dev = os.environ.get('DEV', 'cuda:0'); name = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); B = f'{DATA}/film_{name}'; t0 = time.time(); S = np.load(f'{B}/film.npz'); files = [str(f) for f in S['files']]; i0, cols, rows = (int(v) for v in S['piece']); fn0, fn1 = 4 * rows + 1, 4 * cols + 1; L = land(dev); VN.CATCH, VN.SLIP = float(S['grab']), float(S['slip'])
from sheet import faces
from filmcheck_kernels import gap, stands

q = np.load(f'{DATA}/village_meshes.npz'); keep = [k for k in sorted({k.rsplit('_', 1)[0] for k in q.files}) if k != 'ice']; V = np.concatenate([q[k + '_v'] for k in keep]); ax = np.load(f'{DATA}/village_lights.npz')['vane']; up = (V[:, 2] > ax[2] - .5) & (np.hypot(V[:, 0] - ax[0], V[:, 1] - ax[1]) < 6); H, C = V[~up], V[up]; T = np.concatenate([np.load(f'{B}/trees_{n}.npy') for n in 'ANC']); T = T[(np.abs(T[:, 0] - 250) < 700) & (T[:, 1] > 1600) & (T[:, 1] < 3100)]; T = T[:, :3] + np.c_[T[:, 3] * 0, T[:, 3] * 0, T[:, 3] * .97]
A = lambda a: wp.array(np.ascontiguousarray(a, np.float32), dtype=wp.vec3, device=dev); things = {'houses': (A(H), 9.), 'treetops': (A(T), 14.)}; F = lambda k: np.load(files[k].replace('/x_', '/f_')); X = F(0); x = A(X); pts = A(X.reshape(-1, 3)); mesh = wp.Mesh(points=pts, indices=wp.array(faces(fn0, fn1), dtype=int, device=dev)); wrong = {}; low_all = 1e9
for k in range(int(kv.get('start', 0)), len(files), int(kv.get('every', 1))):
    X = F(k); x.assign(X); pts.assign(X.reshape(-1, 3)); mesh.refit(); t = float(S['times'][k]); a = np.radians(VN.turned(t)); r = C - ax; Ct = ax + np.stack([r[:, 0] * np.cos(a) + r[:, 1] * np.sin(a), -r[:, 0] * np.sin(a) + r[:, 1] * np.cos(a), r[:, 2]], 1); things['weathercock'] = (A(Ct), 6.)
    low, bad, where = wp.full(1, 1e9, dtype=float, device=dev), wp.zeros(1, dtype=int, device=dev), wp.zeros(4096, dtype=wp.vec4, device=dev); wp.launch(gap, (fn0 - 1, fn1 - 1), [x, L, low, bad, where], device=dev); low_all = min(low_all, float(low.numpy()[0])); b = int(bad.numpy()[0])
    if b: w = where.numpy()[:b]; q_ = w[w[:, 3].argmin()]; wrong.setdefault('ground', []).append((k + 1, b, float(-q_[3]), q_[:3].round(1).tolist()))
    for n_, (p, far) in things.items():
        n, worst, where = wp.zeros(1, dtype=int, device=dev), wp.zeros(1, dtype=float, device=dev), wp.zeros(4096, dtype=wp.vec4, device=dev); wp.launch(stands, len(p), [mesh.id, p, far, n, worst, where], device=dev); c = int(n.numpy()[0])
        if c: w = where.numpy()[:min(c, 4096)]; q_ = w[w[:, 3].argmax()]; wrong.setdefault(n_, []).append((k + 1, c, float(worst.numpy()[0]), q_[:3].round(1).tolist()))
print(f'{len(files)} pictures; {len(H)} points of houses, {len(C)} of the weathercock, {len(T)} treetops; the silk is never closer than {low_all:.2f} m to the ground; {time.time()-t0:.0f} s')
for n_, w in wrong.items(): print(f'  {n_}: in {len(w)} pictures; ' + '; '.join(f'{S["times"][a[0] - 1]:.2f} s: {a[1]} points, up to {a[2]:.2f} m at {a[3]}' for a in sorted(w, key=lambda a: -a[2])[:8]))
print('all clear' if not wrong else 'WRONG: ' + ', '.join(wrong))
