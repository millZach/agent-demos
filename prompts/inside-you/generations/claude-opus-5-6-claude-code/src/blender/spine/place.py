"""Positions of everything that comes in large numbers. Writes tmp/inst/<file>.npy: x y z qx qy qz qw scale. place.py <set ...>"""
import sys; want_ = sys.argv[1:]; sys.argv = ['build.py', 'web', 'none']
from build import *
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Ro
OUT = '/root/work/insideyou/spine/tmp/inst'; os.makedirs(OUT, exist_ok=True); W = '/root/work/insideyou/spine/tmp/web'
def load(n): d = np.load(f'{W}/{n}.npz'); return d['v'].astype(float), d['t']
def outer(n): v, t = load(n); k = len(v) // 2; return v[:k], t[(t < k).all(1)]
def pick(v, t, n, r, w=None):
    a = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1); 
    if w is not None: a = a * w(v[t].mean(1))
    i = r.choice(len(t), n, p=a / a.sum()); b = r.random((n, 2)); m = b.sum(1) > 1; b[m] = 1 - b[m]; return v[t[i, 0]] + b[:, :1] * (v[t[i, 1]] - v[t[i, 0]]) + b[:, 1:] * (v[t[i, 2]] - v[t[i, 0]])
def apart(P, d, old=None):
    """Keep points at least d apart, first come first served."""
    T = cKDTree(P); alive = np.ones(len(P), bool)
    if old is not None and len(old): alive[cKDTree(old).query(P)[0] < d] = False
    for i in range(len(P)):
        if alive[i]:
            for j in T.query_ball_point(P[i], d):
                if j > i: alive[j] = False
    return P[alive]
def up(N, r):
    """Rotation that takes z to N, with a random spin."""
    z = np.array([0, 0, 1.]); c = np.cross(np.tile(z, (len(N), 1)), N); s = np.linalg.norm(c, axis=1, keepdims=True); a = np.arctan2(s[:, 0], N @ z); c = np.where(s > 1e-9, c / np.maximum(s, 1e-9), [1, 0, 0])
    return Ro.from_rotvec(c * a[:, None]) * Ro.from_rotvec(np.c_[np.zeros((len(N), 2)), r.uniform(0, 6.283, len(N))])
def write(name, P, Q, S=1.0): a = np.c_[P, Q.as_quat(), np.ones(len(P)) * S].astype(np.float32); np.save(f'{OUT}/{name}.npy', a); print(name, len(a), flush=True)
def on(f, P): P = snap(f, P, 3, .1); return P, unit(grad(f, P))
def inside(f, P, d): return nt(P) < -d if f is neuron else ft(P) < -d
def boxed(lo, hi, n, r): return r.uniform(lo, hi, (n, 3))
def go(k): return not want_ or k in want_
r = np.random.default_rng(77)
vN, tN = outer('neuron_membrane'); vA, tA = outer('axon_membrane'); vG, tG = outer('glia_membrane')
rad = lambda P: np.hypot(P[:, 0] - hc[0], P[:, 1] - hc[1])
if go('vesicles'):
    lo, hi = bc - (3.6, 6.2, 3.2), bc + (3.6, 6.2, 3.4); D = []
    zc = np.array(ZN)                                                        # docked ones sit between the tufts
    first = [(-.10, hc[1] - 1.15), (-.06, hc[1] + .72), (-.14, hc[1] + 1.62)]                 # three lie in the plane of the cut pictures
    for a in [None] * 3 + list(np.linspace(0, 2 * np.pi, 60)[r.permutation(60)]):
        q = np.array([*first[len(D)], z0 + 1.0]) if a is None and len(D) < 3 else np.array([hc[0] + np.cos(a or 0) * r.uniform(.3, 1.75), hc[1] + np.sin(a or 0) * r.uniform(.3, 1.75), z0 + 1.0])
        if a is not None and np.hypot(*(zc - q[:2]).T).min() < .46: continue
        for _ in range(30):                                                 # move down until it touches the inside of the membrane
            d = ft(q[None])[0]; g = unit(grad(fibre, q[None]))[0]; q = q + g * (-(WALL + .2045 + .012) - d)
        if all(np.linalg.norm(q - e) > .46 for e in D) and ft(q[None])[0] < -.27: D.append(q)
        if len(D) == 8: break
    P = boxed(lo, hi, 150000, r); P = P[(fibre(P) < -.30)]; P = P[(ft(P) < -(WALL + .235)) & (mt_(P) > .27) & (zone(P) > .27)]
    d = np.linalg.norm((P - (hc[0], hc[1], z0 + .9)) * (1, .75, 1.1), axis=1); P = P[r.random(len(P)) < np.exp(-(np.clip(d - 1.6, 0, 9) / 1.55) ** 1.3)]
    P = apart(P, .425, np.array(D)); P = np.vstack([D, P])[:460]; s = np.clip(r.normal(1, .09, len(P)), .80, 1.05); s[:8] = 1.0; print('docked', len(D)); write('vesicles', P, Ro.random(len(P), random_state=3), s)
if go('receptors'):
    P, N = on(neuron, pick(vN, tN, 260000, r, lambda c: ((c[:, 2] > z0 - 1.6) & (rad(c) < 2.4)).astype(float) + 1e-9)); m = (disc(P) < -.12) & (P[:, 2] > z0 - 1.4); P = P[m]
    c = np.array([(hc[0] + np.cos(a) * q, hc[1] + np.sin(a) * q) for a, q in [(.7, .75), (1.9, 1.2), (3.0, .6), (3.9, 1.35), (5.1, 1.0), (5.9, 1.55)]])
    near = np.min(np.hypot(P[:, None, 0] - c[None, :, 0], P[:, None, 1] - c[None, :, 1]), axis=1); A = apart(P[near < .37], .158)[:62]; A, N = on(neuron, A); write('ampa_receptors', A, up(N, r))
    G = apart(P, .165, A)[:95]; G, N = on(neuron, G); write('bridges', G, up(N, r))
if go('channels'):
    P, _ = on(fibre, pick(vA, tA, 200000, r, lambda c: ((c[:, 2] < z0 + 1.3) & (rad(c) < 2.2)).astype(float) + 1e-9)); m = (P[:, 2] < z0 + .5) & (rad(P) < 1.9); P = P[m]; v = np.load(f'{OUT}/vesicles.npy')[:8, :3]
    Q = []
    for c in v[[0, 3, 5]]: Q.append(apart(P[np.abs(np.linalg.norm(P - c, axis=1) - .40) < .10], .15, np.vstack(Q) if Q else None)[:5])
    Q, N = on(fibre, np.vstack(Q)); write('calcium_channels', Q, up(N, r))
if go('transporters'):
    T = cKDTree(vG)
    def w(c): syn = (rad(c) < 2.35) & (c[:, 2] > z0 - 1.6); hero = (c[:, 2] > 6.0) & (rad(c) < 3.6); g = T.query(c)[0] < .42; return np.where(syn, 0, np.where(hero, np.where(g, 6, 2.4), 1.7))
    P = pick(vN, tN, 60000, r, w); A = w(vN[tN].mean(1)); n = int((A * np.linalg.norm(np.cross(vN[tN[:, 1]] - vN[tN[:, 0]], vN[tN[:, 2]] - vN[tN[:, 0]]), axis=1) / 2).sum())
    P, N = on(neuron, apart(P, .115)[:n]); m = np.abs(P[:, 0]) < X - .06; write('transporters', P[m], up(N[m], r)[:] if False else up(N[m], r))
if go('actin'):
    L = .356; P, V = [], []; H = boxed(hc - 3.4, hc + 3.4, 60000, r); H = H[neuron(H) < -.3]; H = H[(nt(H) < -.32) & (er0(H) > .06) & (psd(H) > .05)]
    st = H[r.choice(len(H), 420, replace=False)]; di = unit(r.normal(0, 1, st.shape) + (0, 0, .5))
    nk = np.array([cores['hero'][0], cores['hero'][1], cores['hero'][2]]); a = np.linspace(0, 1, 9)[:-1]
    for k in range(34): o = r.normal(0, 1, 3) * (.62, .62, .1); t = r.uniform(0, .9); q = nk[0] + (nk[2] - nk[0]) * t + o; st = np.vstack([st, q]); di = np.vstack([di, unit((nk[2] - nk[0])[None] + r.normal(0, .9, 3))])
    q, d = st.copy(), di.copy(); live = np.ones(len(q), bool)
    for step in range(7):
        c = q + d * L / 2; ok = live & (nt(q + d * L) < -.12) & (nt(c) < -.12) & (er0(c) > .03) & (er0(q + d * L) > .03) & (psd(c) > .02); P.append(c[ok]); V.append(d[ok]); q = q + d * L; d = unit(d + r.normal(0, .035, d.shape)); live = ok & (r.random(len(q)) < .86)
        b = ok & (r.random(len(q)) < .16)                                   # side branches at 70 degrees
        if b.any(): s = unit(np.cross(d[b], r.normal(0, 1, (b.sum(), 3)))); q = np.vstack([q, q[b]]); d = np.vstack([d, d[b] * np.cos(1.22) + s * np.sin(1.22)]); live = np.r_[live, np.ones(b.sum(), bool)]
    P, V = np.vstack(P), np.vstack(V); write('actin', P, up(V, r))
if go('ribosomes'):
    P = boxed((-7.2, -4.6, -4.6), (7.2, 4.6, 4.6), 20000, r); P = P[(nt(P) < -.35)]; P = P[(er0(P) > .22) & (mt_(P) > .22) & (mt_far(P) > .19)]; P = apart(P, .36); b = cores['hero'][0]; near = np.argsort(np.linalg.norm(P - (b - (0, 0, .7)), axis=1))[:9]; far = r.choice(len(P), 46, replace=False); P = P[np.unique(np.r_[near, far])]; write('ribosomes', P, Ro.random(len(P), random_state=5))
if go('proteins'):
    def free(P, d, er_=True): m = np.minimum(nt(P), ft(P)) < -(WALL + d); P = P[m]; m = (er0(P) > d) & (mt_(P) > d + .01); P = P[m]; low = P[:, 2] < 6; k = np.ones(len(P), bool); k[low] = mt_far(P[low]) > d; return P[k]
    lo, hi = np.array([-3.4, -3.2, 5.]), np.array([3.4, 3.4, z0 + .2])
    H = free(boxed(lo, hi, 60000, r), .045); B = free(boxed(bc - (3.6, 11, 3.2), bc + (3.6, 11, 3.4), 60000, r), .045); D = free(boxed((-7.4, -5.2, -5.2), (7.4, 5.2, 5.2), 60000, r), .045)
    v = np.load(f'{OUT}/vesicles.npy')[:, :3]; B = B[cKDTree(v).query(B)[0] > .27]
    rib = np.load(f'{OUT}/ribosomes.npy')[:, :3]; D = D[cKDTree(rib).query(D)[0] > .20]
    k = H[psd(H) > .13][:300]; k = apart(k, .3); write('camkii', k, Ro.random(len(k), random_state=6)); T = cKDTree(k); H = H[T.query(H)[0] > .17]
    al = apart(np.vstack([H[:2600], B[:1500], D[:3600]]), .10); ca = apart(np.vstack([H[2600:9600], B[1500:4000], D[3600:9500]]), .06, al); write('aldolase', al, Ro.random(len(al), random_state=7)); write('calbindin', ca, Ro.random(len(ca), random_state=8))
def crowd(lo, hi, name):
    """Real crowding, about 2600 proteins in a cube of 100 nm, in a thin box behind a cut."""
    lo, hi = np.array(lo, float), np.array(hi, float); P = boxed(lo, hi, int(2600 * np.prod(hi - lo) * .9), r); P = P[np.minimum(neuron(P), fibre(P)) < -.1]; P = P[np.minimum(nt(P), ft(P)) < -(WALL + .022)]
    P = P[(er0(P) + rough(P, .10, .7, 51) > .03)]; P = P[mt_(P) > .03]; k = np.ones(len(P), bool); l = P[:, 2] < 6; k[l] = mt_far(P[l]) > .02; P = P[k & (psd(P) > .02)]
    v = np.load(f'{OUT}/vesicles.npy'); P = P[cKDTree(v[:, :3]).query(P)[0] > .225]; b = np.load(f'{OUT}/ribosomes.npy'); P = P[cKDTree(b[:, :3]).query(P)[0] > .16]; P = apart(P, .043); i = r.random(len(P))
    for k, (a, b, s) in dict(a=(0, .22, .72), b=(.22, 1, .95)).items(): q = P[(i >= a) & (i < b)]; write(f'{name}_{k}', q, Ro.random(len(q), random_state=9), s * np.clip(r.normal(1, .2, len(q)), .6, 1.4))
if 'slab' in want_: PX = -.1; crowd((PX - .27, -19, -20), (PX - .02, 19, z0 + 6), 'slab')          # the cut through the middle
if 'ends' in want_: crowd((7.42, -5.7, -5.7), (7.53, 5.7, 5.7), 'end'); crowd((bc[0] - 2.5, -12.03, bc[2] - 1), (bc[0] + 3, -11.92, bc[2] + 2), 'fend')                                  # the flat end of the dendrite
