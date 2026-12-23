"""Balls: make_balls(n_max) -> object; load_frame(obj, npy_path) before every picture. Blur needs nothing else:
the three shutter samples are on the points and the nodes mix them by Scene Time (frame -.25 / 0 / +.25)."""
import bpy, sys, numpy as np
sys.path.insert(0, '/root/work/ball')
import geo, materials
R = geo.BALL_R; H_MIN = .008

def _ball_mesh(name, part, n=160):
    """part: 'outer' z >= 0, 'inner' z <= 0, 'full'. Unit normals are exact (r is constant), so the rim has the sphere's own normal"""
    a0, a1 = {'outer': (0, .5), 'inner': (.5, 1), 'full': (0, 1)}[part]; k = n // 4 * (2 if part == 'full' else 1)
    lat = np.pi * (a0 + (a1 - a0) * np.arange(k + 1) / k); lon = 2 * np.pi * np.arange(n) / n; V, F, idx = [], [], []
    for a in lat:
        if a < 1e-9 or a > np.pi - 1e-9: idx.append([len(V)] * n); V.append((0, 0, 1. if a < 1 else -1.)); continue
        idx.append(list(range(len(V), len(V) + n))); s, c = np.sin(a), (0. if abs(a - np.pi / 2) < 1e-9 else np.cos(a)); V += [(s * np.cos(b), s * np.sin(b), c) for b in lon]
    for i in range(k):
        for j in range(n):
            q = [idx[i][j], idx[i + 1][j], idx[i + 1][(j + 1) % n], idx[i][(j + 1) % n]]; F.append([v for m, v in enumerate(q) if v not in q[:m]])
    me = bpy.data.meshes.new(name); V = np.array(V); me.from_pydata((V * R).tolist(), [], F); me.shade_smooth()
    me.normals_split_custom_set_from_vertices(V.tolist()); me.materials.append(materials.enamel()); return me

def _nodes(objs):
    g = bpy.data.node_groups.new('BallNodes', 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = g.nodes, g.links
    def nd(kind, **p):
        n = N.new(kind)
        for k, v in p.items(): setattr(n, k, v)
        return n
    def named(name, typ): n = nd('GeometryNodeInputNamedAttribute', data_type=typ); n.inputs['Name'].default_value = name; return n.outputs['Attribute']
    def math(op, a, b):
        n = nd('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            elif v is not None: L.new(v, n.inputs[i])
        return n.outputs[0]
    fr = nd('GeometryNodeInputSceneTime').outputs['Frame']; t = math('MULTIPLY', math('SUBTRACT', fr, math('FLOOR', math('ADD', fr, .5), None)), 4.)   # -1 .. 1 in the shutter
    back = math('MINIMUM', math('MAXIMUM', math('MULTIPLY', t, -1.), 0.), 1.); fwd = math('MINIMUM', math('MAXIMUM', t, 0.), 1.)
    def mix(typ, f, a, b):
        n = nd('ShaderNodeMix', data_type=typ); L.new(f, next(s for s in n.inputs if s.enabled and s.name == 'Factor'))
        A = next(s for s in n.inputs if s.enabled and s.name == 'A'); B = next(s for s in n.inputs if s.enabled and s.name == 'B'); L.new(a, A); L.new(b, B)
        return next(s for s in n.outputs if s.enabled)
    def three(name, typ, mt): return mix(mt, fwd, mix(mt, back, named(name + '1', typ), named(name + '0', typ)), named(name + '2', typ))
    pos, rot, h = three('p', 'FLOAT_VECTOR', 'VECTOR'), three('q', 'QUATERNION', 'ROTATION'), three('h', 'FLOAT', 'FLOAT')
    gi, go = nd('NodeGroupInput'), nd('NodeGroupOutput'); sp = nd('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(pos, sp.inputs['Position'])
    join = nd('GeometryNodeJoinGeometry'); idn = nd('GeometryNodeInputID').outputs[0]
    sc = nd('ShaderNodeCombineXYZ'); sc.inputs[0].default_value = sc.inputs[1].default_value = 1.; L.new(math('MAXIMUM', h, H_MIN), sc.inputs[2])
    for k, (part, sel) in enumerate((('full', 'full'), ('outer', 'split'), ('inner', 'split'))):
        inst = nd('GeometryNodeInstanceOnPoints'); oi = nd('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = objs[part]
        L.new(sp.outputs[0], inst.inputs['Points']); L.new(oi.outputs['Geometry'], inst.inputs['Instance']); L.new(named(sel, 'BOOLEAN'), inst.inputs['Selection']); L.new(rot, inst.inputs['Rotation'])
        if part == 'inner': L.new(sc.outputs[0], inst.inputs['Scale'])
        sid = nd('GeometryNodeSetID'); L.new(inst.outputs[0], sid.inputs['Geometry']); L.new(math('ADD', math('MULTIPLY', idn, 3.), float(k)), sid.inputs['ID']); L.new(sid.outputs[0], join.inputs[0])
    L.new(join.outputs[0], go.inputs[0]); return g

ATT = [('p0', 'FLOAT_VECTOR'), ('p1', 'FLOAT_VECTOR'), ('p2', 'FLOAT_VECTOR'), ('q0', 'QUATERNION'), ('q1', 'QUATERNION'), ('q2', 'QUATERNION'),
       ('h0', 'FLOAT'), ('h1', 'FLOAT'), ('h2', 'FLOAT'), ('wipe', 'FLOAT'), ('teul', 'FLOAT_VECTOR'), ('col', 'FLOAT_COLOR'), ('pcol', 'FLOAT_COLOR'),
       ('rv', 'FLOAT'), ('full', 'BOOLEAN'), ('split', 'BOOLEAN'), ('id', 'INT')]
KEY = {'FLOAT_VECTOR': 'vector', 'QUATERNION': 'value', 'FLOAT': 'value', 'FLOAT_COLOR': 'color', 'BOOLEAN': 'value', 'INT': 'value'}

def make_balls(n_max=8193, coll=None):
    """object 'Balls' with n_max points; nothing is visible until load_frame"""
    pal = np.array([materials.lin(c) + [1.] for c in geo.PALETTE], np.float32); ids = np.arange(n_max)
    gen = np.array([geo.generation(i) for i in ids]); par = np.array([0 if i == 0 else i - (1 << (int(i).bit_length() - 1)) for i in ids])
    gen[ids >= 8192] = 13      # the extra ball of the last scene
    me = bpy.data.meshes.new('Balls'); me.vertices.add(n_max); at = {n: me.attributes.new(n, ty, 'POINT') for n, ty in ATT}
    me.attributes['id'].data.foreach_set('value', ids.astype(np.int32)); me.attributes['col'].data.foreach_set('color', pal[np.minimum(gen, 13)].ravel())
    me.attributes['pcol'].data.foreach_set('color', pal[np.minimum(gen[par], 13)].ravel())
    me.attributes['rv'].data.foreach_set('value', np.random.default_rng(12).random(n_max).astype(np.float32))      # one random number per ball: roughness and place of the marks
    ob = bpy.data.objects.new('Balls', me); (coll or bpy.context.scene.collection).objects.link(ob)
    src = {}
    for part in ('full', 'outer', 'inner'): src[part] = bpy.data.objects.new('B_src_' + part, _ball_mesh('B_' + part, part)); src[part].use_fake_user = True
    md = ob.modifiers.new('balls', 'NODES'); md.node_group = _nodes(src); return ob

def _euler(q):
    """(n, 4) w x y z -> Euler XYZ like Blender's"""
    w, x, y, z = (q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)).T
    return np.stack([np.arctan2(2 * (y * z + w * x), 1 - 2 * (x * x + y * y)), np.arcsin(np.clip(2 * (w * y - x * z), -1, 1)),
                     np.arctan2(2 * (x * y + w * z), 1 - 2 * (y * y + z * z))], 1)

def load_frame(obj, npy_path, static_npz=None, nudge=0, calm=None):
    """put one film frame's balls on the object (path or array (N, 30): 24 sample columns, wipe, texq 4, alive).
    Set scene.frame_set(f) as usual; f itself is not read from here. static_npz is no longer used."""
    me = obj.data; N = len(me.vertices); d = np.load(npy_path) if isinstance(npy_path, str) else npy_path; n = len(d)
    if n > N: raise ValueError(f'{n} balls in {npy_path}, object has room for {N}')
    if nudge:      # one thousandth of a millimetre, another way every picture: no ball is ever 'unchanged' or 'without movement' for the renderer, whose kept data goes wrong there
        d = np.array(d); e = 1e-6 * nudge; d[:, 0] += e; d[:, 8] += e * .5; d[:, 16] -= e
    if calm is not None:      # calm(first places, last places) -> True for balls whose movement in this picture nobody can see: no motion blur, which costs a slow copy per ball on a shared card
        d = np.array(d); c = calm(d[:, :3], d[:, 16:19]); d[c, 0:8] = d[c, 8:16]; d[c, 16:24] = d[c, 8:16]
    alive = d[:, 29] > .5; d = np.where(alive[:, None], d, 0.)
    def put(name, a, w, fill=0.):
        b = np.full((N, w), fill, np.float32); b[:n] = a.reshape(n, w); me.attributes[name].data.foreach_set(KEY[dict(ATT)[name]], b.ravel())
    for k in range(3):
        s = d[:, k * 8:k * 8 + 8]; put(f'p{k}', s[:, :3], 3); q = np.where(alive[:, None], s[:, 3:7], (1., 0, 0, 0))
        if k == 0: ref = q
        q = np.where((q * ref).sum(1, keepdims=True) < 0, -q, q); put(f'q{k}', q, 4, .5); put(f'h{k}', s[:, 7], 1)
    put('wipe', d[:, 24], 1); put('teul', _euler(d[:, 25:29]), 3)
    whole = (d[:, [7, 15, 23]] >= .9999).all(1)
    for name, sel in (('full', whole & alive), ('split', ~whole & alive)):
        b = np.zeros(N, bool); b[:n] = sel; me.attributes[name].data.foreach_set('value', b)
    me.update_tag(); me.update()
