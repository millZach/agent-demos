import bpy,sys,os,pickle,math,mathutils,numpy as np
from mathutils import Vector,Matrix,Quaternion,Euler
from math import sin,cos,pi,radians
root='/path/to/pilot/'
os.chdir(root)
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
C=bpy.context;S=C.scene
S.render.fps=24
S.unit_settings.system='METRIC'
S.view_settings.view_transform='Standard'
S.render.image_settings.file_format='PNG'
S.render.image_settings.color_mode='RGB'
S.render.resolution_percentage=100
S.render.engine='CYCLES'
S.cycles.samples=5
S.cycles.max_bounces=2
S.cycles.diffuse_bounces=1
S.cycles.glossy_bounces=1
S.cycles.use_denoising=True
unit=.00216
def P(p):
 x,y,h=p;return Vector((x*unit,(y-580)*unit,(822-h)*unit))
def dir3(q):
 x,y,h=q;return Vector((x,y,-h))
def section(name):
 c=bpy.data.collections.new(name);S.collection.children.link(c);return c
def object_in(col,name,data):
 ob=bpy.data.objects.new(name,data);col.objects.link(ob);return ob
def material():
 mat=bpy.data.materials.new('The pilot   /   Salt patina')
 mat.use_nodes=True;mat.use_backface_culling=False
 tree=mat.node_tree;n=tree.nodes
 bs=n.get('Principled BSDF');bs.location=(100,160);n['Material Output'].location=(480,160)
 bs.inputs['Specular IOR Level'].default_value=.24
 def make(name,xy,label=''):
  nd=n.new(name);nd.location=xy;nd.label=label;return nd
 def link(a,x,b,y):tree.links.new(a.outputs[x],b.inputs[y])
 def image(name,loc,label):
  im=bpy.data.images.load(root+'work/'+name+'.png')
  if name!='paint':im.colorspace_settings.name='Non-Color'
  im.pack()
  t=make('ShaderNodeTexImage',loc,label);t.image=im
  return t
 paint=image('paint',(-690,370),'Painted colour')
 fin=image('finish',(-690,50),'Occlusion   •   Roughness   •   Metal')
 normal=image('relief',(-690,-270),'Fine relief')
 nm=make('ShaderNodeNormalMap',(-300,-290));nm.inputs['Strength'].default_value=.82
 split=make('ShaderNodeSeparateColor',(-325,15))
 link(paint,'Color',bs,'Base Color');link(normal,'Color',nm,'Color');link(nm,'Normal',bs,'Normal');link(fin,'Color',split,'Color')
 link(split,'Green',bs,'Roughness');link(split,'Blue',bs,'Metallic')
 group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
 group.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
 group.nodes.new('NodeGroupInput')
 occ=make('ShaderNodeGroup',(-65,-590));occ.node_tree=group;link(split,'Red',occ,'Occlusion')
 return mat
def construct():
 global obs,bones,arm,meshes
 obs,bones,charts,sz=pickle.load(open('work/pilot.dat','rb'))
 col=section('Harbour pilot')
 mat=material();meshes=[]
 for name,q in obs.items():
  data=bpy.data.meshes.new(name);ob=object_in(col,name,data);meshes.append(ob)
  data.from_pydata([P(p) for p in q['p']],[],q['f'])
  data.materials.append(mat)
  data.update()
  data.polygons.foreach_set('use_smooth',[True]*len(data.polygons))
  uv=data.uv_layers.new(name='Paint')
  arr=[]
  for m,us in zip(q['m'],q['uv']):
   x,y,w,h=charts[m]
   arr.extend([((x+.5+i*(w-1))/sz,1-(y+.5+j*(h-1))/sz) for i,j in us])
  uv.data.foreach_set('uv',np.array(arr,dtype='f').ravel())
  if q['keys']:
   ob.shape_key_add(name='Basis')
   for key,ds in q['keys'].items():
    block=ob.shape_key_add(name=key,from_mix=False);block.value=0
    for i,d in ds.items():block.data[i].co+=dir3(d)*unit
  if data.validate(verbose=True):print('Repaired',name)
  data.update()
 if 'rig' in args:
  exec(compile(open('work/rig.py').read(),'rig.py','exec'),globals())
def studio():
 global cam
 col=section('Portrait studio   /   excluded from export')
 world=S.world=bpy.data.worlds.new('Daylight')
 world.use_nodes=True;t=world.node_tree;n=t.nodes
 bg=n.get('Background');bg.inputs[0].default_value=(.72,.735,.76,1);bg.inputs[1].default_value=.84
 lp=n.new('ShaderNodeLightPath');mix=n.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(.72,.735,.76,1);mix.inputs[2].default_value=(.78,.78,.8,1)
 t.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);t.links.new(mix.outputs[0],bg.inputs[0])
 lamp_target=P((0,567,350))
 for name,p,energy,colr,siz in [('Softbox',(-2.8,-3.6,4.5),148,(1,.96,.91),3.2),('Sea light',(2.3,-1.8,2.7),54,(.86,.94,1),2.8),('Sky rim',(1.7,2.4,3.7),140,(1,.98,.91),2.3)]:
  l=bpy.data.lights.new(name,'AREA');l.energy=energy;l.shape='DISK';l.size=siz;l.color=colr
  o=object_in(col,name,l);o.location=p;o.rotation_euler=(lamp_target-o.location).to_track_quat('-Z','Y').to_euler()
 data=bpy.data.cameras.new('Look development');cam=S.camera=object_in(col,'Look development',data)
 data.type='ORTHO';data.clip_start=.01
 col.hide_viewport=True
def aim(yaw=0,tilt=0,at=(0,574,420),height=854,w=540,h=960):
 S.render.resolution_x=w;S.render.resolution_y=h
 a,b=radians(yaw),radians(tilt);v=Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))
 cam.location=P(at)+v*4;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=unit*height*max(w/h,1)
def shot(name,*params,**kw):
 aim(*params,**kw)
 S.render.filepath=root+'checks/'+name+'.png'
 bpy.ops.render.render(write_still=True)
if 'read' in args:
 bpy.ops.import_scene.gltf(filepath=root+'final/pilot.glb')
 arm=next(o for o in S.objects if o.type=='ARMATURE')
 meshes=[o for o in S.objects if o.type=='MESH']
 S.frame_set(1)
else:construct()
studio()
aim()
if 'save' in args:exec(compile(open('work/save.py').read(),'save.py','exec'),globals())
if 'rest' in args:arm.data.pose_position='REST';C.view_layer.update()
if 'test' in args:exec(compile(open('work/test.py').read(),'test.py','exec'),globals())
for flag in args:
 if flag.startswith('face'):
  a=int(flag[4:]);shot(flag,a,0,(0,556,66),114,680,720)
 if flag.startswith('body'):
  a=int(flag[4:]);shot(flag,a,0,(0,574,420),856,576,1024)

