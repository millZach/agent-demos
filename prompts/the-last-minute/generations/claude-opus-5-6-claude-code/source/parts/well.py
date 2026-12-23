"""The Well and the wall of years. Owner: well.
build(seg, rows=(2070, 1980), drums=True) makes everything the segment shows; pose(t) moves lamps and the bumper plate of 2026.
Everything repeated is one mesh per kind and era ("cell", "slot", "corner", "side"), copied with scatter(); colour and wear come per copy."""
import sys; sys.path.insert(0, '/root/work/lastminute/src'); sys.path.insert(0, '/root/work/lastminute')
from stage import *; import timeline as tl; import importlib
from parts import well_life as life, well_smear as smear

# ================================================================== mesh kit
def _boxtopo():
    s = [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; idx = {k: i for i, k in enumerate(s)}
    faces, edges = [], []
    for ax in range(3):
        o = [i for i in range(3) if i != ax]
        for sg in (-1, 1):
            q = []
            for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                k = [0, 0, 0]; k[ax] = sg; k[o[0]] = u; k[o[1]] = w; q.append(idx[tuple(k)] * 3 + ax)
            faces.append(q if (sg > 0) == (ax != 1) else q[::-1])
        for u in (-1, 1):
            for w in (-1, 1):
                k0 = [0, 0, 0]; k0[ax] = -1; k0[o[0]] = u; k0[o[1]] = w; k1 = list(k0); k1[ax] = 1; a, b = idx[tuple(k0)] * 3, idx[tuple(k1)] * 3
                edges.append([a + o[0], b + o[0], b + o[1], a + o[1]])
    return np.array(s, float), np.array(faces), np.array(edges), np.arange(24).reshape(8, 3)
_BS, _BF, _BE, _BC = _boxtopo()

def frame(d, up=(0, 0, 1)):
    d = np.asarray(d, float); d = d / np.linalg.norm(d); u = np.asarray(up, float)
    if abs(d @ u) > .98: u = np.array([0, 1., 0]) if abs(d[1]) < .9 else np.array([1., 0, 0])
    x = np.cross(d, u); x /= np.linalg.norm(x); y = np.cross(x, d); return x, y, d      # side, up, along

class Kit:
    def __init__(s): s.V, s.L, s.K, s.M, s.S, s.n, s.mats, s.pools = [], [], [], [], [], 0, [], []
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def put(s, v, faces, mat, smooth=False):
        v = np.asarray(v, float).reshape(-1, 3); m = s.mi(mat)
        for f in (faces if isinstance(faces, list) else [faces]):
            f = np.asarray(f); f = f if f.ndim == 2 else f[None]; s.L.append((f + s.n).ravel()); s.K.append(np.full(len(f), f.shape[1])); s.M.append(np.full(len(f), m)); s.S.append(np.full(len(f), smooth))
        s.V.append(v); s.n += len(v)
    def take(s, o, R=None, p=(0, 0, 0)):
        """everything another kit holds, turned by R and set down at p"""
        if not o.V: return
        v = np.concatenate(o.V); v = v if R is None else v @ np.asarray(R).T; m = np.array([s.mi(x) for x in o.mats]); s.V.append(v + np.asarray(p, float)); s.L += [l + s.n for l in o.L]; s.K += o.K; s.M += [m[x] for x in o.M]; s.S += o.S; s.n += len(v)
    def box(s, size, c, mat, ch=.012, R=None, edge=None):
        h = np.asarray(size, float) / 2; ch = min(ch, h.min() * .45); v = np.repeat(_BS * h, 3, 0)
        for ax in range(3): v[ax::3] -= _BS * ch * (np.arange(3) != ax)
        if R is not None: v = v @ np.asarray(R).T
        v = v + np.asarray(c, float); s.put(v, _BF, mat); s.put(v, [_BE, _BC], edge or mat)
    def bar(s, a, b, w, h, mat, ch=.01, up=(0, 0, 1), edge=None):
        """box from a to b; w = width sideways, h = height along up"""
        a, b = np.asarray(a, float), np.asarray(b, float); x, y, d = frame(b - a, up); s.box((w, h, np.linalg.norm(b - a)), (a + b) / 2, mat, ch, np.stack([x, y, d], 1), edge)
    def hbeam(s, a, b, w, h, mat, t=.03, up=(0, 0, 1), edge=None):
        a, b = np.asarray(a, float), np.asarray(b, float); x, y, d = frame(b - a, up)
        s.bar(a, b, t, h - 2 * t, mat, .004, up, edge)
        for k in (-1, 1): o = y * k * (h - t) / 2; s.bar(a + o, b + o, w, t, mat, .006, up, edge)
    def cyl(s, a, b, r, mat, seg=16, ch=.01, r2=None, smooth=True, edge=None, caps=True):
        a, b = np.asarray(a, float), np.asarray(b, float); x, y, d = frame(b - a); n = np.linalg.norm(b - a); r2 = r if r2 is None else r2; ch = min(ch, n * .4, r * .4); t = np.arange(seg) * 2 * math.pi / seg; c = np.cos(t)[:, None] * x + np.sin(t)[:, None] * y
        v = np.concatenate([a + c * (r - ch), a + d * ch + c * r, b - d * ch + c * r2, b + c * (r2 - ch)]); j = np.arange(seg); k = (j + 1) % seg
        q = lambda i: np.stack([i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k], 1)
        s.put(v, q(1), mat, smooth); s.put(v, [q(0), q(2)], edge or mat)
        if caps: s.put(v[:seg], [np.arange(seg)], mat); s.put(v[3 * seg:], [np.arange(seg)[::-1]], mat)
    def ring(s, prof, mat, seg=96, axis='Y', closed=True, c=(0, 0, 0), smooth=False, a0=0, a1=None):
        v, f = revolve(prof, seg, axis, closed); s.put(v + np.asarray(c), f, mat, smooth)
    def tube(s, pts, r, mat, seg=8, bend=0, smooth=True):
        P = [np.asarray(p, float) for p in pts]
        if bend and len(P) > 2:
            Q = [P[0]]
            for i in range(1, len(P) - 1):
                a, b = P[i - 1] - P[i], P[i + 1] - P[i]; la, lb = np.linalg.norm(a), np.linalg.norm(b); k = min(bend, la * .45, lb * .45); p0, p1 = P[i] + a / la * k, P[i] + b / lb * k
                Q += [(1 - u) ** 2 * p0 + 2 * u * (1 - u) * P[i] + u * u * p1 for u in (0, .25, .5, .75, 1)]
            P = Q + [P[-1]]
        P = np.array(P); n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; x, y, _ = frame(T[0]); V = []; t = np.arange(seg) * 2 * math.pi / seg
        for i in range(n):
            x = x - T[i] * (x @ T[i]); x /= np.linalg.norm(x); y = np.cross(T[i], x); V.append(P[i] + r * (np.cos(t)[:, None] * x + np.sin(t)[:, None] * y))
        i = np.arange(n - 1)[:, None] * seg; j = np.arange(seg)[None]; k = (j + 1) % seg; s.put(np.concatenate(V), np.stack([i + j, i + k, i + seg + k, i + seg + j], -1).reshape(-1, 4), mat, smooth)
    def bolt(s, p, d, mat='bolt', r=.035, h=.03, seg=6, dome=False):
        p, d = np.asarray(p, float), np.asarray(d, float); x, y, d = frame(d); t = np.arange(seg) * 2 * math.pi / seg + .3; c = np.cos(t)[:, None] * x + np.sin(t)[:, None] * y; j = np.arange(seg); k = (j + 1) % seg
        if dome: v = np.concatenate([p + c * r, p + c * r * .72 + d * h * .7, [p + d * h]]); s.put(v, [np.stack([j, k, k + seg, j + seg], 1), np.stack([j + seg, k + seg, np.full(seg, 2 * seg)], 1)], mat, True)
        else: v = np.concatenate([p + c * r, p + c * r + d * h]); s.put(v, [np.stack([j, k, k + seg, j + seg], 1), (j + seg)[None]], mat)
    def circle_bolts(s, R, y, n, d=(0, -1, 0), a0=0, **kw):
        for i in range(n): a = a0 + i * 2 * math.pi / n; s.bolt((R * math.cos(a), y, R * math.sin(a)), d, **kw)
    def mesh(s, name):
        me = bpy.data.meshes.new(name); V = np.concatenate(s.V).astype(np.float32); li = np.concatenate(s.L).astype(np.int32); k = np.concatenate(s.K); ls = np.concatenate([[0], np.cumsum(k)[:-1]]).astype(np.int32)
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(k)); me.polygons.foreach_set('loop_start', ls)
        for m in s.mats: me.materials.append(MAT(m))
        me.polygons.foreach_set('material_index', np.concatenate(s.M).astype(np.int32)); me.polygons.foreach_set('use_smooth', np.concatenate(s.S).astype(bool)); me.update(calc_edges=True)
        if s.pools:         # light of small lamps (position, strength), worked out here once: costs nothing in the render
            N = np.empty(len(li) * 3, np.float32); me.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3); Q = V[li]; E = np.zeros(len(li))
            for p, w in s.pools: d = np.asarray(p) - Q; d2 = (d ** 2).sum(1); u = np.clip((4.0 - np.abs(d[:, 2])) / 2.6, 0, 1); E += w * np.maximum((N * d).sum(1) / np.sqrt(d2 + 1e-6), 0) / (d2 + .12) * u * u * (3 - 2 * u)
            a = me.attributes.new('pool', 'FLOAT', 'CORNER'); a.data.foreach_set('value', E.astype(np.float32))
        return me

# ================================================================== shading
def zero():
    """an empty at the origin. All materials read their position from it, so height, noise and lamps stay the same when the lead moves the whole world up for the bottom of time (deep.rebase)"""
    o = bpy.data.objects.get('well_zero')
    if not o: o = bpy.data.objects.new('well_zero', None); bpy.context.scene.collection.objects.link(o)
    return o
def place(N): n = N.new('ShaderNodeTexCoord'); n.object = zero(); return n.outputs['Object']
class Sh:
    """a few words for node trees"""
    def __init__(s, name):
        s.mat = bpy.data.materials.new('well_' + name); s.mat.use_nodes = True; s.nt = s.mat.node_tree; s.N, s.L = s.nt.nodes, s.nt.links; s.b = s.N['Principled BSDF']; g = s.N.new('ShaderNodeNewGeometry'); s.P, s.Nn = place(s.N), g.outputs['Normal']
        x = s.N.new('ShaderNodeSeparateXYZ'); s.L.new(s.P, x.inputs[0]); s.x, s.y, s.z = x.outputs; x = s.N.new('ShaderNodeSeparateXYZ'); s.L.new(s.Nn, x.inputs[0]); s.nx, s.ny, s.nz = x.outputs
    def set(s, i, v):
        if hasattr(v, 'links') or isinstance(v, bpy.types.NodeSocket): s.L.new(v, i)
        else: i.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and len(i.default_value) == 4 else v
    def m(s, op, a, b=None, c=None, clamp=False):
        n = s.N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is not None: s.set(n.inputs[i], v)
        return n.outputs[0]
    def mul(s, *a):
        r = a[0]
        for v in a[1:]: r = s.m('MULTIPLY', r, v)
        return r
    def add(s, a, b): return s.m('ADD', a, b)
    def sub(s, a, b): return s.m('SUBTRACT', a, b)
    def mix(s, f, a, b, mode='MIX'):
        n = s.N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; s.set(n.inputs[0], f); s.set(n.inputs[6], a); s.set(n.inputs[7], b); return n.outputs[2]
    def lerp(s, f, a, b): return s.add(s.mul(s.sub(1.0, f), a), s.mul(f, b))
    def step(s, v, a, b):
        n = s.N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; s.set(n.inputs[0], v)
        for i, q in ((1, a), (2, b), (3, 0.), (4, 1.)): s.set(n.inputs[i], q)
        return n.outputs[0]
    def vec(s, x, y, z): n = s.N.new('ShaderNodeCombineXYZ'); [s.set(n.inputs[i], v) for i, v in enumerate((x, y, z))]; return n.outputs[0]
    def noise(s, scale, detail=3., rough=.55, stretch=None, vec=None, off=0., dist=0.):
        v = vec or s.P
        if stretch or off: n = s.N.new('ShaderNodeVectorMath'); n.operation = 'MULTIPLY_ADD'; s.L.new(v, n.inputs[0]); n.inputs[1].default_value = stretch or (1, 1, 1); n.inputs[2].default_value = (off, off * .7, off * 1.3); v = n.outputs[0]
        n = s.N.new('ShaderNodeTexNoise'); s.L.new(v, n.inputs['Vector']); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist; return n.outputs[0]
    def white(s, v): n = s.N.new('ShaderNodeTexWhiteNoise'); n.noise_dimensions = '3D'; s.L.new(v, n.inputs[0]); return n.outputs[0]
    def attr(s, name, kind='INSTANCER'): n = s.N.new('ShaderNodeAttribute'); n.attribute_type = kind; n.attribute_name = name; return n
    def hsv(s, c, v, sat=1.0): n = s.N.new('ShaderNodeHueSaturation'); s.set(n.inputs['Color'], c); s.set(n.inputs['Value'], v); s.set(n.inputs['Saturation'], sat); return n.outputs[0]
    def out(s, color, rough, metal=0.0, bump=None, dist=.01, spec=.5, fake=True, fade=60.):
        s.set(s.b.inputs['Base Color'], color); s.set(s.b.inputs['Roughness'], rough); s.set(s.b.inputs['Metallic'], metal); s.b.inputs['Specular IOR Level'].default_value = spec
        if bump is not None:
            lp = s.N.new('ShaderNodeLightPath'); bp = s.N.new('ShaderNodeBump'); s.L.new(bump, bp.inputs['Height']); bp.inputs['Distance'].default_value = dist; s.L.new(s.step(lp.outputs['Ray Length'], fade, fade * .2), bp.inputs['Strength']); s.L.new(bp.outputs[0], s.b.inputs['Normal'])
        if fake:
            g = s.N.new('ShaderNodeGroup'); g.node_tree = fakelamp(); s.L.new(s.mix(1.0, color, g.outputs[0], 'MULTIPLY'), s.b.inputs['Emission Color']); s.b.inputs['Emission Strength'].default_value = 1.0
        return s.mat

GKEY = [(23.95, .46), (25.4, .82), (32.0, .82), (33.4, .95), (37.6, .95), (39.4, .70), (41.0, .50)]      # how bright the lamps of the years burn, over the whole film
def g_all(t):
    if t <= GKEY[0][0]: return GKEY[0][1]
    for (a, u), (b, v) in zip(GKEY, GKEY[1:]):
        if t < b: k = (t - a) / (b - a); return u + (v - u) * k * k * (3 - 2 * k)
    return GKEY[-1][1]
def g_top(t): k = clamp((t - 23.95) / 1.45); return .6 + .4 * k * k * (3 - 2 * k)      # the 2010s and 2020s burn lower until 2026 is home
def gain(t, year):
    """brightness of the lamps of one row at one moment: one function for every piece of the film. 1 = 640 W tube or 2900 W bulb"""
    dec = year // 10 * 10; g = g_all(t); return (.5 + .5 * g) * (g_top(t) if dec >= 2010 else 1.) if dec >= 2000 else g
def faces(t): return .62 + .38 * clamp((g_all(t) - .46) / .36, 0, 1.4)       # the lamp faces themselves
# what each piece of the film builds: rows with real lamps and drums, last row with real lamps, last decade at all. Neighbours in time must agree where the camera sees it
SEG = dict(fall=((2110, 1900), 1950, -3310), well=((2110, 1900), 1950, -3310), swap=((2110, 1900), 1950, -3310), years=((2020, 1900), 1910, 1200), dive=((2020, 1900), 1910, -3310), stone=((1900, 1900), 1900, -3310), rise=((2110, 1900), 1950, -3310), new=((2110, 1900), 1950, -3310), up=((2110, 1900), 1950, -3310))
HY, HZ = -5.25, 4.03          # a lamp hangs here: 1.25 m in front of the cap, its glass about 3.72 m above the axis, so it never covers the digits from above
ZFAKE = [-1e6]        # below this height the lamps are computed in the shader (exact light of the lamp grid without shadows) and no real lights exist
LIGHTCOL = [(-1200, (1., .44, .13)), (-400, (1., .52, .2)), (-130, (1., .60, .28)), (-78, (1., .66, .36)), (-62, (1., .73, .46)), (-54, (1., .84, .66)), (-42, (.98, .93, .86)), (-32, (.86, .93, 1.)), (20, (.84, .92, 1.))]
LIGHT_TOP = LIGHTCOL
# seen from close by, the old ages have their own light: carbon bulbs, then the paler gaslight, oil lamps, open fire. Used where the camera goes down there
LIGHT_DEEP = [(-2400, (1., .67, .40)), (-2140, (1., .68, .42)), (-2090, (1., .74, .48)), (-345, (1., .76, .50)), (-300, (1., .84, .62)), (-119, (1., .84, .62)), (-106, (1., .64, .33))] + [k for k in LIGHTCOL if k[0] >= -78]
def lightcol(z):
    k = LIGHTCOL; 
    if z <= k[0][0]: return k[0][1]
    for (a, ca), (b, cb) in zip(k, k[1:]):
        if z <= b: u = (z - a) / (b - a); return tuple(lerp(p, q, u) for p, q in zip(ca, cb))
    return k[-1][1]

def ageramp(s):
    """colour of the light by height: LIGHT_TOP, or LIGHT_DEEP where the value 'gas' is 1 (it eases over in the years 1960 to 1930, long before the dive)"""
    out = []
    for R in (LIGHT_TOP, LIGHT_DEEP):
        r = s.N.new('ShaderNodeValToRGB'); mr = s.N.new('ShaderNodeMapRange'); z0, z1 = R[0][0], R[-1][0]; s.L.new(s.z, mr.inputs[0]); mr.inputs[1].default_value = z0; mr.inputs[2].default_value = z1; s.L.new(mr.outputs[0], r.inputs[0]); el = r.color_ramp.elements
        while len(el) < len(R): el.new(.5)
        for i, (z, c) in enumerate(R): el[i].position = (z - z0) / (z1 - z0); el[i].color = (*c, 1)
        out.append(r.outputs[0])
    g = s.N.new('ShaderNodeValue'); g.name = 'gas'; g.outputs[0].default_value = 0.; return s.mix(g.outputs[0], *out)
def gas(t): return ease(t, 26.4, 30.4) * (1 - ease(t, 39.7, 40.1))

def fakelamp():
    g = bpy.data.node_groups.get('well_fakelamp')
    if g: return g
    g = bpy.data.node_groups.new('well_fakelamp', 'ShaderNodeTree'); g.interface.new_socket('Light', in_out='OUTPUT', socket_type='NodeSocketColor')
    s = Sh.__new__(Sh); s.nt = g; s.N, s.L = g.nodes, g.links; q = s.N.new('ShaderNodeNewGeometry'); s.P, s.Nn = place(s.N), q.outputs['Normal']
    x = s.N.new('ShaderNodeSeparateXYZ'); s.L.new(s.P, x.inputs[0]); s.x, s.y, s.z = x.outputs; x = s.N.new('ShaderNodeSeparateXYZ'); s.L.new(s.Nn, x.inputs[0]); s.nx, s.ny, s.nz = x.outputs
    ax = s.m('ABSOLUTE', s.x); k = s.m('MINIMUM', s.m('MAXIMUM', s.m('FLOOR', s.m('DIVIDE', s.sub(ax, 3.), 6.5)), 0.), 4.); lx = s.mul(s.sub(s.add(s.mul(k, 6.5), 6.25), ax), s.m('SIGN', s.x))
    zz = s.m('DIVIDE', s.add(s.z, 16.), 8.); dz = s.mul(s.sub(zz, s.m('ROUND', zz)), 8.); ly = s.sub(39.75, s.y); tot = None
    for lz, gain in ((s.sub(3.7, dz), 1.0), (s.sub(11.7, dz), .5)):
        d2 = s.add(s.add(s.mul(lx, lx), s.mul(ly, ly)), s.mul(lz, lz)); d = s.m('SQRT', d2); nl = s.m('DIVIDE', s.add(s.add(s.mul(lx, s.nx), s.mul(ly, s.ny)), s.mul(lz, s.nz)), d); cone = s.step(s.m('DIVIDE', lz, d), .16, .74)
        e = s.mul(s.m('MAXIMUM', nl, 0.), cone, gain, s.m('DIVIDE', 1., s.add(d2, .4))); tot = e if tot is None else s.add(tot, e)
    # the drum keeps the light off everything behind and below it
    tot = s.mul(tot, s.sub(1., s.mul(s.step(s.y, 41.15, 41.9), s.step(dz, -.2, -1.9), s.step(s.m('ABSOLUTE', lx), 3.1, 2.2), .93)))
    gn = s.N.new('ShaderNodeValue'); gn.name = 'gain'; gn.outputs[0].default_value = 52. * .82
    v = s.N.new('ShaderNodeValue'); v.name = 'zfake'; v.outputs[0].default_value = ZFAKE[0]; on = s.m('LESS_THAN', s.z, v.outputs[0]); r = ageramp(s)
    sc = s.N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; s.L.new(r, sc.inputs[0]); s.L.new(s.mul(tot, on, gn.outputs[0], s.lerp(s.step(s.z, Z_BOTTOM + 3., Z_BOTTOM + 85.), .05, 1.)), sc.inputs['Scale']); o = s.N.new('NodeGroupOutput'); w = s.N.new('ShaderNodeVectorMath'); w.operation = 'SCALE'; w.inputs[0].default_value = (1., .60, .29); s.L.new(s.attr('pool', 'GEOMETRY').outputs['Fac'], w.inputs['Scale']); ad = s.N.new('ShaderNodeVectorMath'); s.L.new(sc.outputs[0], ad.inputs[0]); s.L.new(w.outputs[0], ad.inputs[1]); s.L.new(ad.outputs[0], o.inputs[0]); return g

_M = {}
def MAT(name):
    if name in _M:
        try: _M[name].name; return _M[name]
        except ReferenceError: pass
    _M[name] = m_colour(name) if name.startswith('c_') else globals()['m_' + name](); return _M[name]
def m_colour(name):      # c_red_green_blue_roughness_metal, all in hundredths: the colours of things people left
    r, g, b, ro, me = [int(x) / 100 for x in name.split('_')[1:]]; s = Sh(name); a = s.noise(5., 4.); return s.out(s.mix(s.step(a, .38, .72), (r, g, b), tuple(x * .55 + .012 for x in (r, g, b))), max(.05, ro), me)

def tint(s, default=(.3, .31, .31)):
    """paint colour of this copy (attributes cr, cg, cb from scatter)"""
    c = s.vec(*[s.attr(k).outputs['Fac'] for k in ('cr', 'cg', 'cb')]); return s.mix(s.m('LESS_THAN', s.attr('cr').outputs['Fac'], .0005), c, (.17, .175, .17))

def _steel(name, base, wear, metal_base=.0, rough=.5, rust=(.105, .042, .018), dusty=.55, streaks=.6, spangle=False):
    s = Sh(name); col = tint(s) if base is None else base
    big = s.noise(.23, 3., .6); mid = s.noise(1.7, 5., .62); fine = s.noise(13., 4., .65); streak = s.noise(1.0, 4., .6, (3.4, 3.4, .16)); thin = s.noise(1.0, 3., .6, (14., 14., .5), off=7.)
    val = s.add(.62, s.add(s.mul(big, .42), s.mul(mid, .34))); c = s.hsv(col, val, s.add(.75, s.mul(big, .5)))
    # chips through the paint, more of them where the low noise says so
    chip = s.step(s.add(s.mul(fine, .55), s.mul(mid, .6)), s.sub(.79 - wear * .16, s.mul(big, .1)), s.sub(.82 - wear * .16, s.mul(big, .1)))
    c = s.mix(chip, c, s.mix(s.step(fine, .45, .62), rust, (.27, .26, .25)))
    # rust and dirt that ran down
    run = s.mul(s.step(streak, .53, .70), s.step(thin, .38, .62), streaks); c = s.mix(run, c, s.mix(s.step(big, .4, .6), rust, (.03, .027, .024)))
    up = s.step(s.nz, .5, .9); dust = s.mul(up, s.add(.35, s.mul(mid, .7)), dusty); c = s.mix(dust, c, (.21, .195, .175))
    under = s.step(s.nz, -.3, -.9); c = s.mix(s.mul(under, .35), c, (.02, .018, .016))
    mt = s.mul(s.sub(1.0, s.m('MAXIMUM', run, dust)), s.lerp(chip, metal_base, .8)); ro = s.add(s.add(rough - .12, s.mul(mid, .3)), s.mul(dust, .3))
    return s.out(c, ro, mt, s.add(s.mul(fine, .5), s.mul(chip, -.5)), .006)

def m_paint(): return _steel('paint', None, .35)
def m_paint2():      # the darker second coat: ribs, brackets, doors
    s = _steel('paint2', (.085, .088, .088), .5, .15, .45); return s
def m_edge():        # corners where the paint is gone
    s = Sh('edge'); a = s.noise(2.2, 4., .65); b = s.noise(17., 3., .6); k = s.step(s.add(s.mul(a, .6), s.mul(b, .4)), .43, .56); c = s.mix(k, s.hsv(tint(s), .8), s.mix(s.step(b, .4, .6), (.12, .06, .03), (.42, .40, .37))); return s.out(c, .38, s.mul(k, .85))
def m_galv():
    s = Sh('galv'); a = s.noise(3.1, 4., .6); b = s.noise(.4, 3.); st = s.noise(1., 4., .6, (4., 4., .2)); v = s.add(.23, s.add(s.mul(a, .16), s.mul(b, .12))); c = s.vec(v, s.mul(v, 1.015), s.mul(v, 1.03)); c = s.mix(s.mul(s.step(st, .56, .72), .6), c, (.10, .06, .038)); c = s.mix(s.mul(s.step(s.nz, .5, .9), .5), c, (.2, .185, .165)); return s.out(c, s.add(.34, s.mul(a, .3)), .55)
def m_bare():        # rubbed bright: rollers, rails
    s = Sh('bare'); a = s.noise(4., 4., .6); b = s.noise(.7, 3.); g = s.noise(1.5, 3., .6, (1., 1., .3), off=3.); c = s.mix(s.step(b, .35, .7), (.46, .44, .41), (.30, .28, .26)); k = s.step(g, .52, .68); c = s.mix(k, c, (.022, .019, .016)); return s.out(c, s.add(.24, s.mul(a, .28)), s.sub(1., s.mul(k, .7)))
def m_dark():        # mill scale, forged and greasy
    s = Sh('dark'); a = s.noise(2.6, 5., .62); b = s.noise(.5, 3.); c = s.mix(a, (.028, .026, .026), (.085, .078, .072)); c = s.mix(s.step(b, .52, .72), c, (.085, .038, .02)); c = s.mix(s.mul(s.step(s.nz, .5, .9), .55), c, (.18, .165, .145)); return s.out(c, s.add(.36, s.mul(a, .3)), .45)
def m_bolt(): s = Sh('bolt'); a = s.noise(2.3, 3.); return s.out(s.mix(s.step(a, .42, .6), (.30, .29, .28), (.09, .05, .03)), .42, .6)
def m_cable(): s = Sh('cable'); a = s.noise(1.5, 2.); return s.out(s.mix(a, (.012, .012, .013), (.045, .043, .04)), .5, 0.)
def m_grate(): s = Sh('grate'); a = s.noise(1.1, 3.); return s.out(s.mix(s.step(a, .4, .65), (.24, .245, .25), (.13, .085, .055)), .45, .5)
def m_inner():       # inside of the mouth: machined, scored, greasy
    s = Sh('inner'); a = s.noise(1., 4., .6, (3., 22., 3.)); b = s.noise(.9, 4.); c = s.mix(s.step(a, .3, .7), (.05, .047, .044), (.24, .23, .215)); c = s.mix(s.step(b, .5, .66), c, (.018, .015, .012)); return s.out(c, .38, .75)
def m_plate():       # bumper plate that carries a year to come
    s = Sh('plate'); a = s.noise(1.2, 5., .62); b = s.noise(.33, 2.); st = s.noise(1., 4., .6, (5., 5., .22)); c = s.mix(a, (.12, .122, .125), (.26, .262, .265)); c = s.mix(s.mul(s.step(st, .53, .7), .7), c, (.075, .045, .028)); c = s.mix(s.step(b, .55, .75), c, (.11, .10, .09)); return s.out(c, s.add(.33, s.mul(a, .3)), .5, a, .004)
def m_groove(): s = Sh('groove'); a = s.noise(3., 4.); return s.out(s.mix(a, (.012, .01, .009), (.05, .038, .028)), .55, .3)
def m_burr(): s = Sh('burr'); a = s.noise(5., 3.); return s.out(s.mix(a, (.42, .41, .39), (.2, .19, .18)), .33, .7)
def m_haz():         # chipped hazard paint, stripes along x+z
    s = Sh('haz'); k = s.m('GREATER_THAN', s.m('FRACT', s.mul(s.add(s.x, s.z), 2.2)), .5); a = s.noise(9., 5., .65); b = s.noise(1.1, 3.); c = s.mix(k, (.36, .235, .04), (.022, .021, .02)); ch = s.step(s.add(s.mul(a, .6), s.mul(b, .5)), .56, .60); c = s.mix(ch, c, (.12, .09, .07)); return s.out(s.hsv(c, s.add(.5, s.mul(b, .8))), .5, s.mul(ch, .5))
def m_lens(): return glow_z('lens', 22.)
def m_opal(): return glow_z('opal', 11.)
def m_milk(): return glow_z('milk', 1.6)
def m_edge2(): s = Sh('edge2'); a = s.noise(2.1, 4.); return s.out(s.mix(s.step(a, .45, .68), (.36, .36, .35), (.20, .13, .08)), .42, .35)
def m_lens26():
    m = glow_z('lens26', 22.); nt = m.node_tree; e = next(n for n in nt.nodes if n.type == 'EMISSION')
    for l in list(e.inputs[1].links): nt.links.remove(l)
    e.inputs[1].default_value = 22.; return m
def m_warm(): return glow('well_warm', (1., .56, .22), 26.)
def m_dead(): s = Sh('dead'); return s.out((.10, .11, .115), .12, 0.)
def m_enamel(): s = Sh('enamel'); a = s.noise(6., 4.); return s.out(s.mix(s.step(a, .6, .68), (.035, .06, .052), (.09, .045, .025)), .25, 0.)
def m_white(): s = Sh('white'); a = s.noise(5., 3.); return s.out(s.mix(a, (.62, .6, .55), (.42, .39, .33)), .35, 0.)
def m_red(): s = Sh('red'); a = s.noise(4., 4.); return s.out(s.mix(a, (.25, .028, .018), (.13, .03, .018)), .45, 0.)
def m_hatpaint(): s = Sh('hatpaint'); a = s.noise(9., 3.); return s.out(s.mix(a, (.50, .34, .05), (.36, .24, .06)), .32, 0.)
def m_chalk(): s = Sh('chalk'); a = s.noise(40., 3., .6); return s.out(s.mix(s.step(a, .4, .55), (.42, .41, .38), (.17, .17, .165)), .9, 0.)
def m_paper(): s = Sh('paper'); return s.out((.55, .36, .12), .6, 0.)

def glow_z(name, strength):
    """bright lamp face whose colour follows the age of the row"""
    s = Sh(name); s.N.remove(s.b); r = ageramp(s)
    e = s.N.new('ShaderNodeEmission'); s.L.new(r, e.inputs[0]); gl, gt = s.N.new('ShaderNodeValue'), s.N.new('ShaderNodeValue'); gl.name, gt.name = 'glow', 'glowtop'; gl.outputs[0].default_value = gt.outputs[0].default_value = 1.; hi = s.m('GREATER_THAN', s.z, -28.); dp = s.N.new('ShaderNodeValue'); dp.name = 'deep'; dp.outputs[0].default_value = 1.; old = s.m('LESS_THAN', s.z, row_z(1910) - 4.7); dv = s.sub(1., s.mul(old, s.sub(1., dp.outputs[0]))); s.L.new(s.mul(strength, dv, s.step(s.z, Z_BOTTOM + 3., Z_BOTTOM + 85.), s.add(s.mul(hi, gt.outputs[0]), s.mul(s.sub(1., hi), gl.outputs[0])), s.add(1., s.m('MINIMUM', s.m('MAXIMUM', s.mul(s.sub(-60., s.z), .02), 0.), 7.))), e.inputs[1]); s.L.new(e.outputs[0], s.N['Material Output'].inputs[0]); return s.mat

def m_concrete():
    s = Sh('concrete'); u = s.sub(s.mul(s.x, s.ny), s.mul(s.y, s.nx)); pw, ph = 3.25, 2.0
    fu, fz = s.m('FRACT', s.m('DIVIDE', u, pw)), s.m('FRACT', s.m('DIVIDE', s.z, ph)); iu, iz = s.m('FLOOR', s.m('DIVIDE', u, pw)), s.m('FLOOR', s.m('DIVIDE', s.z, ph))
    big = s.noise(.11, 4., .6); mid = s.noise(.8, 5., .62); fine = s.noise(9., 4., .6)
    pan = s.white(s.vec(iu, iz, 1.)); brd = s.white(s.vec(iu, s.m('FLOOR', s.mul(s.z, 7.3)), 2.))
    v = s.add(s.add(.045, s.mul(pan, .03)), s.add(s.mul(brd, .02), s.add(s.mul(mid, .10), s.mul(big, .10)))); c = s.vec(v, s.mul(v, .975), s.mul(v, .93))
    ju = s.mul(s.m('PINGPONG', fu, .5), pw); jz = s.mul(s.m('PINGPONG', fz, .5), ph); jt = s.sub(1., s.mul(s.step(ju, .012, .04), s.step(jz, .012, .04)))
    hu = s.sub(s.m('PINGPONG', s.add(fu, .0), .5), .22); hz = s.sub(s.m('PINGPONG', fz, .5), .22); hd = s.m('SQRT', s.add(s.mul(hu, hu, pw * pw), s.mul(hz, hz, ph * ph))); hole = s.step(hd, .06, .03)
    damp = s.step(s.noise(.16, 5., .62, (1., 1., .45), off=11.), .5, .64); c = s.hsv(c, s.sub(1., s.mul(damp, .55)))
    st = s.noise(1., 5., .6, (2.6, 2.6, .07), off=3.); st2 = s.noise(1., 4., .6, (9., 9., .25), off=5.); run = s.mul(s.step(st, .54, .70), s.step(st2, .35, .65)); c = s.mix(s.mul(run, .75), c, (.035, .026, .019))
    lime = s.mul(s.step(s.noise(1., 5., .6, (4.2, 4.2, .11), off=23.), .62, .74), s.step(big, .42, .6)); c = s.mix(s.mul(lime, .7), c, (.42, .40, .36))
    c = s.mix(s.m('MAXIMUM', s.mul(jt, s.step(mid, .38, .62), .55), s.mul(hole, .8)), c, (.02, .018, .016)); c = s.mix(s.mul(s.step(s.nz, .5, .9), s.add(.1, s.mul(mid, .5))), c, (.115, .10, .085)); c = s.mix(s.mul(s.step(s.noise(2.3, 5., .66, off=31.), .56, .70), .55), c, (.05, .043, .036))
    # towards 1900 the concrete is only a skin over older brick, and it has come off in patches
    old = s.mul(s.step(s.add(s.z, s.mul(s.sub(big, .5), 46.)), -90., -109.), s.step(mid, .40, .47), .92); row = s.m('FLOOR', s.m('DIVIDE', s.z, .155)); br = s.white(s.vec(s.m('FLOOR', s.add(s.m('DIVIDE', u, .46), s.m('FRACT', s.mul(row, .5)))), row, 3.)); c = s.mix(old, c, s.mix(br, (.085, .036, .023), (.19, .085, .05)))
    return s.out(c, s.sub(.86, s.mul(damp, .42)), 0., s.add(s.add(s.mul(fine, .35), s.mul(brd, .3)), s.mul(jt, -1.)), .012)

def _masonry(name, pw, ph, lo, hi, joint=.02, jcol=(.05, .042, .035), rough=.85, wet=.5, bond=.5, jw=.012):
    """laid blocks: every one its own tone, running bond, soot and damp over it"""
    s = Sh(name); u = s.sub(s.mul(s.x, s.ny), s.mul(s.y, s.nx)); rz = s.m('DIVIDE', s.z, ph); iz = s.m('FLOOR', rz); ru = s.add(s.m('DIVIDE', u, pw), s.mul(s.m('FRACT', s.mul(iz, .5)), 2 * bond)); iu = s.m('FLOOR', ru)
    t = s.white(s.vec(iu, iz, 3.)); big = s.noise(.13, 4., .6); mid = s.noise(1.1, 5., .62); fine = s.noise(8., 4., .65); warp = s.mul(s.sub(mid, .5), .03)
    ju = s.add(s.mul(s.m('PINGPONG', ru, .5), pw), warp); jz = s.add(s.mul(s.m('PINGPONG', rz, .5), ph), warp); jt = s.sub(1., s.mul(s.step(ju, jw * .4, jw * 1.8), s.step(jz, jw * .4, jw * 1.8)))
    c = s.mix(s.add(s.mul(t, .6), s.mul(mid, .4)), lo, hi); c = s.hsv(c, s.add(.55, s.add(s.mul(big, .6), s.mul(fine, .3)))); c = s.mix(s.mul(jt, .8), c, jcol)
    damp = s.step(s.noise(.2, 5., .62, (1., 1., .4), off=9.), .48, .64); c = s.hsv(c, s.sub(1., s.mul(damp, .5))); run = s.step(s.noise(1., 5., .6, (2.4, 2.4, .08), off=3.), .56, .72); c = s.mix(s.mul(run, .6), c, (.028, .022, .017))
    if name == 'brick':      # what is left of the concrete skin of the 1910s
        new = s.mul(s.step(s.add(s.z, s.mul(s.sub(big, .5), 46.)), -130., -110.), s.step(mid, .60, .53), .92); v = s.add(.07, s.mul(mid, .12)); c = s.mix(new, c, s.vec(v, s.mul(v, .97), s.mul(v, .92))); jt = s.mul(jt, s.sub(1., new))
    return s.out(c, s.sub(rough, s.mul(damp, wet)), 0., s.add(s.mul(fine, .5), s.mul(jt, -1.2)), .02)
def m_brick(): return _masonry('brick', .46, .155, (.10, .042, .026), (.21, .095, .056), jcol=(.11, .10, .085), jw=.010)
def m_ashlar(): return _masonry('ashlar', 1.35, .66, (.12, .10, .075), (.22, .185, .14), jw=.014)
def m_rock():
    s = Sh('rock'); a = s.noise(.5, 7., .66); b = s.noise(3.1, 6., .66); st = s.noise(1., 4., .6, (.25, .25, 2.2)); c = s.mix(s.add(s.mul(a, .6), s.mul(st, .4)), (.055, .043, .033), (.19, .15, .11)); c = s.hsv(c, s.add(.5, b)); return s.out(c, .88, 0., s.add(a, s.mul(b, .5)), .12)
def m_iron():
    s = Sh('iron'); a = s.noise(2.1, 5., .62); b = s.noise(.4, 3.); st = s.noise(1., 4., .6, (4., 4., .2)); c = s.mix(a, (.032, .028, .025), (.075, .064, .054)); c = s.mix(s.step(s.add(s.mul(a, .5), s.mul(b, .5)), .50, .60), c, (.14, .055, .026)); c = s.mix(s.mul(s.step(st, .55, .7), .7), c, (.10, .045, .022)); c = s.mix(s.mul(s.step(s.nz, .5, .9), .5), c, (.16, .14, .115)); return s.out(c, s.add(.42, s.mul(a, .3)), .35)
def m_bronze():
    s = Sh('bronze'); a = s.noise(1.9, 5., .62); b = s.noise(.5, 3.); st = s.noise(1., 4., .6, (3.5, 3.5, .2)); c = s.mix(a, (.11, .058, .024), (.32, .19, .085)); g = s.m('MAXIMUM', s.step(s.add(s.mul(a, .5), s.mul(b, .5)), .50, .58), s.mul(s.step(st, .56, .68), .8)); c = s.mix(g, c, (.085, .165, .125)); return s.out(c, s.add(.36, s.mul(g, .35)), s.sub(.8, s.mul(g, .75)))
def m_timber():
    s = Sh('timber'); a = s.noise(1., 5., .6, (9., 1.2, 9.)); b = s.noise(.8, 3.); c = s.mix(a, (.045, .028, .017), (.17, .115, .07)); return s.out(s.hsv(c, s.add(.6, s.mul(b, .8))), .75, 0.)
def m_rope(): s = Sh('rope'); return s.out((.20, .155, .095), .9, 0.)
def m_flame():
    s = Sh('flame'); s.N.remove(s.b); a = s.noise(3., 2.); e = s.N.new('ShaderNodeEmission'); s.L.new(s.mix(a, (1., .36, .07), (1., .62, .24)), e.inputs[0]); dp = s.N.new('ShaderNodeValue'); dp.name = 'deep'; dp.outputs[0].default_value = 1.; s.L.new(s.mul(26., dp.outputs[0], s.add(1., s.m('MINIMUM', s.m('MAXIMUM', s.mul(s.sub(-60., s.z), .01), 0.), 4.))), e.inputs[1]); s.L.new(e.outputs[0], s.N['Material Output'].inputs[0]); return s.mat

# ================================================================== the cell: one cradle with everything around it. Local origin = wall face behind the drum's axis; +Y into the wall
CW = COL_P / 2
def polar(r, a, y): return np.array([r * math.cos(a), y, r * math.sin(a)])
def rot_y(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])      # x axis turns to (cos a, 0, sin a)

def cell(st, var):
    """st: 'A' welded and galvanized, 'B' painted plate, 'C' riveted. var: a number that changes the small things"""
    K = Kit(); g = rng('cell', st, var); TAU = 2 * math.pi; riv = st == 'C'
    # concrete face with its round hole
    n = 48; a = np.arange(n) * TAU / n; ci = np.stack([3.0 * np.cos(a), np.zeros(n), 3.0 * np.sin(a)], 1); k = np.maximum(np.abs(np.cos(a)) / CW, np.abs(np.sin(a)) / 4.0); sq = np.stack([np.cos(a) / k, np.zeros(n), np.sin(a) / k], 1)
    cor = [np.array([sx * CW, 0, sz * 4.0]) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))]; v = np.concatenate([ci, sq, cor]); j = np.arange(n); jj = (j + 1) % n; tri = []
    for q, c in enumerate(cor):
        ang = math.atan2(c[2], c[0]) % TAU; i = int(ang / TAU * n); tri.append((n + i, n + (i + 1) % n, 2 * n + q))
    K.put(v, [np.stack([j, jj, jj + n, j + n], 1), np.array(tri)], 'concrete')
    # mouth
    if st == 'A':
        K.ring([(2.75, .9), (2.75, -.84), (2.79, -.9), (3.12, -.9), (3.15, -.87), (3.15, -.74), (3.12, -.72), (2.95, -.72), (2.95, 0.02)], 'paint', 96, closed=False); K.ring([(2.95, -.06), (3.2, -.06), (3.22, -.04), (3.22, .02)], 'paint', 72, closed=False)
        for i in range(24):
            aa = (i + .5) * TAU / 24; K.box((.26, .62, .03), polar(3.06, aa, -.39), 'paint', .006, rot_y(aa), 'edge')
        K.circle_bolts(3.04, -.9, 36, a0=.05, r=.036, h=.035)
    elif st == 'B':
        K.ring([(2.75, .9), (2.75, -.80), (2.83, -.92), (3.08, -.92), (3.13, -.86), (3.13, -.62), (3.0, -.58), (2.96, -.5), (2.96, 0.02)], 'paint', 96, closed=False); K.ring([(2.96, -.12), (3.2, -.12), (3.22, -.1), (3.22, .02)], 'paint', 72, closed=False)
        for i in range(16):
            aa = (i + .5) * TAU / 16; K.box((.24, .5, .05), polar(3.06, aa, -.36), 'paint', .01, rot_y(aa), 'edge')
        K.circle_bolts(3.0, -.92, 24, a0=.05, r=.052, h=.045)
    else:
        K.ring([(2.75, .9), (2.75, -.72), (2.80, -.84), (2.90, -.90), (3.02, -.88), (3.10, -.78), (3.12, -.66), (3.06, -.56), (3.0, -.5), (3.0, 0.02)], 'paint', 96, closed=False, smooth=True); K.ring([(3.0, -.05), (3.2, -.05), (3.22, -.03), (3.22, .02)], 'paint', 72, closed=False)
        for i in range(12):
            aa = (i + .5) * TAU / 12; K.box((.24, .48, .07), polar(3.08, aa, -.28), 'paint', .02, rot_y(aa), 'edge')
        K.circle_bolts(3.11, -.05, 60, a0=.03, r=.028, h=.022, seg=8, dome=True); K.circle_bolts(2.94, -.885, 32, a0=.05, r=.034, h=.026, seg=8, dome=True)
    K.ring([(2.745, .9), (2.745, -.78)], 'inner', 96, closed=False, smooth=True)
    # drum clamps: a wedge shoe pushed in by a short hydraulic ram, left and right above the middle
    for sx in (-1, 1):
        aa = math.radians(90 - sx * 52); R = rot_y(aa); K.box((.5, .42, .5), polar(3.32, aa, -1.12), 'paint2', .03, R, 'edge'); K.box((.16, .34, .62), polar(2.93, aa, -1.14), 'bare', .02, R); K.cyl(polar(3.55, aa, -1.12), polar(3.98, aa, -1.12), .13, 'paint2', 16); K.cyl(polar(3.98, aa, -1.12), polar(4.05, aa, -1.12), .16, 'bare', 16)
        K.tube([polar(3.9, aa, -1.26), polar(4.0, aa, -1.6) , (sx * 3.02, -1.5, 3.0), (sx * 3.06, -1.1, 3.3)], .024, 'cable', 6, .25)
    # cradle arms: two tapered box girders with three rollers each
    for sx in (-1, 1):
        x = sx * 1.78; ang = math.atan2(-2.12, sx * 1.80)
        for yy in (-.55, -1.95, -3.2):
            K.cyl((sx * 1.80, yy - .27, -2.12), (sx * 1.80, yy + .27, -2.12), .28, 'bare', 24, .02); K.cyl((sx * 1.80, yy - .4, -2.12), (sx * 1.80, yy + .4, -2.12), .075, 'dark', 10)
            for q in (-.35, .35): K.box((.34, .09, .42), (sx * 1.80, yy + q, -2.24), 'paint2', .02, None, 'edge')
        K.box((.36, 3.7, .10), (x, -1.75, -2.46), 'paint', .012, None, 'edge')
        # side plates, deep at the wall and shallow at the tip
        for q in (-.13, .13):
            t = .035; pr = [(0.05, -2.5), (-3.55, -2.5), (-3.55, -2.78), (-1.2, -3.12), (.05, -3.12)]; m = len(pr); v = np.array([(x + q + o, y, z) for o in (-t / 2, t / 2) for y, z in pr]); K.put(v, [np.arange(m)[None], np.arange(m)[::-1][None] + m, np.array([(i, i + m, (i + 1) % m + m, (i + 1) % m) for i in range(m)])], 'paint')
        K.box((.34, 2.3, .04), (x, -2.38, -2.97), 'paint', .01, np.array([[1, 0, 0], [0, math.cos(.144), -math.sin(.144)], [0, math.sin(.144), math.cos(.144)]]) @ np.eye(3), 'edge'); K.box((.34, 1.3, .04), (x, -.6, -3.13), 'paint', .01, None, 'edge'); K.box((.38, .04, .34), (x, -3.58, -2.63), 'haz', .01)
        for yy in np.linspace(-3.2, -.4, 7): K.bolt((x + sx * .15, yy, -2.62), (sx, 0, 0), dome=riv, seg=8 if riv else 6, r=.03, h=.025); K.bolt((x - sx * .15, yy, -2.62), (-sx, 0, 0), dome=riv, seg=8 if riv else 6, r=.03, h=.025)
    K.box((3.2, .16, .3), (0, -.9, -2.86), 'paint2', .015, None, 'edge'); K.box((3.2, .14, .24), (0, -3.0, -2.68), 'paint2', .015, None, 'edge')
    # column on the left side of the cell, node plates, splice
    x = -CW; w, h = (.36, .42) if st != 'C' else (.42, .44); yc = -1.42; T = .035
    if st == 'C':       # laced channels
        for q in (-1, 1): K.box((.10, h, 8.0), (x + q * .16, yc, 0), 'paint', .008, None, 'edge')
        for i in range(16): z = -4 + i * .5; K.bar((x - .17, yc - h / 2 - .01, z), (x + .17, yc - h / 2 - .01, z + .5), .07, .016, 'paint', .003, (0, 1, 0), 'edge'); K.bar((x + .17, yc - h / 2 - .02, z), (x - .17, yc - h / 2 - .02, z + .5), .07, .016, 'paint', .003, (0, 1, 0), 'edge'); [K.bolt((x + q * .17, yc - h / 2 - .02, z), (0, -1, 0), dome=True, seg=8, r=.026, h=.02) for q in (-1, 1)]
    else:
        K.box((w, T, 8.0), (x, yc - h / 2, 0), 'paint', .006, None, 'edge'); K.box((w, T, 8.0), (x, yc + h / 2, 0), 'paint', .006, None, 'edge'); K.box((T, h, 8.0), (x, yc, 0), 'paint', .004)
        for z in (-2.2, -.0, 2.2): K.box((w - .03, h - .04, .02), (x, yc, z), 'paint', .004)
        if st == 'B': [K.box((.05, .10, 7.98), (x + q * .13, yc - h / 2 - .06, 0), 'paint', .006, None, 'edge') for q in (-1, 1)]
    K.box((.62, .05, 1.0), (x, yc - h / 2 - .045, -4.0 + .5), 'paint2', .012, None, 'edge'); K.box((.62, .05, .5), (x, yc - h / 2 - .045, 3.75), 'paint2', .012, None, 'edge')
    for z in (-3.85, -3.6, -3.35, -3.1, 3.65, 3.88):
        for q in (-.22, .22): K.bolt((x + q, yc - h / 2 - .07, z), (0, -1, 0), dome=riv, seg=8 if riv else 6, r=.036, h=.03)
    for z in (-3.6, 2.9): K.bar((x, yc, z), (x, 0, z), .2, .26, 'paint2', .01, (0, 0, 1), 'edge')      # stubs back to the concrete
    # girder under the catwalk, catwalk deck, handrail. Deck top at -4.35
    zt = -4.35; y0, y1 = -1.68, -2.92
    if st == 'A':
        for z in (-4.55, -4.98): K.box((COL_P, .16, .10), (0, -1.66, z), 'galv', .008)
        for i in range(8): u = -CW + i * COL_P / 8; s2 = .43 if i % 2 else -.43; K.bar((u, -1.66, -4.765 - s2 / 2), (u + COL_P / 8, -1.66, -4.765 + s2 / 2), .06, .06, 'galv', .006, (0, 1, 0))
    elif st == 'B':
        K.hbeam((-CW, -1.66, -4.76), (CW, -1.66, -4.76), .24, .52, 'paint', .03)
        for i in range(6): K.box((.02, .22, .46), (-CW + (i + .5) * COL_P / 6, -1.66, -4.76), 'paint', .004)
    else:
        for z in (-4.52, -5.0): K.box((COL_P, .2, .09), (0, -1.66, z), 'paint', .008, None, 'edge')
        for i in range(12): u = -CW + i * COL_P / 12; s2 = .4 if i % 2 else -.4; K.bar((u, -1.77, -4.76 - s2 / 2), (u + COL_P / 12, -1.77, -4.76 + s2 / 2), .07, .014, 'paint', .003, (0, 1, 0)); K.bolt((u, -1.78, -4.76 - s2 / 2), (0, -1, 0), dome=True, seg=8, r=.028, h=.02)
    K.box((COL_P, .07, .16), (0, y1, zt - .06), 'galv' if st == 'A' else 'paint', .008, None, 'edge' if st != 'A' else None); K.box((COL_P, .06, .12), (0, y0 + .03, zt - .05), 'galv' if st == 'A' else 'paint', .008)
    for i in range(5): u = -CW + (i + .5) * COL_P / 5; K.box((.05, y0 - y1, .09), (u, (y0 + y1) / 2, zt - .085), 'dark', .005)
    if st == 'C':
        for i in range(8): K.box((COL_P / 8 - .012, y0 - y1 - .06, .012), (-CW + (i + .5) * COL_P / 8, (y0 + y1) / 2, zt - .01 + .004 * (i % 2)), 'dark', .002)
    else:
        for i in range(108): K.box((.007, y0 - y1 - .06, .034), (-CW + (i + .5) * COL_P / 108, (y0 + y1) / 2, zt - .02), 'grate', .001)
        for i in range(9): K.box((COL_P, .008, .02), (0, y1 + .1 + i * .13, zt - .012), 'grate', .001)
    rail = 'galv' if st == 'A' else 'haz' if (st == 'B' and var % 3 == 0) else 'paint'; pm = 'galv' if st == 'A' else 'paint'
    for i in range(4):
        u = -CW + .02 + i * COL_P / 4; K.cyl((u, y1 - .03, zt - .2), (u, y1 - .03, zt + 1.08), .024, pm, 8, .004); K.box((.1, .02, .14), (u, y1 - .045, zt - .09), pm, .004)
    for z, r in ((1.08, .026), (.56, .018)): K.cyl((-CW, y1 - .03, zt + z), (CW, y1 - .03, zt + z), r, pm, 8, .003)
    K.box((COL_P, .012, .13), (0, y1 - .005, zt + .07), 'haz' if var % 4 == 1 else pm, .003)
    # cable tray and cables along the row, behind the columns
    K.box((COL_P, .03, .1), (0, -.42, 3.42), 'galv', .004); K.box((COL_P, .03, .1), (0, -.98, 3.42), 'galv', .004)
    for i in range(13): K.box((.04, .54, .02), (-CW + (i + .5) * COL_P / 13, -.7, 3.38), 'galv', .003)
    for i in range(7):
        r = float(g.uniform(.018, .042)); y = -.52 - i * .062; ph = g.uniform(0, 6.28, 3); xs = np.linspace(-CW, CW, 14); K.tube([(u, y + .02 * math.sin(TAU * u / COL_P + ph[0]), 3.40 + r + .012 * math.sin(2 * TAU * u / COL_P + ph[1])) for u in xs], r, 'cable', 6)
    # pipes with flanges along the row
    for (y, z, r, m) in ((-.3, -3.72, .10, 'paint2'), (-.32, -3.98, .06, 'galv'), (-.27, 3.80, .075, 'paint')):
        K.cyl((-CW, y, z), (CW, y, z), r, m, 14, .001, caps=False); u = float(g.uniform(-2.6, 2.6)); K.cyl((u - .03, y, z), (u + .03, y, z), r * 1.7, m, 14, .006); [K.box((.05, .34, .05), (q, y / 2, z - r - .03), 'dark', .005) for q in (-1.9, 1.9)]
    # conduits up the column and a box on it
    sd = 1 if g.random() < .5 else -1
    for i in range(int(g.integers(2, 5))):
        u = x + sd * (.26 + .07 * i); top = float(g.uniform(1.4, 3.3)); K.tube([(u, -1.25, -4), (u, -1.25, top - .3), (u, -1.05, top), (u, -.6, 3.36)], .019, 'galv', 6, .14)
    bz = float(g.uniform(-.7, .9)); K.box((.34, .2, .46), (x, yc - h / 2 - .13, bz), 'paint2' if var % 2 else 'galv', .015, None, 'edge'); K.box((.28, .02, .4), (x, yc - h / 2 - .24, bz), 'paint2' if var % 2 else 'galv', .006); K.tube([(x + .08, yc - h / 2 - .13, bz - .23), (x + .08, yc - h / 2 - .13, bz - .6), (x + .1, yc - h / 2 - .02, bz - 1.0), (x + .1, yc - h / 2 - .02, -3.0)], .017, 'cable', 6, .15)
    # chalk tallies left by the people who check the bolts
    for gx in range(int(g.integers(1, 4))):
        bx0, bz0 = x - .12 + .0 * gx, float(g.uniform(1.2, 1.5)) - .24 * gx
        for i in range(5): K.box((.012, .002, .13 + float(g.uniform(-.02, .02))), (bx0 + i * .045, yc - h / 2 - .036, bz0), 'chalk', .001, rot_y(float(g.uniform(-.08, .08))))
        K.box((.27, .002, .012), (bx0 + .09, yc - h / 2 - .038, bz0), 'chalk', .001, rot_y(.45))
    # things that differ
    kind = var % 6
    if kind == 0:       # ladder up to the next catwalk
        u = CW - .62
        for q in (-.21, .21): K.box((.05, .02, 8.0), (u + q + .0, -1.2, 0), pm, .004)
        for i in range(27): K.cyl((u - .21, -1.2, -3.95 + i * .295), (u + .21, -1.2, -3.95 + i * .295), .013, pm, 6, .002)
    if kind == 1:       # valve wheel on a riser
        u = -2.35; K.cyl((u, -.45, -4), (u, -.45, -2.75), .09, 'paint2', 12); K.ring([(.19 + .022 * math.cos(q), .022 * math.sin(q)) for q in np.arange(6) * TAU / 6], 'red', 24, c=(u, -.95, -3.35), smooth=True); K.cyl((u, -.45, -3.35), (u, -.98, -3.35), .028, 'bare', 8); [K.bar((u, -.95, -3.35), (u + .19 * math.cos(q), -.95, -3.35 + .19 * math.sin(q)), .02, .02, 'red', .003, (0, 1, 0)) for q in (.5, 2.6, 4.7)]
    if kind == 2:       # hanging loop of hose and a chain hoist hook
        xs = np.linspace(-2.7, -.6, 14); K.tube([(u, -1.75, -3.3 - .75 * (1 - ((u + 1.65) / 1.05) ** 2)) for u in xs], .035, 'cable', 8)
    if kind == 3:       # cabinet on the catwalk, person size
        K.box((.8, .4, 1.75), (2.15, -1.02, zt + .95), 'paint2', .02, None, 'edge'); K.box((.36, .03, 1.6), (1.95, -1.235, zt + .95), 'paint2', .012, None, 'edge'); K.box((.36, .03, 1.6), (2.35, -1.235, zt + .95), 'paint2', .012, None, 'edge'); K.cyl((2.12, -1.24, zt + .95), (2.12, -1.31, zt + .95), .02, 'bare', 8)
    if kind == 4:       # drum of oil and a jerry can
        K.cyl((-2.2, -2.05, zt), (-2.2, -2.05, zt + .88), .29, 'red' if var % 4 else 'paint2', 20, .015); [K.ring([(.29, -.015), (.305, 0), (.29, .015)], 'dark', 20, 'Z', c=(-2.2, -2.05, zt + z)) for z in (.3, .6)]
    if kind == 5:       # rolled chain hung on the rail
        for i in range(5): xs = np.linspace(0, 1, 10); r0 = .22 + .05 * i; K.tube([(1.0 + i * .06, y1 - .06, zt + 1.08 - r0 * 2.4 * math.sin(math.pi * q)) if False else (1.0 + i * .05 + .16 * math.cos(math.pi * q), y1 - .07, zt + 1.1 - r0 * 2.0 * math.sin(math.pi * q)) for q in xs], .016, 'dark', 5)
    # lamp arm: under the deck above, then up in front of its handrail
    zz = 3.47; e1, e2, e3 = (0, -3.28, zz), (0, -4.1, HZ + .05), (0, HY - .06, HZ + .05)
    if st == 'A':
        for p, q in (((0, -1.6, zz), e1), (e1, e2), (e2, e3)): K.bar(p, q, .09, .11, 'galv', .01)
        K.bar((0, -1.7, 3.05), (0, -2.9, zz), .06, .06, 'galv', .008); [K.box((.13, .2, .17), p, 'galv', .01) for p in (e1, e2)]
    elif st == 'B':
        for p, q in (((0, -1.6, zz), e1), (e1, e2), (e2, e3)): K.hbeam(p, q, .11, .14, 'paint', .015)
        K.bar((0, -1.7, 2.95), (0, -3.0, zz), .07, .07, 'paint', .008, edge='edge'); [K.box((.03, .3, .26), p, 'paint', .004) for p in (e1, e2)]
    else: K.tube([(0, -1.6, zz), e1, e2, (0, HY, HZ + .06), (0, HY, HZ - .03)], .042, 'paint', 10, .22); K.tube([(0, -1.65, 2.8), (0, -2.3, 2.95), (0, -3.0, zz)], .025, 'paint', 8, .5)
    K.tube([(.05, -1.6, zz + .09), (.05, -3.25, zz + .09), (.05, -4.1, HZ + .13), (.05, HY + .1, HZ + .13), (0, HY, HZ - .05)], .013, 'cable', 5, .12)
    return K.mesh(f'cell{st}{var}')

def flamedrop(K, p, h=.16, r=.045):
    K.ring([(.003, h), (r * .35, h * .72), (r * .8, h * .42), (r, h * .2), (r * .7, h * .04), (.003, 0)], 'flame', 10, 'Z', c=p, closed=False, smooth=True)

def cell_old(st, var):
    """the levels before electricity. Same places for drum, lamp and walkway, other hands: D cast iron, E bronze and timber, F hewn rock"""
    K = Kit(); g = rng('old', st, var); TAU = 2 * math.pi; wall = {'D': 'brick', 'E': 'ashlar', 'F': 'rock'}[st]; met = {'D': 'iron', 'E': 'bronze', 'F': 'timber'}[st]
    n = 40; a = np.arange(n) * TAU / n; rr = 3.0 + (g.normal(0, .05, n) if st == 'F' else 0); ci = np.stack([rr * np.cos(a), np.zeros(n), rr * np.sin(a)], 1); k = np.maximum(np.abs(np.cos(a)) / CW, np.abs(np.sin(a)) / 4.0); sq = np.stack([np.cos(a) / k, np.zeros(n), np.sin(a) / k], 1); cor = [np.array([sx * CW, 0, sz * 4.0]) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))]; j = np.arange(n); jj = (j + 1) % n
    tri = [(n + int((math.atan2(c[2], c[0]) % TAU) / TAU * n), n + (int((math.atan2(c[2], c[0]) % TAU) / TAU * n) + 1) % n, 2 * n + q) for q, c in enumerate(cor)]; K.put(np.concatenate([ci, sq, cor]), [np.stack([j, jj, jj + n, j + n], 1), np.array(tri)], wall); K.ring([(2.98, 1.2), (2.98, 0)], wall, 40, closed=False)
    zt = -4.35; y0, y1 = -.05, -2.4
    if st == 'D':
        K.ring([(2.75, .9), (2.75, -.66), (2.80, -.80), (2.92, -.86), (3.04, -.82), (3.08, -.72), (3.05, -.62), (3.12, -.55), (3.12, -.42), (3.04, -.36), (3.02, .02)], met, 72, closed=False, smooth=True)
        for i in range(16): K.bolt(polar(3.08, (i + .5) * TAU / 16, -.42), (0, -1, 0), met, .06, .05, 8, True)
        for sx in (-1, 1):
            x = sx * 1.8; K.box((.34, 3.5, .14), (x, -1.75, -2.5), met, .02); q = np.linspace(0, math.pi / 2, 9); pr = [(0., -2.56), (-3.4, -2.56), (-3.4, -2.68)] + [(-3.3 + 3.1 * math.sin(w) , -3.95 + 1.25 * math.cos(w)) for w in q] + [(0., -3.95)]; m = len(pr); v = np.array([(x + o, y, z) for o in (-.05, .05) for y, z in pr]); K.put(v, [np.arange(m)[None], np.arange(m)[::-1][None] + m, np.array([(i, i + m, (i + 1) % m + m, (i + 1) % m) for i in range(m)])], met)
            for yy in (-.8, -2.9): K.cyl((x, yy - .3, -2.12), (x, yy + .3, -2.12), .28, 'bare', 20, .02); [K.box((.3, .1, .42), (x, yy + q, -2.26), met, .02) for q in (-.4, .4)]
        x = -CW; K.cyl((x, -1.3, -4), (x, -1.3, 4), .15, met, 16, .001, caps=False); [K.ring([(.15, -.10), (.2, -.07), (.24, 0), (.2, .07), (.15, .10)], met, 16, 'Z', c=(x, -1.3, z), smooth=True) for z in (-3.9, -3.2, 0., 3.0)]
        K.hbeam((-CW, -1.3, -4.7), (CW, -1.3, -4.7), .3, .5, met, .04); K.box((COL_P, y0 - y1, .05), (0, (y0 + y1) / 2, zt - .03), met, .005)
        for i in range(8): u = -CW + (i + .5) * COL_P / 8; K.cyl((u, y1 + .05, zt), (u, y1 + .05, zt + .98), .02, met, 6, .002); K.ring([(.003, .06), (.035, .035), (.035, -.02), (.02, -.05)], met, 8, 'Z', c=(u, y1 + .05, zt + 1.0), closed=False, smooth=True)
        K.box((COL_P, .05, .03), (0, y1 + .05, zt + .93), met, .006); K.box((COL_P, .03, .03), (0, y1 + .05, zt + .45), met, .006)
        # gas pipe with a swan neck and a glass lantern
        K.cyl((-CW, -.2, 3.3), (CW, -.2, 3.3), .05, met, 10, .001, caps=False); K.tube([(0, -.2, 3.3), (0, -2.6, 3.4), (0, -4.0, 4.25), (0, HY, 4.25), (0, HY, 3.96)], .028, met, 8, .5); K.ring([(.02, 4.0), (.1, 3.96), (.17, 3.88), (.16, 3.86)], met, 6, 'Z', c=(0, HY, 0), closed=False)
        for i in range(6): w = i * TAU / 6; K.bar((.155 * math.cos(w), HY + .155 * math.sin(w), 3.87), (.10 * math.cos(w), HY + .10 * math.sin(w), 3.48), .012, .012, met, .002)
        K.cyl((0, HY, 3.44), (0, HY, 3.48), .11, met, 6, .005); flamedrop(K, (0, HY, 3.53), .26, .075)
    elif st == 'E':
        for i in range(22):     # wedge stones round the mouth, no two the same
            w = (i + .5) * TAU / 22; K.box((.5 + float(g.uniform(-.06, .08)), .5 + float(g.uniform(-.06, .06)), .80), polar(3.03, w, -.12), 'ashlar', .04, rot_y(w) )
        K.ring([(2.74, .8), (2.74, -.46), (2.80, -.52), (2.92, -.5), (2.94, -.4)], met, 64, closed=False, smooth=True)
        for sx in (-1, 1):
            x = sx * 1.8; K.box((.42, 4.2, .42), (x, -1.4, -2.75), 'timber', .03); K.bar((x, -.1, -4.0), (x, -2.7, -2.9), .32, .32, 'timber', .03); [K.box((.46, .12, .46), (x, y, -2.75), met, .015) for y in (-3.3, -1.7, -.4)]
            for yy in (-.9, -2.8): K.cyl((x, yy - .28, -2.2), (x, yy + .28, -2.2), .26, met, 18, .02); [K.box((.26, .1, .36), (x, yy + q, -2.36), met, .02) for q in (-.36, .36)]
        K.box((.7, .6, 8.0), (-CW, -.25, 0), 'ashlar', .05)
        for i in range(9): K.box((COL_P - .02, .25, .07), (0, y1 + .16 + i * .265, zt - .04 + float(g.uniform(-.008, .008))), 'timber', .01)
        for u in (-2.9, -.97, .97, 2.9): K.box((.12, .12, 1.15), (u, y1 + .08, zt + .5), 'timber', .015); K.box((.18, 2.3, .2), (u, -1.2, zt - .17), 'timber', .02)
        xs = np.linspace(-CW, CW, 29); K.tube([(u, y1 + .08, zt + .98 - .11 * abs(math.sin(math.pi * (u + .97) / 1.94))) for u in xs], .022, 'rope', 6)
        K.bar((0, -.4, 3.2), (0, -5.45, 4.35), .16, .18, 'timber', .02); [K.cyl((q, HY, 3.62), (0, HY, 4.2), .008, 'dark', 4, .001) for q in (-.12, .12)]; K.ring([(.003, 3.46), (.09, 3.48), (.15, 3.55), (.16, 3.6), (.14, 3.59), (.003, 3.55)], met, 16, 'Z', c=(0, HY, 0), closed=False, smooth=True); flamedrop(K, (0, HY - .1, 3.59), .24, .06); flamedrop(K, (.07, HY + .06, 3.59), .2, .05)
    else:
        for i in range(18): w = (i + .5) * TAU / 18; K.box((.55 + float(g.uniform(-.15, .2)), .4 + float(g.uniform(-.1, .2)), 1.0), polar(3.12 + float(g.uniform(-.04, .06)), w, -.02), 'rock', .1, rot_y(w))
        for sx in (-1, 1): K.box((.7, 4.4, .7), (sx * 1.85, -1.4, -2.85), 'rock', .12); K.box((.8, 1.8, 1.3), (sx * 1.85, -.6, -3.6), 'rock', .2)
        K.box((COL_P + .1, 1.7, .5), (0, -.75, zt - .25), 'rock', .1); K.box((1.0, .9, 8.1), (-CW, -.2, 0), 'rock', .18)
        K.cyl((0, .1, 2.9), (0, -5.35, 3.6), .07, 'timber', 8, .02); K.ring([(.003, 3.46), (.13, 3.5), (.22, 3.62), (.2, 3.62), (.003, 3.54)], 'dark', 14, 'Z', c=(0, HY, 0), closed=False, smooth=True); [flamedrop(K, (q, HY + w, 3.6), h, r) for q, w, h, r in ((0, 0, .36, .09), (.07, .03, .24, .06), (-.07, -.04, .2, .055))]
    return K.mesh(f'cell{st}{var}')

def lamphead(k, lit, lens=None):
    """k = kind of lamp (life.kind(decade)); origin = where it hangs from the arm"""
    K = Kit(); life.lampmesh(K, k, lens or ('lens' if lit else 'dead')); return K.mesh(f'lamp_{k}{int(lit)}{lens or ""}')

# ================================================================== numbers on the bumper plates
def _strokes(d):
    """stand-in digits: centre lines in a box 1 wide (0.62) and 1 high"""
    w = .30; arc = lambda cx, cz, rx, rz, a0, a1, n=14: [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + rz * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    return {'0': [arc(0, .2, w, .3, 0, 180) + arc(0, -.2, w, .3, 180, 360) + [(w, .2)]], '1': [[(-.17, .33), (.03, .5), (.03, -.5)]], '2': [arc(0, .2, w, .3, 165, -35) + [(-w, -.5), (w, -.5)]], '3': [arc(0, .25, w * .93, .25, 155, -90) , arc(0, -.24, w, .26, 90, -155)], '4': [[(.12, -.5), (.12, .5), (-w, -.2), (w + .03, -.2)]], '5': [[(w * .9, .5), (-w * .8, .5), (-w * .9, .06)] + arc(0, -.18, w, .32, 140, -150)],
            '6': [arc(0, .2, w, .3, 30, 180) + [(-w, -.2)], arc(0, -.2, w, .3, 0, 360, 24)], '7': [[(-w, .5), (w, .5), (-.06, -.5)]], '8': [arc(0, .255, w * .88, .245, 0, 360, 24), arc(0, -.245, w, .255, 0, 360, 24)], '9': [arc(0, .2, w, .3, 0, 360, 24), [(w, .2)] + arc(0, -.2, w, .3, 0, -150)]}[d]

def stamp_year(K, year, y, face='plate'):
    """stand-in: raised-edge grooves drawn as thin strips on the plate"""
    x0 = -1.5 * .86
    for i, ch in enumerate(str(year)):
        for ln in _strokes(ch):
            P = np.array([(x0 + i * .86 + u * 1.05, 0, v * 1.5 * .92) for u, v in ln]); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; Nn = np.stack([-T[:, 2], 0 * T[:, 0], T[:, 0]], 1); n = len(P); j = np.arange(n - 1)
            for (o0, o1, d0, d1, m) in ((-.085, .085, -.002, -.002, 'groove'), (.085, .115, -.003, -.02, 'burr'), (-.115, -.085, -.02, -.003, 'burr')):
                v = np.concatenate([P + Nn * o0 + (0, y + d0, 0), P + Nn * o1 + (0, y + d1, 0)]); K.put(v, np.stack([j, j + 1, j + 1 + n, j + n], 1), m)

def stamped(K, text, y):
    """the drum builder's numerals, stamped 7 cm deep into a flat disc of 2.18 m"""
    from parts import drum; from mathutils.geometry import delaunay_2d_cdt
    import inspect, zlib; key = zlib.crc32((inspect.getsource(drum._paths) + 'v1').encode()); store = f'{ROOT}/assets/well/{text}_{key:08x}.npz'
    prof = [(.030, 0), (.006, -.009), (-.002, -.002), (-.036, .063), (-.056, .07)]; P, H, E, n = [], [], [], 0
    if os.path.exists(store): z = np.load(store); return _stampput(K, z['V'].astype(float) + (0, y, 0), z['F'], z['h'])
    def ring(p, h):
        nonlocal n
        k = len(p); i = np.arange(k); P.append(p); H.append(np.full(k, h)); E.append(np.stack([n + i, n + (i + 1) % k], 1)); n += k
    for i, ch in enumerate(text):
        for li, p, u in drum.digit_loops(ch, [d for d, h in prof], .055): ring(p + (((i - (len(text) - 1) / 2) * drum.PITCH), 0), prof[li][1])
    a = np.arange(96) * 2 * math.pi / 96; ring(np.stack([2.18 * np.cos(a), 2.18 * np.sin(a)], 1), 0.); P, H, E = np.concatenate(P), np.concatenate(H), np.concatenate(E)
    vo, _, fo, ov, _, _ = delaunay_2d_cdt([Vector(p) for p in P.tolist()], E.tolist(), [], 1, 1e-7); ix = np.array([o[0] if o else 0 for o in ov]); V = np.array([(v.x, H[k], v.y) for v, k in zip(vo, ix)]); F = np.array([tuple(f) for f in fo]); h = H[ix][F]
    os.makedirs(os.path.dirname(store), exist_ok=True); tmp = f'{store[:-4]}.{os.getpid()}.tmp.npz'; np.savez(tmp, V=V.astype(np.float32), F=F.astype(np.int32), h=h.astype(np.float32)); os.replace(tmp, store); _stampput(K, V + (0, y, 0), F, h)

def _stampput(K, V, F, h):
    lo, hi = h.max(1) > .002, h.min(1) < -.0015
    for sel, m in ((lo, 'groove'), (hi & ~lo, 'burr'), (~lo & ~hi, 'plate')):
        if sel.any(): K.put(V, F[sel], m)

def plate(year):
    """the bumper disc: origin on the axis at the wall face, its front at y = .3"""
    K = Kit(); y = .3
    try: stamped(K, str(year), y); ok = True
    except Exception as e: print('stand-in digits', e); ok = False
    K.ring([(0.001 if not ok else 2.18, y), (2.18, y), (2.22, y - .05), (2.62, y - .05), (2.68, y + .02), (2.68, y + .3)], 'plate', 96, closed=False); K.circle_bolts(2.42, y - .05, 24, r=.05, h=.045); K.ring([(2.05, y), (2.08, y - .018), (2.11, y)], 'burr', 96, closed=False)
    if not ok: stamp_year(K, year, y)
    return K.mesh(f'plate{year}')

# ================================================================== between the halves: the rail slot, and the walls left and right
def slot(st, var):
    K = Kit(); g = rng('slot', st, var); D = 2.6; pm = 'galv' if st == 'A' else 'paint'
    K.put([(-3, D, -4), (3, D, -4), (3, D, 4), (-3, D, 4)], np.array([(0, 1, 2, 3)]), 'concrete')
    for sx in (-1, 1):
        K.put([(sx * 3, 0, -4), (sx * 3, D, -4), (sx * 3, D, 4), (sx * 3, 0, 4)], np.array([(0, 1, 2, 3)]), 'concrete'); K.box((.16, .5, 8.0), (sx * 2.94, -.1, 0), 'paint2', .015, None, 'edge')
        K.hbeam((sx * 1.45, .55, -4), (sx * 1.45, .55, 4), .5, .7, 'paint', .05, (0, 1, 0)); K.box((.34, .16, 8.0), (sx * 1.45, .12, 0), 'bare', .01)
        for i in range(32):
            z = -4 + (i + .5) * .25; v = np.array([(sx * 1.45 + a, b, z + c) for a in (-.17, .17) for b, c in ((.05, -.105), (-.09, -.05), (-.09, .05), (.05, .105))]); K.put(v, [np.array([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)]), np.array([(3, 2, 1, 0), (4, 5, 6, 7)])], 'bare')
        for z in (-3, -1, 1, 3): K.box((.8, .3, .22), (sx * 1.45, 1.0, z), 'paint2', .02, None, 'edge'); [K.bolt((sx * 1.45 + q, .27, z), (0, -1, 0), r=.04, h=.035) for q in (-.21, .21)]
        K.tube([(sx * 2.5, D - .25, -4), (sx * 2.5, D - .25, 4)], .12, 'paint2', 12); K.tube([(sx * 2.15, D - .15, -4), (sx * 2.15, D - .15, 4)], .05, 'galv', 8)
    for z in (-3.6, .4): K.hbeam((-3, 1.5, z), (3, 1.5, z), .2, .3, 'paint', .025)
    # energy chain that follows the lift, in its gutter
    for i in range(40): z = -4 + (i + .5) * .2; K.box((.46, .24, .17), (.45, 1.1, z), 'dark', .02); K.box((.5, .05, .06), (.45, .96, z), 'galv', .005)
    # caged ladder
    for q in (-.23, .23): K.box((.06, .02, 8.0), (-.55 + q, .9, 0), pm, .004)
    for i in range(27): K.cyl((-.78, .9, -3.95 + i * .295), (-.32, .9, -3.95 + i * .295), .014, pm, 6, .002)
    for i in range(6): a = np.linspace(0, math.pi, 10); K.tube([(-.55 + .36 * math.cos(q), .85 - .68 * math.sin(q), -3.4 + i * 1.33) for q in a], .016, pm, 5)
    for q in (.45, 1.1, 1.57, 2.04, 2.7): K.box((.03, .008, 8.0), (-.55 + .36 * math.cos(q), .85 - .68 * math.sin(q), 0), pm, .002)
    K.box((.4, .16, .55), (2.0, D - .1, float(g.uniform(-2, 2))), 'galv', .015)
    return K.mesh(f'slot{st}{var}')

def flank(width, var, name, st='A'):
    """8 m of a plain wall of the Well (side wall or cut corner), local x along it, -Y into the Well"""
    K = Kit(); g = rng('flank', name, var, st); W = width / 2; pm = {'D': 'iron', 'E': 'timber', 'F': 'timber'}.get(st, 'galv'); TAU = 2 * math.pi; wm = {'D': 'brick', 'E': 'ashlar', 'F': 'rock'}.get(st, 'concrete')
    nx = max(2, int(width)); xs = np.linspace(-W, W, nx + 1); zs = np.linspace(-4, 4, 9); v = np.array([(x, 0, z) for z in zs for x in xs]); a = np.arange(8)[:, None] * (nx + 1) + np.arange(nx)[None]; K.put(v, np.stack([a, a + 1, a + nx + 2, a + nx + 1], -1).reshape(-1, 4), wm)
    ribs = list(np.arange(-W + 1.2, W, 10.4)) if width > 20 else [-W + .4, W - .4]
    for u in ribs: K.box((.7, .5, 8.0), (u, -.22, 0), wm, .05)
    if var % 3 != 1: K.box((width, .36, .42), (0, -.17, -3.72), wm, .04)
    def lampat(u, z, y=-.42, w=9.0):
        K.cyl((u, y + .3, z), (u, y + .1, z), .09, 'paint2', 12, .01); K.ring([(.004, y - .14), (.05, y - .13), (.078, y - .08), (.08, y + .1)], 'warm', 14, closed=False, c=(u, 0, z), smooth=True); K.ring([(.1, y - .02), (.106, y - .014), (.1, y - .008)], 'dark', 14, c=(u, 0, z)); [K.tube([(u + .095 * math.cos(q), y + .1, z + .095 * math.sin(q)), (u + .09 * math.cos(q), y - .1, z + .09 * math.sin(q)), (u, y - .16, z)], .006, 'dark', 4) for q in np.arange(4) * TAU / 4]; K.pools.append(((u, y - .25, z), w * .38))
    def duct(u, r):
        K.cyl((u, -r - .5, -4), (u, -r - .5, 4), r, 'galv', 32, .001, caps=False); [K.ring([(r, -.03), (r + .06, -.03), (r + .06, .03), (r, .03)], 'galv', 32, 'Z', c=(u, -r - .5, z)) for z in (-3.0, -.4, 2.2)]; [K.box((r * 2.5, r + .5, .08), (u, -(r + .5) / 2, z + .2), 'paint2', .01) for z in (-3.0, 2.2)]
    def pipes(u, n):
        for i in range(n): q = float(g.uniform(.045, .12)); K.cyl((u, -.35, -4), (u, -.35, 4), q, ('paint2', 'galv', 'paint')[int(g.integers(3))], 12, .001, caps=False); z = float(g.uniform(-3, 3)); K.cyl((u, -.35, z - .03), (u, -.35, z + .03), q * 1.7, 'galv', 12, .005); u += q + .16
        for z in (-2.6, 1.4): K.box((n * .28, .08, .08), (u - n * .14 - .1, -.2, z), 'dark', .008)
    def ladder(u):
        [K.box((.05, .02, 8.0), (u + q, -.75, 0), pm, .004) for q in (-.22, .22)]; [K.cyl((u - .22, -.75, -3.95 + i * .295), (u + .22, -.75, -3.95 + i * .295), .013, pm, 6, .002) for i in range(27)]
        for i in range(6): a = np.linspace(0, math.pi, 10); K.tube([(u + .36 * math.cos(q), -.78 - .68 * math.sin(q), -3.4 + i * 1.33) for q in a], .016, pm, 5)
        for q in (.45, 1.1, 1.57, 2.04, 2.7): K.box((.03, .008, 8.0), (u + .36 * math.cos(q), -.78 - .68 * math.sin(q), 0), pm, .002)
        for z in (-3, 0, 3): [K.box((.04, .75, .04), (u + q, -.37, z), pm, .004) for q in (-.22, .22)]
    def tray(u, w):
        for q in (-1, 1): K.box((.03, .1, 8.0), (u + q * w / 2, -.3, 0), 'galv', .004)
        for i in range(16): K.box((w, .02, .04), (u, -.27, -3.75 + i * .5), 'galv', .003)
        for i in range(int(w / .07)): r = float(g.uniform(.016, .034)); ph = g.uniform(0, 6.28); K.tube([(u - w / 2 + .05 + i * .065 + .012 * math.sin(TAU * z / 8 + ph), -.32 - r, z) for z in np.linspace(-4, 4, 9)], r, 'cable', 5)
    def door(u, k):
        z = -3.4; K.box((3.4, 1.7, .12), (u, -.95, z), 'grate', .01); [K.box((.1, 1.7, .22), (u + q, -.95, z - .15), 'paint', .01) for q in (-1.6, 0, 1.6)]; [K.bar((u + q, -.1, z - 1.3), (u + q, -1.6, z - .15), .08, .08, 'paint', .01) for q in (-1.6, 1.6)]
        for q in np.linspace(-1.68, 1.68, 4): K.cyl((u + q, -1.78, z), (u + q, -1.78, z + 1.1), .024, pm, 8, .004)
        for zz in (1.1, .55): K.tube([(u - 1.68, -.1, z + zz), (u - 1.68, -1.78, z + zz), (u + 1.68, -1.78, z + zz), (u + 1.68, -.1, z + zz)], .024, pm, 8)
        K.box((1.3, .16, 2.3), (u, -.05, z + 1.2), 'paint2', .02, None, 'edge'); K.box((1.02, .1, 2.08), (u, -.12, z + 1.12), ('paint', 'paint2', 'galv', 'red')[k], .02, None, 'edge'); K.cyl((u + .36, -.17, z + 1.1), (u + .36, -.26, z + 1.1), .03, 'bare', 8); lampat(u + .1, z + 2.75, -.4, 11.)
    def cabinet(u):
        z = float(g.uniform(-2, 2)); K.box((1.3, .4, 1.7), (u, -.2, z), 'paint2', .02, None, 'edge'); [K.box((.6, .03, 1.5), (u + q, -.42, z), 'paint2', .01, None, 'edge') for q in (-.31, .31)]; [K.tube([(u + q, -.2, z + .85), (u + q, -.2, z + 2.0), (u + q + .4, -.1, 3.9)], .03, 'galv', 6, .2) for q in (-.4, -.2, 0.)]
    if st in 'DEF':      # old levels: a ladder, a pipe or two, beams, and flames in lines
        for u in ((W * .12,) if width < 20 else (-15, 8, 26)): ladder(u) if st == 'D' else [K.box((.09, .09, 8.0), (u + q, -.4, 0), 'timber', .01) for q in (-.28, .28)] + [K.cyl((u - .3, -.42, -3.8 + i * .4), (u + .3, -.42, -3.8 + i * .4), .025, 'timber', 6, .004) for i in range(20)]
        if st == 'D': [K.cyl((u, -.35, -4), (u, -.35, 4), r, 'iron', 14, .001, caps=False) for u, r in ((-W * .5, .22), (-W * .5 + .6, .1), (W * .4, .3))]
        else: [K.box((.4, .5, .4), (u, -.2, float(g.uniform(-3, 3))), wm if st == 'F' else 'timber', .05) for u in np.arange(-W + 2, W, 3.1)]
        for u in ((-W * .3, W * .55) if width < 20 else (-28, -14.2, 2.2, 14, 27)):
            z = .8 + float(g.uniform(-.1, .1)); K.bar((u, 0, z - .1), (u, -.5, z - .05), .05, .05, 'dark', .006); K.ring([(.003, -.06), (.07, -.04), (.1, .02), (.003, .0)], 'dark', 12, 'Z', c=(u, -.5, z), closed=False); flamedrop(K, (u, -.5, z), .24, .06); K.pools.append(((u, -.7, z + .15), 2.2))
        return K.mesh(f'{name}{st}{var}')
    # the vertical runs are the same in every storey of one wall, so they line up; the rest differs
    if width < 20:
        duct(-W * .52, .42); pipes(-W * .52 + 1.0, 4); ladder(W * .12); tray(W * .34, .5)
        if var % 4 == 0: door(W * .66, var // 4 % 3)
        elif var % 4 == 2: cabinet(W * .66)
        if var % 2 == 1: lampat(W * .12 + .75, 1.2)
    else:
        for u in (-24, 9.5): duct(u, .55)
        for u, n in ((-29, 5), (-7, 3), (20, 6)): pipes(u, n)
        for u in (-15, 26): ladder(u)
        for u, w in ((-18.5, .7), (3, .5), (30, .6)): tray(u, w)
        if var % 3 == 0: door(-11.5, 1); cabinet(14.)
        if var % 3 == 1: door(15.5, 0)
        if var % 3 == 2: cabinet(-12.)
        for u in ((-14.2, 26.8) if var % 2 else (2.2, -28.)): lampat(u, .8)
        for x0 in (-31, 0.5):
            if g.random() < .5: r = .11; z = float(g.uniform(-2, 2)); K.cyl((x0, -.62, z), (x0 + 9, -.62, z), r, 'paint', 12, .01); [K.box((.06, .6, .06), (x0 + q, -.3, z - .1), 'dark', .005) for q in (1, 4.5, 8)]
    return K.mesh(f'{name}{st}{var}')

# ================================================================== build
PAINT = {2020: (.30, .31, .315), 2010: (.23, .25, .262), 2000: (.13, .175, .205), 1990: (.30, .225, .095), 1980: (.115, .165, .135), 1970: (.26, .125, .06), 1960: (.15, .225, .21), 1950: (.17, .165, .115), 1940: (.15, .072, .048)}
def wallpaint(dec, nm):
    c = np.array(dict(cornR=(.13, .15, .15), cornL=(.15, .15, .135), sideR=(.14, .15, .155), sideL=(.155, .15, .14))[nm]); return .82 * c * float(rng('wallpaint', nm, dec).uniform(.85, 1.15)) + .18 * paint(dec, nm)
def style(dec): return 'A' if dec >= 2000 else 'B' if dec >= 1970 else 'C' if dec >= 1910 else 'D' if dec >= 1650 else 'E' if dec >= -600 else 'F'
NVAR = dict(A=12, B=12, C=12, D=4, E=4, F=4)
def paint(dec, *key):
    c = np.array(PAINT.get(dec, PAINT[2020] if dec > 2020 else (.075, .062, .052))); g = rng('paint', dec, *key)
    if g.random() < .09: c = np.array([(.20, .20, .195), (.10, .11, .115), (.22, .09, .05)][int(g.integers(3))])      # repainted or replaced
    return c * g.uniform(.78, 1.2) * (1 + g.normal(0, .025, 3))

S = {}
NV = 12      # different cells for each era
HOME26 = ('years', 'dive', 'stone', 'rise', 'new', 'up')
def lit(year, seg): return year <= 2025 or (year == 2026 and seg in HOME26)

def _tick(w, _t=[None]):
    import time; n = time.time(); print(f'[well] {w} {n - (_t[0] or n):.1f} s, {sum(len(m.vertices) for m in bpy.data.meshes) / 1e6:.2f} M points', flush=True); _t[0] = n

def build(seg='all', rows=None, drums=True, deep=None, lights=True, real=True, lamps_to=None):
    """rows = (first, last) decade with real lamps and real drums, for example (2070, 1980). deep = last decade built at all"""
    global LIGHTCOL; LIGHTCOL = LIGHT_DEEP if seg in ('dive', 'stone', 'rise') else LIGHT_TOP
    c = coll('well'); S.clear(); S.update(seg=seg, heads={}, lights={}); q = SEG.get(seg, SEG['well']); lamps_to = max((rows or q[0])[1], lamps_to or q[1]); rows = rows or q[0]; deep = q[2] if deep is None else deep
    ZFAKE[0] = row_z(lamps_to) - 4.6
    g = fakelamp(); g.nodes['zfake'].outputs[0].default_value = ZFAKE[0]; dynval(g, 'nodes["gain"].outputs[0].default_value'); S['gas'] = [g.nodes['gas'].outputs[0]]; dynval(g, 'nodes["gas"].outputs[0].default_value'); S['fake'] = g.nodes['gain'].outputs[0]; S['glow'] = []
    for m in ('lens', 'opal', 'milk'): nt = MAT(m).node_tree; [dynval(nt, f'nodes["{k}"].outputs[0].default_value') for k in ('glow', 'glowtop', 'deep', 'gas')]; S['gas'].append(nt.nodes['gas'].outputs[0]); S['glow'].append((nt.nodes['glow'].outputs[0], nt.nodes['glowtop'].outputs[0], nt.nodes['deep'].outputs[0]))
    nt = MAT('flame').node_tree; dynval(nt, 'nodes["deep"].outputs[0].default_value'); S['flames'] = nt.nodes['deep'].outputs[0]; S['w'] = {}; S['shaft'] = []
    top = 2110; grp = {}; heads = {}; plates = []
    for dec in range(top, deep - 1, -10):
        st = style(dec)
        for d in range(10):
            y = dec + d; v = int(rng('var', y).integers(NVAR[st])); grp.setdefault((st, v), []).append((Vector((col_x(d), WALL_Y, row_z(dec))), paint(dec, d), y)); on = lit(y, seg)
            if (rows[0] >= dec >= rows[1] and y <= 2026) or st in 'DEF': pass
            else: heads.setdefault((life.kind(dec), on), []).append(Matrix.Translation((col_x(d), WALL_Y + HY, row_z(dec) + HZ)))
            if not lit(y, seg) and y < 2110: plates.append(y)
    P = lambda cs, extra=None: dict(cr=[k[0] for k in cs], cg=[k[1] for k in cs], cb=[k[2] for k in cs])
    def src(name, me): o = add('src_' + name, me, c); return o
    _tick('start')
    for (st, v), L in grp.items(): scatter(f'cells_{st}{v}', src(f'cell{st}{v}', (cell_old if st in 'DEF' else cell)(st, v)), [Matrix.Translation(p) for p, _, _ in L], c, P([q for _, q, _ in L]))
    for (st, on), L in heads.items(): scatter(f'heads_{st}{int(on)}', src(f'head{st}{int(on)}', lamphead(st, on)), L, c, dict(cr=[.2] * len(L), cg=[.2] * len(L), cb=[.2] * len(L)))
    # last column on the right-hand edge of each half is the slot frame; the plates with the years to come
    _tick('cells')
    for y in plates:
        o = add(f'plate{y}', plate(y), c, (col_x(y % 10), WALL_Y, row_z(y)))
        if y == 2026: S['plate'] = dyn(o)
    _tick('plates')
    # lamps near the camera: one object each, because they swing
    me = {}
    for dec in range(min(rows[0], 2020), rows[1] - 1, -10):
        st = style(dec); k = life.kind(dec)
        for d in range(10):
            y = dec + d
            if y > 2026: heads_y = None
            on = lit(y, seg); key = (k, on)
            if y == 2026 and seg in ('swap', 'years'): on = True; key = (k, 26); S['on26'] = True
            if key not in me: me[key] = lamphead(k, on, 'lens26' if key[1] == 26 else None)
            p = Vector((col_x(d), WALL_Y + HY, row_z(dec) + HZ)); o = dyn(add(f'head{y}', me[key], c, p)); S['heads'][y] = o
            if on and lights and dec >= lamps_to:
                light_year(y, st, c)
        if dec == 2020 and S.get('on26'): nt = MAT('lens26').node_tree; em = next(n for n in nt.nodes if n.type == 'EMISSION'); S['em26'] = em.inputs[1]; dynval(nt, f'nodes["{em.name}"].inputs[1].default_value')
    _tick('lamps')
    if lights:          # the light each lamp draws in the haze; one material per row, so that it follows the lamps
        for y in S['lights']:
            dec = y // 10 * 10; q = cradle(y); o = shaft(f'shaft{y}', c, q + Vector((0, -1.25, 3.6)), q + Vector((0, -.75, -1)), 5.6, .35, 2.2, lightcol(q.z), {'A': .035, 'B': .024, 'C': .015}.get(style(dec), .01)); w = f'wellshaft{dec}' if y != 2026 else 'wellshaft2026'; own = o.data.materials[0]; keep = bpy.data.materials.get(w)
            if keep: o.data.materials[0] = keep; bpy.data.materials.remove(own); continue
            own.name = w; nt = own.node_tree; n = next(l.from_node for l in nt.links if l.to_node.type == 'EMISSION' and l.to_socket == l.to_node.inputs[1]); dynval(nt, f'nodes["{n.name}"].inputs[1].default_value'); S['shaft'].append((n.inputs[1], n.inputs[1].default_value, y))
    # slot, corners, sides
    for nm, mk, xy, rotz, n in (('slot', lambda st, v: slot(st, v), (0, WALL_Y), 0, 2), ('cornR', lambda st, v: flank(14.142, v, 'cornR', st), (40, 40), -math.pi / 4, 8), ('cornL', lambda st, v: flank(14.142, v + 10, 'cornL', st), (-40, 40), math.pi / 4, 8), ('sideR', lambda st, v: flank(70., v + 20, 'sideR', st), (45, 0), -math.pi / 2, 6), ('sideL', lambda st, v: flank(70., v + 30, 'sideL', st), (-45, 0), math.pi / 2, 6)):
        G = {}
        for i, dec in enumerate(range(top, deep - 1, -10)): G.setdefault((style(dec), int(rng(nm, dec).integers(n)) if nm != 'slot' else i % n), []).append((Matrix.Translation((*xy, row_z(dec))) @ Matrix.Rotation(rotz, 4, 'Z'), paint(dec, nm) if nm == 'slot' else wallpaint(dec, nm)))
        for (st, v), L in G.items(): scatter(f'{nm}_{st}{v}', src(f'{nm}{st}{v}', mk(st, v)), [m for m, _ in L], c, P([q for _, q in L]))
    if seg not in ('stone',): hall(seg, rows, deep, c)
    _tick('walls')
    props(c, rows)
    if drums: put_drums(seg, rows, deep, c, real)
    _tick('drums')
    if lights: general(seg, c)
    if seg in smear.SEGS and deep < 0: S['smear'] = smear.make(seg, c, LIGHT_TOP, LIGHT_DEEP)
    _tick('general')
    return c

def props(c, rows):
    """somebody works here: a chair, a thermos, a hard hat, a paper party hat on a valve, a tool box, buckets, coiled hose"""
    K = Kit(); TAU = 2 * math.pi
    def at(year, dx, dy=-2.35): p = cradle(year); return np.array([p.x + dx, WALL_Y + dy, p.z - 4.35])
    def chair(p):
        for sx in (-.2, .2): K.tube([p + (sx, -.22, 0), p + (sx, .18, .46), p + (sx, .26, .86)], .013, 'galv', 6, .05); K.tube([p + (sx * .9, .24, 0), p + (sx * .9, -.2, .45)], .013, 'galv', 6)
        K.box((.40, .38, .025), p + (0, -.02, .455), 'red', .008); K.box((.40, .02, .2), p + (0, .245, .76), 'red', .006)
    def thermos(p): K.cyl(p, p + (0, 0, .24), .045, 'enamel', 14, .006); K.cyl(p + (0, 0, .24), p + (0, 0, .31), .042, 'galv', 14, .008)
    def bucket(p): K.cyl(p, p + (0, 0, .29), .11, 'galv', 18, .004, .145, caps=True); K.tube([p + (.145 * math.cos(a), 0, .28 + .15 * math.sin(a) * .4) for a in np.linspace(0, math.pi, 9)], .004, 'dark', 4)
    def crate(p, w=.5, h=.34): K.box((w, .36, h), p + (0, 0, h / 2), 'paint2', .012, None, 'edge'); K.box((w * .9, .02, .05), p + (0, -.19, h * .75), 'bare', .004)
    def hat(p):          # hard hat hanging on a hook
        K.ring([(.004, -.15), (.06, -.14), (.105, -.10), (.125, -.04), (.13, 0), (.165, .012), (.166, .018), (.125, .012)], 'hatpaint', 20, c=p, closed=False, smooth=True)
    def party(p): K.cyl(p, p + (.03, -.05, .26), .085, 'paper', 20, .001, .004); K.ring([(.088, 0), (.094, .008), (.088, .016)], 'red', 20, 'Z', c=p)
    def valve(p): K.cyl(p + (0, .5, 0), p, .03, 'bare', 8); K.ring([(.19 + .022 * math.cos(q), .022 * math.sin(q)) for q in np.arange(6) * TAU / 6], 'red', 24, c=p, smooth=True); [K.bar(p, p + (.19 * math.cos(q), 0, .19 * math.sin(q)), .02, .02, 'red', .003, (0, 1, 0)) for q in (.5, 2.6, 4.7)]
    def coil(p): [K.tube([p + ((.26 + .015 * (i % 2)) * math.cos(a), (.26 + .015 * (i % 2)) * math.sin(a), .035 + .055 * i) for a in np.linspace(0, TAU * .98, 22)], .028, 'cable', 6) for i in range(4)]
    if rows[0] >= 2010 >= rows[1]: bucket(at(2018, -2.0)); coil(at(2013, -1.8)); coil(at(2017, -.6))
    if rows[0] >= 2000 >= rows[1]: coil(at(2008, .5)); bucket(at(2004, 1.6))
    if rows[0] >= 1990 >= rows[1]: chair(at(1998, 1.4)); bucket(at(1995, -.4)); coil(at(1994, -1.))
    if rows[0] >= 2020 >= rows[1]: crate(at(2028, -1.2), .8, .5); bucket(at(2028, 1.1)); hat(at(2029, .0, -3.0) + (0, 0, .92)); valve(at(2027, 2.2, -1.75) + (0, 0, 1.0))
    S['nooks'] = []; life.things(K, at, rows, S['nooks'])
    if rows[0] >= 2020 >= rows[1]: k = Kit(); life.bars2020(k); p = cradle(2020); K.take(k, None, (p.x, CAP_Y, p.z))
    if not K.V: return
    add('props', K.mesh('props'), c)

def hall(seg, rows, deep, c):
    """the wall opposite, ceiling with its girders, the collar of the hatch shaft, the crane runway, big hanging lamps"""
    top = 2110; G = {}
    for nm, w, xy, rz, n in (('sideR', 70., (0, -45), math.pi, 6), ('cornL', 14.142, (40, -40), -.75 * math.pi, 8), ('cornR', 14.142, (-40, -40), .75 * math.pi, 8)):
        for dec in range(top, deep - 1, -10): G.setdefault((nm, w, style(dec), int(rng('opp', nm, xy, dec).integers(n))), []).append((Matrix.Translation((*xy, row_z(dec))) @ Matrix.Rotation(rz, 4, 'Z'), wallpaint(dec, nm)))
    for (nm, w, st, v), L in G.items():
        o = bpy.data.objects.get(f'src_{nm}{st}{v}') or add(f'src_{nm}{st}{v}', flank(w, v + {'cornR': 0, 'cornL': 10, 'sideR': 20}[nm], nm, st), c); scatter(f'opp_{nm}{st}{v}_{len(L)}', o, [m for m, _ in L], c, {k: [q[i] for _, q in L] for i, k in enumerate(('cr', 'cg', 'cb'))})
    if seg not in ('well', 'fall', 'up', 'new', 'swap', 'rise', 'all'): return
    # ceiling slab with the octagonal opening, deep girders both ways
    K = Kit(); z = Z_CEIL; a = np.arange(8) * math.pi / 4 + math.pi / 8; r = THROAT_R / math.cos(math.pi / 8); cx, cy = THROAT; oc = np.stack([cx + r * np.cos(a), cy + r * np.sin(a), np.full(8, z)], 1); far = np.array([(45, cy + 11 * math.tan(math.pi / 8) , z), (cx + 45, 45, z), (-45, 45, z), (-45, cy + 4.5, z), (-45, -45, z), (45, -45, z)])
    ring8 = np.stack([cx + 80 * np.cos(a), cy + 80 * np.sin(a), np.full(8, z)], 1); j = np.arange(8); K.put(np.concatenate([oc, ring8]), np.stack([j, (j + 1) % 8, (j + 1) % 8 + 8, j + 8], 1), 'concrete')
    for x in np.arange(-37.5, 38, 7.5):
        for y0, y1 in ([(-45, 45)] if abs(x) > 12.5 else [(-45, -35.5), (-8.5, 45)]): K.box((.7, y1 - y0, 2.6), (x, (y0 + y1) / 2, z - 1.3), 'concrete', .06); K.box((.78, y1 - y0, .06), (x, (y0 + y1) / 2, z - 2.62), 'dark', .01)
    for y in np.arange(-37.5, 45, 7.5):
        for x0, x1 in ([(-45, 45)] if not -36 < y < -8 else [(-45, -13.5), (13.5, 45)]): K.hbeam((x0, y, z - .9), (x1, y, z - .9), .5, 1.4, 'paint2', .06)
    for k in range(8):      # the mouth of the shaft: a steel skirt, ribbed and lit on the inside (seen in the fall), with a walkway of open grating behind it (seen from below)
        p, q = oc[k], oc[(k + 1) % 8]; m = (p + q) / 2; n = m - np.array([cx, cy, z]); n /= np.linalg.norm(n); t = (q - p) / np.linalg.norm(q - p); L = np.linalg.norm(q - p); R = np.stack([t, n, (0, 0, 1)], 1); up = np.array([0, 0, 1.]); g = rng('collar', k)
        at = lambda u, d, h: m + t * u + n * d + up * h      # along the side, outwards (minus = into the opening), up from the ceiling
        K.box((L + .1, .10, 3.4), at(0, .06, -1.4), 'paint', .02, R, 'edge'); K.box((L - .04, .012, .40), at(0, .004, -2.62), 'haz', .003, R)
        for h, d in ((-.30, .15), (-2.30, .10), (-3.05, .19)): K.box((L - .02, d, .028), at(0, .01 - d / 2, h), 'paint', .006, R, 'edge'); K.box((L - .02 - d * .8, .022, .11), at(0, .012 - d, h - .045), 'paint', .005, R, 'edge')
        for i in range(10): K.box((.026, .12, 1.94), at(L * (i - 4.5) / 10, -.05, -1.30), 'paint', .006, R, 'edge')
        for i in range(30): K.bolt(at(L * (i - 14.5) / 30.4, .006, -.42), tuple(-n), r=.030, h=.026); K.bolt(at(L * (i - 14.5) / 30.4, .006, -2.18), tuple(-n), r=.030, h=.026)
        for i in range(14): K.bolt(at(L * (i - 6.5) / 14.2, .012 - .20, -3.05), tuple(-n), r=.034, h=.03)
        K.box((.5, .05, 3.3), at(-L / 2 + .02, -.012, -1.42), 'edge2', .010, R)      # joint plates over the corners
        for h, r_, w in ((-.74, .040, .05), (-.86, .026, .05), (-.94, .020, .045)): K.tube([at(L * (u - .5), -.135 - w, h - .025 * math.sin(math.pi * 10 * u) ** 2) for u in np.linspace(-.005, 1.005, 31)], r_, 'cable', 8)
        for i in range(10): K.box((.045, .02, .34), at(L * (i - 4.5) / 10, -.235, -.84), 'galv', .004, R)
        # the walkway behind it
        K.box((L + .10, .10, .24), at(0, .17, -3.06), 'paint2', .012, R, 'edge'); K.box((L + .90, .10, .24), at(0, 1.08, -3.06), 'paint2', .012, R, 'edge')
        for i in range(int(L / .105)): K.box((.024, .84, .055), at(i * .105 - L / 2 + .06, .62, -2.985), 'grate', .002, R)
        for w in (.36, .62, .88): K.box((L + .8 * w, .012, .02), at(0, w, -3.02), 'bare', .002, R)
        for i in range(6): K.box((.09, .84, .16), at(L * (i - 2.5) / 5.6, .62, -3.10), 'paint2', .008, R, 'edge'); K.box((.05, .05, 1.1), at(L * (i - 2.5) / 5.6, 1.10, -2.42), 'galv', .006, R); K.box((.07, .07, 2.9), at(L * (i - 2.5) / 5.6, 1.10, -1.45), 'dark', .006, R) if i % 2 else None
        for h in (-1.90, -2.40): K.bar(at(-L / 2 - .4, 1.10, h), at(L / 2 + .4, 1.10, h), .042, .042, 'galv')
        # small lamps on the inside, one or two of them out
        for i, u in enumerate((-.25, .25)):
            dead = g.random() < .12; K.box((.34, .09, .18), at(L * u, -.04, -1.42), 'paint2', .02, R, 'edge'); K.box((.42, .20, .02), at(L * u, -.10, -1.31), 'paint2', .005, R, 'edge'); K.cyl(at(L * u, -.08, -1.42), at(L * u, -.15, -1.42), .058, 'dead' if dead else 'warm', 14, .012)
            for a in (-1, 0, 1): K.tube([at(L * u + a * .06, -.08, -1.50), at(L * u + a * .05, -.175, -1.42), at(L * u + a * .06, -.08, -1.34)], .005, 'dark', 4)
            if not dead: l = lamp(f'collar{k}{i}', c, Vector(at(L * u, -.32, -1.46)), 'POINT', None, 42 * float(g.uniform(.75, 1.25)), .06, (1., .66, .36)); l.visible_camera = False
    # crane runway: box girders along Y with a rail on top, hung from the ceiling
    for x in (-10., 24.):
        if x == -10.: spans = [(-45, 45)]
        else: spans = [(-45, 45)]
        for y0, y1 in spans:
            K.box((.9, y1 - y0, 1.7), (x, (y0 + y1) / 2, 48.95), 'paint', .02, None, 'edge'); K.box((1.2, y1 - y0, .08), (x, (y0 + y1) / 2, 49.84), 'paint', .015, None, 'edge'); K.box((1.2, y1 - y0, .08), (x, (y0 + y1) / 2, 48.06), 'paint', .015, None, 'edge'); K.box((.16, y1 - y0, .2), (x, (y0 + y1) / 2, 49.98), 'bare', .02)
            for y in np.arange(y0 + 1.5, y1, 3.): [K.box((.12, .04, 1.6), (x + q * .5, y, 48.95), 'paint', .008, None, 'edge') for q in (-1, 1)]
            for y in np.arange(y0 + 5, y1, 10.): [K.hbeam((x + q * .8, y, 48.2), (x + q * .8, y, z - 2.), .26, .3, 'paint2', .03) for q in (-1, 1)]; K.box((2.2, .4, .2), (x, y, 48.0), 'paint2', .02)
    # ducts under the ceiling
    for x, r in ((-20.5, .9), (-23., .6), (33., 1.0)): K.cyl((x, -44, z - 4.2), (x, 44, z - 4.2), r, 'galv', 36, .01); [K.ring([(r, -.05), (r + .08, -.05), (r + .08, .05), (r, .05)], 'galv', 36, c=(x, y, z - 4.2)) for y in np.arange(-40, 44, 4.)]; [K.bar((x, y, z - 4.2 + r), (x, y, z - 2.5), .05, .05, 'dark') for y in np.arange(-38, 44, 8.)]
    # the topmost row has no plates yet: a dark bulkhead behind it, or the city shines through its empty mouths
    K.box((71., .12, 9.4), (0, WALL_Y + 2.6, row_z(2110) + .2), 'dark', .02)
    # work lamps on short arms under the girders: without them the ceiling is a black hole when the camera climbs past it
    g = rng('ceiling lamps')
    for x in (-33.75, -18.75, -3.75, 11.25, 26.25):
        for y in (3.75, 18.75, 33.75) + ((-26.25,) if abs(x) > 16 else ()):
            if g.random() < .15: continue
            h = z - 2.62; q = Vector((x, y, h - .55)); K.cyl((x, y, h), (x, y, h - .42), .022, 'galv', 8); K.cyl((x, y, h - .36), (x, y, h - .50), .10, 'paint2', 16, .02); K.ring([(.095, -.50), (.090, -.62), (.055, -.70), (.004, -.72)], 'warm', 16, 'Z', c=(x, y, h), closed=False, smooth=True); [K.tube([(x + .11 * math.cos(a), y + .11 * math.sin(a), h - .48), (x + .11 * math.cos(a), y + .11 * math.sin(a), h - .64), (x, y, h - .78)], .006, 'dark', 4) for a in (0, 1.57, 3.14, 4.71)]
            l = lamp(f'ceil{x:.0f}_{y:.0f}', c, q + Vector((0, 0, -.42)), 'POINT', None, 420 * float(g.uniform(.7, 1.25)), .09, (1., .74, .46)); l.visible_camera = False
    o = add('ceiling', K.mesh('ceiling'), c); one = np.ones(1)
    # hanging bells
    K = Kit(); K.ring([(.16, .5), (.22, .35), (.5, .16), (.82, -.12), (.86, -.14), (.83, -.09), (.48, .22), (.2, .4)], 'galv', 40, 'Z', smooth=True); K.cyl((0, 0, .9), (0, 0, .42), .2, 'paint2', 20, .03); K.ring([(.72, -.06), (.4, -.16), (.004, -.19)], 'lens', 32, 'Z', closed=False, smooth=True); K.cyl((0, 0, .9), (0, 0, 14.), .025, 'cable', 6); K.cyl((.05, 0, .9), (.05, 0, 14.), .012, 'dark', 6); M = []
    for i, (x, y) in enumerate(((-24, 24), (-24, -4), (-26, -28), (30, 22), (31, -6), (28, -30))):
        p = Vector((x, y, 45. - 3 * (i % 2))); M.append(Matrix.Translation(p)); l = lamp(f'bell{i}', c, p + Vector((0, 0, -.25)), 'SPOT', p + Vector((0, 0, -10)), 9000, .6, (.86, .93, 1.), 140, .7); l.visible_camera = False
    scatter('bells', add('src_bell', K.mesh('bell'), c), M, c)

TINT = {2000: (.90, 1., .92), 1990: (.95, 1., .99), 1980: (1., .95, .84)}      # fluorescent tubes, mercury, sodium
def light_year(y, st, c):
    q = cradle(y); g = rng('watt', y); dec = y // 10 * 10; k = float(g.uniform(.84, 1.12)); col = tuple(a * b for a, b in zip(lightcol(q.z), TINT.get(dec, (1, 1, 1)))); aim = q + Vector((0, .35, -1.1)); kd = life.kind(dec); at = q + Vector((0, -1.25, HZ - life.DROP[kd]))
    if st == 'A': L = lamp(f'L{y}', c, at, 'AREA', aim, 640 * k, dict(fluo=1.55, twin=.86).get(kd, 1.2), col, spread=145); L.data.shape = 'RECTANGLE'; L.data.size_y = .22 if kd == 'twin' else .1; L.rotation_quaternion = (aim - L.location).to_track_quat('-Z', 'Y')
    else: L = lamp(f'L{y}', c, at, 'SPOT', aim, 2900 * k, dict(jar=.13, bell=.15, globe=.17, saucer=.09, cone=.08).get(kd, .07), col, 152, .45)      # just under the glass: inside it the bulb would block its own light
    L.visible_camera = False; S['lights'][y] = L; S['w'][y] = L.data.energy; dynval(L.data, 'energy'); return L

def put_drums(seg, rows, deep, c, real=True):
    try: from parts import drum
    except Exception: drum = None
    if not real or not hasattr(drum, 'year'): drum = None
    far = []
    if drum:            # 1900 to 1939: the drum builder's digits on older, rustier caps
        for y in range(1900, 1940):
            g = rng('older', y); q = dict(drum.YEARS[int(g.choice([1940, 1941, 1942, 1943, 1944, 1946, 1947, 1948, 1949, 1950, 1951, 1953]))][1]); [q.pop(k, None) for k in ('touched', 'record', 'gold')]
            q['x'] = [k for k in q.get('x', []) if k in ('rivets',)] or ['rivets']; q['ru'] = float(g.uniform(.45, .9)); drum.YEARS.setdefault(y, ('older', q))
    for dec in range(2020, deep - 1, -10):
        for d in range(10):
            y = dec + d
            if y > 2025: continue
            o = None
            if drum and rows[1] <= dec and y >= 1900:
                try: o = drum.year(y, 'wall', c); o.location = cradle(y); continue
                except Exception as e: print('no drum', y, repr(e)[:200])
            far.append(y)
    # below the last real lamp the drums get the computed light too
    for m in {m for o in c.objects if o.name.startswith('year') and o.type == 'MESH' for m in o.data.materials if m}:
        if m.get('welllight') or not m.node_tree: continue
        nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b or b.inputs['Emission Color'].links: continue
        g = nt.nodes.new('ShaderNodeGroup'); g.node_tree = fakelamp(); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.; ln = b.inputs['Base Color'].links
        if ln: nt.links.new(ln[0].from_socket, mx.inputs[6])
        else: mx.inputs[6].default_value = b.inputs['Base Color'].default_value
        nt.links.new(g.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.; m['welllight'] = 1
    by = {}
    for y in far: st = style(y // 10 * 10); by.setdefault((st, int(rng('far', y).integers(1 if st in 'ABC' else 3))), []).append(y)
    for (st, v), L in by.items(): scatter(f'far_{st}{v}', add(f'src_far{st}{v}', wheel(st, v), c), [Matrix.Translation(cradle(y)) @ Matrix.Rotation(float(rng('turn', y).normal(0, .02)) , 4, 'Y') for y in L], c)

def wheel(st, v):
    """an old year seen from far away or in passing (origin = centre of the front cap)"""
    K = Kit(); TAU = 2 * math.pi; g = rng('wheel', st, v)
    if st in 'ABC':
        K.ring([(0.001, .12), (2.02, .12), (2.05, 0), (2.46, 0), (2.5, .04)] + [q for i in range(80) for q in ((2.5, .05 + i * .06), (2.5, .092 + i * .06), (2.43, .093 + i * .06), (2.43, .109 + i * .06))], 'plate', 56, closed=False)
        for i in range(12): a = math.radians(15 + 30 * i); K.box((.24, .02, .32), polar(2.29, a, -.001), 'groove', .003, rot_y(a))
    elif st == 'D':     # riveted iron staves and hoops, spoked end
        K.ring([(0.001, .10), (.42, .10), (.45, -.04), (.62, -.04), (.66, .12), (1.98, .16), (2.02, -.02), (2.42, -.02), (2.5, .03)] + [q for i in range(20) for q in ((2.5, .06 + i * .24), (2.5, .24 + i * .24), (2.44, .245 + i * .24), (2.44, .29 + i * .24))], 'iron', 48, closed=False)
        for i in range(8 + 2 * v): a = (i + .5) * TAU / (8 + 2 * v); K.box((1.45, .12, .16), polar(1.32, a, .10), 'iron', .03, rot_y(a))
        for i in range(32): K.bolt(polar(2.22, i * TAU / 32, -.02), (0, -1, 0), 'iron', .05, .04, 7, True)
    elif st == 'E':     # cast bronze, a boss and a wreath of day marks
        K.ring([(0.001, -.10), (.2, -.09), (.34, .0), (.40, .12), (1.3, .15), (1.36, .06), (1.5, .05), (1.56, .15), (2.0, .16), (2.08, .02), (2.3, -.03), (2.48, .02), (2.5, .1)] + [q for i in range(12) for q in ((2.5, .2 + i * .4), (2.42, .24 + i * .4), (2.42, .46 + i * .4), (2.5, .5 + i * .4))], 'bronze', 48, closed=False, smooth=False)
        for i in range(12): a = i * TAU / 12; K.ring([(.004, -.05), (.07, -.03), (.09, .05)], 'bronze', 10, c=polar(1.78, a, .12), closed=False, smooth=True)
        for i in range(60 + 13 * v): a = i * TAU / (60 + 13 * v); K.box((.13, .02, .018), polar(2.3, a, -.03), 'groove', .003, rot_y(a))
    else:               # hewn stone wheel with a square hole and tally strokes
        n = 40; a = np.arange(n) * TAU / n; w = 1 + g.normal(0, .012, n); V = []; 
        for r, h in ((.42, .5), (.44, .02), (1.4, .0), (2.36, .02), (2.47, .10), (2.5, .5), (2.46, 5.)): e = g.normal(0, .018, n) if h < 1 else 0; V.append(np.stack([r * w * np.cos(a), np.full(n, h) + e, r * w * np.sin(a)], 1))
        j = np.arange(n); f = np.concatenate([np.stack([k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j], 1) for k in range(6)]); K.put(np.concatenate(V), f, 'rock')
        for i in range(26 + 6 * v): x = -1.7 + (i % 13) * .28; z = 1.15 - .5 * (i // 13) - (1.1 if i // 13 else 0); K.box((.035, .03, .32 + float(g.uniform(-.04, .04))), (x, -.008, z), 'groove', .01, rot_y(float(g.uniform(-.1, .1))))
    return K.mesh(f'wheel{st}{v}')

def general(seg, c):
    """the working light of the hall: floods high on the corners that rake along the wall, small warm lamps on the catwalks, tubes in the slot, a warm lift from the thousands of lamps below"""
    def L(*a, **k): o = lamp(*a, **k); o.visible_camera = False; return o
    for i, (p, a, w, ang, col) in enumerate((((41, 33, 27), (6, 45, -3), 7000, 60, (.78, .89, 1.)), ((-41, 33, 25), (-10, 45, 2), 1800, 60, (.95, .95, .93)), ((41.5, 31, -10), (12, 45, -36), 900, 66, (.80, .90, 1.)), ((-16, 22, 49), (-20, 45, 16), 2600, 80, (.80, .89, 1.)), ((16, 22, 49), (20, 45, 16), 2600, 80, (.80, .89, 1.)))): L(f'flood{i}', c, p, 'SPOT', a, w, .45, col, ang, .8)
    o = L('lift', c, (0, 26, -78), 'AREA', (0, 30, 0), 900, 60, (1., .62, .32)); o.data.shape = 'RECTANGLE'; o.data.size_y = 24; o.visible_glossy = False
    K = Kit(); K.cyl((0, 0, 0), (0, -.05, 0), .1, 'paint2', 16, .01); K.ring([(.004, -.17), (.05, -.16), (.075, -.12), (.08, -.05)], 'warm', 16, closed=False, smooth=True); [K.tube([(.095 * math.cos(a), -.04, .095 * math.sin(a)), (.09 * math.cos(a), -.13, .09 * math.sin(a)), (0, -.19, 0)], .006, 'dark', 4, .03) for a in (0, math.pi / 2, math.pi, 1.5 * math.pi)]; K.ring([(.1, -.085), (.106, -.08), (.1, -.075)], 'dark', 16)
    M = []
    for dec in range(2090, 2010, -10):
        for k in range(12):
            g = rng('warm', dec, k)
            if (k != 9) if dec == 2020 else ((k + dec // 10) % 3 or k in (5, 6) and g.random() < .5): continue
            x = -35.5 + 6.5 * k if k < 6 else 3 + 6.5 * (k - 6); p = Vector((x + .02, WALL_Y - 1.70, row_z(dec) - 2.35)); M.append(Matrix.Translation(p))
            if dec <= 2070: L(f'warm{dec}{k}', c, p + Vector((0, -.32, .0)), 'POINT', None, (150 if dec == 2020 else 110) * float(g.uniform(.7, 1.2)), .09, (1., .57, .25))
    for y, q in S.get('nooks', []): p = Vector(q) + Vector((.02, .65, 2.0)); M.append(Matrix.Translation(p)); L(f'nook{y}', c, p + Vector((0, -.34, -.02)), 'POINT', None, 60 * float(rng('nook', y).uniform(.8, 1.2)), .08, (1., .60, .29))
    scatter('warmlamps', add('src_warm', K.mesh('warmlamp'), c), M, c)
    K = Kit(); K.cyl((0, 0, -.6), (0, 0, .6), .05, 'lens', 12, .004); K.box((.1, .06, 1.4), (.06, 0, 0), 'galv', .01); M = []
    S['slot'] = []
    for i, z in enumerate(range(20, -180, -8)): p = Vector((2.7 if i % 2 else -2.7, WALL_Y + .9, z)); M.append(Matrix.Translation(p) @ Matrix.Rotation(0 if i % 2 else math.pi, 4, 'Z')); o = L(f'slot{i}', c, p + Vector((-.12 if i % 2 else .12, 0, 0)), 'AREA', (0, WALL_Y + 1.2, z), 170, 1.2, lightcol(z)); o.data.shape = 'RECTANGLE'; o.data.size_y = .1; dynval(o.data, 'energy'); S['slot'].append(o.data)
    scatter('slotlamps', add('src_slotlamp', K.mesh('slotlamp'), c), M, c)

def pose(t):
    a = 0.0
    for tj, k in tl.JOLTS:
        if t > tj: u = t - tj; a += k * math.exp(-u / 1.6) * math.sin(2 * math.pi * 1.15 * u)
    for y, o in S.get('heads', {}).items(): g = (y * 37 % 19) / 19; o.rotation_quaternion = Euler((.05 * a * (.6 + g), .035 * a * (g - .5), 0)).to_quaternion()
    if 'plate' in S: S['plate'].location.y = WALL_Y + max(0., tl.drum26(t).y + L_DRUM - WALL_Y - .3)
    if 'w' not in S: return
    g = g_all(t); on = ease(t, 24.0, 24.35) ** 1.5 if S.get('on26') else 1.; S['fake'].default_value = 52. * g
    if S.get('smear'): S['smear'](t, g)
    for y, w in S['w'].items(): S['lights'][y].data.energy = w * gain(t, y) * (on if y == 2026 else 1.)
    S['flames'].default_value = 1. - smear.fade(t) if S.get('smear') else 1.
    for q in S['gas']: q.default_value = gas(t)
    for a, b, d in S['glow']: a.default_value = faces(t); b.default_value = faces(t) * g_top(t); d.default_value = 1. - smear.fade(t) if S.get('smear') else 1.      # the old lamps hand over to their lines instead of going out
    if S.get('em26'): S['em26'].default_value = .02 + 22 * on * faces(t) * g_top(t)
    for so, w, y in S['shaft']: so.default_value = w * math.sqrt(gain(t, y) / .9) * (on if y == 2026 else 1.)
    for d in S.get('slot', []): d.energy = 26 + 144 * clamp((g - .46) / .36)
