"""place.py [part ...]: puts every molecule of the gap in its place (film frame, 1 unit = 100 nm). Parts: proteins lipids core crowd ions rest. Out: tmp/<part>.npz and tmp/bodies.pkl"""
import sys, os, json, pickle, numpy as np; sys.path[:0] = ['/root/work/insideyou/film', '/root/work/insideyou/film/membrane', '/root/work/insideyou/spine/pylib']
import path; from surf import *; from scipy.spatial import cKDTree; from scipy.spatial.transform import Rotation as Ro
M, SP = '/root/work/insideyou/membrane/tmp/mol', '/root/work/insideyou/spine/tmp'; MID, HALF, PX = .031, .0203, -.10     # depth of the middle of the lipid layers under the outer face; half distance of the phosphates; cut plane
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def up(N, spin):
    z = np.array([0, 0, 1.]); c = np.cross(np.tile(z, (len(N), 1)), N); s = np.linalg.norm(c, axis=1, keepdims=True); a = np.arctan2(s[:, 0], N @ z); c = np.where(s > 1e-9, c / np.maximum(s, 1e-9), [1, 0, 0]); return Ro.from_rotvec(c * a[:, None]) * Ro.from_rotvec(np.c_[np.zeros((len(N), 2)), spin])
def hero_frame():
    """origin and turn of the receptor: on the real face of the spine at x, y of path.RECEPTOR, upright on the membrane, axis inside the cut plane"""
    N = Surf('neuron'); p = N.to(np.array([[path.RECEPTOR[0], path.RECEPTOR[1], 16.41]]), 0, 6)[0]; n = N.n(p[None])[0]; a = -np.arctan2(n[1], n[2]); z = np.linspace(-.1, .1, 4001); q = np.c_[np.full(4001, PX), np.full(4001, path.RECEPTOR[1]), p[2] + z]; p = q[np.argmin(np.abs(N.d(q)))]; return p, a
def proteins():
    N, F = Surf('neuron'), Surf('fibre'); r = np.random.default_rng(5); p, a = hero_frame(); out = {}; Q = Ro.from_euler('x', a); d = np.load(f'{T}/receptor.npz'); o = p - Q.apply([0, 0, MID]); print('receptor stands at', p.round(4), 'lean', np.degrees(a).round(1)); atoms = [Q.apply(d['xo'] * .001) + o]; own = [0]
    out['hero'] = np.r_[o, Q.as_quat(), 1.][None]
    def put(name, P, S, spin, ref, scale=.001): P = np.array(P, float).reshape(-1, 3); w = P[:, 0] > LO[0] + .08; P[w] = S.to(P[w], 0, 5); n = S.n(P); n = np.where(w[:, None], n, S.n(np.c_[np.maximum(P[:, 0], LO[0] + .1), P[:, 1:]])); q = up(n, np.asarray(spin, float)); c = P - n * MID; out[name] = np.vstack([out.get(name, np.zeros((0, 8))), np.c_[c, q.as_quat(), np.ones(len(P))]]); atoms.extend([x.apply(ref * scale) + y for x, y in zip(q, c)]); own.extend([name] * len(P))
    A = np.load(f'{M}/ampar_closed_atoms.npy').astype(float)[::3]; G = np.load(f'{SP}/mol/glud2_fine.npz')['v'].astype(float)[::2]; C = np.load(f'{M}/cav21_atoms.npy').astype(float)[::3]
    a_ = np.load(f'{SP}/inst/ampa_receptors.npy').astype(float); m = (a_[:, 0] < -.16) & (a_[:, 0] > -2.6); e = lambda q: Ro.from_quat(q[:, 3:7]).as_euler('zyx')[:, 0]; put('ampar', a_[m][:, :3], N, e(a_[m]), A)
    b = np.load(f'{SP}/inst/bridges.npy').astype(float); m = (b[:, 0] < -.14) & (b[:, 0] > -2.6); B = b[m][:, :3]; extra = np.array([[-.27, -1.30, 16.3], [-.21, -.80, 16.45], [-.40, -1.02, 16.4], [-.52, -1.42, 16.3], [-.60, -.84, 16.4], [-.30, -.18, 16.5]]); put('glud2', B, N, e(b[m]), G, 1.); put('glud2', extra, N, r.uniform(0, 6.28, len(extra)), G, 1.)
    put('cav21_cut', [[-.098, -.90, 16.68]], F, [1.1], C); c = np.load(f'{SP}/inst/calcium_channels.npy').astype(float); m = c[:, 0] < -.2; put('cav21', c[m][:, :3], F, e(c[m]), C)
    tr = [cKDTree(x) for x in atoms]
    for i in range(len(atoms)):
        for j in range(i):
            k = (tr[j].query(atoms[i])[0] < .003).sum()
            if k: print('touch', own[i], own[j], int(k), 'at', atoms[i].mean(0).round(2), atoms[j].mean(0).round(2))
    for i, x in enumerate(atoms):
        if own[i] == 'glud2': g = F.d(x); print('bridge', x.mean(0).round(2), 'reaches into the ending by', (g.min() * -1).round(3)) if g.min() < -.005 else None
    np.savez(f'{T}/proteins.npz', **out); np.save(f'{T}/atoms.npy', np.vstack(atoms).astype('f4')); print({k: len(v) for k, v in out.items()}, len(np.vstack(atoms)))
def free_pore(P):
    """no lipid stands in the channel of the receptor"""
    p, a = hero_frame(); q = Ro.from_euler('x', a).inv().apply(P - p) + (0, 0, MID); k = np.hypot(q[:, 0], q[:, 1]) > np.where(np.abs(q[:, 1]) < .012, .024, .015); return P[k | (np.abs(q[:, 2]) > .05)]
AREA = dict(on=.440, oi=.470, fn=.440, fi=.470)
def region(k, P): return ((P[:, 1] > -2.25) & (P[:, 1] < 2.75) & (P[:, 2] > np.where(P[:, 1] < 0, 15.5, 14.2))) if k == 'neuron' else ((P[:, 1] > -2.2) & (P[:, 1] < 3.3) & (P[:, 2] < 17.3) & (P[:, 2] > 15.0) & (np.abs(Sn.d(P) - .24) < .5))
def leaf(a):
    """one layer of lipids as a disordered liquid on the real surface: positions of the phosphates and the direction of the heads"""
    name, k, depth, side, xb, seed = a; from skimage import measure; global Sn; Sn = Surf('neuron'); S = Surf(k); q = np.random.default_rng(seed); h = .02; lo, hi = np.array([xb - .03, -2.35, 13.95]), np.array([-.055, 3.45, 17.3]); n = np.ceil((hi - lo) / h).astype(int); G = np.stack(np.meshgrid(*[lo[j] + np.arange(n[j]) * h for j in range(3)], indexing='ij'), -1); V = S.d(G.reshape(-1, 3)).reshape(n) + depth
    v, f, _, _ = measure.marching_cubes(V, 0, spacing=(h,) * 3); v += lo; f = f[region(k, v[f].mean(1))]; ar = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2; L = np.sqrt(AREA[name]) / 100; m = int(ar.sum() * 1e4 / AREA[name] * .965); i = q.choice(len(f), m, p=ar / ar.sum()); w = q.random((m, 2)); x = w.sum(1) > 1; w[x] = 1 - w[x]; P = v[f[i, 0]] + w[:, :1] * (v[f[i, 1]] - v[f[i, 0]]) + w[:, 1:] * (v[f[i, 2]] - v[f[i, 0]])
    A = np.load(f'{T}/atoms.npy').astype(float); dep = -S.d(A); near = np.abs(dep - depth) < .016; A = A[near]; tr = cKDTree(A); P = S.to(P, -depth, 3); RAD = .0043
    for it in range(70):
        t = cKDTree(P); pr = t.query_pairs(L * 1.12, output_type='ndarray'); d = P[pr[:, 0]] - P[pr[:, 1]]; l = np.maximum(np.linalg.norm(d, axis=1), 1e-5); g = d / l[:, None] * np.clip(L * 1.12 - l, 0, L)[:, None] * .28; np.add.at(P, pr[:, 0], g); np.add.at(P, pr[:, 1], -g)
        if it % 2 == 0: dd, ii = tr.query(P, distance_upper_bound=.012); b = np.where(np.isfinite(dd) & (dd < RAD + .001))[0]; P[b] += unit(P[b] - A[ii[b]]) * np.clip(RAD + .0014 - dd[b], 0, .004)[:, None]
        if it < 45: P += q.normal(0, .00035, P.shape)
        P = S.to(P, -depth, 1)
    P = S.to(P, -depth, 2); ok = (tr.query(P)[0] > RAD - .0008) & (P[:, 0] < PX - .0012) & (P[:, 0] > xb); P = P[ok]; P = free_pore(P); t = cKDTree(P); bad = set()
    for i, j in sorted(t.query_pairs(L * .62)): bad.add(j) if i not in bad else None
    P = np.delete(P, sorted(bad), axis=0); e = cKDTree(P).query(P, 2)[0][:, 1]; print(name, 'lipids', len(P), 'nearest neighbour nm', (e.min() * 100).round(3), (e.mean() * 100).round(3), flush=True); return name, P, S.n(P) * side
def lipids():
    from multiprocessing import get_context; J = [('on', 'neuron', MID - HALF, 1, -.70, 1), ('oi', 'neuron', MID + HALF, -1, -.165, 2), ('fn', 'fibre', MID - HALF, 1, -.70, 3), ('fi', 'fibre', MID + HALF, -1, -.165, 4)]; out = {}
    with get_context('fork').Pool(4) as p: R = p.map(leaf, J)
    At = cKDTree(np.load(f'{T}/atoms.npy'))
    for name, P, N in R:
        q = np.random.default_rng(len(P)); outer = name[1] == 'n'; n = len(P); mix = dict(pc=.45, sm=.25, pe=.255, gm1=.045) if outer else dict(pe=.42, ps=.25, pc=.22, pip=.11); kinds = ['pc', 'pe', 'ps', 'sm', 'pip', 'gm1', 'chol']; k = np.array([kinds.index(x) for x in mix])[np.searchsorted(np.cumsum(list(mix.values())), q.random(n) * .9999)]; k[q.random(n) < .40] = 6
        P = P + N * q.normal(0, .0010, n)[:, None] - N * (.0042 * (k == 6))[:, None]; Q = up(N, q.uniform(0, 6.283, n)) * Ro.from_rotvec(np.c_[q.normal(0, .12, (n, 2)), np.zeros(n)]); s = np.clip(q.normal(1, .035, n), .9, 1.08); tail = np.where(k == 6, -1, q.choice(15, n))
        o = np.argsort(k * 100 + tail, kind='stable'); out[name] = np.c_[P, Q.as_quat(), s][o]; out[name + '_k'] = k[o]; out[name + '_t'] = tail[o]; out[name + '_n'] = N[o]; out[name + '_c'] = np.clip((At.query(P[o])[0] - .004) / .016, 0, 1)
    np.savez(f'{T}/lipids.npz', **out)
def core():
    """the mass of the tails behind the first rows of lipids, and the smooth membranes far behind"""
    from skimage import measure; global Sn; Sn = Surf('neuron'); out = {}
    for name, k in (('on', 'neuron'), ('fn', 'fibre')):
        S = Surf(k); h = np.array([.014, .011, .011]); lo, hi = np.array([-.76, -2.35, 14.1]), np.array([-.115, 3.4, 17.2]); n = np.ceil((hi - lo) / h).astype(int); G = np.stack(np.meshgrid(*[lo[j] + np.arange(n[j]) * h[j] for j in range(3)], indexing='ij'), -1).reshape(-1, 3); V = np.maximum(np.abs(S.d(G) + MID) - .0150, G[:, 0] + .134); V = np.where(region(k, G), V, .02).reshape(n); v, f, _, _ = measure.marching_cubes(V.astype('f4'), 0, spacing=tuple(h)); out[name + '_v'] = (v + lo).astype('f4'); out[name + '_t'] = f[:, ::-1].astype('i4'); print('core', name, len(f), flush=True)
    for name, k in (('neuron_membrane', 'neuron'), ('axon_membrane', 'fibre')):
        d = np.load(f'{SP}/cut/{name}.npz'); v, t = d['v'], d['t']; c = v[t].mean(1); S = Surf(k); box = (c[:, 0] > LO[0]) & (c > LO).all(1) & (c < HI).all(1); inside = np.zeros(len(t), bool); q = c[box].astype(float); inside[box] = region(k, q) & (np.abs(S.d(q) + .0375) < .05) & (q[:, 0] > -.66); t = t[~inside]; u, i = np.unique(t, return_inverse=True); out[name + '_v'], out[name + '_n'], out[name + '_t'] = v[u], d['n'][u], i.reshape(-1, 3).astype('i4'); print(name, 'faces kept', len(t), 'of', len(inside), flush=True)
    np.savez(f'{T}/core.npz', **out)
def rest():
    """bodies of the cytosol further back, and what lies far from the gap"""
    import manifold3d as m3; out = {}
    for name in ('neuron_cytosol', 'axon_cytosol'):
        d = np.load(f'{SP}/web/{name}.npz'); v, t, nn = d['v'].astype(float), d['t'].astype(int), d['n'].astype(float); _, a, b = np.unique(np.round(v, 5), axis=0, return_index=True, return_inverse=True); to = a[b.reshape(-1)]; fr = np.where(to != np.arange(len(v)))[0]; w = to[t]; t = t[(w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])]
        R = m3.Manifold(m3.Mesh(vert_properties=np.c_[v, nn].astype(np.float32), tri_verts=t.astype(np.uint32), merge_from_vert=fr.astype(np.uint32), merge_to_vert=to[fr].astype(np.uint32))).trim_by_plane((-1, 0, 0), .46).to_mesh(); V = np.array(R.vert_properties, float); F = np.array(R.tri_verts).astype(int); x, nn = V[:, :3], V[:, 3:6]; cap = (np.abs(x[F][:, :, 0] + .46) < 1e-4).all(1); u, i = np.unique(F[cap], return_inverse=True)
        out[name + '_v'] = np.vstack([x, x[u]]).astype('f4'); out[name + '_n'] = np.vstack([nn, np.tile([1., 0, 0], (len(u), 1))]).astype('f4'); out[name + '_t'] = np.vstack([F[~cap], i.reshape(-1, 3) + len(x)]).astype('i4'); print(name, len(F), cap.sum())
    np.savez(f'{T}/rest.npz', **out); N, F = Surf('neuron'), Surf('fibre'); keep = {}; q = np.load(f'{T}/crowd.npz'); C = cKDTree(np.vstack([q[k][:, :3] for k in q.files])); D = Surf('psd')
    for f in ('slab_a', 'slab_b', 'actin'):
        a = np.load(f'{SP}/{"inst" if f[0] == "s" else "cut"}/{f}.npy').astype(float); a = a[(a[:, 2] > 12) & (np.abs(a[:, 1]) < 5) & (a[:, 0] > -1.6)]; p = a[:, :3]; box = (p > LO + .1).all(1) & (p < HI - .1).all(1); ok = np.ones(len(a), bool); dn, df, dp = N.d(p[box]), F.d(p[box]), D.d(p[box]); r = .05 if f != 'slab_b' else .03; far = C.query(p[box])[0] > .055 + r * .4
        ok[box] = far & ((dn < -(.062 + r)) | (df < -(.062 + r))) & ~((dn > -.40) & (dp < .07) & (dn < 0)); keep[f] = np.where(ok)[0].tolist(); print(f, len(a), 'kept', len(keep[f]))
    json.dump(keep, open(f'{T}/slab.json', 'w'))
def pairs():
    """neighbours inside each layer, so that no two lipids run into each other while they move"""
    L = np.load(f'{T}/lipids.npz'); out = {}
    for k in ('on', 'oi', 'fn', 'fi'): P = L[k][:, :3].astype(float) + L[k + '_n'] * (.0042 * (L[k + '_k'] == 6))[:, None]; q = cKDTree(P).query_pairs(.0105, output_type='ndarray'); out[k] = q[(P[q[:, 0], 0] > -.42)].astype('i4'); print(k, 'pairs', len(out[k]))
    np.savez(f'{T}/pairs.npz', **out)
def small():
    """the messenger: glutamate from the entry 5WEO, drawn about 1.6 times too large (SIMPLIFIED), as one smooth body"""
    from skimage import measure; X = np.load(f'{T}/receptor.npz')['lig'][2].astype(float); X = X - X.mean(0); u, s, vt = np.linalg.svd(X); X = X @ vt.T * 1.42; h = .5; lo = X.min(0) - 7; n = np.ceil((X.max(0) + 7 - lo) / h).astype(int); G = np.stack(np.meshgrid(*[lo[j] + np.arange(n[j]) * h for j in range(3)], indexing='ij'), -1).reshape(-1, 3); d = np.linalg.norm(G[:, None] - X[None], axis=2) - 2.35; k = .55; m = d.min(1); f = m - k * np.log(np.exp(-(d - m[:, None]) / k).sum(1))
    v, t, _, _ = measure.marching_cubes(f.reshape(n), 0, spacing=(h,) * 3); v += lo; print('messenger size nm', np.ptp(v, axis=0) / 10, len(t)); np.savez(f'{T}/messenger.npz', v=(v * .001).astype('f4'), t=t[:, ::-1].astype('i4'))
if __name__ == '__main__':
    for w in sys.argv[1:] or ['proteins', 'lipids', 'core']: globals()[w]()
