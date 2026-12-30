import bpy,os,sys,numpy as np
from mathutils import Matrix
os.chdir(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/kite.blend'))
sc=bpy.context.scene
a=next(o for o in sc.objects if o.type=='ARMATURE')
objects=sorted([o for o in sc.objects if o.type=='MESH'],key=lambda x:x.name)
print('Active',a.name,a.animation_data.action.name,'range',sc.frame_start,sc.frame_end,'fps',sc.render.fps)
print('ACTIONS',[(q.name,tuple(q.frame_range)) for q in bpy.data.actions])
def points():
 deps=bpy.context.evaluated_depsgraph_get()
 res=[]
 for o in objects:
  ob=o.evaluated_get(deps);m=ob.to_mesh();p=np.empty(3*len(m.vertices),'f');m.vertices.foreach_get('co',p)
  mat=np.array(ob.matrix_world)
  res.append(p.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]);ob.to_mesh_clear()
 return (np.concatenate(res)*[400,400,-400]+[0,0,752]).astype('f')
print('Triangles',sum(sum(len(q.vertices)-2 for q in o.data.polygons) for o in objects))
print('Embedded',[(im.name,tuple(im.size),bool(im.packed_file)) for im in bpy.data.images if im.type=='IMAGE'])
print('Pose bones',len(a.pose.bones),'Material slots',[m.name for m in bpy.data.materials])
a.data.pose_position='REST';bpy.context.view_layer.update()
np.save('work/blend_rest.npy',points())
a.data.pose_position='POSE'
for act in bpy.data.actions:
 a.animation_data.action=act;a.animation_data.action_slot=act.slots[0]
 for b in a.pose.bones:b.matrix_basis=Matrix.Identity(4)
 lo,hi=map(round,act.frame_range)
 frames=[]
 for i in range(lo,hi+1):
  sc.frame_set(i);frames.append(points())
 np.save('work/blend_'+act.name+'.npy',np.array(frames))
