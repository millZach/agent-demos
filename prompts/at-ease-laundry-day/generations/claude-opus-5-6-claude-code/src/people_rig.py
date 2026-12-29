"""Everything the two people are made of, carried through a scene: skin and boots by the bones, clothes as simulated, hair by the head, rolls, bands, knots, fringe and sock by the cloth or skin they sit on, eyes by where they look.
  people/py/bin/python src/people_rig.py <A|B>   ->  people/move/<scene>.npz (small things) + people/move/<scene>_<who>_<garment>.npy (points of every picture, whole numbers)"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_wear as PW, people_dress as D, people_parts as P, people_hair as Z, people_human as H, people_make as K, people_cloth as C
from people_human import unit
from scipy.spatial import cKDTree
OUT = K.OUT; REF = dict(A=8.0, B=53.9, child_B=54.3); CLOTH = dict(woman=('blouse', 'skirt', 'apron', 'shawl', 'scarf'), child=('trousers', 'pullover'))


def ride(V, grp, S, near=24):
    """every group of points stays with the `near` surface points next to it: a turn and a place for each picture. V at the reference picture = S['ref']; S = dict(ref=(M, 3), all=(T, M, 3))"""
    n = grp.max() + 1; c = np.stack([np.bincount(grp, V[:, i], n) for i in range(3)], 1) / np.bincount(grp, minlength=n)[:, None]; i = cKDTree(S['ref']).query(c, k=near)[1]; p = S['ref'][i]; pc = p.mean(1); p = p - pc[:, None]; T = len(S['all']); M = np.zeros((T, n, 3, 4), 'f4')
    for a in range(0, T, 64):
        q = np.asarray(S['all'][a:a + 64], float)[:, i]; qc = q.mean(2); A = np.einsum('gkx,tgky->tgyx', p, q - qc[:, :, None]); U, s_, Vt = np.linalg.svd(A); d = np.sign(np.linalg.det(U @ Vt)); U[..., 2] *= d[..., None]; R = U @ Vt; M[a:a + 64, :, :, :3] = R; M[a:a + 64, :, :, 3] = qc - np.einsum('tgij,gj->tgi', R, pc)
    return M


def person(who, sc):
    t0 = time.time(); m = PW.Move(who, sc); D.setup(m); w = np.load(f'{OUT}/wear_{who}_{sc}.npz'); b = m.t[2]; film = w['film']; r = int(round((REF.get(f'{who}_{sc}', REF[sc]) - film[0]) * 60)); X = {n: w[n + '_x'] for n in CLOTH[who]}; body = np.array(m.X[b:]); h = m.h; out = {}
    z = dict(mats=np.array(m.M[b + r], float), body=np.asarray(m.X[b + r], float))
    for n in CLOTH[who]: z.update({n + '_v': np.asarray(X[n][r], float), n + '_f': w[n + '_f'], n + '_uv': w[n + '_uv'], n + '_raw': w[n + '_raw'], n + '_side': w[n + '_side'], n + '_ga': w[n + '_ga']}); (z.update({n + '_tie': w[n + '_tie']}) if n + '_tie' in w.files else 0)

    class Kit(P.Kit):
        def __init__(s, *_): s.m = m; s.z = z; s.who = who; s.O = {}; s.h = h; s.M = z['mats']; s.v = z['body']; s.J = np.array([s.M[i][:, :3] @ h.J[i] + s.M[i][:, 3] for i in range(len(h.N))]); s.I = h.I; s.rig = {}
    P.Kit = Kit; k = getattr(P, who)(sc); O = k.O; inn = lambda n: m.place.inn(O[f'{who}_{n}'].reshape(-1, 3)).astype(float); W = h.b['W'][:13380]; v0 = h.v0[:13380]; n0 = C.vnormals(v0, m.T)
    # skin and stocking: bones
    i = cKDTree(v0).query(O[f'{who}_skin_rest'])[1]; out['skin_rest_'], out['skin_w'] = v0[i], W[i]
    if who == 'woman':
        calf = np.flatnonzero(v0[:, 2] < .42); F = np.array([f if len(f) == 4 else list(f) + [f[-1]] for f in (h.b['F'][j] for j in h.b['body'])]); on = np.zeros(13380, bool); on[calf] = 1; u = np.unique(F[on[F].all(1)]); out['stocking_rest_'], out['stocking_w'] = (v0 + n0 * .0022)[u], W[u]; assert len(u) == len(O['woman_stocking_v'])
        for q in 'lr': Q, w_, flat = k.rig['boot_' + q]; w_ = w_.copy(); w_[flat] = 0; w_[flat, h.I['foot_' + q]] = 1; out[f'boot_{q}_rest_'], out[f'boot_{q}_w'] = Q, w_
    # head
    A = z['mats'][h.I['head']]; back = lambda p: (p - A[:, 3]) @ A[:, :3]
    for n in ('hair', 'brow', 'lash'): out[n + '_head'] = back(inn(n + '_hair')).reshape(O[f'{who}_{n}_hair'].shape)
    e = Z.balls(h); a = np.load(f'{OUT}/act_{who}_{sc}.npz'); g = a['gaze'][int(round((film[0] - a['t'][0]) * 60)):][:len(film)] @ m.place.M; Mh = np.array([x[h.I['head']] for x in m.M[b:]], float); G = np.einsum('tji,tj->ti', Mh[..., :3], g); G = np.where(np.linalg.norm(G, axis=1)[:, None] > .5, G, [0, -1., 0]); az = np.degrees(np.arctan2(G[:, 0], -G[:, 1])); el = np.degrees(np.arcsin(np.clip(G[:, 2] / np.linalg.norm(G, axis=1), -1, 1))); print(who, sc, 'eyes in the head: aside %.0f..%.0f, up %.0f..%.0f degrees (kept within 32 and 26)' % (az.min(), az.max(), el.min(), el.max())); az, el = np.clip(az, -32, 32), np.clip(el, -26, 26); out['eyes_rest_'], out['eyes_i'], out['eyes_c'] = e['v'], e['i'], e['c']; out['eyes_R'] = np.array([H.rot('z', np.radians(x)) @ H.rot('x', -np.radians(y)) for x, y in zip(az, el)])
    test = out['eyes_R'][0] @ np.array([0, -1., 0]); assert abs(np.degrees(np.arcsin(test[2])) - el[0]) < .5 and abs(np.degrees(np.arctan2(test[0], -test[1])) - az[0]) < .5, (test, az[0], el[0])
    # riders
    sub = lambda idx: dict(ref=body[r][idx].astype(float), all=body[:, idx]); cl = lambda n, s=1: dict(ref=X[n][r][::s].astype(float), all=X[n][:, ::s]); ring_ = lambda n, k_: np.repeat(np.arange(len(O[f'{who}_{n}_v']) // k_), k_); R = {}
    for q in 'lr': R['roll_' + q] = (inn(f'roll_{q}_v'), ring_('roll_' + q, 26), sub(m.part('lowerarm_' + q)), 40)
    if who == 'woman':
        R['band'] = (inn('band_v'), ring_('band', 26), cl('skirt'), 30); R['knot'] = (inn('knot_v'), 0 * ring_('knot', 1), cl('scarf'), 60); R['knot2'] = (inn('knot2_v'), 0 * ring_('knot2', 1), cl('shawl'), 60); f = inn('fringe_hair'); s4 = O['woman_fringe_hair'].shape; R['fringe'] = (f, np.repeat(np.arange(s4[0]) % 460, s4[1]), cl('shawl'), 10)
        for q in 'lr':
            Q, w_, flat = k.rig['boot_' + q]; bt = np.einsum('tbij,nj->tnbi', np.array(m.M[b:], float)[:, np.flatnonzero(w_.max(0) > 0)][..., :3], Q) if 0 else None; j = np.flatnonzero(w_.max(0) > 1e-4); bt = sum(w_[None, :, jj, None] * (np.einsum('tij,nj->tni', np.array(m.M[b:], float)[:, jj, :, :3], Q) + np.array(m.M[b:], float)[:, jj, None, :, 3]) for jj in j); l = O[f'woman_lace_{q}_hair']; R['lace_' + q] = (inn(f'lace_{q}_hair'), np.repeat(np.arange(l.shape[0]), l.shape[1]), dict(ref=bt[r], all=bt), 12)
    else:
        R['collar'] = (inn('collar_v'), ring_('collar', 26), cl('pullover'), 30); s_ = O['child_sock_G'].shape; R['sock'] = (inn('sock_G'), np.repeat(np.arange(s_[0]), s_[1]), sub(m.part('calf_l', 'foot_l', 'ball_l')), 60); O['child_sock_v'] = O['child_sock_G'].reshape(-1, 3); O['child_sock_f'] = np.concatenate([P.grid_faces(s_[0], s_[1])]); O['child_sock_uv'] = np.c_[np.tile(np.arange(s_[1]), s_[0]) * .0068, np.repeat(np.arange(s_[0]), s_[1]) * .0055]; O['child_sock_raw'] = np.full(s_[0] * s_[1], .2); O['child_sock_side'] = np.ones(s_[0] * s_[1])
    err = []
    for n, (v, grp, S, k_) in R.items(): M = ride(v, grp, S, k_); out[n + '_ride'], out[n + '_grp'], out[n + '_at'] = M, grp.astype(np.int32), v; q = np.einsum('nij,nj->ni', M[r][grp][..., :3], v) + M[r][grp][..., 3]; err.append(np.abs(q - v).max())
    print(who, sc, 'riders', list(R), 'largest error at the reference picture %.3f mm' % (max(err) * 1000))
    os.makedirs(f'{OUT}/move', exist_ok=True)
    for n in CLOTH[who]: x = X[n]; lo = x.min((0, 1)); sp = np.ptp(x, axis=(0, 1)); np.save(f'{OUT}/move/{sc}_{who}_{n}.npy', np.round((x - lo) / sp * 65535).astype(np.uint16)); out[n + '_lo'], out[n + '_sp'] = lo, sp
    out['mats'] = np.array(m.M[b:], 'f4'); out['place'] = np.r_[m.place.p, m.place.M.ravel()]; out['headbone'] = h.I['head']
    Q = {f'{who}:{a_}': x.astype('f4') if np.asarray(x).dtype == float else x for a_, x in out.items()}; Q.update(O); Q['film'] = film; print(who, sc, '%.0f s' % (time.time() - t0), flush=True); return Q


if __name__ == '__main__':
    sc = sys.argv[1]; os.makedirs(f'{OUT}/move', exist_ok=True); Q = person(sys.argv[2], sc); np.savez(f'{OUT}/move/{sc}_{sys.argv[2]}.npz', **Q); print('rig', sc, sys.argv[2], '%.0f MB' % (os.path.getsize(f'{OUT}/move/{sc}_{sys.argv[2]}.npz') / 1e6))
