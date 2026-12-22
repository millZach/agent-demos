"""Things around the city that belong to the air: far floating islands, chimney smoke and loose shreds of cloud that pass the camera."""
from kit import *
UP = np.array([0, 0, 1.0])
# x, y, height of the ground, half sizes, depth of the rock, seed, pagoda storeys (0 none), direction the waterfall leaves (degrees, polar; None = none)
FAR = [(-1642, 911, 46, 215, 150, 175, 1, 5, -75), (-3367, -473, 175, 250, 180, 260, 2, 3, -20), (-287, 3355, 235, 270, 190, 250, 3, 5, -60), (-3683, 3003, 330, 210, 150, 230, 4, 0, -80), (1222, 1724, 505, 150, 110, 170, 5, 3, -110)]

def _isle(cx, cy, z, rx, ry, dep, seed):
    """Ground and hanging rock as one closed skin. Returns verts, quads, per-vertex colours, and a function giving ground points."""
    nt, nu = 420, 40; th = np.linspace(0, 2 * np.pi, nt, endpoint=False); s = seed * 13.7
    rim = 1 + .12 * np.sin(2 * th + s) + .09 * np.sin(3 * th + 2 * s) + .05 * np.sin(7 * th + s) + .10 * L.fbm(np.cos(th) * 4 + s, np.sin(th) * 4, seed, 5)
    def ground(px, py):
        a, b = px / rx, py / ry; q = np.hypot(a, b); h = 34 * np.exp(-((a + .28 * math.cos(s)) ** 2 + (b - .25) ** 2) / .10) + 20 * np.exp(-((a - .38) ** 2 + (b + .1) ** 2) / .07); return z + h * (1 + .3 * L.fbm(px / 26, py / 26, seed, 4)) + 4 * L.fbm(px / 60, py / 60, seed + 3, 4) - 7 * L.ss(.86, 1.02, q)
    U, T = np.meshgrid(np.linspace(0, 1, nu), th); R = rim[:, None] * U; X, Y = rx * R * np.cos(T), ry * R * np.sin(T); Z = ground(X, Y)
    n2 = 96; u2 = 1 - np.linspace(0, 1, n2) ** 1.5; U2, T2 = np.meshgrid(u2, th); e = np.clip(1 - U2, 0, 1); R2 = rim[:, None] * U2; bx, by = rx * R2 * np.cos(T2), ry * R2 * np.sin(T2); f = L.ridged(bx / 46 + s, by / 46, seed, 4); D = dep * (.42 * L.ss(0, .10, e) + .58 * e ** .75) * (1 + .36 * f * L.ss(.03, .3, e)); zb = Z[:, -1:] * (1 - L.ss(0, .5, e)) + z * L.ss(0, .5, e) - np.clip(D, 0, None); Z2 = np.where(e <= 0, Z[:, -1:], zb)
    k = L.ss(0, .03, e) * L.ss(1.0, .6, e); ax, ay = np.cos(T2) * 5 + s, np.sin(T2) * 5; led = zb / 13 + 1.6 * L.fbm(ax * .6, ay * .6, seed + 4, 3); led = led - np.floor(led); push = k * (.045 * (L.ss(0, .25, led) - .55 * led) + .055 * L.ridged(ax * 1.7, ay * 1.7 + zb / 160, seed + 5, 4) + .020 * L.fbm(ax * 6, ay * 6 + zb / 14, seed + 6, 3)); X2, Y2 = bx + rx * push * np.cos(T2), by + ry * push * np.sin(T2)      # ledges, buttresses and rough stone
    V = np.r_[np.c_[X.ravel(), Y.ravel(), Z.ravel()], np.c_[X2.ravel(), Y2.ravel(), Z2.ravel()]] + (cx, cy, 0); F = []
    for off, m in ((0, nu), (nt * nu, n2)): j, c = np.meshgrid(np.arange(nt), np.arange(m - 1), indexing='ij'); k = (j + 1) % nt; F.append(np.c_[(off + j * m + c).ravel(), (off + j * m + c + 1).ravel(), (off + k * m + c + 1).ravel(), (off + k * m + c).ravel()])
    return V, np.vstack(F), np.r_[np.ones(X.size), .75 * np.clip(1 - e / .16 + .5 * L.fbm(ax * 3, ay * 3 + zb / 30, seed + 7, 3), 0, 1).ravel()], ground, rim
def _pagoda(g, x, y, z, n, h, yaw):
    """Small storeyed tower with flared roofs, for a few dozen pixels."""
    w = h * .19; t = h * .72 / n
    for i in range(n):
        k = 1 - .10 * i; g.add(turn(box(0, 0, 0, w * k, w * k, t)[0], yaw, (x, y, z)), box(0, 0, 0, 1, 1, 1)[1], 0); r = [(w * k * 1.02, .52), (w * k * .72, .70), (w * k * .45, 1.02)]; V, F = [], []
        for a, q in r:
            for c in range(16): u = c / 16 * 4; s = int(u); v = u - s; p = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; b = np.array(p[s]) * (1 - v) + np.array(p[(s + 1) % 4]) * v; lift = .10 * abs(2 * v - 1) ** 3 * (a > w * k * .9); V.append((b[0] * a, b[1] * a, t * (q + lift)))
        for m in range(2): F += [(m * 16 + c, m * 16 + (c + 1) % 16, m * 16 + 16 + (c + 1) % 16, m * 16 + 16 + c) for c in range(16)]
        F.append(tuple(range(15, -1, -1))); g.add(turn(V, yaw, (x, y, z)), F, 1); z += t
    V, F = box(0, 0, 0, h * .012, h * .012, h * .24); g.add(turn(V, yaw, (x, y, z)), F, 1)
def islands(W):
    def rock(n):      # layered cliff: pale ledges, dark upright cracks, green trailing from the rim, dark underside
        M = n.math; S = lambda x, a, b, c=0.0, d=1.0: n('ShaderNodeMapRange', {0: x, 1: a, 2: b, 3: c, 4: d}, interpolation_type='SMOOTHSTEP').outputs[0]; g = n('ShaderNodeNewGeometry'); up = n('ShaderNodeSeparateXYZ', {0: g.outputs['Normal']}).outputs[2]
        def noise(scale, detail=4.0, rough=.6): return n('ShaderNodeTexNoise', {0: n('ShaderNodeVectorMath', {0: g.outputs['Position'], 1: scale}, operation='MULTIPLY').outputs[0], 'Scale': 1.0, 'Detail': detail, 'Roughness': rough}).outputs[0]
        lay, crack, fine, drip = noise((.010, .010, .115), 6.0, .64), noise((.055, .055, .0075), 4.0), noise((.13, .13, .13), 5.0), noise((.085, .085, .012), 3.0)
        cr = S(M('ABSOLUTE', M('SUBTRACT', crack, .5)), .004, .050); ledge = S(lay, .54, .64); c = n.mix(S(fine, .30, .70), n.ramp(lay, [(.30, '40372f'), (.46, '75685a'), (.60, '9c8b72'), (.72, '6b6250')]), n.ramp(lay, [(.30, '4d443b'), (.50, '8a7a66'), (.68, 'b09d80')]))
        c = n.mix(M('MULTIPLY', ledge, .45), c, (.50, .43, .33, 1)); c = n.mix(cr, (.045, .036, .032, 1), c); under = S(up, -.05, -.60); c = n.mix(1.0, c, n.mix(under, (1, 1, 1, 1), (.42, .40, .46, 1)), 'MULTIPLY')
        hang = S(M('MULTIPLY_ADD', drip, .62, M('MULTIPLY', n.attr('top'), .9)), .86, .99); flat = S(M('MULTIPLY_ADD', fine, .5, up), .72, .95); c = n.mix(M('MAXIMUM', M('MULTIPLY', hang, M('GREATER_THAN', n.attr('top'), .02)), flat), c, n.ramp(fine, [(.35, '34451f'), (.65, '74803c')]))
        rel = M('MULTIPLY_ADD', cr, .8, M('MULTIPLY_ADD', lay, 1.2, M('MULTIPLY', fine, .35))); return n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .95, 'Specular IOR Level': .1, 'Normal': n('ShaderNodeBump', {'Height': rel, 'Distance': 7.0, 'Strength': .9}).outputs[0]})
    skin = W.mat('farland', rock)
    leaf = [W.plain(k, c, .9) for k, c in (('farpink', 'eeb9c8'), ('fargreen', '34492c'))]; red, dark = W.plain('farred', '9c3524', .7), W.plain('farroof', '363b42', .6); wood = W.plain('farhouse', '7c5b41', .9)
    rg = np.random.default_rng(5); P = []
    for j in range(4):      # a crown: a squashed ball of facets
        a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 11)[:-1], np.linspace(.12, .92, 6) * np.pi); r = 1 + .22 * rg.normal(0, 1, a.shape); V = np.c_[(r * np.sin(b) * np.cos(a)).ravel(), (r * np.sin(b) * np.sin(a)).ravel(), (.75 * r * np.cos(b) + .8).ravel()]; F = np.array([(i * 10 + c, (i + 1) * 10 + c, (i + 1) * 10 + (c + 1) % 10, i * 10 + (c + 1) % 10) for i in range(5) for c in range(10)]); P.append(W.mesh(f'crown{j}', V, F, [leaf[j // 2]], True, proto=True))
    fall = W.mat('farfall', lambda n: (n.math('MULTIPLY', n.attr('v'), n('ShaderNodeMapRange', {0: n('ShaderNodeTexNoise', {0: n('ShaderNodeVectorMath', {0: n('ShaderNodeNewGeometry').outputs['Position'], 1: (.25, .25, .02)}, operation='MULTIPLY').outputs[0], 'Scale': 1.0, 'Detail': 3.0}).outputs[0], 1: .3, 2: .6}).outputs[0]), n('ShaderNodeBsdfDiffuse', {0: (.9, .92, .95, 1)}))); g = Geo()
    for cx, cy, z, rx, ry, dep, seed, st, wf in FAR:
        V, F, top, ground, rim = _isle(cx, cy, z, rx, ry, dep, seed); W.mesh(f'isle{seed}', V, F, [skin], True, attrs={'top': ('FLOAT', 'POINT', top)}); s = seed * 13.7
        n = 420; a, q = rg.uniform(0, 2 * np.pi, n), np.sqrt(rg.uniform(0, .84, n)); x, y = rx * q * np.cos(a), ry * q * np.sin(a); px, py = -rx * .28 * math.cos(s), ry * .25; keep = (np.hypot(x - px, y - py) > 20) & (L.fbm(x / 55, y / 55, seed + 8, 2) > -.35); x, y = x[keep], y[keep]; sc = rg.uniform(4.5, 9, len(x)); pk = np.where(rg.random(len(x)) < .68, 0, 2) + rg.integers(0, 2, len(x)); W.instances(f'woods{seed}', P, np.c_[x + cx, y + cy, ground(x, y) - 1], np.c_[sc, sc, sc * rg.uniform(.8, 1.2, len(x))], rg.uniform(0, 6, len(x)), pk)
        if st: _pagoda(g, cx + px, cy + py, float(ground(px, py)) - 1, st, 9.5 * st + 16, .4 + seed)
        for _ in range(9): u, v = rg.uniform(-.55, .55, 2); hx, hy = rx * u, ry * v; b = rg.uniform(8, 12); hz, yw = float(ground(hx, hy)) - 1, rg.uniform(0, 3); V, F = box(0, 0, 0, b, b * .7, 6); g.add(turn(V, yw, (cx + hx, cy + hy, hz)), F, 2); a_, b_ = b * .62, b * .5; g.add(turn([(-a_, -b_, 5.5), (a_, -b_, 5.5), (a_, b_, 5.5), (-a_, b_, 5.5), (-a_, 0, 11), (a_, 0, 11)], yw, (cx + hx, cy + hy, hz)), [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], 1)
        if wf is not None:      # one thin fall over the rim, spreading into mist
            t = math.radians(wf); r = float(np.interp(t % (2 * np.pi), np.linspace(0, 2 * np.pi, len(rim), endpoint=False), rim)); o = np.array([math.cos(t), math.sin(t)]); side = np.array([-o[1], o[0]]); u = np.linspace(0, 1, 30); w = 5 + 11 * u ** 1.5; out = r * .985 + .10 * np.sqrt(u) ; c = np.c_[cx + rx * o[0] * out, cy + ry * o[1] * out]; zz = float(ground(rx * o[0] * r * .97, ry * o[1] * r * .97)) + 1 - (dep * .9) * u ** 1.25
            V = np.r_[np.c_[c - side * w[:, None], zz], np.c_[c + side * w[:, None], zz]]; F = np.array([(i, i + 1, i + 31, i + 30) for i in range(29)]); W.mesh(f'fall{seed}', V, F, [fall], True, attrs={'v': ('FLOAT', 'POINT', np.tile((1 - u) ** 1.3 * .95, 2))}).visible_shadow = False
    W.mesh('farbuild', *g.get(), [red, dark, wood], mi=g.mi())

def smoke(W, glow):
    """Faint hearth smoke from about a third of the houses. Each plume is a soft ribbon that faces the camera, widens as it climbs, leans with the wind of the banners and breaks up at the top."""
    H = L.houses(); rg = np.random.default_rng(41); pick = np.flatnonzero((rg.random(len(H['x'])) < .34) & (np.hypot(H['x'] - L.HERO_TREE[0], H['y'] - L.HERO_TREE[1]) > 34))
    m, c = 30, 9; u = np.linspace(0, 1, m); v = np.linspace(-1, 1, c); N = len(pick); r_ = lambda lo, hi: rg.uniform(lo, hi, (N, 1))
    base = np.c_[H['x'][pick], H['y'][pick], H['z'][pick] + np.where(H['kind'][pick] < 2, 6.9, 5.9)]; hgt, lean, yaw, wide, ph = r_(11, 19), r_(.35, .60), rg.normal(math.radians(22), .07, (N, 1)), r_(3.0, 5.0), rg.uniform(0, 6.28, (N, 4, 1)); thick = np.clip(rg.lognormal(-.15, .45, N), .35, 1.6)
    def shape(t, eye):
        w = 5.0 * u; far = hgt * lean * u ** 1.15; sway = 1.1 * u; x = far * np.cos(yaw) + sway * np.sin(w - .55 * t + ph[:, 0]); y = far * np.sin(yaw) + sway * np.cos(.8 * w - .45 * t + ph[:, 1]); C = np.stack([x, y, hgt * u], -1) + base[:, None]
        T = np.gradient(C, axis=1); side = np.cross(T, C - eye); side /= np.linalg.norm(side, axis=-1, keepdims=True) + 1e-9; rad = .75 + wide * u ** .85 * (1 + .12 * np.sin(1.7 * w - .5 * t + ph[:, 3])); return (C[:, :, None] + side[:, :, None] * (rad[..., None] * v)[..., None]).reshape(-1, 3), rad
    clock = []; V0, rad = shape(0.0, np.array([0.0, -400.0, 60.0])); up = (hgt * u * 1.1)[..., None] * np.ones(c); uvw = np.stack([rad[..., None] * v, up, np.broadcast_to(ph[:, 3, None] * 9, up.shape)], -1).reshape(-1, 3)
    q = (np.arange(N)[:, None, None] * m * c + np.arange(m - 1)[:, None] * c + np.arange(c - 1)).ravel(); FF = np.c_[q, q + 1, q + c + 1, q + c]
    def build(n):
        M = n.math; S = lambda x, a, b: n('ShaderNodeMapRange', {0: x, 1: a, 2: b}, interpolation_type='SMOOTHSTEP').outputs[0]; t = n('ShaderNodeValue'); clock.append(t); h, vv = n.attr('h'), n.attr('v')
        q = n('ShaderNodeVectorMath', {0: n('ShaderNodeAttribute', attribute_name='uvw').outputs['Vector'], 1: n('ShaderNodeCombineXYZ', {1: M('MULTIPLY', t.outputs[0], -1.3), 2: M('MULTIPLY', t.outputs[0], .25)})}, operation='ADD').outputs[0]
        big = n('ShaderNodeTexNoise', {0: q, 'Scale': .20, 'Detail': 2.0}).outputs[0]; fine = n('ShaderNodeTexNoise', {0: q, 'Scale': .36, 'Detail': 4.0, 'Roughness': .55, 'Distortion': .6}).outputs[0]
        x = M('ADD', vv, M('MULTIPLY', M('SUBTRACT', big, .5), M('MULTIPLY_ADD', h, 1.5, .3))); core = M('EXPONENT', M('MULTIPLY', M('MULTIPLY', x, x), -3.4)); rim = S(M('ABSOLUTE', vv), 1.0, .45)
        lo = M('MULTIPLY_ADD', h, .34, .10); torn = S(fine, lo, M('ADD', lo, .42)); ends = M('MULTIPLY', S(h, 0.0, .16), S(h, 1.0, .35)); thin = M('DIVIDE', 1.0, M('MULTIPLY_ADD', h, 1.6, 1.0))      # it spreads, so it thins
        d = n('ShaderNodeCameraData').outputs['View Distance']; a = M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', core, rim), M('MULTIPLY', torn, ends)), M('MULTIPLY', thin, n.attr('thick')))
        lit = n.mix(S(h, .05, .6), (.40, .39, .46, 1), (.86, .64, .48, 1)); return M('MULTIPLY', a, n('ShaderNodeMapRange', {0: d, 1: 60.0, 2: 380.0, 3: .26, 4: .13}).outputs[0]), n('ShaderNodeEmission', {0: n.mix(.35, lit, glow(n)), 1: .85})
    ob = W.mesh('smoke', V0, FF, [W.mat('smoke', build)], True, attrs={'h': ('FLOAT', 'POINT', np.tile(np.repeat(u, c), N)), 'v': ('FLOAT', 'POINT', np.tile(v, N * m)), 'thick': ('FLOAT', 'POINT', np.repeat(thick, m * c)), 'uvw': ('FLOAT_VECTOR', 'POINT', uvw.astype('f4'))}); ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    def tick(fr): clock[0].outputs[0].default_value = float(fr['t']); ob.data.vertices.foreach_set('co', shape(fr['t'], fr['cam']['pos'])[0].astype('f4').ravel()); ob.data.update()
    W.tick.append(tick)
