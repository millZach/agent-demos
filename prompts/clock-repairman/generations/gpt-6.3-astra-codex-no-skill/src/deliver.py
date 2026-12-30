# Save a version with editable parts, and join into one skinned mesh just for export.
scene.name='Clockmaker   /   Walk cycle'
rig.name='Clockmaker'
rig['Facing']='-Y'
rig['Stride m']=1.16
rig['Hands']='1–13 Open  /  21–33 Fists  /  41–53 Point  /  61–73 Relax'
for act,labels in [(walk,[(1,'Left contact'),(7,'Pass'),(13,'Right contact'),(19,'Pass'),(25,'Repeat')]),(hands,[(1,'Open'),(13,'Open hold'),(21,'Fists'),(33,'Fists hold'),(41,'Point'),(53,'Point hold'),(61,'Relax'),(73,'Relax hold')])]:
 for t,label in labels:act.pose_markers.new(label).frame=t
rig.animation_data.action=walk
scene.frame_start=1;scene.frame_end=24;scene.frame_set(1)
scene.render.resolution_x=840;scene.render.resolution_y=1080
scene.render.filepath='//clock-review.png'
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.camera=cam
cam.name='Studio   /   Portrait'
cam.data.type='ORTHO';cam.data.ortho_scale=2.14
target=W((0,-10,376))
cam.location=target+V((-1.85,-5.8,.82))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
for ob in scene.objects:
 ob.select_set(False)
 if ob.type in ('LIGHT','CAMERA'):ob.hide_set(True)
rig.select_set(True);bpy.context.view_layer.objects.active=rig
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   space=area.spaces.active
   space.shading.type='SOLID';space.shading.color_type='TEXTURE'
   space.shading.light='STUDIO'
   if any(li.name=='paint.sl' for li in bpy.context.preferences.studio_lights):space.shading.studio_light='paint.sl'
   space.shading.show_specular_highlight=False
   space.shading.show_cavity=False;space.shading.show_shadows=False
   space.overlay.show_overlays=False
   space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
   space.region_3d.view_distance=2.49;space.region_3d.view_location=target
   space.region_3d.view_perspective='ORTHO'
   space.clip_start=.002
  if screen.name=='Layout' and area.type=='DOPESHEET_EDITOR':
   area.spaces.active.mode='ACTION'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('final/clock.blend'),compress=True)
rig.select_set(False)
for ob in model.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=model.objects[0]
bpy.ops.object.join()
joined=bpy.context.active_object
joined.name='Clockmaker • Body and equipment';joined.data.name='Journeyman'
rig.select_set(True);bpy.context.view_layer.objects.active=rig
print('JOINED',len(joined.data.vertices),'points',len(joined.data.loop_triangles),'triangles',len(joined.data.materials),'slots')
bpy.ops.export_scene.gltf(filepath=os.path.abspath('final/clock.glb'),export_format='GLB',
 use_selection=True,export_yup=True,export_texcoords=True,export_normals=True,export_materials='EXPORT',
 export_skins=True,export_animations=True,export_animation_mode='ACTIONS',
 export_frame_range=False,export_frame_step=1,export_anim_slide_to_zero=True,
 export_force_sampling=True,export_optimize_animation_size=True,
 export_optimize_animation_keep_anim_armature=True,
 export_rest_position_armature=True,export_cameras=False,export_lights=False)
