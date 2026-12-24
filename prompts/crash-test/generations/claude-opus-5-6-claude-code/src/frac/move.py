"""Where every piece of the glass, wood and ice zones is at scene second t. Any frame can be drawn alone, forwards and backwards.
z = Zone('glass'); P, N = z.at(t)   -> world positions and normals of all vertices (hidden cut faces are folded into a point)
Two layers: plan(t) is a closed formula, how the car breaks and where the pieces would fly if nothing were in their way. frac/hit.py lets all of them collide with each other and with everything solid, and moves the dummy; what that changes is read from cache/frac/hit_*.npy and added here.
After 40 s everything runs the same road backwards (clock.there)."""
import sys, os, json, zlib; sys.path.insert(0, '/work/crash/src')
import numpy as np, clock as ck
ROOT = '/work/crash'; f4 = np.float32
_x = np.linspace(1.5, 34.5, 6601); _cx = ck.crush(_x)
def tcrush(x): return np.interp(x, _cx, _x)                                   # when the crush reaches car x
_y = np.linspace(40.9, 47.5, 1321); _cy = ck.crush(_y)[::-1]
def tback(x): return np.interp(x, _cy, _y[::-1])                             # when the repair passes car x
_ph = np.linspace(1e-4, np.pi * .98, 800); _si = np.sin(_ph) / _ph
def bend_for(f): return 2.6 * np.tanh(1.55 * (1 - np.asarray(f)))              # tip angle of a splinter when the part f of its length is left
def g(u, k): u = np.maximum(u, 0); return np.where(k < 1e-4, u, (1 - np.exp(-k * u)) / np.maximum(k, 1e-4))        # distance flown with drag
def nrm(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
def qrot(w):                                                                  # rotation vector -> quaternion
    a = np.linalg.norm(w, axis=-1, keepdims=True); h = a / 2; return np.concatenate([np.cos(h), w * np.where(a > 1e-8, np.sin(h) / np.maximum(a, 1e-8), .5)], -1)
def qmul(a, b):
    w, x, y, z = np.moveaxis(a, -1, 0); W, X, Y, Z = np.moveaxis(b, -1, 0); return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], -1)
def qmat(q):
    w, x, y, z = np.moveaxis(q, -1, 0); return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(*q.shape[:-1], 3, 3)
def qv(q, v): u = q[..., 1:]; t = 2 * np.cross(u, v); return v + q[..., :1] * t + np.cross(u, t)
def slerp1(q, k, keep=False):                                                # towards no rotation: k = 0 q, k = 1 none. keep: the caller has chosen the side, so that a piece near half a turn does not change its way
    q = q if keep else np.where(q[..., :1] < 0, -q, q); a = 2 * np.arccos(np.clip(q[..., :1], -1, 1)); s = np.maximum(np.sin(a / 2), 1e-7); ax = q[..., 1:] / s; return qrot(ax * a * (1 - k[..., None]))
EX = np.array([1., 0, 0])
def _path(keys):
    """smoothed keys, like the head's in src/clock.py: function of the film second -> metres x y z, degrees yaw nod tilt"""
    K = np.array(keys, float); f = np.arange(15., 41., 1 / 120); w = np.exp(-(np.arange(-90, 91) / 120) ** 2 / 2 / .20 ** 2); w /= w.sum(); S = np.stack([np.convolve(np.pad(ck.pchip(K[:, 0], K[:, i])(f), 90, 'edge'), w, 'valid') for i in range(1, 7)], 1); return lambda t: np.array([np.interp(t, f, S[:, i]) for i in range(6)])
#             bursts: cracks shoot ahead at these moments (s after the zone begins), reach (m) ahead of the crush
CFG = dict(glass=dict(unit='l1', burst=[-.9, 0., .8, 1.6, 2.4, 3.4, 4.3, 5.2, 6.1, 6.8], reach=[.06, .06, .07, .08, .48, .30, .34, .30, .34, .30], rel=(12, 50), out=(.030, .16), drift=(.25, 1.0), spin=.34, apart2=.020, apart3=.030, t2=(.15, 1.1), t3=(.3, 2.8), drag=.05, gap=(.0005, .00035, .0002), free=(.80, .30)),
           ice=dict(unit='l1', burst=[-1.5, -.8, 0., .8, 1.7, 2.6, 3.5, 4.4], reach=(.20, .56), rel=(5, 20), out=(.035, .20), drift=(-.10, .75), spin=.26, apart2=.032, apart3=.030, t2=(.25, 1.5), t3=(.6, 3.0), drag=.05, gap=(.0010, .0007, .0004), free=(.88, .30)),
           wood=dict(unit='leaf', burst=None, reach=(.02, .10), rel=(28, 105), out=(.020, .13), drift=(.2, .9), spin=.40, apart2=0, apart3=0, t2=(0, 0), t3=(0, 0), drag=.06, gap=(.0003, .0003, .0002), free=(.66, .28)))
#             a few pieces fly past the lens, softly out of focus: how many, first and last pass (s), distance to the lens (m), size (radius, m)
HERO = dict(glass=(26, 10.9, 16.2, (.28, .62), (.011, .040)), ice=(9, 24.3, 29.0, (.45, .85), (.022, .075)))
class Zone:
    def __init__(s, name, folder='frac', hit=True):
        d = np.load(f'{ROOT}/cache/{folder}/{name}.npz'); s.J = json.load(open(f'{ROOT}/cache/{folder}/{name}.json')); s.name = name; c = s.c = CFG[name]
        s.V, s.N, s.T, s.cls, s.mat, s.frag = d['V'], d['N'], d['T'], d['cls'], d['mat'], d['frag']; fc = s.fc = d['fc'].astype(float); n = s.n = len(fc); s.obj = d['obj']; l1, l2 = d['l1'], d['l2']; O = s.J['objects']; r = s.r = np.random.default_rng(zlib.crc32(name.encode()))
        lo, hi = np.full((n, 3), 9e9), np.full((n, 3), -9e9); np.minimum.at(lo, s.frag, s.V); np.maximum.at(hi, s.frag, s.V); s.lo, s.hi = lo, hi; s.rad = np.linalg.norm(hi - lo, axis=1) / 2; vol = np.maximum(d['fv'], 1e-10)
        sheet = np.array([o['sheet'] for o in O])[s.obj]; grp = np.array([o['group'] or '-' for o in O]); s.dummy = np.isin(grp, ('dummy', 'peg'))[s.obj]; s.sheet = sheet
        # outward direction of every piece: normal of its skin (y, z only), else away from the middle of the car
        on = np.zeros((n, 3)); m = s.cls == 0; np.add.at(on, s.frag[m], s.N[m]); mid = np.array([0, 0, .52]); rad = fc - mid; rad[:, 0] = 0; rho = np.hypot(rad[:, 1] / 1.0, np.where(rad[:, 2] > 0, rad[:, 2] / .55, rad[:, 2] / .40)); s.rho = rho
        def group(ix, w=None):                                                # centre, x range, outward of groups of pieces
            k = ix.max() + 1; W = np.bincount(ix, vol, k); C = np.stack([np.bincount(ix, vol * fc[:, i], k) for i in range(3)], 1) / W[:, None]; a, b = np.full(k, 9e9), np.full(k, -9e9); np.minimum.at(a, ix, lo[:, 0]); np.maximum.at(b, ix, hi[:, 0]); o = np.stack([np.bincount(ix, on[:, i], k) for i in range(3)], 1); return C, a, b, o
        C1, a1, b1, o1 = group(l1); C2, a2, b2, o2 = group(l2); s.C1, s.C2 = C1[l1], C2[l2]
        if c['unit'] == 'leaf': ui = np.arange(n); s.CU, A, B, OU = fc, lo[:, 0], hi[:, 0], on
        else: ui = l1; s.CU, A, B, OU = C1[l1], a1[l1], b1[l1], o1[l1]
        s.ui = ui; k = ui.max() + 1; R = lambda *sh: r.random((k, *sh))[ui]; Rn = lambda *sh: r.normal(size=(k, *sh))[ui]           # one random number per unit
        s.A, s.B = A.astype(float), B.astype(float); L = np.maximum(s.B - s.A, .01); s.L = L
        o = OU.copy(); o[:, 0] = 0; weak = np.linalg.norm(o, axis=1) < .35 * np.linalg.norm(OU, axis=1) + 1e-6; o = nrm(o); ra = nrm(np.where(rho[:, None] > .05, rad, Rn(3) * [0, 1, 1])); o = np.where((weak | ~sheet)[:, None], nrm(ra + .5 * Rn(3) * [0, 1, 1]), nrm(o + .28 * Rn(3) * [0, 1, 1]))
        flip = (o * ra).sum(1) < -.2; o = np.where((flip & (rho > .35))[:, None], -o, o); s.out = o; s.lat = np.cross(EX, o)                  # hinge axis: the front tip swings outwards
        skin = rho > .68; free = R() < np.where(skin, *c['free']); s.free = free
        s.hinge = sheet & (L > .05)                                                                                                     # sheets fold out, solid lumps crumble at the front
        # times. ta: crush reaches the front edge; tb: the rear edge; tr: the piece tears off
        jit = R() * .35; s.ta = tcrush(s.A) - jit * .6; s.tb = np.maximum(tcrush(s.B), s.ta + .15); th = np.radians(c['rel'][0] + (c['rel'][1] - c['rel'][0]) * R()); 
        if c['unit'] == 'leaf': fr = 1 - np.arctanh(np.clip(th / 2.6, 0, .9)) / 1.55
        else: fr = 1 - th / (np.pi / 2 * .96)
        s.tr = np.where(free, np.interp(np.clip(s.B - fr * L, s.A, s.B), _cx, _x), s.tb); s.tr = np.where(s.hinge, np.maximum(s.tr, s.ta + .05), tcrush(np.maximum(fc[:, 0] - s.rad * .5, lo[:, 0])) - jit * .5)
        # long pieces: they stay with the car until the break is nearly through them, otherwise they would slide out through panels that are still whole. The longest (strips of up to a metre) are eaten up by the break from the front
        lone = ~s.hinge & ~s.dummy & (name != 'glass'); long = s.hi[:, 0] - s.lo[:, 0]; s.eaten = lone & (long > .45); s.tr = np.where(lone & (long > .12), np.maximum(s.tr, tcrush(s.hi[:, 0] - .10)), s.tr); s.tr[s.eaten] = 99.; s.park = s.hi[:, 0] + ck.D(tcrush(s.hi[:, 0]))
        z0 = ck.ZONE[name][3]
        # cracks before anything moves
        if c['burst']:
            T = z0 + np.array(c['burst']); reach = np.array(c['reach']) if len(c['reach']) == len(T) else r.uniform(*c['reach'], len(T)); X = ck.crush(T) + reach; X = np.maximum.accumulate(X); far = s.CU[:, 0] + .07 * Rn(); i = np.minimum(np.searchsorted(X, far), len(T) - 1); s.tc1 = np.minimum(T[i] + np.maximum(far - ck.crush(T[i]), 0) * .45 + R() * .05, s.tr - .05)
        else: s.tc1 = s.ta - .2 - .5 * R()
        q = lambda ix: r.random(ix.max() + 1)[ix]; qn = lambda ix, m: r.normal(size=(ix.max() + 1, m))[ix]
        s.t2 = np.maximum(s.tr + c['t2'][0] + (c['t2'][1] - c['t2'][0]) * q(l2), s.tc1); s.t3 = np.maximum(s.t2, s.tr) + c['t3'][0] + (c['t3'][1] - c['t3'][0]) * r.random(n) ** 1.6; s.tc2 = s.tc1 + (.05 + .9 * q(l2)) * (np.maximum(s.tr - s.tc1, .1)); s.tc3 = s.tc2 + (.1 + .9 * r.random(n)) * np.maximum(s.t3 - s.tc2, .1) * .8
        if c['unit'] == 'leaf': s.t2 = s.t3 = s.tc2 = s.tc3 = s.tc1
        lone = ~s.hinge; s.t2 = np.where(lone, s.tr, s.t2); s.t3 = np.where(lone, s.tr, s.t3); s.tc3 = np.where(lone, np.minimum(s.tc3, s.tr - .02), s.tc3); s.tc2 = np.where(lone, np.minimum(s.tc2, s.tc3), s.tc2)
        # speeds (metres per film second)
        sp = c['out'][0] * (c['out'][1] / c['out'][0]) ** (R() ** 1.5); vx = -.125 * (c['drift'][0] + (c['drift'][1] - c['drift'][0]) * R()); tan = np.cross(o, EX) * Rn(1) * .3
        s.v = np.where(free[:, None], o * sp[:, None] + tan * sp[:, None] + EX * vx[:, None], o * sp[:, None] * .22 + EX * -.05); s.k = np.where(free, c['drag'], 1.6); s.w = Rn(3) * c['spin'] * np.where(free, 1, .15)[:, None] / (1 + (s.rad if c['unit'] == 'leaf' else .5 * L) * 3)[:, None]
        s.d2 = nrm(s.C2 - s.CU + 1e-6) * c['apart2'] * (.3 + 1.4 * q(l2))[:, None] + qn(l2, 3) * c['apart2'] * .35; s.w2 = qn(l2, 3) * c['spin'] * .5; s.d3 = nrm(fc - s.C2 + 1e-6) * c['apart3'] * (.2 + 1.6 * r.random(n))[:, None] + r.normal(size=(n, 3)) * c['apart3'] * .4; s.w3 = r.normal(size=(n, 3)) * c['spin'] * .9 / (1 + s.rad[:, None] * 12)
        trap = ~free; s.d2[trap] *= .4; s.d3[trap] *= .45; s.w2[trap] *= .3; s.w3[trap] *= .5
        if lone.any():                                                          # lumps: every splinter leaves by itself
            m = lone; sp3 = c['out'][0] * .6 * (c['out'][1] / c['out'][0]) ** (r.random(n) ** 2.2); d = nrm(ra + .55 * r.normal(size=(n, 3))); s.d3[m] = (d * sp3[:, None] * np.where(rho > .5, 1, .55)[:, None])[m]; s.d2[m] = 0; s.v[m] = 0; s.w[m] = 0; s.w2[m] = 0
        s.bent = s.hinge & ~s.dummy if c['unit'] == 'leaf' else np.zeros(n, bool)          # these curl like a spring, all others stay stiff
        if c['unit'] == 'leaf': s._finer()
        if s.dummy.any(): s._dummy(O, r)
        s.vh = None; s._heroes()
        s.th = tback(fc[:, 0]) - .05
        # bent splinters need numbers per vertex
        f = s.frag; s.level = np.where(s.cls >= 4, s.cls - 3, 0)
        if c['unit'] == 'leaf': H = np.stack([s.B, s.CU[:, 1], s.CU[:, 2]], 1); e = s.V - H[f]; s.vs = np.maximum(-e[:, 0], 0); s.vo = (e * o[f]).sum(1); s.vl = (e * s.lat[f]).sum(1); s.H = H; s.no, s.nl, s.nx = (s.N * o[f]).sum(1), (s.N * s.lat[f]).sum(1), s.N[:, 0]; s.phir = th
        s.hold = np.where(s.hinge & ~s.bent, np.clip((s.B - fc[:, 0]) / s.L, 0, 1) ** 1.3, 1.)          # a leaf of a sheet that folds out but still hangs on the car gives way less the nearer it is to its hinge
        s.hit = None; h0 = f'{ROOT}/cache/{folder}/hit' + os.environ.get('HIT', ''); h = f'{h0}_{name}'          # HIT=_x: another version of the collisions, for tests
        if hit and os.path.exists(h + '_d.npy'): s.hit = (np.load(h + '_d.npy', mmap_mode='r'), np.load(h + '_q.npy', mmap_mode='r'), *json.load(open(h0 + '.json'))[:2])
        s.small = np.load(h + '_s.npy', mmap_mode='r') if s.hit and os.path.exists(h + '_s.npy') else None          # pieces ground down deep inside the heap
        h = h0 + '_dummy.npz'; s.body = dict(np.load(h)) if hit and name == 'wood' and os.path.exists(h) else None; s.first = 99.          # first: when something moves the dummy for the first time
        if s.body is not None:
            b = s.body; T = float(b['t0']) + np.arange(len(b['p'])) / float(b['fps']); e = b['p'] - np.array([c for _, _, c in s.parts]); e[:, :, 0] -= ck.D(T)[:, None]; m = np.abs(e).max((1, 2)) > 3e-4
            if m.any(): s.first = float(T[m.argmax()])
    def _finer(s, turn=.15, least=.004):
        """faces that reach far along a splinter cannot follow its curl: they would stay straight between tip and root like a bowstring. They are halved until none spans more than `turn` radians. Both faces at an edge are cut alike, so nothing opens"""
        # on the inside of a few panels the normals point into the wood, which draws them black: turn those round (only for the shading, the paths were worked out before)
        q = s.V.astype(float)[s.T]; g_ = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); w = sum(np.bincount(s.T[:, i], (g_ * s.N[s.T[:, i]]).sum(1), len(s.V)) for i in range(3)); s.N = np.where(((w < -1e-10) & (s.sheet & ~s.dummy)[s.frag])[:, None], -s.N, s.N)
        k = np.where(s.bent, bend_for(np.clip((s.B - ck.crush(s.tr)) / s.L, .02, 1)) / s.L, 0.); V, N, cl, fr = s.V, s.N, s.cls, s.frag; b = s.bent[fr[s.T[:, 0]]]; T, mt = s.T[b], s.mat[b]
        for _ in range(12):
            x = V[:, 0][T].astype(float); e = np.abs(x - x[:, [1, 2, 0]]); cut = (e * k[fr[T[:, 0]]][:, None] > turn) & (e > least); num = cut.sum(1)
            if not num.any(): break
            i, j = T, T[:, [1, 2, 0]]; key = np.minimum(i, j).astype(np.int64) * len(V) + np.maximum(i, j); u, inv = np.unique(key[cut], return_inverse=True); p, q = u // len(V), u % len(V); M = np.full(T.shape, -1, np.int64); M[cut] = len(V) + inv
            V = np.concatenate([V, ((V[p].astype(float) + V[q]) / 2).astype(V.dtype)]); N = np.concatenate([N, nrm(N[p].astype(float) + N[q]).astype(N.dtype)]); cl = np.concatenate([cl, cl[p]]); fr = np.concatenate([fr, fr[p]]); new, own = [T[num == 0]], [np.nonzero(num == 0)[0]]
            def turned(h, r): h = np.nonzero(h)[0]; c = (r[h][:, None] + np.arange(3)) % 3; return h, np.take_along_axis(T[h], c, 1), np.take_along_axis(M[h], c, 1)          # corners and middles, begun at edge r
            h, a, m = turned(num == 1, cut.argmax(1)); new += [np.stack([a[:, 0], m[:, 0], a[:, 2]], 1), np.stack([m[:, 0], a[:, 1], a[:, 2]], 1)]; own += [h] * 2
            h, a, m = turned(num == 2, (cut.argmin(1) + 1) % 3); new += [np.stack([m[:, 0], a[:, 1], m[:, 1]], 1), np.stack([a[:, 0], m[:, 0], m[:, 1]], 1), np.stack([a[:, 0], m[:, 1], a[:, 2]], 1)]; own += [h] * 3
            h, a, m = turned(num == 3, np.zeros(len(T), int)); new += [np.stack([a[:, 0], m[:, 0], m[:, 2]], 1), np.stack([m[:, 0], a[:, 1], m[:, 1]], 1), np.stack([m[:, 2], m[:, 1], a[:, 2]], 1), m]; own += [h] * 4
            T = np.concatenate(new).astype(s.T.dtype); mt = mt[np.concatenate(own)]
        T, mt, o = np.concatenate([s.T[~b], T]), np.concatenate([s.mat[~b], mt]), np.argsort(fr, kind='stable'); to = np.empty(len(o), T.dtype); to[o] = np.arange(len(o)); q = np.argsort(fr[T[:, 0]], kind='stable')          # points and faces stay sorted by piece
        s.V, s.N, s.T, s.cls, s.frag, s.mat = V[o], N[o], to[T[q]], cl[o], fr[o], mt[q]
    # the dummy: 15 stiff parts, held together by pegs. frac/hit.py moves them: they ride along with the car until something hits them
    NEAR = dict(wrist='hand', elbow='upper_arm', shoulder='upper_arm', knee='shin', hip='thigh', neck='neck', chest='abdomen', abdomen='pelvis')          # which part keeps the peg
    def _dummy(s, O, r):
        i = s.di = np.nonzero(s.dummy)[0]; nm = [O[s.obj[k]]['name'].lower() for k in i]; G = {}; W = np.maximum(s.rad[i], .002) ** 3; s.pegs = {}
        def of(n):
            e = n[-2:] if n[-2:] in ('_l', '_r') else ''
            for a, b in (('disc_temple', 'head'), ('eye', 'head'), ('head', 'head'), ('disc_shoulder', 'chest'), ('chest', 'chest'), ('neck', 'neck'), ('forearm', 'forearm' + e), ('arm_screw', 'upper_arm' + e), ('thigh', 'thigh' + e)):
                if n.startswith(a): return b
            return s.NEAR[n.split('_')[1]] + (e if n.split('_')[1] in ('wrist', 'elbow', 'shoulder', 'knee', 'hip') else '') if n.startswith('peg') else n
        for k, n in enumerate(nm): G.setdefault(of(n), []).append(k)
        for k, n in enumerate(nm):
            if n.startswith('peg'): s.pegs[n] = s.fc[i[k]]
        s.parts = [(n, np.array(ks), (s.fc[i[ks]] * W[ks][:, None]).sum(0) / W[ks].sum()) for n, ks in sorted(G.items())]
        # the collisions counted the round target with the chest, but it sits on the upper arm: here it rides on the arm, otherwise the arm turns through it
        at = {n: j for j, (n, _, _) in enumerate(s.parts)}; s.glue = [(k, at['upper_arm' + n[-2:]]) for k, n in enumerate(nm) if n.startswith('disc_shoulder') and 'upper_arm' + n[-2:] in at]
        # the pin in a wrist sits in the hand and reaches into the forearm. When the wrist bends, its far half breaks off instead of coming out through the side of the forearm
        s.pins = []
        for e in ('_l', '_r'):
            if not {'hand' + e, 'forearm' + e} <= set(at) or 'peg_wrist' + e not in nm: continue
            own = lambda n: np.nonzero(np.isin(s.frag, i[s.parts[at[n]][1]]))[0]; a = nrm(s.parts[at['forearm' + e]][2] - s.parts[at['hand' + e]][2]); kp = i[nm.index('peg_wrist' + e)]; v = np.nonzero(s.frag == kp)[0]; hv = own('hand' + e); hv = hv[s.frag[hv] != kp]
            end = ((s.V[hv] @ a).max() + (s.V[own('forearm' + e)] @ a).min()) / 2; u = s.V[v] @ a - end; s.pins.append((v, a, np.maximum(u, 0), s.V[v][u.argmax()].astype(float), at['hand' + e], at['forearm' + e]))
    def dummy_pose(s, t):
        """centres and turns of the dummy's pieces, forwards"""
        n = len(s.di); C, Q = np.empty((n, 3)), np.empty((n, 4)); Dt = float(ck.D(t)); b = s.body
        if b is not None: k = min(max((t - float(b['t0'])) * float(b['fps']), 0), len(b['p']) - 1.0001); i = int(k); k -= i; p = b['p'][i] * (1 - k) + b['p'][i + 1] * k; q = nrm(b['q'][i] * (1 - k) + b['q'][i + 1] * k); early = t < float(b['t0'])
        for j, (nm, ks, C0) in enumerate(s.parts):
            if b is None or early: C[ks] = s.fc[s.di[ks]] + EX * Dt; Q[ks] = (1, 0, 0, 0)
            else: C[ks] = p[j] + (s.fc[s.di[ks]] - C0) @ qmat(q[j]).T; Q[ks] = q[j]
        if b is not None and not early:
            for k, j in s.glue: C[k] = p[j] + qmat(q[j]) @ (s.fc[s.di[k]] - s.parts[j][2]); Q[k] = q[j]
        return C, Q
    def broken_pins(s, t):
        """for each wrist pin: its points, the way back into the hand (metres). 0 while hand and forearm still fit together, all of the far half once they are more than about 2 cm apart at its tip"""
        b = s.body
        if b is None or t < float(b['t0']): return
        k = min(max((t - float(b['t0'])) * float(b['fps']), 0), len(b['p']) - 1.0001); i = int(k); k -= i; p = b['p'][i] * (1 - k) + b['p'][i + 1] * k; q = nrm(b['q'][i] * (1 - k) + b['q'][i + 1] * k); pos = lambda j, x: p[j] + qmat(q[j]) @ (x - s.parts[j][2])
        for v, a, u, tip, h, f in s.pins: w = float(ck.smooth((np.linalg.norm(pos(h, tip) - pos(f, tip)) - .004) / .014)); yield v, (a * (u * .94 * w)[:, None]).astype(f4)
    def _heroes(s):
        if s.name not in HERO: return
        import cam; K, t0, t1, dist, size = HERO[s.name]; r = np.random.default_rng(77); rel = np.maximum(s.t3, s.tr); T = np.full(s.n, 1.); pick = []
        ok = s.sheet & s.free & (s.rad > size[0]) & (s.rad < size[1]) & (s.fc[:, 1] < .30) & (s.fc[:, 2] > .55) & ~s.dummy
        for j in range(K):
            tp = t0 + (t1 - t0) * (j + r.random()) / K; k = np.nonzero(ok & (rel > tp - 4.8) & (rel < tp - 1.9))[0]
            if not len(k): continue
            i = k[r.integers(len(k))]; ok[i] = False; c, q, lens, fd, fs = cam.state(tp); f = nrm(q - c); a = nrm(np.cross(f, [0, 0, 1])); u = np.cross(a, f); d = max(r.uniform(*dist), 2 * s.rad[i] * lens / 36 / .10); x = r.uniform(.13, .46) * r.choice((-1, 1)); y = r.uniform(-.24, .24); T[i] = tp; pick.append((i, c + d * (f + (a * x + u * y) * 36 / lens)))
        C, _ = s.state(T); v = np.zeros((s.n, 3)); i = np.array([k for k, _ in pick], int)
        if len(i): v[i] = (np.array([p for _, p in pick]) - C[i]) / g(T[i] - rel[i], .25)[:, None]; s.vh, s.th0 = v, rel
    def state(s, t, base=True):
        """centre (n,3) and turn (n,4) of every piece, forwards run only"""
        c = s.c; n = s.n; T = np.broadcast_to(np.asarray(t, float), (n,)); h = s.hinge; Dt = ck.D(T) if np.ndim(t) else float(ck.D(t))        # t may be one moment for each piece
        # the unit: with the car, then folding out round its rear edge, then flying
        tm = np.minimum(T, s.tr); f = np.clip((s.B - ck.crush(tm)) / s.L, 0, 1); th = np.where(h & (T > s.ta), np.pi / 2 * .96 * (1 - f), 0.); Hx = s.B + ck.D(tm); H = np.stack([s.B, s.CU[:, 1], s.CU[:, 2]], 1); q1 = qrot(s.lat * th[:, None]); u = T - s.tr
        r1 = s.CU - H; c1 = np.stack([Hx, H[:, 1], H[:, 2]], 1) + qv(q1, r1); fly = g(u, s.k)[:, None]; c1 = c1 + s.v * fly; q1 = qmul(qrot(s.w * fly + s.lat * (np.where(h & s.free, .10, 0.) * fly[:, 0])[:, None]), q1)
        e1 = (T > s.tc1) * c['gap'][0]; g2, g3 = g(T - s.t2, .10)[:, None], g(T - s.t3, np.where(s.free | h, .10, .55))[:, None]
        r2 = s.C2 - s.CU; c2 = c1 + qv(q1, r2) + s.d2 * g2; q2 = qmul(qrot(s.w2 * g2), q1); r3 = s.fc - s.C2; c3 = c2 + qv(q2, r3) + s.d3 * g3; q3 = qmul(qrot(s.w3 * g3), q2)
        s.gap3 = np.where(T > s.tc3, c['gap'][2], 0) + np.where(T > s.tc2, c['gap'][1], 0) * .5 + e1 * .5
        # nothing leaves through the wall or the floor; what hits the wreck stays there
        fallen = .5 * 9.81 * ck.SLOW ** 2 * np.maximum(u, 0) ** 2; c3[:, 2] -= np.where(u > 0, fallen, 0); m = u > 0; rx = np.minimum(s.rad * .45, .05); c3[:, 0] = np.where(m, rx + np.logaddexp(0, (c3[:, 0] - rx) / .02) * .02, c3[:, 0]); c3[:, 2] = np.where(m, np.maximum(c3[:, 2], rx), c3[:, 2])
        if s.vh is not None: c3 = c3 + s.vh * g(T - s.th0, .25)[:, None]
        return c3, q3
    def plan(s, t):
        """before anything collides: centre, turn and curl (1/m, only the bent splinters) of every piece at scene second t <= 40. The dummy just rides along with the car"""
        C, Q = s.state(t); ka = np.zeros(s.n)
        if s.bent.any(): c, q, k, _ = s._curl(t); m = s.bent; C[m], Q[m], ka[m] = c[m], q[m], k[m]
        if s.dummy.any(): C[s.di] = s.fc[s.di] + EX * float(ck.D(t)); Q[s.di] = (1, 0, 0, 0)
        return C, Q, ka
    def shift(s, t):
        """what the collisions change at that moment: metres and an extra turn about the centre of every piece"""
        d, q, t0, fps = s.hit; k = min(max((t - t0) * fps, 0.), len(d) - 1.0001); i = int(k); k -= i; return d[i] * (1 - k) + d[i + 1] * k, nrm(np.asarray(q[i], float) * (1 - k) + np.asarray(q[i + 1], float) * k)
    def size(s, t):
        d, _, t0, fps = s.hit; k = min(max((t - t0) * fps, 0.), len(d) - 1.0001); i = int(k); k -= i; return np.asarray(s.small[i], np.float32) * np.float32(1 - k) + np.asarray(s.small[i + 1], np.float32) * np.float32(k)
    def free_(s, t): a = np.clip((t - s.tr) / .6, 0, 1); return a * a * (3 - 2 * a)
    def pose(s, t):
        """centre and turn of every piece with the collisions (the grains of dust.py start from here)"""
        t = float(ck.there(t)); C, Q, _ = s.plan(t)
        if s.hit: d, q = s.shift(t); a = s.free_(t); C = C + d * (a + (1 - a) * s.hold)[:, None]; Q = qmul(q, Q)
        if s.dummy.any(): C[s.di], Q[s.di] = s.dummy_pose(t)
        return C, Q
    def at(s, t, normals=True):
        t = float(ck.there(t)); f = s.frag; Dt = float(ck.D(t)); V = s.V; C, Q, ka = s.plan(t); C0 = C; M = qmat(Q); R = None
        if s.hit: d, q = s.shift(t); a = s.free_(t); R = qmat(q); C = C + d * (a + (1 - a) * s.hold)[:, None]; M = R @ M
        if s.dummy.any(): C[s.di], q = s.dummy_pose(t); M[s.di] = qmat(q); s.gap3[s.di] = 0
        M = M.astype(f4); e = (V - s.fc[f].astype(f4)); r = np.maximum(s.rad, .004); sc = (1 - s.gap3 / r).astype(f4)[f]
        if s.small is not None: z = s.size(t); sc = sc * z[f]
        if s.dummy.any():
            for v, back in s.broken_pins(t): e[v] -= back
        P = np.einsum('nij,nj->ni', M[f], e * sc[:, None]) + C.astype(f4)[f]; Nn = np.einsum('nij,nj->ni', M[f], s.N)
        if s.bent.any():                                                        # splinters that curl; a push moves their free end, not the root that still holds
            m = s.bent[f]; Pb, Nb = s._bent(t); Pb, Nb = Pb[m], Nb[m]
            if s.hit: g = f[m]; a = s.free_(t)[g]; w = a + (1 - a) * np.clip(s.vs[m] / np.maximum(s.L[g], .01), 0, 1) ** 1.3; c = C0.astype(f4)[g]; Rm = R.astype(f4)[g]; Pb = np.einsum('nij,nj->ni', Rm, (Pb - c) * (1 if s.small is None else z[g][:, None])) + c + (d[g] * w[:, None]).astype(f4); Nb = np.einsum('nij,nj->ni', Rm, Nb)
            Pb[:, 0] = np.maximum(Pb[:, 0], .002); Pb[:, 2] = np.maximum(Pb[:, 2], .002); P[m] = Pb; Nn[m] = Nb          # nothing goes through the wall or the floor; only here, where the collisions have already moved the pieces
        if s.eaten.any():                                                       # long strips: the break eats them up from the front, on the way back they grow out of it again
            m = s.eaten[f]; h = s.hi[f[m], 0]; c = float(ck.crush(t)); P[m] = V[m]; P[m, 0] = np.where(c >= h, s.park[f[m]], np.maximum(V[m, 0], c) + Dt); Nn[m] = s.N[m]
        # faces between pieces are only there once the crack is
        lv = s.level; on = np.ones(len(V), bool)
        for L, tc in ((1, s.tc1), (2, s.tc2), (3, s.tc3)): on &= (lv != L) | (t > tc[f])
        on &= (s.cls != 3) | (t > s.tc1[f])
        if not on.all(): P[~on] = C.astype(f4)[f[~on]]
        return P.astype(f4), Nn.astype(f4)
    def _curl(s, t):
        """wood skins: every splinter bends out like a spring round its rear end, snaps and flies. Centre, turn, curl and middle of every piece"""
        tm = np.minimum(t, s.tr); fr = np.clip((s.B - ck.crush(tm)) / s.L, .02, 1); ph = np.where((t > s.ta) & s.hinge, bend_for(fr), 0.); u = np.maximum(t - s.tr, 0); relax = np.where(s.free, .10 + .90 * np.exp(-.9 * u) * np.cos(1.7 * u), 1.); ka = np.maximum(ph * relax / s.L, 1e-4)
        am = ka * s.L * .5; mid = (-np.sin(am) / ka)[:, None] * EX + ((1 - np.cos(am)) / ka)[:, None] * s.out; Hw = np.stack([s.B + ck.D(tm), s.H[:, 1], s.H[:, 2]], 1); fly = g(u, s.k)[:, None]; swing = np.where(s.free, .22 * np.minimum(ph, 1.6), 0.); q = qrot(s.w * fly + s.lat * (swing * fly[:, 0])[:, None]); C = Hw + mid + s.v * fly + s.out * (np.where(s.free, .05, 0.) * g(u, .8))[:, None]
        C[:, 2] -= .5 * 9.81 * ck.SLOW ** 2 * u ** 2; m = u > 0; C[:, 0] = np.where(m, .012 + np.logaddexp(0, (C[:, 0] - .012) / .02) * .02, C[:, 0]); return C, q, ka, mid
    def _bent(s, t):
        f = s.frag; C, q, ka, mid = s._curl(t); K = ka[f]; al = K * s.vs; sa, ca = np.sin(al), np.cos(al); o, l = s.out[f], s.lat[f]
        X = -sa / K + s.vo * sa; O = (1 - ca) / K + s.vo * ca; loc = O[:, None] * o + s.vl[:, None] * l; loc[:, 0] += X; N = (s.nx * ca + s.no * sa)[:, None] * EX + (s.no * ca - s.nx * sa)[:, None] * o + s.nl[:, None] * l
        M = qmat(q); P = np.einsum('nij,nj->ni', M[f], loc - mid[f]) + C[f]; return P.astype(f4), np.einsum('nij,nj->ni', M[f], N).astype(f4)
if __name__ == '__main__':
    import time
    for nme in sys.argv[2:] or ('glass', 'wood', 'ice'):
        t0 = time.time(); z = Zone(nme, sys.argv[1]); a = time.time(); last = None; z0, z1 = ck.ZONE[nme][3], ck.ZONE[nme][4]
        # does anything jump? largest step of any vertex in 1/60 s, only of visible outside faces
        m = z.cls < 3; worst = []
        for t in list(np.arange(z0 - 1, z1 + 2, .5)) + [39.98, 41, 42, 43, 44, 45, 46, 47, 47.5]:
            p, _ = z.at(t); q, _ = z.at(t + 1 / 60); st = np.linalg.norm(q[m] - p[m], axis=1); worst.append((float(st.max()), round(float(t), 2))); assert np.isfinite(p).all(), t
        print(f'{nme}: {z.n} pieces, set up {a - t0:.1f} s, one frame {(time.time() - a) / len(worst) / 2:.2f} s, biggest step in 1/60 s: ' + ', '.join(f'{w * 1000:.1f} mm at {t}' for w, t in sorted(worst)[-5:]), flush=True)
