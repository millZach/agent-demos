exec(open("audit.py").read())
faces=tri(hands)
def trans(pos):return (pos-np.array([149,-4,312]))@np.array(handBasis)
rig.pose_position='REST';vl.update()
Q0=trans(verts(hands))
for t in [-1,18,54]:
 if t!=-1:select('Hands',t)
 pts=trans(verts(hands));tree=BVHTree.FromPolygons(pts.tolist(),faces.tolist(),all_triangles=True)
 cr=tree.overlap(tree)
 print('f',t)
 done=set()
 for i,j in cr:
  if i>=j or set(faces[i]).intersection(faces[j]) or pts[faces[i,0],0]<-25:continue
  for k in (i,j):
   if k in done:continue
   print(k,faces[k],np.round(Q0[faces[k]].mean(0),2),np.round(pts[faces[k]].mean(0),2))
   done.add(k)
 names=['Kite reel','Cargo trousers']
for f in [-1,0,8,21]:
 if f<0:rig.pose_position="REST";vl.update()
 else:select('Walk',f)
 a,b=names;vs=verts(a);pt=verts(b);fa=tri(a);fb=tri(b)
 tr=BVHTree.FromPolygons(vs.tolist(),fa.tolist(),all_triangles=True);ta=BVHTree.FromPolygons(pt.tolist(),fb.tolist(),all_triangles=True)
 hits=tr.overlap(ta)
 if hits:
  ids=np.unique([i for i,j in hits]);print('gear',f,ids,np.round(vs[fa[ids]].mean((0,1)),2))
