from mathutils.bvhtree import BVHTree
import numpy as np
from collections import defaultdict,Counter
def select(a,f):
 act=next(x for x in bpy.data.actions if x.name.startswith(a))
 arm.animation_data_create();arm.animation_data.action=act
 arm.animation_data.action_slot=act.slots[0]
 rig.pose_position='POSE';sc.frame_set(int(f),subframe=f%1);vl.update()
def vp(obj):
 deps=bpy.context.evaluated_depsgraph_get();e=obj.evaluated_get(deps);m=e.to_mesh()
 pt=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',pt)
 w=np.array(e.matrix_world); e.to_mesh_clear()
 return (pt.reshape(-1,3)@w[:3,:3].T+w[:3,3])/S*np.array([1,1,-1])+np.array([0,0,752])
def verts(name):return vp(bpy.data.objects[name])
def tri(o):
 m=bpy.data.objects[o].data
 m.calc_loop_triangles();ar=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get("vertices",ar)
 return ar.reshape(-1,3)
hands='Hands and forearms';boot='Trail boots'
def weights_of(name):
 ob=bpy.data.objects[name];return [ob.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name.rsplit('.',1)[0].split('.')[0] for v in ob.data.vertices]
def checkhands():
 faces=tri(hands);lbs=weights_of(hands)
 labels=[Counter(lbs[i] for i in row).most_common(1)[0][0] for row in faces]
 rig.pose_position='REST';vl.update()
 pos=verts(hands);cent=pos[faces].mean(1)
 ids=np.where((cent[:,2]>0))[0]
 faces=faces[ids];labels=np.array(labels)[ids];cent=cent[ids]
 prev=None
 for f in [0,*np.arange(12,18.1,.125),*np.arange(30,36.1,.125),*np.arange(48,54.1,.125)]:
  select('Hands',f)
  pos=verts(hands)
  tree=BVHTree.FromPolygons(pos.tolist(),faces.tolist(),all_triangles=True)
  cr=tree.overlap(tree)
  cn=Counter()
  details=defaultdict(list)
  for i,j in cr:
   if i>=j or set(faces[i]).intersection(faces[j]):continue
   pair='-'.join(sorted([labels[i],labels[j]]))
   cn[pair]+=1
   details[pair].append((i,j))
  if cn!=prev: print('F',f,dict(cn));prev=cn
  if f==36:
   for pair,kk in details.items():
    for ii in np.unique(kk):print('cross',ii,faces[ii],np.round((pos[faces[ii]]*np.array([-1,1,1])-np.array([149,-4,312]))@np.array(handBasis),3))
   for pair,jj in details.items():
    xyz=pos[faces[np.unique(jj)]].mean(1)
    print('  ',pair,'mean',np.round(xyz.mean(0),2),'range',np.round(np.ptp(xyz,axis=0),1))
def checkwalk():
 objects=['Kite reel','Tool pouch','Cargo trousers',hands,boot,'Laces','Flight jacket','Jersey','Rolled sleeves']
 fs={o:tri(o) for o in objects}
 pairs=[('Kite reel',hands),('Tool pouch',hands),('Cargo trousers','Kite reel'),('Cargo trousers','Tool pouch'),('Cargo trousers',hands),('Flight jacket','Jersey')]
 print('f, front foot y H, rear foot, lace clearance, flags')
 for f in range(25):
  select('Walk',f)
  vs={o:verts(o) for o in objects}
  trees={o:BVHTree.FromPolygons(vs[o].tolist(),fs[o].tolist(),all_triangles=True) for o in objects}
  cp=vs[boot];foot=cp[cp[:,0]>0];other=cp[cp[:,0]<0]
  hit=lambda a,b:len(trees[a].overlap(trees[b]))
  print('%2d'%f,*[round(x,2) for x in [foot[foot[:,2].argmax(),1],foot[:,2].max(),other[:,2].max()]],*[hit(a,b) for a,b in pairs])
checkhands()
