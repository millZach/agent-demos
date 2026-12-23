"""The old workshop. build() makes everything in the collection 'Workshop' and returns a dict of the objects.
World frame of geo.py, metres. colliders() returns the shapes for the ball simulation (python: blender -b -P workshop.py -- colliders)."""
import bpy, math, json, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); import geo
TEX = HERE + '/tex/'
X0, X1, Y0, Y1, H = geo.ROOM_X0, geo.ROOM_X1, geo.ROOM_Y0, geo.ROOM_Y1, geo.ROOM_H
# wider than geo.WINDOWS so that the sun reaches the whole ball of 1.2 m around the machine
WINDOWS = [(-3.05, 2.3), (-.35, 2.3), (2.35, 2.3)]; WZ0, WZ1, WD = .95, 4.75, geo.WALL_DEPTH
SUN_DIR = Vector((math.cos(geo.SUN_EL) * math.cos(geo.SUN_AZ), math.cos(geo.SUN_EL) * math.sin(geo.SUN_AZ), math.sin(geo.SUN_EL)))   # TO the sun
COL = []        # colliders
STOOL_AT, STOOL_TURN = (2.35, -1.25), .4      # place of the stool on the floor: the only number to change, picture and collider follow
BUCKET_AT, ROPE_AT = (1.75, -2.35), (-2.05, -1.75)

# ---------------------------------------------------------------- mesh collector
class Mesh:
    def __init__(s): s.v, s.f, s.uv, s.t, s.sm = [], [], [], [], []
    def face(s, pts, uvs, tint=1., smooth=False):
        n = len(s.v); s.v += [tuple(p) for p in pts]; s.f.append(tuple(range(n, n + len(pts)))); s.uv += [tuple(u) for u in uvs]; s.t += [tint] * len(pts); s.sm.append(smooth)
    def add(s, vs, fs, uvs, tint=1., smooth=True):
        n = len(s.v); s.v += [tuple(p) for p in vs]
        for f, u in zip(fs, uvs): s.f.append(tuple(n + i for i in f)); s.uv += [tuple(a) for a in u]; s.t += [tint] * len(f); s.sm.append(smooth)
    def box(s, c, size, q=None, tile=1., tint=None, rnd=random):
        """tile = metres of one texture repeat; the grain (texture v) follows the longest side"""
        q = q or Quaternion(); c = Vector(c); h = [a / 2 for a in size]; L = max(range(3), key=lambda i: size[i]); o = (rnd.random(), rnd.random())
        tint = tint if tint is not None else rnd.uniform(.82, 1.12); vs = [c + q @ Vector((x * h[0], y * h[1], z * h[2])) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        loc = [(x * h[0], y * h[1], z * h[2]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; uvs = []
        for k, f in enumerate(fs):
            ax = k // 2; o2 = [i for i in range(3) if i != ax]; a, b = (o2[0], o2[1]) if o2[1] == L else (o2[1], o2[0]) if o2[0] == L else (o2[0], o2[1])
            uvs.append([(loc[i][a] / tile + o[0] + k * .137, loc[i][b] / tile + o[1]) for i in f])
        s.add(vs, fs, uvs, tint, False)
    def tube(s, pts, rad, n=16, tile=1., cap=True, tint=None, closed=False):
        """a round bar along a line of points; rad a number or one per point"""
        P = [Vector(p) for p in pts]; m = len(P); r = rad if hasattr(rad, '__len__') else [rad] * m; vs, fs, uvs = [], [], []; N = None; l = 0; o = random.random(); tint = tint if tint is not None else random.uniform(.85, 1.1)
        for i, p in enumerate(P):
            t = (P[(i + 1) % m if closed else min(i + 1, m - 1)] - P[(i - 1) % m if closed else max(i - 1, 0)]).normalized()
            N = (t.orthogonal() if N is None else N - t * N.dot(t)).normalized(); B = t.cross(N)
            vs += [p + (N * math.cos(a) + B * math.sin(a)) * r[i] for a in (2 * math.pi * k / n for k in range(n))]
        for i in range(m if closed else m - 1):
            j = (i + 1) % m; d = (P[j] - P[i]).length; c = 2 * math.pi * max(r[i], r[j]) / tile
            for k in range(n):
                k1 = (k + 1) % n; fs.append((i * n + k, i * n + k1, j * n + k1, j * n + k)); a, b = k / n * c + o, (k + 1) / n * c + o; uvs.append(((a, l / tile + o), (b, l / tile + o), (b, (l + d) / tile + o), (a, (l + d) / tile + o)))
            l += d
        s.add(vs, fs, uvs, tint, True)
        if cap and not closed:
            for i, rev in ((0, True), (m - 1, False)):
                q = [vs[i * n + k] for k in range(n)]; uu = [(math.cos(6.2832 * k / n) * r[i] / tile + o, math.sin(6.2832 * k / n) * r[i] / tile + o) for k in range(n)]
                s.face(q[::-1] if rev else q, uu[::-1] if rev else uu, tint, False)
    def lathe(s, prof, c=(0, 0, 0), n=96, tile=.5, tint=1., q=None):
        c = Vector(c); q = q or Quaternion(); m = len(prof); vs = [c + q @ Vector((r * math.cos(6.283185307 * k / n), r * math.sin(6.283185307 * k / n), z)) for r, z in prof for k in range(n)]; fs, uvs = [], []; l = 0
        for i in range(m - 1):
            d = math.dist(prof[i], prof[i + 1])
            for k in range(n): k1 = (k + 1) % n; fs.append((i * n + k, i * n + k1, (i + 1) * n + k1, (i + 1) * n + k)); a, b = k / n, (k + 1) / n; uvs.append(((a, l / tile), (b, l / tile), (b, (l + d) / tile), (a, (l + d) / tile)))
            l += d
        s.add(vs, fs, uvs, tint, True)
    def obj(s, name, mats, coll, bevel=0., seg=2, origin=None, smooth_angle=None):
        me = bpy.data.meshes.new(name); V = np.array(s.v, np.float32)
        if origin is not None: V = V - np.array(origin, np.float32)
        me.from_pydata(V.tolist(), [], s.f); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.array(s.uv, np.float32).ravel())
        a = me.attributes.new('tint', 'FLOAT', 'CORNER'); a.data.foreach_set('value', np.array(s.t, np.float32)); me.polygons.foreach_set('use_smooth', np.array(s.sm, bool))
        for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
        me.validate(); o = bpy.data.objects.new(name, me); coll.objects.link(o); o.rotation_mode = 'QUATERNION'
        if origin is not None: o.location = origin
        if bevel:
            b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(40); b.harden_normals = True; b.use_clamp_overlap = True
        return o
def com(m):
    """centre of mass and volume of the closed parts of a mesh"""
    V = np.array(m.v); c = np.zeros(3); w = 0
    for f in m.f:
        for i in range(1, len(f) - 1): a, b, d = V[f[0]], V[f[i]], V[f[i + 1]]; k = np.dot(a, np.cross(b, d)) / 6; w += k; c += k * (a + b + d) / 4
    return c / w, abs(w)

# ---------------------------------------------------------------- node helpers
class Nodes:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s, kind, inputs=None, **kw):
        x = s.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(x, k, v)
        for k, v in (inputs or {}).items():
            i = x.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
            else: i.default_value = v
        return x
    def img(s, file, vec=None, color=False, alpha=None, interp='Linear'):
        p = TEX + file; im = bpy.data.images.get(file) or bpy.data.images.load(p); im.name = file
        if not color: im.colorspace_settings.name = 'Non-Color'
        x = s.n('TexImage', {'Vector': vec} if vec else {}, interpolation=interp); x.image = im; return x.outputs['Color']
    def math(s, op, a, b=0., c=0., clamp=False): return s.n('Math', {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]
    def ramp(s, x, a, b, lo=0., hi=1.): return s.n('MapRange', {'Value': x, 'From Min': a, 'From Max': b, 'To Min': lo, 'To Max': hi}, interpolation_type='SMOOTHSTEP').outputs[0]
    def lin(s, x, a, b, lo=0., hi=1.): return s.n('MapRange', {'Value': x, 'From Min': a, 'From Max': b, 'To Min': lo, 'To Max': hi}).outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=mode, clamp_factor=True)
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*v, 1) if len(v) == 3 else v
        return x.outputs[2]
    def gray(s, v): return s.n('CombineColor', {0: v, 1: v, 2: v}).outputs[0]
    def hsv(s, c, h=.5, sat=1., v=1.): return s.n('HueSaturation', {'Color': c, 'Hue': h, 'Saturation': sat, 'Value': v}).outputs[0]
    def uv(s, scale=1., rot=0., loc=(0, 0, 0)):
        u = s.n('UVMap', uv_map='UVMap').outputs[0]
        return u if scale == 1 and not rot and loc == (0, 0, 0) else s.n('Mapping', {'Vector': u, 'Scale': (scale,) * 3 if not hasattr(scale, '__len__') else scale, 'Rotation': (0, 0, rot), 'Location': loc}).outputs[0]
    def nor(s, c, k=1.): return s.n('NormalMap', {'Color': c, 'Strength': k}, uv_map='UVMap').outputs[0]
    def attr(s, name): return s.n('Attribute', attribute_name=name).outputs['Fac']
    def bsdf(s, **k):
        x = s.n('BsdfPrincipled', {a.replace('_', ' '): v for a, v in k.items()}); s.t.links.new(x.outputs[0], s.out.inputs[0]); return x
def photo(name, tex, sat=1., val=1., rough=(.5, .9), nk=1., tint=(1, 1, 1), metal=0., hue=.5):
    """plain photo material: UVs already count texture repeats"""
    N = Nodes(name); uv = N.uv(); c = N.hsv(N.img(tex + '_diff.jpg', uv, True), hue, sat, val); c = N.mix(1., c, tint, 'MULTIPLY'); c = N.mix(1., c, N.gray(N.attr('tint')), 'MULTIPLY')
    N.bsdf(Base_Color=c, Roughness=N.lin(N.img(tex + '_rough.jpg', uv), 0, 1, *rough), Normal=N.nor(N.img(tex + '_nor.jpg', uv), nk), Metallic=metal); return N.m

def mat_brick():
    N = Nodes('W_brick'); uv = N.uv(); t = 'brick_wall_02'; pos = N.n('NewGeometry').outputs['Position']; d = N.img(t + '_disp.jpg', uv)
    c = N.hsv(N.img(t + '_diff.jpg', uv, True), .505, .72, .92); c = N.mix(1., c, N.gray(N.attr('tint')), 'MULTIPLY')
    big = N.n('TexNoise', {'Vector': pos, 'Scale': .55, 'Detail': 7., 'Roughness': .62}).outputs[0]     # old whitewash that has come off in places
    z = N.n('SeparateXYZ', {0: pos}).outputs[2]; chip = N.n('TexNoise', {'Vector': pos, 'Scale': 13., 'Detail': 4., 'Roughness': .65}).outputs[0]     # small flakes
    run = N.n('TexNoise', {'Vector': N.n('Mapping', {'Vector': pos, 'Scale': (6., 6., .35)}).outputs[0], 'Scale': 1., 'Detail': 5., 'Roughness': .6}).outputs[0]     # old water runs
    k = N.math('ADD', N.math('ADD', big, N.math('MULTIPLY', N.math('SUBTRACT', chip, .56), .32)), N.math('MULTIPLY', N.math('SUBTRACT', d, .5), .22)); paint = N.ramp(k, .50, .56, 0., .93)
    dado = N.math('MULTIPLY', N.ramp(N.math('ADD', z, N.math('MULTIPLY', N.math('SUBTRACT', chip, .5), .035)), 1.42, 1.432, 1., 0.), N.ramp(k, .40, .47, 0., .95))             # lower part once painted grey green
    c = N.mix(paint, c, (.50, .475, .41)); c = N.mix(dado, c, (.215, .245, .215))
    dirt = N.ramp(z, 0, .55, .45, 1.); c = N.mix(1., c, N.gray(N.math('MULTIPLY', dirt, N.math('MULTIPLY', N.lin(big, .25, .75, .80, 1.12), N.ramp(run, .42, .68, 1.08, .70)))), 'MULTIPLY')
    N.bsdf(Base_Color=c, Roughness=N.lin(N.img(t + '_rough.jpg', uv), 0, 1, .55, .95), Normal=N.nor(N.img(t + '_nor.jpg', uv), 1.3), Specular_IOR_Level=.3); return N.m
def mat_floor():
    """UVs are metres / 2.1 m. Two photographed floors, the story map (dirt, polish, cracks) and a 0.16 mm grain for close-ups"""
    N = Nodes('W_concrete'); a, b = N.uv(), N.uv(.61, .7, (.3, .1, 0)); fine = N.uv(2.1 / .32, .35)
    st = N.n('SeparateColor', {0: N.img('floor_story.png', N.n('TexCoord').outputs['Generated'])}).outputs; dirt, pol, cr = st[0], st[1], st[2]
    ga, f2 = N.img('garage_floor_diff.jpg', a, True), N.img('concrete_floor_02_diff.jpg', b, True); g = N.img('grain_col.png', fine)
    c = N.mix(N.ramp(pol, .30, .75, .48, .12), N.hsv(ga, .5, .55, 1.55), N.hsv(f2, .5, .5, .85)); c = N.mix(1., c, N.gray(N.lin(g, .2, .8, .55, 1.45)), 'MULTIPLY')
    c = N.mix(1., c, N.gray(N.lin(dirt, .2, 1, 1.05, .34)), 'MULTIPLY'); c = N.mix(N.math('MULTIPLY', cr, .9, clamp=True), c, (.012, .011, .010))
    hv = N.n('Mapping', {'Vector': N.n('TexCoord').outputs['Object'], 'Scale': (1 / 1.7,) * 3, 'Location': (.5 - .9 / 1.7, .5 + 1. / 1.7, 0)}).outputs[0]
    hn = N.n('TexImage', {'Vector': hv}, extension='CLIP'); N.img('floor_hero.png'); hn.image = bpy.data.images['floor_hero.png']; hs = N.n('SeparateColor', {0: hn.outputs[0]}).outputs; inside = hn.outputs['Alpha']    # the close-up place around the last ball
    c = N.mix(inside, c, N.mix(1., c, N.gray(N.lin(hs[0], 0, 1, 1.42, .58)), 'MULTIPLY')); c = N.mix(N.math('MULTIPLY', hs[1], .8), c, (.03, .027, .024)); c = N.mix(N.math('MULTIPLY', hs[2], .75), c, (.40, .38, .34)); cr = N.math('MAXIMUM', cr, N.math('MULTIPLY', hs[1], .45))
    r = N.lin(N.img('garage_floor_rough.jpg', a), 0, 1, .42, .92); r = N.math('ADD', r, N.lin(pol, .3, .9, .10, -.16)); r = N.math('ADD', r, N.lin(g, 0, 1, .08, -.08), clamp=True)
    n = N.n('VectorMath', {0: N.nor(N.img('garage_floor_nor.jpg', a), .7), 1: N.nor(N.img('grain_nor.png', fine), 1.9)}, operation='ADD').outputs[0]
    n = N.n('VectorMath', {0: n, 1: N.n('NewGeometry').outputs['Normal']}, operation='SUBTRACT').outputs[0]; n = N.n('VectorMath', {0: n}, operation='NORMALIZE').outputs[0]
    n = N.n('Bump', {'Height': cr, 'Normal': n, 'Distance': .002, 'Strength': .8}, invert=True).outputs[0]
    N.bsdf(Base_Color=c, Roughness=r, Normal=n, Specular_IOR_Level=.4); return N.m
def mat_pane():
    """Dirty old glass: clear for shadow rays (no cost for the sun), dust on it catches the sun from behind"""
    N = Nodes('W_pane'); uv = N.uv(); g = N.n('NewGeometry'); pos = g.outputs['Position']
    d = N.n('TexNoise', {'Vector': pos, 'Scale': 3.1, 'Detail': 6., 'Roughness': .7}).outputs[0]; s = N.n('SeparateXYZ', {0: uv}).outputs
    e = N.math('MINIMUM', N.math('MINIMUM', s[0], N.math('SUBTRACT', 1., s[0])), N.math('MINIMUM', s[1], N.math('SUBTRACT', 1., s[1])))    # dirt collects in the corners
    k = N.math('MULTIPLY', N.math('ADD', N.ramp(d, .35, .75, .05, .42), N.ramp(e, 0, .16, .34, 0.)), N.attr('tint'), clamp=True); k = N.math('MAXIMUM', k, N.ramp(N.attr('tint'), 3., 4., 0., .93))     # frosted panes hide the outside everywhere
    tl = N.n('BsdfTranslucent', {'Color': N.mix(N.ramp(d, .3, .75), (.52, .53, .50), (.40, .385, .34))}); df = N.n('BsdfDiffuse', {'Color': (.30, .29, .26, 1)}); dust = N.n('MixShader', {0: .35, 1: tl.outputs[0], 2: df.outputs[0]})
    clear = N.n('MixShader', {0: N.n('LayerWeight', {'Blend': .12}).outputs['Fresnel'], 1: N.n('BsdfTransparent', {'Color': (.90, .95, .92, 1)}).outputs[0], 2: N.n('BsdfGlossy', {'Roughness': .03, 'Color': (1, 1, 1, 1)}).outputs[0]})
    x = N.n('MixShader', {0: k, 1: clear.outputs[0], 2: dust.outputs[0]}); N.t.links.new(x.outputs[0], N.out.inputs[0]); return N.m
def mat_plain(name, col, rough, metal=0., spec=.5, noise=0., nscale=30.):
    N = Nodes(name)
    if noise:
        f = N.n('TexNoise', {'Vector': N.n('TexCoord').outputs['Object'], 'Scale': nscale, 'Detail': 6., 'Roughness': .7}).outputs[0]
        c = N.mix(N.ramp(f, .3, .7), tuple(a * (1 - noise) for a in col), tuple(min(1, a * (1 + noise)) for a in col)); r = N.lin(f, .3, .7, min(1, rough * (1 + noise)), rough * (1 - noise))
        N.bsdf(Base_Color=c, Roughness=r, Metallic=metal, Specular_IOR_Level=spec, Normal=N.n('Bump', {'Height': f, 'Distance': .0006, 'Strength': noise}).outputs[0])
    else: N.bsdf(Base_Color=(*col, 1), Roughness=rough, Metallic=metal, Specular_IOR_Level=spec)
    return N.m
def mat_emit(name, col, k):
    N = Nodes(name); x = N.n('Emission', {'Color': (*col, 1), 'Strength': k}); N.t.links.new(x.outputs[0], N.out.inputs[0]); N.m.cycles.emission_sampling = 'NONE'; return N.m

# ---------------------------------------------------------------- brickwork: every brick is one whole photographed brick picked at random
def cut(rects, h):
    out = []
    for a, b, c, d in rects:
        A, B, C, D = max(a, h[0]), max(b, h[1]), min(c, h[2]), min(d, h[3])
        if A >= C - 1e-6 or B >= D - 1e-6: out.append((a, b, c, d)); continue
        out += [r for r in ((a, b, A, d), (C, b, c, d), (A, b, C, B), (A, D, C, d)) if r[2] - r[0] > 1e-5 and r[3] - r[1] > 1e-5]
    return out
BRICKS = None
def brickwork(m, o, u, v, W, Hh, holes=(), shift=0., rnd=random, rough=.0025, course=.075, bl=.2175):
    """fills the rectangle o + u*[0,W] + v*[0,Hh] (u x v = the visible side)"""
    global BRICKS; BRICKS = BRICKS or json.load(open(TEX + 'bricks.json')); o, u, v = Vector(o), Vector(u), Vector(v); n = u.cross(v)
    for r in range(math.ceil(Hh / course)):
        z = r * course; a = -bl * (1.5 if r % 2 else 1.) + shift; tone = rnd.uniform(.93, 1.07)
        while a < W:
            b = a + bl; R = BRICKS[rnd.randrange(20)]; k = rnd.randrange(7); u0, u1 = R['u'][k], R['u'][k + 1]; v0, v1 = 1 - R['v1'], 1 - R['v0']
            if rnd.random() < .5: u0, u1 = u1, u0
            t = tone * rnd.uniform(.74, 1.18); rc = [(max(a, 0), z, min(b, W), min(z + course, Hh))]
            for h in holes: rc = cut(rc, h)
            for x0, y0, x1, y1 in rc:
                if x1 - x0 < 1e-5: continue
                m.face([o + u * x + v * y for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(u0 + (x - a) / bl * (u1 - u0), v0 + (y - z) / course * (v1 - v0)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], t)
            a = b

# ---------------------------------------------------------------- colliders
def col(name, kind, pos, q=None, mass=0., **k):
    q = q or Quaternion(); d = dict(name=name, type=kind, pos=[round(float(x), 5) for x in pos], quat_wxyz=[round(float(x), 6) for x in q], mass=mass); d.update(k); return d
def zq(d): return Vector((0, 0, 1)).rotation_difference(Vector(d))
def cylc(p, q, r): p, q = Vector(p), Vector(q); return dict(type='cylinder', pos=[round(x, 5) for x in (p + q) / 2], quat_wxyz=[round(x, 6) for x in zq(q - p)], radius=r, height=round((q - p).length, 5))
def boxc(p, size, q=None): return dict(type='box', pos=[round(float(x), 5) for x in p], quat_wxyz=[round(float(x), 6) for x in (q or Quaternion())], size=list(size))

# ---------------------------------------------------------------- the room
def shell(C, M, O):
    R = random.Random(11); m = Mesh(); W = X1 - X0; D = Y1 - Y0; holes = [(Y1 - (c + w / 2), WZ0, Y1 - (c - w / 2), WZ1) for c, w in WINDOWS]
    brickwork(m, (X0, Y1, 0), (0, -1, 0), (0, 0, 1), D, H, holes, rnd=R); O['wall_window'] = m.obj('W_wall_window', M['brick'], C)
    m = Mesh(); brickwork(m, (X1, Y1, 0), (-1, 0, 0), (0, 0, 1), W, H, rnd=R); O['wall_back'] = m.obj('W_wall_back', M['brick'], C)
    m = Mesh(); brickwork(m, (X1, Y0, 0), (0, 1, 0), (0, 0, 1), D, H, rnd=R); O['wall_right'] = m.obj('W_wall_right', M['brick'], C)
    m = Mesh(); brickwork(m, (X0, Y0, 0), (1, 0, 0), (0, 0, 1), W, H, [DOOR_HOLE], rnd=R); O['wall_front'] = m.obj('W_wall_front', M['brick'], C)
    m = Mesh(); l = Mesh(); f = Mesh(); g = Mesh(); xo, xf = X0 - WD, X0 - .25
    for i, (c, w) in enumerate(WINDOWS):
        a, b = c - w / 2, c + w / 2; h = WZ1 - WZ0
        brickwork(m, (xo, b, WZ0), (1, 0, 0), (0, 0, 1), WD, h, shift=.1, rnd=R); brickwork(m, (X0, a, WZ0), (-1, 0, 0), (0, 0, 1), WD, h, shift=.1, rnd=R)
        brickwork(m, (xo, a, WZ0), (1, 0, 0), (0, 1, 0), WD + .02, w, shift=.04, rnd=R); brickwork(m, (X0 + .02, b, WZ0 - .075), (0, -1, 0), (0, 0, 1), w, .075, rnd=R)
        m.face([(X0, b, WZ0 - .075), (X0 + .02, b, WZ0 - .075), (X0 + .02, a, WZ0 - .075), (X0, a, WZ0 - .075)], [(0, 0), (.01, 0), (.01, 1), (0, 1)], .5)
        l.box((X0 - WD / 2 + .004, c, WZ1 + .11), (WD + .008, w + .5, .22), tile=1.3, tint=.9, rnd=R)     # lintel
        COL.append(col(f'W_sill_{i}', 'box', (X0 - WD / 2 + .01, c, WZ0 - .06), size=[WD + .02, w, .12]))
        # steel frame: thick outer frame, two stronger uprights, thin glazing bars
        def bar(y, z, ly, lz, dx=.03): f.box((xf, y, z), (dx, ly, lz), tile=1., tint=1., rnd=R)
        nx, nz = 6, 8; e = .035; pw, ph = (w - 2 * e) / nx, (h - 2 * e) / nz
        for y in (a + e / 2, b - e / 2): bar(y, WZ0 + h / 2, e, h, .05)
        for z in (WZ0 + e / 2, WZ1 - e / 2): bar(c, z, w - 2 * e, e, .05)
        for k in range(1, nx): bar(a + e + k * pw, WZ0 + h / 2, *((.040, h - 2 * e, .046) if k % 2 == 0 else (.021, h - 2 * e, .03)))
        for k in range(1, nz): bar(c, WZ0 + e + k * ph, w - 2 * e, .040 if k in (3,) else .021, .044 if k == 3 else .028)
        # an opening wing with its own thicker frame and a handle
        wy = a + e + (2.5 if i != 1 else 3.5) * pw; wz = WZ0 + e + 4 * ph; ww, wh = 2 * pw if False else pw, 2 * ph
        for s in (-1, 1): f.box((xf + .012, wy + s * (ww / 2 - .012), wz), (.032, .026, wh - .004), tint=1., rnd=R); f.box((xf + .012, wy, wz + s * (wh / 2 - .012)), (.032, ww - .004, .026), tint=1., rnd=R)
        f.box((xf + .05, wy, wz - wh / 2 + .03), (.012, .02, .15), tint=1., rnd=R)
        for ky in range(nx):
            for kz in range(nz):
                y0, z0 = a + e + ky * pw, WZ0 + e + kz * ph; tl = [R.gauss(0, .0025) for _ in range(2)]; dirt = R.uniform(.55, 1.25) * (1.25 if kz in (0, 7) else 1.) * (1.7 if R.random() < .07 else 1) if kz > 2 else R.uniform(4.2, 6.)    # the three lower rows are frosted
                g.face([(xf + tl[0], y0 + pw, z0), (xf - tl[0], y0, z0), (xf - tl[1], y0, z0 + ph), (xf + tl[1], y0 + pw, z0 + ph)], [(0, 0), (1, 0), (1, 1), (0, 1)], dirt)
    O['reveals'] = m.obj('W_reveals', M['brick'], C); O['lintels'] = l.obj('W_lintels', M['cement'], C, .006); O['frames'] = f.obj('W_window_frames', M['frame'], C, .003)
    p = O['panes'] = g.obj('W_window_glass', M['pane'], C); p.visible_shadow = False; p.visible_diffuse = False
    # floor: one flat sheet at z = 0
    m = Mesh(); d = 2.1; m.face([(X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)], [(X0 / d, Y0 / d), (X1 / d, Y0 / d), (X1 / d, Y1 / d), (X0 / d, Y1 / d)]); O['floor'] = m.obj('W_floor', M['floor'], C)
    # ceiling boards and beams
    m = Mesh(); m.face([(X0, Y1, H), (X1, Y1, H), (X1, Y0, H), (X0, Y0, H)], [(Y1 / 1.7, X0 / 1.7), (Y1 / 1.7, X1 / 1.7), (Y0 / 1.7, X1 / 1.7), (Y0 / 1.7, X0 / 1.7)]); O['ceiling'] = m.obj('W_ceiling', M['boards'], C)
    m = Mesh()
    for k in range(5): x = -3.4 + k * 1.95; m.box((x, (Y0 + Y1) / 2, H - .17), (.2, D, .34), tile=1.1, rnd=R); COL.append(col(f'W_beam_{k}', 'box', (x, (Y0 + Y1) / 2, H - .17), size=[.2, D, .34]))
    O['beams'] = m.obj('W_beams', M['timber'], C, .012, 3)
    for n, nn, d in (('W_floor', (0, 0, 1), 0), ('W_ceiling', (0, 0, -1), -H), ('W_wall_window', (1, 0, 0), X0), ('W_wall_right', (-1, 0, 0), -X1), ('W_wall_front', (0, 1, 0), Y0), ('W_wall_back', (0, -1, 0), -Y1)):
        k = dict(name=n, type='plane', normal=list(nn), d=d, mass=0., note='solid where normal . x < d')
        if n == 'W_wall_window': k['openings'] = [dict(y0=c - w / 2, y1=c + w / 2, z0=WZ0, z1=WZ1, glass_x=xf) for c, w in WINDOWS]
        COL.append(k)
DX0, DX1, DZ = .7, 3.0, 2.75; DOOR_HOLE = (DX0 - X0, 0, DX1 - X0, DZ)

def door(C, M, O):
    """old double workshop door in the front wall, 6 cm behind the bricks"""
    R = random.Random(4); m = Mesh(); s = Mesh(); y = Y0 - .06; k = 0; x = DX0 + .07; w = (DX1 - DX0 - .14) / 16
    for i in range(16): m.box((x + (i + .5) * w, y - .02 + R.gauss(0, .0015), DZ / 2 - .01), (w - .004, .04, DZ - .06), tile=1.6, rnd=R)
    for x0 in (DX0 + .07, (DX0 + DX1) / 2):
        for z in (.3, 1.35, 2.4): m.box((x0 + (DX1 - DX0 - .14) / 4, y + .015, z), ((DX1 - DX0 - .14) / 2 - .02, .03, .15), tile=1.6, rnd=R)
        for z in (.3, 2.4): s.box((x0 + (.32 if x0 < 1 else (DX1 - DX0 - .14) / 2 - .32), y + .034, z), (.62, .007, .05), rnd=R)
    for x in (DX0 + .035, DX1 - .035): m.box((x, y + .02, DZ / 2), (.07, .12, DZ), tile=1.6, rnd=R)
    m.box(((DX0 + DX1) / 2, y + .02, DZ - .035), (DX1 - DX0 - .14, .12, .07), tile=1.6, rnd=R); s.box(((DX0 + DX1) / 2, Y0 - .01, DZ + .06), (DX1 - DX0 + .4, .03, .12), rnd=R)
    s.tube([((DX0 + DX1) / 2 + .1, y + .035, 1.0), ((DX0 + DX1) / 2 + .1, y + .075, 1.02), ((DX0 + DX1) / 2 + .1, y + .075, 1.16), ((DX0 + DX1) / 2 + .1, y + .035, 1.18)], .008, 12)
    m.face([(DX0, Y0 - .11, 0), (DX1, Y0 - .11, 0), (DX1, Y0 - .11, DZ), (DX0, Y0 - .11, DZ)], [(0, 0), (1, 0), (1, 1), (0, 1)], .05)    # nothing bright behind the gaps
    m.face([(DX0, Y0 - .1, .001), (DX0, Y0, .001), (DX1, Y0, .001), (DX1, Y0 - .1, .001)][::-1], [(0, 0), (.1, 0), (.1, 1), (0, 1)], .4)
    O['door'] = m.obj('W_door', M['doorwood'], C, .003); O['door_iron'] = s.obj('W_door_iron', M['iron'], C, .0015)
    COL.append(col('W_door', 'box', ((DX0 + DX1) / 2, Y0 - .06, DZ / 2), size=[DX1 - DX0, .08, DZ]))

def stool(C, M, O, at=None, turn=None):
    at, turn = at or STOOL_AT, STOOL_TURN if turn is None else turn
    m = Mesh(); q = Quaternion((0, 0, 1), turn); R = random.Random(2); h = .60; parts = []; random.seed(3)
    def P(r, a, z): return Vector((r * math.cos(a), r * math.sin(a), z))
    # seat: thick turned disc with a worn edge, planks grain straight across it
    prof = [(0, h - .036), (.150, h - .036), (.160, h - .030), (.164, h - .018), (.162, h - .007), (.154, h - .001), (.12, h - .002), (0, h - .004)]; n = 72; vs = []; fs = []; uv = []
    for r, z in prof[1:-1]: vs += [P(r, 2 * math.pi * k / n, z) for k in range(n)]
    f = lambda v: (v.x / .7 + .3, v.y / .7 + v.z / .7 + .1)
    for i in range(len(prof) - 3):
        for k in range(n): k1 = (k + 1) % n; q4 = (i * n + k, i * n + k1, (i + 1) * n + k1, (i + 1) * n + k); fs.append(q4); uv.append([f(vs[j]) for j in q4])
    lo, hi = tuple(range(n))[::-1], tuple(range((len(prof) - 3) * n, (len(prof) - 2) * n)); fs += [lo, hi]; uv += [[f(vs[j]) for j in lo], [f(vs[j]) for j in hi]]; m.add([q @ v for v in vs], fs, uv, 1.05, True)
    parts.append(cylc((0, 0, h - .036), (0, 0, h), .163)); L = []
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2; p0, p1 = P(.105, a, h - .034), P(.185, a, 0); L.append((p0, p1)); d = p1 - p0
        m.tube([q @ (p0 + d * t) for t in (0, .1, .3, .5, .72, .9, .985, 1)], [.0135, .0145, .0165, .0175, .0165, .0145, .013, .0115], 20, .7); parts.append(cylc(p0, p1, .016))
    for z, pairs in ((.20, ((0, 1), (2, 3))), (.265, ((1, 2), (3, 0)))):
        for i, j in pairs:
            t = 1 - z / (h - .034); A, B = [L[x][0].lerp(L[x][1], t) for x in (i, j)]; m.tube([q @ A.lerp(B, s) for s in (0, .15, .5, .85, 1)], [.0075, .0095, .011, .0095, .0075], 14, .7); parts.append(cylc(A, B, .0105))
    c, V = com(m); c = Vector(c); o = m.obj('W_stool', M['oldwood'], C, 0, origin=c); o.location = Vector((at[0], at[1], .0016)) + c; O['stool'] = o
    for p in parts:
        v = q @ Vector(p['pos']) - c; p['pos'] = [round(x, 5) for x in v]; p['quat_wxyz'] = [round(x, 6) for x in q @ Quaternion(p['quat_wxyz'])]
    COL.append(col('W_stool', 'compound', o.location, mass=round(V * 640, 2), parts=parts, note='parts are in the frame of the object (origin = centre of mass)'))

def bucket(C, M, O):
    at = BUCKET_AT
    m = Mesh(); h, r0, r1, t = .27, .102, .146, .0016; n = 96
    rad = lambda z: r0 + (r1 - r0) * z / h
    out = [(0, .006), (r0 - .006, .006), (r0 - .003, 0), (r0 + .002, .001)]; 
    for k in range(1, 40):
        z = h * k / 40; b = sum(.0022 * math.exp(-((z - s) / .0035) ** 2) for s in (.060, .070, .195, .205)); out.append((rad(z) + b, z))
    rim = [(r1 + .004 * math.sin(a) + .002, h - .004 + .004 * math.cos(a)) for a in (math.pi, 2.6, 2.1, 1.57, 1.0, .5, 0, -.6, -1.2)]
    inn = [(rad(z) - t, z) for z in (h - .008, .205, .2, .195, .15, .1, .07, .065, .06, .02, .0095)] + [(r0 - .008, .0076), (0, .0076)]
    m.lathe(out + rim + inn, n=n, tile=.35)
    for s in (-1, 1):
        m.box((s * (r1 + .004), 0, h - .032), (.003, .034, .044), tint=1.); m.tube([(s * (r1 + .001), 0, h - .026), (s * (r1 + .012), 0, h - .026)], .0045, 12, tint=1.)
    fall = math.radians(8); ra = r1 + .010; pts = [Vector((ra * math.cos(a), -ra * 1.0 * math.sin(a) * math.cos(fall), h - .026 + ra * math.sin(a) * math.sin(fall))) for a in np.linspace(0, math.pi, 40)]; m.tube(pts, .0024, 10, tint=.8)
    c = Vector((0, 0, .118)); q = Quaternion((0, 0, 1), .9); o = m.obj('W_bucket', M['zinc'], C, 0, origin=c); o.location = Vector((*at, c.z)); o.rotation_quaternion = q; O['bucket'] = o
    COL.append(col('W_bucket', 'open_cone', o.location, q, 1.35, radius_bottom=r0, radius_top=r1, height=h, wall=.003, bottom_z=round(-c.z, 5), note='open at the top (+z); bottom plate at bottom_z in the frame of the object; origin = centre of mass'))

def rope(C, M, O):
    at = ROPE_AT
    R = random.Random(8); path = []; T = 9.4; n = 1500; lay = [(0, .19), (0, .165), (0, .215), (1, .20), (1, .175), (2, .19), (1, .222), (2, .165), (3, .182), (3, .185)]
    for i in range(n):
        t = T * i / (n - 1); k = min(int(t), 8); f = t - k; f = f * f * (3 - 2 * f); z = lay[k][0] * (1 - f) + lay[k + 1][0] * f; r = lay[k][1] * (1 - f) + lay[k + 1][1] * f
        a = 2 * math.pi * t; path.append(Vector((r * math.cos(a) * (1 + .05 * math.sin(3 * t)), r * math.sin(a) * (1 - .04 * math.cos(2.3 * t)), .0115 + z * .0185 + .0015 * math.sin(a * 2.3 + k))))
    a = 2 * math.pi * T; e = path[-1]; d = (path[-1] - path[-2]).normalized()     # loose end runs out over the floor
    for i in range(1, 120): s = i / 120; d = Quaternion((0, 0, 1), -.022 * math.cos(s * 5)) @ d; p = path[-1] + d * .0055; p.z = .0115 + (e.z - .0115) * max(0, 1 - s * 3) ** 2; path.append(p)
    m = Mesh(); N = Vector((0, 0, 1)); L = 0; F = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); N = (N - t * N.dot(t)).normalized(); F.append((p, N.copy(), t.cross(N), L)); L += (path[min(i + 1, len(path) - 1)] - p).length
    for s in range(3): m.tube([p + (n1 * math.cos(6.2832 * l / .058 + s * 2.0944) + b * math.sin(6.2832 * l / .058 + s * 2.0944)) * .0058 for p, n1, b, l in F], .0060, 7, .1)
    o = m.obj('W_rope', M['rope'], C, 0, origin=(0, 0, 0)); o.location = (*at, 0); O['rope'] = o
    COL.append(col('W_rope', 'compound', (*at, 0), parts=[dict(type='tube', pos=[0, 0, .0395], quat_wxyz=[1, 0, 0, 0], radius_in=.148, radius_out=.244, height=.079)] + [cylc(path[i], path[min(i + 13, len(path) - 1)], .0115) for i in range(n - 40, len(path) - 1, 13)], note='lies still; ring standing on the floor'))

def ladder(C, M, O):
    """leans on the back wall"""
    m = Mesh(); random.seed(6); L, w = 3.6, .40; foot, top = Vector((-1.05, Y1 - .95, 0)), None; a = math.asin(.93 / L); q = Quaternion((1, 0, 0), -a); parts = []
    base = foot + Vector((0, 0, .012))
    for s in (-1, 1): c = base + q @ Vector((s * w / 2, 0, L / 2)); m.box(c, (.028, .068, L), q, 1.2); parts.append(boxc(c, (.028, .068, L), q))
    for k in range(12):
        z = .27 + k * .28; A, B = [base + q @ Vector((s * w / 2, 0, z)) for s in (-1, 1)]; m.tube([A, A.lerp(B, .2), A.lerp(B, .5), A.lerp(B, .8), B], [.0125, .0145, .0155, .0145, .0125], 16, .8); parts.append(cylc(A, B, .015))
    c = base + q @ Vector((0, 0, L / 2)); o = m.obj('W_ladder', M['oldwood'], C, .003, origin=c); O['ladder'] = o
    for p in parts: p['pos'] = [round(float(x), 5) for x in Vector(p['pos']) - c]
    COL.append(col('W_ladder', 'compound', c, mass=0., parts=parts, note='stands still; true mass about 9 kg'))

def bench(C, M, O):
    """heavy workbench along the back wall, right corner, with a vice"""
    R = random.Random(9); m = Mesh(); s = Mesh(); x0, x1, y0, y1, z = 1.7, 4.3, Y1 - .72, Y1 - .04, .88
    for k in range(4): d = (y1 - y0) / 4; m.box(((x0 + x1) / 2 + R.gauss(0, .008), y0 + (k + .5) * d, z - .035 + R.gauss(0, .001)), (x1 - x0, d - .004, .07), tile=1.4, rnd=R)
    legs = [(x, y) for x in (x0 + .1, x1 - .1) for y in (y0 + .08, y1 - .08)]
    for x, y in legs: m.box((x, y, (z - .07) / 2), (.09, .09, z - .07), tile=1.4, rnd=R); COL.append(col('W_bench_leg', 'box', (x, y, (z - .07) / 2), size=[.09, .09, z - .07]))
    for y in (y0 + .08, y1 - .08): m.box(((x0 + x1) / 2, y, z - .14), (x1 - x0 - .29, .035, .13), tile=1.4, rnd=R)
    for k in range(3): m.box(((x0 + x1) / 2, y0 + .16 + k * .19, .215), (x1 - x0 - .06, .175, .025), tile=1.4, rnd=R)
    COL.append(col('W_bench_top', 'box', ((x0 + x1) / 2, (y0 + y1) / 2, z - .035), size=[x1 - x0, y1 - y0, .07])); COL.append(col('W_bench_shelf', 'box', ((x0 + x1) / 2, (y0 + y1) / 2, .215), size=[x1 - x0 - .06, y1 - y0 - .1, .025]))
    vx, vy = x0 + .45, y0 + .1
    s.box((vx, vy + .03, z + .015), (.15, .17, .03), rnd=R); s.box((vx, vy + .06, z + .07), (.08, .1, .09), rnd=R); s.box((vx, vy + .03, z + .135), (.13, .035, .05), rnd=R); s.box((vx, vy - .04, z + .135), (.13, .035, .05), rnd=R); s.box((vx, vy - .05, z + .085), (.06, .1, .06), rnd=R)
    s.tube([(vx, vy - .05, z + .085), (vx, vy - .19, z + .085)], .011, 16); s.tube([(vx - .1, vy - .18, z + .06), (vx + .1, vy - .18, z + .11)], .006, 12); COL.append(col('W_vice', 'box', (vx, vy, z + .08), size=[.13, .2, .16]))
    O['bench'] = m.obj('W_bench', M['benchwood'], C, .005, 2); O['vice'] = s.obj('W_vice', M['iron'], C, .004)

def pipes(C, M, O):
    R = random.Random(12); m = Mesh(); random.seed(12); yb, xw = Y1 - .3, X0 + .042
    for z in (.2, .36): m.tube([(xw, Y0 + .02, z), (xw, yb, z)], .027, 20, .8)
    for y in np.arange(Y0 + .7, yb, 1.75): m.box((X0 + .02, y, .28), (.04, .03, .26), tint=1., rnd=R)
    for i, (c, w) in enumerate(WINDOWS):     # cast iron radiator under every window
        n, pitch, xr = 20, .062, X0 + .165
        for k in range(n):
            yk = c + (k - (n - 1) / 2) * pitch; f = .0 if 0 < k < n - 1 else .10
            for dx in (-.045, .045): m.tube([(xr + dx, yk, z) for z in (.13, .17, .22, .55, .60, .64)], [.017, .024, .0205, .0205, .024, .017], 14, .8, tint=.9)
            for z in (.155, .615): m.tube([(xr + a, yk, z + b) for a, b in ((-.072, -.012), (-.066, 0), (-.03, .004), (.03, .004), (.066, 0), (.072, -.012))], [.012, .021, .026, .026, .021, .012], 14, .8, tint=.9); m.tube([(xr, yk - pitch / 2, z), (xr, yk + pitch / 2, z)], .019, 14, .8, tint=.8)
            if f:
                for dx in (-.045, .045): m.tube([(xr + dx, yk, .0), (xr + dx, yk, .13)], [.018, .014], 12, .8, tint=.85)
        e = c + n / 2 * pitch; m.tube([(xr, e - .01, .155), (xr, e + .07, .155), (xr - .02, e + .09, .16), (xw, e + .10, .2)], .012, 12, .8); COL.append(col(f'W_radiator_{i}', 'box', (xr, c, .325), size=[.18, n * pitch, .65]))
    x = X1 - .1; y = 2.6     # upright pipes on the right wall with couplings, and a thin one that goes along below the beams
    for k, r in ((0, .045), (.2, .03)):
        m.tube([(x, y + k, 0), (x, y + k, H)], r, 24, .8)
        for z in (.5, 2.3, 4.2): m.tube([(x, y + k, z - .05), (x, y + k, z + .05)], r + .009, 24, .8)
        for z in (1.3, 3.3): m.box((X1 - .04, y + k, z), (.08, .05, .03), tint=1., rnd=R)
        COL.append(col('W_pipe_up', 'cylinder', (x, y + k, H / 2), radius=r + .005, height=H))
    m.tube([(X1 - .05, Y0 + .02, 3.3), (X1 - .05, 1.0, 3.3), (X1 - .05, 1.05, 3.28), (X1 - .05, 1.07, 3.2), (X1 - .05, 1.07, 1.62)], .012, 14, .8)    # conduit down to a switch box
    m.box((X1 - .05, 1.07, 1.5), (.1, .2, .26), tint=1.3, rnd=R); m.box((X1 - .105, 1.07, 1.5), (.02, .03, .08), tint=.6, rnd=R)
    O['pipes'] = m.obj('W_pipes', M['oldpaint'], C, .002); COL.append(col('W_pipes_low', 'box', (xw, (Y0 + yb) / 2, .28), size=[.056, yb - Y0, .22])); COL.append(col('W_switch', 'box', (X1 - .055, 1.07, 1.5), size=[.12, .2, .26]))

def light(C, O):
    import look
    s = bpy.data.lights.new('W_sun', 'SUN'); s.energy = look.SUN; s.color = look.SUN_COL; s.angle = math.radians(look.SUN_SIZE_DEG); o = bpy.data.objects.new('W_sun', s); C.objects.link(o); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = SUN_DIR.to_track_quat('Z', 'Y'); O['sun'] = o
    for i, (c, w) in enumerate(WINDOWS):     # the sky, sampled directly at the windows
        a = bpy.data.lights.new(f'W_sky_{i}', 'AREA'); a.shape = 'RECTANGLE'; a.size, a.size_y = w - .1, WZ1 - WZ0 - .1; a.energy = look.SKY * math.pi * a.size * a.size_y; a.color = look.SKY_COL
        o = bpy.data.objects.new(a.name, a); C.objects.link(o); o.location = (X0 - .2, c, (WZ0 + WZ1) / 2); o.rotation_euler = Vector((1, 0, 0)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = o.visible_glossy = o.visible_transmission = False; O[a.name] = o
    a = bpy.data.lights.new('W_fill', 'AREA'); a.shape = 'RECTANGLE'; a.size, a.size_y = 6., 3.; a.energy = look.FILL * math.pi * 18; a.color = look.FILL_COL; o = bpy.data.objects.new('W_fill', a); C.objects.link(o)
    o.location = (X1 - .15, -.4, 2.6); o.rotation_euler = Vector((-1, 0, -.1)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = o.visible_glossy = o.visible_transmission = False; O['fill'] = o
    look.world()

def outside(C, M, O):
    """hazy roofs far away, seen through dirty panes"""
    R = random.Random(21); m = Mesh()
    for x, z0, k in ((-60, 4.5, 1.), (-32, 2.2, .6)):
        y = -60.
        while y < 70:
            w = R.uniform(4, 11); h = z0 + R.uniform(0, 3.2); g = R.choice([0, 0, 1.6, 2.4]); m.face([(x, y + w, -8), (x, y, -8), (x, y, h), (x, y + w / 2, h + g), (x, y + w, h)], [(0, 0)] * 5, k * R.uniform(.92, 1.06)); y += w * R.uniform(.9, 1.2)
            if R.random() < .3: m.face([(x + .1, y + .8, h), (x + .1, y, h), (x + .1, y, h + 2.6), (x + .1, y + .8, h + 2.6)], [(0, 0)] * 4, k)
    o = O['outside'] = m.obj('W_outside', M['haze'], C); o.visible_shadow = o.visible_diffuse = False

def crumbs(C, M, O, hero=(.9, -1.), seed=17):
    """loose grit, sand and a few fibres on the concrete. Near the last ball fine and dense (under .45 mm, balls roll over it), larger bits only far out and along the walls"""
    g = np.random.default_rng(seed); t = (1 + 5 ** .5) / 2; ico = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]) / (1 + t * t) ** .5
    F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    n1, n2, n3 = 5200, 1600, 1500; a = g.uniform(0, 6.2832, n1); r = .95 * g.random(n1) ** .8; p1 = np.c_[hero[0] + r * np.cos(a), hero[1] + r * np.sin(a)]; s1 = np.clip(g.lognormal(math.log(.00017), .5, n1), .00008, .00042)
    p2 = np.c_[g.uniform(X0, X1, n2), g.uniform(Y0, Y1, n2)]; s2 = np.clip(g.lognormal(math.log(.00025), .5, n2), .0001, .0014); s2 = np.where(np.hypot(*p2.T) < 2.2, np.minimum(s2, .0003), s2)
    e = g.exponential(.05, n3) + .004; w = g.integers(0, 4, n3); u = g.random(n3); p3 = np.where((w == 0)[:, None], np.c_[X0 + e, Y0 + u * (Y1 - Y0)], np.where((w == 1)[:, None], np.c_[X1 - e, Y0 + u * (Y1 - Y0)], np.where((w == 2)[:, None], np.c_[X0 + u * (X1 - X0), Y0 + e], np.c_[X0 + u * (X1 - X0), Y1 - e]))); s3 = np.clip(g.lognormal(math.log(.0011), .6, n3), .0003, .006)
    P = np.r_[p1, p2, p3]; S = np.r_[s1, s2, s3]; n = len(P); q = np.array([Quaternion(x).normalized().to_matrix() for x in g.normal(size=(n, 4))]); shp = g.uniform(.55, 1.25, (n, 1, 3)) * S[:, None, None]
    V = np.einsum('nij,nkj->nki', q, ico[None] * g.uniform(.72, 1.15, (n, 12, 1)) * shp); V[:, :, 2] -= V[:, :, 2].min(1)[:, None] + S[:, None] * .25; V[:, :, :2] += P[:, None]
    me = bpy.data.meshes.new('W_crumbs'); me.from_pydata(V.reshape(-1, 3).tolist(), [], (F[None] + 12 * np.arange(n)[:, None, None]).reshape(-1, 3).tolist()); me.attributes.new('tint', 'FLOAT', 'POINT').data.foreach_set('value', np.repeat(g.random(n), 12).astype(np.float32)); me.polygons.foreach_set('use_smooth', np.zeros(n * 20, bool)); me.materials.append(M['crumb'])
    O['crumbs'] = bpy.data.objects.new('W_crumbs', me); C.objects.link(O['crumbs']); m = Mesh(); random.seed(5)
    for k in range(46):    # lint and wood fibres
        x, y = (hero[0] + g.normal(0, .35), hero[1] + g.normal(0, .35)) if k < 26 else g.uniform((X0, Y0), (X1, Y1)); a, c, L = g.uniform(0, 6.28), g.normal(0, 90), g.uniform(.003, .016); N = 12; ps = []
        for i in range(N): ps.append((x, y, .0001 + .0005 * abs(math.sin(i * .6 + k)) * (k % 3 > 0))); a += c * L / N * (1 + math.sin(i + k)); x += L / N * math.cos(a); y += L / N * math.sin(a)
        m.tube(ps, .00003 if k % 3 else .00010, 5, tint=float(g.uniform(.3, 1)))
    O['fibres'] = m.obj('W_fibres', M['crumb'], C)

def materials():
    M = dict(brick=mat_brick(), floor=mat_floor(), pane=mat_pane())
    M['cement'] = photo('W_cement', 'granular_concrete', .5, 1.1); M['boards'] = photo('W_boards', 'old_planks_02', .5, 1.5, (.6, .95)); M['timber'] = photo('W_timber', 'rough_wood', .8, .62, (.6, .95), 1.2)
    M['doorwood'] = photo('W_doorwood', 'rough_wood', .35, .85, (.5, .9), .8, (.62, .86, .84)); M['oldwood'] = photo('W_oldwood', 'rough_wood', .95, .9, (.4, .8), .6, (1., .86, .68)); M['benchwood'] = photo('W_benchwood', 'rough_wood', .9, .72, (.45, .85), .8, (1, .84, .66))
    M['frame'] = mat_plain('W_frame', (.045, .055, .05), .55, 0, .4, .45, 22.); M['iron'] = mat_plain('W_iron', (.05, .046, .042), .5, .6, .5, .4, 40.); M['oldpaint'] = mat_plain('W_oldpaint', (.20, .205, .185), .5, 0, .5, .3, 9.)
    M['zinc'] = mat_plain('W_zinc', (.46, .47, .47), .42, 1., .5, .3, 26.); M['rope'] = mat_plain('W_rope', (.36, .27, .16), .9, 0, .2, .35, 90.)
    N = Nodes('W_crumb'); N.bsdf(Base_Color=N.mix(N.attr('tint'), (.07, .06, .05), (.42, .38, .31)), Roughness=.85); M['crumb'] = N.m
    N = Nodes('W_haze'); e = N.n('Emission', {'Color': (.50, .54, .60, 1), 'Strength': N.math('MULTIPLY', N.attr('tint'), .62)}); N.t.links.new(e.outputs[0], N.out.inputs[0]); N.m.cycles.emission_sampling = 'NONE'; M['haze'] = N.m
    return M
def build(collection='Workshop'):
    COL.clear(); C = bpy.data.collections.new(collection); bpy.context.scene.collection.children.link(C); O = {}; M = materials()
    shell(C, M, O); door(C, M, O); stool(C, M, O); bucket(C, M, O); rope(C, M, O); ladder(C, M, O); bench(C, M, O); pipes(C, M, O); crumbs(C, M, O); outside(C, M, O); light(C, O); return O
def colliders(path=HERE + '/colliders.json'):
    json.dump(dict(units='metres, kg, world frame; quaternions w x y z; cylinders along local z; mass 0 = fixed', shapes=COL), open(path, 'w'), indent=1); return COL
if __name__ == '__main__':
    sys.path.insert(0, HERE); O = build(); colliders(); print('colliders', len(COL), 'points', sum(len(o.data.vertices) for o in O.values() if o.type == 'MESH'))
