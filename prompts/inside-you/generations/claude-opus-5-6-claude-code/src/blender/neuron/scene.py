"""Builds the whole-neuron scene once (outside the card queue) and saves a .blend.
   blender -b --factory-startup -t 8 -P scene.py -- surface.npz skeleton.npz neuron.blend"""
import sys, bpy, math, numpy as np
sys.path.insert(0, '/root/work/insideyou/lead'); import look
src, skel, out = sys.argv[sys.argv.index('--') + 1:][:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils; addon_utils.enable('cycles')
S = bpy.context.scene; d = np.load(src); k = np.load(skel)

def mesh(name, v, f, mat, smooth=True):
    m = bpy.data.meshes.new(name); m.vertices.add(len(v)); m.vertices.foreach_set('co', v.astype('f4').ravel())
    n = f.shape[1]; m.loops.add(f.size); m.loops.foreach_set('vertex_index', f.astype('i4').ravel())
    m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(0, f.size, n, dtype='i4'))
    m.update(calc_edges=True)
    if smooth: m.shade_smooth()
    o = bpy.data.objects.new(name, m); S.collection.objects.link(o); m.materials.append(mat); return o

body = look.tissue('neuron', 'ivory', scatter=1.6, rough=0.42, wet=0.45, bump=0.30, grain=0.9)
spine = look.tissue('spine', 'bone', scatter=0.5, rough=0.45, wet=0.35, bump=0.0, grain=2.0)
myelin = look.tissue('myelin', 'bone', scatter=1.2, rough=0.35, wet=0.6, bump=0.2, grain=0.8)
fibre = look.tissue('fibre', 'grey', scatter=0.4, rough=0.5, wet=0.3, bump=0.0, grain=1.0)
cell = mesh('neuron', d['v'], d['f'], body); F = np.load('fibres.npz')

def tube(name, p, r, mat, sides=14):
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; a = np.cross(t, [0, 1, 0.01]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(t, a)
    g = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    v = (p[:, None] + r[:, None, None] * (np.cos(g)[None, :, None] * a[:, None] + np.sin(g)[None, :, None] * b[:, None])).reshape(-1, 3)
    i = np.arange(len(p) - 1)[:, None] * sides; j = np.arange(sides)[None]; q = np.stack([i + j, i + (j + 1) % sides, i + sides + (j + 1) % sides, i + sides + j], -1).reshape(-1, 4)
    return mesh(name, v, q, mat)

ax, dist = k['axon'].astype('f8'), k['axon_d']                       # insulation: about 90 um long pieces with bare gaps
start = 42.0
while start < dist[-1] - 5:
    end = min(start + 88, dist[-1]); s = np.linspace(start, end, 160)
    p = np.stack([np.interp(s, dist, ax[:, i]) for i in range(3)], 1); e = np.minimum(s - start, end - s)
    tube(f'myelin_{int(start)}', p, 0.66 + 0.62 * np.clip(e / 2.6, 0, 1) ** 0.5 + 0.05 * np.sin(s * 0.7), myelin); start = end + 1.6

basket = look.tissue('basket', 'grey', scatter=0.5, rough=0.42, wet=0.5, bump=0.0, grain=1.5); climbing = look.tissue('climbing', 'rose', scatter=0.6, rough=0.4, wet=0.55, bump=0.1, grain=1.5)
for i in range(len(F['cut']) - 1):
    a, b = F['cut'][i], F['cut'][i + 1]; tube(f'strand{i}', F['p'][a:b].astype('f8'), F['r'][a:b].astype('f8'), basket if F['r'][a:b].min() < 0.25 else climbing, 9)

# spines: a few shapes, placed by geometry nodes
def smooth(z, r, n):                                                    # soft curve through the rings (monotone cubic)
    h = np.diff(z); s = np.diff(r) / h; m = np.concatenate([[s[0]], np.where(s[:-1] * s[1:] > 0, 2 * s[:-1] * s[1:] / (s[:-1] + s[1:] + 1e-12), 0), [s[-1]]]); x = np.interp(np.linspace(0, len(z) - 1, n), np.arange(len(z)), z)
    i = np.clip(np.searchsorted(z, x, 'right') - 1, 0, len(h) - 1); t = (x - z[i]) / h[i]; return x, r[i] * (1 + 2 * t) * (1 - t) ** 2 + h[i] * m[i] * t * (1 - t) ** 2 + r[i + 1] * t * t * (3 - 2 * t) + h[i] * m[i + 1] * t * t * (t - 1)
def spine_mesh(name, neck, head, long, seed):
    rng = np.random.default_rng(seed); z = np.array([-0.12, 0.0, 0.10, 0.30, 0.55, 0.72, 0.84, 0.94, 1.0]) * long
    rad = np.array([neck * 2.2, neck * 1.7, neck * 1.1, neck, neck * 1.1, head * 0.80, head, head * 0.72, 0.03]); K = 16; g = np.linspace(0, 2 * np.pi, K, endpoint=False)
    z, rad = smooth(z, rad, 22); c = np.stack([0.10 * np.sin(z * 2 + seed), 0.08 * np.cos(z * 3 + seed) - 0.08, z], 1)
    w = 1 + 0.07 * np.sin(g * 2 + z[:, None] * 4 + seed) + 0.05 * np.sin(g * 3 - z[:, None] * 7 + 2 * seed)          # uneven, but smooth
    v = np.stack([c[:, None, 0] + rad[:, None] * w * np.cos(g), c[:, None, 1] + rad[:, None] * w * np.sin(g), np.repeat(z[:, None], K, 1)], -1).reshape(-1, 3)
    i = np.arange(len(z) - 1)[:, None] * K; j = np.arange(K)[None]; q = np.stack([i + j, i + (j + 1) % K, i + K + (j + 1) % K, i + K + j], -1).reshape(-1, 4)
    e = np.arange(K); n0 = len(v); v = np.concatenate([v, [c[0]], [c[-1] + [0, 0, 0.006]]]); o0 = (len(z) - 1) * K                                # closed at both ends: an open tube leaks light
    t = np.concatenate([np.stack([np.full(K, n0), (e + 1) % K, e], -1), np.stack([np.full(K, n0 + 1), o0 + e, o0 + (e + 1) % K], -1)]); q = np.concatenate([np.stack([q[:, 0], q[:, 1], q[:, 2]], -1), np.stack([q[:, 0], q[:, 2], q[:, 3]], -1), t])
    o = mesh(name, v, q, spine); S.collection.objects.unlink(o); return o
kinds = bpy.data.collections.new('spine_kinds')
for i, (n, h, l) in enumerate([(0.07, 0.21, 1.35), (0.08, 0.18, 1.05), (0.06, 0.24, 1.6), (0.10, 0.17, 0.85), (0.07, 0.19, 1.8)]): kinds.objects.link(spine_mesh(f'spine{i}', n, h, l, i))
pts = bpy.data.meshes.new('spine_points'); at = d['spine_at']; pts.vertices.add(len(at)); pts.vertices.foreach_set('co', at.ravel())
for name, kind, data in (('dir', 'FLOAT_VECTOR', d['spine_dir']), ('size', 'FLOAT', d['spine_scale'])):
    q = pts.attributes.new(name, kind, 'POINT'); q.data.foreach_set('vector' if kind == 'FLOAT_VECTOR' else 'value', data.ravel())
so = bpy.data.objects.new('spines', pts); S.collection.objects.link(so)
g = bpy.data.node_groups.new('spines', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
N, L = g.nodes, g.links; gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); mp = N.new('GeometryNodeMeshToPoints'); ip = N.new('GeometryNodeInstanceOnPoints')
ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = kinds; ci.inputs['Separate Children'].default_value = True
al = N.new('FunctionNodeAlignRotationToVector'); al.axis = 'Z'; a1 = N.new('GeometryNodeInputNamedAttribute'); a1.data_type = 'FLOAT_VECTOR'; a1.inputs['Name'].default_value = 'dir'
a2 = N.new('GeometryNodeInputNamedAttribute'); a2.data_type = 'FLOAT'; a2.inputs['Name'].default_value = 'size'; ri = N.new('FunctionNodeRandomValue'); ri.data_type = 'INT'
[s for s in ri.inputs if s.name == 'Max' and s.enabled][0].default_value = 4
L.new(gi.outputs[0], mp.inputs['Mesh']); L.new(mp.outputs[0], ip.inputs['Points']); L.new(ci.outputs[0], ip.inputs['Instance']); ip.inputs['Pick Instance'].default_value = True
L.new([s for s in ri.outputs if s.enabled][0], ip.inputs['Instance Index']); L.new([s for s in a1.outputs if s.enabled][0], al.inputs['Vector']); L.new(al.outputs[0], ip.inputs['Rotation'])
L.new([s for s in a2.outputs if s.enabled][0], ip.inputs['Scale']); L.new(ip.outputs[0], go.inputs[0]); so.modifiers.new('g', 'NODES').node_group = g

# neighbours: the same kind of cell, further back in the fluid; parallel fibres run through all fans
for i, (x, y, z, m) in enumerate([(-150, 150, -14, -1), (210, 270, 10, 1), (-60, 420, 0, -1)]):
    o = bpy.data.objects.new(f'neighbour{i}', cell.data); o.location = (x, y, z); o.scale = (m, 1, 1); S.collection.objects.link(o)
    if i == 0: q = so.copy(); q.name = 'neighbour_spines'; S.collection.objects.link(q); q.parent = o
for i, y in enumerate(F['par']): tube(f'fibre{i}', y.astype('f8'), 0.17 + 0.32 * np.clip(np.sin(y[:, 1] * 1.21 + i) - 0.62, 0, 1) / 0.38, fibre, 6)
look.scene(size=560, centre=(0, 40, 140), haze=0.55)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=False)
print('SAVED', out, len(at), 'spines')
