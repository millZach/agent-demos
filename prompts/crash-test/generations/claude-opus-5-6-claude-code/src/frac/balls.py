"""WHO=crash-now tools/gate gpu py/bin/python frac/balls.py [zones]
Fills every piece of glass, wood and ice with little balls just under its skin. frac/hit.py lets these balls collide.
Writes cache/frac/balls_<zone>.npz: H place on the undamaged car, R radius for the grains (m, not smaller than LOW), r true radius (m), B piece number"""
import sys, time; ROOT = '/work/crash'; sys.path[:0] = [ROOT + '/frac', ROOT + '/src']
import numpy as np, warp as wp, json
wp.config.quiet = True; wp.config.log_level = 30 if hasattr(wp.config, "log_level") else 0; wp.init(); dev = 'cuda:0'
CAP, LOW, GAP = dict(glass=.0040, wood=.0050, ice=.0055), dict(glass=.0022, wood=.0024, ice=.0030), 1.4          # largest radius, smallest radius used for contact, distance between balls in radii
@wp.kernel
def inward(mesh: wp.uint64, p: wp.array(dtype=wp.vec3), n: wp.array(dtype=wp.vec3), cap: float, c: wp.array(dtype=wp.vec3), r: wp.array(dtype=float)):
    i = wp.tid(); d = -n[i]; q = wp.mesh_query_ray(mesh, p[i] + d * 2e-5, d, .06); a = float(.03)
    if q.result: a = .5 * (q.t + 2e-5)
    a = wp.min(a, cap); x = p[i] + d * a; e = wp.mesh_query_point_no_sign(mesh, x, .06); r[i] = 0.
    if e.result:
        l = wp.length(wp.mesh_eval_position(mesh, e.face, e.u, e.v) - x)
        if l > .78 * a and a > 3e-4: r[i] = wp.min(l, cap); c[i] = x
@wp.kernel
def thin(grid: wp.uint64, x: wp.array(dtype=wp.vec3), s: wp.array(dtype=float), u: wp.array(dtype=float), st: wp.array(dtype=int), out: wp.array(dtype=int), smax: float):
    i = wp.tid(); out[i] = st[i]
    if st[i] != 0: return
    best = int(1); q = wp.hash_grid_query(grid, x[i], smax); j = int(0)
    while wp.hash_grid_query_next(q, j):
        if j == i or st[j] == 2: continue
        if wp.length(x[j] - x[i]) < wp.min(s[i], s[j]):
            if st[j] == 1: out[i] = 2; return
            if u[j] > u[i]: best = 0
    if best == 1: out[i] = 1
def fill(zone):
    t0 = time.time(); d = np.load(f'{ROOT}/cache/frac/{zone}.npz'); V, T, f, fc, cls, N = d['V'].astype(np.float32), d['T'], d['frag'], d['fc'].astype(np.float32), d['cls'], d['N']; n = len(fc); r = np.random.default_rng(4)
    k = int(np.ceil(n ** (1 / 3))) + 1; cell = np.stack(np.unravel_index(np.arange(n), (k, k, k)), 1).astype(np.float32) * .62; long = np.nonzero(np.ptp(np.stack([np.minimum.reduceat(V[np.argsort(f, kind='stable')][:, 0], np.r_[0, np.cumsum(np.bincount(f, minlength=n))[:-1]]), np.maximum.reduceat(V[np.argsort(f, kind='stable')][:, 0], np.r_[0, np.cumsum(np.bincount(f, minlength=n))[:-1]])]), 0) > .5)[0]
    cell[long] = np.stack([np.zeros(len(long)), np.arange(len(long)) * 1.3, np.full(len(long), -3.)], 1)          # the pieces stand far apart, so every question is answered by the piece itself
    X = V - fc[f] + cell[f]; mesh = wp.Mesh(points=wp.array(X, dtype=wp.vec3, device=dev), indices=wp.array(T.astype(np.int32).ravel(), dtype=int, device=dev)); a, b, c = X[T[:, 0]], X[T[:, 1]], X[T[:, 2]]; nn = np.cross(b - a, c - a); ar = np.linalg.norm(nn, axis=1) / 2; nn /= np.maximum(2 * ar[:, None], 1e-12)
    vol = np.bincount(f[T[:, 0]], ((a - cell[f[T[:, 0]]]) * nn).sum(1) * ar / 3, n); print(zone, n, 'pieces, turned inside out:', int((vol < 0).sum())); nn[(vol < 0)[f[T[:, 0]]]] *= -1
    low = LOW[zone]; dens = 5. / (GAP * low) ** 2; m = np.floor(ar * dens + r.random(len(ar))).astype(int); ti = np.repeat(np.arange(len(T)), m); u, v = r.random(len(ti)).astype(np.float32), r.random(len(ti)).astype(np.float32); s = u + v > 1; u[s], v[s] = 1 - u[s], 1 - v[s]; p = a[ti] + (b - a)[ti] * u[:, None] + (c - a)[ti] * v[:, None]
    P, NN = wp.array(p, dtype=wp.vec3, device=dev), wp.array(nn[ti].astype(np.float32), dtype=wp.vec3, device=dev); C, R = wp.zeros(len(p), dtype=wp.vec3, device=dev), wp.zeros(len(p), dtype=float, device=dev); wp.launch(inward, len(p), [mesh.id, P, NN, CAP[zone], C, R], device=dev); R = R.numpy(); ok = R > 0; x = C.numpy()[ok]; rr = R[ok]; pc = f[T[ti[ok], 0]]
    # tips and corners that no ball reaches get a tiny one of their own
    tip = np.unique(np.concatenate([np.round(X * 5e3).astype(np.int64), f[:, None]], 1), axis=0, return_index=True)[1]; w = cell[f[tip]] - X[tip]; lw = np.linalg.norm(w, axis=1, keepdims=True); w = X[tip] + w * np.minimum(.0006 / np.maximum(lw, 1e-9), .3); nt = len(tip)
    sp = np.concatenate([GAP * np.maximum(rr, low), np.full(nt, .0046)]).astype(np.float32); pr = np.concatenate([r.random(len(x)) + .5 * np.round(3 * rr / CAP[zone]), r.random(nt) - 2]).astype(np.float32); x, rr, pc = np.concatenate([x, w.astype(np.float32)]), np.concatenate([rr, np.full(nt, .0004, np.float32)]), np.concatenate([pc, f[tip]]); sx = float(sp.max()); xs, ss = wp.array(x, dtype=wp.vec3, device=dev), wp.array(sp, dtype=float, device=dev); pr = wp.array(pr, dtype=float, device=dev); st, o = wp.zeros(len(x), dtype=int, device=dev), wp.zeros(len(x), dtype=int, device=dev); g = wp.HashGrid(256, 256, 256, dev); g.build(xs, sx)
    for it in range(48):
        wp.launch(thin, len(x), [g.id, xs, ss, pr, st, o, sx], device=dev); st, o = o, st
        if it % 4 == 3 and not (st.numpy() == 0).any(): break
    keep = st.numpy() == 1; H, B, Rr = x[keep] - cell[pc[keep]] + fc[pc[keep]], pc[keep], rr[keep]; none = np.setdiff1d(np.arange(n), B); H = np.concatenate([H, fc[none]]); B = np.concatenate([B, none]); Rr = np.concatenate([Rr, np.full(len(none), .001)]); q = np.argsort(B, kind='stable'); H, B, r0, Rr = H[q].astype(np.float32), B[q].astype(np.int32), np.maximum(Rr[q], .0004).astype(np.float32), np.maximum(Rr[q], low).astype(np.float32)
    np.savez(f'{ROOT}/cache/frac/balls_{zone}.npz', H=H, R=Rr, B=B, r=r0); k = np.bincount(B, minlength=n); print(f'   {len(p)} tries, {len(H)} balls ({int((r0 < .00041).sum())} tiny), per piece 10/50/90/100 %: {np.percentile(k, (10, 50, 90, 100)).astype(int)}, without: {len(none)}, undecided {int((st.numpy() == 0).sum())} after {it + 1} rounds, good tries {ok.mean():.2f}, radius mm {np.percentile(r0, (1, 10, 50, 99)) * 1000}, {time.time() - t0:.0f} s', flush=True)
for z in sys.argv[1:] or ('ice', 'glass', 'wood'): fill(z)
