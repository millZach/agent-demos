# Authoring scene. Packed paint atlas, separate named sections for editing.
sc.frame_start=1;sc.frame_end=24;sc.frame_set(1)
sc.render.engine='CYCLES'
sc.cycles.samples=16;sc.cycles.use_denoising=False
sc.cycles.transparent_max_bounces=56
sc.render.fps=24
sc.render.filepath='//heroine-preview.png'
aim(-17,4,(0,0,456),933,(864,1536))
cam.hide_set(True)
rig['Model']='Marigold'
rig['Playback']='Walk in place • 24 fps • frames 1–24. Frame 25 repeats frame 1.'
rig['Editing']='Show overlays, then enter Pose Mode. For the A-pose use Armature > Rest Position.'
rig['Forward']='-Y. Estimated matching travel 1.04 metres / second.'
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  space=area.spaces.active
  space.region_3d.view_distance=2.3
  space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
  space.region_3d.view_location=point((0,0,459))
  space.region_3d.view_perspective='ORTHO'
  space.overlay.show_overlays=False
  space.shading.type='MATERIAL'
  space.shading.use_scene_world=True
  space.shading.studiolight_background_alpha=1
  space.shading.show_backface_culling=True
  space.clip_start=.01
 if area.type=='PROPERTIES':
  area.spaces.active.context='DATA'
active(rig)
sc.name='Marigold    /    Walk'
outbase='final/heroine' if 'final' in args else 'tests/fixture'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(outbase+'.blend'),compress=True)
# Batch opaque surfaces and keep linework separate.
active(obs[0])
for o in obs:
 if o.name.startswith('15'):continue
 o.select_set(True)
bpy.ops.object.join()
hero=bpy.context.object;hero.name='Marigold'
hero.data.name=hero.name
if 'ink' in args:outline.name='Silhouette'
# Unlit glTF
def unlit(m):
 t=m.node_tree
 out=next(z for z in t.nodes if z.type=='OUTPUT_MATERIAL')
 tex=next((z for z in t.nodes if z.type=='TEX_IMAGE'),None)
 background=t.nodes.new('ShaderNodeBackground')
 if tex:t.links.new(tex.outputs[0],background.inputs[0])
 else:background.inputs[0].default_value=(*tuple(m.diffuse_color[:3]),1)
 t.links.new(background.outputs[0],out.inputs[0])
unlit(paint)
if 'ink' in args:unlit(outline.data.materials[0])
active(rig);hero.select_set(True)
if 'ink' in args:outline.select_set(True)
print('glTF properties',list(bpy.ops.export_scene.gltf.get_rna_type().properties.keys()))
bpy.ops.export_scene.gltf(filepath=os.path.abspath(outbase+'.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=True,export_anim_slide_to_zero=True,export_skins=True,export_texcoords=True,export_all_influences=False,export_animation_mode='ACTIONS',export_frame_range=False,export_force_sampling=True,export_materials='EXPORT',export_cameras=False,export_lights=False,export_extras=False,export_apply=False,export_image_format='AUTO')
