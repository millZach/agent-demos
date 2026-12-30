# Package the native source scene before adding any review cameras.
sc.name='Shipwright'
ar.pose_position='POSE'
bind(walk,1)
for act in bpy.data.actions:
    act.use_fake_user=True
    print('ACTION',act.name,list(act.frame_range),len(act.slots))
for g,words in [('Body',('Root','Pelvis','Spine','Chest','Neck','Head','Clavicle','Thigh','Shin','UpperArm','Forearm','Hand','Foot','Toe')),('Fingers',('Thumb','Index','Middle','Ring','Little')),('Expression',('Jaw','Eye','Lid')),('Secondary',('Braid','Mallet','Chisels','Apron','Hem')),('Twist helpers',('ArmTurn','WristHalf'))]:
    coll=ar.collections.new(g)
    for b in ar.bones:
        if b.name.startswith(words):
            coll.assign(b)
            b.color.palette={'Body':'THEME04','Fingers':'THEME03','Expression':'THEME02','Secondary':'THEME09','Twist helpers':'THEME13'}[g]
    if g=='Twist helpers':coll.is_visible=False
sc.frame_start=1;sc.frame_end=24
for f,k in posekeys[::2]:
    handaction.pose_markers.new(k.title()).frame=f
for f,tag in [(1,'L • strike'),(7,'Pass'),(13,'R • strike'),(19,'Pass'),(25,'Loop')]:walk.pose_markers.new(tag).frame=f
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.region_3d.view_distance=2.73;space.region_3d.view_location=(0,0,.88);space.region_3d.view_rotation=Euler((math.pi*.49,0,.24),'XYZ').to_quaternion();space.region_3d.view_perspective='ORTHO'
            space.shading.type='SOLID';space.shading.light='STUDIO';space.shading.color_type='TEXTURE';space.shading.studio_light='paint.sl';space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
            space.overlay.show_overlays=False
        if area.type=='DOPESHEET_EDITOR' and screen.name in {'Layout','Animation'}:
            area.spaces.active.mode='ACTION'
sc.view_settings.view_transform='Standard'
bpy.context.preferences.filepaths.save_version=0
bpy.context.view_layer.objects.active=arm;arm.select_set(True)
if 'stress' not in args:
    exec(compile(open("display.py").read(),"display.py","exec"))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('final/woman.blend'),compress=True)
    sc.camera=None
    for obj in list(preview_collection.objects):bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.collections.remove(preview_collection)
if 'stress' not in args or 'merged' in args:
    # Single skinned draw per material in the runtime copy. Leave the source sewn in pieces.
    bpy.ops.object.select_all(action='DESELECT')
    allmesh=[o for o in sc.objects if o.type=='MESH']
    for o in allmesh:o.select_set(True)
    combined=allmesh[0];bpy.context.view_layer.objects.active=combined
    bpy.ops.object.join()
    combined.name='Shipwright | body and kit'
    combined.data.name='Shipwright'
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
fn='tmp/diagnostic.glb'  if 'stress' in args else 'final/woman.glb'
bpy.ops.export_scene.gltf(filepath=os.path.abspath(fn),export_format='GLB',export_skins=True,export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_bake_animation=True,export_anim_slide_to_zero=True,export_frame_range=False,export_anim_single_armature=True,export_yup=True,export_tangents=True,export_all_influences=False,export_optimize_animation_size=True,export_morph=False,export_cameras=False,export_lights=False)
