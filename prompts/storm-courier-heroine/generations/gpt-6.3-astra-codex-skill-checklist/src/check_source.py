import os,bpy,numpy as np,math
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/heroine.blend'))
sc=bpy.context.scene
rig=next(o for o in sc.objects if o.type=='ARMATURE')
meshes=[o for o in sc.objects if o.type=='MESH']
print('skin:',len(meshes),'meshes, triangles:',sum(len(o.data.loop_triangles) for o in meshes))
print('scene',sc.frame_current,sc.frame_start,sc.frame_end,sc.render.fps)
print('animated',rig.animation_data.action.name,rig.animation_data.action.frame_range)
print('keys',[(k.name,k.value) for k in bpy.data.shape_keys[0].key_blocks])
print('packed:', [(im.name,im.size[:],len(im.packed_files))for im in bpy.data.images if im.source=='FILE'])
assert all(im.packed_file is not None for im in bpy.data.images if im.source=='FILE')
def data():
 deps=bpy.context.evaluated_depsgraph_get()
 points=[]
 for o in meshes:
  m=o.evaluated_get(deps).data
  v=np.empty(3*len(m.vertices),dtype='f')
  m.vertices.foreach_get('co',v)
  points.append(v.reshape(-1,3))
 return (np.vstack(points)*[1,1,-1]/.0021+[0,0,866]).astype(np.float32)
poses=[]
for i in range(33):
 sc.frame_set(i)
 poses.append(data())
 assert np.isfinite(poses[-1]).all()
rig.data.pose_position='REST';bpy.context.view_layer.update()
np.savez('tests/source.npz',sample=np.array(poses),rest=data())
print('Closure in mm',np.abs(poses[0]-poses[-1]).max()*2.1)
