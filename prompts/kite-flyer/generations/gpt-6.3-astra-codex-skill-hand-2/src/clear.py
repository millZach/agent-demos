import os,bpy,sys,numpy as np
from mathutils.bvhtree import BVHTree
os.chdir('/path/to/kite')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=24
bpy.ops.import_scene.gltf(filepath=os.path.abspath('final/kite.glb'))
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
mesh=next(o for o in bpy.context.scene.objects if 'Tailoring' in o.name)
def pnt():
 m=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
 p=np.empty(len(m.data.vertices)*3,'f');m.data.vertices.foreach_get('co',p);mat=np.array(m.matrix_world);return p.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
ix=np.array([p.vertices[:] for p in mesh.data.polygons])
names=[gg.name for gg in mesh.vertex_groups]
group=np.array([names[max(v.groups,key=lambda q:q.weight).group] for v in mesh.data.vertices])
arm.animation_data.action=bpy.data.actions['Walk'];arm.animation_data.action_slot=bpy.data.actions['Walk'].slots[0]
arm.data.pose_position='REST';bpy.context.view_layer.update()
R=pnt()
arm.data.pose_position='POSE'
for s,bone in [('R','Winder.R'),('L','Satchel.L')]:
 selector=np.array([n.endswith('.'+s) and n.startswith(('Thumb','Index','Middle','Ring','Little','Hand','Forearm')) for n in group])
 hand=ix[selector[ix].all(1)]
 bag=ix[(group[ix]==bone).all(1)];c0=np.unique(hand);c1=np.unique(bag);dist=[];cross=[]
 t0=np.searchsorted(c0,hand).tolist();t1=np.searchsorted(c1,bag).tolist()
 for i in range(96):
  bpy.context.scene.frame_set(i//4,subframe=i%4/4);P=pnt()
  a=BVHTree.FromPolygons(P[c0].tolist(),t0,all_triangles=True)
  b=BVHTree.FromPolygons(P[c1].tolist(),t1,all_triangles=True)
  if a.overlap(b):cross.append(i/4)
  dist.append(min(a.find_nearest(q)[3] for q in P[c1]))
 print('CLEARANCE',bone,'overlapping times',cross,'closest mm',min(dist)*1000,'frame',np.argmin(dist)/4+1)
 assert not cross
 foot=np.where(((group=='Foot.'+s)|(group=='Toe.'+s))&(R[:,2]<.0025))[0]
 feet=[]
 for frame in range(2,10):
  f=(frame+(12 if s=='R' else 0))%24
  bpy.context.scene.frame_set(f);feet.append(pnt()[foot]-[0,1.0584/24*frame,0])
 print('PLANTED',s,len(foot),'samples, maximum x/y drift in mm',np.ptp(np.array(feet)[:,:,:2],axis=0).max()*1000)
