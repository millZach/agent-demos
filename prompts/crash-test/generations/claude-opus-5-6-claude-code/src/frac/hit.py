"""WHO=crash-now tools/gate gpu py/bin/python frac/hit.py [--t0 7 --t1 40] [--out _x: a second version, seen by move.py with HIT=_x]
Lets everything collide. All loose pieces of glass, wood and ice are stiff bodies; little balls under their skin (frac/balls.py) feel the real surfaces of everything else. They follow the plan of frac/move.py until something is in their way: another piece, a part of the car that still holds,
the crumpled steel, butter, rubber, the wall, the floor or the dummy. Then they are pushed off and keep the speed they got. The dummy's 15 parts ride along with the car, held together by pegs; a peg snaps when what hits a part pulls it out.
Writes cache/frac/hit<out>_<zone>_d.npy and _q.npy (30 a second: metres and extra turn of every piece), hit<out>_dummy.npz (place and turn of every part) and hit<out>.json"""
import sys, os, json, time, argparse; ROOT = '/work/crash'; sys.path[:0] = [ROOT + '/frac', ROOT + '/src']
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ[k] = '2'
A = argparse.ArgumentParser(); A.add_argument('--t0', type=float, default=7.); A.add_argument('--t1', type=float, default=40.); A.add_argument('--sub', type=int, default=8, help='steps for each 1/30 s'); A.add_argument('--it', type=int, default=12); A.add_argument('--out', default=''); A.add_argument('--n', type=int, default=20); A.add_argument('--margin', type=float, default=.0016); A.add_argument('--skin', type=float, default=.0001, help='air between two pieces that touch (m)'); A.add_argument('--tree', type=int, default=24, help='steps until the search tree is built anew')
A.add_argument('--mu', type=float, default=.4, help='friction'); A.add_argument('--part', type=float, default=.0, help='speed that pieces get when they overlap (m/s)'); A.add_argument('--apart', type=int, default=20, help='rounds that take back what still overlaps, without giving it speed'); A.add_argument('--vmax', type=float, default=.35); A.add_argument('--wmax', type=float, default=1.1); A.add_argument('--stiff', type=float, default=2.5, help='friction in the joints of the dummy (1/s)'); A.add_argument('--smooth', type=float, default=1.6, help='frames of 1/30 s'); A.add_argument('--strong', type=float, default=1., help='strength of the pegs of the dummy'); A.add_argument('--snap', type=float, default=.004, help='gap at which a joint of the dummy has come apart (m)'); A.add_argument('--grains', type=int, default=1, help='also work out the small stuff'); A.add_argument('--keep', type=float, default=0., help='write the state every so many seconds'); A.add_argument('--powder', type=float, default=.002, help='pieces that stay deeper than this in others deep inside the heap are ground down (m), 0 = never'); A.add_argument('--dump', default='', help='moments (s) to write out for a closer look (tmp/who2.py)'); A.add_argument('--start', default='', help='go on from such a state'); A.add_argument('--hist', default=None, help='take everything before that moment from the run with this name'); A.add_argument('--probe', type=int, default=0, help='1: look for broken numbers'); A.add_argument('--watch', default='', help='parts of the dummy whose pushes are printed, for example head,neck'); A = A.parse_args()
import numpy as np, clock as ck, move, cam; from multiprocessing import Pool
FPS, ZN = 30, ('glass', 'wood', 'ice'); RHO = dict(glass=2500., wood=620., ice=917.); T00 = time.time(); say = lambda *a: print(f'{time.time() - T00:6.0f} s ', *a, flush=True)
F0, F1 = round(A.t0 * FPS), round(A.t1 * FPS); NF = F1 - F0 + 1
Z = {k: move.Zone(k, hit=False) for k in ZN}; off = {}; nP = 0
for k in ZN: off[k] = nP; nP += Z[k].n
def one(j):
    t = min(j / FPS, 40.); o = []
    for k in ZN: C, Q, ka = Z[k].plan(t); o.append(np.concatenate([C, Q[:, [1, 2, 3, 0]], ka[:, None]], 1).astype(np.float32))
    PL[j - F0] = np.concatenate(o); return j
import mmap, zlib, glob; PC_ = f"{ROOT}/cache/frac/plan_{zlib.crc32(''.join(open(ROOT + k).read() for k in ('/frac/move.py', '/src/clock.py')).encode()):08x}_"; PF = f'{PC_}{F0}_{F1}.npy'; have = [(k, *map(int, k[len(PC_):-4].split('_'))) for k in glob.glob(PC_ + '*[0-9].npy') if k.count('.') == 1]; have = [k for k in have if k[1] <= F0 and k[2] >= F1]          # the plan is kept for the next try (3 GB, delete afterwards)
if have: PL = np.load(have[0][0], mmap_mode='r')[F0 - have[0][1]:F1 - have[0][1] + 1]
else:
    PL = np.frombuffer(mmap.mmap(-1, NF * nP * 8 * 4), np.float32).reshape(NF, nP, 8)          # shared with the helpers
    with Pool(A.n) as pool: pool.map(one, range(F0, F1 + 1), chunksize=4)
    np.save(PF + f'.{os.getpid()}.npy', PL); os.replace(PF + f'.{os.getpid()}.npy', PF)
say(nP, 'pieces, plan of', NF, 'moments ready')
import warp as wp; wp.config.quiet = True; wp.init(); dev = 'cuda:0'; f4 = np.float32
V3, Q4, M3 = wp.vec3, wp.quat, wp.mat33
arr = lambda a, t: wp.array(np.ascontiguousarray(a), dtype=t, device=dev)
# ---- numbers of the pieces
cat = lambda f, t=f4: np.concatenate([np.asarray(f(Z[k]), t) for k in ZN])
fc, out, lat, L, hold, tr = cat(lambda z: z.fc), cat(lambda z: z.out), cat(lambda z: z.lat), cat(lambda z: z.L), cat(lambda z: z.hold), cat(lambda z: z.tr); bent, eaten = cat(lambda z: z.bent, np.int32), cat(lambda z: z.eaten, np.int32); hix, park = cat(lambda z: z.hi[:, 0]), cat(lambda z: z.park); H0 = cat(lambda z: z.H if z.name == 'wood' else z.fc)
free_at = cat(lambda q: np.where(q.hinge, q.ta, np.where(q.hi[:, 0] - q.lo[:, 0] > .12, q.tr, np.minimum(q.tr, move.tcrush(q.lo[:, 0] + .02) + .05)))); drag = cat(lambda z: z.k); hero = cat(lambda z: np.zeros(z.n) if z.vh is None else (np.abs(z.vh).sum(1) > 0)) > 0
mass = np.concatenate([np.maximum(np.load(f'{ROOT}/cache/frac/{k}.npz')['fv'], 2e-8) * RHO[k] for k in ZN]).astype(f4); mass[hero] *= 60; hinge = cat(lambda z: z.hinge) > 0
W = Z['wood']; ow = off['wood']; nD = len(W.parts); nB = nP + nD; body_of = np.arange(nP, dtype=np.int32); part = -np.ones(nP, np.int32); C0 = np.zeros((nD, 3), f4); dm = np.zeros(nD, f4)
for j, (n, ks, c) in enumerate(W.parts): i = ow + W.di[ks]; body_of[i] = nP + j; part[i] = j; C0[j] = c; dm[j] = mass[i].sum()
# ---- balls
b_ = {k: np.load(f'{ROOT}/cache/frac/balls_{k}.npz') for k in ZN}; H = np.concatenate([b_[k]['H'] for k in ZN]); R = np.concatenate([b_[k]['R'] for k in ZN]); r_ = np.concatenate([b_[k]['r'] for k in ZN]); P = np.concatenate([b_[k]['B'] + off[k] for k in ZN]).astype(np.int32); N = len(H); e = H - H0[P]; bd = np.stack([np.maximum(-e[:, 0], 0), (e * out[P]).sum(1), (e * lat[P]).sum(1)], 1); Rmax = float(R.max())
body = body_of[P]; home = np.concatenate([fc, C0]); q = H - home[body]; cnt = np.maximum(np.bincount(body, minlength=nB), 1); S = np.stack([np.bincount(body, q[:, a] * q[:, b], nB) / cnt for a in range(3) for b in range(3)], 1).reshape(-1, 3, 3); m_ = np.concatenate([mass, dm]); I0 = (np.trace(S, axis1=1, axis2=2)[:, None, None] * np.eye(3) - S + np.eye(3) * 6e-6) * m_[:, None, None]; Ii = np.linalg.inv(I0).astype(f4); im0 = 1 / m_; im0[:nP][(eaten > 0) | (part >= 0)] = 0
# ---- the skins of all pieces
VH = np.concatenate([Z[k].V for k in ZN]).astype(f4); VP = np.concatenate([Z[k].frag + off[k] for k in ZN]).astype(np.int32); VN = len(VH); e = VH - H0[VP]; vbd = np.stack([np.maximum(-e[:, 0], 0), (e * out[VP]).sum(1), (e * lat[VP]).sum(1)], 1).astype(f4); vo_ = np.cumsum([0] + [len(Z[k].V) for k in ZN]); TF = np.concatenate([Z[k].T.astype(np.int64) + o for k, o in zip(ZN, vo_)]); TO = body_of[VP[TF[:, 0]]]
# ---- solid things: steel, butter, rubber
class Solid:
    def __init__(s, name):
        c = os.path.realpath(f'{ROOT}/cache/{name}'); d = np.load(c + '/mesh.npz', allow_pickle=True); s.rest, s.tri, s.T, s.P = d['rest'].astype(f4), d['tris'].astype(np.int32), np.load(c + '/t.npy'), np.load(c + '/pos.npy', mmap_mode='r'); s.n = len(s.rest); s.i = -9; s.a, s.b = wp.zeros(s.n, dtype=V3, device=dev), wp.zeros(s.n, dtype=V3, device=dev); s.t = arr(s.tri.ravel(), int)
    def frames(s, t):
        """the two stored moments around t and how far between them; before the first one it rides on the car"""
        if t < s.T[0]:
            if s.i != -1: s.a.assign(s.rest); s.b.assign(s.rest); s.i = -1
            return 0., float(ck.D(t))
        i = int(np.clip(np.searchsorted(s.T, t, side='right') - 1, 0, len(s.T) - 2))
        if i != s.i: s.a.assign(np.asarray(s.P[i], f4)); s.b.assign(np.asarray(s.P[i + 1], f4)); s.i = i
        return float(np.clip((t - s.T[i]) / max(s.T[i + 1] - s.T[i], 1e-6), 0, 1)), 0.
SO = [Solid(k) for k in ('steel', 'butter', 'rubber')]; so = np.cumsum([0] + [s.n for s in SO]); M = int(so[-1]); NO = N + SO[0].n; TF = np.concatenate([TF] + [s.tri.astype(np.int64) + VN + o for s, o in zip(SO, so)]).astype(np.int32); TO = np.concatenate([TO] + [np.full(len(s.tri), -1 - k, np.int32) for k, s in enumerate(SO)]).astype(np.int32)
say(N, 'balls,', VN, 'points and', len(TF), 'triangles with', M, 'points of steel, butter and rubber')
@wp.kernel
def lerp(a: wp.array(dtype=V3), b: wp.array(dtype=V3), k: float, dx: float, o: int, x: wp.array(dtype=V3)): i = wp.tid(); p = a[i] * (1. - k) + b[i] * k; x[o + i] = V3(p[0] + dx, p[1], p[2])
@wp.kernel
def norm0(n: wp.array(dtype=V3)): n[wp.tid()] = V3(0., 0., 0.)
@wp.kernel
def norm1(t: wp.array(dtype=int), o: int, N: int, x: wp.array(dtype=V3), n: wp.array(dtype=V3)):
    i = wp.tid(); a = t[3 * i]; b = t[3 * i + 1]; c = t[3 * i + 2]; f = wp.cross(x[N + o + b] - x[N + o + a], x[N + o + c] - x[N + o + a]); wp.atomic_add(n, o + a, f); wp.atomic_add(n, o + b, f); wp.atomic_add(n, o + c, f)
@wp.kernel
def norm2(n: wp.array(dtype=V3)): i = wp.tid(); n[i] = wp.normalize(n[i])
@wp.kernel
def plan(t: float, k: float, D: float, cr: float, p0: wp.array(dtype=float, ndim=2), p1: wp.array(dtype=float, ndim=2), H: wp.array(dtype=V3), P: wp.array(dtype=int), bd: wp.array(dtype=V3), fc: wp.array(dtype=V3), out: wp.array(dtype=V3), lat: wp.array(dtype=V3), L: wp.array(dtype=float), hold: wp.array(dtype=float), tr: wp.array(dtype=float), bent: wp.array(dtype=int), eaten: wp.array(dtype=int), part: wp.array(dtype=int), hix: wp.array(dtype=float), park: wp.array(dtype=float), sc: wp.array(dtype=float), X: wp.array(dtype=V3), G: wp.array(dtype=float)):
    """where every ball would be without collisions, and how far it gives way"""
    i = wp.tid(); p = P[i]; h = H[i]; G[i] = 1.
    if part[p] >= 0: X[i] = h; return
    if eaten[p] == 1:
        if cr >= hix[p]: X[i] = V3(park[p], h[1], h[2])
        else: X[i] = V3(wp.max(h[0], cr) + D, h[1], h[2])
        return
    C = V3(p0[p, 0], p0[p, 1], p0[p, 2]) * (1. - k) + V3(p1[p, 0], p1[p, 1], p1[p, 2]) * k; a0 = Q4(p0[p, 3], p0[p, 4], p0[p, 5], p0[p, 6]); a1 = Q4(p1[p, 3], p1[p, 4], p1[p, 5], p1[p, 6]); s = 1.
    if wp.dot(a0, a1) < 0.: s = -1.
    q = wp.normalize(a0 * (1. - k) + a1 * (k * s)); u = wp.clamp((t - tr[p]) / .6, 0., 1.); a = u * u * (3. - 2. * u)
    if bent[p] == 1:
        ka = p0[p, 7] * (1. - k) + p1[p, 7] * k; b = bd[i]; al = ka * b[0]; am = ka * L[p] * .5; o = out[p]; l = lat[p]
        loc = V3(-wp.sin(al) / ka + b[1] * wp.sin(al) + wp.sin(am) / ka, 0., 0.) + o * ((1. - wp.cos(al)) / ka + b[1] * wp.cos(al) - (1. - wp.cos(am)) / ka) + l * b[2]
        X[i] = C + wp.quat_rotate(q, loc) * sc[p]; G[i] = a + (1. - a) * wp.pow(wp.clamp(b[0] / wp.max(L[p], .01), 0., 1.), 1.3); return
    X[i] = C + wp.quat_rotate(q, (h - fc[p]) * sc[p]); G[i] = a + (1. - a) * hold[p]
@wp.kernel
def begin(t: float, dt: float, k: float, D: float, vD: float, nP: int, p0: wp.array(dtype=float, ndim=2), p1: wp.array(dtype=float, ndim=2), C0: wp.array(dtype=V3), free_at: wp.array(dtype=float), tr: wp.array(dtype=float), im0: wp.array(dtype=float), Ii: wp.array(dtype=M3), rel: wp.array(dtype=int), hold: wp.array(dtype=float), bent: wp.array(dtype=int), L: wp.array(dtype=float), dmax: wp.array(dtype=float), piv: wp.array(dtype=V3), im: wp.array(dtype=float), iI: wp.array(dtype=M3), d: wp.array(dtype=V3), q: wp.array(dtype=Q4), v: wp.array(dtype=V3), w: wp.array(dtype=V3), d0: wp.array(dtype=V3), q0: wp.array(dtype=Q4), hit: wp.array(dtype=float)):
    b = wp.tid(); hit[b] = 0.; Z = M3(0., 0., 0., 0., 0., 0., 0., 0., 0.)
    if b < nP:
        piv[b] = V3(p0[b, 0], p0[b, 1], p0[b, 2]) * (1. - k) + V3(p1[b, 0], p1[b, 1], p1[b, 2]) * k; q0[b] = q[b]; d0[b] = d[b]
        if t < free_at[b] or im0[b] == 0.: im[b] = 0.; iI[b] = Z; return
        im[b] = im0[b]; dmax[b] = 1e6
        if hold[b] < .999:          # a leaf that still hangs on: when it comes free it stays where it was pushed
            u0 = wp.clamp((t - dt - tr[b]) / .6, 0., 1.); u1 = wp.clamp((t - tr[b]) / .6, 0., 1.); a0_ = u0 * u0 * (3. - 2. * u0); a1_ = u1 * u1 * (3. - 2. * u1); f = (a0_ + (1. - a0_) * hold[b]) / wp.max(a1_ + (1. - a1_) * hold[b], 1e-3); d[b] = d[b] * f; v[b] = v[b] * f; d0[b] = d[b]
        if bent[b] == 1 and t < tr[b]: dmax[b] = .3 * L[b]          # a splinter that still holds on at its root bends, it does not get longer
        d[b] = d[b] + v[b] * dt
        if t < tr[b]: iI[b] = Z; return
        q[b] = wp.normalize(q[b] + Q4(w[b][0], w[b][1], w[b][2], 0.) * q[b] * (.5 * dt)); a0 = Q4(p0[b, 3], p0[b, 4], p0[b, 5], p0[b, 6]); R = wp.quat_to_matrix(q[b] * a0); iI[b] = R * Ii[b] * wp.transpose(R); return
    j = b - nP; piv[b] = C0[j]; im[b] = im0[b]
    if rel[j] == 0: d[b] = V3(D, 0., 0.); q[b] = wp.quat_identity(); v[b] = V3(vD, 0., 0.); w[b] = V3(0., 0., 0.); d0[b] = V3(D - vD * dt, 0., 0.); q0[b] = q[b]
    else: d0[b] = d[b]; q0[b] = q[b]; d[b] = d[b] + v[b] * dt; q[b] = wp.normalize(q[b] + Q4(w[b][0], w[b][1], w[b][2], 0.) * q[b] * (.5 * dt))
    R = wp.quat_to_matrix(q[b]); iI[b] = R * Ii[b] * wp.transpose(R)
GRAV = 9.81 * ck.SLOW ** 2
@wp.func
def place(X: V3, g: float, piv: V3, d: V3, q: Q4): return piv + d * g + wp.quat_rotate(q, X - piv)
@wp.kernel
def where(X: wp.array(dtype=V3), G: wp.array(dtype=float), body: wp.array(dtype=int), piv: wp.array(dtype=V3), d: wp.array(dtype=V3), q: wp.array(dtype=Q4), x: wp.array(dtype=V3)): i = wp.tid(); b = body[i]; x[i] = place(X[i], G[i], piv[b], d[b], q[b])
@wp.func
def nearest(p: V3, a: V3, b: V3, c: V3):
    """weights of the corners for the point of a triangle that is nearest to p"""
    ab = b - a; ac = c - a; ap = p - a; d1 = wp.dot(ab, ap); d2 = wp.dot(ac, ap)
    if d1 <= 0. and d2 <= 0.: return V3(1., 0., 0.)
    bp = p - b; d3 = wp.dot(ab, bp); d4 = wp.dot(ac, bp)
    if d3 >= 0. and d4 <= d3: return V3(0., 1., 0.)
    vc = d1 * d4 - d3 * d2
    if vc <= 0. and d1 >= 0. and d3 <= 0.: v = d1 / wp.max(d1 - d3, 1e-20); return V3(1. - v, v, 0.)
    cp = p - c; d5 = wp.dot(ab, cp); d6 = wp.dot(ac, cp)
    if d6 >= 0. and d5 <= d6: return V3(0., 0., 1.)
    vb = d5 * d2 - d1 * d6
    if vb <= 0. and d2 >= 0. and d6 <= 0.: w = d2 / wp.max(d2 - d6, 1e-20); return V3(1. - w, 0., w)
    va = d3 * d6 - d5 * d4
    if va <= 0. and (d4 - d3) >= 0. and (d5 - d6) >= 0.: w = (d4 - d3) / wp.max((d4 - d3) + (d5 - d6), 1e-20); return V3(0., 1. - w, w)
    k = 1. / wp.max(va + vb + vc, 1e-30); return V3(va * k, vb * k, vc * k)
@wp.kernel
def find(mesh: wp.uint64, xv: wp.array(dtype=V3), F: wp.array(dtype=int), own: wp.array(dtype=int), x: wp.array(dtype=V3), R: wp.array(dtype=float), body: wp.array(dtype=int), im: wp.array(dtype=float), H: wp.array(dtype=V3), far: float, built: wp.array(dtype=wp.vec3i), rel: wp.array(dtype=int), eaten: wp.array(dtype=int), nP: int, adj: wp.array(dtype=int, ndim=2), leg: wp.array(dtype=int, ndim=2), br: wp.array(dtype=int), sc: wp.array(dtype=float), mg: float, cap: int, cnt: wp.array(dtype=int), ci: wp.array(dtype=int), cb: wp.array(dtype=int), cf: wp.array(dtype=int), cw: wp.array(dtype=V3), cn: wp.array(dtype=V3)):
    """every ball looks at the triangles round it: for up to three other things the nearest point, and which side is outside"""
    i = wp.tid(); b = body[i]; p = x[i]; r = R[i] * sc[b]; loose = im[b] > 0.
    if sc[b] < .03: return
    if not loose and H[i][0] > far: return
    if loose:
        if p[0] < r + mg:
            k = wp.atomic_add(cnt, 0, 1)
            if k < cap: ci[k] = i; cb[k] = -8; cf[k] = -1; cn[k] = V3(1., 0., 0.); cw[k] = V3(0., p[1], p[2])
        if p[2] < r + mg:
            k = wp.atomic_add(cnt, 0, 1)
            if k < cap: ci[k] = i; cb[k] = -9; cf[k] = -1; cn[k] = V3(0., 0., 1.); cw[k] = V3(p[0], p[1], 0.)
    m = wp.max(r + mg, .0035); e3 = V3(m, m, m); q = wp.mesh_query_aabb(mesh, p - e3, p + e3); f = int(0)
    o0 = int(-99); o1 = int(-99); o2 = int(-99); l0 = float(1.); l1 = float(1.); l2 = float(1.); s0 = float(0.); s1 = float(0.); s2 = float(0.); f0 = int(0); f1 = int(0); f2 = int(0); w0 = V3(0., 0., 0.); w1 = V3(0., 0., 0.); w2 = V3(0., 0., 0.)
    while wp.mesh_query_aabb_next(q, f):
        o = own[f]
        if o == b: continue
        if o < 0:
            if not loose: continue
        else:
            if sc[o] < .03: continue
            if not loose and im[o] == 0.: continue
            if (b >= nP and o < nP) or (b < nP and o >= nP):          # the dummy and a piece of the car that still holds: they ride together, and it may stay sunk into the cushion
                h = wp.min(b, o); a = wp.max(b, o) - nP
                if im[h] == 0. and eaten[h] == 0 and rel[a] == 0: continue
            if b >= nP and o >= nP:
                a = adj[b - nP, o - nP]
                if a == -2 or (a < 0 and (built[i][0] == o or built[i][1] == o or built[i][2] == o)): continue          # -2: the legs, deep in the footwell, may slide past each other and past the belly
                if a >= 0:
                    if br[a] == 0 or leg[b - nP, o - nP] == 1: continue          # a joint that holds has room to turn, its stop keeps the two from folding into each other
        A = xv[F[3 * f]]; B = xv[F[3 * f + 1]]; C = xv[F[3 * f + 2]]; w = nearest(p, A, B, C); e = p - (A * w[0] + B * w[1] + C * w[2]); l = wp.length(e)
        if l > m: continue
        s = 1.
        if o != -1: s = wp.dot(e, wp.normalize(wp.cross(B - A, C - A))) / wp.max(l, 1e-7)
        if o == o0:
            if l < l0 - 2e-6 or (l < l0 + 2e-6 and s > s0): l0 = l; s0 = s; f0 = f; w0 = w
        elif o == o1:
            if l < l1 - 2e-6 or (l < l1 + 2e-6 and s > s1): l1 = l; s1 = s; f1 = f; w1 = w
        elif o == o2:
            if l < l2 - 2e-6 or (l < l2 + 2e-6 and s > s2): l2 = l; s2 = s; f2 = f; w2 = w
        elif l0 >= l1 and l0 >= l2:
            if l < l0: o0 = o; l0 = l; s0 = s; f0 = f; w0 = w
        elif l1 >= l2:
            if l < l1: o1 = o; l1 = l; s1 = s; f1 = f; w1 = w
        elif l < l2: o2 = o; l2 = l; s2 = s; f2 = f; w2 = w
    for h in range(3):
        o = o0; l = l0; s = s0; g = f0; w = w0
        if h == 1: o = o1; l = l1; s = s1; g = f1; w = w1
        if h == 2: o = o2; l = l2; s = s2; g = f2; w = w2
        if o == -99: continue
        if s >= 0. and l > r + mg: continue
        A = xv[F[3 * g]]; B = xv[F[3 * g + 1]]; C = xv[F[3 * g + 2]]; e = p - (A * w[0] + B * w[1] + C * w[2]); n = wp.normalize(wp.cross(B - A, C - A))
        if l > 2e-5:
            n = e / l
            if s < 0.: n = -n
        k = wp.atomic_add(cnt, 0, 1)
        if k < cap: ci[k] = i; cb[k] = o; cf[k] = g; cw[k] = w; cn[k] = n
@wp.kernel
def prep(F: wp.array(dtype=int), VN: int, XV: wp.array(dtype=V3), GV: wp.array(dtype=float), xv: wp.array(dtype=V3), xvp: wp.array(dtype=V3), xp: wp.array(dtype=V3), R: wp.array(dtype=float), built: wp.array(dtype=wp.vec3i), sc: wp.array(dtype=float), body: wp.array(dtype=int), im: wp.array(dtype=float), nP: int, skin: float, vd: float, ci: wp.array(dtype=int), cb: wp.array(dtype=int), cf: wp.array(dtype=int), cw: wp.array(dtype=V3), cn: wp.array(dtype=V3), XC: wp.array(dtype=V3), GC: wp.array(dtype=float), PC: wp.array(dtype=V3), th: wp.array(dtype=float), t2: wp.array(dtype=float)):
    """th: nothing comes closer than it was. t2: how far apart the two should be"""
    k = wp.tid(); i = ci[k]; o = cb[k]; w = cw[k]; e = body[i]; lim = R[i] * sc[e] + skin
    if cf[k] < 0: XC[k] = w; PC[k] = w; GC[k] = 0.
    else:
        a = F[3 * cf[k]]; b = F[3 * cf[k] + 1]; c = F[3 * cf[k] + 2]; PC[k] = xvp[a] * w[0] + xvp[b] * w[1] + xvp[c] * w[2]
        if o >= 0: XC[k] = XV[a] * w[0] + XV[b] * w[1] + XV[c] * w[2]; GC[k] = GV[a] * w[0] + GV[b] * w[1] + GV[c] * w[2]
        else: XC[k] = xv[a] * w[0] + xv[b] * w[1] + xv[c] * w[2]; GC[k] = 0.
    was = wp.dot(xp[i] - PC[k], cn[k]); th[k] = lim - wp.max(0., lim - was - vd); t2[k] = lim; u = built[i]
    if o >= 0:
        if u[0] == o or u[1] == o or u[2] == o or ((o >= nP or e >= nP) and (im[o] == 0. or im[e] == 0.)): t2[k] = th[k]          # these two touch or are built into each other in the whole car
        elif o >= nP and e >= nP: t2[k] = wp.min(lim, th[k] + .00015)          # two parts of the dummy that have just come apart: slowly
@wp.kernel
def solve(nP: int, ci: wp.array(dtype=int), cb: wp.array(dtype=int), cn: wp.array(dtype=V3), XC: wp.array(dtype=V3), GC: wp.array(dtype=float), PC: wp.array(dtype=V3), th: wp.array(dtype=float), cmax: float, mu: float, xp: wp.array(dtype=V3), X: wp.array(dtype=V3), G: wp.array(dtype=float), body: wp.array(dtype=int), piv: wp.array(dtype=V3), d: wp.array(dtype=V3), q: wp.array(dtype=Q4), im: wp.array(dtype=float), iI: wp.array(dtype=M3), ad: wp.array(dtype=V3), aw: wp.array(dtype=V3), s: wp.array(dtype=float)):
    k = wp.tid(); i = ci[k]; c = cb[k]; b = body[i]; g = G[i]; n = cn[k]; r = wp.quat_rotate(q[b], X[i] - piv[b]); p = piv[b] + d[b] * g + r; pj = XC[k]; gj = 0.; rj = V3(0., 0., 0.); w2 = 0.; cn_ = V3(0., 0., 0.)
    if c >= 0: gj = GC[k]; rj = wp.quat_rotate(q[c], XC[k] - piv[c]); pj = piv[c] + d[c] * gj + rj
    C = th[k] - wp.dot(p - pj, n)
    if C <= 0.: return
    a = wp.cross(r, n); w1 = 0.
    if g > .25: w1 = im[b] * g * g + wp.dot(a, iI[b] * a)
    if c >= 0 and gj > .25: cn_ = wp.cross(rj, n); w2 = im[c] * gj * gj + wp.dot(cn_, iI[c] * cn_)
    if w1 + w2 <= 0.: return
    m = wp.min(C, cmax); l0 = m / (w1 + w2) * C
    if mu > 0. and not (c >= 0 and ((b >= nP and c < nP and im[c] == 0.) or (c >= nP and b < nP and im[b] == 0.))):          # friction: takes away how far the two have slid along each other in this step
        dp = (p - xp[i]) - (pj - PC[k]); t = dp - n * wp.dot(dp, n); lt = wp.length(t)
        if lt > 1e-7:
            t = t / lt; at = wp.cross(r, t); wt = 0.; bt = V3(0., 0., 0.)
            if w1 > 0.: wt = im[b] * g * g + wp.dot(at, iI[b] * at)
            if w2 > 0.: bt = wp.cross(rj, t); wt = wt + im[c] * gj * gj + wp.dot(bt, iI[c] * bt)
            f = wp.min(mu * m, lt) / wt * C
            if w1 > 0.: wp.atomic_add(ad, b, t * (-f * im[b] * g)); wp.atomic_add(aw, b, iI[b] * at * (-f))
            if w2 > 0.: wp.atomic_add(ad, c, t * (f * im[c] * gj)); wp.atomic_add(aw, c, iI[c] * bt * f)
    if w1 > 0.: wp.atomic_add(ad, b, n * (l0 * im[b] * g)); wp.atomic_add(aw, b, iI[b] * a * l0); wp.atomic_add(s, b, C)
    if w2 > 0.: wp.atomic_add(ad, c, n * (-l0 * im[c] * gj)); wp.atomic_add(aw, c, iI[c] * cn_ * (-l0)); wp.atomic_add(s, c, C)
@wp.kernel
def apply(om: float, dmax: wp.array(dtype=float), ad: wp.array(dtype=V3), aw: wp.array(dtype=V3), s: wp.array(dtype=float), d: wp.array(dtype=V3), q: wp.array(dtype=Q4), hit: wp.array(dtype=float)):
    b = wp.tid()
    if s[b] > 0.:
        k = om / s[b]; e = d[b] + ad[b] * k; l = wp.length(e)
        if l > dmax[b]: e = e * (dmax[b] / l)
        d[b] = e; a = aw[b] * k; l = wp.length(a)
        if l > .04: a = a * (.04 / l)
        q[b] = wp.normalize(q[b] + Q4(a[0], a[1], a[2], 0.) * q[b] * .5); hit[b] = hit[b] + 1.
    ad[b] = V3(0., 0., 0.); aw[b] = V3(0., 0., 0.); s[b] = 0.
@wp.kernel
def pegs(nJ: int, rounds: int, nP: int, D: float, kF: float, ja: wp.array(dtype=int), jb: wp.array(dtype=int), A: wp.array(dtype=V3), u0: wp.array(dtype=V3), lim: wp.array(dtype=float), top: wp.array(dtype=wp.vec4), br: wp.array(dtype=int), rel: wp.array(dtype=int), piv: wp.array(dtype=V3), d: wp.array(dtype=V3), q: wp.array(dtype=Q4), im: wp.array(dtype=float), iI: wp.array(dtype=M3), Lp: wp.array(dtype=V3), La: wp.array(dtype=V3)):
    """one after the other: pulls the two halves of every peg together again, and stops a joint that is bent as far as it goes. No joint passes on more force than a peg of beech can take. jb = -1: the belt that holds the pelvis in the seat"""
    for r in range(rounds):
        for j in range(nJ):
            if br[j] == 1: continue
            a = nP + ja[j]; ra = wp.quat_rotate(q[a], A[j] - piv[a]); pa = piv[a] + d[a] + ra; pb = A[j] + V3(D, 0., 0.); rb = V3(0., 0., 0.); b = int(-1); qb = wp.quat_identity(); mb = float(0.)
            if jb[j] >= 0:
                if rel[ja[j]] == 0 and rel[jb[j]] == 0: continue
                b = nP + jb[j]; rb = wp.quat_rotate(q[b], A[j] - piv[b]); pb = piv[b] + d[b] + rb; qb = q[b]; mb = im[b]
            elif rel[ja[j]] == 0: continue
            e = pb - pa; l = wp.length(e)
            if l > 1e-6:
                n = e / l; ca = wp.cross(ra, n); cb = wp.cross(rb, n); wa = im[a] + wp.dot(ca, iI[a] * ca); wb = float(mb)
                if b >= 0: wb = wb + wp.dot(cb, iI[b] * cb)
                m = Lp[j] + n * (l / (wa + wb)); u = wp.quat_rotate(q[a], u0[j]); p = -wp.dot(m, u); sp = top[j][0]          # u: from the joint out into the child
                if p < 0.: sp = top[j][3]
                f = wp.sqrt((p / sp) * (p / sp) + wp.length_sq(m + u * p) / (top[j][1] * top[j][1])) * kF
                if f > 1.: m = m / f
                h = m - Lp[j]; Lp[j] = m; da = iI[a] * wp.cross(ra, h); d[a] = d[a] + h * im[a]; q[a] = wp.normalize(q[a] + Q4(da[0], da[1], da[2], 0.) * q[a] * .5)
                if b >= 0: db = iI[b] * wp.cross(rb, h) * (-1.); d[b] = d[b] - h * im[b]; q[b] = wp.normalize(q[b] + Q4(db[0], db[1], db[2], 0.) * q[b] * .5); qb = q[b]
            u_ = q[a] * wp.quat_inverse(qb); s = float(1.)
            if u_[3] < 0.: s = -1.
            ax = V3(u_[0], u_[1], u_[2]) * s; sn = wp.length(ax); an = 2. * wp.atan2(sn, u_[3] * s)
            if an > lim[j] and sn > 1e-5:
                ax = ax / sn; ta = iI[a] * ax; wa = wp.dot(ax, ta); wb = float(0.)
                if b >= 0: wb = wp.dot(ax, iI[b] * ax)
                m = La[j] - ax * (wp.min(an - lim[j], .02) / (wa + wb)); f = wp.length(m) * kF / top[j][2]
                if f > 1.: m = m / f
                h = m - La[j]; La[j] = m; da = iI[a] * h; q[a] = wp.normalize(q[a] + Q4(da[0], da[1], da[2], 0.) * q[a] * .5)
                if b >= 0: db = iI[b] * h * (-1.); q[b] = wp.normalize(q[b] + Q4(db[0], db[1], db[2], 0.) * q[b] * .5)
@wp.kernel
def strain(t: float, dt: float, nP: int, D: float, kF: float, wide: float, over: float, ja: wp.array(dtype=int), jb: wp.array(dtype=int), A: wp.array(dtype=V3), u0: wp.array(dtype=V3), lim: wp.array(dtype=float), rel: wp.array(dtype=int), piv: wp.array(dtype=V3), d: wp.array(dtype=V3), q: wp.array(dtype=Q4), br: wp.array(dtype=int), Lp: wp.array(dtype=V3), La: wp.array(dtype=V3), Fe: wp.array(dtype=V3), Fm: wp.array(dtype=V3), gap: wp.array(dtype=wp.vec2), tb: wp.array(dtype=float)):
    """a joint that could not hold its two halves together comes apart. Fe: force on it in real newtons, evened out over a thousandth of a second: pulled apart (x), sideways (y), bending at its stop (z, Nm)"""
    j = wp.tid(); a = nP + ja[j]; u = wp.quat_rotate(q[a], u0[j]); F = Lp[j] * kF; p = -wp.dot(F, u); e = V3(p, wp.length(F + u * p), wp.length(La[j]) * kF); Lp[j] = V3(0., 0., 0.); La[j] = V3(0., 0., 0.)
    if br[j] == 1: return
    pa = piv[a] + d[a] + wp.quat_rotate(q[a], A[j] - piv[a]); pb = A[j] + V3(D, 0., 0.); qb = wp.quat_identity()
    if jb[j] >= 0:
        b = nP + jb[j]; pb = piv[b] + d[b] + wp.quat_rotate(q[b], A[j] - piv[b]); qb = q[b]
        if rel[ja[j]] == 0 and rel[jb[j]] == 0: return
    elif rel[ja[j]] == 0: return
    u_ = q[a] * wp.quat_inverse(qb); an = 2. * wp.atan2(wp.length(V3(u_[0], u_[1], u_[2])), wp.abs(u_[3])); o = pa - pb; al = wp.dot(o, u); g = wp.length(o - u * al)
    if al > 0.: g = wp.length(o)
    elif -al > 3. * wide: g = -al
    gap[j] = wp.vec2(g, an)
    Fe[j] = Fe[j] + (e - Fe[j]) * (1. - wp.exp(-dt / .12)); f = Fe[j]; Fm[j] = V3(wp.max(Fm[j][0], wp.abs(f[0])), wp.max(Fm[j][1], f[1]), wp.max(Fm[j][2], f[2]))
    if g > wide or an > lim[j] + over: br[j] = 1; tb[j] = t
@wp.kernel
def end(t: float, dt: float, nP: int, wmax: float, vmax: float, D: float, spin: wp.array(dtype=float), tr: wp.array(dtype=float), drag: wp.array(dtype=float), im: wp.array(dtype=float), rel: wp.array(dtype=int), hit: wp.array(dtype=float), d: wp.array(dtype=V3), q: wp.array(dtype=Q4), d0: wp.array(dtype=V3), q0: wp.array(dtype=Q4), v: wp.array(dtype=V3), w: wp.array(dtype=V3)):
    b = wp.tid()
    if im[b] == 0.: v[b] = V3(0., 0., 0.); w[b] = V3(0., 0., 0.); return
    u = (d[b] - d0[b]) / dt; e = q[b] * wp.quat_inverse(q0[b]); s = 2. / dt
    if e[3] < 0.: s = -s
    o = V3(e[0], e[1], e[2]) * s; top = vmax; k = 0.; tw = wmax
    if b < nP:
        k = drag[b]
        if t < tr[b]: k = k + 4.
    else:
        j = b - nP
        if rel[j] == 0:
            if wp.length(d[b] - V3(D, 0., 0.)) > .04 * dt or wp.length(o) > .2: rel[j] = 1
            else: return
        k = .02; top = .3; tw = spin[j]
    f = wp.exp(-k * dt); l = wp.length(u)
    if l > top: u = u * (top / l)
    l = wp.length(o)
    if l > tw: o = o * (tw / l)
    v[b] = u * f; w[b] = o * f
@wp.kernel
def along(nJ: int, nP: int, ja: wp.array(dtype=int), jb: wp.array(dtype=int), br: wp.array(dtype=int), im: wp.array(dtype=float), rel: wp.array(dtype=int)):
    """what hangs on a part that has been pushed is no longer carried by the car either"""
    for r in range(4):
        for j in range(nJ):
            if br[j] == 1 or jb[j] < 0: continue
            a = ja[j]; b = jb[j]
            if rel[a] == 1 and rel[b] == 0 and im[nP + b] > 0.: rel[b] = 1
            if rel[b] == 1 and rel[a] == 0 and im[nP + a] > 0.: rel[a] = 1
@wp.kernel
def joints(nJ: int, nP: int, k: float, ja: wp.array(dtype=int), jb: wp.array(dtype=int), br: wp.array(dtype=int), rel: wp.array(dtype=int), im: wp.array(dtype=float), w: wp.array(dtype=V3)):
    for j in range(nJ):
        if jb[j] < 0: continue
        a = nP + ja[j]; b = nP + jb[j]
        if br[j] == 0 and rel[ja[j]] == 1 and rel[jb[j]] == 1: e = (w[b] - w[a]) * k; s = im[a] / (im[a] + im[b]); w[a] = w[a] + e * s; w[b] = w[b] - e * (1. - s)
@wp.kernel
def deep(ci: wp.array(dtype=int), cb: wp.array(dtype=int), cn: wp.array(dtype=V3), XC: wp.array(dtype=V3), GC: wp.array(dtype=float), t2: wp.array(dtype=float), x: wp.array(dtype=V3), body: wp.array(dtype=int), piv: wp.array(dtype=V3), d: wp.array(dtype=V3), q: wp.array(dtype=Q4), im: wp.array(dtype=float), w: wp.array(dtype=float), ws: wp.array(dtype=float), cd: wp.array(dtype=float)):
    """how deep every piece sits in something: w against other loose pieces, ws against what cannot give way"""
    k = wp.tid(); i = ci[k]; c = cb[k]; b = body[i]; pj = XC[k]
    if c >= 0: pj = place(XC[k], GC[k], piv[c], d[c], q[c])
    C = t2[k] - wp.dot(x[i] - pj, cn[k]); cd[k] = C
    if c >= 0:
        if im[c] > 0. and im[b] > 0.: wp.atomic_max(w, c, C); wp.atomic_max(w, b, C); return
        if im[c] > 0.: wp.atomic_max(ws, c, C)
    if im[b] > 0.: wp.atomic_max(ws, b, C)
@wp.kernel
def pressed(t: float, lim: float, nP: int, tr: wp.array(dtype=float), bent: wp.array(dtype=int), im: wp.array(dtype=float), hero: wp.array(dtype=int), e: wp.array(dtype=float), es: wp.array(dtype=float), press: wp.array(dtype=float)):
    """for how many pictures a piece has been squeezed into others. A splinter whose root still holds does not count: made smaller it would leave a hole in the paint"""
    b = wp.tid()
    if b >= nP: return
    if im[b] == 0. or hero[b] == 1 or (bent[b] == 1 and t < tr[b]): press[b] = 0.; return
    if wp.max(e[b], es[b]) < lim: press[b] = wp.max(press[b] - 1., 0.)
    else: press[b] = press[b] + 1.
@wp.kernel
def covered(mesh: wp.uint64, cam: V3, tips: wp.array(dtype=int), x: wp.array(dtype=V3), body: wp.array(dtype=int), press: wp.array(dtype=float), hid: wp.array(dtype=int)):
    """how many faces lie between the camera and the tips of a squeezed piece, the least of all tips"""
    i = tips[wp.tid()]; b = body[i]
    if press[b] < 4. or hid[b] < 9: return
    p = x[i]; w = cam - p; far = wp.length(w); w = w / far; n = int(0); s = float(.0005)
    while n < 9 and s < far:
        q = wp.mesh_query_ray(mesh, p + w * s, w, far - s)
        if not q.result: break
        n += 1; s = s + q.t + .0004
    wp.atomic_min(hid, b, n)
@wp.kernel
def crushed(nP: int, press: wp.array(dtype=float), hid: wp.array(dtype=int), sc: wp.array(dtype=float)):
    """deep inside the heap glass, wood and ice are ground to powder: a piece that stays squeezed into others and has at least four pieces between every one of its tips and the camera gets smaller until it fits"""
    b = wp.tid()
    if b < nP and press[b] >= 4. and hid[b] >= 9: sc[b] = wp.max(sc[b] - .05, 0.)
@wp.kernel
def squeezed(ci: wp.array(dtype=int), cb: wp.array(dtype=int), cd: wp.array(dtype=float), body: wp.array(dtype=int), im: wp.array(dtype=float), wf: wp.array(dtype=float)):
    k = wp.tid(); c = cb[k]; b = body[ci[k]]
    if c < 0: return
    if im[b] == 0. and im[c] > 0.: wp.atomic_max(wf, b, cd[k])
    if im[c] == 0. and im[b] > 0.: wp.atomic_max(wf, c, cd[k])
@wp.kernel
def give(t: float, lim: float, front: float, hix: wp.array(dtype=float), crack: wp.array(dtype=float), im: wp.array(dtype=float), wf: wp.array(dtype=float), n: wp.array(dtype=float), free_at: wp.array(dtype=float)):
    b = wp.tid()
    if im[b] > 0. or t < crack[b] or hix[b] > front: return          # front: only what has turned into the new material over its whole length
    if wf[b] > lim: n[b] = n[b] + 1.
    else: n[b] = wp.max(n[b] - 1., 0.)
    if n[b] >= 3. and t < free_at[b]: free_at[b] = t
# ---- on the card
g = dict(H=arr(H, V3), P=arr(P, int), bd=arr(bd.astype(f4), V3), fc=arr(fc, V3), out=arr(out, V3), lat=arr(lat, V3), L=arr(L, float), hold=arr(hold, float), tr=arr(tr, float), bent=arr(bent, int), eaten=arr(eaten, int), part=arr(part, int), hix=arr(hix, float), park=arr(park, float))
gv = dict(H=arr(VH, V3), P=arr(VP, int), bd=arr(vbd, V3)); XV, GV, xv, xvp = wp.zeros(VN, dtype=V3, device=dev), wp.zeros(VN, dtype=float, device=dev), wp.zeros(VN + M, dtype=V3, device=dev), wp.zeros(VN + M, dtype=V3, device=dev); bodyv, F_, own_, r_ = arr(body_of[VP], int), arr(TF.ravel(), int), arr(TO, int), arr(r_, float)
R_, body_, C0_, free_, im0_, Ii_, drag_ = arr(R, float), arr(body, int), arr(C0, V3), arr(free_at, float), arr(im0.astype(f4), float), arr(Ii, M3), arr(drag, float); rest_ = arr(np.concatenate([s.rest for s in SO]), V3)
z3 = lambda n: wp.zeros(n, dtype=V3, device=dev); z1 = lambda n, t=float: wp.zeros(n, dtype=t, device=dev)
X, G, x, xp, nor = z3(N), z1(N), z3(N + M), z3(N + M), z3(M); piv, im, iI, d, v, w, d0, hit = z3(nB), z1(nB), wp.zeros(nB, dtype=M3, device=dev), z3(nB), z3(nB), z3(nB), z3(nB), z1(nB); ident = np.tile(np.array([0, 0, 0, 1], f4), (nB, 1)); q, q0 = arr(ident, Q4), arr(ident, Q4); cd_ = z1(16_000_000); sc, press = arr(np.ones(nB, f4), float), z1(nB); ad, aw, s_, deepest, deeps = z3(nB), z3(nB), z1(nB), z1(nB), z1(nB); rel = z1(nD, int)
CAPN = 16_000_000; ci, cb, cf, cw, cn, XC, GC, PC, th, th2, cnt = z1(CAPN, int), z1(CAPN, int), z1(CAPN, int), z3(CAPN), z3(CAPN), z3(CAPN), z1(CAPN), z3(CAPN), z1(CAPN), z1(CAPN), z1(1, int); p0, p1 = wp.zeros((nP, 8), dtype=float, device=dev), wp.zeros((nP, 8), dtype=float, device=dev)
nm = [n for n, _, _ in W.parts]; J = []
for n, c in sorted(W.pegs.items()):
    w_ = n.split('_'); e = n[-2:] if n[-2:] in ('_l', '_r') else ''
    a, b = dict(wrist=('hand' + e, 'forearm' + e), elbow=('forearm' + e, 'upper_arm' + e), shoulder=('upper_arm' + e, 'chest'), knee=('shin' + e, 'thigh' + e), hip=('thigh' + e, 'pelvis')).get(w_[1]) or (w_[1], w_[2]); J.append((nm.index(a), nm.index(b), c, n))
PV = nP + nm.index('pelvis'); belt = True; im1, Ii1, late = im0.astype(f4).copy(), Ii.copy(), 1; im1[PV] = 0; Ii1[PV] = 0; im0_.assign(im1); Ii_.assign(Ii1)          # the lap belt: the pelvis stays in its seat until the wreck itself presses on it
nJ = len(J); KIND = [('neck_head' if j[3] == 'peg_neck_head' else j[3].split('_')[1]) if j[3] != 'belt' else 'belt' for j in J]
# how far a joint turns from its place in the seat (degrees; the elbow is bent by 73 there already), and what its peg of beech holds: pulled apart, sideways (kN), bent at its stop (Nm), pushed together (kN). The trunk is held by thick ones
JT = dict(neck_head=(38, 6, 9, 220, 35), neck=(34, 6, 9, 250, 35), chest=(28, 60, 60, 1500, 90), abdomen=(32, 60, 60, 1500, 90), wrist=(35, 3, 4, 60, 15), elbow=(62, 5, 7, 150, 25), shoulder=(85, 8, 10, 300, 30), knee=(95, 4, 6, 150, 12), hip=(75, 3, 4, 200, 10)); LIM = np.radians([JT[k][0] for k in KIND]).astype(f4); TOP = np.array([[JT[k][1] * 1e3 * A.strong, JT[k][2] * 1e3 * A.strong, JT[k][3] * A.strong, JT[k][4] * 1e3 * A.strong] for k in KIND], f4)
U0 = np.array([(C0[a] - np.asarray(c)) / max(np.linalg.norm(C0[a] - np.asarray(c)), 1e-6) if b >= 0 else (-1, 0, 0) for a, b, c, _ in J], f4); ja, jb, JA, br, lim_, top_, u0_ = arr(np.array([j[0] for j in J], np.int32), int), arr(np.array([j[1] for j in J], np.int32), int), arr(np.array([j[2] for j in J], f4), V3), z1(nJ, int), arr(LIM, float), arr(TOP, wp.vec4), arr(U0, V3); Lp, La, Fe, Fm, tb, gap = z3(nJ), z3(nJ), z3(nJ), z3(nJ), z1(nJ), wp.zeros(nJ, dtype=wp.vec2, device=dev); kF = 1 / ck.SLOW ** 2
crack = np.maximum.reduce([cat(lambda z: z.tc1), cat(lambda z: z.tc2), cat(lambda z: z.tc3)]); crack[(hinge > 0) | (eaten > 0) | (part >= 0)] = 1e9; crack_, wf_, nf_ = arr(crack.astype(f4), float), z1(nP), z1(nP); free0 = free_at.copy()
rg = np.sqrt(np.trace(I0[nP:], axis1=1, axis2=2) / 2 / dm); spin_ = arr(np.clip(.125 / (2 * rg), .3, 1.8).astype(f4), float); say('dummy: ' + ', '.join(f'{n} {m:.1f} kg {np.degrees(w):.0f} deg/s' for n, m, w in zip(nm, dm, spin_.numpy()))); dmax = arr(np.full(nB, 1e6, f4), float); hold_, bent_, L_ = arr(np.concatenate([hold, np.ones(nD, f4)]), float), arr(np.concatenate([bent, np.zeros(nD, np.int32)]), int), arr(np.concatenate([L, np.ones(nD, f4)]), float)
DUMP = [float(k) for k in A.dump.split(',') if k]; seen = [False] * nD; snapped = {}; ADJ = -np.ones((nD, nD), np.int32)
for k, (a, b, _, _) in enumerate(J):
    if b >= 0: ADJ[a, b] = ADJ[b, a] = k
LEG = np.zeros((nD, nD), bool)
for e in ('_l', '_r'):
    for a, b in (('shin' + e, 'thigh' + e), ('thigh' + e, 'abdomen'), ('shin' + e, 'abdomen')): LEG[nm.index(a), nm.index(b)] = LEG[nm.index(b), nm.index(a)] = True
legs_ = np.where(LEG & (ADJ < 0), -2, ADJ).astype(np.int32); adj = wp.array(legs_, dtype=int, device=dev); leg = wp.array(LEG.astype(np.int32), dtype=int, device=dev)
RUN = lambda o, k: f'{ROOT}/cache/frac/run{o}_{k}.npy'; new = lambda k, *c: np.lib.format.open_memmap(RUN(A.out, k), 'w+', f4, (NF, nB, *c)); OD, OQ, SS = new('d', 3), new('q', 4), new('s'); OQ[0, :, 3] = 1; SS[0] = 1; dt = 1 / FPS / A.sub; go = lambda k, n, *a: wp.launch(k, n, list(a), device=dev); big = 0; F = F0
if A.start: st = np.load(A.start); F = int(st['f']); [a.assign(st[k][:len(a)]) for a, k in ((d, 'd'), (q, 'q'), (v, 'v'), (w, 'w'), (rel, 'rel'), (br, 'br'))]; sc.assign(st['sc']); free_.assign(st['free']) if 'free' in st else None; say('goes on from', F / FPS)
if A.start and A.hist is not None:
    for a, k in ((OD, 'd'), (OQ, 'q'), (SS, 's')): a[:F - F0 + 1] = np.load(RUN(A.hist, k), mmap_mode='r')[:F - F0 + 1]
elif A.start: OD[:F - F0 + 1], OQ[:F - F0 + 1] = st['d'], st['q']; SS[:F - F0 + 1] = st['sc']
k = []
for a in [np.array(a, f4) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 1), (1, 1, -1), (1, -1, 1), (-1, 1, 1))]: o = np.lexsort((H @ a, P)); e = np.r_[np.nonzero(np.diff(P[o]))[0], len(o) - 1]; k += [o[e], o[np.r_[0, e[:-1] + 1]]]
tips = np.unique(np.concatenate(k)).astype(np.int32); tips_ = arr(tips, int); say(len(tips), 'tips of pieces')
OD[F - F0], OQ[F - F0] = d.numpy(), q.numpy(); p1.assign(PL[F - F0]); PLAN = ('H', 'P', 'bd', 'fc', 'out', 'lat', 'L', 'hold', 'tr', 'bent', 'eaten', 'part', 'hix', 'park'); mesh = None; hid_ = z1(nB, int); hero_ = arr(np.concatenate([hero, np.zeros(nD, bool)]).astype(np.int32), int); steps = 0; soft_rest = np.concatenate([s.rest for s in SO])
# the whole car first: which pieces are built into each other
built = wp.array(np.full((N, 3), -1, np.int32), dtype=wp.vec3i, device=dev); xv.assign(np.concatenate([VH, soft_rest]) + np.array([20, 0, 5], f4)); x.assign(np.concatenate([H, soft_rest]) + np.array([20, 0, 5], f4)); mesh = wp.Mesh(points=xv, indices=F_); cnt.zero_(); one_ = wp.array(np.ones(nB, f4), dtype=float, device=dev)
go(find, N, mesh.id, xv, F_, own_, x, r_, body_, one_, g['H'], 99., built, rel, g['eaten'], nP, adj, leg, br, sc, .0008, CAPN, cnt, ci, cb, cf, cw, cn); nc = int(cnt.numpy()[0]); go(prep, nc, F_, VN, xv, GV, xv, xv, x, r_, built, sc, body_, one_, nP, 0., 0., ci, cb, cf, cw, cn, XC, GC, PC, th, th2); u = ci.numpy()[:nc]; c = cb.numpy()[:nc]; m = (c >= 0) & (((x.numpy()[u] - PC.numpy()[:nc]) * cn.numpy()[:nc]).sum(1) < r_.numpy()[u] + .0006); u, c = u[m], c[m]; k = np.argsort(u, kind='stable'); u, c = u[k], c[k]; k = np.arange(len(u)) - np.searchsorted(u, u); b = np.full((N, 3), -1, np.int32); b[u[k < 3], k[k < 3]] = c[k < 3]; built.assign(b); say(int((b[:, 0] >= 0).sum()), 'of', N, 'balls touch another piece of the whole car or sit in it'); mesh = None
tl = time.time()
for f in range(F + 1, F1 + 1):
    p0, p1 = p1, p0; p1.assign(PL[f - F0])
    for s in range(A.sub):
        k = (s + 1) / A.sub; t = (f - 1 + k) / FPS; D, cr = float(ck.D(t)), float(ck.crush(t)); vD = (D - float(ck.D(t - dt))) / dt
        if steps: wp.copy(xvp, xv, dest_offset=VN, src_offset=VN, count=M)          # where the solid things were a step ago
        for S_, o in zip(SO, so): u, dx = S_.frames(t); go(lerp, S_.n, S_.a, S_.b, u, dx, int(VN + o), xv)
        go(begin, nB, t, dt, k, D, vD, nP, p0, p1, C0_, free_, g['tr'], im0_, Ii_, rel, hold_, bent_, L_, dmax, piv, im, iI, d, q, v, w, d0, q0, hit)
        go(plan, N, t, k, D, cr, p0, p1, *[g[a] for a in ('H', 'P', 'bd', 'fc', 'out', 'lat', 'L', 'hold', 'tr', 'bent', 'eaten', 'part', 'hix', 'park')], sc, X, G)
        go(plan, VN, t, k, D, cr, p0, p1, gv['H'], gv['P'], gv['bd'], *[g[a] for a in PLAN[3:]], sc, XV, GV); go(where, N, X, G, body_, piv, d, q, x); go(where, VN, XV, GV, bodyv, piv, d, q, xv)
        if not steps: wp.copy(xp, x); wp.copy(xvp, xv)
        if steps % A.tree == 0: mesh = None; mesh = wp.Mesh(points=xv, indices=F_)
        else: mesh.refit()
        steps += 1; cnt.zero_(); go(find, N, mesh.id, xv, F_, own_, x, r_, body_, im, g['H'], cr + .5, built, rel, g['eaten'], nP, adj, leg, br, sc, A.margin, CAPN, cnt, ci, cb, cf, cw, cn); nc = int(cnt.numpy()[0]); big = max(big, nc); nc = min(nc, CAPN); go(prep, nc, F_, VN, XV, GV, xv, xvp, xp, r_, built, sc, body_, im, nP, A.skin, A.part * dt, ci, cb, cf, cw, cn, XC, GC, PC, th, th2)
        for it in range(A.it):
            go(solve, nc, nP, ci, cb, cn, XC, GC, PC, th, .0022, A.mu, xp, X, G, body_, piv, d, q, im, iI, ad, aw, s_); go(apply, nB, 1.15 if it < A.it - 2 else 1., dmax, ad, aw, s_, d, q, hit)
            if t > 14.: go(pegs, 1, nJ, 4, nP, D, kF / dt ** 2, ja, jb, JA, u0_, lim_, top_, br, rel, piv, d, q, im, iI, Lp, La)
        go(end, nB, t, dt, nP, A.wmax, A.vmax, D, spin_, g['tr'], drag_, im, rel, hit, d, q, d0, q0, v, w)
        for it in range(A.apart):          # takes back what still overlaps, without giving any speed
            go(solve, nc, nP, ci, cb, cn, XC, GC, PC, th2, .001, 0., xp, X, G, body_, piv, d, q, im, iI, ad, aw, s_); go(apply, nB, 1.15, dmax, ad, aw, s_, d, q, hit)
            if t > 14.: go(pegs, 1, nJ, 4, nP, D, kF / dt ** 2, ja, jb, JA, u0_, lim_, top_, br, rel, piv, d, q, im, iI, Lp, La)
        go(where, N, X, G, body_, piv, d, q, xp); go(where, VN, XV, GV, bodyv, piv, d, q, xvp)
        if t > 14.: go(along, 1, nJ, nP, ja, jb, br, im, rel); go(strain, nJ, t, dt, nP, D, kF / dt ** 2, A.snap, .2, ja, jb, JA, u0_, lim_, rel, piv, d, q, br, Lp, La, Fe, Fm, gap, tb); go(joints, 1, nJ, nP, 1 - float(np.exp(-A.stiff * dt)), ja, jb, br, rel, im, w)
    if belt and f / FPS > 14.:
        if f / FPS > 17.:
            deepest.zero_(); deeps.zero_(); go(deep, nc, ci, cb, cn, XC, GC, th2, xp, body_, piv, d, q, im, deepest, deeps, cd_); c_, b_, e_ = body[ci.numpy()[:nc]], cb.numpy()[:nc], cd_.numpy()[:nc]; k = int(((e_ > .0015) & (((c_ == PV) & (b_ >= 0) & (b_ < nP)) | ((b_ == PV) & (c_ < nP)))).sum()); late = late + 1 if k > 30 else max(late - 1, 1)
            if late > 4 or f / FPS > 19.8: belt = False; im0_.assign(im0.astype(f4)); Ii_.assign(Ii); say(f'   {f / FPS:.2f} s: the belt lets go, {k} points of the wreck press on the pelvis')
    if f / FPS > 14. and not all(seen):
        for j, l in enumerate(rel.numpy()):
            if l and not seen[j]:
                seen[j] = True; m = body[ci.numpy()[:nc]] == nP + j; m2 = cb.numpy()[:nc] == nP + j; w_ = np.concatenate([cb.numpy()[:nc][m], body[ci.numpy()[:nc][m2]]]); u_, c_ = np.unique(w_, return_counts=True); say(f'   {t:.3f} s: {nm[j]} is pushed off its place, touches ' + ', '.join(f'{Z[ZN[int(np.searchsorted([off[k] for k in ZN], x_, side="right")) - 1]].J["objects"][int(np.concatenate([Z[k].obj for k in ZN])[x_])]["name"]} ({"loose" if im.numpy()[x_] > 0 else "firm"})' if 0 <= x_ < nP else nm[x_ - nP] if x_ >= nP else dict([(-1, 'steel'), (-2, 'butter'), (-3, 'rubber'), (-8, 'wall'), (-9, 'floor')])[int(x_)] for x_ in u_[np.argsort(-c_)][:6]))
    if any(seen):          # did a peg break?
        B, F_e = br.numpy(), Fe.numpy()
        for j, (a, b, c, n) in enumerate(J):
            if B[j] and n not in snapped: g_ = gap.numpy()[j]; snapped[n] = (round(float(tb.numpy()[j]), 2), *[round(float(k)) for k in F_e[j]], round(float(np.degrees(g_[1])))); say(f'   {tb.numpy()[j]:.2f} s: {n} comes apart: pulled {F_e[j][0] / 1e3:.1f} kN, sideways {F_e[j][1] / 1e3:.1f} kN, {F_e[j][2]:.0f} Nm at its stop, open {g_[0] * 1000:.1f} mm, bent {np.degrees(g_[1]):.0f} degrees')
        if f % 15 == 0: say('   joints, most so far (kN pulled, kN sideways, Nm): ' + ', '.join(f'{j[3].replace("peg_", "")} {a[0] / 1e3:.1f} {a[1] / 1e3:.1f} {a[2]:.0f}{" BROKEN" if B[k] else ""}' for k, (j, a) in enumerate(zip(J, Fm.numpy()))))
    OD[f - F0], OQ[f - F0] = d.numpy(), q.numpy()
    if A.probe:
        a = xv.numpy(); e = a[TF]; e = e.max(1) - e.min(1); mx = e.max(1); bad = ~np.isfinite(mx); o = np.argsort(-np.where(bad, 1e9, mx))[:6]; dn = np.linalg.norm(d.numpy(), axis=1); vn = np.linalg.norm(v.numpy(), axis=1)
        say(f'   {f / FPS:.2f} contacts {nc / 1e6:.2f} M, not a number: {int(bad.sum())} triangles, largest triangles {np.round(mx[o], 2).tolist()} of {[int(k) for k in TO[o]]}, extent {np.round(np.nanmin(a, 0), 1).tolist()} {np.round(np.nanmax(a, 0), 1).tolist()}, moved most {np.nanmax(dn):.2f} m, fastest {np.nanmax(vn):.2f} m/s | {time.time() - tl:.1f} s')
    if A.watch and any(seen):          # who pushes this part, and which way
        c_, b_c, n_ = ci.numpy()[:nc], cb.numpy()[:nc], cn.numpy()[:nc]; bi = body[c_]; ob = np.concatenate([Z[k].obj for k in ZN]); xx, vv, ww = xp.numpy(), v.numpy(), w.numpy(); imn = im.numpy(); name = lambda x_: (Z[ZN[int(np.searchsorted([off[k] for k in ZN], x_, side='right')) - 1]].J['objects'][int(ob[x_])]['name'] + ('' if imn[x_] > 0 else ' (firm)')) if 0 <= x_ < nP else nm[x_ - nP] if x_ >= nP else {-1: 'steel', -2: 'butter', -3: 'rubber', -8: 'wall', -9: 'floor'}[int(x_)]
        for n0 in A.watch.split(','):
            j = nP + nm.index(n0); m1, m2 = bi == j, b_c == j; who_ = np.concatenate([b_c[m1], bi[m2]]); N_ = np.concatenate([n_[m1], -n_[m2]]); D_ = np.concatenate([xx[c_[m1]], xx[c_[m2]]]); u_, iv, c2 = np.unique(who_, return_inverse=True, return_counts=True); top = np.argsort(-c2)[:6]; an = 2 * np.degrees(np.arccos(min(1., abs(float(q.numpy()[j][3])))))
            say(f'   {f / FPS:.2f} {n0}: v {np.round(vv[j] * 1000).astype(int).tolist()} mm/s, turning {np.round(np.degrees(ww[j])).astype(int).tolist()} deg/s, turned {an:.0f} deg | ' + '; '.join(f'{name(u_[o])} x{c2[o]} m={m_[u_[o]] / m_[j]:.2f} push {np.round(N_[iv == o].mean(0), 1).tolist()}' if u_[o] >= 0 else f'{name(u_[o])} x{c2[o]} push {np.round(N_[iv == o].mean(0), 1).tolist()}' for o in top))
    if A.powder: deepest.zero_(); deeps.zero_(); go(deep, nc, ci, cb, cn, XC, GC, th2, xp, body_, piv, d, q, im, deepest, deeps, cd_); wf_.zero_(); go(squeezed, nc, ci, cb, cd_, body_, im, wf_); go(give, nP, t, .0015, cr + .26, g['hix'], crack_, im, wf_, nf_, free_); go(pressed, nB, t, A.powder, nP, g['tr'], g['bent'], im, hero_, deepest, deeps, press); hid_.fill_(99); go(covered, len(tips), mesh.id, V3(*[float(k) for k in cam.state(t)[0]]), tips_, xp, body_, press, hid_); go(crushed, nB, nP, press, hid_, sc)
    SS[f - F0] = sc.numpy()
    if f % 15 == 0:
        deepest.zero_(); deeps.zero_(); go(deep, nc, ci, cb, cn, XC, GC, th2, xp, body_, piv, d, q, im, deepest, deeps, cd_); e, es = deepest.numpy() * 1000, deeps.numpy() * 1000; mv = np.linalg.norm(OD[f - F0, :nP], axis=1); say(f'{f / FPS:5.1f} s  contacts {nc / 1e6:.2f} M  deeper than 1/2/4 mm in each other: {(e > 1).sum()} {(e > 2).sum()} {(e > 4).sum()}, in solid things: {(es > 1).sum()} {(es > 2).sum()} {(es > 4).sum()}  moved aside: {(mv > .005).sum()} pieces, median {np.median(mv[mv > .005]) * 1000 if (mv > .005).any() else 0:.0f} mm, 99 % {np.percentile(mv, 99) * 1000:.0f} mm  smaller: {(SS[f - F0] < .99).sum()} ({(SS[f - F0] < .3).sum()} gone)  came loose early {int((free_.numpy() < free0 - 1e-4).sum())}  loose parts {int(rel.numpy().sum())}  {(time.time() - tl) * 2:.1f} s per film second'); tl = time.time()
        if not np.isfinite(mv).all(): say('NOT A NUMBER'); break
    if any(abs(f / FPS - k) < .01 for k in DUMP): deepest.zero_(); deeps.zero_(); go(deep, nc, ci, cb, cn, XC, GC, th2, xp, body_, piv, d, q, im, deepest, deeps, cd_); np.savez(f'{ROOT}/cache/frac/dump{A.out}_{f}.npz', ci=ci.numpy()[:nc], cb=cb.numpy()[:nc], cd=cd_.numpy()[:nc], cn=cn.numpy()[:nc], x=xp.numpy()[:N], im=im.numpy(), body=body, r=r_.numpy(), tr=tr, free_at=free_at, hinge=hinge, m=m_, off=np.array([off[k] for k in ZN]), t2=np.concatenate([Z[k].t2 for k in ZN]), t3=np.concatenate([Z[k].t3 for k in ZN]), l=np.concatenate([Z[k].ui for k in ZN]), G=G.numpy(), hold=hold, hero=hero, v=v.numpy(), built=built.numpy())
    if A.keep and f % round(A.keep * FPS) == 0: np.savez(f'{ROOT}/cache/frac/state{A.out}_{f}.npz', f=f, d=d.numpy(), q=q.numpy(), v=v.numpy(), w=w.numpy(), rel=rel.numpy(), br=br.numpy(), sc=sc.numpy(), free=free_.numpy())
say('largest number of contacts', big, 'of', CAPN, '| pegs:', snapped)
# ---- smooth and write
from scipy.ndimage import gaussian_filter1d; from concurrent.futures import ThreadPoolExecutor; TP = ThreadPoolExecutor(16)
def soft(a):          # in slices, because it is a lot of numbers
    if not A.smooth: return a
    o = np.empty_like(a); c = [slice(i, i + 1500) for i in range(0, a.shape[1], 1500)]; list(TP.map(lambda i: gaussian_filter1d(a[:, i], A.smooth, axis=0, mode='nearest', output=o[:, i]), c)); return o
OQ[1:] *= np.where(np.cumprod(np.sign((OQ[1:] * OQ[:-1]).sum(2, keepdims=True) + 1e-9), 0) < 0, -1, 1).astype(f4)
for k in ZN: i = slice(off[k], off[k] + Z[k].n); D_ = soft(OD[:, i]); Q_ = soft(OQ[:, i]); h = f'{ROOT}/cache/frac/hit{A.out}_{k}'; np.save(h + '_d.tmp.npy', D_.astype(f4)); np.save(h + '_q.tmp.npy', Q_[:, :, [3, 0, 1, 2]].astype(np.float16)); os.replace(h + '_d.tmp.npy', h + '_d.npy'); os.replace(h + '_q.tmp.npy', h + '_q.npy'); np.save(h + '_s.tmp.npy', soft(SS[:, i]).astype(np.float16)); os.replace(h + '_s.tmp.npy', h + '_s.npy')
pd, pq = OD[:, nP:] + C0, OQ[:, nP:]; s1 = max(A.smooth, 1.); np.savez(f'{ROOT}/cache/frac/hit{A.out}_dummy.npz', t0=F0 / FPS, fps=FPS, p=gaussian_filter1d(pd, s1, axis=0, mode='nearest'), q=gaussian_filter1d(pq, s1, axis=0, mode='nearest')[:, :, [3, 0, 1, 2]], names=np.array(nm)); json.dump([F0 / FPS, FPS, snapped, vars(A)], open(f'{ROOT}/cache/frac/hit{A.out}.json', 'w')); say('written')
# ---- the small stuff of frac/dust.py: every grain is one ball that bounces off everything above, but moves nothing and does not see the other grains
if A.grains:
    os.environ['HIT'] = A.out; import dust; GR = [dust.Grains(k, move.Zone(k)) for k in ZN]; go_ = np.cumsum([0] + [g_.n for g_ in GR]); NG = int(go_[-1]); say(NG, 'grains'); SD, SQ = np.concatenate([np.load(f'{ROOT}/cache/frac/hit{A.out}_{k}_d.npy', mmap_mode='r') for k in ZN], 1), np.concatenate([np.load(f'{ROOT}/cache/frac/hit{A.out}_{k}_q.npy', mmap_mode='r').astype(f4) for k in ZN], 1)[:, :, [1, 2, 3, 0]]; b = dict(np.load(f'{ROOT}/cache/frac/hit{A.out}_dummy.npz')); SD = np.concatenate([SD, (b['p'] - C0).astype(f4)], 1); SQ = np.concatenate([SQ, b['q'][:, :, [1, 2, 3, 0]].astype(f4)], 1)
    @wp.kernel
    def mix(k: float, nP: int, d0: wp.array(dtype=V3), d1: wp.array(dtype=V3), q0: wp.array(dtype=Q4), q1: wp.array(dtype=Q4), p0: wp.array(dtype=float, ndim=2), p1: wp.array(dtype=float, ndim=2), C0: wp.array(dtype=V3), d: wp.array(dtype=V3), q: wp.array(dtype=Q4), piv: wp.array(dtype=V3)):
        b = wp.tid(); d[b] = d0[b] * (1. - k) + d1[b] * k; q[b] = wp.normalize(q0[b] * (1. - k) + q1[b] * k)
        if b < nP: piv[b] = V3(p0[b, 0], p0[b, 1], p0[b, 2]) * (1. - k) + V3(p1[b, 0], p1[b, 1], p1[b, 2]) * k
        else: piv[b] = C0[b - nP]
    @wp.kernel
    def fly(grid: wp.uint64, t: float, dt: float, N: int, NO: int, vd: float, qr: float, x: wp.array(dtype=V3), xp: wp.array(dtype=V3), R: wp.array(dtype=float), nor: wp.array(dtype=V3), te: wp.array(dtype=float), r: wp.array(dtype=float), k: wp.array(dtype=float), g: wp.array(dtype=V3), u: wp.array(dtype=V3)):
        i = wp.tid()
        if t <= te[i]: return
        h = wp.min(dt, t - te[i]); a = g[i]; v = u[i] * wp.exp(-k[i] * h); v = v - V3(0., 0., GRAV * h); y = a + v * h; ri = r[i]
        for it in range(3):
            s = V3(0., 0., 0.); m = float(0.); fr = V3(0., 0., 0.); q = wp.hash_grid_query(grid, y, qr); j = int(0)
            while wp.hash_grid_query_next(q, j):
                e = y - x[j]; o = a - xp[j]; lim = ri + .003; n = V3(0., 0., 1.); l = float(0.); lo = float(0.)
                if j < N: lim = ri + R[j]
                if j < NO:
                    l = wp.length(e); lo = wp.length(o)
                    if l > 1e-6: n = e / l
                else:
                    n = nor[j - N]; l = wp.dot(e, n); lo = wp.dot(o, n); lim = ri
                    if l < -.014 or wp.length(e - n * l) > .0055: continue
                c = lim - wp.max(0., lim - lo - vd) - l
                if c <= 0.: continue
                w = (y - a) - (x[j] - xp[j]); w = w - n * wp.dot(w, n); lw = wp.length(w)
                if lw > 1e-7: fr = fr - w * (wp.min(.4 * c, lw) / lw * c)
                s = s + n * (c * c); m = m + c
            if m > 0.: y = y + (s + fr) / m
            y = V3(wp.max(y[0], .0015), y[1], wp.max(y[2], .0015))
        v = (y - a) / h; l = wp.length(v)
        if l > .3: v = v * (.3 / l)
        g[i] = y; u[i] = v
    G_ = np.concatenate([g_.P0 for g_ in GR]).astype(f4); gp, gv = arr(G_, V3), arr(np.concatenate([g_.V for g_ in GR]).astype(f4), V3); te_, gr_, gk_ = arr(np.concatenate([g_.te for g_ in GR]).astype(f4), float), arr(np.concatenate([g_.rad for g_ in GR]).astype(f4), float), arr(np.concatenate([g_.k for g_ in GR]).astype(f4), float); gmax = float(max(g_.rad.max() for g_ in GR)); qg = Rmax + gmax + 1e-4; grid = wp.HashGrid(224, 256, 192, dev); mesh = None; OG = np.zeros((NF, NG, 3), f4); OG[0] = G_; sub = 4; dt = 1 / FPS / sub
    d1, q1 = arr(SD[0], V3), arr(SQ[0], Q4); d0_, q0_ = z3(nB), wp.zeros(nB, dtype=Q4, device=dev); p1.assign(PL[0]); tl = time.time()
    for f in range(F0 + 1, F1 + 1):
        p0, p1 = p1, p0; p1.assign(PL[f - F0]); d0_, d1 = d1, d0_; q0_, q1 = q1, q0_; d1.assign(SD[f - F0]); q1.assign(SQ[f - F0])
        for s in range(sub):
            k = (s + 1) / sub; t = (f - 1 + k) / FPS; D, cr = float(ck.D(t)), float(ck.crush(t)); x, xp = xp, x
            for S_, o in zip(SO, so): u, dx = S_.frames(t); go(lerp, S_.n, S_.a, S_.b, u, dx, int(N + o), x)
            if s == 0:
                go(norm0, M, nor)
                for S_, o in zip(SO[1:], so[1:]): go(norm1, len(S_.tri), S_.t, int(o), N, x, nor)
                go(norm2, M, nor)
            if s == 0: sc.assign(SS[f - F0])
            go(mix, nB, k, nP, d0_, d1, q0_, q1, p0, p1, C0_, d, q, piv); go(plan, N, t, k, D, cr, p0, p1, *[g[a] for a in ('H', 'P', 'bd', 'fc', 'out', 'lat', 'L', 'hold', 'tr', 'bent', 'eaten', 'part', 'hix', 'park')], sc, X, G); go(where, N, X, G, body_, piv, d, q, x)
            if f == F0 + 1 and s == 0: wp.copy(xp, x)
            grid.build(x, qg); go(fly, NG, grid.id, t, dt, N, NO, .06 * dt, qg, x, xp, R_, nor, te_, gr_, gk_, gp, gv)
        OG[f - F0] = gp.numpy()
        if f % 60 == 0: say(f'grains {f / FPS:5.1f} s  {(time.time() - tl) / 2:.1f} s per film second'); tl = time.time()
    for g_, a, b in zip(GR, go_[:-1], go_[1:]): h = f'{ROOT}/cache/frac/hit{A.out}_dust_{g_.zone}'; np.save(h + '.tmp.npy', np.ascontiguousarray(OG[:, a:b])); os.replace(h + '.tmp.npy', h + '.npy')
    say('grains written')
