"""Wasen: planked flat-bottomed Japanese boats. Local +X is the bow, z = 0 the waterline, floor boards at z = .25."""
from boats_props import *
FLOOR = .25
def mats(W):
    return [wood(W, 'hull', ('1c1815', '4d433a', '82776a'), .85, (.03, .25), .6, .9), wood(W, 'dry', ('3a2d22', '6f5a45', 'a08a6c'), .35, None, .6, .5), fibre(W, 'bamboo', ('544a30', '958358', 'bfb083'), 60, 1.5, .42, .25, .3), fibre(W, 'straw', ('564b36', '998a66', 'cbbf98'), 170, 5, .9, 1.0),
            W.mat('copper', copper), lantern_mat(W, 'paper', 'c79a5c', 'ff9838', .8), lantern_mat(W, 'redpaper', '8e1a0f', 'e8401a', .75), painted(W, 'paint', .75, bumps=.3), W.plain('bilge', '120d09', .5), W.mat('shoji', shoji), wood(W, 'roof', ('2b2019', '5a4534', '8a7359'), .75, None, .75, .8), painted(W, 'lacquer', .22, coat=.4, bumps=.05, vary=.06)]
def copper(n):
    p = n('ShaderNodeTexCoord').outputs['Object']; a = noise(n, p, 14, 5, .65); g = rmap(n, a, .46, .62); return n('ShaderNodeBsdfPrincipled', {'Base Color': n.mix(g, srgb('7a4a2e'), srgb('4f7a68')), 'Metallic': fmix(n, g, .85, .1), 'Roughness': fmix(n, g, .38, .75), 'Normal': bump(n, a, .3, .003)})
def shoji(n):
    """Paper window with the lamp-light of the room behind it, warmer low down."""
    g = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeTexCoord').outputs['Object']}).outputs[2]; p = n.attr('wc', out='Vector'); q = noise(n, p, 2.2, 3); e = n.math('MULTIPLY', rmap(n, g, 2.1, .7, .45, 1.0), rmap(n, q, .3, .7, .7, 1.2)); f = noise(n, p, 90, 3); c = n.mix(e, srgb('c8742c'), srgb('ffc170')); return n('ShaderNodeAddShader', {0: n('ShaderNodeBsdfPrincipled', {'Base Color': n.mix(f, srgb('d8c8a4'), srgb('efe3c6')), 'Roughness': .8}), 1: n('ShaderNodeEmission', {0: c, 1: n.math('MULTIPLY', e, .62)})})
class Hull:
    """Shape of one boat. rails: half breadth and height of the bottom edge, the knuckle and the gunwale."""
    def __init__(s, ln, br, sheer=.5, rise=.5, stern=.74, full=1.5, knuckle=.1, stem=.24, n=44):
        n = (n, 28, 18)[G.lod]
        u = np.linspace(0, 1, n); w = lambda sf, q: np.where(u < .45, sf + (1 - sf) * np.sin(math.pi / 2 * np.clip(u / .45, 0, 1)), np.cos(math.pi / 2 * np.clip((u - .45) / .55, 0, 1) ** full) ** q); up = lambda a, p: np.clip((u - a) / (1 - a), 0, 1) ** p; dn = np.clip((.22 - u) / .22, 0, 1) ** 2; s.ln, s.br, s.n = ln, br, n; hb = br / 2; e = .035; stern = stern * (.88 if ln < 9 else .95)
        s.R = [np.c_[lerp(-.462, .366, u) * ln, np.maximum(hb * .62 * w(stern, .95), e), -.14 + rise * .55 * up(.6, 2.4) + .06 * dn], np.c_[lerp(-.478, .422, u) * ln, np.maximum(hb * .9 * w(stern, .8), e), knuckle + rise * .72 * up(.52, 2.3) + .07 * dn], np.c_[lerp(-.5, .478, u) * ln, np.maximum(hb * w(stern * 1.02, .68), e), sheer + rise * up(.48, 2.2) + .12 * dn]]
        s.stem = stem; s.sheer = lambda x: np.interp(x, s.R[2][:, 0], s.R[2][:, 2])
    def half(s, x, z):
        """Inner half breadth at x, height z."""
        y = [np.interp(x, r[:, 0], r[:, 1]) for r in s.R]; h = [np.interp(x, r[:, 0], r[:, 2]) for r in s.R]; return np.where(z < h[1], y[0] + (y[1] - y[0]) * np.clip((z - h[0]) / (h[1] - h[0]), 0, 1), y[1] + (y[2] - y[1]) * np.clip((z - h[1]) / (h[2] - h[1]), 0, 1)) - .034
    def build(s, g, tone=(1, 1, 1), near=True, floor=True, beams=(-.33, -.06, .2), stern_beam=True, ribs=7, boards=(-.46, .33)):
        t = .03; T = np.array(tone, float); rg = g.rg
        def plank(A, B, sd, i0, i1, off=0.0, rn=None, tone=1.0):
            a, b = A[i0:i1].copy(), B[i0:i1].copy(); d = unit((b - a)[:, 1:]); N = np.c_[0 * d[:, 0], d[:, 1], -d[:, 0]]; a, b = a + N * off, b + N * off; R = np.stack([a, b, b - N * t, a - N * t], 1); R[..., 1] = np.maximum(R[..., 1], .012)
            if sd < 0: R = R[:, ::-1] * (1, -1, 1)
            g.rail(R, HULL, T * tone, rn)
        for sd in (1, -1):
            for A, B, m, off in ((s.R[0], s.R[1], 1, 0), (s.R[1], s.R[2], 2, .014)):
                for k in range(m):      # each strake is two boards of one log, their joints well apart from strake to strake
                    f0, f1 = k / m + (.012 if k else 0), (k + 1) / m; q0, q1 = A + (B - A) * f0, A + (B - A) * f1; rn, tn = rg.uniform(.25, .8), rg.uniform(.88, 1.08); c = int(((.42 if m == 1 else (.66, .30)[k]) + rg.uniform(-.06, .06)) * s.n) if near else s.n
                    plank(q0, q1, sd, 0, min(c + 1, s.n), off + rg.uniform(-.002, .002), rn, tn); plank(q0, q1, sd, c, s.n, off + rg.uniform(-.002, .002), rn + rg.uniform(-.09, .09), tn * rg.uniform(.96, 1.04)) if c < s.n - 2 else None
            C = s.R[2] + (0, .008, .012); g.sweep(C * (1, sd, 1), np.array([(-.034, -.012), (-.026, -.02), (.026, -.02), (.034, -.012), (.034, .012), (.026, .02), (-.026, .02), (-.034, .012)]), (0, 0, 1), 1, True, HULL, True, T * 1.1)
            C = s.R[1] + (s.R[2] - s.R[1]) * .8 + (0, .036, 0); g.sweep(C[:-1] * (1, sd, 1), SEC4(.026, .045), (0, 0, 1), 1, True, HULL, False, T * .5)
            if near:      # copper covers over the edge nails, along the seams
                for A, B, f, off in ((s.R[0], s.R[1], .93, .002), (s.R[1], s.R[2], .06, .016), (s.R[1], s.R[2], .44, .016), (s.R[1], s.R[2], .57, .016)):
                    q = A + (B - A) * f; al = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; k = np.arange(.18 + rg.uniform(0, .1), al[-1] - .12, .235); P = np.stack([np.interp(k, al, q[:, i]) for i in range(3)], 1); D = np.stack([np.interp(k, al, (B - A)[:, i]) for i in range(3)], 1); D = unit(D * (0, 1, 1)); N = np.c_[0 * k, D[:, 2], -D[:, 1]]; X = unit(np.stack([np.interp(k + .02, al, q[:, i]) for i in range(3)], 1) - P); N = unit(N - X * (N * X).sum(1, keepdims=True)); Y = np.cross(N, X); P = P + N * (off + .001)
                    V = np.stack([P + X * a + Y * b + N * c for c in (0, .0025) for a, b in ((-.021, -.0075), (.021, -.0075), (.021, .0075), (-.021, .0075))], 1) * (1, sd, 1); F = (np.array(BOX_F)[None] + np.arange(len(k))[:, None, None] * 8).reshape(-1, 4); g.add(V.reshape(-1, 3), F if sd > 0 else F[:, ::-1], None, COPPER)
        b = s.R[0]; m = 5 if s.br < 2 else 9                       # bottom planks
        for k in range(m): y0, y1 = lerp(-1, 1, k / m) + .004, lerp(-1, 1, (k + 1) / m) - .004; g.rail(np.stack([b * (1, y1, 1) + (0, 0, t), b * (1, y0, 1) + (0, 0, t), b * (1, y0, 1), b * (1, y1, 1)], 1), HULL, T * rg.uniform(.7, 1))
        # stem post, raked, with a copper cap
        e = [r[-1] * (1, 0, 1) for r in s.R]; d = unit(e[2] - e[1]); P = np.array([e[0] + (-.05, 0, -.01), e[0] + (.03, 0, .0), e[1] + (.045, 0, 0), e[2] + (.045, 0, 0), e[2] + d * s.stem * .6 + (.05, 0, 0), e[2] + d * s.stem + (.065, 0, .012)]); w = np.array([.05, .055, .058, .05, .042, .034]); g.sweep(P, np.array([(-.75, -1), (.75, -1), (1, -.5), (1, .9), (.7, 1.1), (-.7, 1.1), (-1, .9), (-1, -.5)]), (-1, 0, .2), np.c_[w, w * 1.5], True, HULL, False, T * .95)
        if near or s.ln > 9: g.sweep(P[-2:] + (P[-1] - P[-2]) * np.array([[.25], [.04]]), np.array([(-.8, -1.06), (.8, -1.06), (1.08, -.55), (1.08, .95), (.75, 1.17), (-.75, 1.17), (-1.08, .95), (-1.08, -.55)]), (-1, 0, .2), np.c_[w[-2:], w[-2:] * 1.5], True, COPPER)
        # transom, standing a little inside the ends of the side planks
        xs = [r[0, 0] + .11 for r in s.R]; zz = [float(np.interp(x, r[:, 0], r[:, 2])) - d for x, r, d in zip(xs, s.R, (0, 0, .03))]; q = [(float(s.half(x, z)) + .02, z, x) for x, z in zip(xs, zz)]      # leaning back with the ends of the planks
        for (y0, a, x0), (y1, c_, x1) in zip(q[:-1], q[1:]): g.add([(x + dx, y, z) for dx in (-.018, .018) for x, y, z in ((x0, -y0, a), (x0, y0, a), (x1, y1, c_), (x1, -y1, c_))], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], None, HULL, [(y, z, dx) for dx in (-.018, .018) for y, z in ((-y0, a), (y0, a), (y1, c_), (-y1, c_))], None, T)
        for f in beams: x = f * s.ln; h = float(s.half(x, float(s.sheer(x)) - .06)) + .12; z = float(s.sheer(x)) - .062; g.beam((x, -h, z), (x, h, z), .085, .07, mi=HULL, col=T * 1.05)
        if stern_beam: x = -3.32 if s.ln < 9 else -.475 * s.ln; h = float(s.half(x, float(s.sheer(x)))) + .2; z = float(s.sheer(x)) + .05; py = .44 if s.ln < 9 else h - .35; top = .80 if s.ln < 9 else z + .12; g.beam((x, -h, z), (x, h, z), .12, .08, mi=HULL, col=T * 1.1); g.tube([(x, py, z + .03), (x, py, top)], .014, 8, COPPER); g.ball((x, py, top + .005), .021, 8, COPPER)      # beam and peg the sculling oar rocks on
        for x in np.linspace(-.38, .33, ribs) * s.ln if ribs else ():
            for sd in (1, -1): z = np.linspace(FLOOR - .02, float(s.sheer(x)) - .02, 5); y = np.array([float(s.half(x, a)) for a in z]) - .014; g.sweep(np.c_[0 * z + x, y * sd, z], SEC4(.045, .032), (0, sd, .01), 1, True, HULL, False, T * .85)
        if floor:
            xs = np.arange(boards[0] * s.ln, boards[1] * s.ln, .152); bx = np.linspace(boards[0] * s.ln, boards[1] * s.ln, 24); y = s.half(bx, FLOOR - .03); g.add(np.stack([np.c_[bx, -y, 0 * y + FLOOR - .028], np.c_[bx, y, 0 * y + FLOOR - .028]], 1), ring_faces(24, 2, False)[:, ::-1], None, DARK)
            for x in xs:
                h0, h1 = float(s.half(x + .003, FLOOR)) - .01, float(s.half(x + .149, FLOOR)) - .01
                if min(h0, h1) > .06: dz = rg.normal(0, .0018); g.slab([(x + .003, -h0, FLOOR + dz), (x + .148, -h1, FLOOR + dz), (x + .148, h1, FLOOR + dz), (x + .003, h0, FLOOR + dz)], .022, HULL, T * rg.uniform(.85, 1.25)); q = g.p[-1]['wc']; g.p[-1]['wc'] = q[:, [1, 0, 2]]      # grain runs across the boat
        return s
def rope_line(g, a, b, sag=.25, r=.012, n=24, col=(.9, .8, .6)): u = np.linspace(0, 1, n); P = np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u[:, None]; P[:, 2] -= sag * 4 * u * (1 - u); return g.tube(P, r, 7, STRAW, col=col)
def bow_line(g, h, seed=0):
    """Rope made fast round the stem, its coil on the fore boards."""
    e = h.R[2][-1]; x, z = e[0] + .05, e[2] + .06; a = np.linspace(0, TAU * 3, 60); g.tube(np.c_[x + .06 * np.cos(a), .055 * np.sin(a), z + a / TAU * .022], .010, 7, STRAW); rope_line(g, (x - .06, .02, z + .03), (x - .75, .12, FLOOR + .36 if h.br > 2 else FLOOR + .2), .08, .010, 16)

# ---------------------------------------------------------------- the boats
SPEC = {      # one of a kind: length, breadth, sheer, rise, stern, fullness, stem, tone, things on board
    ('fishing', 0): dict(h=(7.0, 1.5, .50, .52, .74, 1.5, .1, .26), tone=(1, .97, .92)), ('net', 1): dict(h=(7.1, 1.56, .52, .46, .78, 1.7, .1, .2), tone=(.82, .8, .8)), ('rower', 2): dict(h=(6.9, 1.42, .47, .6, .66, 1.35, .09, .34), tone=(1.12, 1.02, .9)),
    ('fishing', 5): dict(h=(6.7, 1.48, .5, .44, .8, 1.6, .11, .2), tone=(.9, .82, .74)), ('rower', 6): dict(h=(7.2, 1.45, .48, .64, .64, 1.3, .09, .38), tone=(.95, .72, .6)), ('fishing', 7): dict(h=(7.0, 1.55, .54, .5, .72, 1.55, .12, .24), tone=(.75, .74, .74)), ('net', 8): dict(h=(7.2, 1.5, .5, .5, .76, 1.45, .1, .3), tone=(1.05, .92, .8)), ('rower', 9): dict(h=(7.0, 1.4, .46, .55, .7, 1.4, .09, .3), tone=(.88, .86, .8)),
    ('fishing', 10): dict(h=(6.8, 1.5, .5, .5, .75, 1.5, .1, .24), tone=(.98, .9, .8)), ('rower', 11): dict(h=(7.1, 1.44, .47, .58, .66, 1.35, .09, .33), tone=(.8, .78, .78)), ('fishing', 12): dict(h=(7.1, 1.52, .53, .47, .77, 1.6, .11, .2), tone=(1.08, .98, .85)), ('fishing', 14): dict(h=(6.9, 1.5, .5, .55, .73, 1.45, .1, .28), tone=(.86, .75, .66)), ('cargo', 4): dict(tone=(.9, .85, .78)), ('cargo', 13): dict(tone=(.74, .72, .72))}
CREST = [(.33, .03, .02), (.03, .05, .12), (.05, .10, .06), (.02, .018, .016), (.36, .16, .03)]
def small(g, kind, k, near):
    """A 7 m open boat with its own load. The middle of the bow, the stern and x = 0 to 1 stay free for people."""
    sp = SPEC[kind, k]; rg = np.random.default_rng(100 + k); h = Hull(*sp['h']).build(g, sp['tone'], near, beams=(-.3, -.075, .165)); F = FLOOR
    if G.bare: return h
    bs = lambda *a, **q: basket(*a, **(q if near else {**q, 'stakes': 12, 'rows': 6}))
    sd = -1 if kind == 'rower' or k % 2 == 0 else 1; xs = -.44 * h.ln; g.put(lantern_pole(1.7 + .15 * (k % 3), .1 + .05 * (k % 2), k, crest=CREST[k % 5], r=.10 + .012 * (k % 3)), (xs + .1, sd * (float(h.half(xs + .1, .5)) - .04), F))
    bow_line(g, h, k); g.put(rope_coil(.17 + .02 * (k % 3), 5, 2, .0105, k), (.33 * h.ln - .2, -sd * .05, F + .01)) if near else None
    y = lambda x, m=.0: float(h.half(x, F + .1)) - m
    if kind == 'fishing':
        g.put(bs(.15, .21, .26, seed=k, fill='fish'), (-.55, sd * .28, F)); g.put(bs(.12, .17, .2, seed=k + 50, lid=True), (-1.0, sd * .33, F), .5); g.put(staved(.17, .2, .24, 16, seed=k, lid='water'), (-1.45 if k != 10 else -2.25, -sd * .25, F)); P = np.array([(-2.9, -sd * y(-2.6, .06), F + .32), (1.7, -sd * y(1.4, .05), F + .36)]); bamboo(g, P[0] + (P[1] - P[0]) * np.linspace(0, 1, 9)[:, None], .02, .013)
        if k % 5 == 0: g.put(hat(k), (-1.75, sd * .2, F + .01), rot(.05, .1, 1)); g.put(cloth_heap((.045, .07, .16), .5, k), (-2.0, -sd * .15, F))
        if k in (7, 12): g.put(grapnel(k), (2.0, sd * .12, F), rot(1.35, 0, 1.2)); g.put(mat_roll(.9, .07, k), (-1.9, sd * .28, F), .08)
        if k in (0, 5, 7): x = 1.10; h_ = float(h.half(x, .50)); g.beam((x, -h_, .515), (x, h_, .515), .27, .036, mi=HULL, col=np.array(sp['tone']) * 1.15); [g.beam((x, q * h_ * .62, F), (x, q * h_ * .62, .50), .05, .05, (1, 0, 0), mi=HULL) for q in (-1, 1)]      # the angler's seat
        if k in (10, 14, 12): g.put(oar(4.2, k), (.4, sd * (.1 if k == 12 else y(.4, .13)), F + .33), rot(0, .02, sd * (.06 if k == 12 else .015))); g.put(mat_flat(1.1, .85, k), (.45, 0, F + .012))
    elif kind == 'net':
        g.put(bs(.2, .27, .3, seed=k), (-.7, -sd * .2, F)); g.put(bs(.15, .2, .24, seed=k + 9, fill='fish'), (-1.2, sd * .28, F)); [g.put(float_(i), (-1.75 + rg.normal(0, .12), -sd * .2 + rg.normal(0, .1), F + .02 + .03 * (i > 6)), rg.uniform(0, 6)) for i in range(10)]; g.put(staved(.16, .19, .22, 16, seed=k), (-1.65, sd * .32, F)); g.put(grapnel(k), (2.15, -sd * .1, F), rot(1.35, 0, 2.4)); g.put(gourd(k), (-2.05, sd * .3, F), rot(1.4, 0, .8))
        g.put(oar(4.3, k), (-.2, -sd * y(-.2, .16), F + .34), rot(0, .015, -sd * .02))
    else:
        g.put(mat_flat(1.35, .95, k, col=[(.95, .98, .72), (.9, .85, .6), (1, .95, .8)][k % 3], edge=CREST[k % 5]), (.35, 0, F + .012)); g.put(cushion([(.3, .035, .045), (.04, .07, .15), (.1, .13, .06)][k % 3], .5, k), (.3, 0, F + .022), .1); g.put(bs(.13, .17, .2, seed=k, lid=k % 2 == 0, fill=None if k % 2 == 0 else 'veg'), (-.75, sd * .3, F)); g.put(cloth_heap([(.2, .02, .06), (.3, .22, .08), (.05, .1, .12)][k % 3], .42, k), (-.8, -sd * .25, F))
        if k == 2: g.put(staved(.1, .1, .16, 12, seed=k, lid='wood', col=(.8, .3, .2)), (.95, sd * .25, F)); g.put(bottle(), (.98, -sd * .2, F)); g.put(cup(), (.85, -sd * .27, F)); g.put(cup(), (.8, sd * .05, F))
    return h
def cargo(g, k, near):
    sp = SPEC['cargo', k]; h = Hull(10, 2.4, .62, .5, .82, 2.0, .14, .3, 50).build(g, sp['tone'], near, beams=(-.34, .315)); F = FLOOR
    if G.bare: g.lathe([(.9, F), (.85, 1.3), (.01, 1.45)], 8, (.4, 0, 0), mi=STRAW, col=(1.05, .95, .75)); return h
    rg = np.random.default_rng(k); P = [bale(k * 10 + j) for j in range(4)]; C = [komodaru(k * 7 + j, c) for j, c in enumerate(((.55, .06, .04), (.03, .06, .15)))]; bow_line(g, h, k); g.put(lantern_pole(2.1, .15, k, .13, .32, CREST[k % 5]), (-4.45, .72, F))
    def pile(x0, x1, lv, ln=.74):      # bales buried in the heap are left out
        ends = len(np.arange(x0 + ln / 2, x1, ln + .03)) - 1
        for z in range(lv):
            for i, x in enumerate(np.arange(x0 + ln / 2, x1, ln + .03)): 
                m = 5 - z; w = .385
                for j in range(m):
                    q, a, b_, c, e = P[rg.integers(4)], *(rg.normal(0, v) for v in (.02, .004, .015, .035)); f = math.pi * rg.integers(2)
                    if z == lv - 1 or j in (0, m - 1) or i in (0, ends): g.put(q, (x + a, (j - (m - 1) / 2) * w, F + z * .33 + b_), rot(0, c, e + f))
    if k == 4:
        pile(-.6, 2.4, 3); [g.put(C[i % 2], (-1.05 - .52 * (i // 3), (i % 3 - 1) * .52, F), rg.uniform(0, 6)) for i in range(6)]; [g.put(C[i % 2], (-1.3, (i - .5) * .52, F + .52), rg.uniform(0, 6)) for i in range(2)]; g.put(oar(5.2, k), (-3.6, .75, F + .55), rot(0, .1, .05)); g.put(rope_coil(.26, 6, 3, .013, k), (3.0, .1, F)); g.put(hat(3), (1.0, .2, F + 1.06), rot(.1, 0, 0)); rope_line(g, (-.55, -1.1, .62), (2.4, -1.1, .66), .02)
    else:      # the moored barge: casks, crates, firewood and baskets under a reed awning
        [g.put(staved(.26, .26, .62, 20, (.12, .3, .72, .9), .02, 40 + i, 'wood'), (2.35 - .56 * (i // 3), (i % 3 - 1) * .56, F), rg.uniform(0, 6)) for i in range(6)]; [g.put(crate(.55, .4, .32, i), (.75 - .6 * (i // 2 % 2), (-.45, .45)[i % 2], F + .34 * (i // 4)), rg.normal(0, .06)) for i in range(7)]; [g.put(firewood(i), (-.75, (i - 1) * .43, F), rg.normal(0, .05)) for i in range(3)]; [g.put(firewood(i + 5), (-.75, (i - .5) * .43, F + .38), rg.normal(0, .05)) for i in range(2)]
        [g.put(basket(.2, .28, .3, 14, 8, 70 + i, fill='veg'), (.7 - .62 * i, .1 - .3 * i, F + .69 - .69 * (i == 2) - (i == 1) * .35)) for i in range(1)]; g.put(rope_coil(.25, 6, 3, .013, k), (3.1, -.1, F)); g.put(oar(5.0, k), (-1.9, -.95, F + .5), rot(0, .03, 0)); awning(g, -3.15, -1.15, 1.0, .62, 1.25)
    return h
def awning(g, x0, x1, hw, z0, rise):
    """Rounded reed cover on bent bamboo hoops."""
    a = np.linspace(0, math.pi, 25); arc = lambda x, q=0.0: np.c_[0 * a + x, (hw + q) * np.cos(a), z0 + (rise + q) * np.sin(a) ** .8]
    for x in np.linspace(x0 + .05, x1 - .05, 5): bamboo(g, arc(x), .012, .012, .3)
    for i, (p, q) in enumerate(((x0 - .06, (x0 + x1) / 2 + .1), ((x0 + x1) / 2 - .1, x1 + .06))):
        x = np.linspace(p, q, 40); V = np.stack([arc(u, .02 + .02 * i + .006 * math.sin(u * 60) + .004 * math.sin(u * 23)) for u in x]); g.add(V, ring_faces(40, 25, False)[:, ::-1], None, STRAW, np.stack([np.repeat((a * hw * 1.2)[None], 40, 0), V[..., 0], 0 * V[..., 0]], -1), None, (.72, .66, .5), True)
        for u in np.arange(p + .08, q, .22): g.tube(arc(u, .035 + .02 * i), .004, 5, STRAW, False, col=(.5, .4, .25))
def ferry(g, near):
    """Yakatabune: roofed pleasure boat, paper windows aglow, red lanterns under the eaves, a low table laid for a party."""
    T = (.95, .78, .66); h = Hull(14, 3.2, .78, .62, .8, 2.1, .2, .5, 60).build(g, T, near, beams=(-.44, .34), ribs=0, boards=(-.46, .36)); F = FLOOR; x0, x1, hw = -4.7, 3.7, 1.22; rg = np.random.default_rng(3); RL = (.5, .1, .045)
    n = 10; px = np.linspace(x0, x1, n); eave = 2.18
    for x in px:
        for s in (1, -1): g.beam((x, s * hw, F), (x, s * hw, eave), .085, .085, (1, 0, 0), mi=WOOD, col=(.62, .5, .42))
    for s in (1, -1):
        for z, a, b in ((.66, .1, .06), (1.86, .09, .055), (eave, .11, .10), (F + .03, .1, .06)): g.beam((x0 - .1, s * hw, z), (x1 + .1, s * hw, z), a, b, mi=WOOD, col=(.62, .5, .42))
        for i in range(n - 1):
            a, b = px[i] + .045, px[i + 1] - .045; m = (a + b) / 2; g.slab([(a, s * hw - .012, F), (b, s * hw - .012, F), (b, s * hw - .012, .64), (a, s * hw - .012, .64)], .02, WOOD, (.75, .62, .5)) if s < 0 else g.slab([(b, hw - .012, F), (a, hw - .012, F), (a, hw - .012, .64), (b, hw - .012, .64)], .02, WOOD, (.75, .62, .5))
            open_ = (i in (3, 5)) if s > 0 else (i in (2, 4, 6)); w = (b - a) / 2; xs = [a + w * .5, a + w * 1.5] if not open_ else [a + w * .5, a + w * .56]      # an open window has both screens pushed to one side
            for j, xc in enumerate(xs): screen(g, xc, s * (hw - .012 + .024 * j), .69, 1.83, w, s)
            for j in range(3): z = 1.90 + .07 * j; g.beam((a, s * hw, z), (b, s * hw, z), .014, .012, mi=WOOD, col=(.6, .5, .42))
    for x, sg in ((x0, -1), (x1, 1)):      # end walls with a doorway and a short split curtain
        g.beam((x, -hw, eave), (x, hw, eave), .1, .11, mi=WOOD, col=(.62, .5, .42)); g.beam((x, -hw, 1.92), (x, hw, 1.92), .08, .06, mi=WOOD, col=(.62, .5, .42))
        for s in (1, -1): g.beam((x, s * .55, F), (x, s * .55, 1.92), .07, .07, (1, 0, 0), mi=WOOD, col=(.62, .5, .42)); q = [(x, s * (hw - .04), .69), (x, s * .59, .69)]; screen(g, (hw + .55) / 2 * s, x, .69, 1.86, hw - .55 - .08, sg, True); V = [(x - .01 * sg, s * .59, F), (x - .01 * sg, s * (hw - .04), F), (x - .01 * sg, s * (hw - .04), .66), (x - .01 * sg, s * .59, .66)]; g.slab(V if s * sg > 0 else V[::-1], .02, WOOD, (.75, .62, .5))
        for j in range(4): y = np.linspace(-.52 + j * .26 + .006, -.52 + (j + 1) * .26 - .006, 8); z = np.linspace(1.9, 1.42, 8); Y, Z = np.meshgrid(y, z); X = x + sg * (.05 + .035 * np.sin(Y * 19 + j) * (1.9 - Z) * 2); c = np.where((np.hypot(Y, Z - 1.66) < .12)[..., None], (.72, .68, .56), (.035, .05, .13)); g.add(np.stack([X, Y, Z], -1), ring_faces(8, 8, False)[:, ::int(-sg)], None, PAINT, col=c.reshape(-1, 3), smooth=True)
    # roof: long boards laid in steps from ridge to eave, on curved gables
    W2, RISE = 1.78, .62; prof = lambda v: eave + .07 + RISE * (np.cos(np.abs(v) * math.pi * .62) - math.cos(math.pi * .62)) / (1 - math.cos(math.pi * .62)) + .10 * np.abs(v) ** 6; rx = np.linspace(x0 - .75, x1 + .75, 26); lift = .10 * np.abs((rx - (x0 + x1) / 2) / 4.95) ** 3; m = 9
    for s in (1, -1):
        for k in range(m):
            v0, v1 = (k + 1.06) / m, k / m; a, b = (s * W2 * v0, prof(v0) + .016), (s * W2 * v1, prof(v1)); jo = np.array([0, *(np.sort(rg.uniform(.15, .85, 2)) * 25).astype(int), 25])
            for i0, i1 in zip(jo[:-1], jo[1:]):
                if i1 - i0 < 1: continue
                r = rx[i0:i1 + 1].copy(); r[-1] -= .006; l = lift[i0:i1 + 1]; dz = rg.normal(0, .003); R = np.stack([np.c_[r, 0 * r + a[0], a[1] + l + dz], np.c_[r, 0 * r + b[0], b[1] + l + dz], np.c_[r, 0 * r + b[0], b[1] + l - .024], np.c_[r, 0 * r + a[0], a[1] + l - .024]], 1); g.rail(R if s > 0 else R[:, ::-1], ROOF, np.array((1, .95, .9)) * rg.uniform(.75, 1.15))
        g.sweep(np.c_[rx, 0 * rx + s * W2 * 1.01, prof(1.0) + lift - .03], SEC4(.035, .10), (0, 0, 1), 1, True, LACQ, False, RL)
        for x in np.arange(x0 - .6, x1 + .65, .3): v = np.linspace(.62, .97, 5); l = .10 * abs((x - (x0 + x1) / 2) / 4.95) ** 3; g.sweep(np.c_[0 * v + x, s * v * W2, prof(v) - .055 + l], SEC4(.04, .05), (0, 0, 1), 1, True, WOOD, False, (.6, .48, .4))
    g.sweep(np.c_[rx, 0 * rx, prof(0) + .05 + lift], SEC4(.17, .09), (0, 0, 1), 1, True, ROOF, False, (.7, .65, .6)); g.sweep(np.c_[rx, 0 * rx, prof(0) + .11 + lift], SEC4(.10, .05), (0, 0, 1), 1, True, ROOF, False, (.8, .75, .7))
    for x, sg in ((rx[0], -1), (rx[-1], 1)): v = np.linspace(-1.02, 1.02, 33); P = np.c_[0 * v + x + sg * .02, v * W2, prof(v) + lift[0] - .05]; g.sweep(P, SEC4(.05, .15), (0, 0, 1), 1, True, LACQ, False, RL); g.lathe([(.001, .03), (.05, .03), (.075, .015), (.08, 0)], 16, (x + sg * .045, 0, prof(0) + lift[0] - .06), rot(0, sg * math.pi / 2, 0), COPPER); v = np.linspace(-.7, .7, 21); a = np.c_[0 * v + x - sg * .55, v * W2, prof(v) - .06]; b = np.c_[0 * v + x - sg * .55, v * W2, 0 * v + eave + .04]; g.add(np.stack([a, np.minimum(b, a)], 1), ring_faces(21, 2, False)[:, ::int(sg)], None, WOOD, col=(.8, .66, .54), smooth=True)
    ls = [lantern(.125, .30, 11, RED, i, (.02, .015, .012), n=24 if near else 14) for i in range(3)]; LX = np.linspace(x0 - .45, x1 + .45, 13)
    for s in (1, -1):
        [g.put(ls[i % 3], (x, s * 1.6, prof(.9) - .10 + (.02 if i in (0, 12) else 0)), rot(rg.normal(0, .03), rg.normal(0, .04), rg.uniform(0, 6)), rg.uniform(.94, 1.05)) for i, x in enumerate(LX)]; P = np.c_[np.repeat(LX, 1), 0 * LX + s * 1.6, 0 * LX + prof(.9) - .11]; g.tube(P, .005, 5, STRAW)
    # inside: rush mats, long low table, cushions, supper
    for i in range(8 if G.lod < 2 else 0): g.put(mat_flat(1.0, 2.2, i, edge=(.03, .05, .04)), (x0 + .55 + i * 1.03, 0, F + .012))
    g.beam((x0 + 1.2, 0, F + .32), (x1 - 1.0, 0, F + .32), .62, .035, mi=LACQ, col=(.10, .018, .012)); [g.beam((x, y, F + .02), (x, y, F + .31), .05, .05, (1, 0, 0), mi=LACQ, col=(.10, .018, .012)) for x in np.linspace(x0 + 1.4, x1 - 1.2, 5) for y in (-.25, .25)]
    for i, x in enumerate(np.linspace(x0 + 1.5, x1 - 1.3, 7) if G.lod < 2 else ()):
        for s in (1, -1): g.put(cushion([(.34, .04, .05), (.05, .08, .2)][(i + (s > 0)) % 2], .46, i), (x, s * .80, F + .022)); g.put(dish(food=[(.7, .25, .1), (.75, .7, .6), (.3, .4, .1), (.8, .5, .3)][(i + s) % 4], seed=i), (x + .08, s * .17, F + .338)); g.put(cup(), (x - .1, s * .2, F + .338))
        if i % 2: g.put(bottle(), (x - .3, .02, F + .338)); g.put(dish((.7, .69, .64), .13, food=(.72, .3, .12), seed=i + 9), (x + .3, 0, F + .338))
    bow_line(g, h, 3); g.put(rope_coil(.24, 6, 3, .013, 3), (4.7, .25, F)); g.put(oar(6.2, 3), (-4.4, 1.35, 1.0), rot(0, .06, .03)); g.put(lantern_pole(2.6, .1, 2, .15, .36, CREST[0]), (-6.4, .9, .5)); g.put(staved(.2, .23, .28, 18, seed=5), (4.2, -.7, F)); return h
def screen(g, c, d, z0, z1, w, sd, endwall=False):
    """One sliding paper screen: thin lattice over glowing paper. c middle along the wall, d distance of the wall."""
    a, b = c - w / 2, c + w / 2; P = lambda u, z, o=0.0: (d + o * sd, u, z) if endwall else (u, d + o * sd, z); q = [P(a, z0), P(b, z0), P(b, z1), P(a, z1)]; flip = (sd > 0) if not endwall else (sd < 0); q = q[::-1] if flip else q; g.add(q, [(0, 1, 2, 3)], None, SHOJI, [(u, z, 0) for u, z in ((a, z0), (b, z0), (b, z1), (a, z1))][::-1 if flip else 1]); C = (.42, .32, .25); up = (1, 0, 0) if endwall else (0, 1, 0)
    for u, t in [(a + .012, .024), (b - .012, .024)] + [(x, .008) for x in np.linspace(a, b, 5)[1:-1] if G.lod < 2]: g.beam(P(u, z0, .008), P(u, z1, .008), t, .016, up, mi=WOOD, col=C)
    for z, t in [(z0 + .015, .03), (z1 - .015, .03)] + [(x, .008) for x in np.linspace(z0, z1, 8)[1:-1] if G.lod < 2]: g.beam(P(a, z, .009), P(b, z, .009), .016, t, mi=WOOD, col=C)

def build(W, mv):
    M = mats(W); t0 = [s for s in L.SHOTS if s[0] == W.shot]; t0 = (t0[0][1] / L.FPS, t0[0][2] / L.FPS) if t0 else (0, 5); info = []
    for moored, B in ((False, L.BOATS), (True, L.MOORED)):
        for i, b in enumerate(B):
            p = np.array([L.boat_pose(i, t, moored)[:3] for t in (t0[0], sum(t0) / 2, t0[1])]); d = W.near(p).min(); far = d > 150; G.lod = 2 if d > 110 or not W.seen(p + (0, 0, 1), 7 if b[0] != 'ferry' else 9).any() else 1 if d > 34 else 0; near = G.lod == 0; G.bare = G.lod == 2 and d > 40 and not W.seen(p + (0, 0, 1), 9).any(); k = i + (10 if moored else 0); g = G(k)
            {'ferry': lambda: ferry(g, near), 'cargo': lambda: cargo(g, k, near)}.get(b[0], lambda: small(g, b[0], k, near))(); ob = g.mesh(W, f'{b[0]}{k}', M)
            mv.add(ob, lambda t, i=i, m=moored: (lambda q: (q[:3], (q[5], q[4], q[3])))(L.boat_pose(i, t, m))); info.append(ob)
            if b[0] == 'ferry' and not far:
                for x in (-3, -.5, 2): l = bpy.data.lights.new('room', 'POINT'); l.energy, l.color, l.shadow_soft_size = 14, (1, .56, .24), .12; o = bpy.data.objects.new(f'room{x}', l); W.link(o); o.parent = ob; o.location = (x, 0, 1.95)
            if moored:      # rope to the nearest dock post
                h = p[0]; q = moor(h[:2]); r = G(k); y = L.boat_pose(i, t0[0], True)[3]; e = h + np.array([math.cos(y), math.sin(y), 0]) * (.485 * dict(cargo=10).get(b[0], 7)) + (0, 0, 1.05); rope_line(r, e, (*q, L.DOCK_Z + .12), .35, .013, 30); r.mesh(W, f'mooring{k}', M)
    G.lod = 0; G.bare = False
    return info
def moor(p):
    """Nearest dock post."""
    best = None
    for x, y, a, ln in L.DOCKS:
        d = np.array([math.cos(a), math.sin(a)])
        for s in np.arange(1.2, ln, 2.9):      # the posts the town part sets along both sides
            for w in (-1.08, 1.08): q = np.array([x, y]) + d * s + np.array([-d[1], d[0]]) * w; l = np.hypot(*(q - p)); best = (l, q) if best is None or l < best[0] else best
    return best[1]
