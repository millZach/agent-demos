import bpy,sys,os
from mathutils import Vector
import numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/bog.blend'))
ctx=bpy.context
for im in bpy.data.images:
 if im.name.startswith("Bog_"):
  print('IMAGE',im.name,im.size[:],im.filepath,bool(im.packed_file),flush=True)
  assert im.packed_file and im.size[0]>=1024
print('SCENES',list(bpy.data.scenes.keys()),'ACTIVE',ctx.scene.name)
assert set(bpy.data.scenes.keys())=={'Attack','Walk'}
for scene in list(bpy.data.scenes):
 ctx.window.scene=scene
 m=next(obj for obj in scene.objects if obj.type=='MESH')
 a=m.parent
 print('SCENE',scene.name,a.name,a.animation_data.action.name,scene.frame_start,scene.frame_end,len(m.data.loop_triangles),len(a.data.bones),flush=True)
 assert a.animation_data.action.name==scene.name
 assert m.modifiers[0].object==a
 assert scene.frame_end==a.animation_data.action.frame_end
 assert len(m.data.loop_triangles)==47704
 poses=[]
 for f in range(1,scene.frame_end+1):
  scene.frame_set(f)
  d=ctx.evaluated_depsgraph_get()
  em=m.evaluated_get(d)
  co=np.zeros(len(em.data.vertices)*3,np.float32)
  em.data.vertices.foreach_get('co',co)
  poses.append(co.reshape(-1,3))
 frames=np.array(poses)
 print('PLAY',scene.name,'loop',abs(frames[0]-frames[-1]).max(),'delta',abs(frames-frames[0]).max(),'floor',abs(frames[:,:,2].min(axis=1)).max(),flush=True)
 np.save('work/blend'+scene.name+'.npy',frames)
 if 'study' in args:
  scene.frame_set(1 if scene.name=='Attack' else 10)
  scene.cycles.samples=8;scene.cycles.device='GPU'
  prefs=ctx.preferences.addons['cycles'].preferences;prefs.compute_device_type='CUDA'
  for d in prefs.get_devices_for_type('CUDA'):d.use=d.type=='CUDA'
  scene.render.filepath=os.path.abspath('check/studio'+scene.name+'.png')
  scene.render.resolution_percentage=74
  bpy.ops.render.render(write_still=True)
