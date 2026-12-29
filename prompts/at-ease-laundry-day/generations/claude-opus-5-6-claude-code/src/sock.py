"""The red sock and the clothespin. The sock is really knitted: every stitch is yarn, laid on a cloth mesh
that was simulated before. Rows run around, columns run along the leg and foot."""
import math, os, sys
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Nodes, srgb, unit

COLS, ROWS = 30, 90                 # stitches around, rows from cuff to toe
RED, DARN = srgb(122, 23, 25), srgb(186, 112, 98)     # looks like (176, 30, 28) in the finished picture
CS, RS = 36, 60                     # cloth mesh: columns, rings


def rest(cs=CS, rs=RS, thick=.012):
    """Rest shape as (rs+1, cs, 3): x forward (toe), z up, cuff at z = 0. Also length along the middle."""
    leg, r, foot = .205, .048, .135
    L = leg + r * math.pi / 2 + foot
    out = np.zeros((rs + 1, cs, 3))
    a = np.arange(cs) / cs * 2 * math.pi
    for i, s in enumerate(np.linspace(0, L, rs + 1)):
        if s < leg:
            c, t = np.array([0, 0, -s]), np.array([0, 0, -1.])
        elif s < leg + r * math.pi / 2:
            q = (s - leg) / r
            c, t = np.array([r - r * math.cos(q), 0, -leg - r * math.sin(q)]), np.array([math.sin(q), 0, -math.cos(q)])
        else:
            c, t = np.array([r + s - leg - r * math.pi / 2, 0, -leg - r]), np.array([1., 0, 0])
        n = np.array([-t[2], 0, t[0]])                  # towards the instep / front
        half = .044 + .004 * math.exp(-((s - .02) / .03) ** 2)
        heel = math.exp(-((s - leg - r * .7) / .035) ** 2)
        toe = max(0, (s - L + .045) / .045)
        half *= math.sqrt(max(0, 1 - toe ** 2 * .98))
        back = half + .022 * heel
        x = np.cos(a)
        w = np.where(x > 0, x * half, x * back)
        out[i] = c + n * w[:, None] + np.array([0, 1, 0]) * (np.sin(a) * thick * math.sqrt(max(.02, 1 - toe ** 2)))[:, None]
    return out, L


def cloth_mesh(name='sock_cloth'):
    P, _ = rest()
    P = P.reshape(-1, 3)
    F = [(i * CS + j, i * CS + (j + 1) % CS, (i + 1) * CS + (j + 1) % CS, (i + 1) * CS + j) for i in range(RS) for j in range(CS)]
    F.append(tuple(RS * CS + j for j in range(CS))[::-1])
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.tolist(), [], F)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def on_surface(G, u, v):
    """Point, tangent frame on the cloth. G (RS+1, CS, 3), u in columns 0..1 (wraps), v in rows 0..1. Smooth (cubic)."""
    n, m = G.shape[0] - 1, G.shape[1]
    x, y = (np.asarray(u) % 1) * m, np.clip(np.asarray(v), 0, 1) * n
    i, j = np.floor(x).astype(int), np.minimum(np.floor(y).astype(int), n - 1)
    fx, fy = x - i, y - j

    def w(t):
        return np.stack([-.5 * t + t * t - .5 * t ** 3, 1 - 2.5 * t * t + 1.5 * t ** 3, .5 * t + 2 * t * t - 1.5 * t ** 3, -.5 * t * t + .5 * t ** 3], -1)
    wx, wy = w(fx), w(fy)
    P = 0
    for a in range(4):
        for b in range(4):
            P = P + G[np.clip(j + b - 1, 0, n), (i + a - 1) % m] * (wx[..., a] * wy[..., b])[..., None]
    return P


def frames(G, u, v):
    e = 2e-3
    P = on_surface(G, u, v)
    U = on_surface(G, u + e, v) - on_surface(G, u - e, v)
    W = on_surface(G, u, np.clip(v + e, 0, 1)) - on_surface(G, u, np.clip(v - e, 0, 1))
    N = np.cross(W, U)                       # outwards
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    return P, U / (2 * e), W / (2 * e), N


def yarns(G):
    """List of point rows (k, 3): one yarn per knitted row, plus the darning. G = simulated cloth."""
    per = 26
    t = np.arange(COLS * per + 1) / per                     # in stitches
    out = []
    for r in range(ROWS):
        v = (r + .5) / ROWS
        q = 2 * math.pi * t
        side = np.where(np.floor(t % COLS).astype(int) % 4 < 2, 1., -1.) if r < 13 else np.ones_like(t)      # ribbed cuff
        du = 1.5 * np.sin(2 * q) / (2 * math.pi) * 1.0
        dv = 4.0 / 5.0 * np.cos(q) * .92
        P, U, W, N = frames(G, (t + du) / COLS, np.full_like(t, v) + dv / ROWS)
        w = np.linalg.norm(U, axis=1).mean() / COLS          # real width of one stitch
        h = (np.cos(2 * q) * .17 * side + (side - 1) * .06) * min(w, .0074)
        out.append(P + N * h[:, None])
    out = [r for r in out]
    darn = []                                                # woven patch over the heel (back side: u = .5)
    n = 27
    for k in range(n):
        s = np.linspace(0, 1, 120)
        a = (k + .5) / n
        over = np.sin(s * n * math.pi + (k % 2) * math.pi) * .0008 + .0022
        e = .022 * math.sin(k * 7.1) + .012 * math.sin(k * 2.3)
        for uu, vv in ((.5 + (s - .5) * (.44 + 2 * e), .50 + a * .15 + 0 * s), (.5 + (a - .5) * .44 + 0 * s, .50 + s * (.15 + e))):
            P, U, W, N = frames(G, uu, vv)
            darn.append(P + N * over[:, None])
            over = -over + .0044
    return out, darn


def plies(rows, r=.00080, pitch=.0064, n=3):
    """Each yarn as n strands twisted around its middle line."""
    out = []
    for q in rows:
        T = np.gradient(q, axis=0)
        ln = np.linalg.norm(T, axis=1, keepdims=True)
        T = T / np.maximum(ln, 1e-9)
        up = np.where(np.abs(T[:, 2:3]) < .8, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]]))
        A = np.cross(T, up)
        A /= np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-9)
        B = np.cross(T, A)
        a = 2 * math.pi * np.cumsum(ln[:, 0]) / pitch
        for k in range(n):
            b = a + 2 * math.pi * k / n
            out.append(q + r * (np.cos(b)[:, None] * A + np.sin(b)[:, None] * B))
    return out


def curves(name, rows, radius, mat, col, taper=False):
    """Hair curves object (round, cheap in Cycles)."""
    cu = bpy.data.hair_curves.new(name)
    n = [len(r) for r in rows]
    cu.add_curves(n)
    P = np.concatenate(rows).astype('f')
    cu.points.foreach_set('position', P.ravel())
    rad = np.full(len(P), radius, 'f') if np.isscalar(radius) else np.concatenate(radius).astype('f')
    cu.points.foreach_set('radius', rad)
    a = cu.attributes.new('rnd', 'FLOAT', 'CURVE')
    a.data.foreach_set('value', np.random.default_rng(5).random(len(rows)).astype('f'))
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    col.objects.link(ob)
    return ob


def wool(name, color, wet=0.):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    g = N.new('ShaderNodeNewGeometry')
    o = N.new('ShaderNodeTexCoord')
    n = N.noise(o.outputs['Object'], 60., 4, .6)
    tone = N.mix(N.step(n, .3, .7), tuple(c * .72 for c in color[:3]) + (1,), tuple(min(1, c * 1.22) for c in color[:3]) + (1,))
    wn = N.new('ShaderNodeValue')
    wn.name = wn.label = 'wet'
    wn.outputs[0].default_value = wet
    tone = N.mix(N.math('MULTIPLY', wn.outputs[0], .55), tone, tuple(c * .25 for c in color[:3]) + (1,))
    b = N.bsdf(tone, N.math('MULTIPLY_ADD', wn.outputs[0], -.35, .85), 0., None, Sheen_Weight=.15, Sheen_Roughness=.5, Sheen_Tint=tuple(min(1, c * 2.5) for c in color[:3]) + (1,), Specular_IOR_Level=N.math('MULTIPLY_ADD', wn.outputs[0], .35, .12))
    N.out(b)
    return m


def knit(G, name='sock', wet=0., fuzz=60000, col=None, seed=3):
    """Build the visible sock from the simulated cloth points G ((RS+1)*CS, 3), world metres."""
    G = np.asarray(G, float).reshape(RS + 1, CS, 3)
    col = col or bpy.context.scene.collection
    rows, darn = yarns(G)
    red, light = wool('wool_red', RED, wet), wool('wool_darn', DARN, wet)
    obs = [curves(name + '_yarn', plies(rows), .00092, red, col), curves(name + '_darn', plies(darn, .0005, .0046), .00058, light, col)]
    rng = np.random.default_rng(seed)                        # loose fibres
    A = np.concatenate(rows)
    pick = rng.integers(1, len(A) - 1, fuzz)
    d = rng.normal(size=(fuzz, 3))
    c = G.mean(1)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    ln = rng.gamma(1.6, .0011, fuzz)[:, None] * (1 - .8 * wet)
    b2 = rng.normal(size=(fuzz, 3)) * .5
    P0 = A[pick] + d * .0009
    H = np.stack([P0, P0 + (d + b2 * .3) * ln * .5, P0 + (d + b2) * ln], 1)
    obs.append(curves(name + '_fuzz', list(H), [np.array([.00006, .00005, .00002])] * fuzz, red, col))
    # an inner skin so that no light comes through the holes
    me = bpy.data.meshes.new(name + '_skin')
    F = [(i * CS + j, i * CS + (j + 1) % CS, (i + 1) * CS + (j + 1) % CS, (i + 1) * CS + j) for i in range(RS) for j in range(CS)]
    P, _, _, N = frames(G, np.tile(np.arange(CS) / CS, RS + 1), np.repeat(np.arange(RS + 1) / RS, CS))
    me.from_pydata((P - N * .0019).tolist(), [], F)
    me.polygons.foreach_set('use_smooth', [True] * len(F))
    dm = wool('wool_inside', tuple(c * .5 for c in RED[:3]) + (1,), wet)
    me.materials.append(dm)
    ob = bpy.data.objects.new(name + '_skin', me)
    col.objects.link(ob)
    return obs + [ob]


def clothespin(K, name='pin', opened=0., at=None):
    """Two weathered wood halves and a steel spring, 85 mm. Local: jaws at z = 0 pointing -Z, legs up +Z,
    opens along x. opened 0..1 (1 = 9 mm at the jaw). Returns the root empty."""
    root = bpy.data.objects.new(name, None)
    K.col.objects.link(root)
    pz, half = .034, .0052
    prof = [(0., .0008), (0., .0068), (.006, .0078), (.030, .0084), (.034, .0084), (.052, .0106), (.083, .0148), (.085, .0138),
            (.085, .0116), (.060, .0070), (.040, .0012), (.037, .0008), (.034, .0030), (.031, .0008), (.022, .0008), (.018, .0030), (.013, .0030), (.009, .0008)]
    for s in (-1, 1):
        p = K.part(f'{name}_{"LR"[s > 0]}')
        q = np.array(prof)
        a = math.radians(opened * 7.5) * s
        ca, sa = math.cos(a), math.sin(a)

        def P(z, x, y):
            x, z = s * x, z - pz
            return (x * ca - z * sa, y, x * sa + z * ca + pz)
        O = [P(z, x, half) for z, x in q]
        I = [P(z, x, -half) for z, x in q]
        k = .0005                                            # softened side edges
        cx, cz = q[:, 1].mean(), q[:, 0].mean()
        n = len(q)
        out, inn = [], []
        for j in range(n):
            e = unit(np.append(q[(j + 1) % n] - q[j - 1], 0))
            m = np.array([-e[1], e[0]])
            c = q[j] + m * k * (1 if (np.array([cz, cx]) - q[j]) @ m > 0 else -1)
            out.append(P(c[0], c[1], half + k))
            inn.append(P(c[0], c[1], -half - k))
        V_ = out + O + I + inn
        F = []
        for lay in range(3):
            for j in range(n):
                i = (j + 1) % n
                f = (lay * n + j, lay * n + i, (lay + 1) * n + i, (lay + 1) * n + j)
                F.append(f)
        # caps as triangle strips between the inner line and the outer line of the profile
        import mathutils
        for lay, flip in ((0, False), (3, True)):
            tri = mathutils.geometry.tessellate_polygon([[mathutils.Vector((V_[lay * n + j][0], V_[lay * n + j][2], 0)) for j in range(n)]])
            F += [tuple(lay * n + i for i in t) for t in tri]
        p.add(V_, F, 'pinwood')
        ob = p.done()
        import bmesh
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
        kit.bake_rest(ob.data)
        ob.parent = root
    p = K.part(name + '_spring')
    t = np.linspace(0, 1, 90)
    a = t * 2 * math.pi * 4.5
    r = .0036
    P_ = np.stack([r * np.cos(a), (t - .5) * .0088, pz + r * np.sin(a)], 1)
    legs0 = [(-.0098, -.0044, pz - .010), (-.0098, -.0050, pz - .002), (-.003, -.0052, pz + .004)]
    legs1 = [(.003, .0052, pz + .004), (.0098, .0050, pz - .002), (.0098, .0044, pz - .010)]
    p.cable(np.concatenate([legs0, P_[4:-4:2], legs1]), .0007, 8, 'steel', 3)
    for s, y in ((-1, -.0044), (1, .0044)):                  # the hooks lie across the grooves
        p.cable([(s * .0098, y, pz - .010), (s * .0098, -y, pz - .010)], .0007, 8, 'steel', 2)
    p.done().parent = root
    if at is not None:
        root.location = at
    return root


def pinwood():
    m = bpy.data.materials.new('pinwood')
    N = Nodes(m)
    P = N.attr('rest')
    g = N.noise(P, 900., 5, .65, stretch=(1., 1., .06))
    b = N.noise(P, 90., 4, .6, stretch=(1., 1., .3))
    c = N.mix(N.step(g, .3, .72), srgb(92, 84, 74), srgb(168, 158, 142))
    c = N.mix(N.math('MULTIPLY', N.step(b, .5, .75), .5), c, srgb(74, 66, 56))
    N.out(N.bsdf(c, .82, 0., N.bump(g, .0003, .9)))
    return m


kit.MAKERS['pinwood'] = pinwood

if __name__ == '__main__':                                   # quick look at the rest shape
    out = sys.argv[sys.argv.index('--') + 1]
    sc = kit.fresh()
    K = kit.Kit(1, 'T')
    P, L = rest(thick=.017)
    knit(P + np.array([0, 0, .30]), 'sock')
    r = clothespin(K, at=(.0, 0, .287)); r.rotation_euler = (0, 0, math.pi / 2)
    r = clothespin(K, 'pin2', opened=1., at=(-.10, 0, .15))
    g = K.part('floor'); g.box((0, 0, .02), (3, 3, .02), None, .001, 'wood'); g.done()
    kit.daylight(sc, 35, 235)
    kit.shoot(out + '_a.png', (.12, -.62, .27), (.03, 0, .19), 60, (1280, 900), 64)
    kit.shoot(out + '_b.png', (-.16, -.16, .20), (-.02, 0, .125), 60, (1280, 900), 64)
