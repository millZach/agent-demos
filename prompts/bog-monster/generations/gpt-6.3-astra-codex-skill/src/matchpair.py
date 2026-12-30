import bpy,sys,numpy as np,os
os.chdir('/path/to/build')
from mathutils.kdtree import KDTree
def load(source):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 if source=='work':
  bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/bog.blend'))
 else:
  bpy.context.scene.render.fps=30
  bpy.ops.import_scene.gltf(filepath=os.path.abspath('final/bog.glb'))
 scene=bpy.context.scene
 mesh=next(o for o in scene.objects if o.type=='MESH')
 arm=mesh.parent
 assert scene.render.fps==30
 assert sorted(a.name for a in bpy.data.actions)==['Attack','Walk']
 for tr in arm.animation_data.nla_tracks:tr.mute=True
 print('Contents',source,len(arm.data.bones),len(mesh.data.vertices),list(bpy.data.actions.keys()),flush=True)
 def positions():
  e=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
  a=np.empty((len(e.data.vertices),3),dtype='f')
  e.data.vertices.foreach_get('co',a.reshape(-1))
  return a
 arm.data.pose_position='REST';bpy.context.view_layer.update()
 yield positions()
 arm.data.pose_position='POSE'
 for name,length in [('Attack',84),('Walk',40)]:
  a=bpy.data.actions[name];arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
  assert tuple(a.frame_range)==(0,length)
  for i in range(length+1):
   scene.frame_set(i)
   yield positions()
ref=list(load('work'))
target=load('game')
data=next(target)
kd=KDTree(len(ref[0]))
for i,co in enumerate(ref[0]):kd.insert(co,i)
kd.balance()
indices=[kd.find(p)[1] for p in data]
print('mapped',len(indices),'to',len(set(indices)),flush=True)
delta=np.linalg.norm(ref[0][indices]-data,axis=1).max()
print('rest difference',float(delta))
errs=[]
for i,frame in enumerate(target):
 err=np.linalg.norm(ref[i+1][indices]-frame,axis=1)
 errs.append(err.max())
print('compared',len(errs),'max delta',float(max(errs)),'at',np.argmax(errs),flush=True)
assert len(errs)==126 and max(errs)<.0002
