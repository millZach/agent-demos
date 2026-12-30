import mathutils
for i in [19,21,41]:
 scene.frame_set(i)
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
 pts=[v.co for v in ev.vertices]
 def localpt(p):return [round(x,2) for x in basis(1).transposed()@((p-co(wrist))/sc)]
 def distance(a,b):
  tri=[tuple(q.vertices) for q in ev.loop_triangles if all(x in a for x in q.vertices)]
  tree=BVHTree.FromPolygons(pts,tri,all_triangles=True)
  d,j=min((tree.find_nearest(pts[k])[3]/sc,k) for k in b)
  print(i, a[0],b[0],round(d,3),localpt(pts[j]),localpt(tree.find_nearest(pts[j])[0]))
 for f in range(4):
  q=879+192*f
  distance(range(500,880),range(q+130,q+192))
  distance(range(q,q+192),range(1720,1851))
