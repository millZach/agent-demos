from core import *
def artist_scene(arm):
 sc=bpy.context.scene
 sc.render.engine='CYCLES'
 sc.cycles.samples=5;sc.cycles.use_denoising=False;sc.cycles.max_bounces=1;sc.cycles.transparent_max_bounces=32
 sc.render.resolution_percentage=100;sc.render.resolution_x=900;sc.render.resolution_y=1360
 sc.render.image_settings.file_format='PNG';sc.render.fps=24
 sc.view_settings.view_transform='Standard'
 sc.world=bpy.data.worlds.new('Warm white');sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.715,.708,.708,1)
 camera=bpy.data.objects.new('Turntable',bpy.data.cameras.new('Turntable'));sc.collection.objects.link(camera)
 target=Vector((0,0,.925));camera.location=(-2.18,-4.35,1.36);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
 camera.data.type='ORTHO';camera.data.ortho_scale=2.025;camera.data.lens=75;sc.camera=camera
 sc.render.filepath='//kite-proof.png'
 arm.data.show_names=False;arm.show_in_front=True
 for n in ['Body','Left hand','Right hand','Expression','Secondary']:
  arm.data.collections.new(n)
 for b in arm.data.bones:
  n=b.name
  grp='Body'
  if n.split('.')[0][-1].isdigit():grp='Left hand' if n.endswith('L') else 'Right hand'
  if n.startswith(('Gaze','Lid','Jaw')):grp='Expression'
  if n.startswith(('Fringe','Locks','Nape','Reel','Spindle','Satchel')):grp='Secondary'
  for coll in list(b.collections):coll.unassign(b)
  arm.data.collections[grp].assign(b)
  b.color.palette={'Body':'THEME04','Left hand':'THEME03','Right hand':'THEME01','Secondary':'THEME09','Expression':'THEME06'}[grp]
 arm['Walk']='In place, 24 fps, 1–25 inclusive. Advance 1.20 m/s.'
 arm['Hands']='Open 1–13  •  Fists 19–31  •  Point 37–49  •  Relax 55–67'
 arm['Facial controls']='Lid bones • local Y scale to 0.001 to blink. Jaw • global X up to 12 degrees.'
 sc.frame_start=1;sc.frame_end=24;sc.frame_set(1)
 for a in bpy.data.actions:
  a.use_frame_range=True;a.frame_start=1;a.frame_end={'Hands':67,'Walk':25,'Range test':7}[a.name]
 for screen in bpy.data.screens:
  for ar in screen.areas:
   if ar.type=='VIEW_3D':
    v=ar.spaces.active
    v.region_3d.view_perspective='ORTHO';v.region_3d.view_rotation=Quaternion((0,0,1),radians(-17))@Quaternion((1,0,0),radians(87))
    v.region_3d.view_location=target;v.region_3d.view_distance=2.55
    v.shading.type='SOLID';v.shading.light='FLAT';v.shading.color_type='TEXTURE';v.shading.show_backface_culling=True
    v.shading.show_shadows=False;v.shading.show_cavity=False;v.shading.show_specular_highlight=False
    v.shading.background_type='VIEWPORT';v.shading.background_color=(.33,.326,.33);v.overlay.show_overlays=False
    v.clip_start=.005;v.clip_end=100
   elif ar.type=='DOPESHEET_EDITOR' and screen.name=='Animation' and ar.ui_type!='TIMELINE':ar.spaces.active.mode='ACTION'
 for mat in bpy.data.materials:
  if not mat.node_tree:continue
  n=mat.node_tree.nodes;L=mat.node_tree.links.new
  im=next((i for i in n if i.type=='TEX_IMAGE'),None)
  if not im:continue
  # Give the working file the same behavior in Cycles as the backface-culled game skin.
  out=next(i for i in n if i.type=='OUTPUT_MATERIAL')
  out.location=(540,80)
  for node in list(n):
   if node.type=='BACKGROUND':n.remove(node)
  im.location=(-530,32)
  em=n.new('ShaderNodeEmission');em.location=(-90,32)
  mix=n.new('ShaderNodeMixShader');mix.location=(272,75)
  geo=n.new('ShaderNodeNewGeometry');geo.location=(-90,430)
  trans=n.new('ShaderNodeBsdfTransparent');trans.location=(-90,-144)
  L(im.outputs[0],em.inputs[0]);L(geo.outputs['Backfacing'],mix.inputs[0]);L(em.outputs[0],mix.inputs[1]);L(trans.outputs[0],mix.inputs[2]);L(mix.outputs[0],out.inputs[0])
  n.active=im
 for obj in sc.objects:obj.select_set(False)
 arm.select_set(True);bpy.context.view_layer.objects.active=arm
 arm.data.bones.active=arm.data.bones['Pelvis']
def runtime_mesh(arm):
 sc=bpy.context.scene
 for mat in bpy.data.materials:
  if not mat.node_tree:continue
  n=mat.node_tree.nodes;L=mat.node_tree.links.new
  im=next((i for i in n if i.type=='TEX_IMAGE'),None)
  if not im:continue
  out=next(i for i in n if i.type=='OUTPUT_MATERIAL')
  for node in list(n):
   if node.type not in ['TEX_IMAGE','OUTPUT_MATERIAL']:n.remove(node)
  bs=n.new('ShaderNodeBackground');L(im.outputs[0],bs.inputs[0]);L(bs.outputs[0],out.inputs[0])
 bpy.ops.object.select_all(action='DESELECT')
 meshes=sorted([o for o in sc.objects if o.type=='MESH'],key=lambda o:o.name)
 for o in meshes:o.select_set(True)
 bpy.context.view_layer.objects.active=meshes[0]
 bpy.ops.object.join()
 obj=bpy.context.object;obj.name='Kite • skinned';obj.data.name='Kite'
 print('glb materials',list(s.name for s in obj.material_slots))
def deliver(arm,path,save=True):
 artist_scene(arm)
 if save:
  bpy.context.preferences.filepaths.save_version=0
  bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path+'.blend'),compress=True)
 runtime_mesh(arm)
 export(path,False)
