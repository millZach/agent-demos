"""The old woman and the child: bodies (MakeHuman, CC0) in poses taken out of recordings of real people.
Own space of a person: metres, z = 0 is the deck, faces -Y, x > 0 is the person's left. World = place(yaw, x, y) on the balcony, deck z = 7.7."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_human as H
import people_rec
from people_human import E, unit, swing

DECK = 7.7
WHO = dict(
    woman=dict(gender=0., age=.90, muscle=.52, weight=.88, height=1.55, ideal=.35, race=(1, 0, 0), seed=11, wild=.55, squint=.5,
               face={'neck/neck-double-incr': .5, 'head/head-fat-incr': .25, 'nose/nose-volume-incr': .3, 'stomach/stomach-tone-decr': .6, 'torso/torso-scale-horiz-incr': .35, 'torso/torso-scale-depth-incr': .5, 'hip/hip-scale-horiz-incr': .4, 'hip/hip-scale-depth-incr': .5}),
    child=dict(gender=.6, age=.112, muscle=.45, weight=.42, height=1.15, ideal=.5, race=(1, 0, 0), seed=5, wild=.12, squint=.25))
SOLE = dict(woman=.022, child=0.)
BONE = dict(pelvis='Hips', spine_01='LowerBack', spine_02='Spine', spine_03='Spine1', neck_01='Neck', head='Head',
            clavicle_l='LeftShoulder', upperarm_l='LeftArm', lowerarm_l='LeftForeArm', hand_l='LeftHand', thigh_l='LeftUpLeg', calf_l='LeftLeg', foot_l='LeftFoot', ball_l='LeftToeBase',
            clavicle_r='RightShoulder', upperarm_r='RightArm', lowerarm_r='RightForeArm', hand_r='RightHand', thigh_r='RightUpLeg', calf_r='RightLeg', foot_r='RightFoot', ball_r='RightToeBase')
NEXT = dict(upperarm='lowerarm', lowerarm='hand', hand='middle_01', thigh='calf', calf='foot')
RNEXT = dict(Arm='ForeArm', ForeArm='Hand', Hand='HandIndex1', UpLeg='Leg', Leg='Foot')


def zrot(a): return H.rot('z', a)


def flip(rec):
    """The same recording seen in a mirror: left and right change places."""
    if getattr(rec, 'flipped', 0): return rec
    import copy
    m = copy.copy(rec); X = np.diag([-1., 1, 1]); m.flipped = 1
    sw = [rec.I[n.replace('Left', '#').replace('Right', 'Left').replace('#', 'Right') if not n.startswith(('LHip', 'RHip', 'LThumb', 'RThumb')) else ('R' if n[0] == 'L' else 'L') + n[1:]] for n in rec.names]
    m.P = (rec.P @ X)[:, sw]; m.R = (X @ rec.R @ X)[:, sw]; m.rest = (rec.rest @ X)[sw]
    return m


class Pose:
    """one moment of a recording on one body"""
    def __init__(s, h, who, rec, t, mirror=False):
        s.h, s.who = h, who
        r = people_rec.Rec(rec) if isinstance(rec, str) else rec
        if mirror: r = flip(r)
        s.r, k = r, int(round(t * r.fps)); s.k = k
        face = lambda q: np.arctan2(*(r.P[q, r.I['LeftUpLeg']] - r.P[q, r.I['RightUpLeg']])[[1, 0]])       # 0 = facing -Y
        z0, zk = zrot(-face(0)), zrot(-face(k))
        for n, j in BONE.items():                                       # the first picture of every file is a T: line our body up with it
            i = r.I[j]; W = zk @ r.R[k, i] @ r.R[0, i].T @ z0.T
            Q = np.eye(3); b = n.split('_')[0]
            if b in NEXT:
                a = NEXT[b] + n[-2:]
                d0 = h.J[h.I[a]] - h.J[h.I[n]]
                side = j[:4] if j.startswith('Left') else 'Right'
                e = r.I[side + RNEXT[j[len(side):]]]
                Q = swing(d0, z0 @ (r.P[0, e] - r.P[0, i]))
            h.glob(n, W @ Q)
        B = r.P[k] - (r.P[k, r.I['LeftUpLeg']] + r.P[k, r.I['RightUpLeg']]) / 2
        s.B = B @ zk.T                                                   # joints of the recording seen from its hips, facing -Y
        s.leg = (np.linalg.norm(h.J[h.I['calf_l']] - h.J[h.I['thigh_l']]) + np.linalg.norm(h.J[h.I['foot_l']] - h.J[h.I['calf_l']])) / (np.linalg.norm(r.rest[r.I['LeftLeg']] - r.rest[r.I['LeftUpLeg']]) + np.linalg.norm(r.rest[r.I['LeftFoot']] - r.rest[r.I['LeftLeg']]))

    def add(s, **deg):
        """small extra turns in degrees (x = forward), e.g. the stoop of an old back"""
        s.h.L = list(s.h.L)
        for n, e in deg.items(): i = s.h.I[n]; s.h.L[i] = s.h.L[i] @ E(*e)
        s.h.fk(); return s

    def stand(s, feet=None, drop=.004, sole=None, toes=None):
        """both feet flat on the deck, where the recording has them (feet = {side: (x, y)} moves them)"""
        h, r = s.h, s.r; sole = SOLE[s.who] if sole is None else sole
        A, F = {}, {}
        for q, n in (('l', 'Left'), ('r', 'Right')):
            f, t = s.B[r.I[n + 'Foot']], s.B[r.I[n + 'ToeBase']]
            d = unit((t - f) * [1, 1, 0]); b = h.J[h.I['ball_' + q]] - h.J[h.I['foot_' + q]]
            a = np.arctan2(d[1], d[0]) - np.arctan2(b[1], b[0])
            if toes and q in toes: a = np.radians(toes[q]) + np.arctan2(-1, 0) - np.arctan2(b[1], b[0])
            F[q] = zrot(a)
            p = f * s.leg
            if feet and q in feet: p = np.array([*feet[q], 0.]) - F[q] @ (b * [1, 1, 0]) * .5              # given is the middle of the foot
            A[q] = np.array([p[0], p[1], h.J[h.I['foot_' + q]][2] + sole])
        mid = (h.P[h.I['thigh_l']] + h.P[h.I['thigh_r']]) / 2
        h.root = h.root - mid; h.fk()                                    # hips over (0, 0)
        up = -min(s.B[r.I['LeftFoot']][2], s.B[r.I['RightFoot']][2]) * s.leg + min(A['l'][2], A['r'][2]); z = up
        for q in 'lr':
            T = h.P[h.I['thigh_' + q]]; L = np.linalg.norm(h.J[h.I['calf_' + q]] - h.J[h.I['thigh_' + q]]) + np.linalg.norm(h.J[h.I['foot_' + q]] - h.J[h.I['calf_' + q]])
            z = min(z, A[q][2] + np.sqrt(max((.995 * L) ** 2 - ((T - A[q])[:2] ** 2).sum(), .01)) - T[2])
        h.root = h.root + [0, 0, z - drop]; h.fk()
        for q in 'lr':
            pole = h.P[h.I['calf_' + q]] - (h.P[h.I['thigh_' + q]] + h.P[h.I['foot_' + q]]) / 2 + np.array([0, -.03, 0])
            h.limb('thigh_' + q, 'calf_' + q, 'foot_' + q, A[q], pole, .9995); h.glob('foot_' + q, F[q]); h.set(**{'ball_' + q: (0, 0, 0)})
        s.feet = A; return s

    def grip(s, q, at, along, thumb_up=None, curl=(.8, .84, .87, .9), thumb=.7, depth=.030, back=.072, palm=None, lift=0.):
        """hand closes round a rope through `at` running along `along`; the elbow stays where the recording has it"""
        h = s.h; k = h.k / .1; sh, el, wr = (h.P[h.I[n + q]] for n in ('upperarm_', 'lowerarm_', 'hand_'))
        pole = el - (sh + wr) / 2 + np.array([0, 0, lift]); d = unit(along); fore = unit(np.asarray(at) - el)
        up = unit(thumb_up) if thumb_up is not None else None
        # the palm looks where the recording has it, turned until the rope can lie across it
        i = h.I['hand_' + q]; g = h.G[i]; w = h.J[i]
        n0 = unit(np.cross(h.J[h.I['index_01_' + q]] - w, h.J[h.I['pinky_01_' + q]] - w)) * (1 if q == 'r' else -1)
        n = unit(g @ n0 if palm is None else palm); n = unit(n - d * (n @ d)); f = np.cross(d, n); f = f if f @ fore > 0 else -f
        g_ = fore - n * (fore @ n); a = np.arctan2(np.cross(f, g_) @ n, f @ g_); a = np.sign(a) * min(np.radians(38), abs(a) * .62); f = H.axang(n, a) @ f       # a rope lies slantwise across the palm
        at = np.asarray(at, float)
        for _ in range(3):
            wrist = at - n * depth * k - f * back * k
            h.limb('upperarm_' + q, 'lowerarm_' + q, 'hand_' + q, wrist, pole)
        h.hand(q, f, n); h.curl(q, curl, thumb); s.reach = getattr(s, 'reach', {}); s.reach[q] = h.reach; return s

    def hand(s, q, at, fingers, palm, curl=.25, thumb=.3, depth=.0, back=.09):
        """palm laid on a place"""
        h = s.h; k = h.k / .1; sh, el, wr = (h.P[h.I[n + q]] for n in ('upperarm_', 'lowerarm_', 'hand_'))
        pole = el - (sh + wr) / 2; f, n = unit(fingers), unit(palm); n = unit(n - f * (n @ f))
        h.limb('upperarm_' + q, 'lowerarm_' + q, 'hand_' + q, np.asarray(at, float) - f * back * k - n * depth * k, pole); h.hand(q, f, n); h.curl(q, curl, thumb); s.reach = getattr(s, 'reach', {}); s.reach[q] = h.reach; return s

    def rest_hand(s, q, at, palm, bias=(0, 0, 0), curl=.3, thumb=.35, depth=.012, back=.085):
        """hand laid on or over something, the wrist nearly straight: the fingers go on where the forearm points, plus a little bias"""
        h = s.h; k = h.k / .1; sh, el, wr = (h.P[h.I[n + q]] for n in ('upperarm_', 'lowerarm_', 'hand_')); pole = el - (sh + wr) / 2; at = np.asarray(at, float); f = unit(at - el)
        for _ in range(6):
            n = unit(palm); n = unit(n - f * (n @ f)); h.limb('upperarm_' + q, 'lowerarm_' + q, 'hand_' + q, at - f * back * k - n * depth * k, pole); f = unit(unit(h.P[h.I['hand_' + q]] - h.P[h.I['lowerarm_' + q]]) + np.asarray(bias, float))
        n = unit(palm); h.hand(q, f, unit(n - f * (n @ f))); h.curl(q, curl, thumb); s.reach = getattr(s, 'reach', {}); s.reach[q] = h.reach; return s

    def look(s, at, share=.45, most=55):
        """head towards a place: the neck takes a share"""
        h = s.h
        for n, k in (('neck_01', share), ('head', 1.)):
            i = h.I[n]; f = h.G[h.I['head']] @ np.array([0, -1., 0]); e = h.P[h.I['head']] + h.G[h.I['head']] @ np.array([0, -.08, .08]) * h.k / .1
            w = H.logm(swing(f, unit(np.asarray(at) - e))) * k; a = np.degrees(np.linalg.norm(w)); w = w * min(1, most / max(a, 1e-6))
            h.glob(n, H.expm(w) @ h.G[i]) if n == 'head' else s._neck(w)
        return s

    def _neck(s, w): h = s.h; i, j = h.I['neck_01'], h.I['head']; h.glob('neck_01', H.expm(w) @ h.G[i])

    def state(s): return list(s.h.L), s.h.root.copy()


def tpose(h, spread=4.):
    """arms level: the clothes are put on like this"""
    h.L = [np.eye(3)] * len(h.N); h.root = np.zeros(3); h.fk()
    for q, m in (('l', 1), ('r', -1)):
        S = h.P[h.I['upperarm_' + q]]; h.limb('upperarm_' + q, 'lowerarm_' + q, 'hand_' + q, S + [m * 2., -.02, -.02], [0, 1, -.3], .999); h.hand(q, (m, 0, 0), (0, 0, -1)); h.set(**{'thigh_' + q: (0, -m * spread, 0)})
    z = h.body()[:13380][:, 2].min(); h.root = np.array([0, 0, -z]); h.fk(); return list(h.L), h.root.copy()


def between(h, A, B, k):
    (La, ra), (Lb, rb) = A, B
    h.L = [a @ H.expm(H.logm(a.T @ b) * k) for a, b in zip(La, Lb)]; h.root = np.asarray(ra) * (1 - k) + np.asarray(rb) * k; return h.fk()


def human(who): return H.Human(**WHO[who])


class Place:
    """person's own space <-> world"""
    def __init__(s, x, y, az): s.p = np.array([x, y, DECK]); s.M = zrot(np.radians(az))               # az 0: looks to -Y, -90: looks to -X, 180: +Y
    def out(s, v): return np.asarray(v) @ s.M.T + s.p
    def inn(s, v): return (np.asarray(v, float) - s.p) @ s.M
    def dir(s, v): return np.asarray(v, float) @ s.M
