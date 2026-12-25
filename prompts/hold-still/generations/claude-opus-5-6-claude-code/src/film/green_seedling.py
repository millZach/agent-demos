"""Hold Still, green: the seedling at a hand's breadth from the lens (age .08 to about 11 years): a hook, four seed leaves, then soft blue-green needles on a thin red-brown stem.
Colour data of these soups: r g b = the colour itself, alpha = how much light goes through. Used by green_hero.needles/stem and by the small sisters in green_under."""
import numpy as np, film
import green_mesh as G
from green_mesh import nrm, turn, GA
UP = np.array([0, 0, 1.]); NODE = .0185                                      # height of the seed leaves
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
RIGHT = np.array([-.819, .574, 0.]); BASE = -RIGHT * .0031                     # to the right of the picture at 3 s; the foot stands beside the seed, so that the hook reaches down into it


def top(a):
    """length of the stem along itself, up to the bud"""
    H = float(film.height(a)); return H + .0016 if H < .0165 else max(min(H + .0016, NODE), H - .0078 + .0016 * float(sm(.05, .02, H)) * 0)


def sway(z, a, seed=7):
    """how far the thin stem leans and bends at height z, gone once it is a sturdy little tree"""
    q = seed * 1.7; z = np.maximum(np.asarray(z, float), 0); f = lambda s, k: np.sin(z / s + k + q) - np.sin(k + q)
    x = .0010 * f(.0062, .4) * np.exp(-z / .05) + .0032 * f(.047, 2.1) + .012 * z; y = .0009 * f(.0071, 3.) * np.exp(-z / .05) + .0030 * f(.055, .9) - .02 * z
    w = 1 - float(sm(3., 9., a)); return np.stack([x, y, 0 * z], -1) * w + BASE * w + (BEND * z[..., None] ** 1.6 if seed == 7 else 0.)


BEND = np.zeros(3)          # metres at one metre of height: our tree gives way to the bear (4.70 to 5.3 s), set by push()
def push(t):
    BEND[:] = 0
    if t is None or not 4.69 < t < 5.33: return
    import beasts; c, m = beasts.push(t); m *= 1 - float(sm(5.18, 5.32, t)); BEND[:] = np.sin(np.radians(c)) * m, np.cos(np.radians(c)) * m, 0.


def spine(u, a, seed=7):
    """place and direction of the stem's axis, u = metres along it from the ground"""
    S = top(a); bend = 3.05 * float(1 - sm(.27, .47, a)) if a < .47 else 0.; l = .0052; n = 400; q = np.linspace(-.004, max(S, .001), n); ph = bend * sm(S - l, S, q) if bend > 0 else 0 * q
    # after the hook has opened the stem still nods a little, back and forth, and settles
    dz, dr = np.cos(ph), np.sin(ph); h = np.gradient(q); z = np.cumsum(dz * h); r = np.cumsum(dr * h); i0 = np.searchsorted(q, 0.); z -= z[i0]; r -= r[i0]
    P = RIGHT * r[:, None] + UP * z[:, None] + sway(z, a, seed); u = np.asarray(u, float); f = lambda A: np.stack([np.interp(u, q, A[:, k]) for k in range(3)], -1); D = np.gradient(P, q, axis=0); return f(P), nrm(f(D))


def stem_r(u, a):
    d = np.maximum(top(a) - u, 0.); return .00040 + .00006 * sm(.002, .012, d) + .010 * np.maximum(d - .010, 0) + .0006 * d * d


def tube(P, r, c, ns=14):
    """round tube through the points P (n,3) with radii r (n) and colours c (n,4)"""
    n = len(P); T = nrm(np.gradient(P, axis=0)); X = np.zeros((n, 3)); x = nrm(np.cross(T[0], [0.2, 1., .1]))
    for i in range(n): x = nrm(x - T[i] * (x @ T[i])); X[i] = x
    Y = np.cross(T, X); th = np.arange(ns) / ns * 2 * np.pi; v = P[:, None] + (X[:, None] * np.cos(th)[None, :, None] + Y[:, None] * np.sin(th)[None, :, None]) * np.broadcast_to(np.asarray(r)[..., None] if np.ndim(r) == 1 else r, (n, ns))[..., None]
    k = np.arange(n - 1)[:, None] * ns; j = np.arange(ns)[None]; j2 = (j + 1) % ns; q = np.stack([k + j, k + j2, k + ns + j2, k + ns + j], -1).reshape(-1, 4); f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); e = np.arange(1, ns - 1); f = np.concatenate([f, (n - 1) * ns + np.stack([0 * e, e, e + 1], -1)])
    return G.soup(v.reshape(-1, 3), f, np.repeat(np.asarray(c), ns, 0) if np.ndim(c) == 2 else c.reshape(-1, 4))


def blades(p, d, n, L, W, back, c0, c1, tip, thin=.36, ns=7, close=True):
    """long narrow leaves with body. p foot, d direction, n upper side, L length, W half width, back = how far the end bends back (parts of L), c0 colour at the foot, c1 further out, tip colour of the last bit; six points around, flat above, keeled below"""
    N = len(p); f = lambda x: np.broadcast_to(np.asarray(x, float), (N,)).copy(); L, W, back = f(L)[:, None, None], f(W)[:, None, None], f(back)[:, None, None]; d = nrm(d); s = nrm(np.cross(d, n)); n = np.cross(s, d); t = np.concatenate([[0, .06], np.linspace(.2, .93, ns - 3), [1.]])[None, :, None]
    P = p[:, None] + (d[:, None] * t - n[:, None] * back * t ** 2.2) * L; w = W * np.interp(t[0, :, 0], [0, .06, .25, .60, .85, .95, 1.], [.50, .62, .90, 1., .72, .42, .10])[None, :, None]
    sec = np.array([(1., 0.), (.45, .30), (-.45, .30), (-1., 0.), (-.42, -.52), (.42, -.52)]) * (1, 1.); sec[:, 1] *= thin / .36; v = P[:, :, None] + s[:, None, None] * (w[..., None] * sec[None, None, :, :1]) + n[:, None, None] * (w[..., None] * sec[None, None, :, 1:]); m = 6
    c0, c1, tip = [np.broadcast_to(np.asarray(q, float), (N, 3))[:, None] for q in (c0, c1, tip)]; k = np.clip(t / .30, 0, 1); col = c0 * (1 - k) + c1 * k; k = np.clip((t - .86) / .14, 0, 1) ** 1.5; col = col * (1 - k) + tip * k; edge = np.array([.86, 1.06, 1.06, .86, 1.12, 1.12])[None, None, :, None]; c = np.ones((N, ns, m, 4)); c[..., :3] = col[:, :, None] * edge
    i = np.arange(ns - 1)[:, None] * m; j = np.arange(m)[None]; j2 = (j + 1) % m; q = np.stack([i + j, i + j2, i + m + j2, i + m + j], -1).reshape(-1, 4)[:, ::-1]; F = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); return G.soup(v.reshape(-1, 3), (F[None] + np.arange(N)[:, None, None] * ns * m).reshape(-1, 3), c.reshape(-1, 4))


RED, BRN, GRN = np.array([.30, .058, .046]), np.array([.245, .098, .055]), np.array([.28, .32, .13])


def stem_colour(u, a):
    """red at the foot, brown-orange above, a little green just under the leaves; duller and darker as it turns to bark"""
    S = top(a); k = sm(.0, .85, u / max(S, 1e-4))[:, None]; c = RED * (1 - k) + BRN * k; g = (sm(.0032, .0004, S - u) * .75)[:, None]; c = c * (1 - g) + GRN * g; pale = float(1 - sm(.15, .42, a)); c = c * (1 - .45 * pale) + np.array([.46, .24, .15]) * .45 * pale; old = sm(.05, .5, S - u)[:, None]; return np.concatenate([c * (1 - .45 * old), 1 - .8 * old], 1)


def stem(a, seed=7, ns=14, n=60):
    """thin round stem from under the ground to the bud"""
    S = top(a); u = np.concatenate([[-.003], S - np.linspace(0, S ** .6, n)[::-1] ** (1 / .6)]); u = np.unique(np.concatenate([u, np.linspace(max(S - .007, 0), S, 22)])); P, _ = spine(u, a, seed); r = stem_r(u, a); r = r * (1 + .05 * np.sin(u / .0011 + seed) * np.exp(-u / .03)); r[-1] *= .45; g = 1 + .35 * np.exp(-np.maximum(u, 0) / .0018); return tube(P, r * g, stem_colour(u, a), ns)


def leaves(a, seed=7, nmax=700):
    """four seed leaves and the needles on the stem"""
    H = float(film.height(a)); S = top(a); g = np.random.default_rng(seed + 40); out = []
    # --- seed leaves
    gone = float(sm(2.3, 3.4, a)); size = float(np.interp(a, [.05, .28, .40, .52, .8, 1.4], [.0036, .0062, .0105, .0150, .0185, .0205])) * (1 - .93 * gone)
    if gone < .99 and a > .05:
        m = 4; k = np.arange(m); az = k * np.pi / 2 + .55 + g.normal(0, .20, m); op = float(sm(.34, .60, a)); el = 1.50 - op * (.72 + g.normal(0, .15, m)) - .42 * float(sm(.7, 1.5, a)) - .5 * float(sm(1.6, 2.8, a)); P, D = spine(np.full(m, min(S, NODE)), a, seed); x = nrm(np.cross(D, np.cross(np.array([[.3, 1., 0.]]), D))); y = np.cross(D, x); h = x * np.cos(az)[:, None] + y * np.sin(az)[:, None]; d = nrm(h * np.cos(el)[:, None] + D * np.sin(el)[:, None]); up = nrm(D * np.cos(el)[:, None] - h * np.sin(el)[:, None])
        y_ = float(1 - sm(.22, .60, a)); old = float(sm(1.9, 2.9, a)); grn = np.array([.155, .270, .120]) * (1 - y_) + np.array([.42, .45, .13]) * y_; grn = grn * (1 - old) + np.array([.36, .22, .08]) * old; tip = np.array([[.40, .17, .09], [.20, .27, .11], [.34, .13, .07], [.42, .22, .12]]) * (1 - .4 * y_) + .4 * y_ * grn
        out.append(blades(P - D * .0003 + h * .00018, d, up, size * g.uniform(.86, 1.10, m), .00058 * (1 - .3 * y_), (.03 + .20 * op) * g.uniform(.5, 1.5, m) + .10 * old, np.array([.30, .34, .14]), grn * g.uniform(.88, 1.12, (m, 1)), tip, thin=.62, ns=14))
    # --- needles on the stem: one every .95 mm at the foot, wider apart further up; they are born standing up in the bud and lie down as the stem goes on
    z = [NODE + .0002]
    while z[-1] < 1.5 and len(z) < nmax + 500: z.append(z[-1] + np.interp(z[-1], [.02, .1, .5, 1.5], [.00055 if len(z) < 9 else .00074, .00098, .0017, .0028]))
    z = np.array(z); n = len(z); r = g.random((n, 5)); d = S + .0004 - z; life = .95 + .35 * r[:, 0]; ok = (d > 0) & (d < life); k = np.where(ok & (S > NODE - .0005) & (a > .44))[0]
    if len(k):
        q, dd = r[k], d[k]; born = float(sm(.45, .60, a)); L0 = np.interp(z[k], [.0185, .024, .05, .3, 1.5], [.0074, .0108, .0150, .0135, .0095]) * (.80 + .40 * q[:, 1]); age = np.clip(dd / .0135, 0, 1); L = L0 * (.16 + .84 * age ** .65) * np.clip((life[k] - dd) / .12, .04, 1) * born; e = 1.46 - .80 * np.clip(dd / .012, 0, 1) ** .8 - .40 * np.clip(dd / .06, 0, 1) - .22 * np.clip(dd / .4, 0, 1) + (q[:, 2] - .5) * .34; az = k * GA + (q[:, 3] - .5) * .5
        P, D = spine(z[k], a, seed); x = nrm(np.cross(D, np.cross(np.array([[.3, 1., 0.]]), D))); y = np.cross(D, x); h = x * np.cos(az)[:, None] + y * np.sin(az)[:, None]; dr = h * np.cos(e)[:, None] + D * np.sin(e)[:, None]; up = nrm(D * np.cos(e)[:, None] - h * np.sin(e)[:, None]); W = np.minimum(.00062 * (.55 + .45 * age), .075 * L) * (.9 + .2 * q[:, 4]); yg = (1 - np.clip(dd / .012, 0, 1))[:, None]
        c = np.array([.105, .225, .140]) * (1 - yg) + np.array([.190, .320, .140]) * yg; c = c * (.80 + .40 * q[:, :1]); dead = ((dd > .55) * (q[:, 1] < .45))[:, None]; c = c * (1 - dead) + np.array([.26, .13, .06]) * dead; tip = c * .88 + np.array([.36, .24, .10]) * .12
        out.append(blades(P + h * (stem_r(z[k], a) * .7)[:, None], dr, up, L, W, np.where(q[:, 4] < .3, -.10, .16) * (.4 + .6 * age), c * .8 + np.array([.10, .10, .04]), c, tip, thin=.44, ns=6 if H < .4 else 5))
    return G.join(out) if out else None


def branch_needles(hero, a, C, i):
    """the same soft needles on the first side branches"""
    H = float(film.height(a)); m = 420; x = (np.arange(m) + .5)[None] * .0030; r = C.L[:, None] - x; ii, kk = np.where((r > 0) & (r < .55)); q = np.random.default_rng(8).random((hero.n, m, 3))[i[ii], kk]; rr = r[ii, kk]; p, d = C.at(ii, x[0, kk] / C.L[ii]); az = kk * GA + q[:, 0] * .5; e = .95 - .40 * np.clip(1 - rr / .04, 0, 1) + (q[:, 1] - .5) * .3; dr = turn(d, e, az); L = .0112 * (.72 + .5 * q[:, 2]) * np.clip(rr / .02 + .1, 0, 1) ** .7 * np.clip((.55 - rr) / .1, .02, 1) * (1 - float(sm(1.4, 3.3, H))); w = L > .0006
    if not w.any(): return None
    p, dr, d, L, q, rr = p[w], dr[w], d[w], L[w], q[w], rr[w]; yg = np.clip(1 - rr / .02, 0, 1)[:, None]; c = (np.array([.112, .225, .118]) * (1 - yg) + np.array([.215, .335, .125]) * yg) * (.78 + .44 * q[:, :1]); return blades(p + sway(p[:, 2], a, hero.seed), dr, nrm(d - dr * (dr * d).sum(1)[:, None] + 1e-6), L, np.minimum(.00044, .085 * L), .12, c * .8 + np.array([.08, .07, .03]), c, c * .8 + np.array([.06, .04, .02]), thin=.44, ns=5 if H < .5 else 4)


def tender(s, a):
    """the first side branches as living tissue: red brown at the stem, green at the end, darker as they turn to wood"""
    if s is None or not len(s['v']): return None
    k = np.clip(np.asarray(s['c'])[:, 2:3], 0, 1); s = dict(s); s['c'] = np.concatenate([(BRN * .95 * (1 - k) + np.array([.17, .23, .095]) * k) * (1 - .5 * float(sm(1.5, 2.6, a))), .55 + 0 * k], 1).astype(np.float32); return s


def shift(s, a, seed=7):
    """moves any soup of the young tree along with the lean of its stem"""
    if s is None: return s
    s['v'] = (s['v'] + sway(s['v'][:, 2], a, seed)).astype(np.float32); return s


def mat():
    """thin living tissue: soft light goes through it, waxy bloom on top"""
    import bpy, green_bpy as B
    m = bpy.data.materials.get('green_seedling')
    if m: return m
    m, N = B.new_mat('green_seedling'); out = N('ShaderNodeOutputMaterial'); at = N('ShaderNodeAttribute', attribute_name='g'); gp = N('ShaderNodeTexCoord').outputs['Object']; n = N('ShaderNodeTexNoise', inp={0: gp, 'Scale': 900., 'Detail': 4, 'Roughness': .6}).outputs[0]; n2 = N('ShaderNodeTexNoise', inp={0: gp, 'Scale': 5200., 'Detail': 3}).outputs[0]
    col = N.mix(1., at.outputs['Color'], N.ramp(n, [(.30, (.80, .78, .74)), (.70, (1.18, 1.18, 1.16))]), 'MULTIPLY'); lw = N('ShaderNodeLayerWeight', inp={'Blend': .35}).outputs['Facing']; col = N.mix(N.math('MULTIPLY', lw, .22), col, (.42, .52, .46))
    p = N('ShaderNodeBsdfPrincipled', inp={'Base Color': col, 'Roughness': .46, 'Specular IOR Level': .42, 'Subsurface Weight': N.math('MULTIPLY', at.outputs['Alpha'], .75), 'Subsurface Radius': (1., .62, .22), 'Subsurface Scale': .00055, 'Sheen Weight': .12, 'Coat Weight': .10, 'Coat Roughness': .35}); bp = N('ShaderNodeBump', inp={'Strength': .35, 'Distance': .00005, 'Height': n2}); N.link(bp.outputs[0], p.inputs['Normal']); N.link(p.outputs[0], out.inputs[0]); return m
