"""Hold Still, green: the tree itself while it is young (age 1 to about 900 years). Every branch is born at the tip, stays at its height, grows longer, sinks, dies in the shade and drops.
hero = Hero(); s = hero.state(age) -> dict with wood soup, spray points, bough points, cone points."""
import numpy as np, film
import green_mesh as G
from green_mesh import nrm, turn, frame, rot_to, quat, Cords, GA

XS = np.arange(0, 13., .042)          # spray places along a branch, metres from the stem (they never move along it)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def stem_radius(z, a):
    """film.radius, but a small tree gets a slim stem (film.radius alone gives a seedling of 2 cm a stem of 5 cm)"""
    d = np.maximum(film.height(a) - np.asarray(z, float), 0.); return np.minimum(film.radius(z, a), .00055 + .010 * d + .0006 * d * d)


class Hero:
    def __init__(s, seed=7):
        g = np.random.default_rng(seed); z = [.045]
        while z[-1] < 83.6: z.append(z[-1] + (.028 + .060 * smooth(.2, 6, z[-1])) * g.uniform(.55, 1.45))
        s.z = np.array(z); n = s.n = len(z); s.az = np.arange(n) * GA + g.normal(0, .35, n); s.t0 = film.tip_age(s.z); s.vig = np.clip(g.lognormal(0, .22, n), .55, 1.6); s.big = g.random(n) ** 3; s.rnd = g.random(n); s.pj = g.normal(0, .13, n); s.shade = g.normal(0, 3.5, n); s.seed = seed
        s.curl = g.uniform(.10, .30, n); s.side = g.normal(0, .08, n); s.thin = g.random(n)

    # ---- one branch: length, steepness, curve at a given age
    def length(s, a, i):
        d = np.maximum(film.height(a) - s.z[i], 0.); old = smooth(120, 420, a); vold = smooth(420, 900, a)
        fat = smooth(280, 620, a); k = .30 + .52 * old + .42 * fat + .10 * vold; p = .92 - .30 * old - .03 * fat; L = k * d ** p * s.vig[i] * d / (d + .07 + .25 * smooth(.6, 3.2, float(film.height(a)))); cap = 3.4 + 2.2 * old + 1.6 * fat + 5.0 * vold * s.big[i] + 1.0 * vold
        L = cap * (1 - np.exp(-L / cap)); da = np.abs((np.degrees(s.az[i]) - 20. + 180) % 360 - 180); side = 1 - smooth(34, 62, da)      # the big neighbour shaded this side: shorter branches, and room for its limb to fall
        L = np.where(side > 0, L * (1 - side) + side * 4.9 * (1 - np.exp(-L / 4.9)), L); w = s.gap(a, i); c = 1.15 + 1.5 * (1 - smooth(7, 20, d)) + 1.1 * s.big[i]; db = np.abs((np.degrees(s.az[i]) - 40. + 180) % 360 - 180); L = L * (1 + .16 * smooth(42, 62, db) * (1 - smooth(85, 120, db)) * smooth(400, 650, a) * smooth(14, 22, s.z[i]) * (1 - smooth(52, 62, s.z[i])))
        return np.where(w > 0, L * (1 - w) + w * c * (1 - np.exp(-L / c)), L)

    def gap(s, a, i):
        """0..1: on the side of the big neighbour (compass 5 to 75, 18 to 58 m up) an old crown is open and the stem shows"""
        if s.seed != 7: return np.zeros(len(np.atleast_1d(i)))
        d = np.maximum(film.height(a) - s.z[i], 0.); da = np.abs((np.degrees(s.az[i]) - 40. + 180) % 360 - 180); return (1 - smooth(30, 52, da)) * smooth(12, 19, s.z[i]) * (1 - smooth(55, 62, s.z[i])) * smooth(5, 14, d)

    def pitch(s, a, i):
        d = np.maximum(film.height(a) - s.z[i], 0.); old = smooth(120, 420, a); w = 5.5 + 5 * old
        return 1.12 * np.exp(-d / w) - .42 * (1 - np.exp(-d / (3.4 * w))) + s.pj[i] + .10

    def base(s, a):
        """height of the lowest living branch"""
        H = film.height(a); return np.interp(a, [0, 14, 30, 60, 100, 200, 350, 900], [0, 0, 1.2, 5, 11, 22, 31, 38])

    def branches(s, a, i):
        """as Cords, from the bark outwards"""
        L = s.length(a, i); p = s.pitch(a, i); az = s.az[i]; h = np.stack([np.sin(az), np.cos(az), 0 * az], 1); up = np.array([0, 0, 1.]); d = h * np.cos(p)[:, None] + up * np.sin(p)[:, None]; r = stem_radius(s.z[i], a)
        b = up * (s.curl[i] + .10 * (p < 0) + .10)[:, None] + np.stack([-h[:, 1], h[:, 0], 0 * az], 1) * s.side[i][:, None]
        rr = np.minimum(.0035 + .0105 * L ** 1.15, .0007 + .0125 * L); rr = np.minimum(rr, np.maximum(r * .6, .0006)); return Cords(h * (r * .85)[:, None] + up * s.z[i][:, None], d, L, b, rr, np.minimum(.0032, rr * .55), s.rnd[i], np.clip(L / .25, .1, 1), np.clip(L / .5, 0, 1))

    def state(s, a, near=9., far=200., cones=True, sprays=8, boughs=8):
        """near: metres below the tip with single sprays; below that whole branch ends (boughs)"""
        a = max(float(a), .30); H = float(film.height(a)); near = max(near, H - 64.); d = H - s.z; zb = s.base(a) + s.shade; lo_, hi_ = getattr(s, 'cut', (-1e9, 1e9)); live = (d > .01) & ((s.z > zb) | (a < 14)) & (d < far) & (s.z >= lo_) & (s.z < hi_); i = np.where(live)[0]; g = np.random.default_rng(s.seed + 1); C = s.branches(a, i); out = {'H': H, 'age': a}; din = d[i]
        isn = s.close(i, din, near, H); P = []; W = []
        # --- close to the tip: sprays one by one, on the branch itself and on side branches
        hl = np.clip((s.z[i] - zb[i]) / 2.5 + (a < 14) * 1., .12, 1); N = np.where(isn)[0]; Cn = C.take(N); gid = i[N]
        if len(N): P.append(s.sprays_on(Cn, gid, a, W, g))
        # --- the leader: sprays straight on the stem near the tip
        out['wood'] = [C.tubes(7, 5)] + [w.tubes(4, 4) for w in W]
        if P and len(P[0]['pos']):
            q = {k: np.concatenate([p[k] for p in P]) for k in P[0]}; ky = q.pop('key'); q['scl'] = q['scl'] * (.25 + .75 * smooth(.2, 1.5, H)); q['idx'] = (ky * 7919 % 1.0 * sprays).astype(int) % sprays; q['brown'] = ((ky * 3571 % 1.0) < .012 + .28 * np.clip((q['dist'] - .45) / .4, 0, 1)) * 1.; out['spray'] = q
        F = np.where(~isn)[0]
        if len(F): b = out['bough'] = s.boughs_on(C.take(F), i[F], boughs); own = b.pop('own'); w = hl[F][own]; op = s.gap(a, i[F])[own]; b['scl'] = b['scl'] * w ** .5 * (1 - op * np.where(s.thin[i[F]][own] < .45, .85, .0)); b['brown'] = np.where(w < .8, .9 * (1 - w), 0.)
        # --- dead stubs just under the living crown
        if a > 20:
            j = np.where((s.z < zb) & (s.z > zb - 9) & (s.thin < .34) & (s.z >= lo_) & (s.z < hi_))[0]
            if len(j): D = s.branches(a, j); q = (s.thin[j] / .34); fd = np.clip((s.z[j] - zb[j] + 9) / 3, 0, 1); D.L = np.minimum(D.L, 4.5) * (.05 + .62 * q ** 2.6) * fd + .02; D.r0 = np.maximum(D.r0 * (.35 + .9 * s.big[j]), .008); D.b = D.b * .5 + np.stack([np.sin(j * 2.1), np.cos(j * 3.7), -.6 + np.sin(j * 5.3)], 1) * .16; D.dead[:] = .75; D.r1 = D.r0 * .45; W_ = np.random.default_rng(3); out['wood'].append(D.tubes(8, 6, .0)); k = np.where(D.L > .7)[0]; E = D.take(k); e, dd = E.at(np.arange(len(k)), np.full(len(k), .55)); out['wood'].append(Cords(e, nrm(dd + np.stack([np.sin(k * 7.1), np.cos(k * 4.3), np.sin(k * 1.9)], 1) * .9), E.L * .4, [0, 0, .1], E.r0 * .4, .004, E.rnd, 1., 1., .75).tubes(5, 5))
        if cones and a > 60 and 'spray' in out:
            q = out['spray']; rr_ = np.hypot(q['pos'][:, 0], q['pos'][:, 1]); lim = .62 * s.length(a, np.clip(np.searchsorted(s.z, q['pos'][:, 2]), 0, s.n - 1)); k = np.where((q['h'] % 1. < .035 + .045 * smooth(150, 400, a)) & (q['scl'] > .55) & (q['dist'] > .10) & (q['dist'] < .62) & (rr_ > lim))[0]; m = np.repeat(k, 2 + (q['h'][k] * 977 % 3.4).astype(int)); u = np.random.default_rng(5).random((len(m), 4))
            pos = q['pos'][m] + q['dir'][m] * (.08 + .16 * u[:, :1]); dr = nrm(turn(q['dir'][m], .7 + .8 * u[:, 1], 6.28 * u[:, 2]) - [0, 0, .5]); out['cone'] = dict(pos=pos, R=rot_to(dr, u[:, 3] * 6.28), scl=1.0 + .35 * u[:, 0], idx=(u[:, 1] * 3).astype(int), brown=(u[:, 2] < .3) * 1.)
        return out

    def close(s, i, d, near, H): return d < near * (1 + .22 * (s.thin[i] - .5))          # which branches carry single sprays

    def sprays_on(s, C, gid, a, W, g):
        L = C.L; n = len(C); nk = 200; res = []
        old = smooth(120, 420, a); young = 1 - smooth(130, 330, a)                  # later on branches grow 7 cm from picture to picture: sprays come and go more slowly then
        def h(*k):                       # the same random number for the same place on the tree, whatever the age
            x = np.sin(sum(np.asarray(v, float) * c for v, c in zip(k, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453; return x - np.floor(x)
        # direct sprays along the outer part of the branch
        def lay(par, key, step, keep, size, lift, tint):
            m = int(par.L.max() / step) + 1; x = (np.arange(m) + .3)[None] * step; k = np.arange(m)[None]; r = par.L[:, None] - x; ok = (r > -.0) & (r < keep[:, None] if np.ndim(keep) else r < keep); ii, kk = np.where(ok); xx = x[0, kk]; rr = r[ii, kk]; t = xx / par.L[ii]; p, d = par.at(ii, t); u = h(key[ii], kk + 1); v = h(key[ii], kk + 1, 3.); w = h(key[ii], kk + 1, 9.)
            sc = size * np.clip(((rr + .035 * young + .008) / .42) ** (.62 + .23 * (1 - young)), .04, 1.) * (.72 + .5 * u); az = kk * GA + key[ii] * 2.1 + (v - .5) * .8; q = turn(d, .80 - .30 * np.clip(1 - rr / .5, 0, 1) + (w - .5) * .4, az); q = nrm(q + np.array([0, 0, 1.]) * (lift * (.5 + v * .8))[:, None]); lim = (keep if np.ndim(keep) == 0 else keep[ii]) * (.55 + .5 * u); keepm = (w < .93) & (rr < lim); sc = sc * np.clip((lim - rr) / (.16 + .34 * (1 - young)), .02, 1) ** (.7 + .3 * (1 - young))
            res.append(dict(pos=p[keepm], dir=q[keepm], scl=sc[keepm], key=u[keepm] * .001 + v[keepm], h=u[keepm] * 13.7 + v[keepm], dist=rr[keepm], spin=(w * 6.28)[keepm], tint=(tint + .35 * (np.clip(1 - rr / .35, 0, 1) - .5) + .5 * (v - .5))[keepm]))
            e = par.at(np.arange(len(par)), np.ones(len(par))); u = h(key, 77.); res.append(dict(pos=e[0] - e[1] * .02, dir=e[1], scl=size * np.clip((par.L / .42) ** .6, .1, 1.) * (.8 + .3 * u), key=u, h=u * 13.7 + .5, dist=0 * u, spin=u * 40, tint=tint + .25 + 0 * u))
        lay(C, gid.astype(float), .046, .75 + .25 * old, .92, .28, 0.)
        # side branches: alternate left and right, from .22 m on, each with its own sprays
        step = .105; m = int(L.max() / step) + 1; x = (np.arange(m) + .9) * step; r = L[:, None] - x[None]; ii, kk = np.where((r > .12) & (r < (2.0 + .8 * old))); xx = x[kk]; rr = r[ii, kk]; p, d = C.at(ii, xx / L[ii]); u, v, w = h(gid[ii], kk, 5.), h(gid[ii], kk, 6.), h(gid[ii], kk, 7.); ok = (rr < (2.0 + .8 * old) * (.55 + .5 * w)) & (u < .94)
        ii, kk, rr, p, d, u, v, w = [q[ok] for q in (ii, kk, rr, p, d, u, v, w)]
        if len(ii):
            sd = nrm(np.cross(d, [0, 0, 1.])); sg = np.where(kk % 2 == 0, 1., -1.)[:, None]; an = .95 - .25 * np.exp(-rr); q = nrm(d * np.cos(an)[:, None] + sd * sg * np.sin(an)[:, None] + np.array([0, 0, 1.]) * ((v - .35) * .9)[:, None]); l2 = np.minimum((.52 + .16 * old) * rr ** .8 * (.45 + .95 * u ** 1.6), 1.15 + .35 * old) * np.clip(((2.0 + .8 * old) * (.55 + .5 * w) - rr) / (.35 + .5 * (1 - young)), .04, 1); S = Cords(p, q, l2, d * .14 + np.array([0, 0, 1.]) * (.10 + .16 * v[:, None]), np.minimum(.0010 + .0085 * l2, .010), np.minimum(.0022, .0008 + .004 * l2), u, np.clip(l2 / .25, .1, 1), np.clip(l2 / .5, 0, 1)); W.append(S); lay(S, gid[ii] * 41. + kk, .040, .70, .90, .34, -.04)
        q = {k: np.concatenate([p[k] for p in res]) for k in res[0]}; q['key'] = q['key'] % 1.; return q

    def boughs_on(s, C, gid, nb):
        """whole branch ends for everything further below the tip"""
        L = C.L; m = 62; k = np.arange(m)[None]; u = np.random.default_rng(11).random((s.n, m, 4))[gid]; x = .22 * k + .16 * u[..., 0]; r = L[:, None] - x; keep = np.minimum(L[:, None] * .62, 2.6); ok = (r > 0) & (r < keep); ii, kk = np.where(ok); rr = r[ii, kk]; uu = u[ii, kk]; fade = np.clip(rr / .30 + .12, 0, 1) * np.clip((keep[ii, 0] - rr) / .5, .05, 1) ** .6
        # one more bough sits right at the end of every branch
        ne = len(C); ii = np.concatenate([ii, np.arange(ne)]); rr = np.concatenate([rr, np.zeros(ne)]); fade = np.concatenate([fade, np.ones(ne)]); uu = np.concatenate([uu, np.random.default_rng(12).random((s.n, 4))[gid]]); sg = np.concatenate([np.where(kk % 2 == 0, 1., -1.), np.zeros(ne)])
        p, d = C.at(ii, 1 - rr / L[ii]); sd = nrm(np.cross(d, [0, 0, 1.])); q = nrm(d + sd * (sg * (.75 + .5 * uu[:, 1]))[:, None] + np.array([0, 0, 1.]) * (.10 + .55 * (uu[:, 2] - .3))[:, None]); up = np.array([0, 0, 1.]); x = nrm(up - q * (q @ up)[:, None]); R = np.stack([x, np.cross(q, x), q], -1)
        return dict(own=ii, pos=p, R=R, scl=fade * np.clip(.42 * L[ii] ** .55, .25, .95) * (.75 + .45 * uu[:, 3]), idx=(uu[:, 0] * 97 % 1 * nb).astype(int), tint=(uu[:, 1] - .5) * .5 - .1)

    def needles(s, a):
        """seed leaves and the long soft needles of the first years (green_seedling), on the stem and on the first branches. Fades out between 1.2 and 3 m of height"""
        import green_seedling as Y
        H = float(film.height(a)); out = [Y.leaves(a, s.seed)]; i = np.where((s.z < min(H, 2.2)) & (s.z < H))[0]
        if len(i) and H < 3.4: out.append(Y.branch_needles(s, a, s.branches(a, i), i))
        out = [o for o in out if o is not None]; return G.join(out) if out else None

    def stem(s, a, z0=0., nz=90, ns=20):
        """the round stem up to the tip; near the tip it ends in the green leader. UV in metres"""
        H = float(film.height(a)); z = H + .0005 - np.linspace(0, (H + .0005 - z0) ** .5, nz)[::-1] ** 2; r = np.maximum(stem_radius(z, a), .0004 + .0060 * np.minimum(H - z, 1.)); th = np.linspace(0, 2 * np.pi, ns + 1); v = np.stack([np.sin(th)[None] * r[:, None], np.cos(th)[None] * r[:, None], np.repeat(z[:, None], ns + 1, 1)], -1); uv = np.stack([th[None] / 6.2832 * np.maximum(np.round(2 * np.pi * r.max() / 1.2), 1) * np.ones((nz, 1)), np.repeat(z[:, None], ns + 1, 1) / 1.2], -1)
        k = np.arange(nz - 1)[:, None] * (ns + 1) + np.arange(ns)[None]; q = np.stack([k, k + 1, k + ns + 2, k + ns + 1], -1).reshape(-1, 4)[:, ::-1]; f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); c = np.zeros((nz, ns + 1, 4)); c[..., 0] = (1 - .85 * smooth(.25, 1.6, H - z) * smooth(1.5, 4., a))[:, None]; c[..., 1] = smooth(.05, .8, H - z)[:, None]; c[..., 2] = 1
        s_ = G.soup(v.reshape(-1, 3), f, c.reshape(-1, 4)); return s_, uv.reshape(-1, 2)[s_['f'].ravel()]

    def leader(s, a, seed=2):
        """the shoot at the very top: long scale leaves around the stem"""
        H = float(film.height(a)); w = float(smooth(.3, 1.6, H)); l = min(.55, H * .9) * w + 1e-4
        if w < .02: return None
        c = Cords([[0, 0, H - l]], [[0, 0, 1.]], l, [[.02, .01, 0]], .0055, .0018, .6, .25, 0.); g = np.random.default_rng(seed); return G.join([c.tubes(14, 6), G.leaves(c, 700, .011 * w ** .3, .0013, (.35, .5), g)])
