import bpy,os,sys,pickle,math
from mathutils import Vector,Matrix,Quaternion
from math import pi,cos,sin,radians
from pathlib import Path
home=Path('/path/to/build')
args=sys.argv[sys.argv.index('--')+1:]
os.chdir(home)
S=.00225
def pos(p):return Vector((p[0]*S,p[1]*S,(784-p[2])*S))
def delta(p):return Vector((p[0]*S,p[1]*S,-p[2]*S))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24
sc.frame_start=1;sc.frame_end=48
sc.unit_settings.system='METRIC'
bpy.context.preferences.edit.use_global_undo=False
bpy.context.preferences.filepaths.save_version=0
obj=bpy.data.objects;link=sc.collection.objects.link
def select(o):
 bpy.ops.object.select_all(action='DESELECT')
 o.select_set(True);bpy.context.view_layer.objects.active=o
def create():
 global model,rig,B,arm
 vs,fs,uv,weights,B=pickle.load(open('work/model.dat','rb'))
 mesh=bpy.data.meshes.new('Caulker • game topology')
 mesh.from_pydata([pos(v) for v in vs],[],fs);mesh.update()
 print('mesh',len(vs),len(fs),'invalid',mesh.validate(verbose=False))
 lay=mesh.uv_layers.new(name='Workshop')
 lay.uv.foreach_set('vector',[a for pair in uv for a in pair])
 mesh.polygons.foreach_set("use_smooth",[True]*len(mesh.polygons))
 model=obj.new('Mara • Shipwright',mesh);link(model)
 mat=bpy.data.materials.new('Shipyard   /   skin • sailcloth • brass')
 mesh.materials.append(mat);mat.use_nodes=True;mat.use_backface_culling=False
 tree=mat.node_tree
 shader=tree.nodes.get('Principled BSDF');shader.location=(20,460);shader.inputs['Specular IOR Level'].default_value=.255
 tree.nodes.get('Material Output').location=(360,460)
 def add(nt,x,y):
  q=tree.nodes.new(nt);q.location=(x,y);return q
 def image(name,x,y):
  n=add('ShaderNodeTexImage',x,y)
  img=bpy.data.images.load(str(home/'work'/(name+'.png')))
  if name!='Albedo':img.colorspace_settings.name='Non-Color'
  n.image=img;n.label=name;img.pack()
  return n
 connect=tree.links.new
 base=image('Albedo',-590,460)
 connect(base.outputs[0],shader.inputs['Base Color'])
 normal=add('ShaderNodeNormalMap',-245,-225)
 connect(image('Grain',-590,-225).outputs[0],normal.inputs['Color'])
 connect(normal.outputs[0],shader.inputs['Normal'])
 sep=add('ShaderNodeSeparateColor',-245,125)
 connect(image('Finish',-590,125).outputs[0],sep.inputs[0])
 connect(sep.outputs['Green'],shader.inputs['Roughness'])
 connect(sep.outputs['Blue'],shader.inputs['Metallic'])
 aoout=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
 aoout.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
 occlusion=add('ShaderNodeGroup',4,-433);occlusion.node_tree=aoout
 connect(sep.outputs['Red'],occlusion.inputs['Occlusion'])
 arm=bpy.data.armatures.new('Shipwright  •  skeleton')
 rig=obj.new('Mara',arm);link(rig);select(rig)
 bpy.ops.object.mode_set(mode='EDIT')
 for n,(h,t,p) in B.items():
  b=arm.edit_bones.new(n)
  b.head,b.tail=pos(h),pos(t)
  b.use_deform=True
 for n,(h,t,p) in B.items():
  if p:arm.edit_bones[n].parent=arm.edit_bones[p]
 bpy.ops.object.mode_set(mode='OBJECT');arm.display_type='STICK';arm.show_names=False
 families=['Core','Arms • L','Arms • R','Digits • L','Digits • R','Legs','Apron and tools','Braid']
 cols={k:arm.collections.new(k) for k in families}
 for n in B:
  b=arm.bones[n]
  prefix=n.split('.')[0]
  if prefix in ['Thumb','Index','Middle','Ring','Little']:fam='Digits • '+n[-1]
  elif prefix in ['Clavicle','UpperArm','Forearm','Twist','Hand']:fam='Arms • '+n[-1]
  elif prefix in ['Thigh','Shin','Foot','Toe']:fam='Legs'
  elif prefix in ['ApronFront','ApronBack','Mallet','Pouch']:fam='Apron and tools'
  elif prefix=='Braid':fam='Braid'
  else:fam='Core'
  for col in list(b.collections):col.unassign(b)
  cols[fam].assign(b)
  b.color.palette=['THEME09','THEME04','THEME02','THEME04','THEME02','THEME03','THEME07','THEME06'][families.index(fam)]
 for col in list(arm.collections):
  if len(col.bones)==0:arm.collections.remove(col)
 model.parent=rig
 for n in B:model.vertex_groups.new(name=n)
 for i,w in enumerate(weights):
  for n,wt in w:model.vertex_groups[n].add([i],wt,'REPLACE')
 mod=model.modifiers.new('Skin   /   linear','ARMATURE');mod.object=rig
 if os.path.isfile('motion.py'):exec(compile(open('motion.py').read(),'motion.py','exec'),globals())
 mesh.calc_loop_triangles()
 print('Actual triangles',len(mesh.loop_triangles),'mesh objects',len(obj))
def save():
 select(rig)
 rig.show_in_front=True
 for ac in bpy.data.actions:
  ac.use_frame_range=True;ac.frame_start=1;ac.frame_end=27 if ac.name=='Walk' else 73
  ac.use_cyclic=ac.name=='Walk'
  for layer in ac.layers:
   for strip in layer.strips:
    for bag in strip.channelbags:
     for curve in bag.fcurves:
      for point in curve.keyframe_points:point.interpolation='LINEAR'
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='DOPESHEET_EDITOR' and screen.name=='Layout':
    actionspace=area.spaces.active
    actionspace.ui_mode='ACTION'
    actionspace.show_pose_markers=True
   if area.type=='VIEW_3D':
    space=area.spaces.active
    space.overlay.show_extras=False;space.overlay.show_relationship_lines=False;space.overlay.show_bones=screen.name.startswith("Animation");space.overlay.show_floor=False
    space.clip_start=.001
    space.shading.type='SOLID';space.shading.color_type='TEXTURE';space.shading.light='STUDIO'
    space.shading.studio_light='paint.sl'
    space.shading.show_specular_highlight=False
    space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
    space.shading.cavity_ridge_factor=.37;space.shading.cavity_valley_factor=.71
    space.shading.show_object_outline=False
    space.shading.background_type='VIEWPORT';space.shading.background_color=(.22,.23,.25)
    space.overlay.show_cursor=False
    space.overlay.show_axis_x=False;space.overlay.show_axis_y=False;space.overlay.show_axis_z=False
    space.overlay.show_ortho_grid=False
    space.region_3d.view_rotation=Quaternion((0,0,1),radians(-15))@Quaternion((1,0,0),pi/2)
    space.region_3d.view_location=pos((0,0,399))
    space.region_3d.view_distance=2.16;space.region_3d.view_perspective='ORTHO'
 bpy.ops.wm.save_as_mainfile(filepath=str(home/'final/woman.blend'),compress=True)
 import bmesh
 orig=model.data;model.data=orig.copy()
 bm=bmesh.new();bm.from_mesh(model.data)
 bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4],ngon_method="BEAUTY")
 bm.to_mesh(model.data);bm.free();model.data.update()
 bpy.ops.export_scene.gltf(filepath=str(home/'final/woman.glb'),export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,export_anim_slide_to_zero=True,export_force_sampling=True,export_optimize_animation_size=True,export_rest_position_armature=True,export_skins=True,export_materials='EXPORT',export_image_format='AUTO',export_yup=True,export_cameras=False,export_lights=False,export_tangents=True)
 tmp=model.data;model.data=orig;bpy.data.meshes.remove(tmp)
def studio():
 global cam
 sc.render.engine='CYCLES';sc.cycles.samples=7 if 'fine' not in args else 24
 sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=1
 sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.05;sc.render.use_persistent_data=True
 cp=bpy.context.preferences.addons['cycles'].preferences
 cp.compute_device_type='OPTIX';cp.get_devices()
 for d in cp.devices:d.use=(d.type=='OPTIX')
 sc.cycles.device='GPU'
 sc.render.film_transparent=False
 sc.view_settings.view_transform='Standard'
 sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
 w=bpy.data.worlds.new('Slipway');w.use_nodes=True;sc.world=w
 nd=w.node_tree.nodes
 bg=nd.get('Background');bg.inputs[0].default_value=(.77,.799,.84,1);bg.inputs[1].default_value=.65
 rays=nd.new('ShaderNodeLightPath');mx=nd.new('ShaderNodeMixShader')
 plate=nd.new('ShaderNodeBackground');plate.inputs[0].default_value=(.665,.647,.638,1)
 for f,t in [(rays.outputs[0],mx.inputs[0]),(bg.outputs[0],mx.inputs[1]),(plate.outputs[0],mx.inputs[2]),(mx.outputs[0],nd.get('World Output').inputs[0])]:w.node_tree.links.new(f,t)
 cam=obj.new('Lookdev',bpy.data.cameras.new('Review'));link(cam);sc.camera=cam
 def light(x,y,z,power,size,col):
  l=bpy.data.lights.new('Softbox','AREA');l.energy=power;l.shape='DISK';l.size=size;l.color=col
  o=obj.new('Softbox',l);link(o);o.location=(x,y,z)
  o.rotation_euler=(Vector((0,0,1.13))-o.location).to_track_quat('-Z','Y').to_euler()
 light(-2.25,-3.05,3.45,183,3.1,(1,.94,.89))
 light(2.9,-2.1,2,89,3.5,(.89,.95,1))
 light(1.55,2.0,3.1,170,2.7,(1,.96,.89))
def shot(name,yaw=0,target=(0,0,392),width=500,res=(478,800),pitch=0,persp=False):
 q=radians(yaw);p=radians(pitch)
 direction=Vector((sin(q)*cos(p),-cos(q)*cos(p),sin(p)))
 cam.location=pos(target)+direction*(S*width*(2.15 if persp else 4.2))
 cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
 cam.data.type='PERSP' if persp else 'ORTHO'
 cam.data.lens=77.4
 cam.data.ortho_scale=S*width*max(res)/res[0]
 if persp:cam.location=pos(target)+direction*(cam.data.ortho_scale*2.15)
 cam.data.clip_start=.0001;cam.data.clip_end=100
 sc.render.resolution_x,sc.render.resolution_y=res;sc.render.resolution_percentage=100
 sc.render.filepath=str(home/'checks'/(name+'.png'))
 bpy.ops.render.render(write_still=True)
def action(a,f):
 rig.animation_data.action=bpy.data.actions[a]
 rig.animation_data.use_nla=False
 if 'glb' in args:f-=1
 sc.frame_set(f);bpy.context.view_layer.update()
if 'load' in args:
 bpy.ops.wm.open_mainfile(filepath=str(home/'final/woman.blend'))
 sc=bpy.context.scene;rig=bpy.data.objects['Mara'];model=bpy.data.objects['Mara • Shipwright']
elif 'glb' in args:
 bpy.ops.import_scene.gltf(filepath=str(home/'final/woman.glb'))
 rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');model=max((o for o in sc.objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
 print('Import',rig,model,len(model.data.polygons),list(bpy.data.actions.keys()))
else:
 create()
 if 'export' in args:save()
obj=bpy.data.objects;link=sc.collection.objects.link
if "fingers" in args:exec(compile(open("checkhands.py").read(),"checkhands.py","exec"),globals())
if "analyze" in args:exec(compile(open("inspect_motion.py").read(),"inspect_motion.py","exec"),globals())
if "rest" in args:rig.data.pose_position='REST'
studio()
if 'portrait' in args:
 for key,q in [('head',0),('profile',90),('quarter',-42),('nape',159)]:shot(key,q,(0,-2,78),163,(626,577),3 if q==-42 else 0,q==-42)
if 'body' in args:
 for key,q in [('front',0),('side',90),('back',180),('three',-41)]:shot(key,q,(0,0,395),477 if q!=90 else 359,(553,930) if q!=90 else (418,930),4 if q==-41 else 0,q==-41)
if 'top' in args:shot('top',0,(0,0,400),484,(920,506),89.99)
if 'chest' in args:
 for key,q in [('bib',0),('straps',-153),('jacket',47)]:shot(key,q,(0,0,235),327,(777,685),6 if q==47 else 0)
if os.path.isfile('test.py'):exec(compile(open('test.py').read(),'test.py','exec'),globals())

