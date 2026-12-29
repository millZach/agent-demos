"""Three pieces of laundry from the rope into their hands, simulated on both bodies, their clothes, the rails, the flower box and the deck (kernels of people_cloth).
  sheet7 from 8.2 and shirt4 from 11.0: over the rail onto a heap at her feet; sheet6 from 12.0: into their arms and with them through the door.
  rest:  CUDA_VISIBLE_DEVICES= blender -b -P people_sheet.py -- rest       -> people/rest_<piece>.npz
  sim:   WHO=atease gpu bash src/people_sheet.sh [piece ...]                -> people/move/A_<piece>.npy (pictures, points, 3) uint16 + .json
  film:  load(S).draw(t) moves the objects l_<piece> of laundry_move (same points and faces, same material); after 16.71 they are gone"""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
BASE = os.environ.get('ATEASE', '/work/atease'); ROOT = BASE + '/people'; FPS = 60; END = 16.71; OFFX = 11.52
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
OVER, HEAP = np.array([12.92, -2.48, 8.95]), np.array([12.93, -2.60, 7.86])
# take = hand, from, seconds until the cloth is in it, until, place on the cloth (u in half widths, v in metres; None = the nearest), radius
CFG = {'sheet7': dict(t0=8.2, t1=14.3, gather=(8.75, 1.35, .6), goal='heap', rad=.24, take=[('woman', 'l', 8.56, .30, 9.28, (1., -.04), .075), ('woman', 'r', 9.36, .28, 10.06, None, .075), ('woman', 'l', 10.14, .28, 10.66, None, .075)]),
       'shirt4': dict(t0=11.0, t1=14.3, gather=(11.78, .2, .4), goal='heap', rad=.17, take=[('woman', 'l', 11.56, .25, 11.98, None, .06)]),
       'sheet6': dict(t0=12.0, t1=16.72, gather=(12.75, 1.05, .55), goal='arms', rad=.30, take=[('woman', 'r', 12.36, .30, 99, (1., -.04), .075), ('child', 'l', 12.86, .28, 99, (.95, -.95), .06), ('child', 'r', 12.86, .28, 99, (.75, -.80), .06), ('woman', 'l', 13.24, .28, 99, None, .075)])}


def rest():
    import laundry
    for name in CFG:
        X, F, uv, e, pinned, pin = laundry.piece(name); y, x, kind, w, h, _ = laundry.PIECES[name]
        np.savez(f'{ROOT}/rest_{name}.npz', X=X, F=F, uv=uv, e=e, pinned=np.array(pinned), pin=np.array(pin), at=np.array([x, y, w, h]), slack=laundry.SLACK[kind], cloth=kind == 'cloth'); print('rest', name, X.shape, F.shape, 'pins', uv[pin].round(3).tolist(), 'size', w, h)


def tris(f): return f if f.shape[1] == 3 else np.concatenate([f[:, :3], f[:, [0, 2, 3]]])
def slab(lo, hi):
    b = np.array([(p, q, r) for p in (lo[0], hi[0]) for q in (lo[1], hi[1]) for r in (lo[2], hi[2])], float); return b, np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
def mound(c, r, n=24, m=12):
    """the flower box with everything that grows in it: an egg"""
    a = np.arange(n) * 2 * np.pi / n; b = np.linspace(-np.pi / 2, np.pi / 2, m + 1)[1:-1]; V = np.array([(np.cos(q) * np.cos(p), np.cos(q) * np.sin(p), np.sin(q)) for q in b for p in a] + [(0, 0, -1), (0, 0, 1)]); k = len(b); i = np.arange(k * n).reshape(k, n); A, B, C_, D = i[:-1], np.roll(i[:-1], -1, 1), np.roll(i[1:], -1, 1), i[1:]
    F = [np.stack([A, B, C_], 2).reshape(-1, 3), np.stack([A, C_, D], 2).reshape(-1, 3), np.stack([np.roll(i[0], -1), i[0], np.full(n, k * n)], 1), np.stack([i[-1], np.roll(i[-1], -1), np.full(n, k * n + 1)], 1)]; return np.sign(V) * np.abs(V) ** .8 * r + c, np.concatenate(F)


def sim(name):
    import warp as wp, people_cloth as C, people_dress as D, people_body as B, people_make as K, people_move as PM, line_move
    @wp.kernel
    def steer(x: wp.array(dtype=wp.vec3), v: wp.array(dtype=wp.vec3), over: wp.vec3, goal: wp.vec3, xr: float, s: wp.array(dtype=float), rad: float, vm: float, rate: float, h: float, soft: float):
        i = wp.tid()
        if s[i] <= 0.0: return
        d = goal - x[i]; r = rad; ra = rate; q = vm
        if x[i][0] < xr: d = over - x[i]; r = 0.0
        elif soft > 0.0:                       # behind the rail it falls by itself, only led a little to the heap
            d[2] = 0.0; ra = soft; q = 1.0
        L = wp.length(d)
        if L <= r + 1.0e-6: return
        a = 1.0 - wp.exp(-h * ra * s[i]); w = v[i] * (1.0 - a) + d * (wp.min((L - r) * 5.0, q) / L * a)
        if x[i][0] >= xr and soft > 0.0: w[2] = v[i][2]
        v[i] = w
    q = CFG[name]; T0, T1 = q['t0'], q['t1']; t0 = time.time(); O = np.array([12.5, -2., 7.7]); z = np.load(f'{ROOT}/rest_{name}.npz'); uv, F, pinned = z['uv'], z['F'], z['pinned']; cx, y, w, h = z['at']; n = len(uv); slack = float(z['slack']); half = uv[:, 0].max()
    j = json.load(open(f'{BASE}/laundry/move/{name}.json')); A = np.load(f'{BASE}/laundry/move/{name}.npy', mmap_mode='r'); fly = lambda t: A[int(round(t * FPS))] * 1e-4 + np.array(j['mid']) + [float(PM.travel(t)), 0, 0]
    x0 = fly(T0); v0 = (fly(T0) - fly(T0 - 1 / FPS)) * FPS; N = int(round((T1 - T0) * FPS)) + 1; T = T0 + np.arange(N) / FPS
    So = []; Ob = {}
    for who in ('woman', 'child'):
        P = PM.Person(who, 'A'); h_ = B.human(who); a = np.load(f'{ROOT}/act_{who}_A.npz'); i0 = int(round((T0 - a['t'][0]) * FPS)); Q = []; Hn = {q_: [] for q_ in 'lr'}
        for k in range(N): h_.L = list(a['L'][min(i0 + k, len(a['L']) - 1)].astype(float)); h_.root = a['root'][min(i0 + k, len(a['L']) - 1)]; h_.fk(); Q.append((h_.body()[:13380] + [0, 0, 7.7] - O).astype('f4')); [Hn[q_].append(.5 * h_.P[h_.I['hand_' + q_]] + .5 * h_.P[h_.I['middle_01_' + q_]] + [0, 0, 7.7] - O) for q_ in 'lr']
        Ob[who] = dict(X=Q, T=K.tris(h_), hand={q_: np.array(Hn[q_]) for q_ in 'lr'}, P=a['P'][i0:i0 + N], names=list(a['names'])); So.append(C.Solid(lambda k, Q=Q: Q[min(k, N - 1)], K.tris(h_), .009, .12 if q['goal'] == 'heap' else .5))
        G = [P.at(t) for t in T]
        for g in (('blouse', 'skirt', 'apron', 'shawl') if who == 'woman' else ('trousers', 'pullover')): Q = [(q_[g] - O).astype('f4') for q_ in G]; So.append(C.Solid(lambda k, Q=Q: Q[min(k, N - 1)], tris(P.O[f'{who}_{g}_f']), .009, .12 if q['goal'] == 'heap' else .5, .03))
    fixed = [(*D.rails(), .008, .25), (*slab((12.55, -4.6, 7.3), (17.3, -1.39, 7.7)), .008, .5), (*slab((12.615, -3.6, 7.6), (12.655, -1.46, 8.685)), .010, .2), (*slab((12.6, -1.53, 7.6), (15.5, -1.49, 8.62)), .010, .2), (*slab((13.8, -4.0, 7.6), (15.93, -3.6, 10.5)), .010, .4), (*mound((12.46, -2.80, 8.31), (.355, .735, .335)), .014, .35)]
    for V, f, th, mu in fixed: So.append(C.Solid(lambda k, V=V: (V - O).astype('f4'), f, th, mu))
    print(name, 'solids', len(So), '%.0f s' % (time.time() - t0), flush=True)
    R3 = np.c_[uv, 0 * uv[:, 0]] if z['cloth'] else np.stack([uv[:, 0], uv[:, 1], z['X'][:, 1] - y], 1); g = dict(tri=F, rest=R3, ga=np.ones(n)); E, l, al, ne = C.links(g, .004); o, c = C.colour(E, n); E_, l_, al_ = C.IN(E[o], wp.vec2i), C.FL(l[o]), C.FL(al[o]); ok_ = l[:ne] > 1e-3
    px = cx + uv[pinned, 0] * slack; pz = uv[pinned, 1]
    def rope(t): X = px + float(PM.travel(t)); a_, b_ = line_move.strand(np.minimum(X, 11.7), y, t); return np.stack([X, a_, b_ + pz], 1) - O
    off = np.array([next((t for t in np.arange(T0, T1, 1 / 240) if x_ + float(PM.travel(t)) > OFFX), 14.03) for x_ in px]); off = np.minimum(off, 14.03); print(name, 'pins let go at', np.unique(off.round(2)), flush=True)
    W_ = Ob['woman']; I = W_['names']; d = W_['P'][:, I.index('thigh_l')] - W_['P'][:, I.index('thigh_r')]; fa = np.stack([d[:, 1], -d[:, 0], 0 * d[:, 0]], 1); fa /= np.linalg.norm(fa, axis=1)[:, None]
    ch = W_['P'][:, I.index('spine_03')] + [0, 0, 7.7] - O; ball = .5 * (W_['hand']['l'] + W_['hand']['r']); wb = sm((T - 13.9) / .5)[:, None]; heart = (ch + fa * .27 + [0, 0, -.12]) * (1 - .4 * wb) + ball * .4 * wb; heap = q['goal'] == 'heap'
    if heap: heart = np.repeat((HEAP - O)[None], N, 0)
    over = OVER - O if heap else np.array([12.92, -2.25, 8.98]) - O
    x, v, xp, tg, dx, nr, s, cn, W = C.V3(x0 - O), C.V3(v0), C.V3(x0 - O), C.V3(x0), C.V3(np.zeros((n, 3))), C.V3(np.zeros((n, 3))), C.V3(np.zeros((n, 3))), C.FL(np.zeros(n)), C.FL(np.ones(n)); Air = C.FL(np.full(n, 2.2)); SH = C.FL(np.ones(n)); Z = C.FL(np.zeros(n)); z3 = wp.vec3(0., 0., 0.); rs = C.V3(R3)
    tri = C.IN(F, wp.vec3i); sub = 16; dt = 1 / FPS / sub; r = .62 * float(np.median(l[:ne][ok_])); grid = wp.HashGrid(128, 128, 128); keep = [(x0 - O).astype('f4')]; held = {}; delay = (half - uv[:, 0]) / (2 * half); wind0 = np.array([.30, -.95, .05]); down = np.clip(-uv[:, 1] / h, 0, 1); g0, gd, gr = q['gather']
    for k in range(1, N):
        for so in So: so.frame(k, FPS)
        t, ta = T[k], T[k - 1]
        for m_, (who, ha, tk, dur, till, uvp, rad) in enumerate(q['take']):
            if m_ not in held and t >= tk:
                path = Ob[who]['hand'][ha]; X_ = keep[-1]; m = np.argmin(np.linalg.norm(uv - np.array([uvp[0] * half, uvp[1]]), axis=1)) if uvp else np.argmin(np.linalg.norm(X_ - path[k], axis=1) + 9. * (delay > .85)); i = np.flatnonzero(np.linalg.norm(uv - uv[m], axis=1) < rad)
                held[m_] = (C.IN(i), X_[i] - X_[i].mean(0), X_[i].mean(0) - path[k], tk, dur, path, till); print('  %s: %s hand %s takes %d points at %.2f, %.2f m away' % (name, who, ha, len(i), t, np.linalg.norm(X_[i].mean(0) - path[k])), flush=True)
        def place(H_, tt, kk): i, rel, gap, tk, dur, path, till = H_; u = float(sm((tt - tk) / dur)); return (path[kk] + gap * (1 - u) + rel * (1 - .72 * u)).astype('f4')
        ropeidx = np.flatnonzero(off > t); ra, rb = rope(ta), rope(t); now = [H_ for H_ in held.values() if t < H_[6]]
        S_ = C.FL((sm((t - g0 - gd * delay) / gr) * (1 - .15 * down)).astype('f4')); rad = q['rad'] - (0 if heap else .07 * float(sm((t - 14.) / .6))); g_ = float(line_move._gust(t - .1)); wi = wind0 * (1.2 + 5.5 * g_) * (1 + .25 * np.sin(5.3 * t) + .2 * np.sin(13.1 * t + 1)) * (1 - .8 * float(sm((t - 14.) / .5)))
        A_w = 2.2 * np.where((keep[-1][:, 0] > .15) & ((keep[-1][:, 2] < .7) | heap), .1, 1.); Air.assign(A_w.astype('f4'))        # behind the rail the wind hardly reaches the cloth
        for u in range(sub):
            f = (u + 1) / sub; tt = ta + f / FPS
            for so in So: so.to(f)
            if u % 4 == 0: nr.zero_(); wp.launch(C.norm0, len(tri), [tri, x, nr]); wp.launch(C.norm1, n, [nr])
            wp.launch(steer, n, [x, v, wp.vec3(*map(float, over)), wp.vec3(*map(float, heart[k - 1] * (1 - f) + heart[k] * f)), .20, S_, rad, 3.2, 9., dt, 0.])
            wp.launch(C.predict, n, [x, xp, v, W, tg, nr, Air, SH, wp.vec3(*map(float, wi)), float(tt), Z, z3, z3, 0., Z, dt, 1., 7.])
            if len(ropeidx): wp.launch(C.attract, len(ropeidx), [C.IN(pinned[ropeidx]), C.V3((ra * (1 - f) + rb * f)[ropeidx]), x, C.FL(np.ones(len(ropeidx))), 1.])
            for H_ in now: Y = place(H_, ta, k - 1) * (1 - f) + place(H_, t, k) * f; wp.launch(C.attract, len(Y), [H_[0], C.V3(Y), x, C.FL(np.full(len(Y), .5)), 1.])
            for _ in range(4):
                for e_ in range(len(c) - 1): wp.launch(C.stretch, int(c[e_ + 1] - c[e_]), [x, W, E_, l_, al_, int(c[e_]), dt])
            if u % 2 == 0: grid.build(x, r * 1.1); wp.launch(C.selfhit, n, [grid.id, x, xp, W, rs, r, .3, dx]); wp.launch(C.add, n, [x, dx, .003])
            for so in So: wp.launch(C.hit, n, [so.m.id, x, xp, W, so.thick, so.mu, dt, .06, .006, -50., so.deep])
            wp.launch(C.finish, n, [x, xp, v, dt, .998])
            if u % 2: s.zero_(); cn.zero_(); wp.launch(C.smooth, len(E_), [E_, v, s, cn]); wp.launch(C.smooth2, n, [v, W, s, cn, .06])
        keep.append(x.numpy().copy())
        if k % 20 == 0:
            Q = keep[-1]; e = (np.linalg.norm(Q[E[:ne, 0]] - Q[E[:ne, 1]], axis=1) / l[:ne])[ok_]; po = [C.poke(Q, Ob[w_]['X'][k], Ob[w_]['T']).min() * 1000 for w_ in ('woman', 'child')]; bx = C.poke(Q, *[(q_ - O if i_ == 0 else q_) for i_, q_ in enumerate(fixed[-1][:2])]).min() * 1000
            print('  %s %.2f stretch %s fastest %.1f m/s, x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f, over the rail %.0f %%, nearest woman %.0f child %.0f flowers %.0f mm  %.0f s' % (name, t, np.percentile(e, [1, 50, 99]).round(2), np.linalg.norm(Q - keep[-2], axis=1).max() * FPS, *sum([[(Q + O)[:, a_].min(), (Q + O)[:, a_].max()] for a_ in range(3)], []), 100 * ((Q + O)[:, 0] > 12.63).mean(), *po, bx, time.time() - t0), flush=True); assert np.isfinite(Q).all()
    X = np.array(keep, 'f8') + O; lo = X.reshape(-1, 3).min(0); sp = float((X.reshape(-1, 3).max(0) - lo).max()); np.save(f'{ROOT}/move/A_{name}.npy', np.round((X - lo) / sp * 65535).astype('u2')); json.dump(dict(lo=lo.tolist(), sp=sp, t0=T0), open(f'{ROOT}/move/A_{name}.json', 'w')); print(name, 'done %.0f s' % (time.time() - t0))


class Piece:
    def __init__(s, name): s.name = name; s.A = np.load(f'{ROOT}/move/A_{name}.npy', mmap_mode='r'); j = json.load(open(f'{ROOT}/move/A_{name}.json')); s.lo, s.sp, s.t0 = np.array(j['lo']), j['sp'], j['t0']
    def at(s, t): k = min(max((t - s.t0) * FPS, 0), len(s.A) - 1.001); i = int(k); u = k - i; return (s.A[i].astype('f8') * (1 - u) + s.A[i + 1].astype('f8') * u) * (s.sp / 65535) + s.lo
    def draw(s, t):
        import bpy
        o = bpy.data.objects.get('l_' + s.name)
        if o is None or t < s.t0: return
        on = t <= END; off = not on; (o.hide_render != off or o.hide_viewport != off) and (setattr(o, 'hide_render', off), setattr(o, 'hide_viewport', off))
        if not on: return
        e = .25 / FPS; o.data.vertices.foreach_set('co', s.at(t).astype('f4').ravel())
        if 'velocity' in o.data.attributes: o.data.attributes['velocity'].data.foreach_set('vector', ((s.at(t + e) - s.at(t - e)) / (2 * e)).astype('f4').ravel())
        o.data.update()


class Sheets:
    def __init__(s): s.L = [Piece(n) for n in CFG if os.path.exists(f'{ROOT}/move/A_{n}.json')]
    def draw(s, t): [p.draw(t) for p in s.L]


def load(S=None): return Sheets()


if __name__ == '__main__':
    q = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    rest() if q[0] == 'rest' else sim(q[0])
