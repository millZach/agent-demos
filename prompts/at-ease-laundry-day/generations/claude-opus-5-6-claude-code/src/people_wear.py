"""Clothes over a whole scene: sewn on the level-armed body as in people_dress, moved into the first pose, then simulated through the movement of people_act, 60 pictures a second.
  people/py/bin/python src/people_wear.py <woman|child> <A|B> [from=<garment>]    -> people/tmp/<who>_<scene>_<garment>.npz and people/wear_<who>_<scene>.npz (own space = the person's first place, people_body.Place in it)"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_body as B, people_human as H, people_make as K, people_cloth as C, people_dress as D
from people_human import unit
OUT = K.OUT; DECK = 7.7
FROM = dict(A=(5.2, 16.75), B=(52.4, 55.95))                               # film seconds that are worn


def gust(t):
    try: import line_move; return float(line_move._gust(t - .1))
    except Exception: return .3


class Move(D.Move):
    """people_dress.Move with a whole take behind the first pose. Picture k: up to m.t[2] a 30th, after that a 60th of a second."""
    def __init__(s, who, sc):
        s.who, s.mo = who, sc; h = s.h = B.human(who); s.A = B.tpose(h); z = np.load(f'{OUT}/act_{who}_{sc}.npz'); t = z['t']; i0, i1 = (int(round((q - t[0]) * 60)) for q in FROM[sc]); L, R = z['L'][i0:i1 + 1].astype(float), z['root'][i0:i1 + 1]; s.film = t[i0:i1 + 1]
        h.L = list(L[0]); h.root = R[0]; h.fk(); d = h.P[h.I['thigh_l']] - h.P[h.I['thigh_r']]; yaw = np.degrees(np.arctan2(d[1], d[0])); pl = s.place = B.Place(*h.P[h.I['pelvis']][:2], yaw); M = pl.M; o = np.array([pl.p[0], pl.p[1], 0.])
        top = [i for i in range(len(h.N)) if h.par[i] < 0]; L = L.copy(); R = np.array(R)
        for i in top: L[:, i] = np.einsum('ji,tjk->tik', M, L[:, i])        # the whole take seen from the first place
        j0 = h.J[top[0]]; s.L, s.R = L, R; a, b = D.TIME[who][1], D.TIME[who][2]; s.t = (D.TIME[who][0], a, b, b + len(L)); s.T = K.tris(h)

        def pose(k): h.L = list(L[k]); h.root = R[k]; h.fk(); q = h.P[h.I['pelvis']].copy(); return q
        # root is added to the first joint: find it so that every joint is M^T (world - place)
        h.L = [np.eye(3)] * len(h.N); h.root = np.zeros(3); h.fk(); base = h.P[top[0]].copy(); s.R = np.array([(base + r - o) @ M - base for r in R]); s.B = (list(L[0]), s.R[0]); s.X, s.M = [], []
        for k in range(s.t[3]):
            if k <= a:
                if k == 0: B.between(h, s.A, s.B, 0.); s.X.append(h.body()[:13380].astype('f4')); s.M.append(h.mats())
                else: s.X.append(s.X[-1]); s.M.append(s.M[-1])
            elif k < b: B.between(h, s.A, s.B, float(D.sm((k - a) / (b - a)))); s.X.append(h.body()[:13380].astype('f4')); s.M.append(h.mats())
            else: h.L = list(L[k - b]); h.root = s.R[k - b]; h.fk(); s.X.append(h.body()[:13380].astype('f4')); s.M.append(h.mats())
        w = pl.out(s.X[b]); h.L = list(z['L'][i0].astype(float)); h.root = z['root'][i0]; h.fk(); e = np.abs(w - (h.body()[:13380] + [0, 0, DECK])).max(); print(who, sc, len(L), 'pictures of the take, place', pl.p.round(3), 'yaw %.0f, turned back wrong by %.2f mm' % (yaw, e * 1000), flush=True); assert e < 1e-3
        B.between(h, s.A, s.B, 0.); s.J = {n: h.P[i].copy() for n, i in h.I.items()}; W = h.b['W'][:13380]; s.W = W
        u, v = np.array([(a_ / 5, b_ / 5) for a_ in range(6) for b_ in range(6 - a_)]).T; a_, b_, c_ = (s.X[0][s.T[:, i]] for i in range(3)); s.D = (a_[:, None] * (1 - u - v)[None, :, None] + b_[:, None] * u[None, :, None] + c_[:, None] * v[None, :, None]).reshape(-1, 3); tw = W[:, [i for i, q in enumerate(h.N) if q.startswith(('pelvis', 'spine', 'thigh', 'clavicle'))]].sum(1); s.Dt = s.D[np.repeat(tw[s.T].mean(1) > .5, len(u))]
        s.part = lambda *n: np.flatnonzero(W[:, [i for i, q in enumerate(h.N) if q.startswith(n)]].sum(1) > .5); s.trunk = s.part('pelvis', 'spine', 'thigh', 'clavicle'); s.wind0 = pl.dir(unit(np.array([.35, -.94, 0.])))

    def wind(s, t):
        """t = seconds of the simulation; the weather of the film once she is in the film"""
        k = t * 30 - s.t[2]; f = s.film[0] + max(k, 0) / 30; g = (.7 + 3.2 * gust(f)) * float(np.clip((k + 10) / 12, 0, 1)); return tuple(s.wind0 * g * (1 + .30 * np.sin(5.3 * f) + .18 * np.sin(13.1 * f + 1)))


def run(who, sc, start=None):
    m = Move(who, sc); L = D.setup(m); X, G = {}, {}; b = m.t[2]; names = [n for n, *_ in L]; go = names.index(start) if start else 0
    if sc == 'A': v, m.railT = D.rails(); v = m.place.inn(v); far = m.place.dir([-1.2, 0, 0]); near_ = [(v + far * (1 - float(D.sm((k - b + 14) / 14)))).astype('f4') for k in range(b + 1)]; m.rail = lambda k: near_[min(k, b)]
    for i, (n, make, mat) in enumerate(L):
        f = f'{OUT}/tmp/{who}_{sc}_{n}.npz'; G[n], kw = make(X)
        if i < go and os.path.exists(f): z = np.load(f); X[n] = C.unpack(z); G[n] = {**G[n], **{q: z[q] for q in z.files if q not in ('q', 'lo', 'sp')}}; continue
        if n in ('blouse', 'pullover'):                                      # the rolled cuff sits tight on the forearm
            Rx = G[n]['rest'][:, 0]; Lx = np.abs(Rx).max(); gr = []
            for q, sg in (('l', 1), ('r', -1)):
                bo = m.h.I['lowerarm_' + q]
                def choose(x, sg=sg, bo=bo): i_ = np.flatnonzero(Rx * sg > Lx - .034); A_ = m.M[0][bo]; return i_, (x[i_] - A_[:, 3]) @ A_[:, :3]
                gr.append((m.t[0] - 4 if who == 'woman' else 22, choose, lambda k, bo=bo: m.M[min(k, len(m.M) - 1)][bo], .30))
            old = kw.get('grab'); kw['grab'] = (old if isinstance(old, list) else [old] if old else []) + gr
        so = [C.Solid(lambda k: m.X[k], m.T, .0062 if n == 'scarf' else .0035, mat.get('mu', .35))] + [C.Solid(lambda k, u=u: X[u][max(k, m.t[1] - 2)], G[u]['tri'], D.THICK[n], mat.get('mu', .35), .014) for u in D.UNDER[n]] + ([C.Solid(m.rail, m.railT, .004, .3)] if sc == 'A' and n in ('skirt', 'apron', 'shawl') else [])
        for q in (f, f + '.state.npz'): (os.remove(q) if os.path.exists(q) else 0)
        X[n] = C.wear(G[n], so, m.t[3], f, wind=m.wind, tag=f'{who} {sc} {n}', fine=b, **{**mat, **kw}); T = G[n]['tri']; E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]]); l = np.linalg.norm(G[n]['rest'][E[:, 0]] - G[n]['rest'][E[:, 1]], axis=1) * G[n]['ga'][E].mean(1); r = []
        for k in range(b, m.t[3], max(1, (m.t[3] - b) // 8)): d = C.poke(X[n][k], m.X[k], m.T); s_ = np.linalg.norm(X[n][k][E[:, 0]] - X[n][k][E[:, 1]], axis=1)[l > .002] / l[l > .002]; r.append('%.1f: %.0f mm %.1f%% x%.2f' % (m.film[k - b], d.min() * 1000, 100 * (d < -.001).mean(), np.percentile(s_, 99)))
        print('  CHECK', who, sc, n, '(second: deepest in the body, share inside, stretch 99 %)', ' | '.join(r), flush=True)
    O = dict(film=m.film, place=np.r_[m.place.p, np.degrees(np.arctan2(m.place.M[1, 0], m.place.M[0, 0]))], mats=np.array(m.M[b:], 'f4'), mats0=np.array(m.M[0], 'f4'))
    for n in names: O.update({n + '_x': np.asarray(X[n][b:], 'f4'), n + '_f': G[n]['tri'], n + '_uv': G[n]['rest'], n + '_raw': G[n]['raw_d'], n + '_side': G[n]['side'], n + '_ga': G[n]['ga'], n + '_L': np.array(X[n][m.t[1] - 2])}); (O.update({n + '_tie': G[n]['tie']}) if 'tie' in G[n] else 0)
    np.savez(f'{OUT}/wear_{who}_{sc}.npz', **O); print('worn', who, sc, '%.0f MB' % (os.path.getsize(f'{OUT}/wear_{who}_{sc}.npz') / 1e6), flush=True)


if __name__ == '__main__': st = [a[5:] for a in sys.argv[3:] if a.startswith('from=')]; run(sys.argv[1], sys.argv[2], st[0] if st else None)
