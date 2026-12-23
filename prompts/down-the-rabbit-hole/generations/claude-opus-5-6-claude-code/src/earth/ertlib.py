"""Shared helpers of the earth family: noise, mesh building, tubes, stones, materials, saving."""
import bpy, os, sys, math, numpy as np
from mathutils import Vector, Matrix
ROOT = '/root/work/alice/'
TEX = ROOT + 'tex/'
PARTS = ROOT + 'cache/earth/'
os.makedirs(PARTS, exist_ok=True)
F = np.float32


def args():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def wipe():
    for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.collections, bpy.data.cameras, bpy.data.lights):
        for x in list(c):
            c.remove(x)


# ---------- noise ----------
def _perm(seed):
    r = np.random.default_rng(seed)
    p = r.permutation(256).astype(np.int32)
    return np.concatenate([p, p, p])


_G = np.array([[1, 1, 0], [-1, 1, 0], [1, -1, 0], [-1, -1, 0], [1, 0, 1], [-1, 0, 1], [1, 0, -1], [-1, 0, -1], [0, 1, 1], [0, -1, 1], [0, 1, -1], [0, -1, -1], [1, 1, 0], [-1, 1, 0], [0, -1, 1], [0, -1, -1]], F)


def perlin(P, scale=1.0, seed=0):
    """gradient noise, about -1..1; P is (n,3), scale in cells per metre (scalar or 3-vector)"""
    p = np.asarray(P, np.float64) * np.asarray(scale, np.float64)
    pm = _perm(seed)
    i = np.floor(p).astype(np.int64); f = (p - i).astype(F); i = (i & 255).astype(np.int32)
    u = f * f * f * (f * (f * 6 - 15) + 10)
    r = np.zeros(len(p), F)
    for dx in (0, 1):
        wx = u[:, 0] if dx else 1 - u[:, 0]
        a = pm[i[:, 0] + dx]
        for dy in (0, 1):
            wy = u[:, 1] if dy else 1 - u[:, 1]
            b = pm[a + ((i[:, 1] + dy) & 255)]
            for dz in (0, 1):
                wz = u[:, 2] if dz else 1 - u[:, 2]
                g = _G[pm[b + ((i[:, 2] + dz) & 255)] & 15]
                r += wx * wy * wz * (g[:, 0] * (f[:, 0] - dx) + g[:, 1] * (f[:, 1] - dy) + g[:, 2] * (f[:, 2] - dz))
    return r


def fbm(P, scale, octaves=4, gain=.5, seed=0, ridged=False):
    s = np.zeros(len(P), F); a = 1.0; t = 0
    for o in range(octaves):
        n = perlin(P, np.asarray(scale) * 2.03 ** o, seed + o * 17)
        if ridged:
            n = 1 - 2 * np.abs(n)
        s += a * n; t += a; a *= gain
    return s / t


def worley(P, scale, seed=0, jitter=.9):
    """returns F1, F2 distances in cell units and a per-cell random value"""
    p = np.asarray(P, np.float64) * scale
    c = np.floor(p).astype(np.int64); f = (p - c).astype(F)
    n = len(p); f1 = np.full(n, 9., F); f2 = np.full(n, 9., F); idv = np.zeros(n, F)
    pm = _perm(seed)
    rnd = np.random.default_rng(seed + 5).random((256, 4)).astype(F)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                h = pm[pm[pm[(c[:, 0] + dx) & 255] + ((c[:, 1] + dy) & 255)] + ((c[:, 2] + dz) & 255)]
                q = rnd[h]
                d = np.sqrt((dx + .5 + (q[:, 0] - .5) * jitter - f[:, 0]) ** 2 + (dy + .5 + (q[:, 1] - .5) * jitter - f[:, 1]) ** 2 + (dz + .5 + (q[:, 2] - .5) * jitter - f[:, 2]) ** 2)
                m = d < f1
                f2 = np.where(m, f1, np.minimum(f2, d)); idv = np.where(m, q[:, 3], idv); f1 = np.where(m, d, f1)
    return f1, f2, idv


def facets(P, scale, seed=0, tilt=1.):
    """broken lumps: every cell is a tilted flat face. returns height (cell units) and the crack distance F2-F1"""
    p = np.asarray(P, np.float64) * scale; c = np.floor(p).astype(np.int64); f = (p - c).astype(F); n = len(p)
    f1 = np.full(n, 9., F); f2 = np.full(n, 9., F); hgt = np.zeros(n, F); pm = _perm(seed); rnd = np.random.default_rng(seed + 5).random((256, 7)).astype(F)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                q = rnd[pm[pm[pm[(c[:, 0] + dx) & 255] + ((c[:, 1] + dy) & 255)] + ((c[:, 2] + dz) & 255)]]
                o = np.stack([f[:, i] - (d_ + q[:, i]) for i, d_ in enumerate((dx, dy, dz))], 1); d = np.sqrt((o * o).sum(1)); m = d < f1
                h = ((q[:, 3:6] - .5) * o).sum(1) * 2 * tilt + (q[:, 6] - .5)
                f2 = np.where(m, f1, np.minimum(f2, d)); hgt = np.where(m, h, hgt); f1 = np.where(m, d, f1)
    return hgt, f2 - f1


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------- mesh builder ----------
class MB:
    """collects pieces and makes one mesh. faces are quads (4 cols) or tris (3 cols). col = per-vertex (r,g,b) paint."""

    def __init__(s):
        s.v = []; s.f = []; s.uv = []; s.mi = []; s.c = []; s.n = 0; s.mats = []; s.sm = []

    def mat(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def add(s, v, f, uv=None, mat=None, col=None, smooth=True):
        v = np.asarray(v, F).reshape(-1, 3); f = np.asarray(f, np.int64)
        if f.ndim != 2 or len(f) == 0:
            return
        if f.shape[1] == 3:
            f = np.concatenate([f, np.full((len(f), 1), -1)], 1)
        f = np.where(f >= 0, f + s.n, -1)
        s.v.append(v); s.f.append(f); s.n += len(v)
        s.uv.append(np.zeros((len(v), 2), F) if uv is None else np.asarray(uv, F).reshape(-1, 2))
        if col is None:
            col = np.zeros((len(v), 3), F)
        col = np.asarray(col, F)
        if col.ndim == 1:
            col = np.tile(col, (len(v), 1))
        s.c.append(col)
        s.mi.append(np.full(len(f), s.mat(mat), np.int32)); s.sm.append(np.full(len(f), smooth, bool))

    def mesh(s, name):
        V = np.concatenate(s.v); FA = np.concatenate(s.f); UV = np.concatenate(s.uv); C = np.concatenate(s.c)
        tri = FA[:, 3] < 0
        cnt = np.where(tri, 3, 4)
        flat = FA.reshape(-1); loops = flat[flat >= 0].astype(np.int32)
        start = np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int32)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.reshape(-1))
        me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops)
        me.polygons.add(len(FA)); me.polygons.foreach_set('loop_start', start)
        me.polygons.foreach_set('material_index', np.concatenate(s.mi))
        me.polygons.foreach_set('use_smooth', np.concatenate(s.sm))
        ul = me.uv_layers.new(name='UVMap'); ul.uv.foreach_set('vector', UV[loops].reshape(-1).astype(F))
        at = me.attributes.new('paint', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', C.reshape(-1).astype(F))
        for m in s.mats:
            me.materials.append(m)
        me.validate(); me.update()
        return me

    def obj(s, name, coll=None):
        o = bpy.data.objects.new(name, s.mesh(name))
        (coll or bpy.context.scene.collection).objects.link(o)
        return o


def coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c); return c


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def grid_faces(nu, nv, wrap_u=False, flip=False):
    """verts laid out [v][u]"""
    uu = np.arange(nu if wrap_u else nu - 1); vv = np.arange(nv - 1)
    U, V = np.meshgrid(uu, vv); U = U.ravel(); V = V.ravel(); U1 = (U + 1) % nu
    f = np.stack([V * nu + U, V * nu + U1, (V + 1) * nu + U1, (V + 1) * nu + U], 1)
    return f[:, ::-1] if flip else f


def resample(P, n):
    """smooth Catmull-Rom through control points, n samples by arc length"""
    P = np.asarray(P, float)
    if len(P) == 2:
        t = np.linspace(0, 1, n)[:, None]; return P[0] * (1 - t) + P[1] * t
    Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); o = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, 12, endpoint=False)[:, None]
        a, b, c, d = Q[i - 1:i + 3]
        o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    o = np.concatenate(o + [P[-1:]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))])
    x = np.linspace(0, s[-1], n)
    return np.stack([np.interp(x, s, o[:, k]) for k in range(3)], 1)


def frames(P):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    a = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0])
    n = np.cross(T[0], a); n /= np.linalg.norm(n); N = [n]
    for i in range(1, len(P)):
        n = N[-1] - T[i] * np.dot(N[-1], T[i]); n /= np.linalg.norm(n) + 1e-12; N.append(n)
    N = np.array(N); return T, N, np.cross(T, N)


def tube(P, r, seg=8, bump=0., seed=0, twist=0., bscale=1., caps=True, ribs=0, tile=.25):
    """swept tube, r scalar or per-sample. returns v,f,uv (uv in metres / tile)"""
    P = np.asarray(P, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), (n,))
    T, N, B = frames(P)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    A = a[None, :] + (twist * s)[:, None]
    rr = np.repeat(r[:, None], seg, 1)
    if ribs:
        rr = rr * (1 + .13 * np.sin(A * ribs + 5 * s[:, None]) + .07 * np.sin(A * (ribs + 3) - 9 * s[:, None]))
    D = np.cos(A)[..., None] * N[:, None] + np.sin(A)[..., None] * B[:, None]
    V = P[:, None] + D * rr[..., None]
    if bump:
        q = V.reshape(-1, 3)
        k = bscale / max(r.max(), 1e-5)
        nz = fbm(q, k * .55, 3, seed=seed) + .5 * fbm(q, k * 1.9, 2, seed=seed + 9)
        V = V + D * (nz.reshape(n, seg) * bump * rr)[..., None]
    v = V.reshape(-1, 3); f = grid_faces(seg, n, True)
    avgr = max(r.mean(), 1e-4); rep = max(1, round(2 * np.pi * avgr / tile))
    uv = np.stack([np.tile(np.minimum(a, 2 * np.pi - a) / np.pi * rep, n), np.repeat(s / tile, seg)], 1)
    if caps:
        k = len(v)
        v = np.concatenate([v, P[:1], P[-1:]]); uv = np.concatenate([uv, [[.5, 0], [.5, s[-1] / tile]]])
        i = np.arange(seg); j = (i + 1) % seg
        q = np.concatenate([np.stack([j, i, np.full(seg, k), np.full(seg, -1)], 1), np.stack([i + (n - 1) * seg, j + (n - 1) * seg, np.full(seg, k + 1), np.full(seg, -1)], 1)])
        f = np.concatenate([f, q])
    return v, f, uv


_ico = {}


def ico(sub):
    if sub not in _ico:
        import bmesh
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1)
        b.verts.ensure_lookup_table()
        _ico[sub] = (np.array([v.co[:] for v in b.verts], F), np.array([[v.index for v in f.verts] for f in b.faces])); b.free()
    return _ico[sub]


def rock(size, sub=3, seed=0, angular=.5, rough=.12):
    """stone with flattened facets. size = (sx,sy,sz) half sizes"""
    v, f = ico(sub); v = v.copy(); r = np.random.default_rng(seed)
    if angular:
        for k in range(int(5 + angular * 9)):
            n = r.normal(size=3); n /= np.linalg.norm(n); d = r.uniform(.62, .95)
            h = v @ n - d; v -= np.where(h > 0, h, 0)[:, None] * n * .92
    o = v / (np.linalg.norm(v, axis=1)[:, None] + 1e-9)
    off = r.uniform(0, 50, 3)
    v = v + o * (fbm(v + off, 1.3, 3, seed=seed % 97) * rough * 2 + fbm(v + off, 5., 2, seed=seed % 89) * rough * .5)[:, None]
    return v * np.asarray(size, F), f


def rotm(ax, ang):
    return np.array(Matrix.Rotation(ang, 3, Vector(ax)))


def rand_rot(r):
    q = r.normal(size=4); q /= np.linalg.norm(q)
    from mathutils import Quaternion
    return np.array(Quaternion(q).to_matrix())


# ---------- materials ----------
class NT:
    """thin wrapper for building node trees in code"""

    def __init__(s, name):
        old = bpy.data.materials.get(name)
        if old:
            bpy.data.materials.remove(old)
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree
        s.b = s.t.nodes['Principled BSDF']; s.out = s.t.nodes['Material Output']

    def n(s, typ, **kw):
        x = s.t.nodes.new('ShaderNode' + typ)
        for k, v in kw.items():
            setattr(x, k, v)
        return x

    def set(s, sock, val):
        if hasattr(val, 'links') and hasattr(val, 'is_output'):
            s.t.links.new(val, sock)
        elif val is not None:
            if hasattr(sock.default_value, '__len__') and not hasattr(val, '__len__'):
                val = (val, val, val, 1)[:len(sock.default_value)]
            elif hasattr(val, '__len__') and len(val) == 3 and len(sock.default_value) == 4:
                val = tuple(val) + (1,)
            sock.default_value = val

    def img(s, path, vec=None, data=False, proj='FLAT', blend=.25):
        im = bpy.data.images.load(path, check_existing=True)
        if data:
            im.colorspace_settings.name = 'Non-Color'
        x = s.n('TexImage', image=im, projection=proj)
        if proj == 'BOX':
            x.projection_blend = blend
        if vec is not None:
            s.t.links.new(vec, x.inputs[0])
        return x.outputs[0]

    def coord(s, which='UV', scale=1., rot=(0, 0, 0), loc=(0, 0, 0)):
        c = s.n('TexCoord'); m = s.n('Mapping')
        s.t.links.new(c.outputs[which], m.inputs[0])
        m.inputs[1].default_value = loc; m.inputs[2].default_value = rot
        m.inputs[3].default_value = scale if hasattr(scale, '__len__') else (scale,) * 3
        return m.outputs[0]

    def math(s, op, a, b=None, c=None, clamp=False):
        x = s.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.set(x.inputs[i], v)
        return x.outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=mode)
        s.set(x.inputs[0], f); s.set(x.inputs[6], a); s.set(x.inputs[7], b); return x.outputs[2]

    def mixf(s, f, a, b):
        x = s.n('Mix', data_type='FLOAT'); s.set(x.inputs[0], f); s.set(x.inputs[2], a); s.set(x.inputs[3], b); return x.outputs[0]

    def ramp(s, f, stops):
        x = s.n('ValToRGB'); e = x.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for i, (p, c) in enumerate(stops):
            e[i].position = p; e[i].color = (c, c, c, 1) if not hasattr(c, '__len__') else tuple(c) + (1,)
        s.set(x.inputs[0], f); return x.outputs[0]

    def noise(s, vec, scale, detail=3, rough=.55, which=0):
        x = s.n('TexNoise'); s.t.links.new(vec, x.inputs['Vector']); x.inputs['Scale'].default_value = scale
        x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; return x.outputs[which]

    def paint(s):
        a = s.n('Attribute', attribute_name='paint'); x = s.n('SeparateXYZ'); s.t.links.new(a.outputs['Vector'], x.inputs[0]); return x.outputs

    def hsv(s, c, h=.5, sat=1., v=1.):
        x = s.n('HueSaturation'); s.set(x.inputs[0], h); s.set(x.inputs[1], sat); s.set(x.inputs[2], v); s.set(x.inputs[4], c); return x.outputs[0]

    def rnd(s):
        return s.n('ObjectInfo').outputs['Random']

    def bump(s, h, strength=.5, dist=.005, normal=None):
        x = s.n('Bump'); x.inputs['Strength'].default_value = strength; x.inputs['Distance'].default_value = dist
        s.set(x.inputs['Height'], h)
        if normal is not None:
            s.set(x.inputs['Normal'], normal)
        return x.outputs[0]

    def nmap(s, c, strength=1.):
        x = s.n('NormalMap'); x.inputs[0].default_value = strength; s.set(x.inputs[1], c); return x.outputs[0]

    def done(s, color=None, rough=None, normal=None, spec=None, trans=None, trans_color=None, sheen=None):
        i = s.b.inputs
        for k, v in (('Base Color', color), ('Roughness', rough), ('Normal', normal), ('Specular IOR Level', spec), ('Sheen Weight', sheen)):
            if v is not None:
                s.set(i[k], v)
        if trans:
            t = s.n('BsdfTranslucent'); s.set(t.inputs[0], trans_color if trans_color is not None else color)
            if normal is not None:
                s.set(t.inputs['Normal'], normal)
            x = s.n('MixShader'); s.set(x.inputs[0], trans)
            s.t.links.new(s.b.outputs[0], x.inputs[1]); s.t.links.new(t.outputs[0], x.inputs[2]); s.t.links.new(x.outputs[0], s.out.inputs[0])
        return s.m


def T(i, kind, res):
    return f'{TEX}{i}/{i}_{kind}_{res}.jpg'


def save(name):
    p = PARTS + name + '.blend'
    bpy.ops.wm.save_as_mainfile(filepath=p, check_existing=False, compress=False)
    print('SAVED', p, os.path.getsize(p) // 1024, 'KB')


# ---------- test renders ----------
def cycles(w, h, spp, out, exposure=0., world=None):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
    gpu = bool(os.environ.get('CUDA_VISIBLE_DEVICES'))
    if gpu:
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
        for d in p.devices:
            d.use = d.type == 'OPTIX'
        cy.device = 'GPU'
    cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = gpu
    cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.transparent_max_bounces = 12; cy.sample_clamp_indirect = 6
    cy.caustics_reflective = False; cy.caustics_refractive = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = exposure
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = out
    bpy.ops.render.render(write_still=True); print('RENDERED', out)


def camera(loc, aim, lens=24, up=None, focus=None, f=4.):
    c = bpy.data.cameras.new('cam'); c.lens = lens; c.clip_start = .005; o = bpy.data.objects.new('cam', c)
    bpy.context.scene.collection.objects.link(o); o.location = loc
    d = Vector(aim) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o
    if focus:
        c.dof.use_dof = True; c.dof.focus_distance = focus; c.dof.aperture_fstop = f
    return o


def world(hdri=None, strength=1., color=(0, 0, 0), rot=0.):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; b = t.nodes['Background']
    if hdri:
        e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(hdri)
        c = t.nodes.new('ShaderNodeTexCoord'); m = t.nodes.new('ShaderNodeMapping'); m.inputs[2].default_value = (0, 0, rot)
        t.links.new(c.outputs['Generated'], m.inputs[0]); t.links.new(m.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], b.inputs[0])
    else:
        b.inputs[0].default_value = tuple(color) + (1,)
    b.inputs[1].default_value = strength


def lamp(loc, power, col=(1, .62, .3), r=.03):
    L = bpy.data.lights.new('L', 'POINT'); L.energy = power; L.color = col; L.shadow_soft_size = r
    o = bpy.data.objects.new('L', L); o.location = loc; bpy.context.scene.collection.objects.link(o); return o


def load(part, cols=None):
    with bpy.data.libraries.load(part if '/' in part else PARTS + part + '.blend', link=False) as (a, b):
        b.collections = [c for c in a.collections if cols is None or c in cols]
    return {c.name: c for c in b.collections}
