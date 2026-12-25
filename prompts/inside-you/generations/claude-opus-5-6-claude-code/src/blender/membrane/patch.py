"""The membrane patch, 60 x 60 nm: places proteins, sugar chains, both lipid layers and the net below. All lengths here in nm, files in units of 100 nm.
Writes tmp/inst/<file>.npy (x y z qx qy qz qw scale) and the two closed layers tmp/web/outer_leaflet.npz, inner_leaflet.npz"""
import sys, os, json, numpy as np
sys.path.insert(0, '/root/work/insideyou/spine'); sys.argv = ['x', 'web', 'none']
from cellmesh import *; import manifold3d as m3
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Ro
T = '/root/work/insideyou/membrane/tmp'; [os.makedirs(f'{T}/{d}', exist_ok=True) for d in ('inst', 'web')]; r = np.random.default_rng(60); H = 30.0; HALF = 4.06 / 2
def rise(x, y):
    """Height of the middle of the membrane: a gentle bend and slow waves."""
    P = np.c_[x, y, np.zeros(len(x))]; return -.0022 * (x * x + .6 * y * y) + 1.0 + rough(P, 2.6, 34, 5) + rough(P, .9, 13, 6)
def frame(x, y):
    e = .3; n = np.c_[-(rise(x + e, y) - rise(x - e, y)) / (2 * e), -(rise(x, y + e) - rise(x, y - e)) / (2 * e), np.ones(len(x))]; return np.c_[x, y, rise(x, y)], unit(n)
def up(N, spin): z = np.array([0, 0, 1.]); c = np.cross(np.tile(z, (len(N), 1)), N); s = np.linalg.norm(c, axis=1, keepdims=True); a = np.arctan2(s[:, 0], N @ z); c = np.where(s > 1e-9, c / np.maximum(s, 1e-9), [1, 0, 0]); return Ro.from_rotvec(c * a[:, None]) * Ro.from_rotvec(np.c_[np.zeros((len(N), 2)), spin])
def write(name, P, Q, S=1.0): a = np.c_[P / 100, Q.as_quat(), np.ones(len(P)) * S].astype(np.float32); np.save(f'{T}/inst/{name}.npy', a); print(name, len(a), flush=True)
# ---------- proteins: name, x, y, turn, tilt in degrees ----------
PLACE = [('bk_open', -14.5, -10.5, 45, 0), ('cav21', 9.5, 12.0, 205, 2), ('nav16', -14.6, 13.5, 110, 2), ('ampar_open', 15.5, -9.0, 60, 4), ('pump_na', 1.0, -3.0, 40, 3), ('pump_k', -24.5, 3.0, 160, 3), ('pump_na', 25.0, 5.5, 280, 3),
         ('eaat', 1.0, -20.5, 0, 2), ('eaat', 23.5, 22.5, 50, 2), ('gabaa', -23.5, 23.5, 0, 2), ('mglur1', 25.0, -23.5, 100, 4), ('pump_k', -2.5, 25.0, 330, 3), ('eaat', -25.0, -24.5, 20, 2), ('gabaa', -11.0, -25.5, 30, 3), ('pump_na', 12.8, -22.5, 190, 3), ('pump_k', -2.0, 11.0, 75, 3)]
EXTRA = ['pmca'] * 4 + ['eaat'] * 2 + ['pump_na', 'gabaa', 'pmca', 'eaat', 'pump_k']       # as many as find room
def edge(x, y): return (np.abs(x) ** 8 + np.abs(y) ** 8) ** .125 - 28.6 - rough(np.c_[x, y, np.zeros(len(x))], 3.2, 9, 15) - rough(np.c_[x, y, np.zeros(len(x))], 1.2, 3.5, 16)      # uneven outline of the patch
solidP, sugar, group = [], [], {}
def spots():
    yield from PLACE
    for n in EXTRA:
        A = np.load(f'{T}/mol/{n}_atoms.npy')[::6] / 10
        for _ in range(500):
            x, y, turn = r.uniform(-26, 26), r.uniform(-26, 26), r.uniform(0, 360); p, N = frame(np.array([x]), np.array([y])); B = (up(N, np.radians([turn])))[0].apply(A) + p[0]
            if edge(B[:, 0], B[:, 1]).max() < -.5 and cKDTree(np.vstack(solidP)[::3]).query(B)[0].min() > .95: yield n, x, y, turn, 0; break
for n, x, y, turn, tilt in spots():
    p, N = frame(np.array([x]), np.array([y])); q = up(N, np.radians([turn])) * Ro.from_euler('x', [tilt], degrees=True); A = np.load(f'{T}/mol/{n}_atoms.npy') / 10; solidP.append(q[0].apply(A) + p[0]); group.setdefault(n, []).append((p[0], q[0].as_quat()))
    s = f'{T}/mol/{n}_sugar.npy'; S = np.load(s).reshape(-1, 3) / 10 if os.path.exists(s) else np.zeros((0, 3))
    if n in ('ampar_open', 'mglur1', 'eaat') and len(S) == 0:                                    # entries without sugars: put them on the outer domain where the surface points out
        q_ = np.random.default_rng(int(abs(x) * 7)); up_ = A[(A[:, 2] > (2.4 if n == 'eaat' else 5.5))]; c = up_.mean(0); d = np.linalg.norm((up_ - c) * (1, 1, .4), axis=1); k = up_[np.argsort(-d)[:max(60, len(up_) // 12)]]; S = k[q_.choice(len(k), 8 if n != 'eaat' else 3, replace=False)]
    if len(S):
        keep = [];  c = A[A[:, 2] > 2].mean(0)
        for v in S:
            if v[2] > 2.4 and all(np.linalg.norm(v - w) > 1.1 for w in keep): keep.append(v)
        for v in keep: d = v - c; d = d / np.linalg.norm(d) + (0, 0, .45); sugar.append((q[0].apply(v) + p[0], q[0].apply(d / np.linalg.norm(d))))
for n, L in group.items(): write(n, np.array([a for a, _ in L]), Ro.from_quat(np.array([b for _, b in L])))
AT = np.vstack(solidP); tree = cKDTree(AT); own = [cKDTree(a) for a in solidP]
bump = [(i, j, int((own[j].query(solidP[i])[0] < .25).sum())) for i in range(len(solidP)) for j in range(i)]; print('atoms of one protein inside another', sum(b[2] for b in bump), [b for b in bump if b[2]])
sp, sd = np.array([s[0] for s in sugar]), unit(np.array([s[1] for s in sugar])); tip = tree.query(sp + sd * 1.5)[0] > .45; sp, sd = sp[tip], sd[tip]; k = np.arange(len(sp)) % 3
for i in range(3): write(f'glycan_{i + 1}', sp[k == i], up(sd[k == i], r.uniform(0, 6.28, (k == i).sum())))
# ---------- lipids ----------
def layer(side, area, seed):
    """Disordered points, one for each lipid, pushed apart like a liquid; none inside a protein."""
    q = np.random.default_rng(seed); n = int((2 * H + 4) ** 2 / area * .955); X = q.uniform(-H - 2, H + 2, (n, 2)); L = np.sqrt(area)
    def z(X, d): p, N = frame(X[:, 0], X[:, 1]); return p + N * side * d, N
    lev = (HALF, HALF - .9, HALF - 1.6); rad = (.42, .40, .34)
    for it in range(90):
        t = cKDTree(X); pr = t.query_pairs(L * 1.12, output_type='ndarray'); d = X[pr[:, 0]] - X[pr[:, 1]]; l = np.maximum(np.linalg.norm(d, axis=1), 1e-3); f = (d / l[:, None]) * np.clip(L * 1.12 - l, 0, L)[:, None] * .28
        np.add.at(X, pr[:, 0], f); np.add.at(X, pr[:, 1], -f)
        if it % 3 == 0:                                                     # pushed out of the proteins
            for lv, ra in zip(lev, rad):
                P, _ = z(X, lv); dd, ii = tree.query(P); m = dd < ra; w = X[m] - AT[ii[m], :2]; wl = np.maximum(np.linalg.norm(w, axis=1), .05); X[m] += w / wl[:, None] * np.clip(ra - dd[m] + .08, 0, .5)[:, None]
        if it < 60: X += q.normal(0, .035, X.shape)
    ok = np.ones(len(X), bool)
    for lv, ra in zip(lev, rad): P, _ = z(X, lv); ok &= tree.query(P)[0] > ra - .09
    X = X[ok & (edge(X[:, 0], X[:, 1]) < 0)]; t = cKDTree(X); bad = set()
    for i, j in sorted(t.query_pairs(L * .60)): bad.add(j) if i not in bad else None
    X = X[[i for i in range(len(X)) if i not in bad]]; 
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e = cKDTree(X).query_pairs(1.15, output_type='ndarray'); l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(X),) * 2), directed=False)[1]; sea = l == np.bincount(l).argmax(); print('lipids shut inside a channel, removed', int((~sea).sum())); X = X[sea]
    P, N = z(X, HALF); return X, P, N
heads, tails = {}, {}; counts = {}
for side, area, seed, mix in ((1, .460, 1, dict(pc=.45, sm=.25, pe=.20, gm1=.10)), (-1, .485, 2, dict(pe=.42, ps=.25, pc=.22, pip=.11))):
    X, P, N = layer(side, area, seed); n = len(P); q = np.random.default_rng(seed + 9); chol = q.random(n) < .445 * (1.02 if side > 0 else .98)
    patch_ = rough(np.c_[X, np.full(n, 3. * side)], 1, 7, 12); name = np.array(list(mix), dtype=object)[np.searchsorted(np.cumsum(list(mix.values())), q.random(n) * .9999)]
    if side > 0: name[(patch_ > .26) & (q.random(n) < .5)] = 'gm1'          # sugar lipids gather in small patches
    name[chol] = 'chol'; P = P + N * side * q.normal(0, .11, n)[:, None] - N * side * (.42 * chol)[:, None]; tilt = Ro.from_rotvec(np.c_[q.normal(0, .13, (n, 2)), np.zeros(n)]); Q = up(N * side, q.uniform(0, 6.283, n)) * tilt
    s = np.clip(q.normal(1, .035, n), .9, 1.08)
    for k in sorted(set(name)): m = name == k; (heads if k != 'chol' else heads).setdefault(k, []).append((P[m], Q[m].as_quat(), s[m])); counts[f'{"outer" if side > 0 else "inner"} {k}'] = int(m.sum())
    k = q.integers(1, 6, n) if side < 0 else q.choice([1, 2, 3, 4, 5], n, p=[.32, .28, .15, .20, .05])
    for i in range(1, 6): m = (k == i) & ~chol; tails.setdefault(i, []).append((P[m], Q[m].as_quat(), s[m]))
    print('layer', side, 'lipids', n, 'area for each nm2', round(float((edge(*r.uniform(-34, 34, (2, 200000))) < 0).mean()) * 68 ** 2 / n, 3)); np.save(f'{T}/inst/_points_{"out" if side > 0 else "in"}.npy', np.c_[P, N])
J = lambda L, i: np.concatenate([a[i] for a in L])
for k, L in heads.items(): write('cholesterol' if k == 'chol' else f'head_{k}', J(L, 0), Ro.from_quat(J(L, 1)), J(L, 2))
for k, L in tails.items(): write(f'tail_{k}', J(L, 0), Ro.from_quat(J(L, 1)), J(L, 2))
json.dump(counts, open(f'{T}/counts.json', 'w'), indent=1); print(counts)
# ---------- net below: spectrin pairs and one actin filament ----------
def strand(a, b, bow, ph):
    """Two spectrin threads wound round each other: positions and turns of pieces of three repeats (15 nm)."""
    a, b, bow = map(lambda v: np.array(v, float), (a, b, bow)); L = np.linalg.norm(b - a); n = int(np.ceil(L / 14.6)); out = []; c = lambda t: a + (b - a) * t + bow * np.sin(np.pi * t); d0 = unit((b - a)[None])[0]; e = unit(np.cross(d0, [0, 0, 1.])[None])[0]; g = np.cross(d0, e)
    w = lambda t, s: c(t) + 1.25 * (e * np.cos(ph + 9.0 * t * L / 60 + s * np.pi) + g * np.sin(ph + 9.0 * t * L / 60 + s * np.pi))
    for s in (0, 1):
        for i in range(n): u, v = w(i / n, s), w((i + 1) / n, s); out.append(((u + v) / 2, unit((v - u)[None])[0]))
    return out
Z = -14.5; hub = np.array([-1.5, -2., -14.0]); ax = unit(np.array([[.90, .42, .06]]))[0]; S = []
for a, b, bow, ph in [(hub + ax * 13 + (0, 0, -.5), (31, 21, -12.5), (0, 2.0, -1.5), 0), (hub + ax * 9 + (0, -4.0, .5), (31, -17, -13.5), (0, -1.5, 1), 1), (hub - ax * 12 + (0, 4.2, 0), (-31, 13.5, -14.5), (0, 1.5, -1), 2), (hub - ax * 13 + (0, -4.0, -.5), (-31, -23, -13.5), (0, -2, 1), 3), (hub + ax * 2 + (-1, 5.6, 0), (6, 31, -13), (-2.0, 0, -1), 4), (hub + (3, -5.4, .3), (0, -31, -14), (2.2, 0, 1), 5)]: S += strand(a, b, bow, ph)
p, d = np.array([s[0] for s in S]), np.array([s[1] for s in S]); low = min(a[:, 2].min() for a in solidP); print('deepest protein nm', round(low, 1)); t = tree.query(p)[0]; print('net to protein, smallest gap nm', round(t.min(), 2))
inside_ = np.linalg.norm(p[:, :2], axis=1) < 40
write('spectrin', p, up(d, r.uniform(0, 6.28, len(p)))); write('actin', hub[None], up(ax[None], np.zeros(1)))
# ---------- proteins of the cytosol under the membrane, at real crowding (about 2600 in a cube of 100 nm) ----------
W = r.uniform((-30, -30, -23), (30, 30, 0), (6000, 3)); W = W[(edge(W[:, 0], W[:, 1]) < -1)]; W = W[W[:, 2] < rise(W[:, 0], W[:, 1]) - HALF - 2.9]; sk = np.vstack([(up(d, np.zeros(len(d)))[i].apply(np.load(f'{T}/mol/spectrin_atoms.npy')[::5] / 10) + p[i]) for i in range(len(p))] + [up(ax[None], np.zeros(1))[0].apply(np.load(f'{T}/mol/actin_atoms.npy')[::20] / 10) + hub])
g_ = np.minimum(tree.query(W)[0], cKDTree(sk).query(W)[0]); W, g_ = W[g_ > 2.3], g_[g_ > 2.3]; big, small = [], []
for w, g__ in zip(W, g_):
    if g__ > 4.9 and len(big) < 34 and all(np.linalg.norm(w - b) > 8.2 for b in big): big.append(w)
for w in W:
    if len(small) < 190 and all(np.linalg.norm(w - b) > 6.4 for b in big) and all(np.linalg.norm(w - b) > 3.9 for b in small): small.append(w)
write('cytosol_large', np.array(big), Ro.random(len(big), random_state=1)); write('cytosol_small', np.array(small), Ro.random(len(small), random_state=2))
# ---------- the two layers as closed bodies for cut faces ----------
g = np.linspace(-H - 3.5, H + 3.5, 110); GX, GY = np.meshgrid(g, g, indexing='ij'); p, N = frame(GX.ravel(), GY.ravel()); n = len(g); i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing='ij'); a = (i * n + j).ravel(); top = np.vstack([np.c_[a, a + n, a + n + 1], np.c_[a, a + n + 1, a + 1]]); M = n * n
def slab(d1, d2):
    V = np.vstack([p + N * d1, p + N * d2]); e = np.r_[np.arange(n) * n, (n - 1) * n + np.arange(1, n), np.arange(n - 2, -1, -1) * n + n - 1, np.arange(n - 2, 0, -1)]; f = np.roll(e, -1)
    return V, np.vstack([top, top[:, ::-1] + M, np.c_[f, e, e + M], np.c_[f, e + M, f + M]])
body = []
for name, L in group.items():
    d = np.load(f'{T}/mol/{name}_web.npz')
    for c, q in L: body.append(m3.Manifold(m3.Mesh(vert_properties=(Ro.from_quat(q).apply(d['v'] * 100) + c).astype(np.float32), tri_verts=d['t'].astype(np.uint32))))
tt = np.linspace(0, 2 * np.pi, 361)[:-1]; ring = []
for a in tt:                                                                 # outline as a polygon
    s = np.linspace(20, 44, 400); e = edge(s * np.cos(a), s * np.sin(a)); s = s[np.argmax(e > 0)]; ring.append((s * np.cos(a), s * np.sin(a)))
cookie = m3.CrossSection([np.array(ring)]).extrude(60).translate((0, 0, -30))
for name, d1, d2 in (('outer_leaflet', HALF + .30, .04), ('inner_leaflet', -.04, -HALF - .30)):
    V, F = slab(d1, d2); F = F if vol(V, F) > 0 else F[:, ::-1]; B = m3.Manifold(m3.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32))) ^ cookie; print(name, B.status(), end=' ')
    for b in body: B = B - b
    R = B.simplify(.02).to_mesh(); v, f = np.array(R.vert_properties, float)[:, :3], np.array(R.tri_verts).astype(np.int64); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nn = np.zeros(v.shape); [np.add.at(nn, f[:, c], fn) for c in range(3)]
    np.savez(f'{T}/web/{name}.npz', v=(v / 100).astype(np.float32), t=f.astype(np.int32), n=unit(nn).astype(np.float32)); print(report(name, v, f))
covered = np.mean(tree.query(np.c_[r.uniform(-25, 25, (40000, 2)), np.zeros(40000)] + np.c_[np.zeros((40000, 2)), np.ones(40000)])[0] < .25); print('share of the middle plane taken by proteins', round(float(covered), 3))
