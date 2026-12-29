"""Skin weights from the mesh structure (numpy only)."""
import numpy as np
from collections import defaultdict
import gecko_sdf as S
ss = S.smoothstep; V = S.V
lerp = lambda a, b, t: a * (1 - t) + b * t
_tp = np.linspace(0, 7, len(S.TAIL_PTS)); tp = lambda t: np.array([np.interp(t, _tp, S.TAIL_PTS[:, i]) for i in range(3)])
TAILT = [0, .95, 1.9, 2.85, 3.85, 4.95, 6.05, 7.0]
F_KN, H_KNU = S.F_FOOT + S.F_DIR * .021, S.H_FOOT + S.H_DIR * .023
def bones():
    """name: (head, tail, parent, deform)"""
    B = {'root': ((0, 0, 0), (0, -.12, 0), None), 'hips': ((0, .150, .172), (0, .055, .180), 'root'), 'spine': ((0, .055, .180), (0, -.040, .186), 'hips'), 'chest': ((0, -.040, .186), (0, -.135, .204), 'spine'),
         'neck': ((0, -.135, .204), (0, -.222, .252), 'chest'), 'head': ((0, -.222, .252), (0, -.420, .310), 'neck'), 'jaw': ((0, -.236, .262), (0, -.500, .222), 'head'), 'belly': ((0, .040, .150), (0, .040, .050), 'spine'),
         'tongue_1': ((0, -.268, .241), (0, -.330, .235), 'jaw'), 'tongue_2': ((0, -.330, .235), (0, -.392, .2315), 'tongue_1'), 'tongue_3': ((0, -.392, .2315), (0, -.456, .230), 'tongue_2')}
    for i in range(7): B[f'tail_{i+1}'] = (tp(TAILT[i]), tp(TAILT[i + 1]), 'hips' if i == 0 else f'tail_{i}')
    F = S.eye_frame()
    for sd, x in ((1, 'L'), (-1, 'R')):
        m = V(sd, 1, 1); f = lambda p: np.asarray(p, float) * m
        B[f'eye.{x}'] = (f(S.EYE_C), f(S.EYE_C + S.GAZE * .11), 'head'); B[f'lid_up.{x}'] = (f(S.EYE_C), f(S.EYE_C + F @ V(0, .8, .6) * .115), 'head'); B[f'lid_lo.{x}'] = (f(S.EYE_C), f(S.EYE_C + F @ V(0, .7, -.7) * .105), 'head')
        B[f'shoulder.{x}'] = (f((.045, -.100, .172)), f(S.F_SH), 'chest'); B[f'upper_arm.{x}'] = (f(S.F_SH), f(S.F_EL), f'shoulder.{x}'); B[f'forearm.{x}'] = (f(S.F_EL), f(S.F_WR), f'upper_arm.{x}')
        B[f'hand.{x}'] = (f(S.F_WR), f(F_KN), f'forearm.{x}'); B[f'fingers.{x}'] = (f(F_KN), f(F_KN + S.F_DIR * .055 - V(0, 0, .004)), f'hand.{x}')
        B[f'thigh.{x}'] = (f(S.H_HIP), f(S.H_KN), 'hips'); B[f'shin.{x}'] = (f(S.H_KN), f(S.H_AN), f'thigh.{x}'); B[f'foot.{x}'] = (f(S.H_AN), f(H_KNU), f'shin.{x}'); B[f'toes.{x}'] = (f(H_KNU), f(H_KNU + S.H_DIR * .062 - V(0, 0, .004)), f'foot.{x}')
    return B
def weights(path='/path/to/gecko/work/mesh.npz'):
    d = np.load(path); P, N, part, t, row, low, aux = d['P'], d['N'], d['part'].astype(str), d['t'], d['row'], d['low'], d['aux']; RC = int(d['RC']); names = list(bones()); ix = {n: i for i, n in enumerate(names)}; W = np.zeros((len(P), len(names)))
    side = np.where(P[:, 0] > 0, 'L', 'R')
    def chain(sel, u, knots, bn, w):
        """partition of unity along u: bone k rules between knots k-1 and k"""
        C = [np.ones(sel.sum())] + [ss(k - ww, k + ww, u[sel]) for k, ww in zip(knots, w)] + [np.zeros(sel.sum())]
        for i, b in enumerate(bn): W[sel, ix[b]] += C[i] - C[i + 1]
    body = np.isin(part, ('torso', 'head', 'jaw')); r = np.where(row >= 0, row, RC + 0.0)
    chain(body, r, [4.2, 6.9, 9.6, 11.9], ['hips', 'spine', 'chest', 'neck', 'head'], [1.6, 1.6, 1.5, 1.5])
    # jaw takes over the underside in front of the mouth corner
    jw = np.where(low | (part == 'jaw'), ss(RC - 1.6, RC + 2.4, r), 0) * body; jw[d['crest'][[0, int(d['KU'])]]] = .30
    for b in ('head', 'neck'): W[:, ix[b]] *= 1 - jw
    s0 = W[body].sum(1); W[body, ix['jaw']] += 1 - s0
    cw = W[d['crest']]; KU = int(d['KU'])
    for q in np.where(np.isin(part, ('lip', 'mouth')))[0]:
        k = aux[q]
        if k < 0: W[q, ix['head']], W[q, ix['jaw']] = .7, .3; continue
        W[q] = cw[k]
        if part[q] == 'mouth' and t[q] == 1: W[q] = .75 * W[q]; W[q, ix['head']] += .25
    tl = part == 'tail'; yk = [tp(TAILT[i])[1] for i in range(1, 7)]
    chain(tl, P[:, 1], [.172] + yk, ['hips'] + [f'tail_{i}' for i in range(1, 8)], [.045, .036, .040, .042, .042, .038, .032])
    for x in 'LR':
        for q, b in (('eye.', 'eye.'), ('lidU.', 'lid_up.'), ('lidL.', 'lid_lo.')): W[part == q + x, ix[b + x]] = 1
        for q, B, tab in (('legf', ('upper_arm', 'forearm', 'hand', 'fingers'), [(1, 0, 0, 0), (.58, .42, 0, 0), (.08, .92, 0, 0), (0, 1, 0, 0), (0, .5, .5, 0), (0, 0, 1, 0), (0, 0, .62, .38), (0, 0, .5, .5)]),
                          ('legh', ('thigh', 'shin', 'foot', 'toes'), [(1, 0, 0, 0), (.68, .32, 0, 0), (.20, .80, 0, 0), (.02, .98, 0, 0), (0, .95, .05, 0), (0, .5, .5, 0), (0, 0, 1, 0), (0, 0, .62, .38), (0, 0, .5, .5)])):
            s = (part == q) & (side == x); T = np.array(tab)
            for j, b in enumerate(B): W[s, ix[f'{b}.{x}']] = T[t[s].astype(int), j]
            s = (part == q + '_toe') & (side == x); k = np.clip(.75 + (t[s] - .40) * 1.1, 0, 1); W[s, ix[f'{B[3]}.{x}']] = k; W[s, ix[f'{B[2]}.{x}']] = 1 - k
    tg = part == 'tongue'; chain(tg, t, [.4, 2.1, 3.9], ['jaw', 'tongue_1', 'tongue_2', 'tongue_3'], [.6, .9, .9])
    # leg roots: share, then smooth over the surface graph
    nb = defaultdict(set)
    for f in d['F']:
        f = [int(x) for x in f if x >= 0]
        for a, b in zip(f, f[1:] + f[:1]): nb[a].add(b); nb[b].add(a)
    zone = {}
    for p, sh in (('legf', (('upper_arm', .42), ('shoulder', .30))), ('legh', (('thigh', .55),))):
        for x in 'LR':
            H = set(d[f'hole_{p}_{x}'].tolist()); r1 = set().union(*[nb[a] for a in H]) - H; ring0 = {a for a in r1 if part[a] == p}; r1 -= ring0; r2 = set().union(*[nb[a] for a in r1]) - H - r1
            tot = sum(v for _, v in sh)
            for S_, k in ((H, 1.0), (r1, .38), (r2, .10)):
                for a in S_:
                    if part[a] == p: continue
                    W[a] *= 1 - tot * k
                    for b, v in sh: W[a, ix[f'{b}.{x}']] += v * k
            for a in H | r1 | r2 | ring0: zone[a] = 1
    z = np.array(sorted(zone))
    for _ in range(4):
        A = np.array([W[list(nb[a])].mean(0) for a in z]); W[z] = .5 * W[z] + .5 * A
    b = .85 * ss(.150, .045, P[:, 2]) * ss(-.13, -.02, P[:, 1]) * ss(.17, .09, P[:, 1]) * (part == 'torso'); W *= (1 - b)[:, None]; W[:, ix['belly']] += b
    # mirror, keep four, normalise
    from scipy.spatial import cKDTree
    j = cKDTree(np.c_[P, np.char.startswith(part, 'lid') * 1., (part == 'lip') * 2.]).query(np.c_[P * V(-1, 1, 1), np.char.startswith(part, 'lid') * 1., (part == 'lip') * 2.])[1]; mi = [ix[n[:-1] + {'L': 'R', 'R': 'L'}[n[-1]]] if n[-2:] in ('.L', '.R') else ix[n] for n in names]
    fine = ~np.isin(part, ('lip', 'mouth', 'jaw', 'tongue')); W2 = W[j][:, mi]; W[fine] = .5 * (W[fine] + W2[fine])
    k = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, k, 0, 1); W[W < .012] = 0; W /= W.sum(1, keepdims=True); return names, W
if __name__ == '__main__':
    n, W = weights(); print('bones', len(n), 'max influences', (W > 0).sum(1).max(), 'unweighted', int((W.sum(1) < .99).sum()), 'unused bones', [a for a, b in zip(n, W.max(0)) if b == 0])
