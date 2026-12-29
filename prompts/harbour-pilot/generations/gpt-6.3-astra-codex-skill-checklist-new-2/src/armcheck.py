from mathutils.bvhtree import BVHTree
ids={int(o.name[:2]):o for o in meshes}
def coords(o,dg):
 data=o.evaluated_get(dg).data;data.calc_loop_triangles()
 p=np.empty(len(data.vertices)*3,'f');data.vertices.foreach_get('co',p)
 t=np.empty(len(data.loop_triangles)*3,'i');data.loop_triangles.foreach_get('vertices',t)
 return p.reshape(-1,3),t.reshape(-1,3)
def bh(p,t):return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
dg=C.evaluated_depsgraph_get()
print("arm motion, gap from oilskin, contact height")
for f in range(1,29):
 S.frame_set(f);C.view_layer.update()
 coat=bh(*coords(ids[14],dg))
 txt=[]
 for k in (15,18):
  loc,t=coords(ids[k],dg)
  src=np.array([v.co for v in ids[k].data.vertices])
  z=822-src[:,2]/unit
  for side in (1,-1):
   m=src[:,0]*side>0
   close=m & (z>309 if k==15 else z>351)
   gap=min(coat.find_nearest(x)[3] for x in loc[close])/unit
   ids0=np.flatnonzero(m[t[:,0]])
   contact=coat.overlap(bh(loc,t[ids0]))
   md=0 if not contact else round(np.max(z[t[ids0[[q[1] for q in contact]]]]))
   txt.append('%5.2f (%3d %3d)'%(gap,len(contact),md))
 print('arms %2d'%f,*txt)

