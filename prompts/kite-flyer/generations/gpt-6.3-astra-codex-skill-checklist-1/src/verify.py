import bpy,sys,os,math,numpy as np
from math import radians,sin,cos,pi
from mathutils import Vector as V,Quaternion as Q,Matrix
root='/path/to/kite';os.chdir(root)
args=sys.argv[sys.argv.index('--')+1:]+['driver']
U=.00245
def C(p):return V((p[0]*U,p[1]*U,(752-p[2])*U))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.fps=24
file=args[0]
if file.endswith('.blend'):
 bpy.ops.wm.open_mainfile(filepath=root+'/'+file)
 sc=bpy.context.scene;print('FPS',sc.render.fps,sc.frame_start,sc.frame_end)
 print('PACKED',[(i.name,i.size[:],i.packed_file is not None) for i in bpy.data.images])
else:bpy.ops.import_scene.gltf(filepath=file)
rig=next(o for o in sc.objects if o.type=='ARMATURE')
face=next(o for o in sc.objects if o.type=='MESH' and o.data.shape_keys)
print('ACTIONS',[(a.name,list(a.frame_range)) for a in bpy.data.actions])
a0=rig.animation_data.action
print('ACTIVE',a0.name if a0 else None)
def rest(b):
 rig.data.pose_position='REST' if b else 'POSE';bpy.context.view_layer.update()
def pose(a,f):
 a=bpy.data.actions[a]
 rig.animation_data.action=a;rig.animation_data.action_slot=a.slots[0];sc.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
def points(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 pts=np.empty((len(m.vertices),3),dtype='f')
 m.vertices.foreach_get('co',pts.ravel())
 w=np.array(e.matrix_world);e.to_mesh_clear()
 return (pts@w[:3,:3].T+w[:3,3])/U
if 'measure' in args:
 meshes=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and 'glTF_not_exported' not in [c.name for c in o.users_collection]]
 def allpts():return np.concatenate([points(o) for o in meshes])
 rest(True);p0=allpts();rest(False)
 print('Dimensions (m)',np.ptp(p0,axis=0)*U)
 for a in ['Walk','Hands']:
  for u,v in ([(0,24)] if a=='Walk' else [(0,12),(20,32),(40,52),(60,72)]):
   pose(a,u);a1=allpts();pose(a,v);a2=allpts();print(a,u,v,'delta(mm)',np.max(abs(a1-a2))*U*1000)
 print('WALK • heel, toe heights (mm) & distance / ground')
 for f in range(25):
  pose('Walk',f);q=allpts();q[:,1]-=f*112/6
  vals=[]
  for s in [1,-1]:
   lower=(s*p0[:,0]>0)&(p0[:,2]<3)
   heel=lower&(p0[:,1]>3);toe=lower&(p0[:,1]<-46)
   vals+= [r for sel in [heel,toe] for r in [q[sel,2].min(),q[sel,1].mean()]]
  print('%2d'%f,' '.join('%6.1f'%(v*2.45) for v in vals))
if 'screens' in args or 'walk' in args or 'stills' in args or 'quick' in args or 'stress' in args:
 exec(open('stage.py').read().split("if 'driver'")[0])
 if file.endswith('blend'):
  sc.render.resolution_percentage=100
  cam=sc.camera
 else:setup()
 if 'screens' in args or 'quick' in args:
  rest(True)
  for i,a in enumerate([0,90,180,-90,35,-130]):
   render('ref%d'%i,a,0,(0,0,396),793,466,793,samples=15)
  for a in [0,90,180,-45]:
   render('face%d'%a,a,0,(0,0,86),174,764,760,samples=12)
  if 'screens' in args:
   for a in [0,90,-90,180,41]:render('belt%d'%a,a,0,(0,0,383),240,922,692,samples=9)
   for a in [0,-90,180,47]:render('boot%d'%a,a,2,(0,0,670),187,926,572,samples=10)
   for a in [0,90,180,47]:render('trim%d'%a,a,0,(0,0,193),205,1030,551,samples=9)
   for s in [1,-1]:
    for a in [0,180]:
     render('hand%d-%d'%(s,a),a,0,(s*171,-10,341),125,490,667,samples=12)
  rest(False)
 if 'walk' in args or 'screens' in args:
  for f in range(0,24,3):
   pose('Walk',f)
   for a in [0,90]:
    render('step%d-%d'%(a,f),a,0,(0,0,390),791,422,792)
  for f in [2,7,13,20]:
   pose('Walk',f);render('player%d'%f,171,14,(0,-6,399),851,632,1018,dist=3.68,samples=8)
 if 'screens' in args or 'stills' in args:
  for f in [0,20,40,60]:
   pose('Hands',f)
   for s in [-1,1]:
    for a in [0,180,s*76]:
     render('pose%d-%d-%d'%(f,s,a),a,0,(s*171,-13,341),124,422,590,samples=7)
 if 'stress' in args:
  for f in range(6):
   pose('Test',f*4)
   render('stress%d'%f,33,5,(0,0,375),965,600,862,samples=6)
  rest(True)
  for key in ['Blink.L','Blink.R','Ah']:face.data.shape_keys.key_blocks[key].value=1
  render('expression',5,0,(0,0,72),124,664,700,samples=9)
