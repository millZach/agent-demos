from mathutils.bvhtree import BVHTree
from collections import Counter
hand=bpy.data.objects['Bare hands and forearms'];gear=bpy.data.objects['Belt and field kit']
def tree(obj):
 mm=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
 vv=[v.co.copy() for v in mm.vertices];ff=[tuple(p.vertices) for p in mm.loop_triangles]
 return BVHTree.FromPolygons(vv,ff,all_triangles=True),ff
for act in [hands,walk]:
 rig.animation_data.action=act
 count=0;thru=0;total=0
 for j in range((int(act.frame_end)-1)*4+1):
  t=j*.25+1.;scene.frame_set(int(t),subframe=t-int(t))
  a,af=tree(hand);b,bf=tree(gear)
  pairs=[(x,y) for x,y in a.overlap(a) if x<y and not set(af[x]).intersection(af[y])]
  inter=b.overlap(a)
  if inter or pairs:print('collision',act.name,t,len(inter),len(pairs))
  count+=len(inter);thru+=len(pairs);total+=1
 print('total',act.name,total,'gear',count,'hand self',thru)
