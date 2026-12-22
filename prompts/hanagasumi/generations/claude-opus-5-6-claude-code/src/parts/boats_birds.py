"""Red-crowned cranes flying with the camera, round the pagoda and over the city, and far flocks for scale."""
from boats_wing import *
WHITE, BLACK = (.80, .78, .74), (.020, .019, .021)
CRANE = dict(scale=1.0, root=(.115, .075, .045), bones=(.25, .32, .24), span=1.15, n=(10, 17, 8), len=(.47, .31, .37), slim=1, col=dict(prim=WHITE, ptip=(.74, .72, .69), sec=BLACK, stip=BLACK, ter=BLACK, cov=WHITE, under=(.76, .74, .71), arm=(.78, .76, .72)))
SPINE = np.array([(.985, .050, .0015, .002), (.93, .054, .0055, .007), (.865, .059, .010, .0125), (.825, .064, .017, .021), (.79, .0675, .0235, .0285), (.755, .066, .0245, .0285), (.71, .059, .0195, .0215), (.62, .046, .0165, .0185), (.50, .028, .0185, .021), (.39, .010, .026, .030), (.30, -.002, .045, .051), (.21, -.010, .074, .081), (.10, -.014, .096, .104), (-.02, -.013, .102, .110), (-.14, -.006, .092, .097), (-.26, .006, .066, .068), (-.36, .015, .040, .037), (-.44, .019, .020, .015)])
def crane_body(g, lod=0, seed=0):
    """Everything but the wings, neck and legs stretched out for flight."""
    n, k = ((110, 28), (44, 14), (22, 8))[lod]; S = cr(SPINE, np.linspace(0, 1, n)); a = np.arange(k) * TAU / k; x, z, ry, rz = S.T; V = np.stack([np.repeat(x[:, None], k, 1), ry[:, None] * np.cos(a), z[:, None] + rz[:, None] * np.sin(a)], -1); top = np.sin(a)[None] * np.ones((n, 1)); X = V[..., 0]; c = np.ones((n, k, 3)) * WHITE; wob = .10 * np.sin(X * 90 + 3 * np.cos(a)) 
    hood = (X < .835) & (X > .355 + .16 * ss(-.9, .5, top) + .03 * wob) & (top < np.interp(X, [.36, .50, .66, .72, .75, .76], [-.6, .15, .52, .62, .80, 2]) + wob * .5); c[hood] = BLACK; c[(X >= .835)] = (.20, .20, .12); c[(X > .748) & (X < .822) & (top > .45 + wob * .4)] = (.50, .018, .012); g.add(V, ring_faces(n, k)[:, ::-1], None, 0, None, .3, c.reshape(-1, 3), True)
    if lod < 2:
        for s in (1, -1): g.ball((.783, s * .0225, .0725), (.0052, .003, .0052), 8, 1, (.03, .012, .008))
    for s in (1, -1):      # legs
        P = cr([(-.22, s * .045, -.045), (-.36, s * .042, -.045), (-.48, s * .036, -.035), (-.60, s * .032, -.034), (-.62, s * .032, -.036), (-.80, s * .030, -.044), (-.98, s * .028, -.055)], np.linspace(0, 1, (30, 14, 7)[lod])); u = np.linspace(0, 1, len(P)); r = np.interp(u, [0, .17, .33, .42, .50, .56, .66, .8, 1], [.045, .036, .017, .0085, .0082, .0125, .0082, .0070, .0068]); c = np.where((u < .36)[:, None], WHITE, (.045, .042, .042)); g.tube(P, r if lod < 2 else np.maximum(r, .012), (10, 7, 4)[lod], 0, True, True, c, .5)
        if lod < 2:
            for j, (dy, dz, l) in enumerate(((.10, -.05, .085), (0, -.02, .105), (-.10, -.05, .085))): t = np.linspace(0, 1, 5); g.tube(P[-1] + np.c_[-l * t, s * dy * l * t * 1.6, dz * t + .03 * l * np.sin(t * 9)], .0052 * (1 - .65 * t), 6, 1, True, True, (.05, .045, .045), .5)
    sh = feather_shape(*((7, 5) if lod == 0 else (4, 3)))
    def quill(P, f, N, ln, wd, col, be=0.0): u, v, h = sh; sd = np.cross(N, f); V = P + f * (ln * u)[:, None, None] + sd * (wd * h[:, None] * v)[..., None] + N * (ln * be * u[:, None] ** 2 - .16 * wd * v ** 2)[..., None]; g.add(V, ring_faces(len(u), len(v), False), None, 0, None, None, col, True)
    for i, q in enumerate(np.linspace(-1, 1, 12 if lod < 2 else 4)): f = unit([-1, q * .27, .02]); quill(np.array([-.37, q * .022, .022 - .006 * abs(q)]), f, unit(np.array([.0, q * .25, 1.0])), .225 * (1 - .06 * abs(q)), .025 if lod < 2 else .06, np.array(WHITE) * .97, -.05)
    if lod < 2:      # body feathers, laid like shingles from the tail forward
        rg = np.random.default_rng(seed); step = .034 if lod == 0 else .07
        for x0 in np.arange(-.36, .36, step):
            i = np.argmin(np.abs(x - x0)); ry_, rz_ = ry[i], rz[i]; m = int(TAU * (ry_ + rz_) / 2 / (.026 if lod == 0 else .05)) + 3; sl = -(ry[min(i + 1, n - 1)] - ry[i - 1]) / max(x[i - 1] - x[min(i + 1, n - 1)], 1e-4)
            for j in range(m): b = (j + rg.uniform(-.2, .2) + .5 * (round(x0 / step) % 2)) * TAU / m; N = unit([0, math.cos(b) / ry_, math.sin(b) / rz_]); f = unit(np.array([-1.0, 0, 0]) + N * (.035 - np.clip(sl, -.8, .8))); N2 = unit(N - f * (N @ f)); quill(np.array([x0, ry_ * math.cos(b), z[i] + rz_ * math.sin(b)]) - N * .002, f, N2, rg.uniform(.055, .075), rg.uniform(.019, .024) if lod == 0 else .036, np.array(WHITE) * rg.uniform(.94, 1.03), rg.uniform(-.02, .06))
    return g
def feather_mat(W):
    """Feathers: fine barbs, soft light through them."""
    def b(n):
        p = n.attr('wc', out='Vector'); s = n('ShaderNodeSeparateXYZ', {0: p}); q = n.math('ADD', s.outputs[0], n.math('MULTIPLY', n.math('ABSOLUTE', s.outputs[1]), -1.1)); ba = noise(n, n('ShaderNodeCombineXYZ', {0: n.math('MULTIPLY', q, 420.0), 1: n.math('MULTIPLY', s.outputs[1], 30.0), 2: n.math('MULTIPLY', n.attr('rn'), 40.0)}).outputs[0], 1, 2); ra = rmap(n, n.math('ABSOLUTE', s.outputs[1]), .0008, .0022, .82, 1)
        c = gain(n, n.attr('col', out='Color'), n.math('MULTIPLY', rmap(n, ba, .3, .7, .86, 1.06), ra)); sh = n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .62, 'Sheen Weight': .15, 'Specular IOR Level': .3, 'Normal': bump(n, ba, .25, .0015)}); return n('ShaderNodeMixShader', {0: .46, 1: sh, 2: n('ShaderNodeBsdfTranslucent', {0: gain(n, c, 1.15)})})
    return W.mat('feather', b)
def bird_mats(W): return [feather_mat(W), painted(W, 'horn', .3, bumps=.05, scale=200)]
class Crane:
    """Body plus two feathered wings in one mesh; verts(pose) for any moment."""
    def __init__(s, lod=0, seed=0): g = crane_body(G(seed), lod, seed); s.V0, s.Qb, s.Tb, s.mi, s.sm, s.wc0, s.rn0, s.c0 = g.arrays(); s.w = Wing(CRANE, lod, seed)
    def verts(s, p): v = s.w.verts(p); return np.vstack([s.V0, v, v * (1, -1, 1)]).astype('f4')
    def ob(s, W, name, M, p, proto=False):
        w = s.w; a, b = len(s.V0), len(s.V0) + w.n; Q = np.vstack([s.Qb, w.Q + a, w.Q[:, ::-1] + b]); nq = len(s.Qb); mi = np.r_[s.mi[:nq], np.zeros(2 * len(w.Q), 'i4'), s.mi[nq:]]; col = np.vstack([s.c0, w.col, w.col]); return raw_mesh(W, name, s.verts(p), Q, s.Tb, M, mi, True, dict(wc=('FLOAT_VECTOR', np.vstack([s.wc0, w.wc, w.wc])), rn=('FLOAT', np.r_[s.rn0, w.rn, w.rn]), col=('FLOAT_COLOR', np.c_[col, np.ones(len(col))])), proto)
def flying(cr_, t, k, f=1.75, on=.66, period=4.6):
    """Beat of bird k at time t: phase, how much it is beating, and the lift of its body."""
    ph = t * f * (1 + .04 * math.sin(k * 2.3)) + k * .37; g = beat_env(t, period, on, k * .29 + .05); return ph, g
class Flock:
    """Cranes on given paths. path(i, t) -> position, heading (radians), climb, bank."""
    def __init__(s, W, mv, name, n, path, lod=0, seed=0, **kw):
        M = bird_mats(W)
        for i in range(n):
            c = Crane(lod if np.isscalar(lod) else lod[i], seed + i); ob = c.ob(W, f'{name}{i}', M, beat(0)); ob.scale = [1 + .05 * math.sin(i * 5 + seed)] * 3
            def place(t, i=i):
                p, h, cl, ba = path(i, t); ph, g = flying(c, t, i + seed, **kw); lift = -.055 * g * math.sin(TAU * (ph - .30)); return (p[0], p[1], p[2] + lift), (ba + .02 * math.sin(t * 1.3 + i), -cl - .035 * g * math.sin(TAU * (ph - .1)), h)
            mv.add(ob, place); mv.verts(ob, lambda t, c=c, i=i: c.verts(beat(*flying(c, t, i + seed, **kw))))
def cam_frame(name, t):
    """Camera of a shot at film time t, carried on smoothly outside the shot."""
    s = next(q for q in L.SHOTS if q[0] == name); a, b = s[1], s[2]; u = (t * L.FPS - a) / (b - a - 1); f = lambda K, u: L._path(K, u) if 0 <= u <= 1 else L._path(K, 0) + (L._path(K, .02) - L._path(K, 0)) / .02 * u if u < 0 else L._path(K, 1) + (L._path(K, 1) - L._path(K, .98)) / .02 * (u - 1)
    v = u if name != 'finale' or not 0 <= u <= 1 else u * u * (3 - 2 * u) * .5 + u * .5; p, q = f(s[3], v), f(s[4], v); F = unit(q - p); R = unit(np.cross(F, [0, 0, 1])); return p, F, R, np.cross(R, F), s[5], u
def on_screen(name, t, sx, sy, dist):
    """World point seen at screen place sx, sy (0..1 from the top left) at a distance along the view."""
    p, F, R, U, lens, _ = cam_frame(name, t); k = 18 / lens; return p + F * dist + R * (sx * 2 - 1) * k * dist - U * (sy * 2 - 1) * k * 9 / 16 * dist
def keyed(K, u): K = np.asarray(K, float); return cr(K, np.array([u]))[0] if 0 <= u <= 1 else K[0] + (cr(K, np.array([.02]))[0] - K[0]) / .02 * u if u < 0 else K[-1] + (K[-1] - cr(K, np.array([.98]))[0]) / .02 * (u - 1)

def build(W, mv):
    M = bird_mats(W); sh = W.shot
    if sh in ('fly_in', 'free'):
        # the line slants away: the leader far ahead, the last bird close by the camera on its left
        off = [(0, 0, 0), (-.050, .055, -3.4), (-.105, .125, -6.4), (.075, .035, -1.6), (-.165, .205, -9.0), (.135, .085, -3.6), (.02, -.075, 5.5)]
        def path(i, t):
            u = cam_frame('fly_in', t)[5]; sx, sy, d = keyed([(.50, .60, 24), (.44, .57, 20.5), (.385, .53, 17), (.33, .49, 14.5), (.27, .47, 12.5)], u); o = off[i]; k = d / 20; w = .012 * math.sin(t * .9 + i * 2); p = on_screen('fly_in', t, sx + o[0] / k ** .5 + w, sy + o[1] / k ** .5 + .014 * math.sin(t * 1.1 + i), d + o[2] * k); F = cam_frame('fly_in', t)[1]; return p, math.atan2(F[1], F[0]) + math.radians(38 + 4 * math.sin(i * 2.2)), math.radians(7), math.radians(5 * math.sin(t * .8 + i))
        if sh == 'fly_in': Flock(W, mv, 'crane', 7, path, (1, 0, 0, 1, 0, 0, 1), 0)
    if sh == 'pagoda':
        tx, ty = L.TEMPLE[0], L.TEMPLE[1] + 8
        def way(i, t):      # from behind the pagoda round its south side and across its front, along with the camera
            q = -8 + (t - 12.5) * 28 - i * 13 + 3 * math.sin(i * 1.7); a = math.radians(q); r = 26 + 10 * float(ss(-125, -35, q)) + 2.2 * math.sin(i * 2.4) + .5 * math.sin(.8 * t + i); return np.array([tx + r * math.cos(a), ty + r * math.sin(a), 88.5 + 2.6 * math.sin(i * 1.9) + 1.3 * (t - 12.5) + i * .55])
        def ring(i, t): v = way(i, t + .05) - way(i, t - .05); return way(i, t), math.atan2(v[1], v[0]), math.radians(3), math.radians(14)
        Flock(W, mv, 'ring', 8, ring, 1, 20)
    if sh == 'finale':
        def pair(i, t):      # they come out from the city with the camera, gliding across it from left to right
            _, F, R, _, _, u = cam_frame('finale', t); sx, sy, d = keyed([(.12, .30, 44), (.20, .36, 37), (.30, .43, 29), (.41, .485, 23), (.53, .50, 18.5), (.67, .475, 15.5)], u); a = math.radians(38 + 10 * ss(.5, 1, u) - 5 * i); h = -F * math.cos(a) + R * math.sin(a); return on_screen('finale', t, sx - i * .10 * 20 / d + .006 * math.sin(.8 * t + 2 * i), sy - i * .085 * 20 / d + .008 * math.sin(t + i), d + i * 3.2), math.atan2(h[1], h[0]), math.radians(1.5), math.radians(9 - 14 * ss(.3, .9, u) + 3 * math.sin(.9 * t + i))
        Flock(W, mv, 'pair', 2, pair, 0, 40, on=.34, period=3.4)
    far(W, mv, M)
def far(W, mv, M):
    """Loose skeins a few hundred metres off: ten wing poses, shared by every bird."""
    c = Crane(2, 9); P = [c.ob(W, f'far{j:02d}', M, beat(j / 12), True) for j in range(12)] + [c.ob(W, 'far12', M, beat(0, 0), True)]; rg = np.random.default_rng(5)
    F = [((-10, 215, 128), 66, .16, 13, 0), ((-215, -40, 74), 88, -.13, 11, 1.7), ((150, -40, 88), 120, .11, 15, 2.6), ((-60, -330, 34), 150, -.09, 17, 1.0), ((330, 190, 96), 90, .12, 12, 4.0)]      # middle, radius, turn rate, birds, start
    n = sum(f[3] for f in F); cen = np.vstack([np.repeat([f[0]], f[3], 0) for f in F]).astype(float); rad, om, a0 = (np.concatenate([np.full(f[3], f[k]) for f in F]) for k in (1, 2, 4)); j = np.concatenate([np.arange(f[3]) for f in F]); sd = np.where(j % 2, 1, -1); row = (j + 1) // 2; ph0 = rg.random(n); wob = rg.uniform(0, 6, n); dr = sd * row * 2.3 + rg.normal(0, .5, n); lag = row * 2.6 + rg.normal(0, .5, n); dz = rg.normal(0, .7, n) - row * .12
    def at(t):
        a = a0 + om * t - np.sign(om) * lag / rad; r = rad + dr + 2 * np.sin(t * .7 + wob); return cen + np.c_[r * np.cos(a), r * np.sin(a), dz + 1.6 * np.sin(a * 2 + a0) + .5 * np.sin(t + wob)], np.c_[np.sign(om) * .16 * np.ones(n) * -1, np.zeros(n), a + np.sign(om) * math.pi / 2], rad
    def pick(t): g = ((t / 5 + ph0) % 1) < .7; return np.where(g, ((t * 1.7 + ph0 * 5) % 1 * 12).astype(int) % 12, 12)
    p, r, _ = at(0); ob = W.instances('flocks', P, p, 1.0, r, pick(0), None)
    def tick(fr): p, r, _ = at(fr['t']); W.move_instances(ob, p, r); set_pick(ob, pick(fr['t']))
    W.tick.append(tick)
