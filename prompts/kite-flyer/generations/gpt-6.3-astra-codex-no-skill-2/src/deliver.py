# Art file: independent editable pieces, backup actions, ready-to-play loop
bpy.context.preferences.filepaths.save_version=0
scene.name='Kite  |  Headwind'
scene.frame_end=24;scene.frame_set(1)
scene.view_settings.view_transform='Standard'
scene.cycles.samples=28
scene.cycles.use_denoising=True
scene.render.resolution_x=864;scene.render.resolution_y=1152;scene.render.resolution_percentage=100
scene.render.filepath='//kite_preview.png'
ca.type='ORTHO';ca.ortho_scale=2.06
camvec=Vector((-.41,-1,.056)).normalized()
camera.location=co((0,0,378))+camvec*5
camera.rotation_euler=(-camvec).to_track_quat('-Z','Y').to_euler()
camera.name='Look dev  |  Portrait';ob.name='Look dev  |  Key'
lighting=bpy.data.collections.new('Preview lighting')
scene.collection.children.link(lighting)
for obj in [ob,camera]:
 scene.collection.objects.unlink(obj);lighting.objects.link(obj)
 obj.hide_set(True)
# Texture visible in the file even with no external atlas
tx.image.filepath='//kite_basecolor.png'
rig.select_set(True);bpy.context.view_layer.objects.active=rig
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active
  sp.overlay.show_overlays=False
  sp.shading.type='SOLID'
  sp.shading.light='STUDIO';sp.shading.studio_light='paint.sl'
  sp.shading.show_specular_highlight=False
  sp.shading.color_type='TEXTURE'
  sp.shading.show_cavity=False
  sp.shading.show_object_outline=True
  sp.shading.object_outline_color=(.025,.011,.014)
  sp.shading.background_type='WORLD'
  sp.region_3d.view_distance=2.52
  sp.region_3d.view_location=(0,0,.918)
  sp.region_3d.view_rotation=Vector((.395,1,-.052)).to_track_quat('-Z','Y')
  sp.region_3d.view_perspective='ORTHO'
 if area.type=='DOPESHEET_EDITOR':
  area.ui_type='DOPESHEET'
  sp=area.spaces.active
  sp.mode='ACTION'
  sp.show_region_ui=False
  sp.dopesheet.show_only_selected=False
scene.world.color=(.27,.265,.25)
# internal guide travels with the Blender source
t=bpy.data.texts.new('Read me')
t.write("""KITE  /  HEADWIND

Walk is active. Play frames 1–24 at 24 fps. Frame 25 duplicates contact for export.
Choose Hands in the Action Editor and set the timeline end to 73 to play all four poses.
Open 1–13   /   Fists 21–33   /   Point 41–53   /   Relax 61–73
The rest position matches the reference sheet. Enable overlays to inspect the skeleton.
Skeleton, UVs, both actions, studio camera and packed colour map are included.
""")
bpy.ops.wm.save_as_mainfile(filepath=root+'final/kite.blend',compress=True)
# Combine the render meshes for one draw primitive in the shipping model
bpy.ops.object.select_all(action='DESELECT')
for obj in meshes:obj.select_set(True)
bpy.context.view_layer.objects.active=meshes[0]
bpy.ops.object.join()
body=meshes[0];body.name='Kite | Flyer';body.data.name='Kite | skinned surface'
rig.select_set(True)
bpy.context.view_layer.objects.active=rig
scene.frame_set(1)
print('exporting',len(body.data.loop_triangles),len(ad.bones))
bpy.ops.export_scene.gltf(filepath=root+'final/kite.glb',export_format='GLB',
 use_selection=True,export_animations=True,export_animation_mode='ACTIONS',
 export_anim_slide_to_zero=True,export_force_sampling=True,export_frame_range=False,
 export_reset_pose_bones=True,export_optimize_animation_size=True,export_optimize_animation_keep_anim_armature=False,
 export_skins=True,export_yup=True,export_rest_position_armature=True,export_image_format='AUTO',
 export_cameras=False,export_lights=False,export_tangents=False,export_materials='EXPORT')
# Walk is first for engines that auto-select the first animation in the file.
glbpath=root+'final/kite.glb'
with open(glbpath,'rb') as f:
 raw=f.read()
size=struct.unpack_from('<I',raw,12)[0]
doc=json.loads(raw[20:20+size])
assert sorted(c['name'] for c in doc['animations'])==['Hands','Walk']
doc['animations'].sort(key=lambda a:a['name']!='Walk')
header=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode()
header+=b' '*(-len(header)%4)
binary=raw[20+size:]
with open(glbpath,'wb') as f:
 f.write(struct.pack('<4sIII4s',b'glTF',2,20+len(header)+len(binary),len(header),b'JSON'))
 f.write(header);f.write(binary)
