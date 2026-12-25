"""Cuts of the long twig model, worked out beforehand. cuts.py split | inst | sec [fps] | wall [fps]
   split: takes the hero (z > LEDGE) out of neuron and ER.  inst: molecules and vesicles.  sec: plane x = path.section(t) through hero, ending, glia.  wall: plane y = path.wall(t) through the twig.
   Files: cut/x_<plane>.npz, cut/y_<plane>.npz (plane in 1/1000 units); every array is called <layer>.v .t .n, instances <name>.i"""
import sys, os, time; what = sys.argv[1]; FPS = float(sys.argv[2]) if len(sys.argv) > 2 else 24; ONLY = [float(x) for x in sys.argv[3:]]; from model import *; import manifold3d as m3
from scipy.spatial.transform import Rotation as Ro
from multiprocessing.pool import ThreadPool
H = '/root/work/insideyou/film/spine'; M_, C_, I_ = f'{H}/mesh', f'{H}/cut', f'{H}/inst'; SP = '/root/work/insideyou/spine/tmp'; [os.makedirs(x, exist_ok=True) for x in (C_, I_)]
BOX = np.array([[-3.25, -4.4, LEDGE], [4.0, 3.2, 21.0]]); BACK = dict(cytosol=.20, lumen=.07, matrix=.06, psd=.10); t0 = time.time()
def load(n): d = np.load(f'{M_}/{n}.npz'); return d['v'].astype(float), d['t'].astype(np.int64), d['n'].astype(float)
def solid_of(v, t, nn):
    _, a, b = np.unique(np.round(v, 5), axis=0, return_index=True, return_inverse=True); to = a[b.reshape(-1)]; fr = np.where(to != np.arange(len(v)))[0]; w = to[t]; t = t[(w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])]
    M = m3.Manifold(m3.Mesh(vert_properties=np.c_[v, nn].astype(np.float32), tri_verts=t.astype(np.uint32), merge_from_vert=fr.astype(np.uint32), merge_to_vert=to[fr].astype(np.uint32)))
    if 'No' not in str(M.status()): print('NOT SOLID', M.status(), flush=True)
    return M
def back(R, planes):
    """mesh of a solid; faces that lie in one of the planes (axis, value, sign of the way out) get flat normals of their own"""
    R = R.to_mesh(); V = np.array(R.vert_properties, float); T = np.array(R.tri_verts).astype(np.int64)
    if len(T) == 0: return None
    z = np.linalg.norm(V[:, 3:6], axis=1) < .1                                  # wall of the free tube: looks at the axis
    if z.any(): q = V[z, :3].copy(); q[:, 0] -= np.clip(q[:, 0], FREE_R - FREE_X, FREE_X - FREE_R); V[z, 3:6] = -unit(q)
    x, nn = V[:, :3], V[:, 3:6]; face = np.cross(x[T[:, 1]] - x[T[:, 0]], x[T[:, 2]] - x[T[:, 0]]); free_ = np.ones(len(T), bool); X_, T_, N_ = [x], [], [nn]; c = len(x)
    for a, at, s in planes:
        cap = free_ & (np.abs(x[T][:, :, a] - at) < 2e-4).all(1) & (face[:, a] * s >= 0); free_ &= ~cap; u, i = np.unique(T[cap], return_inverse=True); e = np.zeros(3); e[a] = s; X_.append(x[u]); T_.append(i.reshape(-1, 3) + c); N_.append(np.tile(e, (len(u), 1))); c += len(u)
    return np.vstack(X_), np.vstack([T[free_]] + T_), np.vstack(N_)
def box(lo, hi): return m3.Manifold.cube(tuple(float(b - a) for a, b in zip(lo, hi))).translate(tuple(float(a) for a in lo))
def big(R, least):                                                             # loose slivers of a wall that grazes the plane are left out
    q = R.decompose(); w = [abs(x.volume()) for x in q]; b = [x for x, y in zip(q, w) if y > least]; return R if len(b) == len(q) or not b else b[0] if len(b) == 1 else m3.Manifold.batch_boolean(b, m3.OpType.Add)
def put(D, name, r):
    if r is not None: D[name + '.v'], D[name + '.t'], D[name + '.n'] = r[0].astype('f4'), r[1].astype('i4'), r[2].astype('f4')
FIELD = dict(hero_membrane=lambda P: hero(P), axon_membrane=lambda P: fibre(P), glia_membrane=lambda P: glia(P), hero_er_membrane=lambda P: er(P), rest_membrane=lambda P: neuron(P))
def depth(D, l, planes):
    """on the cut faces of a membrane: 0 at its outer side, 1 at its inner side; -1 everywhere else"""
    if l not in FIELD or l + '.v' not in D: return
    v, n = D[l + '.v'].astype(float), D[l + '.n']; d = np.full(len(v), -1, 'f4')
    for a, at, s in planes:
        m = (np.abs(v[:, a] - at) < 2e-4) & (n[:, a] * s > .999)
        if m.any(): d[m] = np.abs(FIELD[l](v[m])) > .028
    D[l + '.d'] = d
def write(f, D): np.savez(f + '.part.npz', **D); os.replace(f + '.part.npz', f + '.npz')
def hash3(I, s):
    h = (I[:, 0].astype(np.uint64) * 374761393 + I[:, 1].astype(np.uint64) * 668265263 + I[:, 2].astype(np.uint64) * 2147483647 + s * 1274126177) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; h ^= h >> 16; h = (h * 2246822519) & 0xffffffff; return ((h ^ (h >> 13)) & 0xffffff) / 16777216.0
A_ = .0728
def lattice(axis, lo, hi, box2, A_=A_):
    """proteins that fill the cytosol: a fixed crowd in space, about 2600 in a cube of 100 nm. Only those between lo and hi along the axis. box2: limits of the two other axes"""
    o = [k for k in range(3) if k != axis]; c, s = np.cos(.41), np.sin(.41); R = np.array([[c, -s], [s, c]]); b = np.array(box2, float); K = np.array([[b[0, i], b[1, j]] for i in (0, 1) for j in (0, 1)]) @ R; q0, q1 = K.min(0), K.max(0)
    g = [np.arange(int(np.floor(a / A_)) - 1, int(np.ceil(e / A_)) + 2) for a, e in ((lo, hi), (q0[0], q1[0]), (q0[1], q1[1]))]; I = np.stack(np.meshgrid(*g, indexing='ij'), -1).reshape(-1, 3) ; J = I + 100000
    u = np.stack([hash3(J, k + 7 * axis) for k in range(3)], 1); p = (I + (u - .5) * .62) * A_; q = p[:, 1:] @ R.T; P = np.empty((len(p), 3)); P[:, axis] = p[:, 0]; P[:, o[0]], P[:, o[1]] = q[:, 0], q[:, 1]
    m = (P[:, axis] > lo) & (P[:, axis] < hi) & (P[:, o[0]] > b[0, 0]) & (P[:, o[0]] < b[0, 1]) & (P[:, o[1]] > b[1, 0]) & (P[:, o[1]] < b[1, 1]); return P[m], J[m]
def dress(P, J):
    """turn and size of every protein from its number in the lattice. Two kinds: large (22 in 100) and small"""
    z = np.stack([hash3(J, 40 + k) for k in range(5)], 1); q = np.stack([np.sqrt(1 - z[:, 0]) * np.sin(6.2832 * z[:, 1]), np.sqrt(1 - z[:, 0]) * np.cos(6.2832 * z[:, 1]), np.sqrt(z[:, 0]) * np.sin(6.2832 * z[:, 2]), np.sqrt(z[:, 0]) * np.cos(6.2832 * z[:, 2])], 1); k = z[:, 4] < .22; s = np.where(k, .72, .95) * (.75 + .5 * z[:, 3]); a = np.c_[P, q, s].astype('f4'); return a[k], a[~k]
def dense(s):
    """release zone and the layer under the synapse as what they are: packed proteins. Zone: all of it down to 40 nm behind the cut; layer: the front 16 nm, the solid lies behind"""
    out = []
    for f, x0, bx in ((zone, .42, [(-2.7, 2.2), (15.9, 17.9)]), (psd, .16, [(-3.4, 3.0), (13.2, z0 + .2)])):
        P, J = lattice(0, s - x0, s - .010, bx, .0475); m = f(P) < -.003; out.append((P[m], J[m] + 5000 * (f is psd)))
    P, J = np.vstack([x[0] for x in out]), np.vstack([x[1] for x in out]); z = hash3(J, 91); a, b = dress(P, J); a[:, 7] *= .92; b[:, 7] *= .98; w = np.mod(np.abs(b[:, 3] * 811.3), 1.) < .16; return dict(dens_a=a, dens_b=b[~w], dens_c=b[w])
def vesicles(): return np.load(f'{I_}/vesicles.npy')
if what == 'split':
    B = box(*BOX)
    for l in ('neuron_membrane', 'neuron_cytosol'): R = big(solid_of(*load(l)) - B, .06); v, t, n = back(R, [(2, LEDGE, 1), (0, -X, -1), (0, X, 1)]); np.savez(f'{M_}/{l.replace("neuron", "rest")}.npz', v=v.astype('f4'), t=t.astype('i4'), n=n.astype('f4')); print(l, len(t), round(time.time() - t0), flush=True)
    for l in ('er_membrane', 'er_lumen'):
        S = solid_of(*load(l))
        for k, R in (('rest', S - B),): v, t, n = back(R, [(2, LEDGE, 1 if k == 'rest' else -1)]); np.savez(f'{M_}/{k}_{l}.npz', v=v.astype('f4'), t=t.astype('i4'), n=n.astype('f4')); print(k, l, len(t), flush=True)
if what == 'sec':
    T = ONLY or [k / FPS for k in range(int(np.floor(5.35 * FPS)), int(np.ceil(6.55 * FPS)) + 1)]; W = sorted({round(float(section(t)), 3) for t in T}, reverse=True); print(len(W), 'planes', flush=True)
    L = ('hero_membrane', 'hero_cytosol', 'axon_membrane', 'axon_cytosol', 'glia_membrane', 'glia_cytosol', 'hero_er_membrane', 'hero_er_lumen', 'mito_outer', 'mito_inner', 'mito_matrix', 'psd'); S = dict(zip(L, ThreadPool(4).map(lambda l: solid_of(*load(l)), L))); X1 = {l: np.load(f'{M_}/{l}.npz')['v'][:, 0].max() for l in L}; print('solids', round(time.time() - t0), flush=True)
    g = np.stack(np.meshgrid(*[np.arange(-14, 15)] * 3, indexing='ij'), -1).reshape(-1, 3); DROPS = (g + (g[:, 1:2] % 2) * (.5, 0, .5)) * .0155 + np.random.default_rng(8).uniform(-.0035, .0035, g.shape); DROPS = DROPS[np.linalg.norm(DROPS, axis=1) < .134]; print('messenger in a vesicle', len(DROPS)); np.save(f'{I_}/drops.npy', DROPS.astype('f4'))
    R_ = dict(vesicles=.21, transporters=0., ampa_receptors=0., bridges=0., calcium_channels=0., actin=.1); ves = vesicles(); VT = cKDTree(ves[:, :3]); G_ = {m: np.load(f'{SP}/mol/{m}_fine.npz') for m in ('vesicle', 'vesicle_lumen')}
    for s in W:
        D = {}
        def one(l):
            at = s - next((b for k, b in BACK.items() if k in l), 0)
            if X1[l] < at: return l, None
            R = S[l].trim_by_plane((-1., 0., 0.), float(-at)); R = big(R, .06) if l.split('_')[0] in ('axon', 'hero', 'glia') and 'er_' not in l else R; return l, back(R, [(0, at, 1), (2, LEDGE, -1)])
        for l, r in ThreadPool(4).map(one, L):
            if r is not None: put(D, l, r); depth(D, l, [(0, s, 1)])
        for f, r in R_.items(): q = np.load(f'{I_}/{f}.npy'); D[f + '.k'] = np.where(q[:, 0] < s - r)[0].astype('i4')
        for m, off in (('vesicle', 0),):
            V, T_, N, K_, c = [], [], [], [], 0
            for i in np.where(np.abs(ves[:, 0] - s) < .21)[0]:
                x = ves[i]
                Q = Ro.from_quat(x[3:7]); r = back(solid_of(Q.apply(G_[m]['v']) * x[7] + x[:3], G_[m]['t'].astype(np.int64), Q.apply(G_[m]['n'])).trim_by_plane((-1., 0., 0.), float(off - s)), [(0, s - off, 1)])
                if r: V.append(r[0]); T_.append(r[1] + c); N.append(r[2]); K_.append(np.full(len(r[0]), i)); c += len(r[0])
            if V: put(D, m + '_cut', (np.vstack(V), np.vstack(T_), np.vstack(N))); D[m + '_cut.k'] = np.concatenate(K_).astype('i4')
        E_, U_ = [], []
        for i in np.where(np.abs(ves[:, 0] - s) < .15)[0]: x = ves[i]; q = Ro.from_quat(x[3:7]).apply(DROPS) * x[7] + x[:3]; k = q[:, 0] < s - .006; E_.append(q[k]); U_.append(np.full(k.sum(), i))
        if E_: D['mess.p'], D['mess.k'] = np.vstack(E_).astype('f4'), np.concatenate(U_).astype('i4')
        P, J = lattice(0, s - .27, s - .02, [(-9, 8.5), (LEDGE, z0 + 6.5)]); m = np.minimum(hero(P), fibre(P)) < -.1; P, J = P[m], J[m]; m = np.minimum(nt(P), ft(P)) < -(WALL + .022); P, J = P[m], J[m]; m = (er0(P) + rough(P, .10, .7, 51) > .03) & (mt_(P) > .03) & (psd(P) > .02) & (zone(P) > .02) & (VT.query(P)[0] > .225); D['slab_a.i'], D['slab_b.i'] = dress(P[m], J[m])
        [D.__setitem__(k + '.i', q) for k, q in dense(s).items()]
        write(f'{C_}/x_{round(s * 1000):+06d}', D); print('x', s, len(D.get('hero_membrane.t', ())), len(D.get('axon_membrane.t', ())), len(D['slab_b.i']), round(time.time() - t0), flush=True)
if what == 'wall':
    T = ONLY or [k / FPS for k in range(int(np.floor(15.60 * FPS)), int(np.ceil(17.90 * FPS)) + 1)]; W = sorted({round(float(film.wall(t)), 3) for t in T}); print(len(W), 'planes', flush=True); L = ('rest_membrane', 'rest_cytosol', 'rest_er_membrane', 'rest_er_lumen', 'microtubules'); S = {l: solid_of(*load(l)) for l in L}
    e = np.array([-FREE_X + FREE_R, 0, 0]); hole = m3.Manifold.batch_hull([m3.Manifold.sphere(FREE_R, 96).translate(tuple(e)), m3.Manifold.sphere(FREE_R, 96).translate(tuple(-e))]); S['rest_cytosol'] = S['rest_cytosol'] - hole; print('solids', round(time.time() - t0), flush=True)
    for w in W:
        D = {}
        def one(l): at = w + next((b for k, b in BACK.items() if k in l), 0); R = S[l].trim_by_plane((0., 1., 0.), float(at)); R = big(R, .06) if l.startswith('rest_m') or l.startswith('rest_c') else R; return l, back(R, [(1, at, -1), (2, LEDGE, 1)])
        for l, r in ThreadPool(3).map(one, L): put(D, l, r); depth(D, l, [(1, w, -1), (2, LEDGE, 1)])
        P, J = lattice(1, w + .02, w + .27, [(-16.5, 16.5), (-12, LEDGE - .03)]); m = neuron(P) < -.1; P, J = P[m], J[m]; m = ntw(P) < -(WALL + .022); P, J = P[m], J[m]; m = (er0(P) + rough(P, .10, .7, 51) > .03) & (free(P) < -.02); m[m] = mt_far(P[m]) > .02; D['wall_a.i'], D['wall_b.i'] = dress(P[m], J[m])
        write(f'{C_}/y_{round(w * 1000):+06d}', D); print('y', w, len(D['rest_membrane.t']), len(D['wall_b.i']), round(time.time() - t0), flush=True)
if what == 'inst':
    r = np.random.default_rng(77)
    def up(N): z = np.array([0, 0, 1.]); c = np.cross(np.tile(z, (len(N), 1)), N); s = np.linalg.norm(c, axis=1, keepdims=True); a = np.arctan2(s[:, 0], N @ z); c = np.where(s > 1e-9, c / np.maximum(s, 1e-9), [1, 0, 0]); return Ro.from_rotvec(c * a[:, None]) * Ro.from_rotvec(np.c_[np.zeros((len(N), 2)), r.uniform(0, 6.283, len(N))])
    def save(f, P, Q, S=1.): a = np.c_[P, Q.as_quat(), np.ones(len(P)) * S].astype('f4'); np.save(f'{I_}/{f}.npy', a); print(f, len(a), flush=True)
    for f in ('ampa_receptors', 'bridges', 'calcium_channels', 'actin'): np.save(f'{I_}/{f}.npy', np.load(f'{SP}/inst/{f}.npy'))
    q = np.load(f'{SP}/inst/vesicles.npy'); m = (ft(q[:, :3].astype(float)) < -(WALL + .205 * q[:, 7])) ; print('vesicles kept', m.sum(), 'of', len(q), q[:8, :3].round(3).tolist()); np.save(f'{I_}/vesicles.npy', q[m])
    vG = load('glia_membrane')[0][:120000]; TG = cKDTree(vG); rad = lambda P: np.hypot(P[:, 0] - hc[0], P[:, 1] - hc[1])
    for f, l in (('transporters', 'hero_membrane'), ('transporters_rest', 'rest_membrane')):
        v, t, n = load(l); a = (v[t].mean(1) + 0); t = t[(n[t].mean(1) * np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])).sum(1) > 0]; c = v[t].mean(1); g = neuron(c); k = np.abs(g) < .03; t, c = t[k], c[k]; ar = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2
        syn = (rad(c) < 2.35) & (c[:, 2] > z0 - 1.6); w = np.where(syn, 0, np.where(TG.query(c)[0] < .42, 6, 2.4)) if f == 'transporters' else np.full(len(c), 1.5); w = w * ar; k = r.choice(len(t), int(w.sum() * 2.2), p=w / w.sum()); b = r.random((len(k), 2)); m = b.sum(1) > 1; b[m] = 1 - b[m]; T_ = t[k]; P = v[T_[:, 0]] + b[:, :1] * (v[T_[:, 1]] - v[T_[:, 0]]) + b[:, 1:] * (v[T_[:, 2]] - v[T_[:, 0]])
        K = cKDTree(P); live = np.ones(len(P), bool)
        for i, j in K.query_pairs(.115): live[j] &= not live[i]
        P = snap(neuron, P[live][:int(w.sum())], 3, .1); save(f, P, up(unit(grad(neuron, P))))
if what == 'near':
    """what stands at the cut face x = -0.10 near the gap: main shapes with a hole for the fine ones of fusion.py, and a deeper crowd round the vesicle"""
    sys.argv = ['x', 'none']; import fusion as fu; PX = -.10; D = {}; lo, hi = fu.NB[0].copy(), fu.NB[1].copy(); hi[0] = 9
    for l in ('hero_membrane', 'axon_membrane'): R = solid_of(*load(l)).trim_by_plane((-1., 0., 0.), -PX); r = back(big(R, .06) - box(lo, hi), [(0, PX, 1), (2, LEDGE, -1)]); put(D, l, r); depth(D, l, [(0, PX, 1)]); print(l, len(r[1]), flush=True)
    ves = vesicles(); VT = cKDTree(ves[:, :3]); L = []
    for a, e, bx in ((PX - .27, PX - .02, [(-9, 8.5), (LEDGE, z0 + 6.5)]),):
        P, J = lattice(0, a, e, bx); m = np.minimum(hero(P), fibre(P)) < -.1; P, J = P[m], J[m]; m = np.minimum(nt(P), ft(P)) < -(WALL + .022); P, J = P[m], J[m]; m = (er0(P) + rough(P, .10, .7, 51) > .03) & (mt_(P) > .03) & (psd(P) > .02) & (zone(P) > .02) & (VT.query(P)[0] > .225); L.append((P[m], J[m]))
    P, J = np.vstack([x[0] for x in L]), np.vstack([x[1] for x in L]); D['slab_a.i'], D['slab_b.i'] = dress(P, J); np.savez(f'{H}/fuse/near.npz', **D); print('crowd', len(P), round(time.time() - t0))
