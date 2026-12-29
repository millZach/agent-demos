scene.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_location=(0,0,.89)
        area.spaces.active.region_3d.view_rotation=Euler((math.radians(86),0,math.radians(22))).to_quaternion()
        area.spaces.active.region_3d.view_distance=2.7
        area.spaces.active.region_3d.view_perspective='ORTHO'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.type='SOLID'
        area.spaces.active.shading.color_type='TEXTURE'
        area.spaces.active.shading.show_cavity=True
        area.spaces.active.shading.cavity_type='WORLD'
        area.spaces.active.shading.curvature_ridge_factor=.3
        area.spaces.active.shading.studio_light='paint.sl'
# Group bones by task for pose editing. Keep the hierarchy unchanged in glTF.
for b in rig.data.bones:
    n=b.name
    if n.startswith(('Thumb','Index','Middle','Ring','Little')):group='Fingers  '+n[-1]
    elif n.startswith(('Eye','Wisp','Chignon')):group='Gaze & hair'
    elif n.startswith(('Scarf','Tail','Spyglass','Hawser','Whistle')):group='Cloth & fittings'
    elif n.startswith(('Hips','Spine','Head','Neck','Chest','Root')):group='Body'
    elif n.startswith(('Shin','Thigh','Foot','Toe')):group='Legs'
    else:group='Arms'
    bc=rig.data.collections.get(group) or rig.data.collections.new(group)
    bc.assign(b)
for mat in bpy.data.materials:
    if not mat.node_tree:continue
    for node in mat.node_tree.nodes:
        node.select=False
    paint=next((n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.label=='Paint'),None)
    if paint:
        paint.select=True
        mat.node_tree.nodes.active=paint
for name,frame in [('Left contact',1),('Pass',7),('Right contact',13),('Pass',19)]:
    scene.timeline_markers.new(name,frame=frame)
bpy.ops.export_scene.gltf(filepath=str(here/'final/pilot.glb'),export_format='GLB',export_yup=True,export_animations=True,export_frame_range=True,export_rest_position_armature=True,export_anim_slide_to_zero=True,export_force_sampling=True,export_animation_mode='ACTIONS',export_optimize_animation_size=True,export_morph=True,export_morph_normal=True,export_skins=True,export_extras=True,export_image_format='AUTO',export_cameras=False,export_lights=False,export_influence_nb=4)
# Exclude the duplicate contact pose during Blender playback.
scene.frame_end=24
configure()
scene.render.resolution_x=740
scene.render.resolution_y=1060
scene.cycles.samples=24
scene.render.filepath='//pilot_'
scene.render.film_transparent=True
c=scene.camera
center=Vector((0,-.012,.883))
d=Vector((.37,-1,.095)).normalized()
c.location=center+d*4
c.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
c.data.ortho_scale=1.982
studio=bpy.data.collections.new('Studio • render only')
scene.collection.children.link(studio)
for ob in list(scene.objects):
    if ob.type in ('LIGHT','CAMERA'):
        studio.objects.link(ob)
        scene.collection.objects.unlink(ob)
        ob.hide_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(here/'final/pilot.blend'),compress=True)
