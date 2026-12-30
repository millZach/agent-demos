# Keep organized parts in the source scene, combine the character for the game asset
show(walk,0);sc.frame_start=0;sc.frame_end=23
sc.render.fps=24
cam=sc.camera
cam.location=world((0,-1470,428));look(cam,world((0,0,405))-cam.location)
cam.data.type='ORTHO';cam.data.ortho_scale=1.98
sc.render.resolution_x=738;sc.render.resolution_y=1024
sc.cycles.samples=16
bpy.ops.object.select_all(action='DESELECT')
C.view_layer.objects.active=rig;rig.select_set(True)
ad.show_names=False
for ob in sc.objects:
    if ob.type in ('CAMERA','LIGHT'):ob.hide_set(True)
rig.show_in_front=True
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.overlay.show_overlays=screen.name=='Animation'
            sp.shading.type='MATERIAL'
            sp.shading.use_scene_world=True;sp.shading.use_scene_lights=True
            sp.region_3d.view_rotation=Euler((pi/2-.04,0,-.285),'XYZ').to_quaternion()
            sp.region_3d.view_perspective='ORTHO'
            sp.region_3d.view_distance=2.42;sp.region_3d.view_location=world((0,0,403))
            sp.clip_start=.002;sp.clip_end=80
        if area.type=='DOPESHEET_EDITOR' and screen.name=='Animation' and area.height>125:
            area.spaces.active.mode='ACTION'
            area.spaces.active.show_region_ui=False
rig['Playback']='24 fps   /   Walk 0–24   /   Hands 0–72'
rig['Hands']='Open 0 · Fist 20 · Point 40 · Relax 60'
rig['Scale']='metres • sole plane Z = 0'
rig['Direction']='−Y forward, Z up'
path=os.path.abspath('final') if 'deliver' in args else os.path.abspath('checks')
tex.filepath="//paint.png"
C.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=path+'/lamp.blend',compress=True)
bpy.ops.object.select_all(action='DESELECT')
for ob in objs:ob.select_set(True)
C.view_layer.objects.active=objs[0]
bpy.ops.object.join();combined=C.object
combined.name='Lamplighter';combined.data.name='Vesper • game mesh'
rig.select_set(True)
bpy.ops.export_scene.gltf(filepath=path+'/lamp.glb',export_format='GLB',use_selection=True,
   export_materials='EXPORT',export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_texcoords=True,export_normals=True,export_image_format='AUTO',
   export_animation_mode='ACTIONS',export_animations=True,export_frame_range=False,export_anim_slide_to_zero=True,
   export_force_sampling=True,export_optimize_animation_size=True,export_anim_single_armature=True,export_reset_pose_bones=True,
   export_rest_position_armature=True,export_skins=True,export_yup=True,export_influence_nb=4,export_morph=False,export_cameras=False,export_lights=False)
