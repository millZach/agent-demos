"""The fusion: one vesicle and the membrane of the ending as one changing surface, cut by the plane x = -0.10. fusion.py surf [fps] | drops | static
   e(P): distance from the outside (gap, then also the inside of the vesicle); the membrane is 0 < e and c(P) < 0, where c is the same distance less the thickness of the membrane.
   static: fine membranes of ending and hero near the gap -> fuse/still.npz.  surf: the box round the vesicle for every picture time -> fuse/f_<ms>.npz.  drops: the messenger -> fuse/drops.npz"""
import sys, os, time; what = sys.argv[1]; FPS = float(sys.argv[2]) if len(sys.argv) > 2 else 24; ONLY = [float(x) for x in sys.argv[3:]]; from model import *; from scipy.ndimage import map_coordinates; from scipy.spatial.transform import Rotation as Ro
H = '/root/work/insideyou/film/spine'; O = f'{H}/fuse'; os.makedirs(O, exist_ok=True); PX = -.10; h = .0065; t0 = time.time()
NB = np.array([[-1.30, -2.45, 15.95], [PX, .50, 17.45]]); V0 = np.load(f'{H}/inst/vesicles.npy')[0].astype(float); C0 = V0[:3]; Q0 = Ro.from_quat(V0[3:7]); n0 = unit(-grad(ft, C0[None], .05))[0]; S0 = float(-ft(C0[None])[0]); FOOT = C0 - n0 * S0; WV = .0465; R0 = .142
u1 = unit(np.cross(n0, [1., 0, 0])[None])[0]; u2 = np.cross(n0, u1)
KEY = dict(gap=[(8.30, S0 - R0), (8.55, .108), (8.68, .056), (8.75, .021), (8.82, .006), (8.88, 0.)], a=[(8.88, 0.), (8.98, .016), (9.12, .046), (9.4, .112), (9.7, .190), (9.95, .262), (10.12, .30)], H=[(8.88, 2 * R0), (9.12, .278), (9.4, .228), (9.7, .128), (9.95, .040), (10.12, .0)],
           ke=[(8.62, 0.), (8.70, .010), (8.75, .0425), (8.82, .032), (8.90, .034), (9.12, .048), (9.4, .062), (9.7, .055), (9.95, .022), (10.12, .0)], kc=[(8.30, .002), (8.55, .022), (8.75, .055), (9.1, .065), (9.5, .075), (9.8, .05), (9.95, .025), (10.12, .0)], dent=[(8.25, 0.), (8.55, .010), (8.72, .020), (8.90, .012), (9.2, 0.)])
from scipy.interpolate import PchipInterpolator as Pc
def thick(t): return WALL - .019 * smooth((t - 7.2) / 2.2)                       # 7.5 nm with its proteins from afar, 5.6 nm of plain lipids close by, as in the next scene
K_ = {k: Pc([x[0] for x in v], [x[1] for x in v]) for k, v in KEY.items()}
def key(k, t): v = KEY[k]; return float(K_[k](np.clip(t, v[0][0], v[-1][0])))
def shake(t):
    """the vesicle trembles before it is held fast; no way towards the plane"""
    w = 1 - smooth((t - 8.0) / .45); return w * np.array([0, .0035 * np.sin(5.1 * t + .4) + .0025 * np.sin(11.3 * t), .0030 * np.sin(6.7 * t + 1.) + .002 * np.sin(13.1 * t + 2)])
def ball(t):
    """centre and radius of the inside of the vesicle; None when it is flat"""
    if t < 8.88: g = key('gap', t); return FOOT + n0 * (g + R0) + shake(t), R0
    a, H_ = key('a', t), key('H', t)
    if H_ < .003: return None, 0
    R = (a * a + H_ * H_) / (2 * H_); return FOOT + n0 * (H_ - R), R
def pmin(a, b, k): return np.minimum(a, b) if k < 1e-6 else np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
def shape(P, s, t, coat=None):
    """e and c at points P whose depth in the ending is s"""
    q = P - FOOT; r2 = (q * q).sum(-1) - (q @ n0) ** 2; s = s - key('dent', t) * np.exp(-r2 / (2 * .075 ** 2)); C, R = ball(t); m = s - thick(t)
    if C is None: return s, m
    w = smooth((t - 9.25) / .5); hh = q @ n0; hh = hh + (s - hh) * w; d = np.sqrt(np.maximum(r2, 0) + (hh - (C - FOOT) @ n0) ** 2) - R; e = pmin(s, d, key('ke', t)); ha = smooth((t - 8.75) / 1.2); wv = WV + (thick(t) - WV) * ha      # while it flattens the ball sits on the curved face itself, not on its tangent plane
    dc = d - wv - (.0035 * (1 - ha) * ROUGH if len(P) == len(ROUGH) else 0); c = pmin(m, dc, key('kc', t))
    if coat is not None and len(coat):
        i = np.where((np.abs(c) < .055))[0]; T = cKDTree(coat[:, :3]); D, k = T.query(P[i], k=6, distance_upper_bound=.09); r = np.where(np.isfinite(D), D - coat[np.minimum(k, len(coat) - 1), 3], 9).min(1); b = np.full(len(c), 9.); b[i] = r; c = pmin(c, b, .0045 * 2)
    return e, c
ROUGH = np.zeros(1)
def beads():
    """the coat of proteins, the same as in spine/vesicle.py"""
    r = np.random.default_rng(4); C = []
    for k in unit(r.normal(0, 1, (900, 3))):
        if rough(k[None], 1, .75, 9)[0] < r.uniform(-.55, .25): continue
        big = r.random() < .07; n = r.integers(7, 12) if big else r.integers(1, 5); e = r.normal(0, .017 if big else .009, (n, 3)); lift = r.uniform(0, .022 if big else .009, n)
        for q, w in zip(e, lift): u = unit((k * .195 + q)[None])[0]; C.append(np.r_[u * (.1885 + w), r.uniform(.009, .015)])
        if len(C) > 640: break
    return np.array(C)
BE = beads()
def coat(t, SG):
    """where the proteins sit at time t: they keep their share of the membrane, counted from the top of the vesicle, and ride along while it opens and flattens"""
    C, R = ball(t); p = Q0.apply(BE[:, :3]); lift = np.linalg.norm(p, axis=1) - .1885; d = unit(p); ha = smooth((t - 8.75) / 1.2); wv = WV + (thick(t) - WV) * ha; W_ = thick(t)
    if t <= 8.62: P = C + d * (R + WV + lift)[:, None]
    else:
        ct = d @ n0; A = 2 * np.pi * R0 ** 2 * (1 - ct); az = np.arctan2(d @ u2, d @ u1); 
        if C is None: Rm, cc = 1e3, -1e3
        else: Rm, cc = R, (C - FOOT) @ n0
        x = np.clip(1 - A / (2 * np.pi * Rm ** 2), -1, 1); lim = np.clip(-cc / Rm, -1, 1) if cc < Rm else -1; Amax = 2 * np.pi * Rm ** 2 * (1 - lim); on = (x > lim) | (C is not None and t < 8.80); th = np.arccos(x); a = Rm * np.sqrt(max(0, 1 - lim ** 2)); r = np.where(on, (Rm + wv + lift) * np.sin(th), np.sqrt(np.maximum(a * a + (A - Amax) / np.pi, 0)) + .03); z = np.where(on, cc + (Rm + wv + lift) * np.cos(th), W_ + lift)
        if C is None: r, z = np.sqrt(A / np.pi), W_ + lift
        z = np.maximum(z, W_ + lift); P = FOOT + n0 * z[:, None] + u1 * (r * np.cos(az))[:, None] + u2 * (r * np.sin(az))[:, None]
        for _ in range(4):                                                     # lay them on the skin
            f = lambda X: shape(X, SG(X), t)[1]; g = np.stack([(f(P + v) - f(P - v)) / .008 for v in np.eye(3) * .004], 1); P = P - np.clip(f(P) - lift, -.02, .02)[:, None] * unit(g)
    return np.c_[P, BE[:, 3] * (1 - .999 * smooth((t - 9.45) / .65))]
def lat(lo, hi, st=h): i0, i1 = np.round((np.array(lo) - (PX, 0, 0)) / h).astype(int), np.round((np.array(hi) - (PX, 0, 0)) / h).astype(int); k = int(round(h / st)); return [np.arange(a * k, b * k + 1) * st + o for a, b, o in zip(i0, i1, (PX, 0, 0))]
FB = np.array([[-.65, -1.80, 16.38], [PX, -.40, 17.30]]); FA = lat(*FB); FB = np.array([[a[0] for a in FA], [a[-1] for a in FA]])
def values(ax, f, n=10):
    V = np.empty([len(a) for a in ax], 'f4')
    for i in range(0, len(ax[0]), n): g = np.stack(np.meshgrid(ax[0][i:i + n], ax[1], ax[2], indexing='ij'), -1); V[i:i + n] = f(g.reshape(-1, 3)).reshape(g.shape[:3])
    return V
def mc(V, ax, skip=None):
    """open mesh of V = 0 up to the cut plane, with normals from the field; skip: box whose cells are left out"""
    if V.min() > 0 or V.max() < 0: return None
    v, t, _, _ = measure.marching_cubes(V, 0.0, spacing=(h,) * 3); G = np.stack(np.gradient(V, h), 0); n = unit(np.stack([map_coordinates(g, (v / h).T, order=1, mode='nearest') for g in G], 1)); o = np.array([a[0] for a in ax]); v = v + o
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); t = t if (f * n[t[:, 0]]).sum() > 0 else t[:, ::-1]
    if skip is not None: m = v[t].mean(1); t = t[~((m > skip[0]) & (m < skip[1])).all(1)]; u, i = np.unique(t, return_inverse=True); v, n, t = v[u], n[u], i.reshape(-1, 3)
    return v, t, n
def halve(p, t, d):
    """keeps the part of flat triangles where d > 0"""
    k = (d[t] > 0).sum(1); T = [t[k == 3]]; P = [p]; c = len(p)
    for n in (1, 2):
        q = t[k == n]; 
        if not len(q): continue
        odd = (d[q] > 0) if n == 1 else (d[q] <= 0); r = np.argmax(odd, 1); i = np.arange(len(q)); a, b, e = q[i, r], q[i, (r + 1) % 3], q[i, (r + 2) % 3]; x = lambda s, w: p[s] + (d[s] / (d[s] - d[w]))[:, None] * (p[w] - p[s]); m = len(q); P += [x(a, b), x(a, e)]; ab, ae = c + i, c + m + i; c += 2 * m
        T += [np.c_[a, ab, ae]] if n == 1 else [np.c_[ab, b, e], np.c_[ab, e, ae]]
    p, t = np.vstack(P), np.vstack(T); u, i = np.unique(t, return_inverse=True); return p[u], i.reshape(-1, 3)
def cap(ax2, fe, fc, skip=None):
    """the cut face of a membrane in the plane, with depth 0..1 and the way along the membrane for the leaflets"""
    y, z = ax2; Y, Z = np.meshgrid(y, z, indexing='ij'); p = np.c_[np.full(Y.size, PX), Y.ravel(), Z.ravel()]; m, n = Y.shape; i = (np.arange(m - 1)[:, None] * n + np.arange(n - 1)[None]).ravel(); t = np.vstack([np.c_[i, i + n, i + n + 1], np.c_[i, i + n + 1, i + 1]])
    if skip is not None: q = p[t].mean(1)[:, 1:]; t = t[~((q > skip[0][1:]) & (q < skip[1][1:])).all(1)]
    e = fe(p); c = fc(p); keep = (np.minimum(e, -c)[t] > -.012).any(1); t = t[keep]; p, t = halve(p, t, e); p, t = halve(p, t, -fc(p)); e, c = fe(p), fc(p); return p, t, np.tile([1., 0, 0], (len(p), 1)), np.clip(e / np.maximum(e - c, 1e-6), 0, 1)
def join(L):
    """pieces (v, t, n[, depth]) -> one mesh; depth -1 off the cut face"""
    L = [x for x in L if x is not None]; o = np.cumsum([0] + [len(x[0]) for x in L]); return np.vstack([x[0] for x in L]).astype('f4'), np.vstack([x[1] + a for x, a in zip(L, o)]).astype('i4'), np.vstack([x[2] for x in L]).astype('f4'), np.concatenate([x[3] if len(x) > 3 else np.full(len(x[0]), -1.) for x in L]).astype('f4')
def along(p, C=None):
    """way along the membrane in lipids (0.0075): round the vesicle by angle, else by y"""
    return p[:, 1]
fine2 = [a for a in lat(*FB, st=h / 2)][1:]
class Smooth:
    """a field worked out on a grid of 0.025 and read by cubic curves: exact to 0.00001 here, and quick"""
    def __init__(q, f, lo=(-2.6, -3.4, 15.75), hi=(.05, 1.3, 17.95), w=.025):
        from scipy.ndimage import spline_filter
        q.o = np.array(lo); q.w = w; q.raw = values([np.arange(a, b, w) for a, b in zip(lo, hi)], f); q.k = spline_filter(q.raw.astype(float), 3)
    def __call__(q, P):
        X = ((np.asarray(P, float) - q.o) / q.w).T; return np.concatenate(ThreadPool(8).map(lambda x: map_coordinates(q.k, x, order=3, prefilter=False, mode='nearest'), np.array_split(X, 8, axis=1)))
if __name__ == '__main__':
    from multiprocessing.pool import ThreadPool
    import pickle; pf = f'{O}/ft.pkl'; FT = pickle.load(open(pf, 'rb')) if os.path.exists(pf) else Smooth(ft); os.path.exists(pf) or pickle.dump(FT, open(pf, 'wb')); print('field', round(time.time() - t0), flush=True)
    if what == 'static':
        NT = Smooth(nt)
        A = lat(*NB); A2 = lat(*NB, st=h / 2)[1:]; D = {}
        for k, f, sk in (('axon', FT, FB), ('hero', NT, None)):
            V = values(A, f); g = lambda v, s: tuple(np.asarray(x) for x in v) if v is not None else None
            a = mc(V, A, sk); b = mc(-(V + WALL), A, sk); c = cap(A2, lambda P: -f(P), lambda P: -f(P) - WALL, sk); r = join([a, b, c]); [D.__setitem__(f'{k}.{q}', x) for q, x in zip('vtnd', r)]; print(k, len(r[1]), round(time.time() - t0), flush=True)
        D['grid.o'] = np.r_[FT.o, FT.w]; D['grid.ft'] = FT.raw; D['grid.nt'] = NT.raw; D['box'] = NB; D['foot'] = np.r_[FOOT, n0]; np.savez(f'{O}/still.npz', **D); print('grid', D['grid.ft'].shape, 'foot', FOOT.round(3), 'n', n0.round(3), 'depth of the centre', round(S0, 4), round(time.time() - t0))
    if what == 'surf':
        g = np.stack(np.meshgrid(*FA, indexing='ij'), -1).reshape(-1, 3); S = -FT(g).reshape([len(a) for a in FA]); o = np.array([a[0] for a in FA]); SG = lambda P: map_coordinates(S, ((P - o) / h).T, order=1, mode='nearest'); s = S.reshape(-1); from scipy.ndimage import gaussian_filter; q_ = g - FOOT; r_ = np.sqrt(np.maximum((q_ * q_).sum(1) - (q_ @ n0) ** 2, 0)); WIN = (1 - smooth((np.maximum(r_, np.abs(q_ @ n0 - .15) * 1.2) - .30) / .14)).reshape(S.shape); T = ONLY or [k / FPS for k in range(int(6.5 * FPS), int(np.ceil(10.15 * FPS)) + 1)]; rg = None
        for t in T:
            C, R = ball(t); ROUGH = rough(Q0.inv().apply(g - C), 1, .16, 5) if C is not None else np.zeros(1); co = coat(t, SG); e, c = shape(g, s, t, co if t < 10.10 else None); e, c = e.reshape(S.shape), c.reshape(S.shape); ROUGH = np.zeros(1)
            if 8.70 < t < 10.12: e = e + WIN * (gaussian_filter(e, .012 / h, mode='nearest') - e)      # the lip of the pore is round, not a knife
            gr = lambda V: (lambda P: map_coordinates(V, ((P - o) / h).T, order=1, mode='nearest')); fe, fc = gr(e), gr(c)
            r = join([mc(-e, FA), mc(c, FA), cap(fine2, fe, fc)]); np.savez(f'{O}/f_{round(t * 1000):05d}.npz', v=r[0], t=r[1], n=r[2], d=r[3], ball=np.r_[C if C is not None else FOOT, R]); print(f'{t:.3f}', len(r[1]), round(time.time() - t0), flush=True)
    if what == 'drops':
        """the messenger: small steps with a memory (no way to run through a wall), a stream out of the pore, soft pushing among each other. SIMPLIFIED: 1500 drawn at twice their size, time stretched"""
        NT = Smooth(nt); r = np.random.default_rng(21); X = Q0.apply(np.load(f'{H}/inst/drops.npy')) * V0[7] + C0; X = X[X[:, 0] < PX - .006]; N = len(X); V = r.normal(0, .03, X.shape); dt = 1 / 192; rm = .0075; ts = np.arange(6.4, 10.80, dt); out = []; print('drops', N, flush=True)
        pro = np.load('/root/work/insideyou/film/membrane/tmp/proteins.npz'); am = np.vstack([pro['hero'], pro['ampar']]).astype(float); gl = pro['glud2'].astype(float); zax = lambda a: Ro.from_quat(a[:, 3:7]).apply([0, 0, 1.]); obs = np.vstack([np.c_[am[:, :3], zax(am), np.full(len(am), .15), np.full(len(am), .040)], np.c_[gl[:, :3], zax(gl), np.full(len(gl), .15), np.full(len(gl), .032)]]); obs = obs[np.linalg.norm(obs[:, :3] - FOOT, axis=1) < 1.6]
        site = np.load('/root/work/insideyou/film/membrane/tmp/flow.npz')['bind'].astype(float) * .001; S_ = np.vstack([Ro.from_quat(a[3:7]).apply(site) + a[:3] for a in am[1:]]); d = np.linalg.norm(S_ - (PX - .05, -1.1, 16.5), axis=1); S_ = S_[np.argsort(d)][:12]; TB = np.linspace(9.45, 10.45, len(S_)); who = np.full(len(S_), -1); print('sites', S_[:4].round(3).tolist(), 'obstacles', len(obs))
        flow = lambda t: smooth((t - 8.75) / .16) * (1 - .45 * smooth((t - 9.5) / .8)); wall = lambda P, t: shape(P, -FT(P), t)[0]
        for n, t in enumerate(ts):
            if n % 2 == 0: out.append(X.astype('f4').copy())
            sg = .045 + .24 * smooth((t - 8.75) / .2) + .04 * smooth((t - 9.3) / .6); tau = .10 + .10 * smooth((t - 8.75) / .3); V += -V * dt / tau + np.sqrt(2 * dt / tau) * sg * r.normal(0, 1, X.shape); U = V.copy(); f = flow(t)
            C, R = ball(t); pore = FOOT + n0 * (.5 * key('gap', t) if t < 8.88 else 0)
            if f > 0:
                q = X - pore; z = q @ n0; d = np.linalg.norm(q, axis=1) + 1e-6; inside = z > 0; u = np.where(inside, -1, 1)[:, None] * q / d[:, None];  sp = np.where(inside, np.minimum(.030 / (2 * np.pi * np.maximum(d, .03) ** 2 * np.maximum(1 - d / .30, .12)), .9), np.minimum(.055 / (np.pi * np.maximum(d, .03) * .24), .7)); u[~inside] -= n0 * .25; U += f * sp[:, None] * u
            h = (X - FOOT) @ n0; top = C @ n0 + R - FOOT @ n0 if C is not None else 0; was = Z_top if n else top; Z_top = top; m = h > .02
            if t < 8.95 and n: X[m] += (C - C_old) if t < 8.88 else n0[None] * ((top - was) * np.clip(h[m] / max(was, .05), 0, 1))[:, None]
            elif n and was > .02: X[m] += n0[None] * ((top - was) * np.clip(h[m] / was, 0, 1))[:, None]
            C_old = C; X = X + U * dt; T = cKDTree(X); p = T.query_pairs(.0118, output_type='ndarray')
            if len(p): q = X[p[:, 0]] - X[p[:, 1]]; d = np.linalg.norm(q, axis=1) + 1e-7; s = (q / d[:, None]) * ((.0118 - d) * .22)[:, None]; np.add.at(X, p[:, 0], s); np.add.at(X, p[:, 1], -s)
            for _ in range(2):
                e = wall(X, t); m = e > -rm
                if m.any(): P = X[m]; g = unit(np.stack([wall(P + v, t) - wall(P - v, t) for v in np.eye(3) * .004], 1)); X[m] -= g * np.clip(e[m] + rm, 0, .02)[:, None]; vn = (V[m] * g).sum(1); V[m] -= g * np.maximum(vn, 0)[:, None] * 1.4
                e = NT(X); m = e < rm
                if m.any(): P = X[m]; g = unit(np.stack([NT(P + v) - NT(P - v) for v in np.eye(3) * .004], 1)); X[m] += g * np.clip(rm - e[m], 0, .02)[:, None]; vn = (V[m] * g).sum(1); V[m] -= g * np.minimum(vn, 0)[:, None] * 1.4
            if t > 8.75:
                fr = np.ones(N, bool); fr[who[who >= 0]] = False
                for o in obs: q = X - o[:3]; k = np.clip(q @ o[3:6], 0, o[6]); q = q - k[:, None] * o[3:6]; d = np.linalg.norm(q, axis=1); m = (d < o[7]) & fr; X[m] += q[m] / (d[m, None] + 1e-6) * np.minimum(o[7] - d[m], .006)[:, None]
                for i, (s, tb) in enumerate(zip(S_, TB)):
                    if who[i] < 0 and t > tb - .7: d = np.linalg.norm(X - s, axis=1); d[who[who >= 0]] = 9; k = int(np.argmin(d)); who[i] = k if d[k] < .30 else -1
                    if who[i] >= 0: k = who[i]; w = smooth((t - tb + .7) / .7); goal = s + .0016 * np.sin(np.array([9., 11., 7.]) * t + i); X[k] += (goal - X[k]) * (1 - np.exp(-dt * (2 + 26 * w))); V[k] *= .9
            m = X[:, 0] > PX - .006; X[m, 0] = 2 * (PX - .006) - X[m, 0]; V[m, 0] = -np.abs(V[m, 0])
            if n % 96 == 0: z = (X - FOOT) @ n0; print(f'{t:.2f} still inside {(z > .02).sum()} spread {np.percentile(np.linalg.norm(X - FOOT, axis=1), [50, 90, 99]).round(2)} worst in wall {wall(X, t).max():.4f} {round(time.time() - t0)} s', flush=True)
        np.savez(f'{O}/drops.npz', X=np.array(out), t0=ts[0], rate=1 / dt / 2, bound=who); print('bound', who, round(time.time() - t0))
