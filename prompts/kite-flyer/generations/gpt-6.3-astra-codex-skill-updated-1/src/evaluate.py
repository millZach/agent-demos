import os,sys,bpy,pickle,math,numpy as np
from mathutils import Vector as V, Matrix
os.chdir(os.path.dirname(os.path.realpath(__file__)))
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.fps=24
qa='qa' in args
bpy.ops.import_scene.gltf(filepath=os.path.abspath('work/qa.glb' if qa else 'final/kite.glb'))
arm=next(o for o in sc.objects if o.type=='ARMATURE');mesh=next(o for o in sc.objects if o.type=='MESH')
print('Loaded',len(arm.data.bones),len(mesh.data.vertices),len(mesh.data.polygons))
print('actions',[(a.name,list(a.frame_range)) for a in bpy.data.actions])
def geom():
 deps=bpy.context.evaluated_depsgraph_get()
 obj=mesh.evaluated_get(deps);me=obj.to_mesh()
 xyz=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',xyz)
 p=xyz.reshape(-1,3)@np.array(obj.matrix_world)[:3,:3].T+np.array(obj.matrix_world)[:3,3]
 obj.to_mesh_clear()
 return (p*[400,400,-400]+[0,0,752]).astype('f')
def paths():
 m=mesh.data;nl=len(m.loops)
 idx=np.empty(nl,'i');m.loops.foreach_get('vertex_index',idx);tri=idx.reshape(-1,3)[:,::-1].copy()
 uv=np.empty(nl*2,'f');m.uv_layers.active.data.foreach_get('uv',uv);uv=uv.reshape(-1,3,2)[:,::-1,:].copy();uv[:,:,1]=1-uv[:,:,1]
 mats=np.empty(len(tri),'i');m.polygons.foreach_get('material_index',mats)
 for k,mat in enumerate(m.materials):
  print(k,mat.name,sum(k==mats),mat.use_backface_culling)
  if 'Hands' in mat.name:uv[mats==k]=uv[mats==k]*1024+[0,2048]
  else:uv[mats==k]*=2048
  for n in mat.node_tree.nodes:
   if n.type=='TEX_IMAGE':n.image.save_render(os.path.abspath('work/import_'+('Hands' if 'Hands' in mat.name else 'Pigment')+'.png'),scene=sc)
 return tri,uv,np.ones(len(tri),'uint8')
sc.view_settings.view_transform='Standard'
tri,uv,flag=paths()
arm.data.pose_position='REST';bpy.context.view_layer.update()
np.savez('work/rest.npz',p=geom(),f=tri,uv=uv,flag=flag)
print('Rest UV',np.min(uv),np.max(uv))
arm.data.pose_position='POSE'
for track in arm.animation_data.nla_tracks:track.mute=True
for ac in bpy.data.actions:
 arm.animation_data.action=ac;arm.animation_data.action_slot=ac.slots[0]
 for b in arm.pose.bones:b.matrix_basis=Matrix.Identity(4)
 path=ac.name.split('_')[0]
 if path not in ['Walk','Hands','Exercise']:continue
 low,high=map(round,ac.frame_range);A=[]
 for i in range(low,high+1):
  sc.frame_set(i);A.append(geom())
 Q=np.array(A)
 print('Checked',path,Q.shape,'loop',np.max(abs(Q[0]-Q[-1])),'foot height',np.round(752-Q[:,:,2].max(axis=1),2)[:25])
 np.save('work/'+path+'.npy',Q)
