from mathutils.bvhtree import BVHTree
from collections import Counter
if 'finecheck' in args:
 dg=bpy.context.evaluated_depsgraph_get()
 hobs=[ob for ob in model.objects if ob.name.startswith('17')]
 for act,frames in [(hands,range(1,74)),(walk,range(1,26))]:
  rig.animation_data.action=act
  count=0;bad=Counter()
  for t in frames:
   tween=act is hands and (13<=t<21 or 33<=t<41 or 53<=t<61)
   for sub in ([0,.25,.5,.75] if tween else [0]):
    scene.frame_set(t,subframe=sub)
    for ob in hobs:
     count+=1
     obj=ob.evaluated_get(dg)
     me=obj.data
     tree=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[list(f.vertices) for f in me.loop_triangles],all_triangles=True)
     hit=[]
     for i,j in tree.overlap(tree):
      if i>=j:continue
      a=me.loop_triangles[i];b=me.loop_triangles[j]
      if set(a.vertices)&set(b.vertices):continue
      hit.append((list(a.vertices),list(b.vertices)))
     if hit:
      bad[t+sub]+=len(hit)
      if ob.name.endswith('.L'):print('THROUGH',act.name,t+sub,len(hit),hit[0])
  print('HANDCHECK',act.name,count,'samples',len(bad),'failed',dict(bad))
