"""Plain stand-ins for every part, to test the cameras and to stand in for parts that are not built yet."""
from kit import *
def terrain(W):
    x, y = np.arange(-345, 346, 1.5), np.arange(-275, 291, 1.5); X, Y = np.meshgrid(x, y); e = L.edge(X, Y); keep = (e > -1); z = L.height(X, Y); V, F = grid(x, y, z); k = keep.ravel(); F = F[k[F].all(1)]
    g = W.plain('grass', '6d7a45', .9); r = W.plain('rock', '6b625a', .9); W.mesh('top', V, F, [g], True); V2, F2 = grid(x, y, np.where(e > 0, L.underside(X, Y), z)); W.mesh('under', V2, F2[k[F2].all(1)][:, ::-1], [r], True)
    for i, (cx, cy, cz, a, b, dep, _) in enumerate(L.ISLETS):
        u, v = np.meshgrid(np.linspace(0, 1, 14), np.linspace(0, 2 * np.pi, 41)); top = np.c_[(cx + a * u * np.cos(v)).ravel(), (cy + b * u * np.sin(v)).ravel(), np.full(u.size, cz)]; bot = top.copy(); bot[:, 2] -= dep * (1 - u.ravel() ** 2) * (1 + .3 * L.fbm(top[:, 0] / 9, top[:, 1] / 9, 4)); n = 14; q = np.array([(j * n + c, j * n + c + 1, (j + 1) * n + c + 1, (j + 1) * n + c) for j in range(40) for c in range(13)]); W.mesh(f'islet{i}', top, q, [g]); W.mesh(f'islet{i}b', bot, q[:, ::-1], [r])
def water(W):
    x, y = np.arange(-160, 200, 1.0), np.arange(-275, 205, 1.0); X, Y = np.meshgrid(x, y); w = L.water_z(X, Y); k = ~np.isnan(w).ravel(); V, F = grid(x, y, np.nan_to_num(w)); W.mesh('top', V, F[k[F].all(1)], [W.plain('water', '2a4a50', .06)])
def castle(W):
    wh, rf, st, red = W.plain('white', 'e9e2d2'), W.plain('roof', '3b4048', .5), W.plain('stone', '8a8378', .9), W.plain('red', 'b5331f', .5); g = Geo(); cx, cy = L.C; z = 92
    g.add(*box(cx, cy, z, 34, 30, 11), 2); z += 11
    for w, h in ((28, 7), (24, 6.5), (19.5, 6), (15, 5.5), (10.5, 5)): g.add(*box(cx, cy, z, w, w * .86, h), 0); g.add(*box(cx, cy, z + h - 1, w + 5, w * .86 + 5, 1), 1); z += h
    tx, ty = L.TEMPLE; z = 63
    for w in (10, 9.3, 8.6, 7.9, 7.2): g.add(*box(tx, ty + 8, z, w * .7, w * .7, 7), 3); g.add(*box(tx, ty + 8, z + 5.6, w * 1.6, w * 1.6, 1.2), 1); z += 7.4
    g.add(*box(tx, ty + 8, z, .6, .6, 12), 1); g.add(*box(tx + 16, ty - 12, 62, 18, 12, 8), 3); g.add(*box(tx + 16, ty - 12, 70, 24, 17, 3), 1)
    ix, iy, iz = L.ISLETS[0][:3]; z = iz
    for w in (9, 8, 7): g.add(*box(ix, iy, z, w * .7, w * .7, 6), 3); g.add(*box(ix, iy, z + 4.8, w * 1.6, w * 1.6, 1), 1); z += 6.4
    def gate(x, y, z, yaw, h): 
        for V, F in (box(-h * .4, 0, 0, h * .09, h * .09, h), box(h * .4, 0, 0, h * .09, h * .09, h), box(0, 0, h, h * 1.25, h * .13, h * .1), box(0, 0, h * .78, h * .95, h * .08, h * .07)): g.add(turn(V, yaw, (x, y, z)), F, 3)
    gate(L.WATER_TORII[0], L.WATER_TORII[1], 6, math.radians(10), 15)
    for i in range(3):
        a, b = L.TORII_PATH[i], L.TORII_PATH[i + 1]; n = int(np.hypot(*(b - a)) / 2.2)
        for k in range(n): p = a + (b - a) * k / n; gate(p[0], p[1], float(L.height(*p)), math.atan2(b[1] - a[1], b[0] - a[0]) + math.pi / 2, 4.2)
    W.mesh('all', *g.get(), [wh, rf, st, red], mi=g.mi())
def town(W):
    H = L.houses(); g = Geo()
    for x, y, z, yaw, w, d, k in zip(*(H[q] for q in ('x', 'y', 'z', 'yaw', 'w', 'd', 'kind'))):
        h = 5.6 if k < 2 else 3.0; t = 2.6 if k < 2 else 4.2; V, F = box(0, 0, -2, d, w, h + 2); g.add(turn(V, yaw, (x, y, z)), F, 0 if k < 2 else 1); a, b = d / 2 + .9, w / 2 + (.2 if k < 2 else .8); V = [(-a, -b, h - .3), (a, -b, h - .3), (a, b, h - .3), (-a, b, h - .3), (0, -b, h + t), (0, b, h + t)]; g.add(turn(V, yaw, (x, y, z)), [(0, 3, 5, 4), (2, 1, 4, 5), (0, 4, 1), (3, 2, 5), (0, 1, 2, 3)], 2 if k < 2 else 3)
    W.mesh('houses', *g.get(), [W.plain('wood', '6b4a33'), W.plain('mud', 'a58a66'), W.plain('tile', '3d434b', .45), W.plain('thatch', '8d7647', .95)], mi=g.mi())
def trees(W):
    T = L.trees(); rg = np.random.default_rng(3); cols = ('f3b9cc', '2f4a2c', 'b8562a', '7d9a45', '56703a'); P = []
    for k, c in enumerate(cols):
        g = Geo(); g.add(*box(0, 0, 0, .5, .5, 4), 1)
        for _ in range(16): r = rg.uniform(1, 1.9); p = rg.normal(0, 1, 3) * (1.7, 1.7, .8) + (0, 0, 5.6 if k != 4 else 1); V, F = box(0, 0, -r / 2, r, r, r); g.add(turn(V, rg.uniform(0, 3), p) * (1, 1, 1) if k != 4 else turn(V, 0, p) * .45, F, 0)
        P.append(W.mesh(f'tree{k}', *g.get(), [W.plain(f'leaf{k}', c, .8), W.plain('bark', '3d2f28')], mi=g.mi(), proto=True))
    W.instances('all', P, np.c_[T['x'], T['y'], T['z']], T['s'], T['yaw'], T['kind']); hx, hy = L.HERO_TREE; W.instances('hero', P[:1], [(hx, hy, float(L.height(hx, hy)))], 2.2)
def people(W):
    S = L.street_points(180); V, F = box(0, 0, 0, .5, .4, 1.6); W.instances('all', [W.mesh('p', V, F, [W.plain('cloth', '37507a')], proto=True)], S[:, :3], 1.0, S[:, 3])
def boats(W):
    g = Geo()
    for x, y, a in ((44, -112, .3), (20, -100, 2), (75, -100, 1), (-40, -100, .2), (-60, -118, 2.6), (0, -75, 1.1)): V, F = box(0, 0, -.3, 7, 1.5, .9); g.add(turn(V, a, (x, y, 8)), F)
    for x, y, a, l in L.DOCKS: V, F = box(l / 2, 0, 0, l, 2, .25); g.add(turn(V, a, (x, y, 9.1)), F)
    W.mesh('all', *g.get(), [W.plain('wood', '6d5038')])
def sky(W):
    sc = bpy.context.scene; wd = sc.world = bpy.data.worlds.new('sky'); 
    if not wd.node_tree: wd.use_nodes = True
    wd.node_tree.nodes.clear(); n = NT(wd.node_tree); z = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]; n('ShaderNodeOutputWorld', {0: n('ShaderNodeBackground', {0: n.ramp(n.math('MULTIPLY_ADD', z, .5, .5), [(0, 'caa793'), (.5, 'f3c99a'), (.56, 'd9b3a5'), (.8, '6f86a8')]), 1: .8})})
    s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.data.energy, s.data.color, s.data.angle = 5, (1, .72, .45), math.radians(.6); import mathutils; s.rotation_euler = mathutils.Vector(SUN).to_track_quat('Z', 'Y').to_euler(); W.link(s)
    x = np.linspace(-6000, 6000, 220); X, Y = np.meshgrid(x, x); W.mesh('clouds', *grid(x, x, -190 + 34 * L.fbm(X / 420, Y / 420, 5, 5)), [W.plain('cloud', 'f2dccb', 1)], True)
