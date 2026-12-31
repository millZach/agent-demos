"""The hole in the silk (src/tear.py) without Blender: the piece of cloth round it, the needle, a plain light. For its shape, its times and its edges.
python tools/tearview.py <out.jpg> <second> <second> ... [wide=300] [zoom=2]     reads new/hole/tmp_patch_g6.npz and _g4s.npz (rows 0 to 119, columns 400 to 619 of the moved nets)"""
import os, sys; [os.environ.setdefault(k, v) for k, v in dict(SHOT='ridge', FLY='whole', OPENBLAS_NUM_THREADS='1', NUMBA_NUM_THREADS='4').items()]
import numpy as np, cv2, warp as wp
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src')); from layout import *; import tear, packed
wp.config.quiet = True; wp.init(); DEV = os.environ.get('DEV', 'cpu'); kv = dict(a.split('=') for a in sys.argv[1:] if '=' in a); arg = [a for a in sys.argv[1:] if '=' not in a]; W, Z = int(kv.get('wide', 300)), float(kv.get('zoom', 2)); H = W * 2 // 3
Q = {m: dict(np.load(f'{ROOT}/new/hole/tmp_patch_{m}.npz')) for m in ('g6', 'g4s')}; SP = np.load(f'{DATA}/spire_fin.npz')


def finer(X):
    """As filmprep.py does it: twice as many points on smooth lines."""
    def one(A): B = np.empty((2 * len(A) - 1, *A.shape[1:]), np.float64); B[::2] = A; E = np.concatenate([2 * A[:1] - A[1:2], A, 2 * A[-1:] - A[-2:-1]]); B[1::2] = (9 * (E[1:-2] + E[2:-1]) - E[:-3] - E[3:]) / 16; return B
    return one(one(X.astype(np.float64)).swapaxes(0, 1)).swapaxes(0, 1)


def patch(t):
    """The net at any film second, between two that are there."""
    q = Q['g4s' if t > 9.95 else 'g6']; k = t * 60; i = int(np.clip(np.searchsorted(q['k'], k) - 1, 0, len(q['k']) - 2)); f = float(np.clip((k - q['k'][i]) / (q['k'][i + 1] - q['k'][i]), 0, 1)); return finer(q['P'][i] * (1 - f) + q['P'][i + 1] * f)


@wp.kernel
def look(a: wp.uint64, b: wp.uint64, o: wp.vec3, d: wp.array(dtype=wp.vec3), n: wp.array(dtype=wp.vec3), out: wp.array(dtype=wp.vec4)):
    i = wp.tid(); q = wp.mesh_query_ray(a, o, d[i], 5000.); r = wp.mesh_query_ray(b, o, d[i], 5000.); c = wp.vec4(0., 0., 0., 0.)
    if q.result: m = wp.mesh_get(a); k = q.face * 3; e = n[m.indices[k]] * q.u + n[m.indices[k + 1]] * q.v + n[m.indices[k + 2]] * (1. - q.u - q.v); c = wp.vec4(e[0], e[1], e[2], q.t)
    if r.result and (not q.result or r.t < q.t): c = wp.vec4(0., 0., 0., -r.t)
    out[i] = c


def draw(t, T, spire):
    X = patch(t); P = T.points(X.astype(np.float32), t).astype(np.float64); quads, tris = FACES; tri = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]], tris]); w = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]); N = np.zeros_like(P); [np.add.at(N, tri[:, k], w) for k in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    c = flight(t); r, u, f = cam_axes(c); q = 18 / float(c['lens']); eye = np.array(c['pos'], float); hold = X[tear.HELD[0], tear.HELD[1] - 800] - eye; hz = hold @ f; hx, hy = ((hold @ r) / hz / q + 1) * 960, (1 - (hold @ u) / hz / (q * 9 / 16)) * 540; x0, y0 = np.clip(hx - W / 2, 0, 1920 - W), np.clip(hy - H * .55, 0, 1080 - H); y, x = np.mgrid[0:int(H * Z), 0:int(W * Z)]; x, y = x0 + (x + .5) / Z, y0 + (y + .5) / Z
    d = (f + (x[..., None] / 960 - 1) * q * r + (1 - y[..., None] / 540) * q * 9 / 16 * u); d /= np.linalg.norm(d, axis=-1, keepdims=True); mesh = wp.Mesh(points=wp.array(P.astype(np.float32), dtype=wp.vec3, device=DEV), indices=wp.array(tri.ravel().astype(np.int32), dtype=int, device=DEV)); o = wp.zeros(x.size, dtype=wp.vec4, device=DEV)
    wp.launch(look, x.size, [mesh.id, spire.id, wp.vec3(*eye), wp.array(d.reshape(-1, 3).astype(np.float32), dtype=wp.vec3, device=DEV), wp.array(N.astype(np.float32), dtype=wp.vec3, device=DEV), o], device=DEV); o = o.numpy().reshape(*x.shape, 4); n = o[..., :3]; s = sun_dir() if callable(globals().get('sun_dir')) else np.array([-.75, .35, .55]); s = s / np.linalg.norm(s); l = np.abs(n @ s); face = np.abs((n * d).sum(-1)); v = np.zeros((*x.shape, 3)); v[:] = (70, 38, 22); m = o[..., 3] > 0; v[m] = (np.array([120, 185, 235]) * (.42 + .62 * l[m, None])); v[o[..., 3] < 0] = (48, 40, 36)
    line, thick = T.threads(X.astype(np.float32), t)
    for a, th in zip(line, thick):
        e = a - eye; z = e @ f; px = np.stack([((e @ r) / z / q + 1) * 960, (1 - (e @ u) / z / (q * 9 / 16)) * 540], 1); px = (px - [x0, y0]) * Z; wide = th * 2 / float(np.median(z)) / q * 960 * Z
        if wide > .06: k = v.copy(); cv2.polylines(k, [np.round(px * 16).astype(np.int32)], False, (190, 225, 250), max(1, int(round(wide))), cv2.LINE_AA, 4); v += (k - v) * min(1., wide)
    v = np.clip(v, 0, 255).astype(np.uint8).copy(); cv2.putText(v, f'{t:.2f}', (8, 26), 0, .8, (255, 255, 255), 2, cv2.LINE_AA); return v


if __name__ == '__main__':
    T = tear.Tear(239, 0, 800, 439); n0, n1 = 239, 439; a = (np.arange(n0 - 1)[:, None] * n1 + np.arange(n1 - 1)[None]).ravel(); FACES = T.faces(np.stack([a, a + 1, a + n1 + 1, a + n1], 1)); f_ = SP['F'].astype(np.int32); spire = wp.Mesh(points=wp.array(SP['V'].astype(np.float32), dtype=wp.vec3, device=DEV), indices=wp.array(f_.ravel(), dtype=int, device=DEV)); print(len(FACES[0]), 'squares', len(FACES[1]), 'triangles', T.count, 'new points', len(T.T), 'threads')
    g = [draw(float(t), T, spire) for t in arg[1:]]; C = int(kv.get('cols', 4))
    while len(g) % C: g.append(g[0] * 0)
    cv2.imwrite(arg[0], np.vstack([np.hstack(g[i:i + C]) for i in range(0, len(g), C)]), [1, 92])
