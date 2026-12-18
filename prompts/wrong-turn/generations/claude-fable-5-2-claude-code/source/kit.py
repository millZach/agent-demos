"""Building blocks: sculpting from distance fields, parametric cloth and knit, groomed hair, materials."""
import bpy, math, numpy as np, openvdb
from mathutils import Vector, Matrix, Euler
rng = np.random.default_rng(7)
TAU = math.tau

# ---------- distance fields (all take an (N,3) array) ----------
def V(*a): return np.array(a, np.float32)
def ellipsoid(p, c, r):
    q = p - V(*c); r = V(*r); k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / (r * r), axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def sphere(p, c, r): return np.linalg.norm(p - V(*c), axis=1) - r
def capsule(p, a, b, ra, rb=None):
    a, b = V(*a), V(*b); rb = ra if rb is None else rb; ab = b - a; h = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(p - a - h[:, None] * ab, axis=1) - (ra + (rb - ra) * h)
def rbox(p, c, half, r):
    q = np.abs(p - V(*c)) - (V(*half) - r); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r
def torus(p, c, R, r, axis=2):
    q = p - V(*c); o = [i for i in range(3) if i != axis]; return np.hypot(np.hypot(q[:, o[0]], q[:, o[1]]) - R, q[:, axis]) - r
def U(a, b, k=0):  # smooth union
    if not k: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * h * k / 6
def S(a, b, k=0):  # a minus b
    return -U(-a, b, k)
def I(a, b, k=0): return -U(-a, -b, k)

def link(o, col=None): (col or bpy.context.scene.collection).objects.link(o); return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); o.location = loc; o.parent = parent; return link(o)
def mesh(name, verts, faces, material=None, smooth=True, parent=None, uv=None):
    m = bpy.data.meshes.new(name); verts = np.asarray(verts, np.float32); faces = np.asarray(faces, np.int32); n = faces.shape[1]
    m.vertices.add(len(verts)); m.vertices.foreach_set('co', verts.ravel()); m.loops.add(faces.size); m.loops.foreach_set('vertex_index', faces.ravel()); m.polygons.add(len(faces)); m.polygons.foreach_set('loop_start', np.arange(0, faces.size, n, dtype=np.int32))
    if uv is not None: l = m.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.asarray(uv, np.float32)[faces.ravel()].ravel())
    m.update(calc_edges=True); m.validate()
    if smooth: m.polygons.foreach_set('use_smooth', np.ones(len(m.polygons), bool))
    o = bpy.data.objects.new(name, m); o.parent = parent
    if material: m.materials.append(material)
    return link(o)
def sculpt(name, fn, lo, hi, voxel, material=None, parent=None):
    lo, hi = np.array(lo, float), np.array(hi, float); n = np.ceil((hi - lo) / voxel).astype(int) + 1
    ax = [np.float32(lo[i] + np.arange(n[i]) * voxel) for i in range(3)]; out = np.empty(n, np.float32)
    for i in range(n[0]):
        g = np.stack(np.meshgrid(ax[0][i:i + 1], ax[1], ax[2], indexing='ij'), -1).reshape(-1, 3); out[i] = fn(g).reshape(n[1], n[2])
    bg = 4 * voxel; grid = openvdb.FloatGrid(bg); grid.copyFromArray(np.clip(out, -bg, bg)); pts, quads = grid.convertToQuads(0.0)
    pts = pts * voxel + lo; a, b, c = pts[quads[:, 0]], pts[quads[:, 1]], pts[quads[:, 2]]
    ctr = a; nrm = np.cross(b - a, c - a); nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9); k = rng.integers(0, len(ctr), 800)
    if (fn(np.float32(ctr[k] + nrm[k] * voxel)) - fn(np.float32(ctr[k] - nrm[k] * voxel))).mean() < 0: quads = quads[:, ::-1]
    return mesh(name, pts, quads, material, parent=parent)
def grid(name, P, material=None, wrap=True, parent=None):  # P: (rows, cols, 3)
    r, c, _ = P.shape; i = np.arange(r - 1)[:, None]; j = np.arange(c if wrap else c - 1)[None]; j2 = (j + 1) % c
    f = np.stack([i * c + j, i * c + j2, (i + 1) * c + j2, (i + 1) * c + j], -1).reshape(-1, 4)
    uv = np.stack(np.meshgrid(np.arange(c) / c, np.arange(r) / (r - 1)), -1).reshape(-1, 2)
    return mesh(name, P.reshape(-1, 3), f, material, parent=parent, uv=uv)
def lathe(name, prof, material=None, parent=None, seg=160, axis='Z'):  # prof: [(radius, height)]
    prof = np.array(prof, float); a = np.arange(seg) / seg * TAU
    P = np.stack([prof[:, 0:1] * np.cos(a), prof[:, 0:1] * np.sin(a), np.repeat(prof[:, 1:2], seg, 1)], -1)
    if axis == 'Y': P = np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)  # height points at the camera
    return grid(name, P, material, parent=parent)
def rounded(prof, r=.03, n=5):  # round the corners of a lathe profile
    prof = [np.array(p, float) for p in prof]; out = [prof[0]]
    for a, b, c in zip(prof, prof[1:], prof[2:]):
        da, dc = a - b, c - b; la, lc = np.linalg.norm(da), np.linalg.norm(dc); q = min(r, la * .48, lc * .48); s, e = b + da / la * q, b + dc / lc * q
        out += [(1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e for t in np.linspace(0, 1, n)]
    return out + [prof[-1]]
def box(name, c, size, bevel=.04, material=None, parent=None, rot=(0, 0, 0), seg=3):
    x, y, z = [s / 2 for s in size]; v = [(i, j, k) for i in (-x, x) for j in (-y, y) for k in (-z, z)]
    o = mesh(name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], material, parent=parent); o.location = c; o.rotation_euler = rot
    m = o.modifiers.new('b', 'BEVEL'); m.width = min(bevel, min(size) * .49); m.segments = seg; m.limit_method = 'NONE'; return o
def bez(P, n):  # Catmull-Rom through points
    P = np.array(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); t = np.linspace(0, len(P) - 1 - 1e-6, n); i = t.astype(int); f = (t - i)[:, None]
    a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]; return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
def frames(C):  # rotation-minimising frames along a centre line
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); n = np.cross(T[0], [0, 0, 1.]); n = n if np.linalg.norm(n) > .1 else np.cross(T[0], [1., 0, 0]); N = [n / np.linalg.norm(n)]
    for t in T[1:]: m = N[-1] - t * (N[-1] @ t); N.append(m / np.linalg.norm(m))
    N = np.array(N); return T, N, np.cross(T, N)
def tube(name, pts, radius, material=None, parent=None, n=80, seg=24, fn=None):  # fn(v, angle) -> radius multiplier
    C = bez(pts, n); T, N, B = frames(C); a = np.arange(seg) / seg * TAU; v = np.linspace(0, 1, n)[:, None]; R = np.full((n, seg), 1.) * (radius(v) if callable(radius) else radius)
    if fn: R = R * fn(v, a[None])
    return grid(name, C[:, None] + R[..., None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None]), material, parent=parent)

def retube(o, pts, radius, fn=None, n=420, seg=28):  # rebend an existing tube in place
    C = bez([tuple(q) for q in pts], n); T, N, B = frames(C); a = np.arange(seg) / seg * TAU; v = np.linspace(0, 1, n)[:, None]; R = np.full((n, seg), float(radius)) * (fn(v, a[None]) if fn else 1)
    o.data.vertices.foreach_set('co', np.float32(C[:, None] + R[..., None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None])).ravel()); o.data.update()

def vnoise(p, seed=0):  # smooth value noise on (...,3)
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f)
    def h(a, b, c): x = (a * 374761393 + b * 668265263 + c * 2147483647 + seed * 974711) & 0xffffffff; x = ((x ^ (x >> 13)) * 1274126177) & 0xffffffff; return ((x ^ (x >> 16)) & 0xffff) / 65535.
    o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + h(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c) * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return o * 2 - 1

def hair(name, strands, radius, material, parent=None, taper=.25):  # strands: (N, K, 3)
    n, k, _ = strands.shape; h = bpy.data.hair_curves.new(name); h.add_curves([k] * n); h.attributes['position'].data.foreach_set('vector', np.asarray(strands, np.float32).ravel())
    r = h.attributes.new('radius', 'FLOAT', 'POINT'); w = np.linspace(1, taper, k)[None] * np.broadcast_to(np.asarray(radius, float).reshape(-1, 1), (n, 1)); r.data.foreach_set('value', np.float32(w).ravel())
    h.materials.append(material); o = bpy.data.objects.new(name, h); o.parent = parent; return link(o)

# ---------- materials ----------
def hexc(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c) + (1,)
class Mat:
    """Thin wrapper: m = Mat('name', base='#..', rough=.4); m.bump(m.noise(40), .2)"""
    def __init__(s, name, base='#808080', rough=.5, metal=0, **kw):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.p = s.t.nodes['Principled BSDF']; s.co = None
        s.set(**{'Base Color': hexc(base) if isinstance(base, str) else base, 'Roughness': rough, 'Metallic': metal}); s.set(**{k.replace('_', ' '): v for k, v in kw.items()})
    def set(s, **kw):
        for k, v in kw.items():
            i = s.p.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
            else: i.default_value = hexc(v) if isinstance(v, str) else v
        return s
    def n(s, kind, _out=0, **kw):
        x = s.t.nodes.new(kind)
        for k, v in kw.items():
            if hasattr(x, k) and k not in x.inputs: setattr(x, k, v)
            else:
                i = x.inputs[int(k[1:])] if k[0] == 'i' and k[1:].isdigit() else x.inputs[k.replace('_', ' ')]
                if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
                else: i.default_value = hexc(v) if isinstance(v, str) else v
        return x.outputs[_out]
    def obj(s): return s.n('ShaderNodeTexCoord', 3)
    def uv(s): return s.n('ShaderNodeTexCoord', 2)
    def scale(s, co, v): return s.n('ShaderNodeMapping', Vector=co, Scale=v)
    def noise(s, sc, detail=4, co=None, dist=0, rough=.55): return s.n('ShaderNodeTexNoise', Vector=co or s.obj(), Scale=sc, Detail=detail, Distortion=dist, Roughness=rough)
    def ramp(s, f, stops):
        x = s.t.nodes.new('ShaderNodeValToRGB'); s.t.links.new(f, x.inputs[0]); e = x.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = hexc(c) if isinstance(c, str) else (c, c, c, 1)
        return x.outputs[0]
    def math(s, op, a, b=0., c=0.): x = s.t.nodes.new('ShaderNodeMath'); x.operation = op; [s.t.links.new(v, x.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(x.inputs[i], 'default_value', v) for i, v in enumerate((a, b, c))]; return x.outputs[0]
    def mix(s, f, a, b):
        x = s.t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, x.inputs[i])
            else: x.inputs[i].default_value = hexc(v) if isinstance(v, str) else v
        return x.outputs[2]
    def bump(s, h, strength=.3, dist=.02):
        prev = s.p.inputs['Normal'].links; kw = {'Normal': prev[0].from_socket} if prev else {}
        s.set(Normal=s.n('ShaderNodeBump', Strength=strength, Distance=dist, Height=h, **kw)); return s
def glow(name, col, power): return Mat(name, base='#000000', rough=.4, Emission_Color=col, Emission_Strength=power).m
def hairmat(name, col, rough=.35, rnd=.25):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF']); h = t.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'COLOR'
    h.inputs['Color'].default_value = hexc(col); h.inputs['Roughness'].default_value = rough; h.inputs['Radial Roughness'].default_value = rough + .1
    info = t.nodes.new('ShaderNodeHairInfo'); hsv = t.nodes.new('ShaderNodeHueSaturation'); r = t.nodes.new('ShaderNodeMapRange'); r.inputs[3].default_value = 1 - rnd; r.inputs[4].default_value = 1 + rnd
    t.links.new(info.outputs['Random'], r.inputs[0]); t.links.new(r.outputs[0], hsv.inputs['Value']); hsv.inputs['Color'].default_value = hexc(col); t.links.new(hsv.outputs[0], h.inputs['Color']); t.links.new(h.outputs[0], t.nodes['Material Output'].inputs[0]); return m

def light(name, loc, target, size, power, col='#ffffff', size_y=None, spread=180):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = power; d.color = hexc(col)[:3]; d.size = size; d.spread = math.radians(spread)
    if size_y: d.shape = 'RECTANGLE'; d.size_y = size_y
    o = link(bpy.data.objects.new(name, d)); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
def setup(res=(1080, 1350), samples=128, scale=1.0, bloom=.22):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.refresh_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    s.cycles.device = 'GPU'; s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .02; s.cycles.use_denoising = True; s.cycles.denoising_use_gpu = True; s.cycles.max_bounces = 8; s.cycles.volume_bounces = 0; s.cycles.sample_clamp_indirect = 6; s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.render.use_persistent_data = True; s.render.resolution_x, s.render.resolution_y = int(res[0] * scale), int(res[1] * scale); s.render.resolution_percentage = 100
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.render.image_settings.file_format = 'PNG'
    g = bpy.data.node_groups.new('Comp', 'CompositorNodeTree'); g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); rl, gl, ld, out = (g.nodes.new(n) for n in ('CompositorNodeRLayers', 'CompositorNodeGlare', 'CompositorNodeLensdist', 'NodeGroupOutput'))
    gl.inputs['Type'].default_value = 'Bloom'; gl.inputs['Threshold'].default_value = 1.1; gl.inputs['Strength'].default_value = bloom; gl.inputs['Size'].default_value = .62; ld.inputs['Dispersion'].default_value = .008; ld.inputs['Distortion'].default_value = -.006; ld.inputs['Fit'].default_value = True
    g.links.new(rl.outputs['Image'], gl.inputs['Image']); g.links.new(gl.outputs[0], ld.inputs['Image']); g.links.new(ld.outputs[0], out.inputs[0]); s.compositing_node_group = g; s.render.use_compositing = True
