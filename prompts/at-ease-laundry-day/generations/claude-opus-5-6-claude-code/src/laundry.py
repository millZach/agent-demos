"""Ropes, pulleys and the laundry between the two guns.
  sim:   blender -b -P laundry.py -- sim <piece> <wind> <out.npz>     (processor only)
  build: laundry.build(state) puts everything into the scene"""
import math, os, sys
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Nodes, srgb, unit, V

X0, X1, ZL, SAG = -11.72, 11.72, 9.0, .35
LINEN, CREAM, GREY, BLUE, BROWN, OLIVE, STRIPE = (srgb(222, 219, 208), srgb(204, 194, 172), srgb(118, 120, 122), srgb(74, 86, 104), srgb(96, 80, 64), srgb(96, 98, 76), srgb(210, 206, 196))
# name: (line y, middle x, kind, width, height, colour)   from the Heron's muzzle to the Ox's platform
PIECES = {
    'sheet1': (+.6, -9.2, 'cloth', 2.2, 1.9, LINEN), 'sheet2': (-.6, -8.3, 'cloth', 2.0, 1.8, LINEN),
    'shirt1': (-.6, -6.1, 'shirt', 1.35, .78, CREAM), 'towel1': (+.6, -7.1, 'cloth', .7, 1.1, CREAM), 'towel2': (+.6, -6.2, 'cloth', .6, 1.0, GREY),
    'sheet3': (+.6, -4.4, 'cloth', 2.3, 2.0, LINEN), 'trousers1': (-.6, -4.7, 'trousers', .5, 1.05, BROWN), 'trousers2': (-.6, -3.9, 'trousers', .46, 1.0, BLUE),
    'apron': (-.6, -3.0, 'cloth', .7, .85, OLIVE), 'sheet4': (+.6, -1.5, 'cloth', 2.2, 1.9, LINEN), 'pillow1': (-.6, -2.1, 'cloth', .55, .8, LINEN), 'pillow2': (-.6, -1.4, 'cloth', .55, .8, LINEN),
    'shirt2': (-.6, -.2, 'shirt', 1.3, .75, LINEN), 'shirt3': (-.6, 1.15, 'shirt', .85, .5, BLUE), 'small1': (+.6, .3, 'cloth', .5, .55, CREAM), 'small2': (+.6, .95, 'cloth', .45, .5, GREY),
    'sheet5': (+.6, 2.7, 'cloth', 2.2, 1.9, LINEN), 'sheet6': (-.6, 4.1, 'cloth', 2.2, 1.9, LINEN), 'shirt4': (-.6, 6.0, 'shirt', 1.3, .78, OLIVE), 'trousers3': (+.6, 4.5, 'trousers', .5, 1.05, GREY),
    'blanket': (+.6, 6.2, 'cloth', 1.9, 1.5, CREAM), 'sheet7': (-.6, 8.2, 'cloth', 2.2, 1.9, LINEN), 'towel3': (+.6, 7.9, 'cloth', .6, 1.0, LINEN), 'shirt5': (+.6, 9.1, 'shirt', 1.3, .75, CREAM),
}
SOCK_X = 2.05                               # between shirt3 and sheet6, on the y = -0.6 line


def line(x, y=-.6, tight=0.):
    """Height of the rope at x. tight 0..1 (1 = guns raised, rope stretched)."""
    u = (np.asarray(x, float) - X0) / (X1 - X0)
    return ZL - SAG * (1 - .85 * tight) * 4 * u * (1 - u)


def outline(kind, w, h):
    if kind == 'cloth':
        return np.array([(-w / 2, 0), (-w / 2, -h), (w / 2, -h), (w / 2, 0)]), [(-w / 2, 0), (w / 2, 0)] + ([(0, 0)] if w > 1.2 else [])
    if kind == 'shirt':                      # hung by the hem, sleeves down
        b = w * .215
        q = [(b * 1.04, 0), (b * .98, -h * .30), (b * .97, -h * .66), (b * 1.22, -h * .74), (b * 1.62, -h * 1.38), (b * 1.20, -h * 1.46),
             (b * .97, -h * 1.02), (b * .84, -h * .99), (b * .38, -h * 1.05), (b * .30, -h * 1.045), (0, -h * 1.02)]
        q = q + [(-x, z) for x, z in q[-2::-1]]
        return np.array(q[::-1]), [(-b * 1.04, 0), (b * 1.04, 0)]
    b = w / 2                                # trousers, hung by the waist
    q = [(b, 0), (b * 1.08, -h * .28), (b * 1.0, -h), (b * .24, -h), (.012, -h * .36)]
    q = q + [(-x, z) for x, z in q[::-1]]
    return np.array(q[::-1]), [(-b, 0), (b, 0), (0, 0)]


def flat(kind, w, h, d):
    """Triangulated piece: 2D points (n, 2), triangles, edge distance. Points on the outline are kept."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    Q, pins = outline(kind, w, h)
    n = len(Q)
    B = []
    for i in range(n):
        a, b = Q[i], Q[(i + 1) % n]
        k = max(1, int(round(np.linalg.norm(b - a) / d)))
        B += [a + (b - a) * j / k for j in range(k)]
    B = np.array(B)
    lo, hi = Q.min(0), Q.max(0)
    ys = np.arange(lo[1], hi[1], d * .87)
    I = np.array([(x + (d / 2 if k % 2 else 0), y) for k, y in enumerate(ys) for x in np.arange(lo[0], hi[0], d)])

    def dist(P):
        best = np.full(len(P), 9.)
        for i in range(n):
            a, b = Q[i], Q[(i + 1) % n]
            t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
            best = np.minimum(best, np.linalg.norm(P - a - t[:, None] * (b - a), axis=1))
        return best

    def inside(P):
        c = np.zeros(len(P), bool)
        for i in range(n):
            (x0, y0), (x1, y1) = Q[i], Q[(i + 1) % n]
            if y0 != y1:
                c ^= ((y0 > P[:, 1]) != (y1 > P[:, 1])) & (P[:, 0] < (x1 - x0) * (P[:, 1] - y0) / (y1 - y0) + x0)
        return c
    I = I[inside(I) & (dist(I) > d * .55)]
    P = np.concatenate([B, I])
    r = delaunay_2d_cdt([Vector(p) for p in P], [], [list(range(len(B)))], 1, 1e-7)
    assert len(r[0]) == len(P)
    T = np.array(r[2])
    p, q = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]
    a = p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]
    T = T[np.abs(a) > d * d * .02]
    a = a[np.abs(a) > d * d * .02]
    T[a < 0] = T[a < 0][:, ::-1]
    return P, T, dist(P), len(B), pins


def piece(name, d=None):
    """World rest points, triangles, uv, edge distance, pinned vertices."""
    y, x, kind, w, h, _ = PIECES[name]
    d = d or (.034 if kind == 'cloth' and w > 1.2 else .024)
    P, T, e, nb, pins = flat(kind, w, h, d)
    n = len(P)
    if kind == 'cloth':
        X = np.stack([P[:, 0] + x, np.full(n, y), P[:, 1] + line(P[:, 0] + x)], 1)
        F, uv, edge = T, P, e
        pin = [int(np.argmin(np.linalg.norm(P - q, axis=1))) for q in pins]
        top = np.where(P[:, 1] > -1e-6)[0]
    else:                                    # front and back, joined along the outline
        gap = .012 + .02 * np.clip(e / .08, 0, 1)
        A = np.stack([P[:, 0] + x, y - gap, P[:, 1] + line(P[:, 0] + x)], 1)
        inner = np.arange(nb, n)
        Bk = A[inner].copy()
        Bk[:, 1] = y + gap[inner]
        A[:nb, 1] = y
        X = np.concatenate([A, Bk])
        m = np.concatenate([np.arange(nb), np.arange(n, n + len(inner))])
        F = np.concatenate([T, m[T][:, ::-1]])
        uv, edge = np.concatenate([P, P[inner]]), np.concatenate([e, e[inner]])
        pin = [int(np.argmin(np.linalg.norm(P - q, axis=1))) for q in pins]
        top = np.where(uv[:, 1] > -1e-6)[0]
    near = [i for i in top if min(abs(uv[i, 0] - uv[p, 0]) for p in pin) < .014]
    return X, F, uv, edge, sorted(set(pin + near)), pin


SLACK = {'cloth': .94, 'shirt': .86, 'trousers': .84}


def start(name, X, uv, pin):
    """Pinned points pulled together, the cloth between them bulges a little: that gives real folds."""
    y, x, kind = PIECES[name][:3]
    k = SLACK[kind]
    rng = np.random.default_rng(sum(map(ord, name)))
    Y = X.copy()
    Y[:, 0] = x + (X[:, 0] - x) * k
    Y[:, 2] += line(Y[:, 0]) - line(X[:, 0])
    px = np.sort(np.unique(np.round(uv[pin, 0], 4)))
    d = np.min(np.abs(uv[:, None, 0] - px[None]), axis=1)
    side = np.where((np.searchsorted(px, uv[:, 0]) % 2) == 0, 1., -.6)
    Y[:, 1] += side * np.minimum(d, .3) * math.sqrt(1 - k * k) * .55 + rng.normal(0, .001, len(X))
    return Y


def sim(name, wind, out, frames=150, fps=60):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = fps
    X, F, uv, e, pinned, pin = piece(name)
    S0 = start(name, X, uv, pin)
    me = bpy.data.meshes.new(name)
    me.from_pydata(S0.tolist(), [], F.tolist())
    me.update()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    g = ob.vertex_groups.new(name='pin')
    g.add([int(i) for i in pinned], 1., 'REPLACE')
    kind, w = PIECES[name][2], PIECES[name][3]
    ob.shape_key_add(name='Basis')
    flatkey = ob.shape_key_add(name='flat')
    flatkey.data.foreach_set('co', X.astype('f').ravel())
    flatkey.value = 0.
    c = ob.modifiers.new('c', 'CLOTH')
    s = c.settings
    s.rest_shape_key = flatkey
    area = .5 * np.linalg.norm(np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]), axis=1).sum()
    s.mass = float(max(.0002, (.17 if kind == 'cloth' else .24) * area / len(X)))
    s.quality, s.time_scale = 10, 1.
    s.tension_stiffness, s.compression_stiffness = 20, 12
    s.shear_stiffness, s.bending_stiffness = 3, (.012 if kind == 'cloth' else .06)
    s.tension_damping = s.compression_damping = 2
    s.shear_damping, s.bending_damping = 2, .3
    s.air_damping = .6
    s.vertex_group_mass = 'pin'
    cs = c.collision_settings
    cs.use_self_collision, cs.self_distance_min, cs.collision_quality = True, .006, 3
    c.point_cache.frame_start, c.point_cache.frame_end = 1, frames
    seed = sum(map(ord, name))
    power, rough = {'breeze': (60., 30.), 'strong': (110., 170.), 'gust': (420., 160.), 'calm': (4., 3.)}[wind] if wind in ('breeze', 'strong', 'gust', 'calm') else [float(q) for q in wind.split('_')]
    for kind_, st, nz, sz in (('WIND', power, .8, 0), ('TURBULENCE', rough, .6, 1.1), ('TURBULENCE', rough * .6, .5, .4)):
        bpy.ops.object.effector_add(type=kind_, location=(0, 12, ZL), rotation=(math.radians(90), 0, math.radians(-12)))
        f = bpy.context.object.field
        f.strength, f.noise, f.seed = st, nz, seed % 90 + 1
        if sz:
            f.size, f.flow = sz, 0.
    keep = []
    for f in range(1, frames + 1):
        sc.frame_set(f)
        if f >= frames - 30 and (f - frames) % 6 == 0:
            m = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            q = np.empty(len(m.vertices) * 3, 'f')
            m.vertices.foreach_get('co', q)
            keep.append(q.reshape(-1, 3))
    np.savez_compressed(out, P=np.array(keep))
    d = keep[-1] - X
    print('SIM', name, wind, 'points', len(X), 'moved to y', d[:, 1].min().round(2), d[:, 1].max().round(2), 'z', d[:, 2].max().round(2), 'nan', np.isnan(d).any())


# ---- looks ----------------------------------------------------------------------------------
def linen(name, color, wet=0., stripes=False):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    uvn = N.new('ShaderNodeAttribute', attribute_name='uvm')
    uv = uvn.outputs['Vector']
    x, y, _ = N.xyz(uv)
    edge = N.new('ShaderNodeAttribute', attribute_name='edge').outputs['Fac']
    wn = N.new('ShaderNodeValue'); wn.name = wn.label = 'wet'; wn.outputs[0].default_value = wet
    wv = wn.outputs[0]
    warp = N.math('SINE', N.math('MULTIPLY', x, 2 * math.pi / .0011))
    weft = N.math('SINE', N.math('MULTIPLY', y, 2 * math.pi / .0011))
    slub = N.noise(uv, 260., 4, .6, stretch=(1., .06, 1.))
    slub2 = N.noise(uv, 260., 4, .6, stretch=(.06, 1., 1.))
    crease = N.noise(uv, 9., 7, .62)
    old = N.noise(uv, 1.6, 6, .6)
    c = N.mix(N.math('MULTIPLY', N.step(old, .4, .75), .35), color, tuple(k * f for k, f in zip(color[:3], (.86, .82, .70))) + (1,))
    c = N.mix(N.math('MULTIPLY', N.math('ADD', slub, slub2), .13), c, tuple(k * .7 for k in color[:3]) + (1,))
    hem = N.math('MULTIPLY', N.step(edge, .030, .026), .22)
    seam = N.math('MULTIPLY', N.math('MULTIPLY', N.step(edge, .0235, .0245), N.step(edge, .0275, .0265)), .4)
    c = N.mix(N.math('ADD', hem, seam), c, tuple(k * .72 for k in color[:3]) + (1,))
    c = N.mix(N.math('MULTIPLY', wv, .55), c, tuple(k * .42 for k in color[:3]) + (1,))
    h = N.math('ADD', N.math('MULTIPLY', warp, weft), N.math('ADD', N.math('MULTIPLY', slub, 2.), N.math('MULTIPLY', slub2, 2.)))
    wob = N.noise(uv, 5., 3, .5)
    r1 = N.math('ABSOLUTE', N.math('SUBTRACT', N.noise(uv, 5.5, 3, .45, stretch=(1., .45, 1.)), .5))
    r2 = N.math('ABSOLUTE', N.math('SUBTRACT', N.noise(uv, 13., 3, .5, stretch=(1., .6, 1.)), .5))
    ridge = N.math('ADD', N.step(r1, .045, 0.), N.math('MULTIPLY', N.step(r2, .06, 0.), .45))
    ridge = N.math('MULTIPLY', ridge, N.step(wob, .38, .62))
    n = N.bump(ridge, .0016, .55)
    n = N.bump(crease, .0009, .4, n)
    n = N.bump(h, .00012, .5, n)
    n = N.bump(N.math('ADD', hem, seam), .002, .6, n)
    b = N.bsdf(c, N.math('MULTIPLY_ADD', wv, -.3, .86), 0., n, Specular_IOR_Level=N.math('MULTIPLY_ADD', wv, .3, .2), Sheen_Weight=.08)
    t = N.new('ShaderNodeBsdfTranslucent')
    N.put(t.inputs[0], c)
    N.put(t.inputs[1], n)
    mx = N.new('ShaderNodeMixShader')
    N.put(mx.inputs[0], N.math('SUBTRACT', N.math('MULTIPLY_ADD', wv, .12, .40), N.math('MULTIPLY', hem, .8)))
    N.t.links.new(b.outputs[0], mx.inputs[1])
    N.t.links.new(t.outputs[0], mx.inputs[2])
    N.out(mx)
    return m


def smooth(P, F, keep, n=6):
    """A few Taubin rounds: removes triangle-sized lumps, keeps folds and size."""
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    c = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0, return_counts=True)[1]
    rim = np.zeros(len(P), bool)
    rim[E[c == 1].ravel()] = True
    fr = E[:, 0], E[:, 1]
    P = np.array(P, float)
    fix = np.zeros(len(P), bool); fix[keep] = True
    for k in range(2 * n):
        S, W = np.zeros_like(P), np.zeros(len(P))
        for a, b in (fr, fr[::-1]):
            ok = ~rim[a] | (rim[a] & rim[b])
            np.add.at(S, a[ok], P[b[ok]]); np.add.at(W, a[ok], 1)
        d = S / np.maximum(W, 1)[:, None] - P
        d[fix | (W == 0)] = 0
        P += d * (.55 if k % 2 == 0 else -.57)
    return P


def show(name, P, wet=0., col=None):
    X, F, uv, e, pinned, pin = piece(name)
    P = smooth(P, F, pinned)
    me = bpy.data.meshes.new('l_' + name)
    me.from_pydata(np.asarray(P, float).tolist(), [], F.tolist())
    me.polygons.foreach_set('use_smooth', [True] * len(F))
    a = me.attributes.new('uvm', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.concatenate([uv, np.zeros((len(uv), 1))], 1).astype('f').ravel())
    a = me.attributes.new('edge', 'FLOAT', 'POINT')
    a.data.foreach_set('value', e.astype('f'))
    c = PIECES[name][5]
    me.materials.append(linen('linen_%02x%02x%02x' % tuple(int(round(k * 255)) for k in c[:3]), c, wet))
    ob = bpy.data.objects.new('l_' + name, me)
    (col or bpy.context.scene.collection).objects.link(ob)
    s = ob.modifiers.new('sub', 'SUBSURF')
    s.levels = s.render_levels = 1
    return ob, [np.asarray(P)[i] for i in pin]


def rope(name, pts, r=.0042, pitch=.038, col=None, mat=None):
    """Three-strand hemp rope along the points."""
    import sock
    Q = np.asarray(pts, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    t = np.arange(0, s[-1], pitch / 9)
    Q = np.stack([np.interp(t, s, Q[:, k]) for k in range(3)], 1)
    return sock.curves(name, sock.plies([Q], r * .58, pitch), r * .56, mat or hemp(), col or bpy.context.scene.collection)


def hemp():
    m = bpy.data.materials.get('hemp')
    if m:
        return m
    m = bpy.data.materials.new('hemp')
    N = Nodes(m)
    n = N.noise(N.new('ShaderNodeTexCoord').outputs['Object'], 240., 4, .7)
    N.out(N.bsdf(N.mix(N.step(n, .3, .7), srgb(98, 86, 68), srgb(158, 144, 118)), .9, 0., None, Sheen_Weight=.2))
    return m


def hang_all(folder, wind, K, tight=0., names=None, wet=0.):
    """The simulated pieces on their lines, each with its pins."""
    import sock
    for n in names or PIECES:
        P = np.load(os.path.join(folder, f'{n}_{wind}.npz'))['P'][-1] + np.array([0, -.155, 0])
        P[:, 2] += line(P[:, 0], tight=tight) - line(P[:, 0])
        ob, pins = show(n, P, wet)
        for q in pins:
            r = sock.clothespin(K, f'pin_{n}_{q[0]:.2f}', .6, (q[0], q[1], q[2] - .012))
            r.rotation_euler = (0, 0, math.pi / 2)


def pulley(K, x, y, s):
    """Iron wheel lying flat, bracket towards the muzzle (s = +1: muzzle on the +x side)."""
    p = K.part(f'pulley_{x:.0f}_{y:.1f}')
    c = V(x, y, ZL)
    p.lathe(c - V(0, 0, .022), (0, 0, 1), [(0, .03), (0, .168), (0, .168), (.008, .175), (.008, .175), (.014, .150), (.030, .150), (.036, .175), (.036, .175), (.044, .168), (.044, .168), (.044, .03)], 40, 'steel')
    p.cyl(c - V(0, 0, .075), c + V(0, 0, .075), .018, 16, .004, 'steel')
    for z in (-.052, .052):
        p.box(c + V(s * .15, 0, z), (.36, .06, .012), None, .003, 'steel')
    p.box(c + V(s * .32, 0, 0), (.03, .10, .16), None, .004, 'steel')
    p.bolt(c + V(0, 0, .058), (0, 0, 1), .016)
    p.bolt(c - V(0, 0, .058), (0, 0, -1), .016)
    return p.done()


def ropes(tight=0., col=None):
    """Each line is a loop: it runs around the wheels, the return side hangs 0.3 m behind."""
    out = []
    for y in (-.6, .6):
        x = np.linspace(X0, X1, 240)
        a = np.stack([x, np.full_like(x, y - .155), line(x, tight=tight)], 1)
        b = np.stack([x, np.full_like(x, y + .155), line(x, tight=tight) + .03 * np.sin((x - X0) / (X1 - X0) * math.pi)], 1)
        out.append(rope(f'rope_{y:+.1f}', np.concatenate([a, b[::-1], a[:1]]), col=col))
    return out


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'sim':
        for n in a[1].split(','):
            sim(n, a[2], os.path.join(a[3], f'{n}_{a[2]}.npz'))
    if a[0] == 'look':
        import sock
        sc = kit.fresh()
        K = kit.Kit(2, 'L')
        for n in PIECES:
            f = os.path.join(a[1], f'{n}_{a[2]}.npz')
            if os.path.exists(f):
                P = np.load(f)['P'][-1]
                P = P + np.array([0, -.155, 0])
                ob, pins = show(n, P)
                for q in pins:
                    r = sock.clothespin(K, f'pin_{n}_{q[0]:.2f}', .5, (q[0], q[1], q[2] - .012))
                    r.rotation_euler = (0, 0, math.pi / 2)
        ropes()
        for s, x in ((-1, X0), (1, X1)):
            for y in (-.6, .6):
                pulley(K, x, y, s)
        kit.daylight(sc, 18, 60)
        for v in a[4:]:
            kit.shoot(f'{a[3]}_{v}.png', *{'wide': ((1, -17, 9.4), (0, 0, 8.2), 28, (1600, 800), 64), 'near': ((4.4, -4.6, 8.7), (1.6, 0, 8.3), 32, (1600, 900), 64),
                                          'back': ((-3.2, -3.4, 8.2), (-1.2, .4, 8.1), 40, (1600, 900), 64)}[v])
