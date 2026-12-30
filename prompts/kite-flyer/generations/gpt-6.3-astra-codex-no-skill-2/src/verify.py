import bpy,math,os,sys,struct,json,numpy as np
from mathutils import Vector,Matrix,Quaternion,Euler
from math import pi,sin,cos
from mathutils.bvhtree import BVHTree
root='/path/to/kite/'
os.chdir(root)
sc=.00245
def co(v):return Vector((v[0]*sc,v[1]*sc,(752-v[2])*sc))
args=[]
def positions(m):
 v=np.empty(len(m.vertices)*3,'f')
 m.vertices.foreach_get('co',v)
 return v.reshape(-1,3)
bpy.ops.wm.open_mainfile(filepath=root+'final/kite.blend')
scene=bpy.context.scene
print('blend',scene.render.fps,scene.frame_start,scene.frame_end)
print('packed',[(a.name,len(a.packed_file.data),a.size[:]) for a in bpy.data.images if a.packed_file])
arm=bpy.data.objects['Kite']
print('active',arm.animation_data.action.name)
print('skeleton',len(arm.data.bones))
def units(source):
 return np.concatenate([positions(m) for m in source])[:,[0,2,1]]*np.array([1,1,-1])
meshes=sorted([o for o in scene.objects if o.type=='MESH'],key=lambda o:o.name)
print('tri count',sum(len(o.data.loop_triangles) for o in meshes))
np.save('review/base',units([o.data for o in meshes]))
names=['Walk','Hands']
for name,end in zip(names,[25,73]):
 arm.animation_data.action=bpy.data.actions[name]
 allpos=[]
 for i in range(1,end+1):
  scene.frame_set(i)
  g=bpy.context.evaluated_depsgraph_get()
  allpos.append(units([o.evaluated_get(g).data for o in meshes]).astype('f'))
 np.save('review/'+name,allpos)
 print('blend',name,'motion',np.max(np.abs(allpos[0]-allpos[-1])))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=24
bpy.ops.import_scene.gltf(filepath=root+'final/kite.glb',merge_vertices=False)
a=next(x for x in scene.objects if x.type=='ARMATURE')
m=next(x for x in scene.objects if x.type=='MESH')
print('gltf',len(m.data.loop_triangles),len(m.data.vertices),len(a.data.bones),[x.name for x in bpy.data.actions],[(x.name,len(x.slots),x.frame_range[:]) for x in bpy.data.actions])
print('strips',[(t.name,[(s.frame_start,s.frame_end,s.action.name) for s in t.strips]) for t in a.animation_data.nla_tracks])
for t in a.animation_data.nla_tracks:t.mute=True
exec(open('studio.py').read())
scene.cycles.samples=24
scene.cycles.use_denoising=False
a.data.pose_position='REST'
scene.frame_set(1)
render('game_front',0,0,385,0,0,779,658,1160)
render('game_side',0,0,385,90,0,779,470,1160)
render('game_back',0,0,385,180,0,779,658,1160)
render('game_portrait',0,0,95,0,0,189,820,772)
a.data.pose_position='POSE'
for name,frames in [('Walk',[0,6,12,18,24]),('Hands',[0,20,40,60,72])]:
 act=next(x for x in bpy.data.actions if x.name.startswith(name))
 a.animation_data.action=act;a.animation_data.action_slot=act.slots[0]
 start=round(act.frame_range[0])
 for delta in frames:
  scene.frame_set(start+delta)
  ev=m.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
  pts=positions(ev)
  np.save('review/reimport'+name+str(delta),pts[:,[0,2,1]]*np.array([1.,1.,-1.]))
  print('frame',name,start+delta,'bounds',pts.min(axis=0),pts.max(axis=0))
  if name=='Hands' and delta<72:
   for side in (1,-1):
    render('glb'+str(delta)+'_'+str(side),166*side,-17,342,(-10 if side==1 else 160),0,119,535,535)
  if name=='Walk' and delta in [0,6]:
   render('glb_gait'+str(delta),0,-4,382,(-30 if delta==0 else 151),7,800,605,940,True)
