import json,struct
prefix='work/stress' if 'stress' in args else ('final/pilot' if 'final' in args else 'work/pilot')
sc.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.overlay.show_overlays=False
        sp.shading.type='SOLID';sp.shading.color_type='TEXTURE';sp.shading.light='STUDIO'
        sp.shading.studio_light='paint.sl'
        sp.region_3d.view_distance=2.26
        sp.region_3d.view_location=(0,0,.86)
        sp.region_3d.view_rotation=Euler((radians(86),0,radians(-25)),'XYZ').to_quaternion()
        sp.region_3d.view_perspective='ORTHO'
        sp.clip_start=.00625
    if area.type=='PROPERTIES':area.spaces.active.context='DATA'
bpy.context.preferences.filepaths.save_version=0
sc.sync_mode='FRAME_DROP'
obj.show_in_front=True
for x in bpy.data.materials:
    if x.use_nodes:
        for n in x.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image.name.startswith('Pigment'):x.node_tree.nodes.active=n
if 'stress' not in args:
    sc.world=bpy.data.worlds.new('Daylight')
    sc.world.color=(.64,.64,.64)
    sc.view_settings.view_transform='Standard'
    exec(open('studio.py').read())
    bpy.ops.wm.save_as_mainfile(filepath=P(prefix+'.blend'),compress=True)
if 'stress' not in args:
    for light in list(studio.objects):bpy.data.objects.remove(light,do_unlink=True)
if 'compact' in args:
    bpy.ops.object.select_all(action='DESELECT')
    for o in allmeshes[1:]:o.select_set(True)
    bpy.context.view_layer.objects.active=allmeshes[1]
    bpy.ops.object.join()
    allmeshes[1].name=allmeshes[1].data.name="Pilot | Outfit and body"
    bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=P(prefix+'.glb'),export_format='GLB',export_texcoords=True,export_normals=True,export_tangents=True,export_skins=True,export_morph=True,export_morph_normal=True,export_morph_animation=False,export_animations=True,export_animation_mode='ACTIONS',export_anim_slide_to_zero=True,export_frame_range=False,export_rest_position_armature=True,export_optimize_animation_size=True,export_optimize_animation_keep_anim_armature=False,export_frame_step=1,export_force_sampling=True,export_yup=True,export_cameras=False,export_lights=False)
with open(P(prefix+'.glb'),'rb') as f:
    f.seek(12);size=struct.unpack('<I',f.read(4))[0];f.read(4)
    js=json.loads(f.read(size))
print('GLB',sum(js['accessors'][p['indices']]['count']//3 for m in js['meshes'] for p in m['primitives']),'TRIANGLES',len(js['skins']), 'skins',len(js['skins'][0]['joints']),'bones')
print('materials',js['materials'],'images',js['images'])
for a in js.get('animations',[]):print('Clip',a['name'],len(a['channels']),js['accessors'][a['samplers'][0]['input']])

