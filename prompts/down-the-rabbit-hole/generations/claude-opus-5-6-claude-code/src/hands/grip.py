"""Find real contact between the skin and the jar (82 mm wide, 105 mm tall). Jar frame: Z up, label at -Y, origin bottom centre.
Writes cache/hands/grip.npz: hand matrices in the jar frame and finger angles. Right hand on the side, left hand (mirrored into right-hand terms) below."""
import numpy as np, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motion as mo
from scipy.optimize import least_squares
W = '/root/work/alice/cache/hands/'; a = np.load(W + 'low.npz'); H = mo.Hand(a); R, HT = .041, .105; n = len(a['v']); t0 = time.time()
v = a['v'] * .001; WT = a['WTS'].astype(float); w = np.zeros((n, len(H.names))); w[:, 3:] = WT[:, 2:]; w[:, 2] = WT[:, 1]; w /= w.sum(1, keepdims=True)
vis = v[:, 1] > -.02; N = a['NA']; dom = w.argmax(1)
S = np.random.default_rng(1).permutation(np.where(vis)[0])[:9000]; vS = v[S]; wS = w[S]; dS = dom[S]
pad = {}                                                              # palm side points of every segment
for d in mo.DIG:
    for k, b in enumerate(H.ch[d][1:], 1):
        loc = (vS - H.H[b]) @ H.A[b]; pad[b] = np.where((dS == b) & (loc[:, 2] < -.0005))[0]
palm = np.where((dS == 3) & (N[S][:, 2] < -.6) | (np.isin(dS, [H.ch[d][0] for d in mo.DIG[1:]]) & (N[S][:, 2] < -.6)))[0]


def sd(p):
    """signed distance to the jar, metres"""
    r = np.hypot(p[:, 0], p[:, 1]) - R; z = np.maximum(-p[:, 2], p[:, 2] - HT); return np.where((r > 0) & (z > 0), np.hypot(np.maximum(r, 0), np.maximum(z, 0)), np.maximum(r, z))


def softmin(x, k=2500.): m = x.min(); return m - np.log(np.exp(-k * (x - m)).mean() + 1e-9) / k * 0


def pose_of(Mh, fp):
    B = H.fingers(fp); M = [np.eye(4)] * len(H.names); M[3] = Mh; M[2] = Mh @ np.linalg.inv(H.loc[3]); M[1] = M[2] @ np.linalg.inv(H.loc[2]); M[0] = M[1] @ np.linalg.inv(H.loc[1])
    for i in range(4, len(M)): M[i] = M[H.par[i]] @ H.loc[i] @ H.mat(B[i], np.zeros(3))
    return M


def fp_of(q): return dict(thumb=tuple(q[:5]), index=tuple(q[5:9]), middle=tuple(q[9:13]), ring=tuple(q[13:17]), little=tuple(q[17:21]))


def hand_R(x):
    """azimuth of the palm from the label (0 = label side, + towards her right), roll about the radius, height, gap, lean"""
    az, roll, z, gap, lean, yaw = x; f = np.radians(az); rad = np.array([np.sin(f), -np.cos(f), 0]); tan = np.array([np.cos(f), np.sin(f), 0.])     # tan: towards the back of the jar
    Z = rad; Y = tan; X = np.cross(Y, Z); B = np.column_stack([X, Y, Z]) @ mo.rot('z', roll) @ mo.rot('x', lean) @ mo.rot('y', yaw); c = B @ np.array([-.004, .052, -.012]); return H.mat(B, rad * (R + gap) + np.array([0, 0, z]) - c)


def report(M, tag):
    p = H.skin(M, v, w); s = sd(p); s[~vis] = 9; out = []
    for d in mo.DIG:
        for b in H.ch[d][1:]: out.append('%s %.1f' % (H.names[b][:1] + H.names[b][-1], s[dom == b].min() * 1e3))
    print(tag, 'deepest %.2f mm' % (s.min() * 1e3), 'palm %.1f' % (s[np.isin(dom, [3] + [H.ch[d][0] for d in mo.DIG])].min() * 1e3), ' '.join(out), '%.0f s' % (time.time() - t0)); return p


def p_final(Mh, q): return H.skin(pose_of(Mh, fp_of(q)), vS, wS)


def solve(hand, x0, q0, sx, targ, z_in, extra=None, it=60):
    x0 = np.array(x0, float); q0 = np.array(q0, float); sq = np.array([14, 16, 9, 14, 14] + [16, 20, 14, 7] * 4, float); sx = np.array(sx, float)

    def res(u):
        x = x0 + u[:6] * sx; q = q0 + u[6:] * sq; p = H.skin(pose_of(hand(x), fp_of(q)), vS, wS); s = sd(p); r = []
        for b, ix in pad.items():
            m = s[ix].min(); t = targ.get(H.names[b], targ['*']); r.append((m - t) * 1e3 * (1.6 if H.names[b][-1] in '4' or H.names[b] == 'Thumb_3' else 1.))
        r.append((s[palm].min() - targ['palm']) * 1e3)
        r.append(np.sqrt(np.clip(-s - .0019, 0, None).mean()) * 400)    # nothing sinks in
        r += list(.35 * u); r += [.08 * max(0, a_ - b_) for a_, b_ in ((q[7], q[6] * .8 + 6), (q[11], q[10] * .8 + 6), (q[15], q[14] * .8 + 6), (q[19], q[18] * .8 + 6))]
        r += [.12 * min(0, q[i]) for i in (6, 7, 10, 11, 14, 15, 18, 19, 4)]
        r += [.15 * min(0, q[3] + 6), .15 * min(0, q[4])]
        if extra: r += extra(x, q, p)
        return np.array(r)
    s = least_squares(res, np.zeros(27), diff_step=.01, max_nfev=it); x = x0 + s.x[:6] * sx; q = q0 + s.x[6:] * sq; return hand(x), q, s.cost, p_final(hand(x), q)


tt = dS == H.ch['thumb'][-1]


def ex_R(x, q, p):                                                # thumb tip on the wall, below the rim, beside the label
    c = p[tt].mean(0); return [(np.degrees(np.arctan2(c[0], -c[1])) - 70) * .16, (c[2] - .072) * 220]


def press(M):
    """rest-space displacement of every vertex that lays the pressed skin flat on the jar, with the displaced flesh swelling out round the patch"""
    import scipy.sparse as sp
    p = H.skin(M, v, w); s = sd(p); hit = np.where(vis, np.clip(.00004 - s, 0, .004), 0); f = a['f']; e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]]); A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)); A.data[:] = 1; L = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
    r = np.hypot(p[:, 0], p[:, 1]); side = (r - R) > np.maximum(-p[:, 2], p[:, 2] - HT); g = np.where(side[:, None], np.column_stack([p[:, 0] / r, p[:, 1] / r, 0 * r]), np.column_stack([0 * r, 0 * r, np.sign(p[:, 2] - HT / 2)]))
    near = hit * 1.
    for _ in range(14): near = L @ near
    fn = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); N_ = np.column_stack([sum(np.bincount(f[:, k], fn[:, j], n) for k in range(3)) for j in range(3)]); N_ /= np.linalg.norm(N_, axis=1, keepdims=True); tang = N_ - g * (N_ * g).sum(1)[:, None]
    q = p + g * hit[:, None] + tang * (.9 * near)[:, None]; s2 = sd(q); q += g * np.where(vis & (s2 < .00004), .00004 - s2, 0)[:, None]; d = q - p
    T = np.stack([m @ i for m, i in zip(M, H.inv)])[:, :3, :3]; B = np.einsum('nb,bij->nij', w, T); out = np.linalg.solve(B, d[..., None])[..., 0]; print('pressed vertices', (hit > 0).sum(), 'deepest %.2f mm after %.3f mm' % (hit.max() * 1e3, sd(p + d)[vis].min() * 1e3)); return out


def hand_L(x):
    """palm up under the base; in mirrored terms the jar is mirrored too, so the label is still -Y"""
    yaw, px, py, gap, lean, tilt = x; f = np.radians(yaw); Y = np.array([-np.cos(f), np.sin(f), 0]); Z = np.array([0, 0, -1.]); B = np.column_stack([np.cross(Y, Z), Y, Z]) @ mo.rot('x', lean) @ mo.rot('y', tilt); c = B @ np.array([.002, .070, -.014]); return H.mat(B, np.array([px, py, -gap]) - c)


def one(job):
    kind, th, az, roll = job
    if kind == 'R': return (job,) + solve(hand_R, [az, roll, .046, .003, 0, 0], list(th) + [22, 34, 18, -8, 26, 38, 20, 0, 28, 38, 20, 6, 28, 36, 20, 12], [5, 6, .004, .003, 7, 7], {'*': -.0010, 'palm': -.0008}, True, ex_R, 45)
    return (job,) + solve(hand_L, [az, .002, .004, .002, -4, 0], [2, 4, 0, 4, 8, 2, 12, 6, -9, 3, 13, 7, 0, 3, 14, 7, 6, 1, 15, 8, 16], [6, .006, .006, .003, 6, 6], {'*': -.0009, 'palm': -.0008, 'Thumb_2': .006, 'Thumb_3': .010}, True, None, 45)


def solve_fixed(job):
    """hand frozen in the jar frame, only the fingers move; the thumb turns its pad to the wall"""
    side, Mh, q0 = job; q0 = np.array(q0, float); sq = np.array([14, 14, 22, 12, 12] + [12, 16, 10, 5] * 4, float); b3 = H.ch['thumb'][-1]; tz = .072

    def res(u):
        q = q0 + u * sq; M = pose_of(Mh, fp_of(q)); p = H.skin(M, vS, wS); s = sd(p); r = []
        for b, ix in pad.items():
            nm = H.names[b]; t = -.0010 if side == 'R' else {'Thumb_2': .006, 'Thumb_3': .010}.get(nm, -.0009); t = -.0014 if side == 'R' and nm == 'Thumb_3' else t
            r.append((s[ix].min() - t) * 1e3 * (2.2 if nm[-1] == '4' or nm == 'Thumb_3' else .8))
        r.append(np.sqrt(np.clip(-s - .0017, 0, None).mean()) * 500); r += list(.25 * u)
        r += [.08 * max(0, a_ - b_) for a_, b_ in ((q[7], q[6] * .8 + 6), (q[11], q[10] * .8 + 6), (q[15], q[14] * .8 + 6), (q[19], q[18] * .8 + 6))] + [.12 * min(0, q[i]) for i in (6, 7, 10, 11, 14, 15, 18, 19)]
        if side == 'R':
            R3 = M[b3][:3, :3] ; c = p[tt].mean(0); g = np.array([c[0], c[1], 0]) / np.hypot(c[0], c[1]); r += [6 * (1 - R3[:, 2] @ g), .10 * (q[4] - 13), .12 * min(0, q[3] + 6), .06 * max(0, abs(q[2]) - 38), .06 * max(0, q[1] - 66), (np.degrees(np.arctan2(c[0], -c[1])) - 68) * .08, (c[2] - tz) * 120]
        return np.array(r)
    s = least_squares(res, np.zeros(21), diff_step=.01, max_nfev=50); q = q0 + s.x * sq; R3 = pose_of(Mh, fp_of(q))[b3]; c = p_final(Mh, q)[tt].mean(0); g = np.array([c[0], c[1], 0]) / np.hypot(c[0], c[1])
    return side, s.cost, q, 'pad turned away from the wall by %.0f deg, thumb az %.0f z %.0f' % (np.degrees(np.arccos(np.clip(R3[:3, 2] @ g, -1, 1))), np.degrees(np.arctan2(c[0], -c[1])), c[2] * 1e3)


if __name__ == '__main__' and '--free' not in sys.argv:
    from multiprocessing import Pool
    JP = mo.jar_path(342); MX_ = np.diag([-1., 1, 1, 1]); MR = np.linalg.inv(JP[150]) @ mo.arms('take_jar', 'R')[150][3]; ML = np.linalg.inv(MX_ @ JP[150] @ MX_) @ mo.arms('take_jar', 'L')[150][3]
    F4 = [29, 15, 18, -8, 36, 17, 21, 1, 32, 25, 8, 5, 31, 15, 10, 13]
    J = [('R', MR, list(th) + F4) for th in ((-9, 60, 1, -7, 4), (-6, 56, 25, 4, 12), (-8, 60, -25, 4, 12), (4, 48, 34, 8, 14))] + [('L', ML, [2, 12, 6, -9, 3, 13, 7, 0, 3, 14, 7, 6, 1, 15, 8, 16])]
    J[-1] = ('L', ML, [2, 4, 0, 4, 8] + J[-1][2])
    with Pool(5) as P: O = P.map(solve_fixed, J, 1)
    for o in O: print(o[0], 'cost %.2f' % o[1], o[3], 'thumb', np.round(o[2][:5], 0))
    q = min([o for o in O if o[0] == 'R'], key=lambda o: o[1])[2]; qLs = O[-1][2]; report(pose_of(MR, fp_of(q)), 'right hand'); report(pose_of(ML, fp_of(qLs)), 'left hand'); print('angles', np.round(q, 0))
    np.savez(W + 'grip.npz', MR=MR, qR=q, ML=ML, qL=qLs, pressR=press(pose_of(MR, fp_of(q))), pressL=press(pose_of(ML, fp_of(qLs))))
elif __name__ == '__main__':
    from multiprocessing import Pool
    J = [('R', th, az, ro) for th in ((-4, 52, 14, 10, 18), (6, 44, 24, 12, 22), (-10, 44, 0, 18, 24), (0, 62, 6, 4, 14)) for az, ro in ((112, 4), (118, 14))] + [('L', None, 30, 0)]
    with Pool(6) as P: O = P.map(one, J, 1)
    OR = [o for o in O if o[0][0] == 'R']
    for o in OR: c = o[4][tt].mean(0); print(o[0][1:], 'cost %.2f thumb az %.0f z %.0f' % (o[3], np.degrees(np.arctan2(c[0], -c[1])), c[2] * 1e3), 'thumb', np.round(o[2][:5], 0))
    _, M, q, _, _ = min(OR, key=lambda o: o[3]); _, ML, qLs, _, _ = O[-1]
    p = report(pose_of(M, fp_of(q)), 'right hand'); report(pose_of(ML, fp_of(qLs)), 'left hand'); print('angles', np.round(q, 0))
    np.savez(W + 'grip.npz', MR=M, qR=q, ML=ML, qL=qLs, pressR=press(pose_of(M, fp_of(q))), pressL=press(pose_of(ML, fp_of(qLs))))
