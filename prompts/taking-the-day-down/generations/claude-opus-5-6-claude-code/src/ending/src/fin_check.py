"""Does the cloth stay out of the rock?   python fin_check.py [step=.1 from=20.8 to=27 camera=0 dev=cpu]    For each time: how many points of the scrap lie inside the horn or the summit rock, and how deep. Also stretch against its rest length and the size in the picture."""
import sys
import numpy as np, warp as wp
from layout import *
from fin_time import *
import fin_move as M

kv = dict(a.split('=') for a in sys.argv[1:]); wp.config.quiet = True; wp.init(); dev = kv.get('dev', 'cuda:0');          # dev=cpu: without the card (start it with CPU=1 and CUDA_VISIBLE_DEVICES= )
kv.pop('dev', None); A = lambda a, t=wp.vec3: wp.array(np.ascontiguousarray(a, np.float32), dtype=t, device=dev)


@wp.kernel
def inside(p: wp.array(dtype=wp.vec3), m: wp.uint64, o: wp.array(dtype=float)):
    i = wp.tid(); q = wp.mesh_query_point_sign_normal(m, p[i], 3.); o[i] = 9.
    if q.result: o[i] = q.sign * wp.length(p[i] - wp.mesh_eval_position(m, q.face, q.u, q.v))


q = np.load(f'{DATA}/rocks_horn.npz'); q2 = np.load(f'{DATA}/rocks_peak.npz'); near = np.hypot(q2['V'][:, 0] - S[0], q2['V'][:, 1] - S[1]) < 45; meshes = []
for V, F in ((q['V'], q['F']), (q2['V'], q2['F'][near[q2['F']].all(1)])): used = np.zeros(len(V), bool); used[F] = True; new = np.cumsum(used) - 1; meshes.append(wp.Mesh(points=A(V[used]), indices=wp.array(new[F].ravel().astype(np.int32), dtype=int, device=dev)))

if kv.get('camera', '1') == '1':          # camera=0: only the cloth
    eyes = np.array([cam(t)['pos'] for t in np.arange(18.6, 28.01, 1 / 30)]); from land import heights, land; g_ = eyes[:, 2] - heights(land(dev), eyes[:, 0].astype(np.float32), eyes[:, 1].astype(np.float32), dev=dev).ravel(); q2m = wp.Mesh(points=A(q2['V']), indices=wp.array(q2['F'].ravel().astype(np.int32), dtype=int, device=dev))

    @wp.kernel
    def gap(p: wp.array(dtype=wp.vec3), m: wp.uint64, o: wp.array(dtype=float)): i = wp.tid(); q = wp.mesh_query_point_no_sign(m, p[i], 500.); o[i] = wp.length(p[i] - wp.mesh_eval_position(m, q.face, q.u, q.v)) if q.result else 500.

    o = wp.zeros(len(eyes), dtype=float, device=dev); wp.launch(gap, len(eyes), [A(eyes), q2m.id, o], device=dev); o = o.numpy(); print(f'camera: lowest {g_.min():.0f} m above the ground at {18.6 + g_.argmin() / 30:.1f} s, nearest rock {o.min():.0f} m at {18.6 + o.argmin() / 30:.1f} s'); v = np.diff(eyes, axis=0) * 30; print('speed of the camera at each half second', np.linalg.norm(v, axis=1)[::15].round(0), 'jerks', np.abs(np.diff(v, axis=0)).max().round(2)); YP = np.array([(cam(t)['yaw'], cam(t)['pitch']) for t in np.arange(18.6, 28.01, 1 / 30)]); print('turn in degrees a second', (np.diff(YP, axis=0) * 30)[::15].round(0).tolist())

net = M.polar(2); at = M.scrap_attrs(net); there = at['fade'] > .5; before = None
for t in np.arange(float(kv.get('from', 20.8)), float(kv.get('to', 27.)), float(kv.get('step', .1))):
    X = M.scrap(t, net); P = X[there]; d = []
    for m in meshes: o = wp.zeros(len(P), dtype=float, device=dev); wp.launch(inside, len(P), [A(P), m.id, o], device=dev); d.append(o.numpy())
    c = cam(t); r, u, f = cam_axes(c); v = P - c['pos']; z = v @ f; x, y = v @ r / z * c['lens'] / 18, v @ u / z * c['lens'] / 18; e = np.linalg.norm(np.diff(X, axis=0), axis=2) / np.maximum(np.hypot(np.diff(net['T'], axis=0), np.diff(net['Y'], axis=0)), 1e-4); e = e[there[1:]]; mv = 0 if before is None else np.linalg.norm((P - before), axis=1).max(); before = P
    print(f'{t:.2f}  in the horn {(d[0] < -.03).sum():5d} deepest {-d[0].min():5.2f}   in the rock {(d[1] < -.03).sum():5d} deepest {-d[1].min():5.2f}   stretch {np.percentile(e, 1):.2f} {np.median(e):.2f} {np.percentile(e, 99):.2f}   picture x {x.mean():+.2f} y {y.mean() * 16 / 9:+.2f} width {np.ptp(x)/2*100:.1f} % height {np.ptp(y)/2*16/9*100:.1f} %  moved {mv:.1f}', flush=True)
print('finished')
