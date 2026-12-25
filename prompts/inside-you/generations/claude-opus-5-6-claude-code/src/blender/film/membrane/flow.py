"""flow.py: the ways of the small things. Ions through the channel, messenger into its places, and the free ones that jiggle in the gap. All worked out before, so that nothing goes through a body.
   Out: tmp/flow.npz  way_ion (n, 200, 3) and when they pass the gate, way_bind (2, 200, 3), free (k, times, 3) at RATE a second from T0, kind 0 messenger 1 ion"""
import sys; from place import *; from skimage.graph import MCP_Geometric; from scipy.ndimage import gaussian_filter1d, map_coordinates
T0, T1, RATE = 9.9, 15.0, 96; RI, RM = .0032, .0062
def main():
    if os.environ.get('FREE'): return free(dict(np.load(f'{T}/flow.npz')), Surf('neuron'), Surf('fibre'), np.random.default_rng(18))      # keeps the ways, works out the free ones again
    N, F = Surf('neuron'), Surf('fibre'); d = np.load(f'{T}/receptor.npz'); xo, xc = d['xo'].astype(float), d['xc'].astype(float); r = np.random.default_rng(8); cutoff = lambda x: x[~((x[:, 2] < 46) & (x[:, 0] > 0))]
    # ---------- in the frame of the receptor, Angstrom ----------
    h = 1.5; lo, hi = np.array([-48, -215, -190.]), np.array([66, 215, 178.]); n = np.ceil((hi - lo) / h).astype(int); G = np.stack(np.meshgrid(*[lo[j] + np.arange(n[j]) * h for j in range(3)], indexing='ij'), -1).reshape(-1, 3)
    def ways(atoms, rad, start, ends, slab, seed=None):
        c = cKDTree(cutoff(atoms)).query(G, distance_upper_bound=16)[0]; c = np.where(np.isfinite(c), c, 16) - 1.6; q = np.hypot(G[:, 0], G[:, 1]); x, z = G[:, 0], G[:, 2]
        block = np.zeros(len(G), bool)
        if slab: block = ((np.abs(z) < 29) & ((q > 9.5) | (x > 2.5) | (x < -5))) | ((z <= -29) & (x < 5.0) & (q > 14))
        if False: c = np.where((np.abs(z) < 29) & ((q > 9.5) | (x > 2.5) | (x < -5)), -1, c); c = np.where((z <= -29) & (x < 5.0) & (q > 14), -1, c); c = np.where((z <= -29) & (x < 5.0), np.minimum(c, 5.5), c)     # below: only in the free water in front of the cut
        from scipy.ndimage import distance_transform_edt as edt; block |= z > 170; b = block.reshape(n); far = np.where(b, -edt(b), edt(~b)).ravel() * h; c = np.minimum(c, far + rad - .4); cost = 1 / (np.clip(c - rad, .15, 5)) ** 1.0
        if seed is not None: w = np.random.default_rng(seed); K = w.normal(0, 1, (9, 3)); K *= (2 * np.pi / w.uniform(45, 110, 9) / np.linalg.norm(K, axis=1))[:, None]; cost = cost * np.exp(.8 * np.sin(G @ K.T + w.uniform(0, 6.28, 9)).sum(1) / 2.1)      # every group of ions finds another way
        cost = np.where(c > rad, cost, 1e6); m = MCP_Geometric(cost.reshape(n)); s = tuple(np.round((start - lo) / h).astype(int)); m.find_costs([s]); C = c.reshape(n); out = []
        for e in ends:
            i = tuple(np.clip(np.round((e - lo) / h).astype(int), 0, n - 1)); p = np.array(m.traceback(i)) * h + lo; worst = min(C[tuple(np.round((k - lo) / h).astype(int))] for k in p); out.append((p, worst))
        return out, C
    clear = lambda C, p: map_coordinates(C, ((p - lo) / h).T, order=1, mode='nearest')
    def smooth(p, C, rad, k=240):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.stack([np.interp(np.linspace(0, s[-1], k), s, p[:, j]) for j in range(3)], 1)
        for it in range(30):
            q[1:-1] = gaussian_filter1d(q, 1.6, axis=0, mode='nearest')[1:-1]
            for _ in range(5):
                g = np.stack([clear(C, q + np.eye(3)[j] * h) - clear(C, q - np.eye(3)[j] * h) for j in range(3)], 1); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6); q[1:-1] += (g * np.clip(rad + .5 - clear(C, q), 0, 1.5)[:, None] * .6)[1:-1]
        q = gaussian_filter1d(q, 1.0, axis=0, mode='nearest'); smooth.room = clear(C, q) - rad; return q, clear(C, q).min()
    k = 72; side = np.where(np.arange(k) % 2 == 0, 1, -1); S = np.c_[r.uniform(-30, 58, k), side * r.uniform(75, 205, k), r.uniform(40, 165, k)]; ang = r.uniform(-1.05, 1.05, k); ln = r.uniform(75, 135, k); E = np.c_[r.uniform(6.5, 26, k), ln * np.sin(ang), -40 - ln * np.cos(ang)]
    mid = np.array([.6, 0, 6.]); a = [None] * (2 * k); W, gate, bad, room = [], [], 0, []; t_ = np.array([S[:, 0], S[:, 1], S[:, 2]]).T; o_, al_ = hero_frame(); Q_ = Ro.from_euler('x', al_); wd = Q_.apply(S * .001) + o_ - Q_.apply([0, 0, MID]); free_ = (N.d(wd) > .012) & (F.d(wd) > .012); print('starts in the gap', free_.sum(), 'of', k)
    for g in range(6): i = np.arange(g, k, 6); u, C = ways(xo, RI * 1000, mid, np.vstack([S[i], E[i]]), True, 100 + g); [a.__setitem__(j, u[n_]) for n_, j in enumerate(np.r_[i, i + k])]
    for i in range(k):
        if not free_[i]: continue
        up_, dn = a[i], a[k + i]; p = np.vstack([up_[0][::-1], dn[0][1:]]); q, w = smooth(p, C, RI * 1000); g = np.argmin(np.linalg.norm(q - mid, axis=1)); bad += w < RI * 1000 - .55
        if w >= RI * 1000 - .55: W.append(q); gate.append(g); room.append(smooth.room)
        if i < 3: print('ion', i, 'grid clearance', round(up_[1], 1), round(dn[1], 1), 'after smoothing', round(float(w), 1))
    o, al = hero_frame(); Q = Ro.from_euler('x', al); o = o - Q.apply([0, 0, MID]); W = np.array(W); print('ways for ions', len(W), 'left out', bad); out = dict(room=np.array(room).astype('f4'), way_ion=W.astype('f4'), gate=np.array(gate), bad=bad)
    # ---------- messenger into the open shells of the closed channel ----------
    B = []; site = []
    for c, frm, far_ in ((2, (48, 60, 105), 6.5), (3, (52, -100, 92), 4.5)):
        s = d['site'][c]; tr = cKDTree(xc); L = d['lig'][c]; s_ = s.copy(); ok = np.linalg.norm(xc - s, axis=1); 
        dirs = np.array([np.cos(np.radians(-14)), np.sin(np.radians(-14)), .12]); ray = s + dirs * np.arange(0, 34, .5)[:, None]; cl = tr.query(ray)[0]; last_ = np.where(cl < 3.4)[0].max(); s_ = ray[last_] + dirs * .6; print('the messenger sits', round(float(last_ * .5 + .6), 1), 'A outside the real place'); xcc = xc.copy(); v = xcc - s_; l = np.linalg.norm(v, axis=1); m = l < 7.6; xcc[m] = s_ + v[m] / l[m][:, None] * 7.8                  # room for the messenger, drawn larger than it is
        w, C2 = ways(xcc, 4.5, s_, [np.array(frm, float)], False); q, cl = smooth(w[0][0][::-1], C2, 4.5); q[-1] = s_; B.append(q); site.append(s_); print('messenger', 'ABCD'[c], 'to', s_.round(1), 'least room', round(float(cl), 1))
    out['way_bind'] = np.array(B).astype('f4'); out['bind'] = np.array(site).astype('f4'); out['bind_c'] = np.array([2, 3])
    free(out, N, F, r)
def free(out, N, F, r):
    # ---------- free ones ----------
    at = np.load(f'{T}/atoms.npy').astype(float); tr = cKDTree(at); nm, ni = 340, 110; K = np.r_[np.zeros(nm, int), np.ones(ni, int)]; R = np.where(K == 0, RM + .001, RI)
    def inside(P): return (N.d(P) > R + .006) & (F.d(P) > R + .006) & (tr.query(P)[0] > R + .0022)
    P = np.zeros((nm + ni, 3)); todo = np.ones(len(P), bool)
    while todo.any():
        m = todo.sum(); y = np.where(K[todo] == 0, r.normal(-1.25, .46, m), r.uniform(-2.0, .9, m)); x = np.where(K[todo] == 0, PX - np.abs(r.normal(0, .22, m)) + .035, PX - r.uniform(-.05, .5, m)); q = np.c_[x, y, np.zeros(m)]; z = np.linspace(15.2, 16.9, 120); 
        for j in range(m): c = np.c_[np.tile(q[j, :2], (120, 1)), z]; g = np.where((N.d(c) > .02) & (F.d(c) > .02))[0]; q[j, 2] = z[r.choice(g)] if len(g) else 0
        P[todo] = q; ok = inside(P) & (P[:, 2] > 1); t = cKDTree(P); 
        for i, j in t.query_pairs(.016): ok[j] = False
        todo = ~ok
    nt = int((T1 - T0) * RATE) + 1; X = np.zeros((nt, len(P), 3), 'f4'); V = r.normal(0, .05, P.shape); tau, sp = .10, np.where(K == 0, .11, .13)[:, None]; dt = 1 / RATE; ctr = np.array([PX - .0, -1.05, 0])
    for s in range(nt):
        X[s] = P; V += -V * dt / tau + sp * np.sqrt(2 * dt / tau) * r.normal(0, 1, P.shape); D = np.where(K[:, None] == 0, (P - ctr) * (.8, 1.0, 0) * (.25 + .75 * np.clip((11.0 - T0 - s / RATE) / .4, 0, 1)), 0); D = D * np.minimum(1, .40 / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9)); P = P + (V + D) * dt
        for _ in range(2):
            dd, ii = tr.query(P); need = R + .0024 - dd; m = need > 0; e = unit(P[m] - at[ii[m]]); P[m] += e * need[m][:, None]; V[m] -= e * np.minimum((V[m] * e).sum(1), 0)[:, None]
            for Sx in (N, F):
                q = Sx.d(P); need = R + .0062 - q; m = (need > 0) & (need < .1)
                if m.any(): e = Sx.n(P[m]); P[m] += e * need[m][:, None]; V[m] -= e * np.minimum((V[m] * e).sum(1), 0)[:, None]
            t = cKDTree(P); pr = t.query_pairs(.0155, output_type='ndarray')
            if len(pr): e = P[pr[:, 0]] - P[pr[:, 1]]; l = np.linalg.norm(e, axis=1); g = np.clip(R[pr].sum(1) + .001 - l, 0, .01)[:, None] * e / np.maximum(l, 1e-6)[:, None] * .5; np.add.at(P, pr[:, 0], g); np.add.at(P, pr[:, 1], -g)
        P[:, 0] = np.minimum(P[:, 0], PX + .045)
    out['free'] = gaussian_filter1d(X, 1.6, axis=0, mode='nearest').astype('f4'); out['kind'] = K; out['t0'], out['rate'] = T0, RATE; step = np.linalg.norm(np.diff(out['free'], axis=0), axis=2); print('largest step between 1/96 s', step.max(), 'mean', step.mean()); np.savez(f'{T}/flow.npz', **out)
if __name__ == '__main__': main()
