# Work file opens in colour, armature selected, with the frame range of the looping default action.
def project_camera():
 cam=bpy.data.objects.new('Portrait • orthographic',bpy.data.cameras.new('Portrait'))
 sc.collection.objects.link(cam);sc.camera=cam
 cam.location=C((134,-1250,319));cam.rotation_euler=(C((0,0,390))-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.type='ORTHO';cam.data.ortho_scale=2;cam.data.clip_start=.01
 sc.render.engine='CYCLES';sc.cycles.samples=10;sc.cycles.use_denoising=False
 sc.cycles.max_bounces=1;sc.cycles.transparent_max_bounces=40
 sc.render.resolution_x=1000;sc.render.resolution_y=1480
 sc.render.filepath='//kite.png'
 cam.hide_set(True)
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    spc=area.spaces.active;spc.clip_start=.008;spc.clip_end=99
    spc.overlay.show_overlays=False
    spc.shading.type='SOLID';spc.shading.color_type='TEXTURE';spc.shading.light='FLAT';spc.shading.show_backface_culling=True
    spc.shading.show_specular_highlight=False;spc.shading.show_cavity=False;spc.shading.show_object_outline=False
    spc.shading.background_type='VIEWPORT';spc.shading.background_color=(.49,.51,.54)
    rv=spc.region_3d;rv.view_location=C((0,0,385));rv.view_rotation=ang(87,0,24)
    rv.view_distance=2.51;rv.view_perspective='ORTHO'
   elif area.type=='DOPESHEET_EDITOR' and screen.name.startswith('Layout'):
    area.spaces.active.mode='ACTION'
    area.spaces.active.show_region_channels=False
   elif area.type=='PROPERTIES':area.spaces.active.context='DATA'
 for col,pattern in [('00  /  Body','root|pelvis|spine|chest|neck|head'),('10  /  Arms','upper_arm|forearm|clavicle|wrist|hand'),('20  /  Digits','thumb|index|middle|ring|little'),('30  /  Legs','thigh|shin|foot|toe'),('40  /  Hair','fringe|crest|nape|sweep'),('50  /  Equipment','pouch|reel|jacket|spindle')]:
  bc=rig.data.collections.new(col)
  for b in rig.data.bones:
   if re.match(pattern,b.name):bc.assign(b)
 rig['Walk']='In place • 24 fps • frames 0–24 • 1.098 m per second'
 rig['Hands']='0–12 Open   /   20–32 Fists   /   40–52 Point   /   60–72 Relax'
 rig['Facing']='-Y   /   Z up   /   metres'
def savework(path):
 useact(WA,0);rig.data.pose_position='POSE';rig.select_set(True);bpy.context.view_layer.objects.active=rig
 project_camera()
 for a,labels in [(WA,[(0,'L contact'),(3,'Down'),(6,'Pass'),(9,'Up'),(12,'R contact'),(15,'Down'),(18,'Pass'),(21,'Up'),(24,'Loop')]),(HA,[(0,'Open'),(20,'Fist'),(40,'Point'),(60,'Relax')])]:
  for f,k in labels:a.pose_markers.new(k).frame=f
  a.use_frame_range=True;a.frame_start=0;a.frame_end=24 if a==WA else 72
 WA.use_cyclic=True
 cycles_ink()
 # Save the node graph tidily for render work.
 for m in (mat,ink):
  for nd in m.node_tree.nodes:
   if nd.type=='NEW_GEOMETRY':nd.location=(-225,614)
   elif nd.type=='MIX_SHADER':nd.location=(401,223)
   elif nd.type=='BSDF_TRANSPARENT':nd.location=(150,-214)
   elif nd.type=='OUTPUT_MATERIAL':nd.location=(640,226)
 bpy.ops.wm.save_as_mainfile(filepath=path+'.blend',compress=True)
 for m in (mat,ink):
  t=m.node_tree
  output=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL');e=next(n for n in t.nodes if n.type=='BACKGROUND')
  t.links.new(e.outputs[0],output.inputs[0])
def glb(path):
 rig.data.pose_position='POSE';useact(WA,0)
 bpy.ops.object.select_all(action='DESELECT')
 for m in parts:
  if m!=F:m.obj.select_set(True)
 bpy.context.view_layer.objects.active=J.obj
 bpy.ops.object.join();J.obj.name='Kite • Outfit';J.obj.data.name='Kite • Body and gear'
 F.obj.select_set(True);rig.select_set(True)
 bpy.context.view_layer.objects.active=rig
 bpy.ops.export_scene.gltf(filepath=path+'.glb',export_format='GLB',use_selection=True,
  export_texcoords=True,export_normals=True,export_vertex_color='NONE',export_animations=True,export_animation_mode='ACTIONS',
  export_frame_range=False,export_force_sampling=True,export_rest_position_armature=True,export_skins=True,export_influence_nb=4,export_def_bones=False,
  export_optimize_animation_size=True,export_optimize_animation_keep_anim_armature=False,export_reset_pose_bones=True,export_current_frame=False,
  export_image_format='AUTO',export_morph=True,export_morph_normal=False,export_morph_animation=False,export_try_sparse_sk=True,export_cameras=False,export_lights=False)
dest=root+('/final/kite' if 'final' in args else '/work/test')
if 'blend' in args:savework(dest)
glb(dest)
# Put the locomotion action first for players that simply choose clip zero.
import json,struct
with open(dest+'.glb','rb') as src:
 header=src.read(12);n,tag=struct.unpack('<II',src.read(8))
 doc=json.loads(src.read(n));payload=src.read()
doc['animations'].sort(key=lambda a:0 if a['name']=='Walk' else 1)
data=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode()
data+=b' '*(-len(data)%4)
with open(dest+'.glb','wb') as sink:
 sink.write(struct.pack('<4sIIII',b'glTF',2,20+len(data)+len(payload),len(data),tag));sink.write(data);sink.write(payload)
