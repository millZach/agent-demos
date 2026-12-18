"""Real thread: plied strands that follow any path, with a colour per point and loose fuzz."""
from kit import *

def wool_thread(name='thread', rough=.78, sheen=.5):
    m = Mat(name, rough=rough, Sheen_Weight=sheen, Sheen_Roughness=.4, Subsurface_Weight=.08, Subsurface_Radius=(.5, .3, .2), Subsurface_Scale=.03); m.set(**{'Base Color': m.n('ShaderNodeAttribute', 0, attribute_name='paint')}); return m.m

def resample(P, step, *more, n=None):
    """Even spacing along a path; carries extra per-point arrays along."""
    P = np.asarray(P, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = n or max(8, int(s[-1] / step)); q = np.linspace(0, s[-1], n); f = lambda A: np.stack([np.interp(q, s, np.asarray(A, float)[:, i]) for i in range(np.asarray(A).shape[1])], 1); return [f(P)] + [f(A) for A in more]

def curves(name, strands, radii, colours, material, parent=None):
    """strands: list of (K,3); radii: list of (K,) or numbers; colours: list of (K,3)"""
    h = bpy.data.hair_curves.new(name); h.add_curves([len(q) for q in strands]); h.attributes['position'].data.foreach_set('vector', np.float32(np.concatenate(strands)).ravel())
    r = h.attributes.new('radius', 'FLOAT', 'POINT'); r.data.foreach_set('value', np.float32(np.concatenate([np.broadcast_to(x, (len(q),)) for x, q in zip(radii, strands)])))
    c = h.attributes.new('paint', 'FLOAT_COLOR', 'POINT'); cc = np.concatenate([np.broadcast_to(x, (len(q), 3)) for x, q in zip(colours, strands)]); c.data.foreach_set('color', np.float32(np.concatenate([cc, np.ones((len(cc), 1))], 1)).ravel())
    h.materials.append(material); o = bpy.data.objects.new(name, h); o.parent = parent; return link(o)

def yarn(name, P, N, col, r, material, parent=None, ply=3, pitch=None, fuzz=0., seed=1, chunk=400, n=None, cut=0):
    """P: path points, N: a rough 'up' at each point (or None), col: (3,) or per point, r: yarn radius"""
    g = np.random.default_rng(seed); P = np.asarray(P, float); col = np.broadcast_to(np.asarray(col, float)[..., :3], (len(P), 3)); pitch = pitch or r * 4.6
    if N is None: _, N, _ = frames(resample(P, r * 1.2)[0]); P, col = resample(P, r * 1.2, col)
    else: P, N, col = resample(P, r * 1.2, N, col, n=n)
    T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); N = N - T * (N * T).sum(1, keepdims=True); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); B = np.cross(T, N); s = np.arange(len(P)) * r * 1.2; S, R, K = [], [], []
    wob = 1 + .10 * np.interp(s, np.linspace(0, s[-1] + 1e-6, max(4, int(s[-1] / (r * 14)))), g.normal(0, 1, max(4, int(s[-1] / (r * 14)))))
    for k in range(ply):
        a = s / pitch * TAU + k / ply * TAU; Q = P + (N * np.cos(a)[:, None] + B * np.sin(a)[:, None]) * (r * .50 * wob)[:, None]; shade = col * (.90 + .10 * k)
        for i in range(0, len(Q) - 1, chunk):
            j = max(i, cut)
            if j < min(i + chunk, len(Q) - 1): S.append(Q[j:i + chunk + 1]); R.append(r * .60 * wob[j:i + chunk + 1]); K.append(shade[j:i + chunk + 1])
    if not S: return None
    o = curves(name, S, R, K, material, parent)
    if fuzz: fibres(name + '_fuzz', P, N, B, T, col, r, int(len(P) * fuzz), material, parent, g, cut)
    return o

def fibres(name, P, N, B, T, col, r, M, material, parent, g, cut=0):
    i = g.integers(0, len(P), M); a = g.uniform(0, TAU, M)[:, None]; d = N[i] * np.cos(a) + B[i] * np.sin(a); k = np.linspace(0, 1, 5)[None, :, None]; L = g.uniform(.8, 3.2, (M, 1, 1)) * r; side = T[i] * g.choice([-1., 1.], (M, 1)); Q = P[i][:, None] + d[:, None] * (r * .8 + L * .55 * np.sin(k * 2.1)) + side[:, None] * L * k + g.normal(0, .25 * r, (M, 5, 3)) * k
    ok = i >= cut; Q, i = Q[ok], i[ok]; M = len(i)
    if M: curves(name, list(Q), [r * .045] * M, list(np.minimum(col[i] * 1.25, 1)), material, parent)

def ball(name, R, col, r, material, parent=None, bundles=26, per=9, seed=3, fuzz=.25):
    """A wound ball: bundles of parallel turns at changing angles."""
    g = np.random.default_rng(seed); S = []
    for b in range(bundles):
        ax = g.normal(0, 1, 3); ax /= np.linalg.norm(ax); u = np.cross(ax, [.3, .5, .8]); u /= np.linalg.norm(u); v = np.cross(ax, u); off = g.uniform(-.55, .55) * R; lift = r * 2 * g.uniform(0, 2.2); a = np.linspace(0, TAU * per, 160 * per); h = off + (a / TAU - per / 2) * r * 1.9; rr = np.sqrt(np.maximum(R * R - h * h, .02)) + lift; S.append((ax[None] * h[:, None] + u[None] * (rr * np.cos(a))[:, None] + v[None] * (rr * np.sin(a))[:, None]))
    col = np.asarray(col, float)[:3]
    for i, Q in enumerate(S): yarn(name, Q, Q, col * g.uniform(.82, 1.08), r, material, parent, fuzz=fuzz, seed=i)
    a = np.linspace(0, math.pi, 40); core = Mat(name + '_core', tuple(col * .35) + (1,), .9).m; return lathe(name + '_c', [(R * .985 * math.sin(q), -R * .985 * math.cos(q)) for q in a], core, parent, 64)

def button(name, R, material, parent=None, holes=4, thread=None, tmat=None):
    """A sewn button facing -y."""
    h = R * .17; pr = rounded([(0, -h * .4), (R * .62, -h * .4), (R * .72, h * .25), (R * .80, h * .9), (R * .96, h * .75), (R, 0), (R * .93, -h), (0, -h)], h * .5); e = empty(name, (0, 0, 0), parent); b = lathe(name + '_b', pr, material, e, 120, 'Y'); q = [(R * .24 * math.cos(i / holes * TAU + TAU / 8), R * .24 * math.sin(i / holes * TAU + TAU / 8)) for i in range(holes)]
    blk = bpy.data.materials.get('hole') or Mat('hole', '#050505', .9).m
    for x, z in q: lathe(name + '_h', [(0, h * -.36), (R * .085, h * -.36), (R * .10, h * -.40)], blk, e, 24, 'Y').location = (x, 0, z)
    if tmat is not None:
        for i, j in ((0, 2), (1, 3)):
            for k in (-1, 0, 1): (x0, z0), (x1, z1) = q[i], q[j]; n = np.array([-(z1 - z0), x1 - x0]); n /= np.linalg.norm(n); o = n * k * R * .035; y = h * .36; yarn(name + '_x', [(x0 + o[0], y, z0 + o[1]), (x0 * .8 + o[0], -R * .05 + h * .3, z0 * .8 + o[1]), (o[0], -R * .09 + h * .3 - R * .02 * (i == 1), o[1]), (x1 * .8 + o[0], -R * .05 + h * .3, z1 * .8 + o[1]), (x1 + o[0], y, z1 + o[1])], None, thread, R * .022, tmat, e)
    return e

def drop(*names):  # clear last frame's thread
    for o in [o for o in bpy.data.objects if o.name.split('.')[0] in names]: d = o.data; bpy.data.objects.remove(o); bpy.data.hair_curves.remove(d)
