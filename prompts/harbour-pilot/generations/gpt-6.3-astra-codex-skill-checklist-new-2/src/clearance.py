from mathutils.bvhtree import BVHTree
ids={int(o.name[:2]):o for o in meshes}
def coords(o,dg):
 data=o.evaluated_get(dg).data;data.calc_loop_triangles()
 p=np.empty(len(data.vertices)*3,'f');data.vertices.foreach_get('co',p)
 t=np.empty(len(data.loop_triangles)*3,'i');data.loop_triangles.foreach_get('vertices',t)
 return p.reshape(-1,3),t.reshape(-1,3)
def bh(p,t):return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
dg=C.evaluated_depsgraph_get()
for f in range(0,29,2):
 arm.data.pose_position='POSE' if f else 'REST'
 S.frame_set(f or 1);C.view_layer.update()
 coll={i:bh(*coords(ids[i],dg)) for i in [10,14,16]}
 for i,name in [(23,'Hawser'),(22,'Glass')]:
  p,t=coords(ids[i],dg)
  joint=arm.pose.bones[name].head if f else ad.bones[name].head_local
  a=bh(p,t)
  hits=[b.overlap(a) for b in coll.values()]
  pts=['%d [%d,%d]'%(len(hit),min(h),max(h)) if hit and (h:=[822-p[t[j,0],2]/unit for _,j in hit]) else '-' for hit in hits]
  best=[]
  for ang in range(0,-21,-2):
   for swing in (0,6,12):
    rot=about(joint,Y(swing*(1 if i==22 else -1))@X(ang))
    trees=bh(p@np.array(rot.to_3x3()).T+np.array(rot.translation),t)
    counts=[len(b.overlap(trees)) for b in coll.values()]
    best.append((counts[0]*.18+counts[1]*4+counts[2]+abs(ang)*.2+swing*.24,ang,swing,counts))
  print('f',f,name,pts,'min',min(best))

