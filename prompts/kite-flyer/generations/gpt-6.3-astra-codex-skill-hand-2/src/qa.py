import os,sys
os.chdir('/path/to/kite')
sys.path.insert(0,os.path.abspath('src'))
sys.dont_write_bytecode=True
from build import *
source=os.path.abspath('final/kite.glb' if 'final' in args else 'check/proof.glb')
bpy.ops.import_scene.gltf(filepath=source,import_shading='NORMALS')
for m in bpy.data.materials:
 if m.node_tree and any(n.type=='OUTPUT_MATERIAL' for n in m.node_tree.nodes):
  print(m.name,m.use_backface_culling,[n.type for n in m.node_tree.nodes]);cull(m)
rig=next(o for o in scene.objects if o.type=='ARMATURE')
cam=frame()
def select(name='',f=1):
 rig.data.pose_position='POSE' if name else 'REST'
 if name:
  act=next(a for a in bpy.data.actions if name in a.name)
  rig.animation_data_create()
  rig.animation_data.action=act;rig.animation_data.action_slot=act.slots[0]
 scene.frame_set(int(f)-1,subframe=f%1)
 bpy.context.view_layer.update()
def points(obj):
 dep=bpy.context.evaluated_depsgraph_get()
 m=obj.evaluated_get(dep);p=np.empty(len(m.data.vertices)*3,'f');m.data.vertices.foreach_get('co',p);w=A(m.matrix_world)
 return screen(p.reshape(-1,3)@w[:3,:3].T+w[:3,3])
def grab(name):return next(o for o in scene.objects if name in o.name and o.type=='MESH')
def take(name,center,width,az,height=0,px=(600,600),ss=6):render(cam,name,center,width,(az,height),px,ss)
print('actions',[(a.name,list(a.frame_range)) for a in bpy.data.actions])
print('bones',len(rig.data.bones),'meshes',[(o.name,len(o.data.polygons)) for o in scene.objects if o.type=='MESH'])
if 'walk' in args:
 for f in range(1,26):
  select('Walk',f);pos=points(grab('Tailoring'))
  print('WALK',f,*[np.round(pos[(pos[:,0]*s>0),2].max(),3) for s in [1,-1]])
  if (f-1)%3==0:
   take('side%02d'%f,(0,0,386),421,90,0,(305,572),3)
   take('front%02d'%f,(0,0,386),421,0,0,(305,572),3)
   if f in [1,7,13,19]:take('rear%02d'%f,(0,0,360),510,163,15,(400,600),5)
if 'hands' in args:
 for ob in scene.objects:
  if ob.type=='MESH' and ob.name in ['Rigging']:pass
 
 for f in ([1,19,37,55] if 'suite' not in args else [1,16,19,34,37,52,55]):
  select('Hands',f)
  for s in [1,-1]:
   for a in [0,180] if s<0 else (0,180,60,-75):
    az=a*s;cam.data.clip_end=3.8+.00252*53
    take('fingers%d_%s_%s'%(f,s,a),(s*167,-8,345),115,az,0,(356,356),8)
 for ob in scene.objects:
  if ob.type=='MESH' and 'glTF_not_exported' not in [c.name for c in ob.users_collection]:ob.hide_render=False
cam.data.clip_end=50
if 'rest' in args:
 select()
 for a in [0,90,-90,180,38]:take('pose%d'%a,(0,0,386),478,a,0,(478,793),12)
 take('overhead',(0,0,377),486,0,90,(720,442),7)
 for a in [0,53,-65,90,-90,180]:
  take('face%d'%a,(0,-1,91.65),176,a,0,(760,721),12)
 for a in [0,135,-132,45,90]:
  take('hip%d'%a,(0,0,324),280,a,4,(720,434),8)
  take('foot%d'%a,(94,-16,685),186,a,5,(431,374),8)
 take('back',(0,0,196),300,180,2,(777,532),7)
 take('front',(0,0,195),300,0,2,(777,532),7)
if 'study' in args:
 for j in range(7):
  select('Study',1+6*j)
  for a in [0,60]:
   take('stress%d_%d'%(j,a),(0,0,306),610,a,0,(394,621),4)
 select('Study',37)
 sk=grab('Expression').data.shape_keys
 for k in ['Blink.L','Blink.R','Mouth open']:sk.key_blocks[k].value=1
 take('expression',(0,-4,71),71,0,0,(540,437),8)
if "detail" in args:
 for f in [1,6,12]:
  select('Walk',f)
  take('zip'+str(f),(0,0,362),204,0,2,(540,457),6);take('sole'+str(f),(41,-8,681),344,65,6,(926,488),7)
  take('zipB'+str(f),(0,0,362),212,180,-6,(540,431),6)
  take('fringe'+str(f),(1,-4,65),120,120,22,(560,556),6)
 select()
 take('jacket',(0,-2,144),218,0,0,(840,484),8)
 take('rearhead',(0,-1,65),120,180,12,(640,640),8)
if 'match' in args:
 for name,frames in [('Walk',[0,3,6,12,18,24]),('Hands',[0,15,18,36,54,66])]:
  for i in frames:
   select(name,i+1)
   p=np.concatenate([points(grab(o)) for o in ['Tailoring','Brush outline','Expression']])
   np.save('check/'+name+str(i)+'_reimport.npy',world(p))
if 'game' in args:
 cam.data.type='PERSP';cam.data.lens=45
 for f in [1,7,13,19]:
  select('Walk',f)
  take('game'+str(f),(0,0,340),900,173,14,(760,600),9)
 cam.data.type='ORTHO'
 select('Hands',1)
 take('handsfull',(0,0,383),470,0,0,(510,853),16)
