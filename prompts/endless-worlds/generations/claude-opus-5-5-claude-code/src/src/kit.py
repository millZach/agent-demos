"""Instanced plain-shape mesh building in numpy, and the shared materials."""
import bpy, math
import numpy as np

R, S = 40.0, 1 / 256.0             # globe radius and the scale of the next world
RC = R * S                         # radius of the next globe inside this world (0.156)
TAU = 2 * math.pi

# ---------- shapes: (verts, faces), unit size, base at z=0 unless noted
def prism(n, taper=1.0, phase=0.0):
    a = np.arange(n) * TAU / n + phase
    lo = np.c_[.5 * np.cos(a), .5 * np.sin(a), np.zeros(n)]
    if taper <= 1e-6:
        return np.r_[lo, [[0, 0, 1]]], [list(range(n))[::-1]] + [[i, (i + 1) % n, n] for i in range(n)]
    hi = lo * [taper, taper, 1] + [0, 0, 1]
    return np.r_[lo, hi], [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]

BOX = (prism(4, 1, math.pi / 4)[0] * [2 ** .5, 2 ** .5, 1], prism(4)[1])
PYR = (prism(4, 0, math.pi / 4)[0] * [2 ** .5, 2 ** .5, 1], prism(4, 0)[1])
HEX, CYL, CONE = prism(6), prism(10), prism(10, 0)

class Smooth(tuple): pass

def ico(sub=1):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=.5)
    v = np.array([p.co[:] for p in bm.verts]); f = [[q.index for q in p.verts] for p in bm.faces]
    bm.free(); return Smooth((v, f))

def torus(R0=.5, r=.05, n=32, m=8):
    a = np.repeat(np.arange(n) * TAU / n, m); b = np.tile(np.arange(m) * TAU / m, n)
    v = np.c_[(R0 + r * np.cos(b)) * np.cos(a), (R0 + r * np.cos(b)) * np.sin(a), r * np.sin(b)]
    return Smooth((v, [[i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m] for i in range(n) for j in range(m)]))

def extrude(poly):
    """Closed 2D outline (n,2), star-shaped about 0, to a slab z 0..1."""
    n = len(poly); lo = np.c_[poly, np.zeros(n)]; hi = np.c_[poly, np.ones(n)]
    v = np.r_[lo, hi, [[0, 0, 1]]]
    return v, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [[n + i, n + (i + 1) % n, 2 * n] for i in range(n)]

def join(*parts):
    """parts: (shape, scale xyz, rot 3x3 or None, offset xyz)"""
    V, F, o = [], [], 0
    for (v, f), s, r, t in parts:
        p = np.asarray(v) * s
        if r is not None: p = p @ np.asarray(r).T
        V.append(p + t); F += [[i + o for i in q] for q in f]; o += len(v)
    return np.concatenate(V), F

def rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rx(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def facing(d):
    """Rotation taking +z to direction d, keeping x level."""
    z = np.asarray(d, float) / np.linalg.norm(d); x = np.cross([0, 0, 1], z)
    x = np.array([1.0, 0, 0]) if np.linalg.norm(x) < 1e-6 else x / np.linalg.norm(x)
    return np.c_[x, np.cross(z, x), z]

def scatter(rng, rmin=.3, rmax=38, q=1.12, n=48, jitter=.45, skew=0.0):
    """Log-polar scatter: spacing grows with distance, so every zoom level is equally full."""
    k = int(math.log(rmax / rmin) / math.log(q)) + 1
    i, j = np.meshgrid(np.arange(k), np.arange(n), indexing='ij')
    i, j = i.ravel(), j.ravel()
    r = rmin * q ** (i + jitter * rng.uniform(-1, 1, i.size))
    th = (j + .5 * (i % 2) + jitter * rng.uniform(-1, 1, i.size)) * TAU / n + skew * np.log(r)
    return r, th

# ---------- materials
def srgb(h):
    c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
    return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)) + (1,)

class World:
    def __init__(s, idx, name, sky, horizon, haze_len, path, sun=(1, .95, .88), sun_w=3.5, amb=.6, haze_max=.85):
        s.haze_max = haze_max
        s.idx, s.name, s.path = idx, name, path          # path: (K,3) camera points in this world's units
        s.sun, s.sun_w, s.amb, s.sky, s.horizon = sun, sun_w, amb, srgb(sky), srgb(horizon)
        s.buf, s.mats, s.movers = {}, {}, []
        s.root = bpy.data.objects.new(f'W{idx}', None)
        s.col = bpy.data.collections.new(f'World{idx}'); bpy.context.scene.collection.children.link(s.col)
        s.col.objects.link(s.root)
        g = s.group = bpy.data.node_groups.new(f'Haze{idx}', 'ShaderNodeTree')
        g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader')
        g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
        N, L = g.nodes, g.links
        gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
        cam = N.new('ShaderNodeCameraData'); s.scale_node = N.new('ShaderNodeValue')
        s.offset_node = N.new('ShaderNodeValue')
        off = N.new('ShaderNodeMath'); off.operation = 'SUBTRACT'; off.use_clamp = False
        mx0 = N.new('ShaderNodeMath'); mx0.operation = 'MAXIMUM'; mx0.inputs[1].default_value = 0
        div = N.new('ShaderNodeMath'); div.operation = 'DIVIDE'
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = -1 / haze_len
        exp = N.new('ShaderNodeMath'); exp.operation = 'EXPONENT'
        sub = N.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.inputs[0].default_value = 1
        em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = s.horizon
        mix = N.new('ShaderNodeMixShader')
        L.new(cam.outputs['View Distance'], off.inputs[0]); L.new(s.offset_node.outputs[0], off.inputs[1]); L.new(off.outputs[0], mx0.inputs[0])
        L.new(mx0.outputs[0], div.inputs[0]); L.new(s.scale_node.outputs[0], div.inputs[1])
        L.new(div.outputs[0], mul.inputs[0]); L.new(mul.outputs[0], exp.inputs[0]); L.new(exp.outputs[0], sub.inputs[1])
        cl = N.new('ShaderNodeMath'); cl.operation = 'MULTIPLY'; cl.inputs[1].default_value = s.haze_max
        L.new(sub.outputs[0], cl.inputs[0]); L.new(cl.outputs[0], mix.inputs[0]); L.new(gi.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], go.inputs[0])

    def mat(s, key, color, glow=0.0, rough=.75, metal=0.0, pulse=0.0):
        m = bpy.data.materials.new(f'{s.idx}_{key}'); m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
        out = N.new('ShaderNodeOutputMaterial'); p = N.new('ShaderNodeBsdfPrincipled'); hz = N.new('ShaderNodeGroup'); hz.node_tree = s.group
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tint'
        sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs[0].default_value = srgb(color)[:3]
        L.new(at.outputs['Fac'], sc.inputs['Scale']); L.new(sc.outputs[0], p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
        if glow:
            L.new(sc.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = glow
        L.new(p.outputs[0], hz.inputs[0]); L.new(hz.outputs[0], out.inputs[0])
        s.mats[key] = (m, p, glow, pulse); return s

    def place(s, me, pos, scale=1.0, rot=None):
        ob = bpy.data.objects.new(me.name + '.i', me); ob.parent = s.root; s.col.objects.link(ob)
        ob.location = pos; ob.scale = (scale,) * 3 if np.isscalar(scale) else scale
        if rot is not None:
            import mathutils; ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = mathutils.Matrix(np.asarray(rot).tolist()).to_quaternion()
        return ob

    def blocked(s, pts, rad):
        """True where a sphere of radius rad at pts would sit in the camera's way."""
        d = np.linalg.norm(s.path, axis=1); u = s.path / d[:, None]
        bad = np.zeros(len(pts), bool)
        for dj, uj in zip(d, u):
            k = np.clip(pts @ uj, 0, dj * 1.05)
            bad |= np.linalg.norm(pts - k[:, None] * uj, axis=1) < rad + .11 * k
        return bad | (np.linalg.norm(pts, axis=1) < RC * 1.03 + rad * .5)

    def add(s, key, shape, pos, size, ang=0.0, rot=None, tint=None, cull=True, jit=.14, obj=None):
        """Instances of shape. pos (N,3), size scalar/(N,)/(N,3), ang about z, rot one 3x3 for all or (N,3,3)."""
        V, F = shape; V = np.asarray(V, float)
        pos = np.atleast_2d(np.asarray(pos, float)); N = len(pos)
        size = np.asarray(size, float)
        size = np.repeat(np.broadcast_to(size, (N,))[:, None], 3, 1) if size.ndim < 2 and size.size in (1, N) and not (size.ndim == 1 and size.size == 3 and N != 3) else np.broadcast_to(size, (N, 3))
        ang = np.broadcast_to(np.asarray(ang, float), (N,))
        c, q = np.cos(ang), np.sin(ang); M = np.zeros((N, 3, 3)); M[:, 0, 0] = c; M[:, 0, 1] = -q; M[:, 1, 0] = q; M[:, 1, 1] = c; M[:, 2, 2] = 1
        if rot is not None: M = np.einsum('nij,njk->nik', np.broadcast_to(rot, (N, 3, 3)), M) if np.ndim(rot) == 3 else np.einsum('ij,njk->nik', rot, M)
        M = M * size[:, None, :]
        keep = np.ones(N, bool)
        if cull and len(s.path):
            lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2
            rad = np.maximum(size[:, 0] * (hi - lo)[0], size[:, 1] * (hi - lo)[1]) * .55
            for z in (lo[2], lo[2] * .67 + hi[2] * .33, lo[2] * .33 + hi[2] * .67, hi[2]):
                keep &= ~s.blocked(pos + np.einsum('nij,j->ni', M, [mid[0], mid[1], z]), rad)
        top = np.einsum('nij,j->ni', M, V.max(0)); bot = np.einsum('nij,j->ni', M, V.min(0))
        keep &= (np.linalg.norm(pos + top, axis=1) < R * .975) & (np.linalg.norm(pos + bot, axis=1) < R * .975)
        M, pos = M[keep], pos[keep]; N = len(pos)
        if not N: return keep
        P = (np.einsum('nij,vj->nvi', M, V) + pos[:, None]).reshape(-1, 3)
        rng = np.random.default_rng(len(V) * 7 + N)
        base = np.ones(N) if tint is None else np.broadcast_to(np.asarray(tint, float), keep.shape)[keep]
        tn = base * (1 + jit * rng.uniform(-1, 1, N))
        b = s.buf.setdefault(obj or 'static', {}).setdefault(key, dict(V=[], F=[], L=[], T=[], H=[], n=0))
        b['H'].append(np.full(N * len(F), not isinstance(shape, Smooth)))
        fl = np.concatenate([np.asarray(f) for f in F]); ln = np.array([len(f) for f in F])
        b['V'].append(P); b['F'].append((np.arange(N)[:, None] * len(V) + fl[None] + b['n']).ravel())
        b['L'].append(np.tile(ln, N)); b['T'].append(np.repeat(tn, len(F))); b['n'] += len(P)
        return keep

    def ground(s, height, key='ground', nr=170, nt=144, rmin=.02, rmax=R * 1.04, paint=None, jit=.06):
        """Log-polar ground sheet. height(r, th) -> z. paint(r, th) -> material keys per face."""
        r = rmin * (rmax / rmin) ** (np.arange(nr + 1) / nr); th = np.arange(nt + 1) * TAU / nt
        A, B = np.meshgrid(r, th, indexing='ij')
        V = np.stack([A * np.cos(B), A * np.sin(B), height(A, B)], -1).reshape(-1, 3)
        n = np.linalg.norm(V, axis=1); V *= np.minimum(1, R * .985 / n)[:, None]
        i, j = np.meshgrid(np.arange(nr), np.arange(nt), indexing='ij'); i, j = i.ravel(), j.ravel(); W = nt + 1
        Q = np.stack([i * W + j, (i + 1) * W + j, (i + 1) * W + j + 1, i * W + j + 1], 1)
        fr, ft = np.sqrt(r[i] * r[i + 1]), (th[j] + th[j + 1]) / 2
        keys = np.full(len(Q), key, object) if paint is None else paint(fr, ft)
        rng = np.random.default_rng(5)
        for k in set(keys):
            q = Q[keys == k]
            b = s.buf.setdefault('static', {}).setdefault(k, dict(V=[], F=[], L=[], T=[], H=[], n=0)); b['H'].append(np.ones(len(q), bool))
            b['V'].append(V); b['F'].append((q + b['n']).ravel()); b['L'].append(np.full(len(q), 4))
            b['T'].append(1 + jit * rng.uniform(-1, 1, len(q))); b['n'] += len(V)

    def finish(s, shell_mat):
        s.objs = {}
        for name, mats in s.buf.items():
            V, F, Ln, T, MI, HH, o = [], [], [], [], [], [], 0
            me = bpy.data.meshes.new(f'W{s.idx}_{name}')
            for k, (key, b) in enumerate(mats.items()):
                me.materials.append(s.mats[key][0])
                v = np.concatenate(b['V']); l = np.concatenate(b['L'])
                V.append(v); F.append(np.concatenate(b['F']) + o); Ln.append(l); T.append(np.concatenate(b['T'])); HH.append(np.concatenate(b['H'])); MI.append(np.full(len(l), k)); o += len(v)
            V, F, Ln, T, MI = map(np.concatenate, (V, F, Ln, T, MI))
            me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel())
            me.loops.add(len(F)); me.loops.foreach_set('vertex_index', F.astype('i4'))
            me.polygons.add(len(Ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(Ln)[:-1]].astype('i4'))
            me.polygons.foreach_set('material_index', MI.astype('i4'))
            a = me.attributes.new('tint', 'FLOAT', 'FACE'); a.data.foreach_set('value', T.astype('f4'))
            a = me.attributes.new('sharp_face', 'BOOLEAN', 'FACE'); a.data.foreach_set('value', np.concatenate(HH))
            me.update(calc_edges=True)
            if name.startswith('proto'): s.objs[name] = me; continue
            ob = bpy.data.objects.new(me.name, me); ob.parent = s.root; s.col.objects.link(ob); s.objs[name] = ob
        s.faces = sum(len((o.data if hasattr(o, 'data') else o).polygons) for o in s.objs.values())
        # the sky: an inward-facing globe, seen only from inside (its near half is culled from outside)
        v, f = ico(5)
        me = bpy.data.meshes.new(f'W{s.idx}_dome'); me.from_pydata((v * 2 * R).tolist(), [], [q[::-1] for q in f]); me.shade_smooth()
        m = bpy.data.materials.new(f'{s.idx}_dome'); m.use_nodes = True; m.use_backface_culling = True
        N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
        tc, sp, mr = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeSeparateXYZ'), N.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = -.05 * R; mr.inputs['From Max'].default_value = .75 * R
        cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = s.horizon; cr.color_ramp.elements[1].color = s.sky
        em, out = N.new('ShaderNodeEmission'), N.new('ShaderNodeOutputMaterial')
        L.new(tc.outputs['Object'], sp.inputs[0]); L.new(sp.outputs[2], mr.inputs[0]); L.new(mr.outputs[0], cr.inputs[0])
        L.new(cr.outputs[0], em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
        me.materials.append(m)
        s.dome = bpy.data.objects.new(me.name, me); s.dome.parent = s.root; s.col.objects.link(s.dome)
        s.dome.visible_shadow = False
        # the globe's outside, which turns clear as the camera closes in
        me = bpy.data.meshes.new(f'W{s.idx}_shell'); me.from_pydata((v * 2 * R * 1.012).tolist(), [], f); me.shade_smooth()
        m, s.alpha = shell_mat(s.idx); me.materials.append(m)
        s.shell = bpy.data.objects.new(me.name, me); s.shell.parent = s.root; s.col.objects.link(s.shell)
        s.shell.visible_shadow = False

def shell_material(idx, c1, c2, scale, rough, glow, kind):
    m = bpy.data.materials.new(f'{idx}_shell'); m.use_nodes = True; m.use_backface_culling = True
    m.surface_render_method = 'BLENDED'
    N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    tc = N.new('ShaderNodeTexCoord'); cr = N.new('ShaderNodeValToRGB')
    if kind == 'cells':
        tx = N.new('ShaderNodeTexVoronoi'); tx.feature = 'DISTANCE_TO_EDGE'; tx.inputs['Scale'].default_value = scale / R
        L.new(tc.outputs['Object'], tx.inputs['Vector']); L.new(tx.outputs[0], cr.inputs[0]); a, b = .0, .09
    elif kind == 'rings':
        tx = N.new('ShaderNodeTexWave'); tx.wave_type = 'RINGS'; tx.rings_direction = 'Y'; tx.inputs['Scale'].default_value = scale / R
        L.new(tc.outputs['Object'], tx.inputs['Vector']); L.new(tx.outputs['Fac'], cr.inputs[0]); a, b = .35, .65
    else:
        tx = N.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = scale / R; tx.inputs['Detail'].default_value = 6
        L.new(tc.outputs['Object'], tx.inputs['Vector']); L.new(tx.outputs[0], cr.inputs[0]); a, b = .44, .56
    e = cr.color_ramp.elements; e[0].position, e[1].position = a, b; e[0].color, e[1].color = srgb(c1), srgb(c2)
    p = N.new('ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value = rough
    L.new(cr.outputs[0], p.inputs['Base Color']); L.new(cr.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = glow
    tr, mx, al, out = N.new('ShaderNodeBsdfTransparent'), N.new('ShaderNodeMixShader'), N.new('ShaderNodeValue'), N.new('ShaderNodeOutputMaterial')
    L.new(al.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(p.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    return m, al
