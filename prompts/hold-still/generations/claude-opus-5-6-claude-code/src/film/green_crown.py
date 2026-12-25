"""Hold Still, green: the crown of an old giant. today(): our tree, its foliage where the laser scan of 2022 hit it. made(seed): another old giant, grown from invented points.
Returns dict(wood soup, dead soup, bough points)."""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import green_mesh as G, film
from green_mesh import nrm, turn, Cords, GA, rot_to
try:
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
except ImportError: pass                    # inside Blender: only load() works; the numbers come from: py/bin/python src/green_crown.py
UP = np.array([0, 0, 1.])


def spread(p, d, g):
    """keep points at least d apart"""
    p = p[g.permutation(len(p))]; k = np.unique(np.floor(p / d).astype(int), axis=0, return_index=True)[1]; p = p[np.sort(k)]; t = cKDTree(p); keep = np.ones(len(p), bool)
    for i, q in enumerate(t.query_ball_point(p, d * .82)):
        if keep[i]: q = np.array(q); keep[q[q > i]] = False
    return p[keep]


def skeleton(P, rad, z0, z1, g, zdrop=(4., 9.)):
    """P: ends of the twigs. Finds limbs: every end takes the cheapest way to the stem, long ways together are cheaper than each its own"""
    zs = np.arange(z0, z1, .5); A = np.stack([0 * zs, 0 * zs, zs], 1); n = len(P); Q = np.concatenate([P, A]); t = cKDTree(Q); d, j = t.query(Q, k=14); i = np.repeat(np.arange(len(Q)), 13); j = j[:, 1:].ravel(); d = d[:, 1:].ravel()
    # links to the stem: only from close by, or for the lowest ends far below
    r = np.hypot(P[:, 0], P[:, 1]); near = np.where(r < 7.)[0]; tz = np.clip(P[near, 2] - .35 * r[near] - g.uniform(0, 1.5, len(near)), z0, z1 - .5); ja = n + np.round((tz - z0) / .5).astype(int).clip(0, len(zs) - 1); da = np.linalg.norm(P[near] - Q[ja], axis=1)
    i = np.concatenate([i, near]); j = np.concatenate([j, ja]); d = np.concatenate([d, da * 1.15]); ok = np.isfinite(d) & ~((i >= n) & (j >= n)); i, j, d = i[ok], j[ok], np.maximum(d[ok], .05)
    dz = Q[i, 2] - Q[j, 2]; w = d ** 1.75 * (1 + .25 * np.clip(-np.abs(dz) / d + .2, 0, 1)); W = coo_matrix((w, (i, j)), shape=(len(Q),) * 2).tocsr(); W = W.maximum(W.T)
    m = len(Q); root = m; W = coo_matrix(W); W = coo_matrix((np.concatenate([W.data, np.full(len(zs), 1e-3)]), (np.concatenate([W.row, np.arange(n, m)]), np.concatenate([W.col, np.full(len(zs), root)]))), shape=(m + 1, m + 1)).tocsr()
    dist, par = dijkstra(W, directed=False, indices=root, return_predecessors=True); o = np.argsort(-dist[:n]); load = np.zeros(m + 1); own = np.isfinite(dist[:n]); load[:n][own] = 1
    for k in o:
        if own[k]: load[par[k]] += load[k]
    return Q, par, load, own, n


def limbs(Q, par, load, own, n, rad, g, k=.034, top=1.05):
    """the found ways as round tapering branches; every joint is smoothed and starts on the stem's bark"""
    c = np.where(own)[0]; p = par[c]; S = Q[:n].copy()
    for _ in range(3):                                       # smooth the ways a little: joints move towards the middle of their neighbours
        q = np.where((p < n)[:, None], S[np.minimum(p, n - 1)], Q[np.minimum(p, len(Q) - 1)]); s = np.zeros_like(S); cnt = np.zeros(n); np.add.at(s, p[p < n], S[c[p < n]] * load[c[p < n]][:, None]); np.add.at(cnt, p[p < n], load[c[p < n]]); m = cnt[c] > 0; a = c[m]; S[a] = .5 * S[a] + .25 * q[m] + .25 * s[a] / cnt[a][:, None]
    a = np.where((p < n)[:, None], S[np.minimum(p, n - 1)], Q[np.minimum(p, len(Q) - 1)]); b = S[c]; st = p >= n; h = b[st] - a[st]; h[:, 2] *= 0; h = nrm(h); a[st] = a[st] + h * (rad(a[st][:, 2]) * .8)[:, None] - UP * .3
    R = lambda l: np.minimum(.010 + k * l ** .47, top); r1 = R(load[c]); r0 = R(np.where(p < n, load[np.minimum(p, n - 1)], load[c] * 1.5)); r0 = np.where(st, r1 * 1.35, np.minimum(r0, r1 * 1.8)); d = b - a; L = np.linalg.norm(d, axis=1);
    # direction of the way before: gives each piece a soft curve instead of a corner
    e = nrm(d).copy(); pe = np.zeros((n, 3)); pe[c] = e; q = np.where((p < n)[:, None], pe[np.minimum(p, n - 1)], e); t0 = nrm(.5 * e + .5 * np.where(np.linalg.norm(q, axis=1, keepdims=True) > .1, q, e)); L = np.maximum(L, .02); C = Cords(a, d / L[:, None], L, 0., r0, r1, g.random(len(c)), 1., 1.); bend = (t0 - e) * .7; C.d = nrm(d / L[:, None]); C2 = C; C2.b = -bend; C2_d = d / L[:, None] + bend; C2.d = C2_d; return C2, S, pe


class RawCords(Cords): pass


def tubes(C, seg, sides, g, wob=.08):
    """Cords.tubes, but with the full (not normalised) start direction so the ends meet"""
    return C.tubes(seg, sides, wob, g)


def foliage(P, S, pe, own, g, size=(.75, 1.25), clump=2.6, lift=.45, per=1):
    """whole branch ends at the points, turned outwards from the middle of their clump"""
    t = cKDTree(P); mid = np.array([P[q].mean(0) for q in t.query_ball_point(P, clump)]); out = P - mid; out[:, 2] += lift * .6; o = nrm(nrm(out) * (.4 + np.clip(np.linalg.norm(out, axis=1, keepdims=True), 0, 1.4)) + .55 * pe + UP * lift * .5 + g.normal(0, .22, P.shape)); R = rot_to(o, g.uniform(0, 6.283, len(P)))
    x = nrm(UP - o * (o @ UP)[:, None]); y = np.cross(o, x); a = g.normal(0, .5, len(P)); R = np.stack([x * np.cos(a)[:, None] + y * np.sin(a)[:, None], y * np.cos(a)[:, None] - x * np.sin(a)[:, None], o], -1)
    dens = np.array([len(q) for q in t.query_ball_point(P, 1.6)]); return dict(pos=S - o * .35, R=R, scl=g.uniform(*size, len(P)), idx=g.integers(0, 8, len(P)), tint=g.normal(0, .16, len(P)) + .25 * np.sin(P[:, 0] * .5 + P[:, 2] * .4) * np.cos(P[:, 1] * .45) + .10, brown=(g.random(len(P)) < .012) * 1.)


def prongs(list_, g):
    """bare grey dead limbs. (compass, height at the stem, length, steepness, thickness)"""
    out = []
    for az, z, L, el, r in list_:
        a, e = np.radians(az), np.radians(el); d = np.array([[np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]]); s = d * [[1, 1, 0]]; C = Cords(nrm(s) * film.radius_today(z) * .7 + UP * z, d, L, UP * g.uniform(.05, .25) + g.normal(0, .06, (1, 3)), r, r * (.72 if r > .4 else .35), g.random(1), 1., 1., 1.); q = C.tubes(16, 14, .12, g); e = q['c'][:, 2] > .97; q['v'][e] += (d[0] * g.uniform(-.2, .9, (e.sum(), 1)) * r * 1.6).astype(np.float32); out.append(q); K = G.kids(C, 6 / L, .3, .97, lambda l, s: .30 * l * (1.1 - s), (.9, .6), g, .15, r * .38, r * .10, jit=.5); K.dead[:] = 1; K.w0[:] = K.w1[:] = 1; out.append(K.tubes(5, 6, .15, g))
    return G.join(out)


def limb2006(seed=9):
    """the limb that fell in January 2006: 2 m thick, 30 m long, bent like a golf club, on the south-west side 40 m up"""
    g = np.random.default_rng(seed); a = np.radians(228.); h = np.array([np.sin(a), np.cos(a), 0]); u = np.linspace(0, 1, 40); z0 = 39.8; way = np.stack([h * (1.9 + 9.5 * np.minimum(1, t * 2.3) ** .8 + 2.2 * t) + UP * (z0 + 1.2 * t + 21. * smooth3((t - .16) / .84)) for t in u]); r = 1.02 * (1 - u) ** .55 * (1 - .25 * u) + .05
    C = Cords(way[:-1], way[1:] - way[:-1], np.linalg.norm(way[1:] - way[:-1], axis=1), 0., r[:-1], r[1:], g.random(39), 1., 1.); c = []; s = []
    for k in range(26): t = g.uniform(.30, 1.) ** .8; w = way[int(t * 39)]; q = nrm(g.normal(0, 1, 3) + [0, 0, .4]); c.append(w + q * g.uniform(1.0, 3.4) * (1.15 - .4 * t)); s.append(g.uniform(.8, 1.9))
    p = []
    for k in range(26): m = int(200 * s[k] ** 2); v = nrm(g.normal(0, 1, (m, 3))); p.append(c[k] + v * s[k] * g.uniform(.55, 1.05, (m, 1)))
    P = spread(np.concatenate(p), .52, g); T = cKDTree(way); d, j = T.query(P); m = d > .5; P, j, d = P[m], j[m], d[m]; hub = np.array(c); hk = cKDTree(hub).query(P)[1]; hw = cKDTree(way).query(hub)[1]
    B = Cords(way[np.maximum(hw - 3, 0)], hub - way[np.maximum(hw - 3, 0)], np.linalg.norm(hub - way[np.maximum(hw - 3, 0)], axis=1), [0, 0, .05], .17, .06, g.random(26), 1., 1.); K = Cords(hub[hk], P - hub[hk], np.linalg.norm(P - hub[hk], axis=1), 0., .035, .012, g.random(len(P)), 1., 1.); pe = nrm(P - hub[hk])
    return dict(wood=G.join([C.tubes(2, 18, .03, g), B.tubes(6, 7, .08, g), K.tubes(2, 4)]), dead=prongs([(228, 45., .5, 40, .05)], g), bough=foliage(P, P, pe, None, g, size=(.50, .92)), way=way)


def giants(R=125., nmax=22):
    """every real giant around our tree, its crown from its own laser points. -> crown_giants.npz"""
    from scipy.optimize import least_squares
    a = np.load('scan.npy', mmap_mode='r'); m = (np.abs(a[:, 0]) < R + 15) & (np.abs(a[:, 1]) < R + 15) & (a[:, 3] != 7) & (a[:, 3] != 18); a = np.asarray(a[m])[:, :3].astype(float); t = np.load('trees_raw.npz'); lab, W, S = t['lab'], float(t['W']), float(t['S']); f = np.load('/root/work/holdstill/share/forest_today.npz'); import ground
    a[:, 2] -= ground.Z0; L = lab[((a[:, 1] + W) / S).astype(int), ((a[:, 0] + W) / S).astype(int)]; h = a[:, 2] - ground.height(a[:, 0], a[:, 1]); D = np.hypot(f['x'], f['y']); c = np.where((f['kind'] == 7) & (D < R))[0]; c = c[np.argsort(D[c])][:nmax]; out = {}; row = []
    for n, i in enumerate(c):
        near = np.where((np.hypot(t['x'] - f['x'][i], t['y'] - f['y'][i]) < 8.) & (t['h'] > .55 * f['h'][i]))[0] + 1; near = near[[not ((np.hypot(f['x'][c] - t['x'][q - 1], f['y'][c] - t['y'][q - 1]).argmin()) != n) for q in near]]; m = np.isin(L, near) & (h > 1) & (h < 93); p = np.c_[a[m][:, :2], h[m]]; q = np.c_[a[:, :2], h][(h > 4) & (h < 20) & (np.abs(a[:, 0] - f['x'][i]) < 7.5) & (np.abs(a[:, 1] - f['y'][i]) < 7.5)]; q = q[np.hypot(q[:, 0] - f['x'][i], q[:, 1] - f['y'][i]) < 7.5]; ctr, r0, how = np.array([f['x'][i], f['y'][i]]), (.033 if f['h'][i] > 74 else .022) * f['h'][i], 'guess'
        if False:                                              # looking for the stem as a ring of points: too few hits under these crowns, the top is the better guess
            best = None
            sl = np.digitize(q[:, 2], [9, 14]); bn = np.arange(1.0, 3.7, .2); ph = lambda x0, y0: np.arctan2(q[:, 0] - ctr[0] - x0, q[:, 1] - ctr[1] - y0)
            for x0 in np.arange(-4.5, 4.6, .5):
                for y0 in np.arange(-4.5, 4.6, .5):
                    d = np.hypot(q[:, 0] - ctr[0] - x0, q[:, 1] - ctr[1] - y0); hh = np.stack([np.histogram(d[sl == z], bins=bn)[0] for z in range(3)]); inn = np.concatenate([[0], np.cumsum(hh.sum(0))[:-1]]) + (d < 1.).sum(); den = hh / (bn[:-1] + .1); sc = np.minimum(den, 14).sum(0) - .55 * inn; j = sc.argmax()
                    if best is None or sc[j] > best[0]: best = (sc[j], x0, y0, bn[j] + .1)
            s = least_squares(lambda v: np.hypot(q[:, 0] - v[0], q[:, 1] - v[1]) - v[2], [ctr[0] + best[1], ctr[1] + best[2], best[3]], loss='cauchy', f_scale=.07).x; dd = np.hypot(q[:, 0] - s[0], q[:, 1] - s[1]) - s[2]; e = np.abs(dd) < .22; an = np.arctan2(q[e][:, 0] - s[0], q[e][:, 1] - s[1]); full = len(np.unique((an / .5236 + 6).astype(int))); ins = (dd < -.5).sum()
            if 1. < s[2] < 3.6 and e.sum() > 40 and full >= 7 and ins < .35 * e.sum(): ctr, r0, how = s[:2], s[2] * 1.12, f'ring {e.sum()} of {full}/12, inside {ins}'
        p[:, :2] -= ctr; H = float(np.percentile(p[:, 2], 99.98)); rad = lambda z, r0=r0, H=H: r0 * np.maximum(1 - np.asarray(z) / (H * 1.02), .012) ** .62; w = np.hypot(p[:, 0], p[:, 1]); g = np.random.default_rng(100 + n); hist = np.histogram(p[(w > rad(p[:, 2]) + .8)][:, 2], bins=np.arange(0, 100, 2))[0]; z0 = 2 * int(np.argmax(np.cumsum(hist) > .05 * hist.sum())); z0 = max(z0, (.36 if H > 74 else .28) * H); P = p[(p[:, 2] > z0) & (w > rad(p[:, 2]) + .5) & (w < 15)]; P = spread(P, .62, g)
        if len(P) < 300: continue
        X = skeleton(P, rad, max(z0 - 3, 5), H - 3, g); C, SS, pe = limbs(*X, rad, g, k=.030, top=.8); own = X[3]; big = C.r1 > .06; import green_trees as T; tr, uv, _, _ = T.trunk(H * .97, r0, .0, n, ns=28, nz=36, flare=.45, top=.02); b = foliage(P[own], SS[own], pe[own], own, g, size=(.62, 1.10)); wd = G.join([C.take(big).tubes(3, 7, .05, g), C.take(~big).tubes(1, 4)]); k = len(row)
        out.update({f'{k}_t{q}': tr[q] for q in 'vfc'}); out.update({f'{k}_w{q}': wd[q] for q in 'vfc'}); out[f'{k}_uv'] = uv; out.update({f'{k}_b{q}': np.asarray(v, np.float32 if q != 'idx' else np.int32) for q, v in b.items()}); row.append([ctr[0], ctr[1], H, r0, i]); print(k, np.round(ctr, 1), 'height', round(H, 1), 'stem radius', round(r0, 2), how, 'boughs', own.sum(), 'crown from', z0, flush=True)
    out['rows'] = np.array(row); np.savez('crown_giants.npz', **out); d = dict(np.load('/root/work/holdstill/share/forest_today.npz')); g_ = np.full(len(d['x']), -1); 
    for k, r in enumerate(row): i = int(r[4]); g_[i] = k; d['x'][i], d['y'][i], d['h'][i] = r[:3]
    d['giant'] = g_; np.savez('/root/work/holdstill/share/forest_today.npz', **d)


smooth3 = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))


def scan_points(z0=35.):
    d = np.load('/root/work/holdstill/green/near.npz')['p']; t = np.load('/root/work/holdstill/green/trees_raw.npz'); lab, W, S = t['lab'], float(t['W']), float(t['S']); X, Y, H = t['x'], t['y'], t['h']; own = np.where((np.hypot(X, Y) < 15.5) & (H > 52))[0] + 1
    p = d[d[:, 2] > z0][:, :3]; i = ((p[:, 1] + W) / S).astype(int); j = ((p[:, 0] + W) / S).astype(int); m = np.isin(lab[i, j], own); p = p[m]; r = np.hypot(p[:, 0], p[:, 1]); return p[(r > film.radius_today(p[:, 2]) + .55) & (r < 21)]


def today(seed=5, fine=.50):
    g = np.random.default_rng(seed); p = scan_points(); P = spread(p, fine, g); print('scan points', len(p), 'branch ends', len(P)); rad = film.radius_today; X = skeleton(P, rad, 38.5, 78., g); C, S, pe = limbs(*X, rad, g, k=.036); own = X[3]; big = C.r1 > .06
    D = [(242, 39.6, 7.2, 14, .78), (95, 42.0, 7.6, 46, .52), (98, 37.4, 6.2, 52, .27), (300, 41., 5.5, 38, .30), (232, 77.5, 3.2, 62, .13), (70, 79.0, 2.6, 66, .10), (150, 74, 3.6, 58, .14), (20, 71, 4.5, 52, .16), (262, 52, 3.4, 25, .16), (100, 47, 3.0, 10, .14)]
    return dict(wood=G.join([C.take(big).tubes(4, 9, .05, g), C.take(~big).tubes(2, 4)]), dead=prongs(D, g), bough=foliage(P[own], S[own], pe[own], own, g, size=(.50, .92)), n=len(P))


def made(seed, H=82., base=.45, wide=12.5, clumps=185, fine=.60, r0=3.2):
    """another old giant: clumps of foliage on a rounded crown"""
    g = np.random.default_rng(seed); nt = g.integers(2, 5); u = g.random(clumps); z = H * (base + (1 - base) * u ** .80); t = (z / H - base) / (1 - base); prof = wide * .5 * np.interp(t, [0, .10, .30, .55, .78, .92, 1.], [.45, .80, 1., .95, .72, .46, .20]); a = g.uniform(0, 2 * np.pi, clumps); r = prof * g.uniform(.45, 1.15, clumps) * (1 + .28 * np.sin(a * 2 + seed) * (1 - t))
    s = g.uniform(.9, 2.5, clumps) * (H / 82) * (1 - .35 * t); lob = np.sin(np.arange(clumps) % nt * 2.4 + seed); c = np.stack([np.cos(a) * r + lob * t ** 2 * 2.2, np.sin(a) * r + np.cos(np.arange(clumps) % nt * 2.4 + seed) * t ** 2 * 2.2, z - s - (np.arange(clumps) % nt) * 2.2 * t ** 3], 1); void = np.sin(c[:, 0] * .55 + seed) * np.sin(c[:, 1] * .5) * np.sin(c[:, 2] * .31 + seed); m = void < .42; c, s = c[m], s[m]
    q = []
    for k in range(len(c)): m = int(220 * s[k] ** 2); v = nrm(g.normal(0, 1, (m, 3))); v[:, 2] = np.where(v[:, 2] < -.2, -v[:, 2] * .5, v[:, 2]); q.append(c[k] + v * s[k] * [1, 1, .85] * g.uniform(.55, 1.05, (m, 1)))
    p = np.concatenate(q); rad = lambda z: r0 * np.maximum(1 - np.asarray(z) / (H * 1.02), .012) ** .62; R = np.hypot(p[:, 0], p[:, 1]); p = p[R > rad(p[:, 2]) + .3]; P = spread(p, fine, g); X = skeleton(P, rad, base * H - 4, H - 2, g); C, S, pe = limbs(*X, rad, g, k=.030, top=.75); own = X[3]; big = C.r1 > .06
    import green_trees as T
    tr, uv, cen, _ = T.trunk(H * (.955 if seed % 3 == 1 else .93), r0, .0, seed, ns=26, nz=34, flare=.50, top=.02); return dict(wood=G.join([C.take(big).tubes(3, 7, .05, g), C.take(~big).tubes(1, 4)]), dead=prongs([(g.uniform(0, 360), H * g.uniform(.5, .97), g.uniform(2, 4), g.uniform(20, 65), .12) for _ in range(4)], g), bough=foliage(P[own], S[own], pe[own], own, g, size=(.70, 1.2)), trunk=tr, uv=uv, H=H, n=len(P))


def save(name, w):
    q = {}
    for k in ('wood', 'dead', 'trunk'):
        if k in w: q.update({f'{k}_{a}': w[k][a] for a in 'vfc'})
    q.update({'b_' + a: np.asarray(b, np.float32 if a != 'idx' else np.int32) for a, b in w['bough'].items()}); q['uv'] = w.get('uv', np.zeros(0)); q['H'] = w.get('H', 83.8); np.savez('crown_' + name + '.npz', **q); print(name, 'boughs', len(w['bough']['pos']), 'wood', len(w['wood']['f']), 'dead', len(w['dead']['f']), flush=True)


def load(name):
    d = np.load('/root/work/holdstill/green/crown_' + name + '.npz'); w = {k: {a: d[f'{k}_{a}'] for a in 'vfc'} for k in ('wood', 'dead', 'trunk') if k + '_v' in d}; w['bough'] = {k[2:]: d[k] for k in d.files if k.startswith('b_')}; w['uv'] = d['uv']; w['H'] = float(d['H']); return w


if __name__ == '__main__':
    import time
    for n in sys.argv[1].split(','):
        t = time.time()
        if n == 'giants': giants(); print(round(time.time() - t, 1), 's'); continue
        save(n, today() if n == 'today' else limb2006() if n == 'limb2006' else made(int(n[4:]), H={0: 76., 1: 82., 2: 70.}[int(n[4:]) % 3], wide={0: 12., 1: 13.5, 2: 10.5}[int(n[4:]) % 3])); print(round(time.time() - t, 1), 's')
