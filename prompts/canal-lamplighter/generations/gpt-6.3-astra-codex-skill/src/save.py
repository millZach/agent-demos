sc.frame_set(1)
arm.animation_data.action=walk
sc.frame_end=24;sc.frame_set(1)
walk.use_cyclic=True
for ws in bpy.data.workspaces:
 if ws.name=='Layout':ws.name='Lantern • Walk'
for scr in bpy.data.screens:
 for area in scr.areas:
  if area.type=='VIEW_3D':
   view=area.spaces.active;view.shading.light='FLAT';view.shading.color_type='TEXTURE';view.shading.show_backface_culling=True;view.shading.show_shadows=False;view.shading.show_specular_highlight=False
   view.shading.background_type='VIEWPORT';view.shading.background_color=(.73,.73,.75);view.overlay.show_overlays=False
   view.region_3d.view_rotation=(Quat(U,rad(-20))@Quat(X,rad(88)));view.region_3d.view_location=pos(V(0,0,401));view.region_3d.view_distance=2.06;view.region_3d.view_perspective='ORTHO'
   view.clip_start=.005;view.clip_end=100
   view.show_gizmo=False
  if area.type=='PROPERTIES':area.spaces.active.context='DATA'
bpy.context.preferences.filepaths.save_version=0
sc.render.filepath="//"
bpy.data.texts.new("LICENSE.handy").write(open('~/.agents/skills/blender-game-assets/hands/LICENSE.handy').read())
arm.show_in_front=True
for k in ['Body','Face','Fingers','Tail & fringe','Costume']:
 coll=arm.data.collections.new(k)
for b in arm.data.bones:
 n=b.name
 group='Fingers' if n.startswith(hands.FINGERS) else 'Tail & fringe' if n.startswith(('Pony','Tendril','Tip.')) else 'Costume' if n.startswith(('Hem','Drape','Gore','Sash','Lantern','Case','Ring')) else 'Face' if n.startswith('Eye') else 'Body'
 arm.data.collections[group].assign(b)
 if group=='Fingers':b.color.palette='THEME04'
 if group in ['Costume','Tail & fringe']:b.color.palette='THEME03'
arm['Playback']='24 fps. Walk 1–24 (25 repeats frame 1). Hands 1–73. Change action and timeline range.'
arm['Ink']='Use flat Texture shading with Backface Culling. Standard transform.'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('final/lamp.blend'),compress=True,check_existing=False)
# collapse batches for runtime
bpy.ops.object.select_all(action='DESELECT')
for o in obs:
 if not o.data.shape_keys:o.select_set(True)
bpy.context.view_layer.objects.active=obs[0]
bpy.ops.object.join()
obs[0].name='Evenfall';obs[0].data.name='Evenfall'
obs[1].name='Expression';obs[1].data.name='Expression'
bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.gltf(filepath=os.path.abspath('final/lamp.glb'),export_format='GLB',export_animations=True,export_frame_range=False,export_force_sampling=True,export_animation_mode='ACTIONS',export_anim_single_armature=True,export_anim_slide_to_zero=True,export_rest_position_armature=True,export_optimize_animation_size=True,export_morph=True,export_morph_normal=False,export_reset_pose_bones=True,export_extras=False,export_lights=False,export_cameras=False,export_skins=True,export_influence_nb=4)

