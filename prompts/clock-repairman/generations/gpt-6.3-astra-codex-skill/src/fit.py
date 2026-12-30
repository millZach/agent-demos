from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
def fit():
 sc.frame_set(1)
 arm.data.pose_position='POSE'
 K={o.name.split()[-1]:o for o in sc.objects if o.type=='MESH'}
 obs=['Skin.L','Skin.R','cases','Spanner','trousers','line','boots']
 objs={o.split()[-1]:o for o in K}
 print('fit',K.keys())
 a=D.actions['Walk'];arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
 def tree(o):
  m=o.evaluated_get(g).data
  m.calc_loop_triangles()
  F=np.array([list(t.vertices) for t in m.loop_triangles if t.material_index==0]);P=np.array([list(v.co) for v in m.vertices])[:F.max()+1]/S
  return BVHTree.FromPolygons(P.tolist(),F.tolist(),all_triangles=True),F,P
 for frame in np.arange(0.0,25.,.5):
  if frame==0:arm.data.pose_position='REST'
  else:arm.data.pose_position='POSE'
  sc.frame_set(max(1,int(frame)),subframe=frame%1);C.view_layer.update();g=C.evaluated_depsgraph_get()
  T={o:tree(K[o]) for o in obs[:-1]}
  contact=[]
  for i,j in [(0,2),(1,3),(2,4),(3,4),(5,4),(0,4),(1,4)]:
   ot,F,P=T[obs[i]];tr,G,Q=T[obs[j]]
   V=ot.overlap(tr)
   if V:
    H=P[F[np.array(V)[:,0]]].mean(axis=1);c=H.mean(0)
    contact.append((obs[i]+'/'+obs[j],len(V),tuple(int(x) for x in (c[0],c[1],742-c[2]))))
  if contact:print('GEAR',frame,contact)
fit()
