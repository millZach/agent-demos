scene.frame_end=32
scene.frame_set(1)
# Organize the deform rig for inspection
palette={'Core':'THEME04','Legs':'THEME03','Arms':'THEME03','Hands':'THEME09','Face and hair':'THEME05','Coat and gear':'THEME02'}
groups={k:rig.data.collections.new(k) for k in palette}
for b in rig.data.bones:
    if b.name.startswith(('Foot','Thigh','Shin','Toe')):g='Legs'
    elif b.name.startswith(('Hand','Forearm','UpperArm','Clavicle')):g='Arms'
    elif b.name.startswith(('Index','Thumb','Middle','Ring','Pinky')):g='Hands'
    elif b.name.startswith(('Eye','Curl','Bun')):g='Face and hair'
    elif b.name in ('Hips','Root','Spine','Chest','Neck','Head'):g='Core'
    else:g='Coat and gear'
    groups[g].assign(b);b.color.palette=palette[g]
rig.data.display_type='STICK'
rig['Loop']='Walk · 30 fps · 32 frames · 1.0603125 m/s'
rig['Rest']='Armature data > Skeleton > Rest Position'
rig['Expression']='01 • Expression → Blink.L, Blink.R, Mouth_Open'
active(rig)
for ob in objs:ob.select_set(True)
# GLB gets the repeated end key; the Blender playback range omits it
scene.frame_end=33
opts=dict(filepath=root+'/final/pilot.glb',export_format='GLB',use_selection=True,export_yup=True,export_animations=True,
    export_skins=True,export_morph=True,export_animation_mode='ACTIONS',export_frame_range=True,export_frame_step=1,export_anim_slide_to_zero=True,
    export_force_sampling=True,export_optimize_animation_size=True,export_current_frame=False,export_rest_position_armature=True,
    export_morph_normal=True,export_morph_tangent=False,export_tangents=True,export_normals=True,export_all_influences=False,
    export_image_format='AUTO',export_materials='EXPORT',export_extras=False)
available=set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
print('QA export defaults',set(opts)-available,flush=True)
bpy.ops.export_scene.gltf(**{k:v for k,v in opts.items() if k in available})
scene.frame_start=1;scene.frame_end=32;scene.frame_set(1)
# Opening state: textured, full character, ready for playback
active(rig)
scene.unit_settings.system='METRIC'
scene.unit_settings.length_unit='METERS'
scene.render.fps=30
scene.sync_mode='FRAME_DROP'
scene.render.resolution_percentage=100
scene.render.resolution_x=768;scene.render.resolution_y=1080
scene.render.image_settings.file_format='PNG'
scene.render.filepath='//pilot.png'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_rotation=(Vector((0,0,0))-Vector((-.48,-1,.076))).to_track_quat('-Z','Y')
        space.region_3d.view_perspective='ORTHO'
        space.region_3d.view_location=Vector((0,0,.86))
        space.region_3d.view_distance=2.39
        space.overlay.show_overlays=False
        space.shading.type='SOLID';space.shading.color_type='TEXTURE';space.shading.light='FLAT'
        space.clip_start=.002
        space.shading.show_shadows=False;space.shading.show_cavity=False
        space.shading.background_type='VIEWPORT';space.shading.background_color=(.14,.15,.17)
for ob in objs:
    mat=ob.data.materials[0]
    nodes=mat.node_tree.nodes
    for n in nodes:n.select=False
    base=next(n for n in nodes if n.type=='TEX_IMAGE' and n.image.name.startswith('Paint'))
    nodes.active=base;base.select=True
bpy.ops.wm.save_as_mainfile(filepath=root+'/final/pilot.blend',compress=True,relative_remap=False)
