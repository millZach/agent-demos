"""Pictures of the spine. blender -b --python show.py -- <level> <picture> <view> [w h samples]"""
import sys, os, json, math, numpy as np, bpy
from mathutils import Vector
S = os.environ.get('PART_DIR', '/root/work/insideyou/spine'); sys.path.insert(0, '/root/work/insideyou/lead'); import look
a = sys.argv[sys.argv.index('--') + 1:]; level, pic, view = a[:3]; W, H, SA = (int(x) for x in (a[3:6] or (1600, 1000, 96)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils; addon_utils.enable('cycles')
#            tone    scatter rough wet bump grain
LOOK = dict(neuron_membrane=('ivory', .80, .33, .65, .42, 12.0), neuron_cytosol=('rose', .3, .5, .35, .6, 22.0), axon_membrane=('grey', .70, .33, .65, .42, 12.0), axon_cytosol=('grey', .3, .5, .35, .6, 22.0),
            glia_membrane=('bone', .35, .33, .6, .45, 12.0, .72), glia_cytosol=('bone', .4, .5, .4, .6, 22.0), er_membrane=('amber', .25, .40, .5, .22, 9.0), er_lumen=('liver', .08, .5, .5, .8, 26.0, .95),
            mito_outer=('liver', .12, .38, .5, .3, 10.0, .85), mito_inner=('liver', .08, .42, .5, .3, 14.0, .90), mito_matrix=('liver', .06, .5, .4, .7, 26.0, .60), microtubules=('bone', .12, .45, .4, .25, 24.0), psd=('liver', .03, .48, .45, .55, 70.0, .66), release_zone=('liver', .03, .48, .45, .55, 70.0, .66))
def add(name, v, t, n, mat):
    m = bpy.data.meshes.new(name); m.from_pydata([], [], []) ; m.vertices.add(len(v)); m.vertices.foreach_set('co', v.astype(np.float32).ravel()); m.loops.add(len(t) * 3); m.loops.foreach_set('vertex_index', t.astype(np.int32).ravel())
    m.polygons.add(len(t)); m.polygons.foreach_set('loop_start', np.arange(0, len(t) * 3, 3, dtype=np.int32)); m.polygons.foreach_set('use_smooth', np.ones(len(t), bool)); m.update(); m.validate()
    if n is not None: m.normals_split_custom_set_from_vertices(n.astype(float).tolist())
    m.materials.append(mat); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o
LOOK.update(vesicle=('bone', .10, .36, .5, .15, 30.0), vesicle_lumen=('grey', .05, .6, .3, .1, 30.0), ribosome=('grey', .06, .45, .4, .2, 40.0), eaat=('ivory', .05, .40, .5, .1, 60.0), ampar=('amber', .012, .42, .45, .1, 60.0, .78, .22), glud2=('grey', .05, .4, .5, .1, 60.0),
            cav21=('rose', .05, .4, .5, .1, 60.0), actin=('bone', .04, .45, .4, .1, 60.0), aldolase=('grey', .02, .42, .5, .1, 60.0, .95, .3), calbindin=('ivory', .02, .42, .5, .1, 60.0, .85, .35), camkii=('amber', .05, .42, .5, .1, 60.0))
MESH = dict(vesicles=('vesicle', 'vesicle_lumen'), ribosomes=('ribosome',), transporters=('eaat',), ampa_receptors=('ampar',), bridges=('glud2',), calcium_channels=('cav21',), actin=('actin',), aldolase=('aldolase',), calbindin=('calbindin',), camkii=('camkii',), slab_a=('aldolase',), slab_b=('calbindin',), end_a=('aldolase',), end_b=('calbindin',), fend_a=('aldolase',), fend_b=('calbindin',))
if os.path.exists(f'{S}/looks.json'): q = json.load(open(f'{S}/looks.json')); LOOK.update({k: tuple(v) for k, v in q['look'].items()}); MESH.update(q['mesh'])
MATS = {}
def tune(k, tone, scatter, rough, wet, bump, grain, value=1.0, vary=0.0, colour=1.0):
    """The shared tissue, made darker or lighter, with a small difference from molecule to molecule."""
    m = look.tissue(k, tone, scatter, rough, wet, bump, grain); n, l = m.node_tree.nodes, m.node_tree.links; r = next(x for x in n if x.type == 'VALTORGB')
    for e in r.color_ramp.elements: g = .3 * e.color[0] + .6 * e.color[1] + .1 * e.color[2]; e.color = (*[min(1, (g + (c - g) * colour) * value) for c in e.color[:3]], 1)
    if vary:
        s = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); i = n.new('ShaderNodeObjectInfo'); q = n.new('ShaderNodeMapRange'); q.inputs['To Min'].default_value = 1 - vary; q.inputs['To Max'].default_value = 1 + vary * .6; x = n.new('ShaderNodeHueSaturation'); l.new(i.outputs['Random'], q.inputs['Value']); l.new(q.outputs['Result'], x.inputs['Value']); l.new(r.outputs['Color'], x.inputs['Color']); l.new(x.outputs['Color'], s.inputs['Base Color'])
    return m
def mat(k):
    if k not in MATS: MATS[k] = tune(k, *VIEW.get('look', {}).get(k, LOOK[k]))
    return MATS[k]
def crowd(name, a, src):
    """Instances: points with a turn and a size."""
    m = bpy.data.meshes.new(name); m.vertices.add(len(a)); m.vertices.foreach_set('co', a[:, :3].astype(np.float32).ravel()); q = m.attributes.new('turn', 'QUATERNION', 'POINT'); q.data.foreach_set('value', a[:, [6, 3, 4, 5]].astype(np.float32).ravel()); s = m.attributes.new('size', 'FLOAT', 'POINT'); s.data.foreach_set('value', a[:, 7].astype(np.float32))
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('G', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('G', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n, l = g.nodes, g.links
    i, u, p, b = n.new('NodeGroupInput'), n.new('NodeGroupOutput'), n.new('GeometryNodeInstanceOnPoints'), n.new('GeometryNodeObjectInfo'); b.inputs['Object'].default_value = src; b.inputs['As Instance'].default_value = True
    t, z = n.new('GeometryNodeInputNamedAttribute'), n.new('GeometryNodeInputNamedAttribute'); t.data_type = 'QUATERNION'; t.inputs['Name'].default_value = 'turn'; z.data_type = 'FLOAT'; z.inputs['Name'].default_value = 'size'
    l.new(i.outputs[0], p.inputs['Points']); l.new(b.outputs['Geometry'], p.inputs['Instance']); l.new(t.outputs['Attribute'], p.inputs['Rotation']); l.new(z.outputs['Attribute'], p.inputs['Scale']); l.new(p.outputs[0], u.inputs[0]); o.modifiers.new('g', 'NODES').node_group = g
VIEW = json.load(open(f'{S}/views.json'))[view]; D = f'{S}/tmp/{VIEW.get("dir", "web")}'; I = D if 'dir' in VIEW else f'{S}/tmp/inst'
def get(f): d = np.load(f); return d['v'], d['t'], d['n']
for l in VIEW['layers']:
    q = f'{S}/tmp/fine/{l}.npz' if level == 'mix' and 'dir' not in VIEW and os.path.exists(f'{S}/tmp/fine/{l}.npz') else f'{D}/{l}.npz'
    if os.path.exists(q): add(l, *get(q), mat(l.replace('_cut', '')))
for f in VIEW.get('instances', []):
    p = f'{I}/{f}.npy'; p = p if os.path.exists(p) else f'{S}/tmp/inst/{f}.npy'; a = np.load(p)
    for m in MESH[f]:
        if m == 'vesicle_lumen' and 'dir' not in VIEW: continue
        src = add(m + '_' + f, *get(f'{S}/tmp/mol/{m}_{VIEW.get("mol", "fine")}.npz'), mat(m)); src.hide_render = True; crowd(f, a, src)
look.scene(size=VIEW['size'], centre=VIEW.get('centre', VIEW['target']), haze=VIEW.get('haze', .15))
look.camera(VIEW['position'], VIEW['target'], VIEW['fov'], VIEW.get('blur'))
if VIEW.get('save'): bpy.ops.wm.save_as_mainfile(filepath=VIEW['save'])
look.render(pic, W, H, SA)
