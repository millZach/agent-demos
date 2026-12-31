"""The scrap that stays on the horn, as real cloth: from the moment of the tear until it has blown free. Its first shape is the band's own.
python fin_sim.py [key=value ...]     writes data/fin/sim.npz: a flat net of rest points (metres along the hem and across), and where every one of them is, 60 times a second"""
import os, sys, time
import numpy as np, warp as wp
from layout import *
from fin_time import *
import fin_move as M

wp.config.quiet = True; wp.init(); dev = 'cuda:0'
P = dict(h=.085, sub=20, its=5, mass=.42, end=25., wind=15., g=9.8, back=46., gust=1., damp=.35, seed=4, up=.20, bend=.05, liftg=.25)
for a in sys.argv[1:]: k, v = a.split('=', 1); P[k] = type(P[k])(float(v))


@wp.kernel
def move(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), wind: wp.vec3, gust: float, t: float, g: float, k: float, damp: float, dt: float):
    """Weight, and the wind: it pushes along the normal, a little along the cloth. Its eddies are larger than the sail and smaller."""
    j, i = wp.tid(); n0 = x.shape[0]; n1 = x.shape[1]
    if w[j, i] == 0.: return
    a = x[wp.min(j + 1, n0 - 1), i] - x[wp.max(j - 1, 0), i]; b = x[j, wp.min(i + 1, n1 - 1)] - x[j, wp.max(i - 1, 0)]; n = wp.normalize(wp.cross(a, b)); q = x[j, i]; r = q - wind * t * .8
    e = wp.vec3(wp.sin(r[1] * .23 + 1.3 * t) + .6 * wp.sin(r[2] * .61 - 2.1 * t + r[0] * .3), wp.sin(r[2] * .27 + 1.1 * t + 2.) + .6 * wp.sin(r[0] * .55 + 2.6 * t), .8 * wp.sin(r[0] * .25 - 1.2 * t + 4.) + .6 * wp.sin(r[1] * .63 + 2.4 * t + 1.)) * gust
    u = wind + e; vel = v[j, i] + wp.vec3(0., 0., -g * dt); rel = u - vel; c = wp.dot(rel, n); f = 1. - wp.exp(-k * wp.abs(c) * dt); vel = vel + n * (c * f) + (rel - n * c) * (1. - wp.exp(-damp * dt * .5)); s = wp.length(vel)
    if s > 70.: vel = vel * (70. / s)
    p[j, i] = q + vel * dt


@wp.kernel
def link(p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), dj: int, di: int, mj: int, oj: int, mi: int, oi: int, sj: int, si: int, L: float, kp: float, kc: float):
    a, b = wp.tid(); j = (a // sj) * mj + a % sj + oj; i = (b // si) * mi + b % si + oi; j2 = j + dj; i2 = i + di
    if j >= p.shape[0] or i >= p.shape[1] or j2 >= p.shape[0] or i2 >= p.shape[1] or i2 < 0: return
    wa = w[j, i]; wb = w[j2, i2]
    if wa < 0. or wb < 0. or wa + wb == 0.: return          # below nothing: no cloth there
    d = p[j2, i2] - p[j, i]; l = wp.length(d)
    if l < 1e-6: return
    k = kp if l > L else kc
    c = d * (k * (l - L) / l / (wa + wb)); p[j, i] = p[j, i] + c * wa; p[j2, i2] = p[j2, i2] - c * wb


@wp.kernel
def rope(p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), at: wp.vec3, far: wp.array2d(dtype=float)):
    """No point can be farther from the place where it is held than there is cloth between them."""
    j, i = wp.tid()
    if w[j, i] <= 0.: return
    d = p[j, i] - at; l = wp.length(d); m = far[j, i]
    if l > m: p[j, i] = at + d * (m / l)


@wp.kernel
def rock(p: wp.array2d(dtype=wp.vec3), x: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), m: wp.uint64, gap: float, near: wp.array2d(dtype=float)):
    """Never into the rock; on it the cloth drags."""
    j, i = wp.tid()
    if w[j, i] <= 0.: return
    q = wp.mesh_query_point_sign_normal(m, p[j, i], .7)
    if not q.result: return
    c = wp.mesh_eval_position(m, q.face, q.u, q.v); d = p[j, i] - c; l = wp.length(d) * q.sign; e = gap * near[j, i]
    if l < e:
        n = wp.normalize(d) * q.sign if wp.length(d) > 1e-5 else wp.mesh_eval_face_normal(m, q.face); y = c + n * e; s = y - x[j, i]; s = s - n * wp.dot(s, n); p[j, i] = y - s * .45


@wp.kernel
def put(x: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), at: wp.array(dtype=wp.vec2i), y: wp.array(dtype=wp.vec3)): k = wp.tid(); a = at[k]; x[a[0], a[1]] = y[k]; p[a[0], a[1]] = y[k]; v[a[0], a[1]] = wp.vec3(0., 0., 0.)


@wp.kernel
def done(x: wp.array2d(dtype=wp.vec3), v: wp.array2d(dtype=wp.vec3), p: wp.array2d(dtype=wp.vec3), w: wp.array2d(dtype=float), dt: float):
    j, i = wp.tid()
    if w[j, i] < 0.: return
    u = (p[j, i] - x[j, i]) / dt; s = wp.length(u)
    if s > 60.: u = u * (60. / s)          # nothing here is faster than a storm
    v[j, i] = u; x[j, i] = x[j, i] + u * dt


def main():
    t0 = time.time(); h = P['h']; T, Y = np.meshgrid(np.arange(-3, int(9.4 / h) + 4) * h, np.arange(-3, int((M.N + M.YT + 2.2) / h) + 4) * h - M.N); inside = M.on_sheet(T, Y); n0, n1 = T.shape
    X0 = M.sheet_at(T, Y, T_TEAR); hole, edge = M.hole_at(T, Y); W = np.where(inside & (hole > 0), 1., -1.).astype(np.float32); ring = (hole > 0) & (hole < .32) & inside; print(f'{(W > 0).sum()} points of cloth, {ring.sum()} of them hold it on the rock', flush=True)
    A = lambda a, t=float: wp.array(np.ascontiguousarray(a, np.float32), dtype=t, device=dev); x = A(X0, wp.vec3); p = wp.clone(x); v = wp.zeros_like(x); axis = np.array([M.axis(4.8)]); k_air = .72 / P['mass']
    q = np.load(f'{DATA}/rocks_horn.npz'); q2 = np.load(f'{DATA}/rocks_peak.npz'); near = (np.hypot(q2['V'][:, 0] - S[0], q2['V'][:, 1] - S[1]) < 32); f2 = q2['F'][near[q2['F']].all(1)]; V = np.vstack([q['V'], q2['V']]); F = np.vstack([q['F'], f2 + len(q['V'])]); used = np.zeros(len(V), bool); used[F] = True; new = np.cumsum(used) - 1; mesh = wp.Mesh(points=A(V[used], wp.vec3), indices=wp.array(new[F].ravel().astype(np.int32), dtype=int, device=dev))
    held_at = X0[ring].mean(0); far = np.hypot(T - T[ring].mean(), Y - Y[ring].mean()) * 1.01 + .5; far = A(far); soft = A(np.clip((hole - .2) / .8, .12, 1.) * (inside * 1. + (~inside) * 0))          # around the horn the cloth lies closer to it
    fam = [(0, 1, 1., .9), (1, 0, 1., .9), (1, 1, .5, .3), (1, -1, .5, .3), (0, 2, P['bend'], P['bend']), (2, 0, P['bend'], P['bend']), (0, 6, .6, 0.), (6, 0, .6, 0.), (0, 24, .7, 0.), (24, 0, .7, 0.), (0, 4, P['bend'] * .5, P['bend'] * .5), (4, 0, P['bend'] * .5, P['bend'] * .5)]

    def links():
        for dj, di, kp, kc in fam:
            L = h * float(np.hypot(dj, di))
            for c in (0, 1):
                if dj == 0: wp.launch(link, (n0, n1 // 2 + 2), [p, w, 0, di, 1, 0, 2 * di, c * di, 1, di, L, kp, kc], device=dev)
                elif di == 0: wp.launch(link, (n0 // 2 + 2, n1), [p, w, dj, 0, 2 * dj, c * dj, 1, 0, dj, 1, L, kp, kc], device=dev)
                else: wp.launch(link, (n0 // 2 + 1, n1), [p, w, dj, di, 2, c, 1, 0, 1, 1, L, kp, kc], device=dev)

    def wind(t):
        """After the pull has gone, the wind of the height takes over: from the west, in gusts, a little from below."""
        a = ss(t, T_TEAR, T_TEAR + .40); az = np.radians(-21 + a * (133 + 14 * np.sin(2.1 * t) + 8 * np.sin(5.3 * t + 1))); f = P['wind'] * (.35 + .65 * a) * (1 + .30 * np.sin(2 * np.pi * (t - 21.35) / .83) * (t > 21.2) + .10 * np.sin(17. * t)); f *= 1 + .35 * ss(t, T_SLIP, T_FREE); free = ss(t, T_FREE, T_FREE + .5); up = P['up'] + .14 * np.sin(3.1 * t + 1.) * a + .30 * free; return np.array([np.sin(az), np.cos(az), up]) * f * (1 - .35 * free)
    N_ = int(round((P['end'] - T_TEAR) * 60)) + 1; out = np.zeros((N_, n0, n1, 3), np.float32); dt = 1 / 60 / P['sub']; torn = M.torn_at(T); band = Y > torn - 1.2 * h; W_ = W.copy(); X = X0.copy(); freed = np.zeros(n1, bool); d3 = np.r_[M.d, 0.]; ring0 = X0[ring]; h0 = ring0[:, 2] - S[2]; mid0 = np.array([M.axis(a) for a in h0]); w = A(W_); ij = np.argwhere(ring).astype(np.int32); Iw = wp.array(ij, dtype=wp.vec2i, device=dev); Yw = wp.zeros(len(ij), dtype=wp.vec3, device=dev)
    for f in range(N_):
        t = T_TEAR + f / 60; out[f] = x.numpy(); s_ = float(M.creep(t)); free = t >= T_FREE
        if f % 1 == 0:          # the torn edge comes loose thread by thread, and the pull that was in the cloth throws it back
            when = T_TEAR + TEAR_TIME * T[0] / 9.4; new = (when <= t) & ~freed; freed |= new; W_ = np.where(band & ~freed[None] & (W > 0), 0, W); W_ = np.where(ring & (not free), 0, W_); w.assign(W_.astype(np.float32))
            if new.any(): vv = v.numpy(); pw = np.clip((Y - .5) / M.YT, 0, 1)[:, new]; vv[:, new] += (pw[..., None] * (-d3 * P['back'] + np.array([1.5, 0, 2.5]))) * (W[:, new] > 0)[..., None]; v.assign(vv)
        for s in range(P['sub']):
            tt = t + s * dt
            if not free:
                up = float(M.creep(tt)); at = h0 + up * (1 - .15 * np.clip((h0 - 4.8) / 2, -1, 1)); g_ = np.array([M.axis(a) for a in (4.8 + up,)])[0] - M.axis(4.8); y = ring0 + np.r_[g_[:2], 0] + np.array([0, 0, 1.]) * (at - h0)[:, None]; shrink = 1 - .45 * ss(up, .5, 4.); c_ = y.mean(0); y = c_ + (y - c_) * [shrink, shrink, 1.]
                Yw.assign(y.astype(np.float32)); wp.launch(put, len(ij), [x, p, v, Iw, Yw], device=dev); hold = wp.vec3(*[float(q_) for q_ in c_])
            wn = wind(tt); G_ = P['g'] * (1 - (1 - P['liftg']) * float(ss(tt, T_FREE, T_FREE + .4))); wp.launch(move, (n0, n1), [x, v, p, w, wp.vec3(*[float(q_) for q_ in wn]), P['gust'] * 2.6, float(tt), G_, k_air, P['damp'], dt], device=dev)
            for k in range(P['its']):
                links()
                if not free: wp.launch(rope, (n0, n1), [p, w, hold, far], device=dev)
            if t < T_FREE + .4: wp.launch(rock, (n0, n1), [p, x, w, mesh.id, .16, soft], device=dev)
            wp.launch(done, (n0, n1), [x, v, p, w, dt], device=dev)
        if f % 30 == 0: q_ = x.numpy()[W > 0]; vv = v.numpy()[W > 0]; print(f'{t:.2f} s: middle {q_.mean(0) - S}, speed {np.linalg.norm(vv, axis=1).mean():.1f} m/s, most {np.linalg.norm(vv, axis=1).max():.0f}, {time.time()-t0:.0f} s', flush=True)
    os.makedirs(f'{DATA}/fin', exist_ok=True); np.savez(f'{DATA}/fin/sim.npz', X=M.fill(out, W > 0), T=T[0], Y=Y[:, 0], on=W > 0, t0=T_TEAR); print(f'saved, {time.time()-t0:.1f} s', flush=True)


if __name__ == '__main__': main()
