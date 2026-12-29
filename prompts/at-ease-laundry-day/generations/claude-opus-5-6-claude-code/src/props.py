"""Small things of the story: mint in its clay pot, basket of clothespins, rain streaks, water drops.
All in world metres. mint(at), basket(at), rain(cam, target, n), drops(objects, centre, radius, n)."""
import math, os, sys
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Nodes, srgb, V, unit


def coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def mesh(name, P, F, mat, col, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(P, float).tolist(), [], [tuple(int(i) for i in f) for f in F])
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    me.materials.append(mat)
    kit.bake_rest(me)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def mat(name, make):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        make(Nodes(m))
    return m


# ---- mint ------------------------------------------------------------------------------------
def _leaf(N):
    P = N.attr('rest')
    uv = N.new('ShaderNodeAttribute', attribute_name='leaf').outputs['Vector']
    x, y, r = N.xyz(uv)
    side = N.math('ABSOLUTE', y)
    vein = N.math('ABSOLUTE', N.math('SINE', N.math('MULTIPLY', N.math('SUBTRACT', x, N.math('MULTIPLY', side, .9)), 26.)))
    v = N.math('ADD', N.step(vein, .22, 0.), N.step(side, .05, .0))
    c = N.mix(N.math('ADD', N.math('MULTIPLY', r, .6), N.math('MULTIPLY', N.noise(P, 300., 3), .4)), srgb(52, 92, 34), srgb(108, 146, 62))
    c = N.mix(N.math('MULTIPLY', v, .35, clamp=True), c, srgb(140, 170, 96))
    b = N.bsdf(c, .5, 0., N.bump(N.math('ADD', N.math('MULTIPLY', v, -1.), N.math('MULTIPLY', N.noise(P, 700., 3), .5)), .0006, .8), Specular_IOR_Level=.35)
    t = N.new('ShaderNodeBsdfTranslucent')
    N.put(t.inputs[0], c)
    mx = N.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = .35
    N.t.links.new(b.outputs[0], mx.inputs[1]); N.t.links.new(t.outputs[0], mx.inputs[2])
    N.out(mx)


def mint(at, scale=1., seed=4):
    rng = np.random.default_rng(seed)
    at = V(at)
    col = coll('PROPS')
    clay = mat('claypot', lambda N: N.out(N.bsdf(N.mix(N.step(N.noise(N.attr('rest'), 14., 6), .35, .7), srgb(126, 86, 62), srgb(170, 150, 128)), .9, 0., N.bump(N.noise(N.attr('rest'), 90., 5), .001, .6))))
    prof = [(0, 0), (.080, 0), (.084, .004), (.108, .150), (.120, .152), (.123, .158), (.123, .190), (.118, .194), (.108, .192), (.104, .165), (0, .160)]
    n = 48
    P = [(r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), z) for r, z in prof for j in range(n)]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
    mesh('mint_pot', np.array(P) * scale + at, F, clay, col)
    soil = mat('potsoil', lambda N: N.out(N.bsdf(srgb(44, 34, 26), .95, 0., N.bump(N.noise(N.attr('rest'), 120., 5), .004, 1.))))
    mesh('mint_soil', np.array([(.106 * math.cos(2 * math.pi * j / n), .106 * math.sin(2 * math.pi * j / n), .168) for j in range(n)] + [(0, 0, .176)]) * scale + at, [(j, (j + 1) % n, n) for j in range(n)], soil, col)
    stem = mat('mintstem', lambda N: N.out(N.bsdf(srgb(92, 98, 58), .6, 0.)))
    SP, SF, LP, LF, LA = [], [], [], [], []
    for s in range(26):
        a, r0 = rng.random() * 6.283, .085 * math.sqrt(rng.random())
        p = np.array([r0 * math.cos(a), r0 * math.sin(a), .165])
        d = unit(np.array([math.cos(a) * (.15 + r0 * 4.5), math.sin(a) * (.15 + r0 * 4.5), 1.]))
        L = rng.uniform(.16, .30)
        k = 9
        Q = [p]
        for i in range(k):
            d = unit(d + rng.normal(0, .05, 3) + np.array([0, 0, .03]))
            Q.append(Q[-1] + d * L / k)
        Q = np.array(Q)
        m0 = len(SP)
        for i, q in enumerate(Q):
            rr = .0021 * (1 - .5 * i / k)
            SP += [(q[0] + rr * math.cos(b), q[1] + rr * math.sin(b), q[2]) for b in np.arange(4) * math.pi / 2]
            if i:
                SF += [(m0 + (i - 1) * 4 + j, m0 + (i - 1) * 4 + (j + 1) % 4, m0 + i * 4 + (j + 1) % 4, m0 + i * 4 + j) for j in range(4)]
        turn = rng.random() * 6.28
        for i in range(2, k + 1):
            f = i / k
            size = .046 * (1 - .62 * f ** 2) * rng.uniform(.8, 1.15)
            for h in (0, math.pi):
                b = turn + (i % 2) * math.pi / 2 + h
                t = np.gradient(Q, axis=0)[i]; t = unit(t)
                o = unit(np.cross(np.cross(t, [math.cos(b), math.sin(b), .01]), t))
                rise = .35 + .9 * f ** 2
                ax = unit(o + t * rise * .6)
                w = unit(np.cross(t, ax)); up = np.cross(ax, w)
                m0 = len(LP)
                nu, nv, rr = 9, 5, rng.random()
                for u in range(nu):
                    x = u / (nu - 1)
                    half = .30 * (math.sin(math.pi * min(1, x * .97 + .03)) ** .8) * (1 - .35 * x) * (1 + .05 * (u % 2))
                    for v in range(nv):
                        y = (v / (nv - 1) - .5) * 2
                        LP.append(Q[i] + ax * size * (x + .06) + w * size * half * y + up * size * (.10 * abs(y) - .28 * x * x + .02 * math.sin(x * 19) * abs(y)))
                        LA.append((x, y * half * 3, rr))
                for u in range(nu - 1):
                    for v in range(nv - 1):
                        LF.append((m0 + u * nv + v, m0 + (u + 1) * nv + v, m0 + (u + 1) * nv + v + 1, m0 + u * nv + v + 1))
    mesh('mint_stems', np.array(SP) * scale + at, SF, stem, col)
    ob = mesh('mint_leaves', np.array(LP) * scale + at, LF, mat('mintleaf', _leaf), col)
    a = ob.data.attributes.new('leaf', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.array(LA, 'f').ravel())


# ---- basket ----------------------------------------------------------------------------------
def wicker():
    def f(N):
        g = N.new('ShaderNodeAttribute', attribute_name='rnd').outputs['Fac']
        n = N.noise(N.new('ShaderNodeTexCoord').outputs['Object'], 160., 4, .7)
        N.out(N.bsdf(N.mix(N.math('ADD', N.math('MULTIPLY', g, .5), N.math('MULTIPLY', n, .5)), srgb(74, 58, 42), srgb(156, 134, 102)), .7, 0.))
    return mat('wicker', f)


def basket(at, seed=2, pins=34):
    """Hangs below the hook 'at'. Woven willow, 26 cm wide, wooden pins inside."""
    import sock
    rng = np.random.default_rng(seed)
    at, col = V(at), coll('PROPS')
    H, n = .15, 22
    base = at - V(0, 0, .36)
    R = lambda z: .098 + .032 * (z / H) ** .7
    C, rad = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        z = np.linspace(0, H + .012, 12)
        C.append(np.stack([R(np.minimum(z, H)) * math.cos(a), R(np.minimum(z, H)) * math.sin(a), z], 1)); rad.append(np.full(12, .0022))
    rows = 26
    for r in range(rows):
        a = np.linspace(0, 2 * math.pi, 180, endpoint=True)
        z = (r + .5) / rows * H
        q = (R(z) + .0030 * np.sin(a * n / 2 + (r % 2) * math.pi))
        C.append(np.stack([q * np.cos(a + r), q * np.sin(a + r), np.full(180, z) + .0006 * np.sin(a * 5 + r)], 1)); rad.append(np.full(180, .0027))
    for s, z0 in ((1, H + .006), (-1, H + .010)):               # twisted rim
        a = np.linspace(0, 2 * math.pi, 260)
        for ph in (0, 2.09, 4.19):
            C.append(np.stack([(R(H) + .004 * np.cos(a * 17 * s + ph)) * np.cos(a), (R(H) + .004 * np.cos(a * 17 * s + ph)) * np.sin(a), z0 + .004 * np.sin(a * 17 * s + ph)], 1)); rad.append(np.full(260, .0026))
    t = np.linspace(0, math.pi, 60)                             # handle, wound
    for ph in (0, 2.09, 4.19):
        w = .0042
        x, z = (R(H) - .002) * np.cos(t), H + (.36 - H) * np.sin(t)
        C.append(np.stack([x + w * np.cos(t * 26 + ph) * np.cos(t), w * np.sin(t * 26 + ph), z + w * np.cos(t * 26 + ph) * np.sin(t)], 1)); rad.append(np.full(60, .0036))
    a = np.linspace(0, 1, 40)
    for r in np.linspace(.01, .096, 14):
        C.append(np.stack([r * np.cos(a * 6.283), r * np.sin(a * 6.283), np.full(40, .003)], 1)); rad.append(np.full(40, .0034))
    sock.curves('basket', [c + base for c in C], rad, wicker(), col)
    K = kit.Kit(9, 'BP')
    for i in range(pins):
        a, r = rng.random() * 6.283, .040 * math.sqrt(rng.random())
        p = sock.clothespin(K, f'bpin{i}', 0., base + V(-r * math.cos(a), -r * math.sin(a), .02 + .115 * i / pins))
        p.rotation_euler = (rng.uniform(1.1, 1.75), rng.uniform(-.4, .4), a - math.pi / 2 + rng.uniform(-.5, .5))


# ---- rain ------------------------------------------------------------------------------------
def water():
    m = bpy.data.materials.get('water')
    if m:
        return m
    m = bpy.data.materials.new('water')
    N = Nodes(m)
    g = N.new('ShaderNodeBsdfGlass')
    g.inputs['IOR'].default_value, g.inputs['Roughness'].default_value = 1.33, 0.
    t = N.new('ShaderNodeBsdfTransparent')
    lp = N.new('ShaderNodeLightPath')
    mx = N.new('ShaderNodeMixShader')                           # light passes through to what lies below
    N.put(mx.inputs[0], lp.outputs['Is Shadow Ray'])
    N.t.links.new(g.outputs[0], mx.inputs[1]); N.t.links.new(t.outputs[0], mx.inputs[2])
    N.out(mx)
    return m


RAINALPHA = .6


def rainmat():
    def f(N):
        t, d = N.new('ShaderNodeBsdfTransparent'), N.new('ShaderNodeBsdfTranslucent')
        d.inputs[0].default_value = (.82, .88, .95, 1)
        g = N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .25
        a = N.new('ShaderNodeMixShader'); a.inputs[0].default_value = .5
        N.t.links.new(d.outputs[0], a.inputs[1]); N.t.links.new(g.outputs[0], a.inputs[2])
        i = N.new('ShaderNodeHairInfo')
        along = i.outputs['Intercept']
        fade = N.math('SINE', N.math('MULTIPLY', along, math.pi))
        m = N.new('ShaderNodeMixShader')
        N.put(m.inputs[0], N.math('MULTIPLY', N.math('MULTIPLY', fade, N.math('MULTIPLY_ADD', i.outputs['Random'], .5, .5)), RAINALPHA))
        N.t.links.new(t.outputs[0], m.inputs[1]); N.t.links.new(a.outputs[0], m.inputs[2])
        N.out(m)
    return mat('rainstreak', f)


def rain(cam, target, lens, n=26000, far=30., near=.5, shutter=1 / 110, wind=(1.2, -3.2), seed=8, keep_out=()):
    """Streaks as a camera with an open shutter sees them. Even in space, so far ones are many and tiny."""
    import sock
    rng = np.random.default_rng(seed)
    cam, target = V(cam), V(target)
    f = unit(target - cam); r = unit(np.cross(f, [0, 0, 1.])); u = np.cross(r, f)
    d = far * rng.random(n) ** (1 / 3)
    d = d[d > near]; m = len(d)
    hx, hy = 18 / lens * 1.12, 18 / lens * 9 / 16 * 1.2
    P = cam + d[:, None] * (f + r * (rng.uniform(-hx, hx, m))[:, None] + u * (rng.uniform(-hy, hy, m))[:, None])
    size = np.clip(rng.gamma(4., .0003, m), .0005, .0030)       # drop diameter
    speed = 9.6 - 10.3 * np.exp(-600 * size)
    vel = np.stack([np.full(m, wind[0]), np.full(m, wind[1]), -speed], 1) + rng.normal(0, .25, (m, 3))
    ok = np.ones(m, bool)
    for c, rr in keep_out:
        ok &= np.linalg.norm(P - V(c), axis=1) > rr
    P, vel, size, d = P[ok], vel[ok], size[ok], d[ok]
    e = vel * shutter * .5
    rows = np.stack([P - e, P, P + e], 1)
    w = np.maximum(size * .5, d * 18 / lens / 1280 * .42)       # never thinner than a fifth of a picture point
    return sock.curves('rain', list(rows), [np.full(3, k) for k in w], rainmat(), coll('RAIN'))


def drops(obs, centre, radius, n=2500, seed=5, eye=None, size=(.0008, .0035), under=60, lift=0., name='drops', keep=None):
    """Water beads on the surfaces of 'obs' within 'radius' of 'centre'; larger ones hang from the undersides."""
    rng = np.random.default_rng(seed)
    dg = bpy.context.evaluated_depsgraph_get()
    c = V(centre)
    A, Nn, Ar = [], [], []
    for o in obs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        if me is None or not len(me.vertices):
            continue
        q = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', q)
        M = np.array(e.matrix_world)
        q = q.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        me.calc_loop_triangles()
        t = np.empty(len(me.loop_triangles) * 3, 'i'); me.loop_triangles.foreach_get('vertices', t)
        T = q[t.reshape(-1, 3)]
        lo, hi = T.min(1), T.max(1)
        T = T[((lo < c + radius) & (hi > c - radius)).all(1)]
        x = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        a = np.linalg.norm(x, axis=1)
        T, x, a = T[a > 1e-12], x[a > 1e-12], a[a > 1e-12]
        A.append(T); Nn.append(x / a[:, None]); Ar.append(a / 2)
        e.to_mesh_clear()
    T, Nn, Ar = np.concatenate(A), np.concatenate(Nn), np.concatenate(Ar)
    k = rng.choice(len(T), n * 6, p=Ar / Ar.sum())
    b = np.sort(rng.random((len(k), 2)), 1)
    P = T[k, 0] * b[:, :1] + T[k, 1] * (b[:, 1:] - b[:, :1]) + T[k, 2] * (1 - b[:, 1:])
    N_ = Nn[k]
    if eye is not None:                                          # normals of loose plates may point inwards: only what faces the camera counts
        see = ((V(eye) - P) * N_).sum(1) > 0
        P, N_ = P[see], N_[see]
    ok = np.linalg.norm(P - c, axis=1) < radius
    if keep is not None:
        ok &= keep(P)
    P, N_ = P[ok][:n], N_[ok][:n]
    s = size[0] + (size[1] - size[0]) * rng.random(len(P)) ** 3.2
    # one bead: low dome; on steep faces it sags a little
    nu, nv = 14, 7
    VP, VF = [], []
    for p, m, r in zip(P, N_, s):
        x = unit(np.cross(m, [0, 0, 1.])) if abs(m[2]) < .98 else np.array([1., 0, 0])
        y = np.cross(m, x)
        down = y if y[2] < 0 else -y
        steep = math.sqrt(max(0, 1 - m[2] ** 2))
        i0 = len(VP)
        ob = rng.uniform(.85, 1.2)
        for j in range(nv):
            a = j / (nv - 1) * math.pi / 2
            for i in range(nu):
                b_ = 2 * math.pi * i / nu
                rr = r * math.cos(a) * (1 + .12 * math.sin(3 * b_ + r * 9e4))
                q = x * rr * math.cos(b_) * ob + y * rr * math.sin(b_) + m * r * .62 * math.sin(a) + down * steep * r * .35 * math.sin(a) ** 2
                VP.append(p + q + m * lift)
        for j in range(nv - 1):
            for i in range(nu):
                VF.append((i0 + j * nu + i, i0 + j * nu + (i + 1) % nu, i0 + (j + 1) * nu + (i + 1) % nu, i0 + (j + 1) * nu + i))
    return mesh(name, VP, VF, water(), coll('RAIN')) if VP else None


def hanging(points, seed=3, size=(.0030, .0052), name='hanging'):
    """Drops about to fall from the given lowest points."""
    rng = np.random.default_rng(seed)
    prof = [(.35, .15), (.42, 0), (.62, -.35), (.92, -.8), (1., -1.2), (.90, -1.6), (.62, -1.95), (.25, -2.12), (.02, -2.15)]
    n, VP, VF = 18, [], []
    for p in points:
        r = rng.uniform(*size)
        i0 = len(VP)
        for w, z in prof:
            VP += [(p[0] + r * w * math.cos(2 * math.pi * i / n), p[1] + r * w * math.sin(2 * math.pi * i / n), p[2] + r * z) for i in range(n)]
        for j in range(len(prof) - 1):
            VF += [(i0 + j * n + i, i0 + j * n + (i + 1) % n, i0 + (j + 1) * n + (i + 1) % n, i0 + (j + 1) * n + i) for i in range(n)]
    return mesh(name, VP, VF, water(), coll('RAIN'))


if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1]
    sc = kit.fresh()
    K = kit.Kit(1, 'T')
    g = K.part('floor'); g.box((0, 0, -.02), (3, 3, .04), None, .001, 'wood'); g.done()
    mint((-.22, 0, 0))
    basket((.22, 0, .36))
    b = K.part('ball'); b.lathe((0, -.22, .07), (0, 0, 1), [(.07 * math.cos(a), .07 * math.sin(a)) for a in np.linspace(-1.5, 1.5, 24)], 40, 'rubber'); b.done()
    drops([o for o in bpy.data.objects if 'ball' in o.name], (0, -.22, .07), .2, 500, eye=(0, -1.5, .5))
    hanging([(0, -.22, 0.0), (.03, -.24, .012)])
    kit.daylight(sc, 25, 215)
    kit.shoot(out + '.png', (0, -1.35, .55), (0, 0, .13), 50, (1600, 900), 64)
