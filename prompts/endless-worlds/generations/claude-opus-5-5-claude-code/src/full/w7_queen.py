"""World 7 helper: the queen, in world units, with her left eye's globe at the origin. Plain numpy; world7.py turns the parts into objects."""
from w7_bee import *

BACK = math.radians(64)                     # her body trails away from the camera, up and to the right
def frames(E, roll=0.0):
    """World rotations of her head and body. E = direction from the origin to the last camera: her left eye looks straight at it."""
    n = EN * [-1, 1, 1]; up = np.array([0, 0, 1.0]); E = unit(E); u = unit(up - n * (n @ up)); A = np.c_[n, u, np.cross(n, u)]; v = unit(up - E * (E @ up)); v = rot_about(E, roll) @ v; Rh = np.c_[E, v, np.cross(E, v)] @ A.T
    b = unit([math.sin(BACK), math.cos(BACK), .16]); return Rh, fwd_up(-b), b
def place_head(Rh, p): return (np.asarray(p, float) - EYE * [-1, 1, 1]) @ Rh.T

def queen(E, floor, seed=5, res=1.0):
    """Returns parts: {name: Geo}, {name: Hairs}, and points of interest. floor(x, y) -> z."""
    rng = np.random.default_rng(seed); Rh, B, b = frames(E); info = {}
    body, hair = Geo(1), Hairs()
    # ---- head
    gh, hh = Geo(2), Hairs(); V, F, N = head(gh, hh, rng, .0075 / res, eyes=(1,), er=(.156, .156, .185), lens=int(4200 * res), furn=int(8500 * res), hl=1.0, rim=int(240 * res)); hh.thin(.78, 1.12, 5); gh_lens = None
    info['head'] = (place_head(Rh, V), N @ Rh.T)
    # bristles round the socket: they lean away from the eye, so none can cross it
    for side, cnt in ((-1, 800), (1, 450)):
        M = fit(EN * [side, 1, 1]); c = EYE * [side, 1, 1]; m = int(cnt * res); a = rng.uniform(0, TAU, m); k = rng.random(m); r = .1715 + .052 * k ** 1.5; z = .0500 - .085 * ((r - .1715) / .052) ** 1.4; out = np.c_[np.cos(a), np.sin(a), 0 * a]; p = np.c_[r * np.cos(a), r * np.sin(a), z]; d = out * 1.0 + np.c_[0 * a, 0 * a, rng.uniform(.25, .75, m)] + rng.normal(size=(m, 3)) * .16
        L = (.022 + .050 * rng.random(m) ** 1.5) * (1 - .25 * k); q = hh.add(p @ M.T + c, d @ M.T, (out + [0, 0, -.35]) @ M.T, L, .00165 * rng.uniform(.7, 1.15, m), rng, 7, .10, .7, .18, np.clip(rng.normal(.60, .14, m), 0, 1))
        if side < 0: barbs(hh, q, rng, 11)
    top = V[(V[:, 2] > .16)]; pk = rng.integers(0, len(top), int(260 * res))
    # antennae are separate, so that they can move
    for s, nm, dirs in ((-1, 'antL', ((-.10, .62, .78), (-.16, .98, .05), (-.06, .80, -.60))), (1, 'antR', ((.42, .55, .72), (.55, .80, .12), (.34, .86, -.38)))):
        g, h = Geo(3), Hairs(); tip = antenna(g, h, s, rng, dirs, 22, int(1500 * res), ls=.36, lf=.62); info[nm] = g, h, place_head(Rh, np.array([.070 * s, .210, .012])); info[nm + '_tip'] = place_head(Rh, tip)
    head_t = -(EYE * [-1, 1, 1]) @ Rh.T; body.put(gh, Rh, head_t); hair.take(hh, Rh, head_t)
    for nm in ('antL', 'antR'): g, h, p = info[nm]; g2, h2 = Geo(4), Hairs(); g2.put(g, Rh, head_t - p); h2.take(h, Rh, head_t - p); info[nm] = g2, h2, p
    info['mouth'] = place_head(Rh, (0, .16, -.50)); neck = place_head(Rh, (0, -.17, .0))
    # ---- chest
    a, d, c = .47, .55, .42; ct = neck + b * .74 + np.array([0, 0, -.015]); info['chest'] = ct; info['B'] = B; gb, hb = Geo(5), Hairs(); V, F = nets(lambda P: thorax_sdf(P, (a, d, c)), (-.66, -.74, -.62), (.66, .80, .58), .014 / res); TN = unit(grad(lambda P: thorax_sdf(P, (a, d, c)), V, .01)); disc = ss(.36, .16, np.hypot(V[:, 0] * .9, V[:, 1] - .04)) * (V[:, 2] > 0); gb.add((V, F), 'chitin', rnd=.5, a=np.c_[0 * disc, disc, 1 + 0 * disc]); info['thorax'] = V @ B.T + ct, TN @ B.T
    Q, n_, lk = sample(V, F, int(11500 * res), rng, (1 - .95 * disc) * (1 - .55 * ss(.42, .60, V[:, 1]))); n_ = unit(at(TN, lk)); k = Q[:, 2] > -.40; Q, n_ = Q[k], n_[k]; side = ss(.10, .40, np.abs(Q[:, 0])); fr = ss(.25, .5, Q[:, 1]); hb.add(Q - n_ * .003, n_ + [0, -.30, .06], np.array([0, -.5, -.12]), (.070 + .060 * side - .010 * fr) * rng.uniform(.55, 1.2, len(Q)), .0025 * rng.uniform(.7, 1.1, len(Q)), rng, 6, .30, .55, shade=np.clip(rng.normal(.58, .11, len(Q)) - .12 * side, 0, 1))
    # ---- belly: long, banded, its tip resting near the floor
    w2b = lambda p: (np.asarray(p, float) - ct) @ B; L = 2.75; end = ct + b * (d * .80 + L); end[2] = floor(end[0], end[1]) + .20; e = w2b(end); mid = np.array([-.04, -.52 - L * .45, .10]); sp = [(0, -.50, -.05), (0, -.78, .015), tuple(mid), (e[0] * .5, -.52 - L * .78, (e[2] + .10) / 2 + .02), tuple(e)]
    A = Abdomen(sp, ([0, .03, .09, .20, .36, .52, .68, .82, .93, 1], [.10, .24, .42, .525, .555, .52, .43, .30, .14, .015]), (.20, .375, .545, .70, .85, 1.0), flat=.88, n=int(96 * res), lip=.034, fine=int(12 * res)).build(gb); AV, AF, am = A.mesh; info['belly'] = A.c @ B.T + ct
    Q, n_, lk = sample(AV, AF, int(7000 * res), rng, (.06 + ss(.34, .10, am[:, 0]) * 1.0 + 1.5 * (am[:, 2] < .1) * ss(.55, .1, am[:, 0]) + .5 * (am[:, 2] > .8)) * ss(.15, .45, am[:, 1])); q = at(am, lk); hb.add(Q, n_ * .42 + [0, -.8, 0], np.array([0, -.7, 0]), np.where(q[:, 2] < .1, .105, .050) * rng.uniform(.55, 1.2, len(Q)), .0021, rng, 4, .18, .35, shade=np.clip(rng.normal(.70, .10, len(Q)) - .3 * ss(.4, .7, q[:, 0]), 0, 1))
    g_n = tube(curve([place_head(Rh, (0, -.10, .0)), neck, (neck + ct) / 2, ct - b * .2], 10), np.array([.13, .12, .105, .10, .10, .11, .13, .17, .22, .26]), 24); body.add(g_n, 'chitin', rnd=.5, a=(0, 0, 1)); body.put(gb, B, ct); hair.take(hb, B, ct)
    # ---- legs, long and gold, each foot on the comb
    X, Y, Z = B.T; H2 = hair
    for s in (-1, 1):
        for i, (hy, fx, fy, w) in enumerate(((.34, .72, .88, .98), (.02, 1.08, .10, 1.02), (-.30, .98, -.98, 1.12))):
            hip = ct + X * s * .24 + Y * hy - Z * c * .78; f = ct + X * s * (fx + rng.uniform(-.06, .06)) + Y * (fy + (.10 if (i + (s > 0)) % 2 else -.08)); f[2] = floor(f[0], f[1]) + .016; leg(body, H2, hip, f, rng, (0, 0, 1), X * s, w, 16, .26, 0, int(700 * res), i == 2)
    # ---- wings, folded along her back
    gw = Geo(6)
    for s in (-1, 1):
        o = np.array([s * a * .80, .05, c * .56]); U = np.array([s * .135, -1, .150 + .020 * s]); Vv = np.array([-s, 0, .10]); wing(gw, o, U, Vv, 1.86, 40 + s, curl=-.085, nu=70, nv=26, vr=.0050); wing(gw, o + [0, -.13, -.045], U * [1.5, 1, .86], Vv, 1.30, 60 + s, True, -.05, True, 46, 18, .0050)
    info['wings'] = Geo(7).put(gw, B, ct); info['ct'] = ct; info['neck'] = neck; info['Rh'] = Rh; info['head_t'] = head_t
    print('  hairs kept clear of the eye:', clean(hair, E), [clean(info[q][1], E, info[q][2]) for q in ('antL', 'antR')], flush=True)
    return body, hair, info

def clean(H, E, at=(0, 0, 0)):
    """Drop every hair that comes inside the globe or crosses the view of it."""
    E = unit(E); n0 = H.count()
    for b in range(len(H.P)):
        m = len(H.n[b]); p = H.P[b].reshape(m, -1, 3) + np.asarray(at, float); k = p.shape[1]; f = np.linspace(0, 1, 4)[None, None, :, None]; q = (p[:, :-1, None] * (1 - f) + p[:, 1:, None] * f).reshape(m, -1, 3); al = q @ E; pr = np.linalg.norm(q - al[..., None] * E, axis=-1); ok = ~((np.linalg.norm(q, axis=-1) < .1610) | ((al > 0) & (pr < .1515))).any(1); H.P[b] = H.P[b].reshape(m, k, 3)[ok].reshape(-1, 3); H.R[b] = np.asarray(H.R[b]).reshape(m, k)[ok].ravel(); H.n[b] = H.n[b][ok]; H.r[b] = np.asarray(H.r[b])[ok]
    return n0 - H.count()
def barbs(H, p, rng, m):
    """Bee hairs are feathered: give every strand short side branches. p (n,k,3)."""
    n, k = p.shape[:2]; t = np.linspace(.18, .95, m); x = t * (k - 1); i = np.minimum(x.astype(int), k - 2); f = (x - i)[None, :, None]; q = p[:, i] * (1 - f) + p[:, i + 1] * f; ax = unit(p[:, i + 1] - p[:, i]); r = unit(np.cross(ax, rng.normal(size=ax.shape))); d = unit(r + ax * .9); L = (np.linalg.norm(p[:, -1] - p[:, 0], axis=1)[:, None] * .13 * (1 - .5 * t))[..., None]
    H.raw(np.stack([q, q + d * L * .5 + ax * L * .05, q + d * L + ax * L * .15], 2).reshape(-1, 3, 3), np.array([.00062, .0005, .00025]), .85)
