import bpy,numpy as np,os,pickle
os.chdir('/path/to/pilot')
from mathutils.kdtree import KDTree
C=bpy.context
def capture(arm,meshes,start):
 out=[]
 for f in [-1,0,4,7,11,14,18,21,25,28]:
  arm.data.pose_position='REST' if f==-1 else 'POSE'
  C.scene.frame_set(max(0,f)+start)
  C.view_layer.update()
  points=[]
  dg=C.evaluated_depsgraph_get()
  for o in meshes:
   e=o.evaluated_get(dg)
   p=np.empty((len(e.data.vertices),3),'f')
   e.data.vertices.foreach_get('co',p.ravel());w=np.array(e.matrix_world)
   points.append(p@w[:3,:3].T+w[:3,3])
  out.append(np.concatenate(points))
 return out
bpy.ops.wm.open_mainfile(filepath=os.getcwd()+'/final/pilot.blend',load_ui=False,use_scripts=False)
arm=next(o for o in C.scene.objects if o.type=='ARMATURE')
obs=[o for o in C.scene.objects if o.type=='MESH']
n=sum(len(p.vertices)-2 for o in obs for p in o.data.polygons)
print('Blend',n,'tris, meshes',len(obs),len(arm.data.bones),'bones, packed',[(im.name,im.size[:]) for im in bpy.data.images if im.packed_file])
src=capture(arm,obs,1)
bpy.ops.wm.read_factory_settings(use_empty=True)
C.scene.render.fps=24
bpy.ops.import_scene.gltf(filepath=os.getcwd()+'/final/pilot.glb')
arm=next(o for o in C.scene.objects if o.type=='ARMATURE')
obs=[o for o in C.scene.objects if o.type=='MESH' and not o.hide_render and 'glTF_not_exported' not in [c.name for c in o.users_collection]]
print('Glb',[(o.name,len(o.data.polygons)) for o in obs],len(arm.data.bones),'bones')
dst=capture(arm,obs,0)
print('loop distance',np.abs(dst[-1]-dst[1]).max())
for i,(p,q) in enumerate(zip(src,dst)):
 tree=KDTree(len(p))
 for j,x in enumerate(p):tree.insert(x,j)
 tree.balance()
 ds=[tree.find(x)[2] for x in q]
 print('Observed',i,'position error m (maximum, median)',np.max(ds),np.median(ds))
ground=[];pins=[]
for f in range(29):
 C.scene.frame_set(f)
 C.view_layer.update()
 dg=C.evaluated_depsgraph_get()
 mesh=max(obs,key=lambda o:len(o.data.vertices)).evaluated_get(dg)
 p=np.empty((len(mesh.data.vertices),3),'f')
 mesh.data.vertices.foreach_get('co',p.ravel());w=np.array(mesh.matrix_world)
 p=p@w[:3,:3].T+w[:3,3]
 ground.append(p[:,2].min())
 # Foot delta, as if Root moved 1.0152 m over the cycle
 if 4<=f<=11:
  v=arm.pose.bones['Foot.L'].head.copy();v.y-=1.0152*f/28
  pins.append(tuple(v))
print('floor mm',min(ground)*1000,max(ground)*1000,'flat-stance walk drift mm',np.ptp(np.array(pins),axis=0)*1000)

