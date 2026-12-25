"""Hold Still, green: the other trees of the forest. conifer(kind, H, seed) -> dict(wood, trunk, uv, bough points). Trunk foot at the origin."""
import numpy as np
import green_mesh as G
from green_mesh import nrm, turn, Cords, GA
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
UP = np.array([0, 0, 1.])

# slope: branch length per metre below the top, power, cap (share of H), spacing of the branch rings (m), branches in a ring, steepness at the top and low down (rad), upward curl, foliage kept from the branch end (m), distance between boughs, bough size, living crown from this share of H, trunk width (share of H), gaps, bark
SPEC = dict(
    white=dict(k=.56, p=.80, cap=.105, ring=.36, per=5, top=.60, low=-.55, w=.16, curl=.22, keep=3.4, step=.21, size=1.30, base=.33, dbh=.022, gap=.10, unit='fir', tint=0.),
    red=dict(k=.46, p=.80, cap=.082, ring=.34, per=5, top=.45, low=-.32, w=.20, curl=.16, keep=2.9, step=.20, size=1.12, base=.38, dbh=.022, gap=.08, unit='fir', tint=-.45),
    sugar=dict(k=1.1, p=.70, cap=.150, ring=.80, per=3, top=.50, low=-.32, w=.30, curl=.12, keep=4.4, step=.20, size=1.35, base=.45, dbh=.024, gap=.26, unit='pine', tint=-.15),
    jeffrey=dict(k=.90, p=.72, cap=.110, ring=.52, per=4, top=.70, low=-.25, w=.30, curl=.32, keep=3.0, step=.20, size=1.30, base=.40, dbh=.025, gap=.20, unit='pine', tint=.25),
    cedar=dict(k=.58, p=.78, cap=.100, ring=.30, per=4, top=.80, low=-.35, w=.22, curl=.40, keep=2.9, step=.24, size=1.20, base=.28, dbh=.030, gap=.12, unit='cedar', tint=.1),
    youngfir=dict(k=.44, p=.92, cap=.22, ring=.52, per=5, top=.50, low=-.06, w=.25, curl=.05, keep=9., step=.30, size=.92, base=.04, dbh=.020, gap=.08, unit='fir', tint=.2),
    youngseq=dict(k=.42, p=.88, cap=.17, ring=.17, per=3, top=.95, low=-.10, w=.30, curl=.30, keep=2.8, step=.24, size=.90, base=.05, dbh=.030, gap=.04, unit='sequoia', tint=.1),
)


def trunk(H, r0, lean, seed, ns=16, nz=26, flare=.45, top=.004):
    """tapering stem with a little sweep; returns soup, uv (per corner, in units of 1.2 m) and the centre line function"""
    g = np.random.default_rng(seed); a = g.normal(0, lean, 2); ph = g.uniform(0, 6.28, 2); am = g.normal(0, .004 * H, 2)
    cen = lambda z: np.stack([a[0] * z + am[0] * np.sin(z / H * 4 + ph[0]) - am[0] * np.sin(ph[0]), a[1] * z + am[1] * np.sin(z / H * 5 + ph[1]) - am[1] * np.sin(ph[1]), z], -1)
    rad = lambda z: r0 * (np.maximum(1 - z / H, 0) ** .82 * (1 - .10 * smooth(0, .3, z / H)) + flare * np.exp(-z / (1.1 * r0 + .05))) + top
    z = np.concatenate([[-.6 * min(1, H / 10)], np.linspace(0, 1, nz) ** 1.4 * H]); th = np.linspace(0, 2 * np.pi, ns + 1); r = rad(np.maximum(z, 0)); lob = 1 + .10 * np.exp(-np.maximum(z, 0) / (2 * r0 + .05))[:, None] * np.sin(th * 5 + ph[0])[None] + .025 * np.sin(th * 3 + z[:, None] * .4)
    v = cen(z)[:, None] + np.stack([np.cos(th)[None] * lob * r[:, None], np.sin(th)[None] * lob * r[:, None], np.zeros((len(z), ns + 1))], -1); n = max(1, round(2 * np.pi * r0 / 1.2)); uv = np.stack([np.tile(th / 6.2832 * n, (len(z), 1)), np.repeat(z[:, None] / 1.2, ns + 1, 1)], -1)
    k = np.arange(len(z) - 1)[:, None] * (ns + 1) + np.arange(ns)[None]; q = np.stack([k, k + 1, k + ns + 2, k + ns + 1], -1).reshape(-1, 4); f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); c = np.zeros((v.shape[0] * v.shape[1], 4)); c[:, 0] = .5; c[:, 1] = .72
    return G.soup(v.reshape(-1, 3), f, c), uv.reshape(-1, 2)[f.ravel()], cen, rad


def top_wood(H, seed=0):
    """the living top above the end of a giant's trunk, so that no bough hangs in the air"""
    g = np.random.default_rng(seed + 90); n = 9; z = H * g.uniform(.90, .955, n); az = np.arange(n) * GA; d = np.stack([np.cos(az) * .8, np.sin(az) * .8, g.uniform(.7, 1.6, n)], 1); c = Cords(np.concatenate([[[0, 0, .90 * H]], np.stack([0 * z, 0 * z, z], 1)]), np.concatenate([[[0, 0, 1.]], d]), np.concatenate([[.088 * H], (H - z) * g.uniform(.45, .85, n)]), UP * .1, np.r_[.17, np.full(n, .07)], np.r_[.05, np.full(n, .035)], .5, 1., 1.); return c.tubes(5, 6)


def giant_bark(tr, ns0, fine=False, seed=0, ridge=.62, deep=1., toe=1.):
    """the plain trunk of a giant (grid of rings with ns0 sides) again with real relief: rounded toes at the foot, long ridges that split and join, deep furrows. Colour data g.y = height in the relief (0 in a furrow, 1 on a ridge)"""
    g = np.random.default_rng(seed + 400); v = np.asarray(tr['v'], float).reshape(-1, ns0 + 1, 3); C = v[:, :-1].mean(1); R = np.linalg.norm((v[:, :-1] - C[:, None])[..., :2], axis=-1).mean(1); z0 = v[:, 0, 2]; H = z0.max(); ns, nz = (230, 170) if fine else (76, 64); z = np.concatenate([[z0.min()], np.linspace(0, 1, nz) ** 1.35 * H]); th = np.linspace(0, 2 * np.pi, ns + 1); c = np.stack([np.interp(z, z0, C[:, k]) for k in range(2)], 1); r = np.interp(z, z0, R); Z = np.maximum(z, 0)[:, None]; T = th[None]; rb = np.interp(1.4, z0, R)
    wv = lambda lo, hi, n, sc: sum(g.normal(0, 1) / n ** .5 * np.sin(k * T + q * Z / sc + ph) for k, q, ph in zip(g.integers(lo, hi, n), g.normal(0, 1, n), g.uniform(0, 6.283, n)))
    def cell(nu, lz, wu=0., wz=0.):
        """smooth noise 0..1 with nu cells around the trunk (closes on itself) and cells lz metres high; wu, wz push it about"""
        nr = int(H / lz) + 6; q = g.random((nr, nu)); u = (T / 6.283185 * nu + wu) % nu; v = np.clip(Z / lz + 2 + wz, 0, nr - 1.001) * np.ones_like(u); a, b = np.floor(u).astype(int) % nu, np.floor(v).astype(int); fu, fv = u - np.floor(u), v - b; fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv); a1, b1 = (a + 1) % nu, np.minimum(b + 1, nr - 1); return (q[b, a] * (1 - fu) + q[b, a1] * fu) * (1 - fv) + (q[b1, a] * (1 - fu) + q[b1, a1] * fu) * fv
    n1 = max(9, int(round(2 * np.pi * rb / ridge))); push = 1.5 * (cell(max(4, n1 // 4), ridge * 5) - .5) + .7 * (cell(max(5, n1 // 2), ridge * 2.2) - .5); rid = lambda x: np.clip(np.abs(2 * x - 1) * 2.1, 0, 1) ** .7
    a, b = rid(cell(n1, ridge * 9, push, 1.2 * push)), rid(cell(int(n1 * 1.7), ridge * 5, 1.5 * push + .3)); h = np.clip(.68 * a + .42 * b * (.4 + .6 * a) - .10 * cell(n1 * 2, ridge * 1.1), 0, 1); w1 = wv(1, 5, 6, 5.)
    toes = toe * .16 * np.exp(-Z / (.9 * rb)) * (np.abs(np.sin(int(4 + rb) / 2 * T * 1. + .5 * w1)) ** .7 - .5) + .05 * wv(1, 4, 5, 14.) * .6; dep = deep * np.minimum(.13, .055 * rb + .02) * np.clip(1.15 - Z / H, .25, 1); rr = r[:, None] * (1 + toes) + dep * (h - .7); rr[:, -1] = rr[:, 0]; h[:, -1] = h[:, 0]
    V = np.stack([c[:, :1] + np.cos(th)[None] * rr, c[:, 1:] + np.sin(th)[None] * rr, np.repeat(z[:, None], ns + 1, 1)], -1); n = max(1, round(2 * np.pi * rb / 1.2)); uv = np.stack([np.tile(th / 6.2832 * n, (len(z), 1)), np.repeat(z[:, None] / 1.2, ns + 1, 1)], -1); k = np.arange(len(z) - 1)[:, None] * (ns + 1) + np.arange(ns)[None]; q = np.stack([k, k + 1, k + ns + 2, k + ns + 1], -1).reshape(-1, 4); f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); col = np.zeros(V.shape[:2] + (4,)); col[..., 0] = .5; col[..., 1] = h; return G.soup(V.reshape(-1, 3), f, col.reshape(-1, 4)), uv.reshape(-1, 2)[f.ravel()]


from green_bark import giant_trunk, bark_tile          # stem, bark and fire hollows of a giant sequoia


def rooted(s, uv, ns, seed=0):
    """closes the open foot of a trunk (grid of rings with ns sides, lowest ring first) with a root plate: lumpy earth and broken roots. It lies under the ground as long as the tree stands and shows when the tree has fallen. Colour data alpha = 1 = earth"""
    g = np.random.default_rng(seed + 1300); v = np.asarray(s['v'], float); ring = v[:ns]; c = ring.mean(0); R = float(np.linalg.norm((ring - c)[:, :2], axis=1).mean()); th = np.arange(ns) * 2 * np.pi / ns; K = [(int(k), g.uniform(0, 6.283), g.normal(0, 3)) for k in g.integers(2, 11, 9)]; no = lambda f: sum(np.sin(k * th + p + q * f) for k, p, q in K) / 9 ** .5 * f ** .5; P = [ring]
    for f in (.96, .84, .68, .48, .26): r = (ring - c) * f; r[:, 2] = -R * (.07 + .27 * (1 - f * f)) * (1 + .45 * no(f)) - .05 * R * np.abs(np.sin(7 * th + 5 * f)); P.append(c + r * np.array([1, 1, 1.]) * (1 + .03 * no(f + .3))[:, None])
    m = len(P); V = np.concatenate(P + [[c - [0, 0, .34 * R]]]); j = np.arange(ns); k = (j + 1) % ns; F = [np.stack([a * ns + j, (a + 1) * ns + j, (a + 1) * ns + k], 1) for a in range(m - 1)] + [np.stack([a * ns + j, (a + 1) * ns + k, a * ns + k], 1) for a in range(m - 1)] + [np.stack([(m - 1) * ns + j, 0 * j + m * ns, (m - 1) * ns + k], 1)]; col = np.zeros((len(V), 4)); col[:, 1] = .7; col[:, 2] = g.random(); col[:, 3] = 1; cap = G.soup(V, np.concatenate(F), col)
    n = 20 if R > 1.2 else 9; a = g.uniform(0, 6.283, n); u = np.stack([np.cos(a), np.sin(a), 0 * a], 1); t = g.uniform(.25, .92, n); root = crook(c + u * (R * t)[:, None] - UP * R * .10, u * g.uniform(.1, .8, n)[:, None] - UP * g.uniform(.5, 1., n)[:, None], R * g.uniform(.25, .75, n), R * g.uniform(.03, .10, n), g, 5, 6, .0, .35)[0]; root['c'][:] = col[0]
    out = G.join([s, cap, root]); extra = len(cap['f']) + len(root['f']); return out, np.concatenate([np.asarray(uv), np.full((extra * 3, 2), .37)])


def conifer(kind, H, seed, base=None, dbh=None, thin=1., dead=False, lean=.012, flat=0., nb=6, lite=False):
    """flat: 0 = pointed top, 1 = old rounded top"""
    if kind == 'youngfir' and not dead: return tiered(H, seed, SPEC[kind]['base'] if base is None else base)
    S = SPEC[kind]; g = np.random.default_rng(seed); base = S['base'] if base is None else base; r0 = (dbh or S['dbh'] * H) / 2; tr, uv, cen, rad = trunk(H, r0, lean, seed + 1, flare=.35 if H > 5 else .1, nz=26 if H > 5 else 12, ns=16 if H > 5 else 8)
    # rings of branches, never exactly regular
    f = min(1., (H / 12.) ** .8) if kind.startswith('young') else 1.; f = max(f, .60 if H > 2 else .42) if kind == 'youngfir' else f; zz = [H - .06 * min(H, 4)]
    while zz[-1] > max(.12, base * H * .35): zz.append(zz[-1] - S['ring'] * f * (g.uniform(.8, 1.2) if kind == 'youngfir' else g.uniform(.65, 1.35)) * min(1., .35 + .18 * (H - zz[-1])))
    zz = np.array(zz); n = S['per'] + g.integers(-1, 2, len(zz)); i = np.repeat(np.arange(len(zz)), n); z = zz[i] + g.normal(0, (.14 if kind == 'youngfir' else .55) * S['ring'] * f, len(i)); az = GA * i * 1.7 + np.concatenate([np.arange(m) * 2 * np.pi / m for m in n]) + g.normal(0, .28, len(i)); z = np.minimum(z, H - .02); d = H - z
    cap = S['cap'] * H; prof = S['k'] * (d + flat * 2.5) ** S['p']; low = 1 - .45 * smooth(.55, 1., d / (H * (1 - base) + 1e-6)); L = cap * (1 - np.exp(-prof / cap)) * low * np.clip(g.lognormal(0, .20, len(i)), .5, 1.7); L *= (.30 + .70 * smooth(0, 6.5, d)) if S['unit'] == 'fir' and H > 25 else 1.; L *= 1 + .35 * np.sin(az - seed * 1.7) * (.4 if kind in ('sugar', 'jeffrey') else .15)
    if kind == 'sugar': L *= np.where(g.random(len(i)) < .35, 1.45, .75)
    light_pine = lite and S['unit'] == 'pine'
    al = (z > base * H + g.normal(0, .03 * H, len(i))); gone = g.random(len(i)) < S['gap']; p = S['top'] * np.exp(-d / (S['w'] * H * .5)) + S['low'] * (1 - np.exp(-d / (S['w'] * H))) + g.normal(0, .17, len(i)); h = np.stack([np.cos(az), np.sin(az), 0 * az], 1)
    C = Cords(cen(z) + h * (rad(z) * .7)[:, None], h * np.cos(p)[:, None] + UP * np.sin(p)[:, None], L, UP * (S['curl'] * g.uniform(.6, 1.4, len(i)))[:, None] + np.stack([-h[:, 1], h[:, 0], 0 * az], 1) * g.normal(0, .09, len(i))[:, None], np.minimum(.004 + .010 * L ** 1.1, rad(z) * .6), .004, g.random(len(i)), 1., 1.)
    if light_pine: gone |= (d < 7) & (g.random(len(i)) < .35); C.r0 = np.maximum(C.r0 * 1.5, .040); C.r1[:] = .026        # seen from far away: thin wood would vanish and the tufts hang in the air
    live = al & ~gone; wood = []
    stub = ~al & (g.random(len(i)) < .55) & (z > .06 * H); D = C.take(stub); D.L *= g.uniform(.10, .55, len(D)); D.dead[:] = 1; D.b *= .4
    if dead: live[:] = False; D = C.take(g.random(len(i)) < .5); D.L *= g.uniform(.15, .75, len(D)); D.dead[:] = 1
    if len(D): D.tubes(3, 4, .2, g); keep_ = np.random.default_rng(seed + 900).random(len(D)) < (.42 if dead else .33); wood += broken(D.take(keep_), rad, seed, lite, dead)
    if kind in ('white', 'red', 'cedar') and not dead: import green_boughs as N_; t = N_.foliage(kind, H, seed, base, cen, rad, lite=lite, thin=thin, flat=flat); return dict(H=H, kind=kind, trunk=tr, uv=uv, unit=t['unit'], wood=G.join(wood + list(t['wood'])), bough=t['bough'])          # tall firs and cedars: limbs with flat plates and clear air between them
    out = dict(H=H, kind=kind, trunk=tr, uv=uv, unit=S['unit'])
    if live.any():
        A = C.take(live); wood.append(A.tubes(4, 4)); st = S['step'] * (f if kind.startswith('young') else 1); m = min(40, int(min(S['keep'], A.L.max()) / st) + 2); k = np.arange(m)[None]; u = g.random((len(A), m, 5)); r = st * (k + .5 * u[..., 0]) * (k > 0); keep = np.minimum(A.L[:, None] * .86, S['keep'] * (.7 + .5 * u[..., 4])); ok = (r <= keep) & (u[..., 3] < .94 * thin); ii, kk = np.where(ok); rr = r[ii, kk]; w = u[ii, kk]
        q, e = A.at(ii, 1 - np.minimum(rr / A.L[ii], .97)); sd = nrm(np.cross(e, UP)); sg = np.where(kk % 2 == 0, 1., -1.) * (kk > 0); lift = .10 if S['unit'] == 'fir' else (.30 if S['unit'] != 'cedar' else -.10); an = (sg * (.85 + .35 * w[:, 1]))
        o = nrm(e * np.cos(an)[:, None] + sd * np.sin(an)[:, None] + UP * (lift + .35 * (w[:, 2] - .5))[:, None]); x = nrm(UP - o * (o @ UP)[:, None]); ro = (w[:, 1] * 97 % 1 - .5) * (.22 if kind == 'youngfir' else .5 if S['unit'] == 'fir' else 1.2); y = np.cross(o, x); x, y = x * np.cos(ro)[:, None] + y * np.sin(ro)[:, None], y * np.cos(ro)[:, None] - x * np.sin(ro)[:, None]
        sc = S['size'] * np.clip((A.L[ii] / 1.6) ** .5, .28, 1.05) * (.78 + .40 * w[:, 3]) * np.where(kk == 0, 1., np.clip(1.12 - .10 * rr, .7, 1.)); brown = (g.random(len(A)) < .025)[ii] * 1.
        if S['unit'] == 'fir' and H > 25: sc = sc * (.34 + .66 * smooth(.3, 6.5, H - z[live][ii]))                        # the last metres are a slim point
        t0 = np.array([cen(np.array(H - .15 * min(1, H / 4)))]); lead = dict(pos=t0, R=np.eye(3)[None], scl=np.array([min(.62 if S['unit'] == 'fir' else .75, .3 * H)]), idx=np.array([0]), tint=np.array([.4]), brown=np.array([0.]))
        out['bough'] = {a: np.concatenate([b, lead[a]]) for a, b in dict(pos=q, R=np.stack([x, y, o], -1), scl=sc, idx=(w[:, 0] * 31 % 1 * nb).astype(int), tint=S['tint'] + .4 * (w[:, 1] - .5) + .35 * np.exp(-rr / .6) - .17 + g.normal(0, .12, len(A))[ii], brown=brown).items()}
    out['wood'] = G.join(wood) if wood else None; return out


def crook(p, d, L, r0, g, seg, sides, droop=0., taper=.45, jag=True):
    """dead limbs: every one runs its own crooked way with a few hard bends, thins unevenly and ends in a blunt splintered break"""
    n = len(p); p, d = np.asarray(p, float), nrm(np.asarray(d, float)); L, r0 = np.broadcast_to(L, n).astype(float), np.broadcast_to(r0, n).astype(float); P = [p]; e = d; slow = g.normal(0, .035, (n, 3)); knee = g.integers(1, seg, (n, 2))
    for k in range(seg):
        hard = ((knee == k).any(1))[:, None] * g.normal(0, .24, (n, 3)); e = nrm(e + slow + g.normal(0, .055, (n, 3)) + hard - UP * droop); P.append(P[-1] + e * (L / seg)[:, None])
    P = np.stack(P, 1); T_ = nrm(np.gradient(P, axis=1)); a, b = G.frame(T_); t = np.linspace(0, 1, seg + 1)[None]; r = r0[:, None] * (1 - (1 - taper) * t ** .8) * (1 + .20 * g.uniform(-1, 1, (n, seg + 1)) + .22 * (g.random((n, seg + 1)) < .22)); r[:, 0] *= 1.45; ph = np.arange(sides) * 2 * np.pi / sides + g.uniform(0, 6, (n, 1, 1))
    rr = r[:, :, None] * (1 + .16 * g.uniform(-1, 1, (n, seg + 1, sides))); V = P[:, :, None] + (a[:, :, None] * np.cos(ph)[..., None] + b[:, :, None] * np.sin(ph)[..., None]) * rr[..., None]
    if jag: V[:, -1] += T_[:, -1][:, None] * (r[:, -1][:, None] * g.uniform(-1.1, 2.6, (n, sides)))[..., None]; V[:, -1] = V[:, -1] * .82 + P[:, -1][:, None] * .18
    mid = P[:, -1] - T_[:, -1] * (r[:, -1] * .2)[:, None]; m = (seg + 1) * sides; V = np.concatenate([V.reshape(n, m, 3), mid[:, None]], 1); k = np.arange(sides); k2 = (k + 1) % sides; q = np.stack([k, k2, k2 + sides, k + sides], -1)[None] + np.arange(seg)[:, None, None] * sides; q = q.reshape(-1, 4); F = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]], np.stack([seg * sides + k, seg * sides + k2, 0 * k + m], -1)]); c = np.zeros((n, m + 1, 4)); c[..., 0] = g.random(n)[:, None]; c[..., 1] = 1; c[..., 2] = np.r_[np.repeat(t[0], sides), 1.][None]; c[..., 3] = 1
    return G.soup(V.reshape(-1, 3), (F[None] + np.arange(n)[:, None, None] * (m + 1)).reshape(-1, 3), c.reshape(-1, 4)), P, T_, r


def broken(D, rad, seed, lite, snag=False):
    """the dead limbs under the living crown: most of them short and hanging a little, a few long ones, one in three with a side twig or two"""
    if not len(D): return []
    g = np.random.default_rng(seed + 901); n = len(D); L = np.clip(g.lognormal(-.55, .60, n), .14, 2.4) * (1.7 if snag else 1.); L = np.minimum(L, np.maximum(D.L * 1.5, .25)); out_ = nrm(D.d * [1, 1, 0]); el = np.where(g.random(n) < .78, g.uniform(-.75, -.05, n), g.uniform(0, .35, n)); d = out_ * np.cos(el)[:, None] + UP * np.sin(el)[:, None] + g.normal(0, .12, (n, 3)); r0 = np.clip(.007 + .011 * L ** .8, .007, .036 + .02 * snag) * g.uniform(.65, 1.5, n); sg, sd = (3, 3) if lite else (9, 7)
    s, P, T_, r = crook(D.p0, d, L + rad(D.p0[:, 2]) * .3, r0, g, sg, sd, .012, g.uniform(.40, .70)); out = [s]; k = np.where((g.random(n) < .34) & (L > .45))[0]
    if len(k):
        k = np.r_[k, k[g.random(len(k)) < .5]]; at = g.integers(max(1, sg // 3), sg, len(k)); e = nrm(T_[k, at] + g.normal(0, .75, (len(k), 3)) - UP * .15); out.append(crook(P[k, at], e, L[k] * g.uniform(.18, .5, len(k)), r[k, at] * .55, g, 2 if lite else 6, 3 if lite else 5, .03, .4)[0])
    return out


def tiered(H, seed, base=.04):
    """a young fir as in the photograph of 1913: one storey of flat branches for every year, clear air between the storeys. Every branch is a flat plate: a bough at its end, pairs of smaller ones towards the stem"""
    S = SPEC['youngfir']; g = np.random.default_rng(seed); tr, uv, cen, rad = trunk(H, S['dbh'] * H / 2, .010, seed + 1, flare=.35 if H > 5 else .1, nz=26 if H > 5 else 12, ns=16 if H > 5 else 8); year = float(np.clip(.27 + .040 * H, .24, .62)); zz = [H - .30 * min(1., H / 3)]
    while zz[-1] > max(.10, base * H): zz.append(zz[-1] - year * g.uniform(.82, 1.18) * min(1., .45 + .16 * (H - zz[-1])))
    zz = np.array(zz[:-1]); n = np.clip(5 + g.integers(-1, 2, len(zz)), 4, 6); i = np.repeat(np.arange(len(zz)), n); d = H - zz[i]; az = np.concatenate([np.arange(m) * 2 * np.pi / m for m in n]) + (GA * 1.3 * np.arange(len(zz)))[i] + g.normal(0, .13, len(i)); cap = np.interp(H, [1, 6, 12, 22], [.33, .30, .235, .20]) * H + .10; prof = np.interp(H, [1, 6, 12, 22], [.86, .80, .58, .50]) * d ** .88; L = cap * (1 - np.exp(-prof / cap)) * np.clip(g.lognormal(0, .13, len(i)), .62, 1.3) * (1 - .30 * smooth(.70, 1., d / H)) + .05; z = zz[i] + g.normal(0, .018, len(i))
    h = np.stack([np.cos(az), np.sin(az), 0 * az], 1); p = .75 * np.exp(-d / .45) + .16 * np.exp(-d / 2.2) - .05 + g.normal(0, .05, len(i)); A = Cords(cen(z) + h * (rad(z) * .7)[:, None], h * np.cos(p)[:, None] + UP * np.sin(p)[:, None], L, UP * g.uniform(-.03, .05, len(i))[:, None] + np.stack([-h[:, 1], h[:, 0], 0 * az], 1) * g.normal(0, .05, len(i))[:, None], np.minimum(.003 + .005 * L ** 1.1, rad(z) * .4), .002, g.random(len(i)), 1., 1.)
    ok = g.random(len(i)) > .06; A = A.take(ok); L = A.L; end = np.minimum(L, 1.10 + .10 * g.random(len(A))); P, R, Z, I, T, K = [], [], [], [], [], []

    def put(ii, back, an, sc, tint):
        q, e = A.at(ii, 1 - np.clip(back / L[ii], 0, 1)); sd = nrm(np.cross(e, UP)); o = nrm(e * np.cos(an)[:, None] + sd * np.sin(an)[:, None] + UP * g.normal(.02, .045, len(ii))[:, None]); x = nrm(UP - o * (o @ UP)[:, None]); r = g.normal(0, .07, len(ii)); y = np.cross(o, x); x, y = x * np.cos(r)[:, None] + y * np.sin(r)[:, None], y * np.cos(r)[:, None] - x * np.sin(r)[:, None]; P.append(q); R.append(np.stack([x, y, o], -1)); Z.append(sc); T.append(tint)
    a = np.arange(len(A)); put(a, end * .96, 0 * L, end, .58 + g.normal(0, .10, len(A)))
    b = end * .80
    while (b < L * .90).any():                                        # pairs of side boughs towards the stem
        for s in (-1., 1.):
            ii = a[(b < L * (.78 if H > 12 else .90)) & (g.random(len(A)) > .08)]; put(ii, b[ii], s * (1.0 + g.normal(0, .09, len(ii))), np.clip(.54 * b[ii] + .12, .15, 1.05) * g.uniform(.85, 1.12, len(ii)), .36 + g.normal(0, .10, len(ii)) - .12 * (b[ii] / L[ii]))
        b = b + .28 * g.uniform(.85, 1.15, len(A))
    m = 2 * len(zz); zs = g.uniform(max(.10, base * H), H - .25 * min(1, H / 3), m); a2 = g.uniform(0, 6.283, m); hh = np.stack([np.cos(a2), np.sin(a2), 0 * a2], 1); o = nrm(hh + UP * .35); x = nrm(UP - o * (o @ UP)[:, None]); P.append(cen(zs) + hh * rad(zs)[:, None] * .6); R.append(np.stack([x, np.cross(o, x), o], -1)); Z.append(np.minimum(g.uniform(.12, .34, m), .25 * (H - zs) + .06)); T.append(.35 + g.normal(0, .1, m))      # little twigs between the storeys
    u = min(1., H / 3); zt = H - u * np.array([.20, .12, .13, .22, .24, .32, .33]); a3 = GA * np.arange(7) + seed; el = np.array([1.57, 1.05, .98, .85, .80, .62, .66]); hh = np.stack([np.cos(a3), np.sin(a3), 0 * a3], 1); o = nrm(hh * np.cos(el)[:, None] + UP * np.sin(el)[:, None]); x = nrm(np.where(np.arange(7)[:, None] == 0, np.array([1., 0, 0]), UP) - o * (o * np.where(np.arange(7)[:, None] == 0, np.array([1., 0, 0]), UP)).sum(1)[:, None]); P.append(cen(zt)); R.append(np.stack([x, np.cross(o, x), o], -1)); Z.append(u * np.array([.25, .11, .12, .16, .17, .22, .21])); T.append(np.full(7, .5)); P, R, Z, T = [np.concatenate(v) for v in (P, R, Z, T)]      # the tip: one upright shoot in a small basket of short ones
    return dict(H=H, kind='youngfir', trunk=tr, uv=uv, unit='firplate', wood=A.tubes(4, 4), bough=dict(pos=P, R=R, scl=Z, idx=g.integers(0, 6, len(P)), tint=T, brown=(g.random(len(P)) < .006) * 1.))


def joined(t, units):
    """all boughs of a tree as one soup made of light units"""
    b = t['bough']; res = []
    for j in range(len(units)):
        m = b['idx'] % len(units) == j
        if m.any():
            s = G.place(units[j], b['pos'][m], b['R'][m], b['scl'][m]); k = len(units[j]['v']); s['c'][:, 0] = np.clip(s['c'][:, 0] * .8 + np.repeat(.1 + .55 * b['tint'][m], k), 0, 1); s['c'][:, 3] = np.maximum(s['c'][:, 3], np.repeat(b['brown'][m], k)); res.append(s)
    return G.join(res)


def light_unit(unit, seed, big=1.):
    """the same boughs with very few triangles, for trees from about 40 m away"""
    import green_boughs as N_
    if unit in N_.LIGHT: return N_.LIGHT[unit](seed)
    g = np.random.default_rng(seed)
    if unit in ('fir', 'firplate'):
        A = Cords([[0., 0, 0]], [[0, 0, 1.]], 1., [[.04, 0, 0]], .008, .003, .5, 1, .5); B = G.kids(A, 17, .08, .99, lambda l, s: .58 * l * (1 - s) ** .85 * np.minimum(1, .5 + 1.8 * s) + .05, (1.05, .75), g, .14, .034 * big, .02, alternate=np.pi / 2, jit=.25); B.d[:, 0] = B.d[:, 0] * (.35 if unit == 'fir' else .10) + .05 * (unit == 'fir'); B.d = nrm(B.d); 
        if unit == 'fir': return G.join([A.tubes(1, 3), G.combs(B, .034 * big, 0, 2)])
        S = B.take(np.arange(len(B))); sw = [1, 0, 2]; S.p0, S.d, S.b = S.p0[:, sw], S.d[:, sw], S.b[:, sw]; up = G.combs(S, .030 * big, 0, 2); up['v'] = up['v'][:, sw]; return G.join([A.tubes(1, 3), G.combs(B, .046 * big, 0, 2), up])                    # the plates are as thick as the needles are long
    if unit == 'pine':
        A = Cords([[0., 0, 0]], [[0, 0, 1.]], 1., [[.10, 0, 0]], .024, .014, .5, 1, .9); B = G.kids(A, 11, .2, .98, lambda l, s: .5 * l * (1 - s) ** .7 + .10, (.95, .6), g, .22, .015, .010, flat=.45); B.w0[:] = 1; B.w1[:] = .9; B.b += [[.14, 0, 0]]; e = []
        for c in (A, B): j = np.arange(len(c)); f = np.minimum(.24 / c.L, .85); p, _ = c.at(j, 1 - f); q, _ = c.at(j, np.ones(len(c))); e.append(Cords(p, q - p, np.linalg.norm(q - p, axis=1), 0., .003, .002, c.rnd, .1, 0.))
        return G.join([A.tubes(1, 3), B.tubes(1, 3)] + [G.leaves(T, 75, .13, .009 * big, (1., .45), g, 'thin') for T in e])
    if unit == 'seqold': return G.cord_bough(seed, n=26, gap=.26, fan=.40, hang=1.2, cords=(5, 7), r=(.028, .045), ln=(.18, .44), spread=.34, strips=1.35)
    if unit == 'cedar': return thin(G.cedar_bough(seed, 0), g, .42)
    def fan(k):                                                       # a spray as thirteen narrow pointed strips
        q = np.random.default_rng(seed * 7 + k); n = 13; d = turn(np.tile([[0., 0, 1]], (n, 1)), q.uniform(.05, .75, n), np.arange(n) * GA); c = Cords(d * .05, d, q.uniform(.12, .32, n), [0, 0, .12], .018 * big, .008, q.uniform(.05, .95, n), .10, 0.); return G.blades(c, 1, q)
    return G.sequoia_bough(seed, [fan(k) for k in range(3)], n=24, light=True)


def thin(s, g, keep):
    """keep only a share of the triangles (whole strips stay whole because strips are 3 triangles long)"""
    n = len(s['f']) // 3; m = np.repeat(g.random(n) < keep, 3); m = np.concatenate([m, np.ones(len(s['f']) - len(m), bool)]); f = s['f'][m]; u, i = np.unique(f, return_inverse=True); return dict(v=s['v'][u], f=i.reshape(-1, 3).astype(np.int32), c=s['c'][u])
