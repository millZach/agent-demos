# The source keeps editable parts. The game file batches the outfit into one draw.
C.preferences.filepaths.save_version=0
S.frame_set(1);aim(13,1,(0,568,416),886,600,960)
S.cycles.samples=24
S.render.filepath='//portrait.png'
S.tool_settings.use_keyframe_insert_auto=False
for area in C.screen.areas if C.screen else []:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.clip_start=.004;sp.clip_end=60
  sp.overlay.show_overlays=False
  sp.shading.type='SOLID';sp.shading.color_type='TEXTURE';sp.shading.light='STUDIO';sp.shading.studio_light='paint.sl'
  sp.shading.show_specular_highlight=False
  rv=sp.region_3d
  rv.view_distance=2.24;rv.view_location=P((0,575,418));rv.view_rotation=(-Vector((.31,-.99,.059))).to_track_quat('-Z','Y')
  rv.view_perspective='ORTHO'
if C.window:C.window.scene=S
S.name='Harbour pilot'
S.frame_end=28  # frame 29 is the duplicate contact key for glTF interpolation
arm.name='Harbour pilot'
arm['Gait']='In place, 24 fps, 28 intervals, 1.0152 m per cycle'
arm['Controls']='Rest Position for the reference pose. Portrait shape keys for eyelids and speech.'
for o in C.selected_objects:o.select_set(False)
arm.select_set(True);C.view_layer.objects.active=arm
for i in bpy.data.images:
 if i.packed_file:i.filepath='//'+os.path.basename(i.filepath)
bpy.ops.wm.save_as_mainfile(filepath=root+'final/pilot.blend',compress=True)
# Retain the full-resolution source paintings in Blender and package the runtime maps here.
for node in meshes[0].data.materials[0].node_tree.nodes:
 if node.type=='TEX_IMAGE':
  source=node.image
  label=source.name.split('.')[0]
  target=bpy.data.images.load(root+'work/'+label+'Lite.png')
  target.colorspace_settings.name=source.colorspace_settings.name
  target.pack()
  node.image=target
bpy.ops.object.select_all(action='DESELECT')
for o in meshes[1:]:o.select_set(True)
C.view_layer.objects.active=meshes[1]
bpy.ops.object.join()
body=C.view_layer.objects.active
body.name='Oilskin | Pilot';body.data.name='Pilot';meshes[0].name='Face | Pilot'
meshes=[meshes[0],body]
for ob in meshes:
 while len(ob.data.materials)>1:ob.data.materials.pop(index=len(ob.data.materials)-1)
 for f in ob.data.polygons:f.material_index=0
 import bmesh
 bm=bmesh.new();bm.from_mesh(ob.data)
 bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4],ngon_method="EAR_CLIP")
 bm.to_mesh(ob.data);bm.free();ob.data.update()
 ob.select_set(True)
arm.select_set(True);C.view_layer.objects.active=arm
for fc in act.layers[0].strips[0].channelbags[0].fcurves:
 for key in fc.keyframe_points:key.co.x-=1
 fc.update()
S.frame_start=0;S.frame_end=28;S.frame_set(0)
settings=dict(filepath=root+'final/pilot.glb',export_format='GLB',use_selection=True,
 export_cameras=False,export_lights=False,export_materials='EXPORT',
 export_animations=True,export_animation_mode='ACTIONS',export_frame_range=True,
 export_force_sampling=True,export_skins=True,export_yup=True,
 export_morph=True,export_morph_normal=True,export_normals=True,
 export_tangents=True,export_def_bones=False,export_all_influences=False,
 export_rest_position_armature=True,export_image_format='AUTO',
 export_optimize_animation_size=True,export_leaf_bone=False,export_extras=False)
ops=bpy.ops.export_scene.gltf
valid={p.identifier:p for p in ops.get_rna_type().properties}
for k in list(settings):
 if k not in valid: print('Unavailable',k);settings.pop(k)
print(ops(**settings))

