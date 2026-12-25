"""opens a finished crown (crown_<name>.npz) with green_airy and takes away every branch that carries nothing any more. -> crown_open_<name>.npz
    py/bin/python src/green_prune.py today|made0|made1|made2|giants [bare,hang,size,cell,droop] [out name]          (numbers only, needs scipy)"""
import numpy as np, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import green_crown as K, green_airy as AI
from scipy.spatial import cKDTree
SET = dict(today=(.46, .60, .82, 3.2, .60), old=(.40, .50, .84, 3.4, .60)); REACH = 12.6


def cords(w, n, big, small):
    """the wood of a crown = n branch pieces, first the thick ones (rings x sides), then the thin ones -> first vertex, rings, sides, first and last middle point of every piece"""
    V = np.asarray(w['v'], float); a, b = big[0] * big[1], small[0] * small[1]; nb = (len(V) - n * b) / (a - b); assert abs(nb - round(nb)) < 1e-6 and 0 <= nb <= n, (len(V), n, nb); nb = int(round(nb)); vb, vs = V[:nb * a].reshape(nb, big[0], big[1], 3).mean(2), V[nb * a:].reshape(n - nb, small[0], small[1], 3).mean(2); own = np.concatenate([np.repeat(np.arange(nb), a), nb + np.repeat(np.arange(n - nb), b)]); return np.concatenate([vb[:, 0], vs[:, 0]]), np.concatenate([vb[:, -1], vs[:, -1]]), own


def opened(w, q, seed, s, big, small, reach=None, dead=.05, only=None):
    n = len(q['pos']); g = np.random.default_rng(seed + 77); A, E, own = cords(w, n, big, small); T = cKDTree(E); S = np.asarray(q['pos'], float) + np.asarray(q['R'], float)[:, :, 2] * .35; d, leaf = T.query(S); print('  bough to branch end, worst', round(float(np.percentile(d, 99.5)), 3), 'm', end='; ')
    d, j = T.query(A, k=2); me = j[:, 0] == np.arange(n); par = np.where(me, j[:, 1], j[:, 0]); dd = np.where(me, d[:, 1], d[:, 0]); par = np.where(dd < .06, par, -1); print('pieces', n, 'that start at the stem', int((par < 0).sum()), end='; ')
    q = {k: np.asarray(v) for k, v in q.items()}; inside = np.hypot(S[:, 0], S[:, 1]) < reach if reach else np.ones(n, bool); inside = inside & only if only is not None else inside; back = np.where(inside)[0]; a = AI.airy({k: v[inside] for k, v in q.items()}, seed, *s, src=True); src = back[a.pop('src')]; live = np.zeros(n); np.add.at(live, leaf[np.unique(src)], 1.)
    dep = np.zeros(n, int); k = par.copy()
    for _ in range(400):
        m = k >= 0
        if not m.any(): break
        dep[m] += 1; k[m] = par[k[m]]
    for i in np.argsort(-dep, kind='stable'):
        if par[i] >= 0: live[par[i]] += live[i]
    keep = live > 0; silver = np.zeros(n, bool)
    for i in np.argsort(dep, kind='stable'):                          # a few dead twigs stay, grey, on branches that are there
        if not keep[i] and par[i] >= 0 and keep[par[i]] and (silver[par[i]] and g.random() < .7 or g.random() < dead) and (reach is None or np.hypot(*E[i, :2]) < reach): keep[i] = silver[i] = True
    c = np.asarray(w['c'], np.float32).copy(); c[silver[own], 3] = 1.; f = np.asarray(w['f']); f = f[keep[own[f[:, 0]]]]; u = np.unique(f); new = np.full(len(own), -1); new[u] = np.arange(len(u)); print('pieces that stay', int(keep.sum()), 'dead', int(silver.sum()), 'boughs', n, '->', len(a['pos']), flush=True); return dict(v=np.asarray(w['v'])[u], f=new[f].astype(np.int32), c=c[u]), a


if __name__ == '__main__':
    t = time.time(); n = sys.argv[1]; s = tuple(map(float, sys.argv[2].split(','))) if len(sys.argv) > 2 and sys.argv[2] != '-' else SET['today' if n == 'today' else 'old']; out = sys.argv[3] if len(sys.argv) > 3 else 'open_' + n
    if n == 'giants':
        d = dict(np.load('crown_giants.npz'))
        for k in range(len(d['rows'])):
            w, q = opened({x: d[f'{k}_w{x}'] for x in 'vfc'}, {x: d[f'{k}_b{x}'] for x in ('pos', 'R', 'scl', 'idx', 'tint', 'brown')}, k, s, (4, 7), (2, 4)); d.update({f'{k}_w{x}': v for x, v in w.items()}); d.update({f'{k}_b{x}': np.asarray(v, np.float32 if x != 'idx' else np.int32) for x, v in q.items()})
        np.savez('crown_giants_open.npz', **d)
    else: w = K.load(n); w['wood'], w['bough'] = opened(w['wood'], w['bough'], 3 if n == 'today' else int(n[4:]), s, *(((5, 9), (3, 4)) if n == 'today' else ((4, 7), (2, 4))), reach=REACH if n == 'today' else None); K.save(out, w)
    print(round(time.time() - t, 1), 's')
