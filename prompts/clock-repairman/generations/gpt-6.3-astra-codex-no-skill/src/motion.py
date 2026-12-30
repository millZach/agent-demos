if 'motion' in args:
 rig.animation_data.action=walk
 for t in range(1,26):
  scene.frame_set(t)
  obs={o.name:o.evaluated_get(dg).data for o in model.objects}
  tree={};events=[]
  for name,me in obs.items():
   if int(name[:2])<9:continue
   tree[name]=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[list(f.vertices) for f in me.loop_triangles],all_triangles=True)
  def overl(a,b):
   return [(i,j) for i,j in tree[a].overlap(tree[b]) if a!=b or (i<j and not (set(obs[a].loop_triangles[i].vertices)&set(obs[a].loop_triangles[j].vertices)))]
  for a in tree:
   for b in tree:
    ia=int(a[:2]);ib=int(b[:2])
    if ia==17 and ib not in (9,11) or ia==10 and ib in (10,15,16) :
     ct=overl(a,b)
     if ia==ib==10:ct=[(i,j) for i,j in ct if max(list(obs[a].loop_triangles[i].vertices)+list(obs[a].loop_triangles[j].vertices))<1120]
     if ct:
      events.append((a[0:2]+a[-2:],b[:2]+b[-2:],len(ct)))
      if ia==ib==10 and t in (1,7,10):
       for i,j in ct[:3]:
        print('SEAT',t,[(tuple(round(v,1) for v in obs[a].vertices[k].co/S)) for k in obs[a].loop_triangles[i].vertices])
      if ia==10 and ib==15:
       vv=[obs[b].vertices[k].co for i,j in ct for k in obs[b].loop_triangles[j].vertices]
       print('HIT',t,b[-5:],round(742-max(v.z for v in vv)/S,1),round(742-min(v.z for v in vv)/S,1))
  print('CONTACT',t,events)
  for a in tree:
   if a.startswith('12') and a.endswith('.L'):
    co=[v.co/S for v in obs[a].vertices]
    print('FOOT',t,*(tuple(round(a,1) for a in row) for row in (min(co,key=lambda v:v.z),min(co,key=lambda v:v.y),max(co,key=lambda v:v.y))))
