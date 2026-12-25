"""Bakes soft shading in folds into the points of a browser part (colour channel), on a card, over a short distance.
   WHO=insideyou gpu blender -b --factory-startup -t 8 -P crease.py -- in.glb out.glb distance_in_units [layer,to,skip]"""
import sys, bpy, numpy as np, time
a = sys.argv[sys.argv.index('--') + 1:]; src, out, far = a[0], a[1], float(a[2]); skip = set(a[3].split(',')) if len(a) > 3 else set(); t0 = time.time()
sys.path.insert(0, '/root/work/insideyou/lead'); import look
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils; addon_utils.enable('cycles'); addon_utils.enable('io_scene_gltf2')
bpy.ops.import_scene.gltf(filepath=src, merge_vertices=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; look.cards(); S.cycles.samples = 48; S.cycles.use_denoising = False
w = bpy.data.worlds.new('w'); S.world = w; w.light_settings.distance = far; S.render.bake.target = 'VERTEX_COLORS'
mat = bpy.data.materials.new('plain'); objs = [o for o in S.objects if o.type == 'MESH']
for o in objs: o.hide_render = True
for o in objs:
    m = o.data; m.materials.clear(); m.materials.append(mat)
    for c in list(m.color_attributes): m.color_attributes.remove(c)
    c = m.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); m.color_attributes.active_color = c; m.color_attributes.render_color_index = 0
    if len(m.polygons) < 300 or o.name in skip: c.data.foreach_set('color', np.ones(len(m.vertices) * 4, 'f4')); continue
    o.hide_render = False; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='AO'); o.hide_render = True                       # each layer alone: neighbours inside a cut cell must not turn it black
    v = np.empty(len(m.vertices) * 4, 'f4'); c.data.foreach_get('color', v); print(o.name, len(m.vertices), 'mean', round(float(v[::4].mean()), 3), 'darkest', round(float(v[::4].min()), 3))
for o in objs: o.hide_render = False; o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_normals=True, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True)
print('SAVED', out, round(time.time() - t0), 's')
