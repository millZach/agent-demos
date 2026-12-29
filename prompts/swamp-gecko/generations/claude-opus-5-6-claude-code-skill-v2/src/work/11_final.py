"""Assemble final/gecko.blend (model, rig, both clips, hidden sculpt, studio) and export final/gecko.glb."""
import sys, os; sys.path.insert(0, '/path/to/gecko/work')
from bl import *; import model, rig, anim
wipe(); sc = bpy.context.scene; sc.name = 'Gecko'
ob, D = model.gecko(); ro = rig.build(ob, D); acts = anim.make(ro); ro.animation_data.action = acts['Walk']
col = bpy.data.collections.new('Gecko (game model + rig)'); sc.collection.children.link(col)
for o in (ob, ro):
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
ro.show_in_front = True; ro.data.display_type = 'OCTAHEDRAL'
for b in ro.data.bones:
    if b.name.startswith(('ik_', 'pole_')): b.color.palette = 'THEME09' if b.name.startswith('ik_') else 'THEME04'
for p in ro.pose.bones: p.lock_scale = (True, True, True)
# export only the game model
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); ro.select_set(True); bpy.context.view_layer.objects.active = ro; os.makedirs(f'{ROOT}/final', exist_ok=True)
bpy.ops.export_scene.gltf(filepath=f'{ROOT}/final/gecko.glb', export_format='GLB', use_selection=True, export_apply=False, export_yup=True, export_def_bones=True, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_frame_step=1,
    export_optimize_animation_size=True, export_anim_slide_to_zero=True, export_image_format='AUTO', export_skins=True, export_influence_nb=4, export_morph=False, export_tangents=False, export_materials='EXPORT', export_cameras=False, export_lights=False, export_extras=False)
print('glb MB', round(os.path.getsize(f'{ROOT}/final/gecko.glb') / 1e6, 2))
# keep the source sculpt in the working file, hidden
z = np.load(f'{ROOT}/work/sculpt.npz'); hc = bpy.data.collections.new('Sculpt (bake source, hidden)'); sc.collection.children.link(hc); h = mesh_from('GeckoSculpt', z['v'], z['q'], col=hc); h.data.materials.append(clay('SculptClay')); hc.hide_render = True
bpy.context.view_layer.layer_collection.children[hc.name].hide_viewport = True
studio(res=(1280, 800), samples=64); st = bpy.data.collections.new('Studio'); sc.collection.children.link(st)
for o in list(sc.collection.objects): sc.collection.objects.unlink(o); st.objects.link(o)
c = sc.camera; import math; y, e = math.radians(34), math.radians(12); t = Vector((0, .02, .19)); c.location = t + 2.5 * Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e))); c.rotation_euler = (t - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 70
for im in bpy.data.images:
    if im.source == 'FILE': im.pack(); im.filepath_raw = f'//{im.name}' + ('.png' if 'normal' in im.name else '.jpg')
bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ro; sc.frame_set(1); sc.render.filepath = '//render_'
bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/final/gecko.blend', compress=True); print('blend MB', round(os.path.getsize(f'{ROOT}/final/gecko.blend') / 1e6, 1)); print('TRIS', sum(len(p.vertices) - 2 for p in ob.data.polygons), 'bones', len([b for b in ro.data.bones if b.use_deform]))
