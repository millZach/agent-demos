"""Builds one picture's scene and saves it. blender -b --factory-startup -t 8 -P scene.py -- '<json>'
   json: name, meshes (dir), layers [..], places (dir), crowd {name: share}, cuts, camera {position, target, fov, blur}, size, centre, haze"""
import bpy, sys, json, os, numpy as np
HERE = '/root/work/insideyou/mito'; sys.path.insert(0, '/root/work/insideyou/lead'); import look
a_ = sys.argv[sys.argv.index('--') + 1]; C = json.load(open(a_)) if a_.endswith('.json') else json.loads(a_); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='cycles'); S = bpy.context.scene
MATS = {}
def shade(m, value, sat=1.0, rnd=0.):
    """darker or lighter, greyer; rnd: every molecule a little different from its neighbour"""
    n, l = m.node_tree.nodes, m.node_tree.links; r = next(x for x in n if x.type == 'VALTORGB'); p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); h = n.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = sat; h.inputs['Value'].default_value = value; l.new(r.outputs[0], h.inputs['Color']); l.new(h.outputs[0], p.inputs['Base Color'])
    if rnd: i = n.new('ShaderNodeObjectInfo'); q = n.new('ShaderNodeMapRange'); q.inputs['To Min'].default_value = value * (1 - rnd); q.inputs['To Max'].default_value = value * (1 + rnd); l.new(i.outputs['Random'], q.inputs['Value']); l.new(q.outputs[0], h.inputs['Value'])
    return m
LOOK = dict(outer=('ivory', .22, .42, .35, .42, 30, .92, 1.22), outer_cap=('ivory', .05, .42, .4, .35, 22, .74, 1.05), inner=('rose', .10, .34, .6, .35, 15, .72, .9), inner_cap=('ivory', .04, .40, .5, .3, 24, .66, 1.05), matrix=('liver', .10, .42, .55, .9, 8, .75, .9), matrix_cap=('liver', .10, .45, .5, 1., 12, .70, .85), ims=('amber', .12, .4, .6, .5, 10, .30, .7), ims_cap=('amber', .10, .35, .7, .6, 12, .26, .7))
LOOK.update({k: tuple(v) for k, v in C.get('look', {}).items()})
def leaflets(m):
    """cut membrane: two layers of heads with the oily middle between them, and lipids side by side"""
    f = '%s/tmp/plane_%s0' % (HERE, C['name'])
    if not os.path.exists(f + '.png'): return m
    J = json.load(open(f + '.json')); n, l = m.node_tree.nodes, m.node_tree.links; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); g = n.new('ShaderNodeNewGeometry'); s = n.new('ShaderNodeVectorMath'); s.operation = 'SUBTRACT'; s.inputs[1].default_value = J['o']; l.new(g.outputs['Position'], s.inputs[0]); co = n.new('ShaderNodeCombineXYZ')
    for i, a in enumerate((J['u'], J['w'])):
        d = n.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; d.inputs[1].default_value = a; l.new(s.outputs[0], d.inputs[0]); q = n.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value = 1 / J['width']; q.inputs[2].default_value = .5; l.new(d.outputs['Value'], q.inputs[0]); l.new(q.outputs[0], co.inputs[i])
    t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f + '.png'); t.image.colorspace_settings.name = 'Non-Color'; t.interpolation = 'Cubic'; t.extension = 'EXTEND'; l.new(co.outputs[0], t.inputs['Vector'])
    r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .10; e[0].color = (.86, .86, .86, 1); e[1].position = .92; e[1].color = (.86, .86, .86, 1)
    for x, v in ((.27, 1.0), (.36, .52), (.50, .40), (.64, .52), (.73, 1.0)): k = e.new(x); k.color = (v, v, v, 1)
    l.new(t.outputs['Color'], r.inputs['Fac']); z = n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = 130; z.inputs['Detail'].default_value = 2; tc = next(x for x in n if x.type == 'TEX_COORD'); l.new(tc.outputs['Object'], z.inputs['Vector'])
    mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = .75; old = p.inputs['Base Color'].links[0].from_socket; l.new(old, mx.inputs[6]); l.new(r.outputs[0], mx.inputs[7]); l.new(mx.outputs[2], p.inputs['Base Color'])
    h = n.new('ShaderNodeMath'); h.operation = 'MULTIPLY_ADD'; h.inputs[1].default_value = .45; l.new(z.outputs['Fac'], h.inputs[0]); l.new(r.outputs[0], h.inputs[2]); b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .55; b.inputs['Distance'].default_value = .012; l.new(h.outputs[0], b.inputs['Height']); prev = p.inputs['Normal'].links[0].from_socket; l.new(prev, b.inputs['Normal']); l.new(b.outputs[0], p.inputs['Normal']); return m
def through(m, dark=(.52, .33, .26), mixed=.8):
    """the cristae show faintly through the outer membrane: brown filling darkens it, membranes lighten it"""
    n, l = m.node_tree.nodes, m.node_tree.links; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); a = n.new('ShaderNodeAttribute'); a.attribute_name = 'under'; r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .18; e[0].color = (*dark, 1); e[1].position = .72; e[1].color = (1, .95, .86, 1)
    l.new(a.outputs['Fac'], r.inputs['Fac']); x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = mixed; l.new(p.inputs['Base Color'].links[0].from_socket, x.inputs[6]); l.new(r.outputs[0], x.inputs[7]); l.new(x.outputs[2], p.inputs['Base Color']); return m
def skin(m, share):
    """thin translucent membrane: clear where it faces us, milky towards the edge"""
    n, l = m.node_tree.nodes, m.node_tree.links; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); o = next(x for x in n if x.type == 'OUTPUT_MATERIAL'); w = n.new('ShaderNodeLayerWeight'); w.inputs['Blend'].default_value = .20; q = n.new('ShaderNodeMapRange'); q.inputs['To Min'].default_value = 1 - share; q.inputs['To Max'].default_value = 1
    l.new(w.outputs['Facing'], q.inputs['Value']); t = n.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (1, .95, .87, 1); x = n.new('ShaderNodeMixShader'); l.new(q.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(p.outputs[0], x.inputs[2]); l.new(x.outputs[0], o.inputs['Surface']); return m
def mat(key):
    if key not in MATS: a = LOOK[key]; MATS[key] = shade(look.tissue(key, a[0], scatter=a[1], rough=a[2], wet=a[3], bump=a[4], grain=a[5]), a[6], a[7])
    if key in ('outer_cap', 'inner_cap') and not MATS[key].get('done'): leaflets(MATS[key]); MATS[key]['done'] = 1
    if key == ('inner' if C.get('skin') else 'outer') and not MATS[key].get('done'): through(MATS[key], *((C.get('dark', (.20, .09, .065)), 1.) if C.get('skin') else ())); MATS[key]['done'] = 1
    if key == 'outer' and C.get('skin') and not MATS[key].get('done'): skin(MATS[key], C['skin']); MATS[key]['done'] = 1
    return MATS[key]
def mesh(name, d, mats):
    v, n, f = d['v'], d['n'], d['f']; m = bpy.data.meshes.new(name); m.vertices.add(len(v)); m.vertices.foreach_set('co', v.ravel()); m.loops.add(f.size); m.loops.foreach_set('vertex_index', f.ravel().astype(np.int32)); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32))
    if 'm' in d: m.polygons.foreach_set('material_index', d['m'].astype(np.int32))
    if 'u' in d: m.attributes.new('under', 'FLOAT', 'POINT').data.foreach_set('value', d['u'].astype(np.float32))
    m.update(calc_edges=True); m.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); m.normals_split_custom_set_from_vertices(n.astype(np.float32)); o = bpy.data.objects.new(name, m); [m.materials.append(x) for x in mats]; S.collection.objects.link(o); return o
for k in C['layers']: mesh(k, dict(np.load('%s/%s.npz' % (C['meshes'], k))), [mat(k), mat(k + '_cap')])
TONE = dict(atp_stator=('amber', .92, .80), atp_rotor=('bone', .62, .7), respirasome=('rose', .42, .65), complex2=('rose', .46, .6), vdac=('rose', .55, .85), tom=('rose', .48, .6), ribosome=('grey', .48, 1.), pdc=('amber', .55, .50), hsp60=('ivory', .50, .7), gdh=('amber', .42, .52), fumarase=('rose', .38, .5), citsyn=('liver', .95, .55), aconitase=('liver', .72, .6), mdh=('ivory', .36, .7), cytc=('liver', .85, .8), nucleoid=('grey', .8, 1.), granule=('grey', .14, 1.), near_a=('amber', .52, .6), near_b=('ivory', .46, .8), cyto_a=('ivory', .42, .55), cyto_b=('ivory', .32, .55), cyto_r=('grey', .5, 1.))
AS = dict(near_a='gdh', near_b='mdh', cyto_a='gdh', cyto_b='citsyn', cyto_r='ribosome')
def group(thing):
    g = bpy.data.node_groups.new('put', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n, l = g.nodes, g.links; i, o = n.new('NodeGroupInput'), n.new('NodeGroupOutput'); p = n.new('GeometryNodeMeshToPoints'); s = n.new('GeometryNodeInstanceOnPoints'); b = n.new('GeometryNodeObjectInfo'); b.inputs['As Instance'].default_value = True; a = n.new('GeometryNodeInputNamedAttribute'); a.data_type = 'QUATERNION'; a.inputs[0].default_value = 'turn'
    l.new(i.outputs[0], p.inputs['Mesh']); l.new(p.outputs[0], s.inputs['Points']); b.inputs['Object'].default_value = thing; l.new(b.outputs['Geometry'], s.inputs['Instance']); l.new(a.outputs['Attribute'], s.inputs['Rotation']); l.new(s.outputs[0], o.inputs[0]); return g
G = None; rng = np.random.default_rng(1); tot = 0
def keep(P, over=0.):
    k = np.ones(len(P), bool)
    for c in C.get('cuts', []): N = np.array(c['normal'], float); N /= np.linalg.norm(N); k &= (P - np.array(c['point'])) @ N < over
    b = C.get('within'); 
    if b: k &= np.linalg.norm(P - np.array(b[:3]), axis=1) < b[3]
    return k
for k, share in C.get('crowd', {}).items():
    src = 'atp' if k.startswith('atp') else k; a = np.load('%s/%s.npy' % (C['places'], src)); a = a[:max(1, int(len(a) * share))]; a = a[keep(a[:, :3], C.get('over', 0.02))]
    if not len(a): continue
    t = TONE[k]; f_ = AS.get(k, k); hi = '%s/out/prot/%s_hi.npz' % (HERE, f_); d = dict(np.load(hi if os.path.exists(hi) else '%s/out/prot/%s.npz' % (HERE, f_))); m = shade(look.tissue('p_' + k, t[0], scatter=.026 if k in ('atp_stator', 'atp_rotor', 'respirasome', 'complex2', 'vdac', 'tom', 'ribosome') else .05, rough=.46, wet=.28, bump=.3, grain=34), t[1], t[2], .24)
    thing = mesh('one_' + k, d, [m]); thing.hide_render = True; thing.hide_viewport = False; me = bpy.data.meshes.new('at_' + k); me.vertices.add(len(a)); me.vertices.foreach_set('co', a[:, :3].astype(np.float32).ravel()); q = me.attributes.new('turn', 'QUATERNION', 'POINT'); q.data.foreach_set('value', a[:, [6, 3, 4, 5]].astype(np.float32).ravel())
    ob = bpy.data.objects.new('many_' + k, me); S.collection.objects.link(ob); md = ob.modifiers.new('put', 'NODES'); md.node_group = group(thing); tot += len(a)
cam = C['camera']; look.scene(C['size'], C.get('centre', cam['target']), C.get('haze', .35)); look.camera(cam['position'], cam['target'], cam.get('fov', 32), cam.get('blur')); look.settings(C.get('w', 1600), C.get('h', 1000), C.get('samples', 96))
bpy.ops.wm.save_as_mainfile(filepath='%s/tmp/%s.blend' % (HERE, C['name']), compress=False); print('SCENE', C['name'], 'molecules', tot, 'MB', os.path.getsize('%s/tmp/%s.blend' % (HERE, C['name'])) // 1000000)
