"""Ball 8,192 / breaking: everything the burst leaves behind, as Blender objects.
  import broken
  B = broken.build_broken()                       # dict name -> object, collection 'broken', hidden. Origins = centres of mass, names as in shapes.json
  broken.key_pieces(B, 'pieces.npz', first_frame) # F-curves for every rigid piece; pieces show from first_frame on
  broken.place(B, names, x, q)                    # or: one frame by hand (world metres, quaternion w x y z)
  broken.set_wall(B['WALL'], state)               # torn wall for one frame; with three states (open, middle, close) it also blurs, see set_wall
Extra objects: WALL (torn drum wall), ARM (straight to bent: shape key 'bent' 0 .. 1), GC_00 .. GC_11 (glass crumbs, 1 mm long at scale 1, for instancing)."""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE, os.path.join(os.path.dirname(HERE), 'machine')]
import geo, metal, broken_glass, machine, materials as MT
from nodes import NT
WALL_BASE = {}

def tear_material(name, bright, deep):
    """a fresh break in thick metal: grains like coarse sugar, each a little facet that mirrors another part of the room, and a smoother, brighter lip along both edges. fib = (way along the tear, height in the sheet, the same from 0 to 1), in metres; without it no lip.
    Fibres straight across the sheet, as before, looked like wood in the close-up at the end"""
    s1, s2, w1, w2, low, ro = map(float, os.environ.get('TEAR', '1800,6000,.18,.12,1.0,.26').split(','))
    t = NT(name); p = t.n('Attribute', 1, dict(attribute_name='rest')); s = t.t.nodes.new('ShaderNodeSeparateXYZ'); t.put(s.inputs[0], t.n('Attribute', 1, dict(attribute_name='fib'))); a, h, q = s.outputs; N = t.n('NewGeometry', 'Normal')
    warp = t.n('VectorMath', 0, dict(operation='MULTIPLY_ADD'), _0=t.n('TexNoise', 'Color', Vector=p, Scale=2200., Detail=2.), _1=(.00022,) * 3, _2=p); c1, c2 = (t.n('TexVoronoi', 'Color', Vector=warp, Scale=k) for k in (s1, s2)); r1 = t.t.nodes.new('ShaderNodeSeparateXYZ'); t.put(r1.inputs[0], c1); r2 = t.t.nodes.new('ShaderNodeSeparateXYZ'); t.put(r2.inputs[0], c2)
    lip = t.mul(t.step(t.m2('ABSOLUTE', t.sub(t.add(q, t.mul(t.sub(t.noise(p, 700., 2.), .5), .30)), .5)), .30, .43), t.step(h, .00002, .0002)); k = t.sub(1., t.mul(lip, .82))                                              # 1 on the grains, .18 on the lips
    tilt = lambda c, w, n: t.n('VectorMath', 0, dict(operation='NORMALIZE'), _0=t.n('VectorMath', 0, dict(operation='ADD'), _0=n, _1=t.n('VectorMath', 0, dict(operation='MULTIPLY_ADD'), _0=c, _1=t.vec(t.mul(k, w), t.mul(k, w), t.mul(k, w)), _2=t.vec(t.mul(k, -w / 2), t.mul(k, -w / 2), t.mul(k, -w / 2)))))
    nn = tilt(c2, w2, tilt(c1, w1, N)); g = t.noise(p, 9000., 3., .65); st = t.noise(t.vec(t.mul(a, 7000.), t.mul(h, 700.), 3.), 1., 3., .6); hgt = t.add(t.mul(t.mul(g, k), 3.0e-5), t.mul(t.mul(st, lip), 3.5e-5))
    shade = t.add(low, t.mul(t.add(t.mul(r1.outputs[0], .5), t.mul(r2.outputs[1], .5)), 1. - low)); shade = t.m2('MAXIMUM', shade, t.mul(lip, .9))
    return t.done(t.n('BsdfPrincipled', Base_Color=t.mix(shade, deep, bright), Metallic=1., Roughness=t.sub(t.add(ro, t.mul(r2.outputs[0], .14)), t.mul(lip, .07)), Normal=t.bump(hgt, .9, nn)))
def materials(): return dict(glass=broken_glass.glass_materials(), brass=MT.brass('turned'), tear=tear_material('BRK torn brass', (.95, .82, .58), (.62, .46, .25)), tear_steel=tear_material('BRK torn steel', (.70, .69, .67), (.42, .41, .40)), slat=MT.brass('brushed'), steel=MT.steel('brushed'))

# ------------------------------------------------------------------ meshes
def fill(me, V, F, fresh, wear, rest, mat_index=None, fib=None, dirt=None):
    sizes = np.concatenate([np.full(len(f), f.shape[1]) for f in F]); loops = np.concatenate([f.ravel() for f in F]); start = np.r_[0, np.cumsum(sizes)[:-1]]; me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel()); me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops.astype(np.int32)); me.polygons.add(len(sizes)); me.polygons.foreach_set('loop_start', start.astype(np.int32)); me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(sizes), bool)); 
    for k, a in (('torn', .22 * np.asarray(fresh)), ('wear', np.maximum(wear, .8 * fresh))): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, np.float32))
    if dirt is not None: me.attributes.new('dirt', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(dirt, np.float32))
    me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(rest, np.float32).ravel())
    if fib is not None: me.attributes.new('fib', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(fib, np.float32).ravel())
    if mat_index is not None: me.polygons.foreach_set('material_index', np.asarray(mat_index, np.int32))
    me.update()
def soup_object(col, name, soups, com, mats, sharp=38, dirt=None):
    """soups: one per kind of metal; mats: two materials per soup (surface, fresh break)"""
    V = np.concatenate([s.verts for s in soups]) - np.asarray(com); F = []; mi = []; n = 0
    for k, s in enumerate(soups):
        for f, m in zip(s.F, s.M): F.append(f + n); mi.append(np.full(len(f), 2 * k + m))
        n += s.n
    me = bpy.data.meshes.new(name); fill(me, V, F, np.concatenate([s.fr for s in soups]), np.concatenate([s.we for s in soups]), V + np.asarray(com), np.concatenate(mi), np.concatenate([s.fi for s in soups]), None if dirt is None else dirt(V + np.asarray(com))); [me.materials.append(m) for m in mats]
    if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    ob = bpy.data.objects.new(name, me); ob.rotation_mode = 'QUATERNION'; ob.location = np.asarray(com) + [0, 0, geo.Z0]; col.objects.link(ob); return ob
def slat_soup(i): return metal.slat_part(i)
def machine_object(col, name, parts, com):
    """parts: [(machine.Mesh in its rest place, material, matrix for the marks or None)] -> one object with its origin at com"""
    V, F, mi, rest, att, n = [], [], [], [], {}, 0; tot = sum(len(m.V) for m, _, _ in parts)
    for k, (m, _, R) in enumerate(parts):
        V.append(m.V); F += [tuple(i + n for i in f) for f in m.F]; mi += [k] * len(m.F); rest.append(m.V if R is None else R(m.V))
        for a, v in m.a.items(): att.setdefault(a, np.zeros(tot))[n:n + len(m.V)] = v
        n += len(m.V)
    me = bpy.data.meshes.new(name); me.from_pydata((np.concatenate(V) - np.asarray(com)).tolist(), [], F); [me.materials.append(x) for _, x, _ in parts]; me.polygons.foreach_set('material_index', np.array(mi, np.int32)); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(48))
    for a, v in att.items(): me.attributes.new(a, 'FLOAT', 'POINT').data.foreach_set('value', v.astype(np.float32))
    me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.concatenate(rest).astype(np.float32).ravel()); ob = bpy.data.objects.new(name, me); ob.rotation_mode = 'QUATERNION'; ob.location = np.asarray(com) + [0, 0, geo.Z0]; col.objects.link(ob); return ob
def from_machine(name, M=None):
    """mesh of an object of machine.build() in drum-local rest coordinates"""
    o = MACHINE[name]; me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); m = np.array(o.matrix_world) if M is None else np.array(M); v = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; v[:, 2] -= geo.Z0; a = {}
    r = np.empty(len(v) * 3, np.float32); me.attributes['rest'].data.foreach_get('vector', r); r = r.reshape(-1, 3)
    for t in me.attributes:
        if t.data_type == 'FLOAT' and t.domain == 'POINT' and not t.name.startswith('.'): x = np.empty(len(v), np.float32); t.data.foreach_get('value', x); a[t.name] = x
    return machine.Mesh(v, [tuple(p.vertices) for p in me.polygons], **a), me.materials[0], lambda V, r=r: r
MACHINE = {}

# ------------------------------------------------------------------ public
def build_broken(name='broken', machine_objs=None, wheels=(0, 0, 0, 0), mats=None, lid_step=.0006, floor_step=.0009, glass=True, only=None):
    """machine_objs: what machine.build() returned (cover and counter are copied from it; without it they are built and thrown away again). wheels: the four wheel angles at the burst"""
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
    S = json.load(open(os.path.join(HERE, 'shapes.json'))); com = {p['name']: p['com'] for p in S['pieces']}; M = materials(); M.update(mats or {}); br, st = [M['brass'], M['tear']], [M['steel'], M['tear_steel']]; want = lambda n: only is None or n in only; B = {}
    if glass: B.update(broken_glass.build_glass(col, S, M['glass'], lid_step, floor_step, only)); B.update(broken_glass.build_crumbs(col, M['glass']))
    for i in range(3):
        if want('R%d' % i): B['R%d' % i] = soup_object(col, 'R%d' % i, [metal.rail(i), metal.rail_stubs(i)], com['R%d' % i], br + st)
    if want('R3'): B['R3'] = build_r3(col, br + st, com['R3'])
    for k in range(12):
        for p in 'hn':
            n = 'B_%02d%s' % (k, p)
            if want(n): B[n] = soup_object(col, n, [metal.bolt(k, p)], com[n], st)
    for i in range(geo.N_SLATS):
        if want('S_%02d' % i): B['S_%02d' % i] = soup_object(col, 'S_%02d' % i, [slat_soup(i)], com['S_%02d' % i], [M['slat'], M['tear']])
    if want('C_0') or want('P_0'):
        own = machine_objs is None; tmp = bpy.data.collections.new('tmp_machine') if own else None
        if own: bpy.context.scene.collection.children.link(tmp); machine_objs = machine.build(tmp)
        MACHINE.clear(); MACHINE.update(machine_objs); bpy.context.view_layer.update(); R = lambda deg: Matrix.Rotation(deg, 4, 'X')
        P = [from_machine(n) for n in ('M_counter_frame', 'M_counter_axle')]
        for k in range(4): x = MACHINE['M_wheel_%d' % k]; P.append(from_machine('M_wheel_%d' % k, Matrix.Translation(Vector((x.location.x, x.location.y, x.location.z + geo.Z0))) @ R(-wheels[k])))
        B['P_0'] = machine_object(col, 'P_0', P, com['P_0']); h = MACHINE['M_cover_base']; W = Matrix.Translation((h.location.x, h.location.y, geo.DEPTH + geo.LID_T + geo.Z0)); B['C_0'] = machine_object(col, 'C_0', [from_machine(n, W) for n in ('M_cover', 'M_cover_glass', 'M_cover_screw')], com['C_0'])
        MACHINE.clear()
        if own: [bpy.data.objects.remove(o) for o in list(tmp.objects)]; bpy.data.collections.remove(tmp)
    if want('WALL'): B['WALL'] = build_wall(col, br + st[:1])
    if want('ARM'): B['ARM'] = build_arm(col, st[:1])
    for o in B.values(): o.hide_render = o.hide_viewport = True
    return B
def show(objs, on=True):
    """touches only what really changes (each touch sends the scene to the card again)"""
    for o in (objs.values() if isinstance(objs, dict) else objs):
        if o.hide_render == on: o.hide_render = not on
        if o.hide_viewport == on: o.hide_viewport = not on
def place(objs, names, x, q):
    for n, a, b in zip(names, x, q): o = objs[str(n)]; o.location = a; o.rotation_quaternion = b
def rest(objs):
    """all pieces where they were in the whole machine"""
    S = json.load(open(os.path.join(HERE, 'shapes.json')))
    for p in S['pieces']:
        if p['name'] in objs: objs[p['name']].location = np.array(p['com']) + [0, 0, geo.Z0]; objs[p['name']].rotation_quaternion = (1, 0, 0, 0)
def _curves(o, action_name):
    a = bpy.data.actions.new(action_name); slot = a.slots.new(id_type='OBJECT', name=o.name); strip = a.layers.new('Layer').strips.new(type='KEYFRAME'); d = o.animation_data_create(); d.action = a; d.action_slot = slot; return strip.channelbag(slot, ensure=True).fcurves
def _curve(fc, path, i, frames, v, linear=True):
    c = fc.new(path, index=i); c.keyframe_points.add(len(frames)); c.keyframe_points.foreach_set('co', np.stack([frames, v], 1).astype(np.float32).ravel()); c.keyframe_points.foreach_set('interpolation', np.full(len(frames), 1 if linear else 0, np.int32)); c.update()
def key_pieces(objs, pieces, first_frame, hide=True, frames=None):
    """pieces: path or dict with names (B), x (F, B, 3), q (F, B, 4); row 0 = first_frame, or give frames (F) yourself (may be quarter frames). Straight lines between keys."""
    d = np.load(pieces, allow_pickle=False) if isinstance(pieces, (str, os.PathLike)) else pieces; x, q = np.asarray(d['x'], float), np.array(d['q'], float); fr = np.arange(len(x)) + first_frame if frames is None else np.asarray(frames, float); n = 0
    s = np.where((q[1:] * q[:-1]).sum(-1) < 0, -1., 1.); q[1:] *= np.cumprod(s, 0)[..., None]
    for b, name in enumerate(d['names']):
        o = objs.get(str(name))
        if o is None: continue
        o.animation_data_clear(); o.rotation_mode = 'QUATERNION'; fc = _curves(o, 'move_' + str(name)); n += 1
        for i in range(3): _curve(fc, 'location', i, fr, x[:, b, i])
        for i in range(4): _curve(fc, 'rotation_quaternion', i, fr, q[:, b, i])
        if hide:
            for p in ('hide_render', 'hide_viewport'): _curve(fc, p, 0, np.array([first_frame - 1., first_frame]), np.array([1., 0.]), False)
    return n

def screw_turn(deg):
    """angle of the slot of the wall screw at phi = deg, as machine.build() drew it: 11 rail screws first, then these 24"""
    return np.random.default_rng(9).uniform(0, 6, 35)[11 + int(round((352.5 - deg) / 15)) % 24]
WALL_SCREWS = tuple(np.arange(7.5, 360, 15))          # degrees: all 24 snap under the flange and leave with the wall. (Left standing in the base ring, balls flew right through them)
WALL_LEAN = np.random.default_rng(5).uniform(-.07, .07, 24) + [.13 * (d in metal.RIPPED) for d in WALL_SCREWS]          # a little crooked, more so where the flange is torn open
def wall_data(calm=False):
    """calm: the same points in the wall before it tore. metal.wall_mesh() and the screws that still hang in the lower flange, in the same (t, u, w) coordinates, so they move with the strip"""
    W = metal.wall_mesh(calm); W['tris'] = []; W['tm'] = []; hd = machine.slot_head(.0030, .0006, sink=.0012); (ra, za), (rb, zb) = geo.WALL_PROFILE[2:4]; k = (geo.BOLT_CIRCLE - rb) / (ra - rb); tilt = math.atan2(zb - za, ra - rb); z = np.unique(np.r_[np.arange(-.0095, .0002, .000175), -.0090]); r = .00195 - .00035 * np.abs((z / .0007 % 1) * 2 - 1); r[z < -.0092] -= .0003; sh = metal.lathe(np.stack([r, z], 1), 28)
    for i, h in enumerate(WALL_SCREWS):
        M = Matrix.Translation((geo.BOLT_CIRCLE, 0, zb + k * (za - zb))) @ Matrix.Rotation(tilt + WALL_LEAN[i] * (not calm), 4, 'Y') @ Matrix.Rotation(screw_turn(h), 4, 'Z'); m = hd.copy().tf(M); R = np.array(M)
        for V, F, w in ((np.asarray(m.V), m.F, m.a.get('wear', np.zeros(len(m.V)))), (sh.verts @ R[:3, :3].T + R[:3, 3], [tuple(q) for f in sh.F for q in f], np.zeros(sh.n))):
            T = np.array([(f[0], f[j], f[j + 1]) for f in F for j in range(1, len(f) - 1)]) + len(W['base']); W['tris'].append(T); n = len(V); W['base'] = np.concatenate([W['base'], np.stack([h * metal.D2T - V[:, 1] * metal.RM / geo.BOLT_CIRCLE, V[:, 0] - metal.RM, V[:, 2] - .0315], 1)]); W['fresh'] = np.r_[W['fresh'], np.zeros(n)]; W['wear'] = np.r_[W['wear'], w]; W['fib'] = np.concatenate([W['fib'], np.zeros((n, 3))])
    W['tris'] = np.concatenate(W['tris']); W['mat'] = np.r_[W['mat'], np.full(len(W['tris']), 2)]; return W
def whole_marks(base):
    """wear and dirt of machine.wall_section() at the nearest point of the section for every point of the torn wall: both walls then have the same finish, and nobody sees the moment they are swapped"""
    P, w, d = machine.wall_section(); a, e = P, np.roll(P, -1, 0) - P; X = np.stack([metal.RM + base[:, 1], .0315 + base[:, 2]], 1); q = np.clip(((X[:, None] - a) * e).sum(2) / (e * e).sum(1), 0, 1); k = np.linalg.norm(X[:, None] - a - q[..., None] * e, axis=2).argmin(1); q = q[np.arange(len(X)), k]
    return [(1 - q) * v[k] + q * np.roll(v, -1)[k] for v in (np.asarray(w, float), np.asarray(d, float))]
def tab_dirt(V):
    """R3 carries the strip of wall between the two tears: same dirt there as on the wall, none on the rail"""
    r = np.hypot(V[:, 0], V[:, 1]); d = np.zeros(len(V)); k = np.flatnonzero(r > metal.RM - 1e-4); d[k] = whole_marks(np.stack([r[k] * 0, r[k] - metal.RM, V[k, 2] - .0315], 1))[1]; return d
def marks(me, fresh, wear):
    """for grow_marks: (value before the tear, value after) of the two marks that show fresh metal, as fill() wrote them"""
    f = np.asarray(fresh, np.float32); w = np.asarray(wear, np.float32); return dict(torn=(f * 0, .22 * f), wear=(w, np.maximum(w, .8 * f)))
def grow_marks(me, M, g):
    for k, (a, b) in M.items(): me.attributes[k].data.foreach_set('value', (a + g * (b - a)).astype(np.float32))
def grow_r3(o, g):
    """fresh metal on R3's strip of wall, 0 before the tear .. 1. Its shape: shape key 'calm' (1 before, 0 torn)"""
    if R3_MARKS.get('g') != g: grow_marks(o.data, R3_MARKS['m'], g); o.data.update(); R3_MARKS['g'] = g
R3_MARKS = {}
def build_r3(col, mats, com):
    p = metal.r3_parts(); o = soup_object(col, 'R3', p, com, mats, dirt=tab_dirt); q = np.concatenate([s.verts for s in metal.r3_parts(True)]) - np.asarray(com); assert len(q) == len(o.data.vertices)
    o.shape_key_add(name='Basis', from_mix=False); k = o.shape_key_add(name='calm', from_mix=False); k.data.foreach_set('co', q.astype(np.float32).ravel()); k.value = 0; R3_MARKS['m'] = marks(o.data, np.concatenate([s.fr for s in p]), np.concatenate([s.we for s in p])); return o
def build_wall(col, mats):
    W = wall_data(); V = metal.wall_vertices(metal.rest_state(), W['base']); me = bpy.data.meshes.new('WALL'); w, d = whole_marks(W['base']); s = np.zeros(len(V), bool); s[np.unique(W['tris'])] = True; w[s] = 0; d[s] = 0; fill(me, V, [W['faces'], W['tris']], W['fresh'], np.where(s, W['wear'], w), V, W['mat'], W['fib'], d); [me.materials.append(m) for m in mats]; me.set_sharp_from_angle(angle=math.radians(50)); o = bpy.data.objects.new('WALL', me); o.location = (0, 0, geo.Z0); col.objects.link(o); WALL_BASE.update(b=W['base'], calm=wall_data(True)['base'], marks=marks(me, W['fresh'], np.where(s, W['wear'], w))); return o
def set_wall(o, mid, open_=None, close=None, frame=None, grow=(1, 1, 1)):
    """states (stations, 6). With open_ and close (shutter at frame - .25 and + .25) the wall also gets motion blur through two shape keys; frame is needed then. grow: how much of the torn shape is there at the three moments, 0 = the wall before the tear."""
    b = WALL_BASE.get('b'); b = wall_data()['base'] if b is None else b; WALL_BASE['b'] = b; c = WALL_BASE.get('calm'); f = lambda s, g=1: metal.wall_vertices(s, b if g >= 1 or c is None else c + g * (b - c)).astype(np.float32).ravel(); me = o.data; m = f(mid, grow[1])
    if 'marks' in WALL_BASE and WALL_BASE.get('g') != grow[1]: grow_marks(me, WALL_BASE['marks'], grow[1]); WALL_BASE['g'] = grow[1]
    if open_ is None: me.vertices.foreach_set('co', m); [k.data.foreach_set('co', m) for k in (me.shape_keys.key_blocks if me.shape_keys else [])]; me.update(); return
    if not me.shape_keys:
        for n in ('Basis', 'open', 'close'): o.shape_key_add(name=n, from_mix=False)
    K = me.shape_keys.key_blocks; me.vertices.foreach_set('co', m); K['Basis'].data.foreach_set('co', m); K['open'].data.foreach_set('co', f(open_, grow[0])); K['close'].data.foreach_set('co', f(close, grow[2])); me.shape_keys.animation_data_clear()
    for n, v in (('open', (1, 0, 0)), ('close', (0, 0, 1))):
        for d, a in zip((-.25, 0, .25), v): K[n].value = a; K[n].keyframe_insert('value', frame=frame + d)
    K['open'].value = K['close'].value = 0; me.update()
def build_arm(col, mats):
    """the machine's arm, cut fine enough to bend, with shape key 'bent' 0 .. 1. Same frame as M_arm: rotation_euler[2] = -arm angle"""
    m = machine.arm_mesh(); bm = bmesh.new(); me = bpy.data.meshes.new('ARM'); me.from_pydata(m.V.tolist(), [], m.F)
    for k, v in m.a.items(): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, np.float32))
    bm.from_mesh(me); cut = lambda co, no: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=2e-6)
    for x in np.arange(.0212, .1865, .0023): cut((x, 0, 0), (1, 0, 0))
    for z in np.arange(.0042, .0545, .0036): cut((0, 0, z), (0, 0, 1))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(me); bm.free(); n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); b = metal.bend_arm(v); T = np.array(Matrix.Rotation(geo.theta(0), 3, 'Z')); v, b = v @ T.T, b @ T.T
    me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.astype(np.float32).ravel()); [me.materials.append(x) for x in mats]; me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(48)); me.update()
    o = bpy.data.objects.new('ARM', me); o.location = (0, 0, geo.Z0); col.objects.link(o); o.shape_key_add(name='Basis', from_mix=False); k = o.shape_key_add(name='bent', from_mix=False); k.data.foreach_set('co', b.astype(np.float32).ravel()); k.value = 0; return o
